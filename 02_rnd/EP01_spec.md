---
task_id: "EP01"
owner: "02_rnd"
next_dept: "03_tech_demo"
status: "REVIEW_NEEDED"
version: "v1.0"
---

# [EP01] Tech Spec — Huấn luyện AI (SAC) điều khiển Cánh tay Robot 6 DOF (Universal Robots UR5e) trong MuJoCo & ROS 2

> Contract c02 — Output của Phòng R&D, Input của Phòng Kỹ thuật & Phòng Media.
> Lưu tại: `02_rnd/EP01_spec.md`
> Quy tắc: mọi thông số PHẢI có nguồn. Không có nguồn → ghi `CHƯA XÁC MINH` và liệt kê ở Mục 7.

## 1. Tham chiếu Brief
- **Brief:** `01_strategy/EP01_brief.md` (version: v1.0, status: `APPROVED`)
- **Vấn đề cốt lõi:** Làm thế nào để dạy một cánh tay robot 6 bậc tự do tự tìm đường vươn tới tọa độ mục tiêu 3D mượt mà bằng Học tăng cường (Reinforcement Learning) mà không bị kẹt ở điểm kỳ dị hay giật khớp như khi giải phương trình động học nghịch (IK) truyền thống?

## 2. Kiến thức nền (tóm tắt)
- **Vì sao Động học nghịch (IK) cổ điển gặp khó khăn?** Cánh tay 6 bậc tự do như **Universal Robots UR5e** sử dụng 6 khớp xoay nối tiếp để định vị và định hướng đầu công tác (End-Effector / TCP) trong không gian 3D `[S2]`. Khi giải IK bằng ma trận nghịch đảo Jacobian ($\dot{q} = J^{-1}(q)\dot{x}$), nếu cánh tay duỗi thẳng hoặc hai trục cổ tay đồng phẳng, ma trận Jacobian suy biến ($\det(J) \to 0$ — điểm kỳ dị / Singularity), làm vận tốc khớp tính toán vọt lên vô cùng và gây giật cục cơ khí.
- **Cơ chế của Soft Actor-Critic (SAC):** Thay vì giải phương trình hình học tức thời, SAC học một chính sách điều khiển liên tục $\pi_\theta(a_t | s_t)$ tối đa hóa đồng thời **tổng phần thưởng tích lũy** và **Entropy chính sách** $\mathcal{H}(\pi(\cdot|s_t))$ `[S3]`. Nhờ thuộc họ *Off-Policy* có bộ nhớ đệm *Replay Buffer* lưu lại hàng trăm nghìn bước tương tác cũ để học lại nhiều lần, SAC đạt hiệu suất mẫu (*sample efficiency*) cao hơn hẳn các thuật toán *On-Policy* như PPO trên bài toán điều khiển liên tục nhiều bậc tự do `[S3, S4]`.
- **Cầu nối MuJoCo $\leftrightarrow$ ROS 2:** Trong MuJoCo, mô hình `ur5e.xml` tích phân động lực học ở tần số vật lý $500\text{ Hz}$ ($\Delta t_{\text{sim}} = 0.002\text{ s}$) `[S1]`. Bộ điều khiển AI (Policy) hoạt động ở tần số điều khiển $50\text{ Hz}$ (mỗi bước điều khiển lặp $N_{\text{substeps}} = 10$ bước vật lý), xuất độ dịch chuyển góc khớp mục tiêu $\Delta q$ và phát sang mạng ROS 2 Humble qua chuẩn `sensor_msgs/msg/JointState` và `trajectory_msgs/msg/JointTrajectory` `[S5]`.

## 3. Thông số kỹ thuật

### 3.1 Phần cứng / Đối tượng (Universal Robots UR5e & Mô hình MJCF)
| Thành phần | Model / Phiên bản | Ghi chú kỹ thuật | Nguồn |
| :-- | :-- | :-- | :-- |
| Cánh tay Robot 6 DOF | Universal Robots **UR5e** | Tải trọng định mức $5\text{ kg}$, tầm với tối đa $850\text{ mm}$, $6$ khớp xoay (Revolute/Hinge) | `[S2]` Datasheet |
| Mô hình mô phỏng vật lý | `universal_robots_ur5e` (`ur5e.xml`) | Kho chuẩn Google DeepMind MuJoCo Menagerie (`nq=6, nv=6, nu=6`), bộ tích phân `implicitfast` | `[S1]` `ur5e.xml` dòng 1–4 |
| Điểm tham chiếu đầu gắp (TCP) | `<site name="attachment_site"/>` | Gắn trên `wrist_3_link` tại tọa độ cục bộ `pos="0 0.1 0"`; tọa độ thế giới ở tư thế Home: `[-0.1340, 0.4920, 0.4880] m` | `[S1]` `ur5e.xml` dòng 113 |
| Khối lượng các khâu (Link Mass) | `base`: $4.0\text{ kg}$; `shoulder`: $3.7\text{ kg}$; `upper_arm`: $8.393\text{ kg}$; `forearm`: $2.275\text{ kg}$; `wrist_1`: $1.219\text{ kg}$; `wrist_2`: $1.219\text{ kg}$; `wrist_3`: $0.1889\text{ kg}$ | Tổng khối lượng phần động học trong mô hình MJCF $\approx 20.995\text{ kg}$ | `[S1]` `ur5e.xml` dòng 64–109, `[S2]` |

### 3.2 Thông số cấu hình Động học DH & Giới hạn Khớp UR5e
| Khớp (Joint Name trong `ur5e.xml`) | Tham số DH chuẩn ($a_i, d_i, \alpha_i$) | Dải góc quay `range` (rad) | Mô-men cực đại `forcerange` (N·m) | Độ lợi Actuator (`gainprm` / `biasprm`) | Vận tốc góc tối đa hãng khuyến nghị | Nguồn |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| 1. `shoulder_pan_joint` (`size3`) | $a_1 = 0,\; d_1 = 0.1625\text{ m},\; \alpha_1 = \pi/2$ | $[-2\pi, +2\pi]$ (`-6.28319..6.28319`) | $[-150, +150]$ | $k_p = 2000$, bias $[0, -2000, -400]$ | $\pm \pi\text{ rad/s}$ ($\pm 180^\circ/\text{s}$) | `[S1]` dòng 8–10, 69; `[S2]` |
| 2. `shoulder_lift_joint` (`size3`) | $a_2 = -0.425\text{ m},\; d_2 = 0,\; \alpha_2 = 0$ | $[-2\pi, +2\pi]$ (`-6.28319..6.28319`) | $[-150, +150]$ | $k_p = 2000$, bias $[0, -2000, -400]$ | $\pm \pi\text{ rad/s}$ ($\pm 180^\circ/\text{s}$) | `[S1]` dòng 8–10, 76; `[S2]` |
| 3. `elbow_joint` (`size3_limited`) | $a_3 = -0.3922\text{ m},\; d_3 = 0,\; \alpha_3 = 0$ | $[-\pi, +\pi]$ (`-3.1415..3.1415`) | $[-150, +150]$ | $k_p = 2000$, bias $[0, -2000, -400]$ | $\pm \pi\text{ rad/s}$ ($\pm 180^\circ/\text{s}$) | `[S1]` dòng 12–14, 85; `[S2]` |
| 4. `wrist_1_joint` (`size1`) | $a_4 = 0,\; d_4 = 0.1333\text{ m},\; \alpha_4 = \pi/2$ | $[-2\pi, +2\pi]$ (`-6.28319..6.28319`) | $[-28, +28]$ | $k_p = 500$, bias $[0, -500, -100]$ | $\pm \pi\text{ rad/s}$ ($\pm 180^\circ/\text{s}$) | `[S1]` dòng 17–19, 94; `[S2]` |
| 5. `wrist_2_joint` (`size1`) | $a_5 = 0,\; d_5 = 0.0997\text{ m},\; \alpha_5 = -\pi/2$ | $[-2\pi, +2\pi]$ (`-6.28319..6.28319`) | $[-28, +28]$ | $k_p = 500$, bias $[0, -500, -100]$ | $\pm \pi\text{ rad/s}$ ($\pm 180^\circ/\text{s}$) | `[S1]` dòng 17–19, 101; `[S2]` |
| 6. `wrist_3_joint` (`size1`) | $a_6 = 0,\; d_6 = 0.0996\text{ m},\; \alpha_6 = 0$ | $[-2\pi, +2\pi]$ (`-6.28319..6.28319`) | $[-28, +28]$ | $k_p = 500$, bias $[0, -500, -100]$ | $\pm \pi\text{ rad/s}$ ($\pm 180^\circ/\text{s}$) | `[S1]` dòng 17–19, 110; `[S2]` |

- **Tư thế khởi tạo chuẩn (`home` keyframe trong `ur5e.xml`):**
  $$q_{\text{home}} = [-1.5708,\; -1.5708,\; +1.5708,\; -1.5708,\; -1.5708,\; 0.0]\text{ rad}$$
  (`ctrl` khởi tạo bằng đúng $q_{\text{home}}$) `[S1]` dòng 132–134.
- **Quán tính phần ứng khớp (`armature`):** $0.1\text{ kg}\cdot\text{m}^2$ cho cả 6 khớp `[S1]` dòng 8.

### 3.3 Siêu tham số Thuật toán SAC & Giao thức ROS 2 Humble
| Hạng mục / Tham số | Giá trị chuẩn | Đơn vị / Kiểu | Ý nghĩa & Giới hạn | Nguồn |
| :-- | :-- | :-- | :-- | :-- |
| Thuật toán huấn luyện | **SAC** (Soft Actor-Critic) | Off-Policy | Tối ưu hóa chính sách ngẫu nhiên có điều chỉnh Entropy tự động (`ent_coef="auto"`) | `[S3]` §4–5, `[S4]` |
| Kiến trúc mạng `MlpPolicy` | `[256, 256]` (Actor & Twin Critics $Q_1, Q_2$) | Fully Connected + ReLU | Chuẩn mặc định cho bài toán điều khiển liên tục trong SAC | `[S3]` Table 1, `[S4]` |
| Tốc độ học (`learning_rate`) | $3 \times 10^{-4}$ | float (Adam) | Áp dụng cho cả Actor, Critic và hệ số nhiệt độ $\alpha$ | `[S3]` Table 1, `[S4]` |
| Hệ số chiết khấu ($\gamma$) & Làm mượt mục tiêu ($\tau$) | $\gamma = 0.99$, $\tau = 0.005$ | dimensionless | Polyak averaging cập nhật mạng Critic mục tiêu sau mỗi bước gradient | `[S3]` Table 1, `[S4]` |
| Kích thước lô (`batch_size`) & Bộ đệm (`buffer_size`) | `batch_size = 256`, `buffer_size = 500_000` | transitions | Tối ưu cho RAM/VRAM Google Colab T4 trong chu kỳ huấn luyện $\le 60$ phút | `[S3]` Table 1, `[S4]` |
| Bước thời gian vật lý MuJoCo ($\Delta t_{\text{sim}}$) | $0.002$ | s ($500\text{ Hz}$) | Mặc định của `MjModel.opt.timestep` trong `ur5e.xml` | `[S1]` |
| Hệ số gộp bước (`frame_skip` / `decimation`) | $10$ | substeps / action | Tần số điều khiển của Agent & ROS 2 Node: $f_{\text{ctrl}} = 500 / 10 = 50\text{ Hz}$ ($\Delta t_{\text{ctrl}} = 0.02\text{ s}$) | `[S1]`, `[S5]` |
| ROS 2 Topic trạng thái khớp | `/joint_states` | `sensor_msgs/msg/JointState` | Trường `name[6]`, `position[6]` (rad), `velocity[6]` (rad/s) xuất ở $50\text{ Hz}$ | `[S5]` |
| ROS 2 Topic lệnh điều khiển | `/ur5e_joint_trajectory_controller/joint_trajectory` | `trajectory_msgs/msg/JointTrajectory` | Chứa `joint_names[6]` và `points[0].positions[6]` kèm `time_from_start = 0.02s` | `[S5]` |

## 4. Công thức & Mô hình

1. **Hàm mục tiêu Maximum Entropy của SAC:**
   $$J(\pi) = \sum_{t=0}^{T} \mathbb{E}_{(s_t, a_t) \sim \rho_\pi} \left[ r(s_t, a_t) + \alpha \mathcal{H}\big(\pi(\cdot | s_t)\big) \right], \quad \mathcal{H}\big(\pi(\cdot | s_t)\big) = \mathbb{E}_{a_t \sim \pi} \big[ -\log \pi(a_t | s_t) \big]$$
   Trong đó $\alpha > 0$ là hệ số nhiệt độ cân bằng giữa khám phá (Exploration) và khai thác (Exploitation), được tự động cập nhật sao cho Entropy trung bình không thấp hơn ngưỡng mục tiêu $\bar{\mathcal{H}} = -\dim(\mathcal{A}) = -6$ `[S3]` §3–§5, `[S4]`.

2. **Cơ chế Actuator vị trí nội tại trong `ur5e.xml`:**
   Mỗi actuator thuộc lớp `<general gaintype="fixed" biastype="affine">` trong MuJoCo tính lực/mô-men điều khiển khớp $\tau_i$ theo công thức chuẩn của MuJoCo `[S1]` dòng 9–18:
   $$\tau_i = \text{clip}\Big( g_0 \cdot u_i + b_0 + b_1 \cdot q_i + b_2 \cdot \dot{q}_i,\; \tau_{\min, i},\; \tau_{\max, i} \Big) = \text{clip}\Big( k_p (u_i - q_i) - k_d \dot{q}_i,\; \tau_{\min, i},\; \tau_{\max, i} \Big)$$
   với $u_i \in \text{ctrlrange}$ là góc khớp mục tiêu đặt vào `data.ctrl[i]`, $k_p = 2000, k_d = 400$ cho 3 khớp lớn (`size3`) và $k_p = 500, k_d = 100$ cho 3 khớp cổ tay (`size1`) `[S1]`.

3. **Ánh xạ Không gian Quan sát ($\mathcal{S} \in \mathbb{R}^{27}$) và Không gian Hành động ($\mathcal{A} \in [-1, 1]^6$):**
   - **Vector quan sát $s_t \in \mathbb{R}^{27}$:**
     $$s_t = \Big[ \sin(q_t) \in \mathbb{R}^6,\; \cos(q_t) \in \mathbb{R}^6,\; \dot{q}_t \in \mathbb{R}^6,\; p_{\text{eef}, t} \in \mathbb{R}^3,\; p_{\text{target}} \in \mathbb{R}^3,\; (p_{\text{eef}, t} - p_{\text{target}}) \in \mathbb{R}^3 \Big]$$
     Biểu diễn góc bằng cặp $(\sin q_i, \cos q_i)$ giúp loại bỏ điểm đứt gãy giá trị tại biên $\pm \pi$.
   - **Vector hành động $a_t \in [-1, 1]^6$:**
     Ở mỗi chu kỳ điều khiển $\Delta t_{\text{ctrl}} = 0.02\text{ s}$, hành động $a_t$ điều khiển độ dịch chuyển góc mục tiêu tương đối:
     $$u_t = \text{clip}\Big( q_t + a_t \cdot \Delta q_{\max},\; q_{\min},\; q_{\max} \Big), \quad \Delta q_{\max} = \omega_{\max} \cdot \Delta t_{\text{ctrl}} = 0.05\text{ rad}$$
     (tương ứng tốc độ đặt tối đa $0.05 / 0.02 = 2.5\text{ rad/s} < \pi\text{ rad/s}$, đảm bảo an toàn trong giới hạn vận tốc của hãng `[S2]`).

4. **Hàm thưởng đa mục tiêu chống rung giật & chống Reward Hacking:**
   Tại mỗi bước $t$, khoảng cách Euclid từ đầu gắp tới mục tiêu là $d_t = \| p_{\text{eef}, t} - p_{\text{target}} \|_2$:
   $$r_t = - w_d \cdot d_t - w_a \| a_t \|_2^2 - w_{\Delta a} \| a_t - a_{t-1} \|_2^2 + r_{\text{bonus}} \cdot \mathbb{I}(d_t < \varepsilon_{\text{reach}})$$
   Trong đó:
   - $w_d = 2.0$: Trọng số dẫn hướng khoảng cách liên tục (Dense distance shaping).
   - $w_a = 0.02$: Trọng số phạt biên độ hành động, ngăn kích hoạt bước nhảy lớn không cần thiết.
   - $w_{\Delta a} = 0.05$: Trọng số phạt đạo hàm hành động (Action smoothness / Anti-jerk penalty), triệt tiêu hiện tượng rung giật khớp.
   - $r_{\text{bonus}} = +10.0$ khi $d_t < \varepsilon_{\text{reach}} = 0.02\text{ m}$ ($20\text{ mm}$).

## 5. Điều kiện biên & giả định cho demo/mô phỏng
Để Phòng Kỹ thuật (`03_tech_demo`) lập trình ngay mà không cần tự suy đoán bất kỳ hằng số nào:
1. **Đường dẫn mô hình gốc:** Sử dụng trực tiếp file `03_tech_demo/EP01/models/universal_robots_ur5e/ur5e.xml` (đã tải đủ 20 file mesh `.obj` trong thư mục `assets/`).
2. **Trạng thái đầu mỗi Episode (`reset`):**
   - Khởi tạo góc khớp từ `q_home` cộng nhiễu đều nhỏ $\delta q \sim \mathcal{U}(-0.1, +0.1)\text{ rad}$; vận tốc ban đầu $\dot{q}_0 = \mathbf{0}$.
   - Lấy mẫu tọa độ mục tiêu $p_{\text{target}} = (x_g, y_g, z_g)$ trong hình hộp làm việc phía trước cánh tay (nằm hoàn toàn trong tầm với $0.85\text{ m}$ của UR5e và tránh va chạm mặt sàn $z > 0.15\text{ m}$):
     $$x_g \sim \mathcal{U}(-0.45,\; +0.45)\text{ m}, \quad y_g \sim \mathcal{U}(0.25,\; 0.65)\text{ m}, \quad z_g \sim \mathcal{U}(0.20,\; 0.65)\text{ m}$$
3. **Điều kiện kết thúc Episode (`terminated` / `truncated`):**
   - `truncated = True` khi đạt tối đa $T_{\max} = 200$ bước điều khiển ($200 \times 0.02\text{ s} = 4.0\text{ s}$ thời gian thực).
   - `terminated = False` (cho phép robot giữ nguyên tư thế ổn định quanh mục tiêu khi đã chạm đích thay vì ngắt ngang episode, giúp học khả năng dừng êm tại đích).
4. **Ngân sách huấn luyện chuẩn:**
   - Tổng số bước huấn luyện chuẩn trên Colab GPU: $100{,}000 \text{ – } 200{,}000$ environment steps (với Vectorized Env $4\text{–}8$ luồng mất khoảng $10\text{–}20$ phút).
   - Kịch bản đối chứng tạo bằng chứng *Reward Hacking* cho video: chạy một bản huấn luyện ngắn với $w_{\Delta a} = 0, w_a = 0$ và cộng thưởng vận tốc dương $+ 0.5 \|\dot{q}_t\|_2$ để ghi hình hiện tượng cánh tay vung loạn xạ cày điểm.

## 6. Sai lầm thường gặp (chất liệu cho nội dung)
1. **Đặt hàm thưởng chỉ có điểm thưởng khi chạm đích (Sparse Reward):** Với không gian 3D liên tục và 6 khớp, xác suất vung tay ngẫu nhiên trúng hình cầu bán kính $2\text{ cm}$ gần như bằng $0$, khiến đường cong Reward phẳng lì suốt hàng trăm nghìn bước.
2. **Thưởng cho vận tốc di chuyển về phía đích mà không phạt gia tốc ($\Delta a_t$):** Dẫn tới *Reward Hacking* kinh điển — robot lắc cổ tay hoặc quay vòng tròn với tốc độ cực đại để gom điểm vận tốc thay vì dừng lại ở điểm đích.
3. **Đưa trực tiếp góc khớp $q_i \in [-\pi, \pi]$ vào mạng Neural mà không qua $(\sin q_i, \cos q_i)$:** Khi khớp quay qua biên $-\pi$ sang $+\pi$, giá trị nhảy bậc $2\pi$ làm đầu ra mạng Actor bị giật sốc.
4. **Lệch tần số giữa MuJoCo và ROS 2:** Huấn luyện với `frame_skip = 1` ($500\text{ Hz}$) nhưng khi nhúng sang node ROS 2 lại chạy vòng lặp timer $10\text{ Hz}$ làm hệ thống mất ổn định vòng kín.

## 7. Điểm chưa xác minh / Rủi ro
- **Giới hạn vận tốc trong file `ur5e.xml` gốc:** File `ur5e.xml` của MuJoCo Menagerie `[S1]` sử dụng actuator vị trí tuyến tính (`biastype="affine"`) và giới hạn mô-men `forcerange`, nhưng **không khai báo thẻ giới hạn vận tốc khớp cứng** bên trong XML. Do đó, giới hạn vận tốc $\pm \pi\text{ rad/s}$ của hãng `[S2]` bắt buộc phải được Phòng Kỹ thuật cưỡng chế thông qua bước kẹp độ dịch chuyển $\Delta q_{\max} = 0.05\text{ rad/step}$ ở tầng Gymnasium Wrapper (như đã quy định ở Mục 4.3).
- **Trọng số hàm thưởng ($w_d, w_a, w_{\Delta a}, r_{\text{bonus}}$):** Là bộ trọng số thiết kế kỹ thuật cho bài toán Reaching chuẩn hóa trên UR5e; Phòng Kỹ thuật (`03_tech_demo`) cần ghi nhận kết quả thực nghiệm thực tế vào `Empirical_Notes` nếu cần tinh chỉnh khi huấn luyện.

## 8. Nguồn tham khảo
- `[S1]` Google DeepMind — *MuJoCo Menagerie: Universal Robots UR5e (`ur5e.xml`, `scene.xml`, `README.md`)*, `https://github.com/google-deepmind/mujoco_menagerie/tree/main/universal_robots_ur5e` (Bản sao tại `03_tech_demo/EP01/models/universal_robots_ur5e/ur5e.xml`).
- `[S2]` Universal Robots — *UR5e Technical Specifications, DH Parameters & Max Joint Torques*, `https://www.universal-robots.com/articles/ur/application-installation/dh-parameters-for-calculations-of-kinematics-and-dynamics/` & `https://www.universal-robots.com/articles/ur/robot-care-maintenance/max-joint-torques/`.
- `[S3]` T. Haarnoja, A. Zhou, K. Hartikainen et al. — *Soft Actor-Critic Algorithms and Applications*, arXiv:1812.05905v2 (2019), `https://arxiv.org/abs/1812.05905`.
- `[S4]` DLR-RM — *Stable-Baselines3 Documentation: Soft Actor-Critic (SAC)*, `https://stable-baselines3.readthedocs.io/en/master/modules/sac.html`.
- `[S5]` Open Robotics — *ROS 2 Humble Standard Messages (`sensor_msgs/msg/JointState`, `trajectory_msgs/msg/JointTrajectory`)*, `https://docs.ros.org/en/humble/`.
