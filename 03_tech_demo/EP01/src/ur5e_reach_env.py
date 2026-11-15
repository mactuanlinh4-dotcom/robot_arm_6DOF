"""Gymnasium Environment cho bài toán Universal Robots UR5e 3D Target Reaching trong MuJoCo.

Mọi hằng số kỹ thuật tuân thủ tuyệt đối tài liệu đặc tả: 02_rnd/EP01_spec.md (v1.0).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import gymnasium as gym
from gymnasium import spaces
import mujoco
import numpy as np


# Đường dẫn mặc định tới mô hình ur5e.xml (spec §5.1, [S1])
DEFAULT_XML_PATH = (
    Path(__file__).resolve().parent.parent / "models" / "universal_robots_ur5e" / "ur5e.xml"
)

# Tư thế khớp khởi tạo chuẩn q_home (rad) (spec §3.2, [S1] dòng 132-134)
Q_HOME = np.array([-1.5708, -1.5708, 1.5708, -1.5708, -1.5708, 0.0], dtype=np.float64)

# Giới hạn góc khớp [q_min, q_max] (rad) theo ur5e.xml (spec §3.2, [S1] dòng 8, 13)
JOINT_LOW = np.array(
    [-6.28319, -6.28319, -3.1415, -6.28319, -6.28319, -6.28319], dtype=np.float64
)
JOINT_HIGH = np.array(
    [6.28319, 6.28319, 3.1415, 6.28319, 6.28319, 6.28319], dtype=np.float64
)

# Hằng số điều khiển & bước thời gian (spec §3.3, §4.3, [S1, S2])
FRAME_SKIP = 10               # spec §3.3: dt_sim = 0.002s * 10 = 0.02s (50 Hz)
DELTA_Q_MAX = 0.05            # spec §4.3: 0.05 rad/step -> 2.5 rad/s < pi rad/s [S2]
MAX_EPISODE_STEPS = 200       # spec §5.3: 200 steps = 4.0s

# Vùng lấy mẫu mục tiêu 3D phía trước cánh tay (m) (spec §5.2)
TARGET_LOW = np.array([-0.45, 0.25, 0.20], dtype=np.float64)
TARGET_HIGH = np.array([0.45, 0.65, 0.65], dtype=np.float64)

# Trọng số hàm thưởng chuẩn (spec §4.4)
W_DIST = 2.0                  # spec §4.4: Dense distance shaping
W_ACTION = 0.02               # spec §4.4: Action magnitude penalty
W_SMOOTH = 0.05               # spec §4.4: Action smoothness / anti-jerk penalty
R_BONUS = 10.0                # spec §4.4: Reach bonus
REACH_THRESHOLD = 0.02        # spec §4.4: 0.02 m (20 mm)


class UR5eReachEnv(gym.Env):
    """Môi trường Gymnasium điều khiển đầu gắp UR5e vươn tới điểm đích 3D."""

    metadata = {"render_modes": ["rgb_array"], "render_fps": 50}

    def __init__(
        self,
        xml_path: str | Path = DEFAULT_XML_PATH,
        reward_mode: str = "standard",
        max_episode_steps: int = MAX_EPISODE_STEPS,
    ) -> None:
        super().__init__()
        if reward_mode not in {"standard", "reward_hacking"}:
            raise ValueError(f"reward_mode không hợp lệ: {reward_mode}")

        self.xml_path = Path(xml_path)
        self.reward_mode = reward_mode
        self.max_episode_steps = max_episode_steps

        self.model = mujoco.MjModel.from_xml_path(str(self.xml_path))
        self.data = mujoco.MjData(self.model)
        self.eef_site_id = mujoco.mj_name2id(
            self.model, mujoco.mjtObj.mjOBJ_SITE, "attachment_site"
        )
        if self.eef_site_id < 0:
            raise RuntimeError("Không tìm thấy site 'attachment_site' trong ur5e.xml")

        # spec §4.3: Action space [-1, 1]^6, Observation space R^27
        self.action_space = spaces.Box(low=-1.0, high=1.0, shape=(6,), dtype=np.float32)
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(27,), dtype=np.float32
        )

        self.target_pos = np.zeros(3, dtype=np.float64)
        self.prev_action = np.zeros(6, dtype=np.float64)
        self.step_count = 0

    def _get_eef_pos(self) -> np.ndarray:
        return self.data.site_xpos[self.eef_site_id].copy()

    def _get_obs(self) -> np.ndarray:
        q = self.data.qpos[:6]
        qd = self.data.qvel[:6]
        eef_pos = self._get_eef_pos()
        rel_vec = eef_pos - self.target_pos
        # spec §4.3: [sin(q)(6), cos(q)(6), qd(6), p_eef(3), p_target(3), p_eef - p_target(3)] = 27
        obs = np.concatenate(
            [np.sin(q), np.cos(q), qd, eef_pos, self.target_pos, rel_vec], axis=0
        )
        return obs.astype(np.float32)

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[np.ndarray, dict[str, Any]]:
        super().reset(seed=seed)
        mujoco.mj_resetDataKeyframe(self.model, self.data, 0)

        # spec §5.2: Khởi tạo góc khớp từ q_home cộng nhiễu đều [-0.1, +0.1] rad
        noise = self.np_random.uniform(-0.1, 0.1, size=6)
        self.data.qpos[:6] = np.clip(Q_HOME + noise, JOINT_LOW, JOINT_HIGH)
        self.data.qvel[:6] = 0.0
        self.data.ctrl[:6] = self.data.qpos[:6]

        # Cho phép truyền target cố định qua options khi đánh giá quỹ đạo
        if options and "target_pos" in options:
            self.target_pos = np.array(options["target_pos"], dtype=np.float64)
        else:
            self.target_pos = self.np_random.uniform(TARGET_LOW, TARGET_HIGH)

        self.prev_action = np.zeros(6, dtype=np.float64)
        self.step_count = 0
        mujoco.mj_forward(self.model, self.data)

        dist = float(np.linalg.norm(self._get_eef_pos() - self.target_pos))
        return self._get_obs(), {"distance_m": dist, "is_success": dist < REACH_THRESHOLD}

    def step(
        self, action: np.ndarray
    ) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        act = np.clip(np.asarray(action, dtype=np.float64), -1.0, 1.0)

        # spec §4.3: u_t = clip(q_t + a_t * delta_q_max, q_min, q_max)
        target_q = np.clip(
            self.data.qpos[:6] + act * DELTA_Q_MAX, JOINT_LOW, JOINT_HIGH
        )
        self.data.ctrl[:6] = target_q

        for _ in range(FRAME_SKIP):
            mujoco.mj_step(self.model, self.data)

        self.step_count += 1
        eef_pos = self._get_eef_pos()
        dist = float(np.linalg.norm(eef_pos - self.target_pos))
        vel_norm = float(np.linalg.norm(self.data.qvel[:6]))
        action_norm_sq = float(np.sum(np.square(act)))
        jerk_norm_sq = float(np.sum(np.square(act - self.prev_action)))
        is_success = bool(dist < REACH_THRESHOLD)

        if self.reward_mode == "standard":
            # spec §4.4: Hàm thưởng đa mục tiêu chuẩn
            reward = (
                -W_DIST * dist
                - W_ACTION * action_norm_sq
                - W_SMOOTH * jerk_norm_sq
                + (R_BONUS if is_success else 0.0)
            )
        else:
            # spec §5.4: Kịch bản đối chứng Reward Hacking (thưởng vận tốc dương, bỏ phạt giật khớp)
            reward = -W_DIST * dist + 0.5 * vel_norm

        self.prev_action = act.copy()
        terminated = False
        truncated = bool(self.step_count >= self.max_episode_steps)

        info = {
            "distance_m": dist,
            "is_success": is_success,
            "joint_vel_norm": vel_norm,
            "jerk_norm_sq": jerk_norm_sq,
            "eef_pos": eef_pos.copy(),
            "target_pos": self.target_pos.copy(),
        }
        return self._get_obs(), float(reward), terminated, truncated, info
