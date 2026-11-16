# Bộ Prompt Google Flow B-roll — EP01 (Universal Robots UR5e SAC)

> **Hướng dẫn Bước 6 dành cho Giám đốc Sản phẩm:**
> 1. Mở Google Flow trên trình duyệt, chọn model **Gemini Omni Flash 1.2** (5 giây/clip, upscale 1080p miễn phí).
> 2. Lần lượt copy 4 prompt bên dưới để render 4 cảnh B-roll (tổng cộng chỉ tốn `~60 / 150 credits`).
> 3. Bấm tải 4 video về máy, sau đó chạy lệnh:
>    `python _scripts/watch_downloads.py --task EP01 --once`
>    Script sẽ tự động đổi tên thành `EP01_broll_01..04.mp4` và đưa vào `_bridge/flow_assets/EP01/`.

### Prompt 1 — Dùng ở Video dài (`00:00–00:05`) & Short 1 (`0–3s`)
```plaintext
Cinematic close-up of a sleek blue and silver 6-DOF industrial robotic arm (Universal Robots UR5e style) in a modern dark robotics laboratory, subtle volumetric blue lighting, shallow depth of field, smooth precision movement towards a glowing holographic target point, 4k photorealistic.
```

### Prompt 2 — Dùng ở Video dài (`00:18–00:30`)
```plaintext
Technical visualization of a 6-axis robotic arm surrounded by faint glowing 3D Cartesian coordinate axes (X, Y, Z) and mathematical Jacobian matrix wireframe overlays in a clean high-tech engineering lab, camera slowly orbiting the wrist joints, 1080p upscale.
```

### Prompt 3 — Dùng ở Video dài (`06:20–06:35` — Cầu nối sang Tập 2 World Model)
```plaintext
Futuristic split visual: on one side a physical robotic arm in a lab, on the other side a translucent glowing blue neural network wireframe of the same robotic arm simulating multiple ghost trajectories in parallel inside an AI imagination space, cinematic lighting.
```

### Prompt 4 — Dùng ở Video dài (`07:05–07:25` — Cảnh kết & CTA)
```plaintext
Wide angle shot of a robotics engineer's workstation with dual monitors displaying 3D robot simulation and green convergence graphs, a blue 6-DOF robot arm standing on the test bench in the background, warm ambient key light and cool cyan rim light.
```
