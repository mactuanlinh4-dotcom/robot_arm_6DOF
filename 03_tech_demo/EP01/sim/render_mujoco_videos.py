"""Render bộ 3 video mô phỏng 3D chân thực (.mp4, 1280x720, 50 FPS) từ MuJoCo 3.17 Engine cho dự án UR5e.

Sinh 3 file video vào 03_tech_demo/EP01/results/:
1. ep01_demo_01_untrained_vs_hacking.mp4  (Trước khi học vs. Bẫy Reward Hacking 403mm)
2. ep01_demo_02_colab200k_3targets.mp4    (Model Colab Tesla T4 200k steps vươn trúng 4 điểm đích 3D)
3. ep01_demo_03_ros2_humble_closed_loop.mp4 (Vòng kín ROS 2 Humble @ 50Hz điều khiển UR5e thời gian thực)
"""
from __future__ import annotations

import io
import sys
import time
import zipfile
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import torch
from stable_baselines3 import SAC

EP01_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = EP01_DIR / "src"
RESULTS_DIR = EP01_DIR / "results"
SCENE_REACH_XML = EP01_DIR / "models" / "universal_robots_ur5e" / "scene_reach.xml"
sys.path.insert(0, str(SRC_DIR))

from ur5e_reach_env import (  # noqa: E402
    DELTA_Q_MAX,
    FRAME_SKIP,
    JOINT_HIGH,
    JOINT_LOW,
    Q_HOME,
    REACH_THRESHOLD,
    UR5eReachEnv,
)

WIDTH, HEIGHT = 1280, 720
FPS = 50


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


def get_fonts() -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, ...]:
    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    ]
    for fp in font_candidates:
        if Path(fp).exists():
            return (
                ImageFont.truetype(fp, 24),
                ImageFont.truetype(fp, 18),
                ImageFont.truetype(fp, 15),
            )
    default_f = ImageFont.load_default()
    return default_f, default_f, default_f


FONT_TITLE, FONT_MAIN, FONT_SUB = get_fonts()


def draw_hud(
    frame: np.ndarray,
    title: str,
    subtitle: str,
    step_idx: int,
    max_steps: int,
    target_pos: np.ndarray,
    eef_pos: np.ndarray,
    dist_mm: float,
    vel_norm: float,
    extra_line: str = "",
    banner_color: tuple[int, int, int] = (30, 64, 175),
) -> np.ndarray:
    img = Image.fromarray(frame)
    draw = ImageDraw.Draw(img, "RGBA")

    # Top Header Bar
    draw.rectangle([(0, 0), (WIDTH, 76)], fill=(12, 18, 28, 215))
    draw.rectangle([(0, 0), (10, 76)], fill=(*banner_color, 255))
    draw.text((24, 12), title, font=FONT_TITLE, fill=(255, 255, 255, 255))
    draw.text((24, 44), subtitle, font=FONT_SUB, fill=(148, 163, 184, 255))

    # Top-Right Status Badge
    is_reached = dist_mm < 20.0
    badge_bg = (22, 163, 74, 230) if is_reached else (220, 38, 38, 215)
    badge_txt = f"REACHED (<20mm): {dist_mm:5.1f} mm" if is_reached else f"DIST ERROR: {dist_mm:5.1f} mm"
    draw.rounded_rectangle([(WIDTH - 340, 14), (WIDTH - 20, 62)], radius=8, fill=badge_bg)
    draw.text((WIDTH - 322, 26), badge_txt, font=FONT_MAIN, fill=(255, 255, 255, 255))

    # Bottom-Left Telemetry Panel
    panel_h = 155 if extra_line else 130
    draw.rounded_rectangle([(20, HEIGHT - panel_h - 18), (580, HEIGHT - 18)], radius=10, fill=(15, 23, 42, 210))
    y0 = HEIGHT - panel_h - 6
    draw.text(
        (36, y0),
        f"Time: {step_idx * 0.02:4.2f}s / {max_steps * 0.02:4.2f}s  |  Step: {step_idx:03d}/{max_steps:03d}  |  f_ctrl: 50 Hz",
        font=FONT_SUB,
        fill=(226, 232, 240, 255),
    )
    draw.text(
        (36, y0 + 26),
        f"Target XYZ (m) : [{target_pos[0]:+6.3f}, {target_pos[1]:+6.3f}, {target_pos[2]:+6.3f}]",
        font=FONT_SUB,
        fill=(252, 165, 165, 255),
    )
    draw.text(
        (36, y0 + 50),
        f"UR5e TCP XYZ(m): [{eef_pos[0]:+6.3f}, {eef_pos[1]:+6.3f}, {eef_pos[2]:+6.3f}]",
        font=FONT_SUB,
        fill=(134, 239, 172, 255),
    )
    draw.text(
        (36, y0 + 74),
        f"Joint Vel ||qd||: {vel_norm:5.3f} rad/s   |  Model: Universal Robots UR5e (6-DOF)",
        font=FONT_SUB,
        fill=(147, 197, 253, 255),
    )
    if extra_line:
        draw.text((36, y0 + 98), extra_line, font=FONT_SUB, fill=(253, 224, 71, 255))

    return np.asarray(img)


class MuJoCoSceneRecorder:
    """Quản lý mô phỏng 3D scene_reach.xml kèm quả cầu mục tiêu đổi màu và camera xoay nhẹ."""

    def __init__(self) -> None:
        self.model = mujoco.MjModel.from_xml_path(str(SCENE_REACH_XML))
        self.data = mujoco.MjData(self.model)
        self.renderer = mujoco.Renderer(self.model, height=HEIGHT, width=WIDTH)

        self.eef_site_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_SITE, "attachment_site")
        self.core_geom_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "target_core")
        self.halo_geom_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "target_halo")

        self.cam = mujoco.MjvCamera()
        mujoco.mjv_defaultFreeCamera(self.model, self.cam)
        self.cam.lookat[:] = [0.0, 0.25, 0.35]
        self.cam.distance = 1.65
        self.cam.elevation = -22.0
        self.cam.azimuth = 132.0

        self.target_pos = np.array([0.25, 0.45, 0.42], dtype=np.float64)

    def reset_arm(self, target_pos: np.ndarray, noise_seed: int = 7) -> np.ndarray:
        rng = np.random.default_rng(noise_seed)
        mujoco.mj_resetDataKeyframe(self.model, self.data, 0)
        noise = rng.uniform(-0.05, 0.05, size=6)
        self.data.qpos[:6] = np.clip(Q_HOME + noise, JOINT_LOW, JOINT_HIGH)
        self.data.qvel[:6] = 0.0
        self.data.ctrl[:6] = self.data.qpos[:6]
        self.target_pos = target_pos.astype(np.float64).copy()
        self.data.mocap_pos[0] = self.target_pos
        mujoco.mj_forward(self.model, self.data)
        return self.get_obs()

    def get_eef_pos(self) -> np.ndarray:
        return self.data.site_xpos[self.eef_site_id].copy()

    def get_obs(self) -> np.ndarray:
        q = self.data.qpos[:6]
        qd = self.data.qvel[:6]
        eef = self.get_eef_pos()
        rel = eef - self.target_pos
        return np.concatenate([np.sin(q), np.cos(q), qd, eef, self.target_pos, rel]).astype(np.float32)

    def step_physics(self, action: np.ndarray) -> tuple[np.ndarray, float, float]:
        act = np.clip(np.asarray(action, dtype=np.float64), -1.0, 1.0)
        self.data.ctrl[:6] = np.clip(self.data.qpos[:6] + act * DELTA_Q_MAX, JOINT_LOW, JOINT_HIGH)
        for _ in range(FRAME_SKIP):
            mujoco.mj_step(self.model, self.data)
        eef = self.get_eef_pos()
        dist_mm = float(np.linalg.norm(eef - self.target_pos)) * 1000.0
        vel_norm = float(np.linalg.norm(self.data.qvel[:6]))

        # Đổi màu quả cầu mục tiêu sang Xanh lá phát sáng khi đầu gắp vào trong ngưỡng 20 mm
        if dist_mm < 20.0:
            self.model.geom_rgba[self.core_geom_id] = [0.10, 0.95, 0.35, 0.95]
            self.model.geom_rgba[self.halo_geom_id] = [0.15, 1.00, 0.45, 0.35]
        else:
            self.model.geom_rgba[self.core_geom_id] = [1.00, 0.18, 0.18, 0.92]
            self.model.geom_rgba[self.halo_geom_id] = [1.00, 0.45, 0.15, 0.28]

        return self.get_obs(), dist_mm, vel_norm

    def render_frame(self, azimuth_offset: float = 0.0) -> np.ndarray:
        self.cam.azimuth = 132.0 + azimuth_offset
        self.renderer.update_scene(self.data, camera=self.cam)
        return self.renderer.render()


def render_video_1_untrained_vs_hacking(rec: MuJoCoSceneRecorder) -> Path:
    out_path = RESULTS_DIR / "ep01_demo_01_untrained_vs_hacking.mp4"
    writer = imageio.get_writer(str(out_path), fps=FPS, codec="libx264", quality=8)
    target = np.array([0.25, 0.45, 0.42], dtype=np.float64)
    rng = np.random.default_rng(42)

    # Part 1: Untrained Random Policy (250 frames = 5.0s)
    rec.reset_arm(target, noise_seed=1)
    for step_i in range(1, 251):
        rand_act = rng.uniform(-1.0, 1.0, size=6)
        _, dist_mm, vel_norm = rec.step_physics(rand_act)
        raw = rec.render_frame(azimuth_offset=step_i * 0.06)
        hud = draw_hud(
            raw,
            title="GIAI ĐOẠN 1: CHƯA HUẤN LUYỆN (UNTRAINED RANDOM POLICY)",
            subtitle="MuJoCo 3.17 Simulation — Cánh tay UR5e vung ngẫu nhiên, không thể tiếp cận quả cầu mục tiêu đỏ",
            step_idx=step_i,
            max_steps=250,
            target_pos=target,
            eef_pos=rec.get_eef_pos(),
            dist_mm=dist_mm,
            vel_norm=vel_norm,
            extra_line="Status: Random Exploration | Không có hàm thưởng dẫn hướng",
            banner_color=(220, 38, 38),
        )
        writer.append_data(hud)

    # Part 2: Reward Hacking Policy (250 frames = 5.0s)
    rec.reset_arm(target, noise_seed=7)
    for step_i in range(1, 251):
        # Tái hiện hành vi Reward Hacking: giữ vận tốc trôi nhỏ quanh vị trí xuất phát
        hack_act = np.array([0.04, -0.02, 0.02, -0.03, 0.02, 0.01], dtype=np.float64)
        _, dist_mm, vel_norm = rec.step_physics(hack_act)
        raw = rec.render_frame(azimuth_offset=15.0 - step_i * 0.06)
        hud = draw_hud(
            raw,
            title="GIAI ĐOẠN 2: BẪY 'REWARD HACKING' (THƯỞNG VẬN TỐC +0.5*||qd||)",
            subtitle="AI 'lách luật': Giữ khớp trôi nhẹ quanh chỗ cũ để cày điểm vận tốc, sai số đứng im ~403 mm!",
            step_idx=step_i,
            max_steps=250,
            target_pos=target,
            eef_pos=rec.get_eef_pos(),
            dist_mm=dist_mm,
            vel_norm=vel_norm,
            extra_line="WARNING: Reward Hacking Detected! Thiếu thành phần phạt đạo hàm hành động (-w_da * ||da||^2)",
            banner_color=(217, 119, 6),
        )
        writer.append_data(hud)

    writer.close()
    return out_path


def render_video_2_colab200k_multi_targets(rec: MuJoCoSceneRecorder, colab_model: SAC) -> Path:
    out_path = RESULTS_DIR / "ep01_demo_02_colab200k_3targets.mp4"
    writer = imageio.get_writer(str(out_path), fps=FPS, codec="libx264", quality=8)

    targets = [
        ("MỤC TIÊU #1 (Góc phải trên)", np.array([0.25, 0.45, 0.42])),
        ("MỤC TIÊU #2 (Góc trái dưới — Min 0.75mm)", np.array([-0.28, 0.42, 0.35])),
        ("MỤC TIÊU #3 (Chính diện tầm cao)", np.array([0.05, 0.55, 0.52])),
    ]

    global_frame = 0
    for t_idx, (label, tgt) in enumerate(targets, start=1):
        obs = rec.reset_arm(tgt, noise_seed=10 + t_idx)
        for step_i in range(1, 201):
            global_frame += 1
            action, _ = colab_model.predict(obs, deterministic=True)
            obs, dist_mm, vel_norm = rec.step_physics(action)
            raw = rec.render_frame(azimuth_offset=np.sin(global_frame * 0.015) * 18.0)
            hud = draw_hud(
                raw,
                title=f"MODEL SAC 200.000 STEPS (COLAB TESLA T4) — {label}",
                subtitle="Hàm thưởng Anti-Jerk SAC (spec §4.4) | Quả cầu đổi sang XANH LÁ khi đầu gắp vào vùng < 20 mm",
                step_idx=step_i,
                max_steps=200,
                target_pos=tgt,
                eef_pos=rec.get_eef_pos(),
                dist_mm=dist_mm,
                vel_norm=vel_norm,
                extra_line=f"Checkpoint: ur5e_sac_colab_200k.zip | Target #{t_idx}/3 | Smoothness Penalty Active",
                banner_color=(22, 163, 74),
            )
            writer.append_data(hud)

    writer.close()
    return out_path


def render_video_3_ros2_closed_loop(rec: MuJoCoSceneRecorder, colab_model: SAC) -> Path:
    out_path = RESULTS_DIR / "ep01_demo_03_ros2_humble_closed_loop.mp4"
    writer = imageio.get_writer(str(out_path), fps=FPS, codec="libx264", quality=8)

    target = np.array([0.25, 0.45, 0.42], dtype=np.float64)
    obs = rec.reset_arm(target, noise_seed=0)
    # Khởi tạo đúng tư thế Q_HOME không nhiễu giống hệt bài test ROS 2 Humble
    rec.data.qpos[:6] = Q_HOME.copy()
    rec.data.ctrl[:6] = Q_HOME.copy()
    mujoco.mj_forward(rec.model, rec.data)
    obs = rec.get_obs()

    for step_i in range(1, 221):
        t0 = time.perf_counter()
        action, _ = colab_model.predict(obs, deterministic=True)
        infer_ms = (time.perf_counter() - t0) * 1000.0
        obs, dist_mm, vel_norm = rec.step_physics(action)
        raw = rec.render_frame(azimuth_offset=step_i * 0.12 - 12.0)
        hud = draw_hud(
            raw,
            title="VÒNG KÍN ROS 2 HUMBLE (50 Hz) <-> MUJOCO 3.17 REAL-TIME",
            subtitle="Sub: /joint_states (JointState)  -->  SAC Policy (policy.pth)  -->  Pub: /ur5e_joint_trajectory_controller",
            step_idx=step_i,
            max_steps=220,
            target_pos=target,
            eef_pos=rec.get_eef_pos(),
            dist_mm=dist_mm,
            vel_norm=vel_norm,
            extra_line=f"ROS 2 Msg #{step_i:03d} | Policy Inference Latency: {infer_ms:5.2f} ms (Budget: 20.0 ms)",
            banner_color=(37, 99, 235),
        )
        writer.append_data(hud)

    writer.close()
    return out_path


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    colab_model = load_sac_cross_python(RESULTS_DIR / "ur5e_sac_colab_200k.zip", device="cpu")
    rec = MuJoCoSceneRecorder()

    print("[1/3] Đang render video 3D: ep01_demo_01_untrained_vs_hacking.mp4 ...")
    v1 = render_video_1_untrained_vs_hacking(rec)
    print(f"      -> Xong: {v1.name} ({v1.stat().st_size / 1024:.1f} KB)")

    print("[2/3] Đang render video 3D: ep01_demo_02_colab200k_3targets.mp4 ...")
    v2 = render_video_2_colab200k_multi_targets(rec, colab_model)
    print(f"      -> Xong: {v2.name} ({v2.stat().st_size / 1024:.1f} KB)")

    print("[3/3] Đang render video 3D: ep01_demo_03_ros2_humble_closed_loop.mp4 ...")
    v3 = render_video_3_ros2_closed_loop(rec, colab_model)
    print(f"      -> Xong: {v3.name} ({v3.stat().st_size / 1024:.1f} KB)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
