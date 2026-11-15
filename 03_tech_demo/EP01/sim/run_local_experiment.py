"""Script chạy thực nghiệm huấn luyện & đánh giá SAC trên Universal Robots UR5e (MuJoCo + GPU).

Sinh bằng chứng thực tế vào 03_tech_demo/EP01/results/:
- ur5e_sac_standard.zip (checkpoint mô hình SAC chuẩn)
- metrics_summary.json (số liệu thực nghiệm chính xác)
- ep01_training_curves.png (đồ thị hội tụ Reward & Sai số khoảng cách)
- ep01_reward_hacking_vs_standard.png (đối chứng Reward Hacking vs Standard SAC)
- ep01_3d_trajectory.png (quỹ đạo 3D của đầu gắp UR5e)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from stable_baselines3 import SAC
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.vec_env import DummyVecEnv

EP01_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = EP01_DIR / "src"
RESULTS_DIR = EP01_DIR / "results"
sys.path.insert(0, str(SRC_DIR))

from ur5e_reach_env import UR5eReachEnv  # noqa: E402


class EpisodeMetricsCallback(BaseCallback):
    """Ghi nhận lịch sử phần thưởng và sai số khoảng cách cuối mỗi episode."""

    def __init__(self, max_episode_steps: int = 200) -> None:
        super().__init__()
        self.max_episode_steps = max_episode_steps
        self.ep_steps: list[int] = []
        self.ep_rewards: list[float] = []
        self.ep_final_dists_mm: list[float] = []
        self.ep_mean_vel: list[float] = []
        self._running_rew: np.ndarray | None = None
        self._running_vel: np.ndarray | None = None
        self._running_len: np.ndarray | None = None

    def _on_training_start(self) -> None:
        n_envs = self.training_env.num_envs
        self._running_rew = np.zeros(n_envs, dtype=np.float64)
        self._running_vel = np.zeros(n_envs, dtype=np.float64)
        self._running_len = np.zeros(n_envs, dtype=np.int32)

    def _on_step(self) -> bool:
        assert self._running_rew is not None
        assert self._running_vel is not None
        assert self._running_len is not None

        rewards = self.locals["rewards"]
        dones = self.locals["dones"]
        infos = self.locals["infos"]

        for i in range( len(rewards) ):
            self._running_rew[i] += float(rewards[i])
            self._running_vel[i] += float(infos[i].get("joint_vel_norm", 0.0))
            self._running_len[i] += 1
            if dones[i]:
                self.ep_steps.append(int(self.num_timesteps))
                self.ep_rewards.append(float(self._running_rew[i]))
                self.ep_final_dists_mm.append(float(infos[i]["distance_m"]) * 1000.0)
                self.ep_mean_vel.append(
                    float(self._running_vel[i] / max(1, self._running_len[i]))
                )
                self._running_rew[i] = 0.0
                self._running_vel[i] = 0.0
                self._running_len[i] = 0
        return True


def evaluate_policy_episodes(
    model: SAC | None, reward_mode: str = "standard", n_episodes: int = 20
) -> dict[str, float]:
    env = UR5eReachEnv(reward_mode=reward_mode)
    final_dists_mm = []
    min_dists_mm = []
    mean_vels = []
    mean_jerks = []
    ep_rewards = []
    success_count = 0

    for ep in range(n_episodes):
        obs, _ = env.reset(seed=1000 + ep)
        done = False
        total_r = 0.0
        vels = []
        jerks = []
        dists = []
        reached = False
        while not done:
            if model is None:
                action = env.action_space.sample()
            else:
                action, _ = model.predict(obs, deterministic=True)
            obs, r, term, trunc, info = env.step(action)
            done = term or trunc
            total_r += r
            dists.append(info["distance_m"] * 1000.0)
            vels.append(info["joint_vel_norm"])
            jerks.append(info["jerk_norm_sq"])
            if info["is_success"]:
                reached = True
        final_dists_mm.append(dists[-1])
        min_dists_mm.append(min(dists))
        mean_vels.append(float(np.mean(vels)))
        mean_jerks.append(float(np.mean(jerks)))
        ep_rewards.append(total_r)
        if reached or dists[-1] < 25.0:
            success_count += 1

    return {
        "mean_final_dist_mm": round(float(np.mean(final_dists_mm)), 2),
        "std_final_dist_mm": round(float(np.std(final_dists_mm)), 2),
        "mean_min_dist_mm": round(float(np.mean(min_dists_mm)), 2),
        "mean_joint_vel_rad_s": round(float(np.mean(mean_vels)), 3),
        "mean_jerk_sq": round(float(np.mean(mean_jerks)), 4),
        "mean_episode_reward": round(float(np.mean(ep_rewards)), 2),
        "reach_25mm_rate_pct": round(100.0 * success_count / n_episodes, 1),
    }


def rollout_single_trajectory(
    model: SAC, target_pos: np.ndarray, seed: int = 42
) -> dict[str, np.ndarray]:
    env = UR5eReachEnv(reward_mode="standard")
    obs, _ = env.reset(seed=seed, options={"target_pos": target_pos})
    eef_traj = [env._get_eef_pos()]
    dists_mm = [float(np.linalg.norm(eef_traj[0] - target_pos)) * 1000.0]
    vels = [0.0]
    jerks = [0.0]

    for _ in range(env.max_episode_steps):
        action, _ = model.predict(obs, deterministic=True)
        obs, _, term, trunc, info = env.step(action)
        eef_traj.append(info["eef_pos"])
        dists_mm.append(info["distance_m"] * 1000.0)
        vels.append(info["joint_vel_norm"])
        jerks.append(info["jerk_norm_sq"])
        if term or trunc:
            break

    return {
        "eef_traj": np.array(eef_traj),
        "dists_mm": np.array(dists_mm),
        "vels": np.array(vels),
        "jerks": np.array(jerks),
        "target_pos": target_pos,
    }


def smooth_curve(vals: list[float], window: int = 10) -> np.ndarray:
    arr = np.asarray(vals, dtype=np.float64)
    if len(arr) < window:
        return arr
    kernel = np.ones(window) / window
    return np.convolve(arr, kernel, mode="valid")


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"[INFO] Thiết bị huấn luyện: {device} ({gpu_name})")

    # 1. Kiểm chuẩn Gymnasium API
    test_env = UR5eReachEnv(reward_mode="standard")
    check_env(test_env, warn=True)
    print("[OK] UR5eReachEnv vượt qua kiểm chuẩn Gymnasium check_env.")

    # 2. Đánh giá baseline chưa huấn luyện (Random Policy)
    random_metrics = evaluate_policy_episodes(None, reward_mode="standard", n_episodes=20)
    print(f"[BASELINE RANDOM] Sai số cuối: {random_metrics['mean_final_dist_mm']} mm")

    # 3. Huấn luyện kịch bản đối chứng Reward Hacking (12,000 steps)
    print("[TRAIN 1/2] Huấn luyện kịch bản đối chứng Reward Hacking (12,000 steps)...")
    hack_vec_env = DummyVecEnv([lambda: UR5eReachEnv(reward_mode="reward_hacking") for _ in range(4)])
    hack_cb = EpisodeMetricsCallback()
    hack_model = SAC(
        "MlpPolicy",
        hack_vec_env,
        learning_rate=3e-4,          # spec §3.3
        buffer_size=100_000,
        batch_size=256,              # spec §3.3
        gamma=0.99,                  # spec §3.3
        tau=0.005,                   # spec §3.3
        ent_coef="auto",             # spec §3.3
        policy_kwargs={"net_arch": [256, 256]},  # spec §3.3
        learning_starts=800,
        train_freq=1,
        gradient_steps=1,
        seed=42,
        device=device,
        verbose=0,
    )
    t0 = time.time()
    hack_model.learn(total_timesteps=12_000, callback=hack_cb)
    hack_time_s = round(time.time() - t0, 1)
    hack_metrics = evaluate_policy_episodes(hack_model, reward_mode="standard", n_episodes=20)
    print(
        f"[REWARD HACKING] Hoàn tất trong {hack_time_s}s | "
        f"Sai số cuối: {hack_metrics['mean_final_dist_mm']} mm | "
        f"Vận tốc khớp TB: {hack_metrics['mean_joint_vel_rad_s']} rad/s"
    )

    # 4. Huấn luyện mô hình SAC Chuẩn (40,000 steps với 4 VecEnvs, gradient_steps=2)
    print("[TRAIN 2/2] Huấn luyện mô hình SAC Chuẩn trên UR5e (40,000 steps)...")
    std_vec_env = DummyVecEnv([lambda: UR5eReachEnv(reward_mode="standard") for _ in range(4)])
    std_cb = EpisodeMetricsCallback()
    std_model = SAC(
        "MlpPolicy",
        std_vec_env,
        learning_rate=3e-4,          # spec §3.3
        buffer_size=200_000,         # spec §3.3
        batch_size=256,              # spec §3.3
        gamma=0.99,                  # spec §3.3
        tau=0.005,                   # spec §3.3
        ent_coef="auto",             # spec §3.3
        policy_kwargs={"net_arch": [256, 256]},  # spec §3.3
        learning_starts=1000,
        train_freq=1,
        gradient_steps=2,
        seed=42,
        device=device,
        verbose=0,
    )
    t1 = time.time()
    std_model.learn(total_timesteps=40_000, callback=std_cb)
    std_time_s = round(time.time() - t1, 1)

    model_path = RESULTS_DIR / "ur5e_sac_standard.zip"
    std_model.save(str(model_path))
    std_metrics = evaluate_policy_episodes(std_model, reward_mode="standard", n_episodes=20)
    print(
        f"[STANDARD SAC] Hoàn tất trong {std_time_s}s | "
        f"Sai số cuối: {std_metrics['mean_final_dist_mm']} mm (Min TB: {std_metrics['mean_min_dist_mm']} mm) | "
        f"Vận tốc khớp TB: {std_metrics['mean_joint_vel_rad_s']} rad/s"
    )

    # 5. Vẽ biểu đồ 1: Đường cong hội tụ Huấn luyện (Reward & Distance Error)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=160)
    fig.suptitle(
        "Mô phỏng MuJoCo 3.17 — Quá trình Hội tụ SAC trên Cánh tay Universal Robots UR5e (6 DOF)",
        fontsize=12,
        fontweight="bold",
    )

    steps_arr = np.array(std_cb.ep_steps)
    rew_arr = np.array(std_cb.ep_rewards)
    dist_arr = np.array(std_cb.ep_final_dists_mm)

    ax1.plot(steps_arr, rew_arr, color="#93c5fd", alpha=0.45, label="Reward từng Episode")
    if len(rew_arr) >= 10:
        sm_r = smooth_curve(std_cb.ep_rewards, window=10)
        ax1.plot(steps_arr[9:], sm_r, color="#1d4ed8", linewidth=2.2, label="Trung bình trượt (10 Ep)")
    ax1.set_title("Tổng Phần thưởng mỗi Episode (Episode Return)")
    ax1.set_xlabel("Số bước môi trường (Environment Steps)")
    ax1.set_ylabel("Tổng Reward")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend()

    ax2.plot(steps_arr, dist_arr, color="#fca5a5", alpha=0.45, label="Sai số cuối Episode (mm)")
    if len(dist_arr) >= 10:
        sm_d = smooth_curve(std_cb.ep_final_dists_mm, window=10)
        ax2.plot(steps_arr[9:], sm_d, color="#dc2626", linewidth=2.2, label="Trung bình trượt (10 Ep)")
    ax2.axhline(20.0, color="#16a34a", linestyle="--", linewidth=1.5, label="Ngưỡng đích 20 mm (spec §4.4)")
    ax2.set_title("Sai số Khoảng cách Đầu gắp — Đích cuối Episode (mm)")
    ax2.set_xlabel("Số bước môi trường (Environment Steps)")
    ax2.set_ylabel("Khoảng cách Euclid (mm)")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend()

    plt.tight_layout()
    fig1_path = RESULTS_DIR / "ep01_training_curves.png"
    plt.savefig(fig1_path)
    plt.close(fig)

    # 6. Vẽ biểu đồ 2: Đối chứng Reward Hacking vs Standard SAC trên cùng 1 mục tiêu
    fixed_target = np.array([0.25, 0.45, 0.42], dtype=np.float64)
    std_roll = rollout_single_trajectory(std_model, fixed_target, seed=7)
    hack_roll = rollout_single_trajectory(hack_model, fixed_target, seed=7)
    t_axis = np.arange(len(std_roll["dists_mm"])) * 0.02

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=160)
    fig.suptitle(
        "Mô phỏng MuJoCo 3.17 — Đối chứng Reward Hacking vs. Hàm thưởng Chuẩn (Anti-Jerk SAC)",
        fontsize=12,
        fontweight="bold",
    )

    ax1.plot(t_axis, hack_roll["dists_mm"], color="#ef4444", linestyle="--", linewidth=2.0, label="Reward Hacking (vung tay cày điểm)")
    ax1.plot(t_axis, std_roll["dists_mm"], color="#16a34a", linewidth=2.4, label="Standard SAC (spec §4.4)")
    ax1.axhline(20.0, color="#1d4ed8", linestyle=":", linewidth=1.4, label="Ngưỡng 20 mm")
    ax1.set_title("Khoảng cách từ Đầu gắp UR5e tới Đích theo Thời gian")
    ax1.set_xlabel("Thời gian mô phỏng (s) [f_ctrl = 50 Hz]")
    ax1.set_ylabel("Khoảng cách Euclid d_t (mm)")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend()

    ax2.plot(t_axis, hack_roll["vels"], color="#ef4444", linestyle="--", linewidth=2.0, label="Reward Hacking (||q_dot||_2 vọt cao)")
    ax2.plot(t_axis, std_roll["vels"], color="#16a34a", linewidth=2.4, label="Standard SAC (dừng êm tại đích)")
    ax2.set_title("Chuẩn Vận tốc Góc 6 Khớp ||q_dot||_2 (rad/s)")
    ax2.set_xlabel("Thời gian mô phỏng (s) [f_ctrl = 50 Hz]")
    ax2.set_ylabel("||q_dot||_2 (rad/s)")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend()

    plt.tight_layout()
    fig2_path = RESULTS_DIR / "ep01_reward_hacking_vs_standard.png"
    plt.savefig(fig2_path)
    plt.close(fig)

    # 7. Vẽ biểu đồ 3: Quỹ đạo 3D của đầu gắp UR5e vươn tới 3 điểm đích khác nhau
    targets_3d = [
        np.array([0.25, 0.45, 0.42]),
        np.array([-0.28, 0.42, 0.35]),
        np.array([0.05, 0.55, 0.52]),
    ]
    colors = ["#2563eb", "#16a34a", "#d97706"]

    fig = plt.figure(figsize=(8.5, 6.5), dpi=160)
    ax3d = fig.add_subplot(111, projection="3d")
    for idx, (tgt, col) in enumerate(zip(targets_3d, colors), start=1):
        roll = rollout_single_trajectory(std_model, tgt, seed=10 + idx)
        traj = roll["eef_traj"]
        final_err = roll["dists_mm"][-1]
        ax3d.plot(
            traj[:, 0], traj[:, 1], traj[:, 2],
            color=col, linewidth=2.3,
            label=f"Quỹ đạo #{idx} (Sai số cuối: {final_err:.1f} mm)",
        )
        ax3d.scatter(
            [tgt[0]], [tgt[1]], [tgt[2]],
            color=col, marker="*", s=160, edgecolor="black",
        )
        if idx == 1:
            ax3d.scatter(
                [traj[0, 0]], [traj[0, 1]], [traj[0, 2]],
                color="#111827", marker="o", s=80, label="Vị trí Home EEF",
            )

    ax3d.set_title(
        "Mô phỏng MuJoCo 3.17 — Quỹ đạo 3D Đầu gắp UR5e điều khiển bởi SAC",
        fontsize=11,
        fontweight="bold",
    )
    ax3d.set_xlabel("Trục X (m)")
    ax3d.set_ylabel("Trục Y (m)")
    ax3d.set_zlabel("Trục Z (m)")
    ax3d.legend(loc="upper left", fontsize=8.5)
    plt.tight_layout()
    fig3_path = RESULTS_DIR / "ep01_3d_trajectory.png"
    plt.savefig(fig3_path)
    plt.close(fig)

    summary = {
        "device": f"{device} ({gpu_name})",
        "mujoco_version": "3.17.0",
        "standard_training_steps": 40_000,
        "standard_training_time_s": std_time_s,
        "reward_hacking_training_steps": 12_000,
        "reward_hacking_training_time_s": hack_time_s,
        "random_baseline": random_metrics,
        "reward_hacking_policy": hack_metrics,
        "standard_sac_policy": std_metrics,
        "fixed_target_demo": {
            "target_m": fixed_target.tolist(),
            "standard_final_dist_mm": round(float(std_roll["dists_mm"][-1]), 2),
            "standard_min_dist_mm": round(float(np.min(std_roll["dists_mm"])), 2),
            "hacking_final_dist_mm": round(float(hack_roll["dists_mm"][-1]), 2),
            "standard_mean_vel_rad_s": round(float(np.mean(std_roll["vels"])), 3),
            "hacking_mean_vel_rad_s": round(float(np.mean(hack_roll["vels"])), 3),
        },
    }
    summary_path = RESULTS_DIR / "metrics_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[HOÀN TẤT] Đã lưu toàn bộ kết quả & biểu đồ tại: {RESULTS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
