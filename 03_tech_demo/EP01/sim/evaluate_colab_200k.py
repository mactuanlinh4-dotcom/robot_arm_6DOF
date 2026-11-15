"""Đánh giá và sinh biểu đồ quỹ đạo 3D từ checkpoint ur5e_sac_colab_200k.zip (train trên Colab Tesla T4)."""
from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from stable_baselines3 import SAC

EP01_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = EP01_DIR / "src"
RESULTS_DIR = EP01_DIR / "results"
sys.path.insert(0, str(SRC_DIR))

from ur5e_reach_env import UR5eReachEnv  # noqa: E402


def load_sac_cross_python(model_zip_path: Path, device: str = "cpu") -> SAC:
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


def rollout(model: SAC, target_pos: np.ndarray, seed: int = 7) -> dict[str, np.ndarray]:
    env = UR5eReachEnv(reward_mode="standard")
    obs, _ = env.reset(seed=seed, options={"target_pos": target_pos})
    eef_traj = [env._get_eef_pos()]
    dists_mm = [float(np.linalg.norm(eef_traj[0] - target_pos)) * 1000.0]
    vels = [0.0]

    for _ in range(env.max_episode_steps):
        action, _ = model.predict(obs, deterministic=True)
        obs, _, term, trunc, info = env.step(action)
        eef_traj.append(info["eef_pos"])
        dists_mm.append(info["distance_m"] * 1000.0)
        vels.append(info["joint_vel_norm"])
        if term or trunc:
            break

    return {
        "eef_traj": np.array(eef_traj),
        "dists_mm": np.array(dists_mm),
        "vels": np.array(vels),
        "target_pos": target_pos,
    }


def main() -> int:
    colab_model = load_sac_cross_python(RESULTS_DIR / "ur5e_sac_colab_200k.zip", device="cpu")
    local_40k_model = load_sac_cross_python(RESULTS_DIR / "ur5e_sac_standard.zip", device="cpu")

    targets_3d = [
        np.array([0.25, 0.45, 0.42]),
        np.array([-0.28, 0.42, 0.35]),
        np.array([0.05, 0.55, 0.52]),
    ]
    colors = ["#2563eb", "#16a34a", "#d97706"]

    fig = plt.figure(figsize=(8.8, 6.6), dpi=160)
    ax3d = fig.add_subplot(111, projection="3d")
    traj_errors = []
    for idx, (tgt, col) in enumerate(zip(targets_3d, colors), start=1):
        r = rollout(colab_model, tgt, seed=10 + idx)
        traj = r["eef_traj"]
        final_err = float(r["dists_mm"][-1])
        min_err = float(np.min(r["dists_mm"]))
        traj_errors.append({"target": tgt.tolist(), "final_mm": round(final_err, 2), "min_mm": round(min_err, 2)})
        ax3d.plot(
            traj[:, 0], traj[:, 1], traj[:, 2],
            color=col, linewidth=2.4,
            label=f"Quỹ đạo #{idx} (Sai số cuối: {final_err:.1f} mm | Min: {min_err:.1f} mm)",
        )
        ax3d.scatter([tgt[0]], [tgt[1]], [tgt[2]], color=col, marker="*", s=170, edgecolor="black")
        if idx == 1:
            ax3d.scatter([traj[0, 0]], [traj[0, 1]], [traj[0, 2]], color="#111827", marker="o", s=80, label="Vị trí Home EEF")

    ax3d.set_title(
        "Mô phỏng MuJoCo 3.17 — Quỹ đạo 3D Đầu gắp UR5e (Model Colab Tesla T4 — 200k Steps)",
        fontsize=11,
        fontweight="bold",
    )
    ax3d.set_xlabel("Trục X (m)")
    ax3d.set_ylabel("Trục Y (m)")
    ax3d.set_zlabel("Trục Z (m)")
    ax3d.legend(loc="upper left", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "ep01_3d_trajectory.png")
    plt.close(fig)

    fixed_target = np.array([0.25, 0.45, 0.42])
    r_200k = rollout(colab_model, fixed_target, seed=7)
    r_40k = rollout(local_40k_model, fixed_target, seed=7)
    print("Colab 200k trajectories:", json.dumps(traj_errors, ensure_ascii=False))
    print(
        f"Fixed target [0.25, 0.45, 0.42]: Local 40k final={r_40k['dists_mm'][-1]:.2f}mm "
        f"vs Colab 200k final={r_200k['dists_mm'][-1]:.2f}mm (min={np.min(r_200k['dists_mm']):.2f}mm)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
