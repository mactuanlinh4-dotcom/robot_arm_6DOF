# Hướng dẫn chạy Job Google Colab — EP01 (UR5e SAC)

1. Mở [Google Colab](https://colab.research.google.com/) và tải lên file `_bridge/colab_jobs/EP01/train_ur5e_sac_colab.ipynb`.
2. Chọn `Runtime -> Change runtime type -> T4 GPU`.
3. Bấm `Runtime -> Run all` (tự động tải `universal_robots_ur5e` từ MuJoCo Menagerie và huấn luyện 200.000 steps với 8 VecEnvs).
4. Tải file `ur5e_sac_colab_200k.zip` về đặt tại `03_tech_demo/EP01/results/` nếu muốn thay thế bản checkpoint đã huấn luyện sẵn trên GPU local RTX 2050 (`ur5e_sac_standard.zip`).
