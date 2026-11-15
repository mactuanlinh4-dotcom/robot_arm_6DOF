"""Node ROS 2 Humble điều khiển Universal Robots UR5e bằng mô hình SAC đã huấn luyện.

Tuân thủ 02_rnd/EP01_spec.md (§3.3, §4.3):
- Subscribe: /joint_states (sensor_msgs/msg/JointState) @ 50 Hz
- Publish  : /ur5e_joint_trajectory_controller/joint_trajectory (trajectory_msgs/msg/JointTrajectory) @ 50 Hz
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import time
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mujoco
import numpy as np
import rclpy
import torch
from builtin_interfaces.msg import Duration
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import JointState
from stable_baselines3 import SAC
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

EP01_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = EP01_DIR / "src"
RESULTS_DIR = EP01_DIR / "results"
sys.path.insert(0, str(SRC_DIR))

from ur5e_reach_env import (  # noqa: E402
    DEFAULT_XML_PATH,
    DELTA_Q_MAX,
    FRAME_SKIP,
    JOINT_HIGH,
    JOINT_LOW,
    Q_HOME,
    UR5eReachEnv,
)


def load_sac_cross_python(model_zip_path: Path, device: str = "cpu") -> SAC:
    """Nạp trọng số policy.pth từ file zip của SB3 bất chấp khác biệt Python 3.12 (Colab) vs 3.10 (ROS 2 Humble)."""
    dummy_env = UR5eReachEnv()
    model = SAC(
        "MlpPolicy",
        dummy_env,
        policy_kwargs={"net_arch": [256, 256]},
        device=device,
    )
    with zipfile.ZipFile(model_zip_path, "r") as zf:
        with zf.open("policy.pth") as f:
            state_dict = torch.load(io.BytesIO(f.read()), map_location=device, weights_only=True)
    model.policy.load_state_dict(state_dict)
    model.policy.eval()
    return model

UR5E_JOINT_NAMES = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
]


class UR5eMuJoCoSimNode(Node):
    """Node ROS 2 đóng vai trò cầu nối vật lý MuJoCo (Publish /joint_states, Subscribe lệnh quỹ đạo)."""

    def __init__(self, xml_path: Path = DEFAULT_XML_PATH) -> None:
        super().__init__("ur5e_mujoco_sim_node")
        self.model = mujoco.MjModel.from_xml_path(str(xml_path))
        self.data = mujoco.MjData(self.model)
        self.eef_site_id = mujoco.mj_name2id(
            self.model, mujoco.mjtObj.mjOBJ_SITE, "attachment_site"
        )
        mujoco.mj_resetDataKeyframe(self.model, self.data, 0)
        self.data.qpos[:6] = Q_HOME.copy()
        self.data.ctrl[:6] = Q_HOME.copy()
        mujoco.mj_forward(self.model, self.data)

        self.pub_joint_states = self.create_publisher(JointState, "/joint_states", 10)
        self.sub_traj = self.create_subscription(
            JointTrajectory,
            "/ur5e_joint_trajectory_controller/joint_trajectory",
            self._on_trajectory_cmd,
            10,
        )
        self.rx_cmd_count = 0

    def get_eef_pos(self) -> np.ndarray:
        return self.data.site_xpos[self.eef_site_id].copy()

    def publish_current_joint_state(self) -> None:
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = list(UR5E_JOINT_NAMES)
        msg.position = [float(x) for x in self.data.qpos[:6]]
        msg.velocity = [float(x) for x in self.data.qvel[:6]]
        self.pub_joint_states.publish(msg)

    def _on_trajectory_cmd(self, msg: JointTrajectory) -> None:
        if not msg.points:
            return
        cmd_q = np.array(msg.points[0].positions[:6], dtype=np.float64)
        self.data.ctrl[:6] = np.clip(cmd_q, JOINT_LOW, JOINT_HIGH)
        for _ in range(FRAME_SKIP):
            mujoco.mj_step(self.model, self.data)
        self.rx_cmd_count += 1


class UR5eSACPolicyNode(Node):
    """Node ROS 2 Humble chạy suy luận mô hình SAC ở tần số 50 Hz."""

    def __init__(
        self,
        model_path: Path,
        target_pos: np.ndarray,
        sim_node_ref: UR5eMuJoCoSimNode,
    ) -> None:
        super().__init__("ur5e_sac_policy_node")
        self.policy = load_sac_cross_python(model_path, device="cpu")
        self.target_pos = target_pos.astype(np.float64)
        self.sim_node_ref = sim_node_ref

        self.sub_joint_states = self.create_subscription(
            JointState, "/joint_states", self._on_joint_state, 10
        )
        self.pub_traj = self.create_publisher(
            JointTrajectory,
            "/ur5e_joint_trajectory_controller/joint_trajectory",
            10,
        )

        self.infer_latencies_ms: list[float] = []
        self.eef_distances_mm: list[float] = []
        self.joint_angles_history: list[list[float]] = []

    def _on_joint_state(self, msg: JointState) -> None:
        t0 = time.perf_counter()
        q = np.array(msg.position[:6], dtype=np.float64)
        qd = np.array(msg.velocity[:6], dtype=np.float64)
        eef_pos = self.sim_node_ref.get_eef_pos()
        rel_vec = eef_pos - self.target_pos

        # spec §4.3: Vector quan sát 27 chiều
        obs = np.concatenate(
            [np.sin(q), np.cos(q), qd, eef_pos, self.target_pos, rel_vec], axis=0
        ).astype(np.float32)

        action, _ = self.policy.predict(obs, deterministic=True)
        act = np.clip(np.asarray(action, dtype=np.float64), -1.0, 1.0)
        next_q = np.clip(q + act * DELTA_Q_MAX, JOINT_LOW, JOINT_HIGH)

        traj_msg = JointTrajectory()
        traj_msg.header.stamp = self.get_clock().now().to_msg()
        traj_msg.joint_names = list(UR5E_JOINT_NAMES)

        pt = JointTrajectoryPoint()
        pt.positions = [float(x) for x in next_q]
        pt.time_from_start = Duration(sec=0, nanosec=20_000_000)  # 0.02s (50 Hz)
        traj_msg.points = [pt]
        self.pub_traj.publish(traj_msg)

        latency_ms = (time.perf_counter() - t0) * 1000.0
        dist_mm = float(np.linalg.norm(eef_pos - self.target_pos)) * 1000.0
        self.infer_latencies_ms.append(latency_ms)
        self.eef_distances_mm.append(dist_mm)
        self.joint_angles_history.append([float(x) for x in q])


def run_closed_loop_verification(model_path: Path, steps: int = 150) -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rclpy.init()
    target_pos = np.array([0.25, 0.45, 0.42], dtype=np.float64)

    sim_node = UR5eMuJoCoSimNode()
    policy_node = UR5eSACPolicyNode(model_path, target_pos, sim_node)

    executor = SingleThreadedExecutor()
    executor.add_node(sim_node)
    executor.add_node(policy_node)

    print(
        f"[ROS 2 HUMBLE] Khởi chạy vòng kín /joint_states <-> /ur5e_joint_trajectory_controller/joint_trajectory ({steps} steps @ 50Hz)..."
    )
    for _ in range(steps):
        sim_node.publish_current_joint_state()
        executor.spin_once(timeout_sec=0.05)
        executor.spin_once(timeout_sec=0.05)

    final_eef = sim_node.get_eef_pos()
    final_dist_mm = float(np.linalg.norm(final_eef - target_pos)) * 1000.0
    min_dist_mm = float(min(policy_node.eef_distances_mm))
    mean_lat_ms = float(np.mean(policy_node.infer_latencies_ms))
    max_lat_ms = float(np.max(policy_node.infer_latencies_ms))

    log_data = {
        "ros2_distro": "Humble Hawksbill (Ubuntu 22.04 WSL2)",
        "subscribed_topic": "/joint_states (sensor_msgs/msg/JointState)",
        "published_topic": "/ur5e_joint_trajectory_controller/joint_trajectory (trajectory_msgs/msg/JointTrajectory)",
        "control_frequency_hz": 50,
        "total_messages_exchanged": sim_node.rx_cmd_count,
        "target_pos_m": target_pos.tolist(),
        "initial_distance_mm": round(float(policy_node.eef_distances_mm[0]), 2),
        "final_distance_mm": round(final_dist_mm, 2),
        "min_distance_mm": round(min_dist_mm, 2),
        "mean_inference_latency_ms": round(mean_lat_ms, 3),
        "max_inference_latency_ms": round(max_lat_ms, 3),
    }
    log_path = RESULTS_DIR / "ros2_closed_loop_log.json"
    log_path.write_text(json.dumps(log_data, indent=2, ensure_ascii=False), encoding="utf-8")

    # Vẽ biểu đồ kiểm chứng vòng kín ROS 2 Humble
    t_axis = np.arange(len(policy_node.eef_distances_mm)) * 0.02
    q_hist = np.array(policy_node.joint_angles_history)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6), dpi=160)
    fig.suptitle(
        "Kiểm chứng Vòng kín ROS 2 Humble + MuJoCo 3.17 (Node: ur5e_sac_policy_node @ 50 Hz)",
        fontsize=11.5,
        fontweight="bold",
    )

    ax1.plot(t_axis, policy_node.eef_distances_mm, color="#2563eb", linewidth=2.3, label="Sai số EEF qua ROS 2 Topic (mm)")
    ax1.axhline(20.0, color="#16a34a", linestyle="--", linewidth=1.5, label="Ngưỡng đích 20 mm")
    ax1.set_title("Sai số Khoảng cách Đầu gắp qua ROS 2 Closed-Loop")
    ax1.set_xlabel("Thời gian điều khiển (s)")
    ax1.set_ylabel("Khoảng cách Euclid (mm)")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend()

    for j_idx in range(6):
        ax2.plot(t_axis, q_hist[:, j_idx], linewidth=1.6, label=UR5E_JOINT_NAMES[j_idx].replace("_joint", ""))
    ax2.set_title("Đáp ứng Góc 6 Khớp (/joint_states -> JointTrajectory)")
    ax2.set_xlabel("Thời gian điều khiển (s)")
    ax2.set_ylabel("Góc khớp q_i (rad)")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend(loc="best", fontsize=8)

    plt.tight_layout()
    fig_path = RESULTS_DIR / "ep01_ros2_closed_loop.png"
    plt.savefig(fig_path)
    plt.close(fig)

    print(
        f"[ROS 2 OK] Đã trao đổi {sim_node.rx_cmd_count} bản tin JointTrajectory | "
        f"Sai số giảm từ {log_data['initial_distance_mm']} mm -> {log_data['final_distance_mm']} mm "
        f"(Min: {log_data['min_distance_mm']} mm) | "
        f"Độ trễ suy luận TB: {log_data['mean_inference_latency_ms']} ms"
    )

    executor.shutdown()
    policy_node.destroy_node()
    sim_node.destroy_node()
    rclpy.shutdown()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Node ROS 2 Humble điều khiển UR5e bằng SAC")
    parser.add_argument(
        "--model",
        type=Path,
        default=RESULTS_DIR / "ur5e_sac_standard.zip",
        help="Đường dẫn tới file checkpoint SAC (.zip)",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=150,
        help="Số chu kỳ điều khiển 50Hz khi chạy kiểm chứng vòng kín",
    )
    args = parser.parse_args()
    return run_closed_loop_verification(args.model, steps=args.steps)


if __name__ == "__main__":
    sys.exit(main())
