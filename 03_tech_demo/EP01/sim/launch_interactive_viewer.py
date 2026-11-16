"""Mở cửa sổ 3D tương tác trực tiếp (Interactive MuJoCo Viewer) của cánh tay UR5e chạy model Colab 200k.

Dùng khi bạn muốn tự xoay góc camera 3D bằng chuột và bấm quay màn hình bằng OBS Studio:
    wsl -d Ubuntu-22.04 python3 /mnt/d/MTL_DF/EF01_robot_arm/03_tech_demo/EP01/sim/launch_interactive_viewer.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import mujoco
import mujoco.viewer
import numpy as np

EP01_DIR = Path(__file__).resolve().parent.parent
SIM_DIR = EP01_DIR / "sim"
RESULTS_DIR = EP01_DIR / "results"
sys.path.insert(0, str(SIM_DIR))

from render_mujoco_videos import MuJoCoSceneRecorder, load_sac_cross_python  # noqa: E402


def main() -> int:
    model_path = RESULTS_DIR / "ur5e_sac_colab_200k.zip"
    policy = load_sac_cross_python(model_path, device="cpu")
    rec = MuJoCoSceneRecorder()

    targets = [
        np.array([0.25, 0.45, 0.42]),
        np.array([-0.28, 0.42, 0.35]),
        np.array([0.05, 0.55, 0.52]),
        np.array([0.32, 0.35, 0.50]),
    ]

    print("=== ĐANG MỞ CỬA SỔ 3D MUJOCO VIEWER (Nhấn ESC hoặc đóng cửa sổ để thoát) ===")
    with mujoco.viewer.launch_passive(rec.model, rec.data) as viewer:
        t_idx = 0
        while viewer.is_running():
            tgt = targets[t_idx % len(targets)]
            t_idx += 1
            obs = rec.reset_arm(tgt, noise_seed=t_idx)
            for _ in range(200):
                if not viewer.is_running():
                    break
                t0 = time.perf_counter()
                action, _ = policy.predict(obs, deterministic=True)
                obs, _, _ = rec.step_physics(action)
                viewer.sync()
                elapsed = time.perf_counter() - t0
                if elapsed < 0.02:
                    time.sleep(0.02 - elapsed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
