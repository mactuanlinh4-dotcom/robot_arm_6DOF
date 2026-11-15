---
task_id: "EP01"
owner: "03_tech_demo"
next_dept: "04_media_prod"
status: "REVIEW_NEEDED"
version: "v1.0"
---

# [EP01] Demo Package — Huấn luyện SAC điều khiển Cánh tay Universal Robots UR5e (6 DOF) trong MuJoCo & ROS 2 Humble

> Contract c03 — Output của Phòng Kỹ thuật, Input của Phòng Media.
> Lưu tại: `03_tech_demo/EP01/EP01_demo_package.md` (cùng thư mục với mã nguồn & kết quả)

## 1. Tham chiếu Spec
- **Spec:** `02_rnd/EP01_spec.md` (version: v1.0, status: `APPROVED`)

## 2. Mô tả demo
Bộ demo hiện thực hóa trọn vẹn quy trình khép kín từ mô phỏng vật lý đến điều khiển thời gian thực trên cánh tay robot công nghiệp 6 bậc tự do **Universal Robots UR5e**:
1. Xây dựng môi trường chuẩn Gymnasium (`UR5eReachEnv`) nạp trực tiếp mô hình gốc `ur5e.xml` của Google DeepMind MuJoCo Menagerie (`nq=6, nv=6, nu=6, dt=0.002s, frame_skip=10 -> 50 Hz`), ánh xạ không gian quan sát 27 chiều ($\sin q, \cos q, \dot{q}, p_{\text{eef}}, p_{\text{target}}, \Delta p$) và hành động tương đối $\Delta q_{\max} = 0.05\text{ rad/step}$.
2. Thực nghiệm đối chứng trực tiếp trên GPU **NVIDIA GeForce RTX 2050** giữa hai thiết kế hàm thưởng:
   - **Kịch bản lỗi (*Reward Hacking*):** Thưởng vận tốc khớp dương mà không phạt độ giật ($\Delta a_t$).
   - **Kịch bản chuẩn (*Standard Anti-Jerk SAC*):** Hàm thưởng đa mục tiêu theo đúng `EP01_spec.md` §4.4.
3. Nhúng bộ trọng số mạng SAC đã huấn luyện (`ur5e_sac_standard.zip`) vào node **ROS 2 Humble** (`ur5e_sac_policy_node`) giao tiếp vòng kín thời gian thực ở tần số $50\text{ Hz}$ với node vật lý (`ur5e_mujoco_sim_node`) thông qua hai topic chuẩn công nghiệp `/joint_states` và `/ur5e_joint_trajectory_controller/joint_trajectory`.

## 3. Môi trường chạy
| Hạng mục | Giá trị thực tế đã kiểm chạy |
| :-- | :-- |
| Phần cứng / Nền tảng | Laptop Windows 11 + WSL2 Ubuntu 22.04 LTS \| GPU: **NVIDIA GeForce RTX 2050 (4GB VRAM, CUDA 13.0)** + Notebook Google Colab T4 GPU |
| Toolchain / Thư viện | Python `3.10.12`, MuJoCo `3.17.0`, Gymnasium `1.4.0`, PyTorch `2.14.1+cu130`, Stable-Baselines3 `2.9.2`, **ROS 2 Humble Hawksbill** (`rclpy`, `sensor_msgs`, `trajectory_msgs`) |
| Lệnh chạy huấn luyện & xuất đồ thị | `wsl -d Ubuntu-22.04 python3 /mnt/d/MTL_DF/EF01_robot_arm/03_tech_demo/EP01/sim/run_local_experiment.py` |
| Lệnh chạy kiểm chứng vòng kín ROS 2 | `wsl -d Ubuntu-22.04 bash -c "source /opt/ros/humble/setup.bash && python3 /mnt/d/MTL_DF/EF01_robot_arm/03_tech_demo/EP01/src/ros2_ur5e_sac_node.py"` |

## 4. Danh sách file
| File | Vai trò |
| :-- | :-- |
| `03_tech_demo/EP01/models/universal_robots_ur5e/ur5e.xml` | Mô hình MJCF gốc của cánh tay Universal Robots UR5e kèm 20 file mesh 3D `.obj` trong `assets/` |
| `03_tech_demo/EP01/src/ur5e_reach_env.py` | Môi trường Gymnasium `UR5eReachEnv` hỗ trợ cả `reward_mode="standard"` và `reward_mode="reward_hacking"` |
| `03_tech_demo/EP01/sim/run_local_experiment.py` | Script huấn luyện SAC trên GPU, đánh giá định lượng 20 episodes và xuất 3 biểu đồ PNG + JSON |
| `03_tech_demo/EP01/src/ros2_ur5e_sac_node.py` | Node ROS 2 Humble chạy vòng kín `/joint_states` $\leftrightarrow$ `/ur5e_joint_trajectory_controller/joint_trajectory` @ $50\text{ Hz}$ |
| `_bridge/colab_jobs/EP01/train_ur5e_sac_colab.ipynb` | Notebook Google Colab tự chứa để huấn luyện mở rộng $200{,}000\text{ steps}$ với 8 VecEnvs trên T4 GPU |
| `03_tech_demo/EP01/results/ur5e_sac_standard.zip` | Trọng số mạng Neural SAC (`MlpPolicy [256, 256]`) đã huấn luyện thực tế trên RTX 2050 |
| `03_tech_demo/EP01/results/metrics_summary.json` | Bảng số liệu kết quả huấn luyện & đánh giá thực tế |
| `03_tech_demo/EP01/results/ros2_closed_loop_log.json` | Log kiểm chứng độ trễ suy luận và sai số vòng kín trên ROS 2 Humble |
| `03_tech_demo/EP01/results/ep01_training_curves.png` | Biểu đồ đường cong hội tụ Episode Return & Sai số khoảng cách Euclid (mm) |
| `03_tech_demo/EP01/results/ep01_reward_hacking_vs_standard.png` | Biểu đồ đối chứng trực quan giữa *Reward Hacking* và *Standard SAC* |
| `03_tech_demo/EP01/results/ep01_3d_trajectory.png` | Biểu đồ quỹ đạo 3D của đầu gắp UR5e vươn tới 3 tọa độ mục tiêu khác nhau |
| `03_tech_demo/EP01/results/ep01_ros2_closed_loop.png` | Biểu đồ sai số khoảng cách và đáp ứng góc 6 khớp qua ROS 2 Humble Closed-Loop |

## 5. Kết quả & Bằng chứng
| Chỉ số đo đạc | Kỳ vọng (theo spec) | Thực tế đạt được | Bằng chứng (file) |
| :-- | :-- | :-- | :-- |
| Kiểm chuẩn Gymnasium API (`check_env`) | Không lỗi chuẩn giao diện | **PASS 100%** ($\mathcal{S} \in \mathbb{R}^{27}, \mathcal{A} \in [-1, 1]^6$) | `sim/run_local_experiment.py` |
| Sai số khoảng cách cuối Episode — Baseline ngẫu nhiên (20 Ep) | $\sim 250\text{ – }350\text{ mm}$ | **`265.90 ± 111.46 mm`** (Episode Return: `-144.67`) | `results/metrics_summary.json` |
| Sai số khoảng cách cuối Episode — *Reward Hacking* (12k steps) | Không hội tụ về đích do mải cày điểm vận tốc | **`266.14 ± 113.63 mm`** (Mục tiêu cố định: lệch **`403.09 mm`**, tỉ lệ chạm đích **`0.0%`**) | `results/ep01_reward_hacking_vs_standard.png` |
| Sai số khoảng cách cuối Episode — *Standard SAC* (40k steps, `353.5s` trên RTX 2050) | Giảm mạnh sai số, quỹ đạo mượt không giật | Trung bình 20 điểm ngẫu nhiên giảm từ `265.90 mm` xuống **`84.05 ± 29.67 mm`** (Min TB: **`70.76 mm`**); mục tiêu kiểm thử cố định giảm từ `392.23 mm` xuống **`47.85 mm`** (quỹ đạo #3 đạt **`40.1 mm`**) | `results/ep01_training_curves.png`, `results/ep01_3d_trajectory.png` |
| Độ giật hành động trung bình ($\|\Delta a_t\|_2^2$) | Thấp hơn đáng kể so với điều khiển ngẫu nhiên | Giảm **261 lần**: từ `3.9785` (ngẫu nhiên) xuống **`0.0152`** (Standard SAC) | `results/metrics_summary.json` |
| Tần số & Độ trễ suy luận vòng kín trên **ROS 2 Humble** (`150 messages` @ $50\text{ Hz}$) | Chu kỳ điều khiển $\le 20.0\text{ ms}$ ($50\text{ Hz}$), sai số giảm ổn định | Trao đổi đủ **`150/150` bản tin** `JointTrajectory`; độ trễ suy luận trung bình **`0.716 ms`** (nhanh hơn 28 lần ngưỡng $20\text{ ms}$); sai số đầu gắp giảm mượt từ **`392.23 mm` xuống `56.87 mm`** trong $3.0\text{ s}$ | `results/ros2_closed_loop_log.json`, `results/ep01_ros2_closed_loop.png` |

## 6. Empirical_Notes (khác biệt thực nghiệm vs lý thuyết)
Đây là 3 phát hiện thực nghiệm đắt giá rút ra từ quá trình chạy code thật, cung cấp chất liệu "wow" cho Phòng Media (`04_media_prod`) viết kịch bản:
1. **Cách AI "lách luật" trong kịch bản *Reward Hacking* tinh vi hơn tưởng tượng:**
   - Lý thuyết thường nghĩ khi thưởng vận tốc $+0.5 \|\dot{q}_t\|_2$, cánh tay sẽ vung loạn xạ với vận tốc cực đại. Nhưng thực tế trên `ur5e.xml`, do 3 khớp gốc có độ lợi giảm chấn nội tại rất lớn (`biasprm="0 -2000 -400"`) và hàm thưởng vẫn có thành phần phạt khoảng cách $-2.0 d_t$, mạng SAC khi bị *Reward Hacking* đã học một "mẹo lười biếng": nó giữ cánh tay trôi nhẹ quanh rìa vùng xuất phát với vận tốc nhỏ đều đặn (`0.065 rad/s`) và khóa cứng $\Delta a_t \approx 0$ để vừa ăn điểm vận tốc dương vừa không bị trôi quá xa làm phạt nặng thêm — kết quả là khoảng cách tới đích đứng im ở **`403.09 mm`** từ đầu đến cuối episode!
2. **Nút thắt "Pha tiếp cận thô (Coarse Reaching) vs. Pha tinh chỉnhミリ (Fine Positioning)" — Cầu nối hoàn hảo sang Tập 2 (World Model):**
   - Sau `40,000` bước huấn luyện nhanh (~6 phút trên RTX 2050), thuật toán Model-Free SAC đã giải quyết rất tốt **pha tiếp cận thô**: kéo đầu gắp từ khoảng cách `~392 mm` về vùng lân cận `40 – 84 mm` một cách cực kỳ êm ái (độ giật $\|\Delta a_t\|_2^2$ giảm 261 lần). Tuy nhiên, để ép đầu gắp chui lọt vào hình cầu thưởng nhỏ $\varepsilon_{\text{reach}} = 20\text{ mm}$ ở mọi góc không gian 3D, SAC (Model-Free) đòi hỏi khoảng `150,000 – 200,000` bước tương tác vật lý (đã chuẩn bị sẵn trong Notebook Colab `_bridge/colab_jobs/EP01/train_ur5e_sac_colab.ipynb`).
   - **Chất liệu kịch bản:** Đây chính là hạn chế bản chất của *Model-Free RL* (phải thử-sai trực tiếp ngoài môi trường thật hàng trăm nghìn lần mới tinh chỉnh xong vài cm cuối cùng), tạo ra **cliffhanger (câu hỏi bỏ lửng)** đắt giá ở cuối video để kéo khán giả sang xem **EP02 (World Model — DreamerV3)**!
3. **Sức mạnh của mạng MLP gọn nhẹ trong vòng kín ROS 2 Humble:**
   - Nhiều sinh viên sợ mạng Deep RL quá nặng không chạy nổi thời gian thực $50\text{ Hz}$ trên ROS 2. Thực nghiệm chứng minh kiến trúc MLP `[256, 256]` chỉ mất **`0.716 ms`** mỗi lần suy luận trong callback của `rclpy` (chỉ chiếm **3.5%** quỹ thời gian $20\text{ ms}$ của chu kỳ $50\text{ Hz}$), trừ bước khởi tạo đầu tiên (`20.841 ms` do PyTorch cấp phát bộ nhớ). Bài học kỹ thuật thực chiến: luôn chạy 1 bước *warm-up dummy inference* trong `__init__` của Node ROS 2 trước khi mở timer điều khiển thật!

## 7. Gợi ý cảnh quay cho Media
| Cảnh | Nội dung quay màn hình / đồ thị | File / Nguồn hiển thị |
| :-- | :-- | :-- |
| 1 (Hook 0:00–0:15) | Đặt cạnh nhau 2 đường cong trên biểu đồ đối chứng: Đường nét đứt màu đỏ (*Reward Hacking* đứng im ở `403 mm`) vs Đường màu xanh lá (*Standard SAC* lao thẳng từ `398 mm` xuống `47.8 mm`) | `03_tech_demo/EP01/results/ep01_reward_hacking_vs_standard.png` |
| 2 (Kiến thức nền & Spec) | Cận cảnh cấu hình `ur5e.xml` (6 khớp `shoulder_pan` đến `wrist_3`, `<site name="attachment_site"/>`) và sơ đồ vector quan sát 27 chiều trong code | `03_tech_demo/EP01/models/universal_robots_ur5e/ur5e.xml` & `03_tech_demo/EP01/src/ur5e_reach_env.py` |
| 3 (Quá trình Train GPU) | Biểu đồ quá trình hội tụ 40.000 bước trên RTX 2050 (Episode Return tăng từ `-210` lên `-35`, sai số giảm dần) + giới thiệu Notebook Colab 200k steps | `03_tech_demo/EP01/results/ep01_training_curves.png` & `_bridge/colab_jobs/EP01/train_ur5e_sac_colab.ipynb` |
| 4 (Kết quả Quỹ đạo 3D) | Đồ thị 3D ba quỹ đạo mượt mà của đầu gắp UR5e từ điểm Home vươn tới 3 ngôi sao mục tiêu ở các góc phần tư khác nhau | `03_tech_demo/EP01/results/ep01_3d_trajectory.png` |
| 5 (Triển khai ROS 2 Humble) | Terminal WSL2 chạy lệnh `ros2_ur5e_sac_node.py` báo `150/150 JointTrajectory messages` với độ trễ `0.716 ms` kèm đồ thị đáp ứng góc 6 khớp mượt mà | `03_tech_demo/EP01/results/ep01_ros2_closed_loop.png` & `03_tech_demo/EP01/results/ros2_closed_loop_log.json` |

## 8. Tự kiểm (Gate)
- [x] Code build/chạy không lỗi (`ur5e_reach_env.py`, `run_local_experiment.py`, `ros2_ur5e_sac_node.py` đều chạy thoát với `exit code 0`)
- [x] Có số liệu đầu ra thực tế (`metrics_summary.json`, `ros2_closed_loop_log.json` và 4 biểu đồ `.png` trong `results/`)
- [x] Mọi thông số dùng trong code khớp spec (`02_rnd/EP01_spec.md` v1.0)
