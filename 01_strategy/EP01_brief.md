---
task_id: "EP01"
owner: "01_strategy"
next_dept: "02_rnd"
status: "APPROVED"
version: "v1.0"
---

# [EP01] Brief — Huấn luyện AI (Reinforcement Learning) điều khiển Cánh tay Robot 6 DOF (Universal Robots UR5e) trong MuJoCo & ROS 2

> Contract c01 — Output của Ban Chiến lược, Input của Phòng R&D.
> Lưu tại: `01_strategy/EP01_brief.md`

## 1. Đối tượng người xem
- **Chân dung:** Sinh viên năm 3–4 và kỹ sư trẻ ngành Cơ điện tử, Robotics, Tự động hóa, Điều khiển tự động và AI ứng dụng; đã biết cơ bản về Python, từng nghe tới hoặc đang làm đồ án với ROS 2 và cánh tay robot.
- **Trình độ giả định:** Trung cấp (hiểu khái niệm bậc tự do DOF và điều khiển khớp, nhưng chưa nắm rõ quy trình khép kín từ huấn luyện Reinforcement Learning trên đám mây đến triển khai vào node ROS 2).
- **Nền tảng chính:** YouTube (Video dài 6–8 phút làm trụ cột uy tín) + YouTube Shorts / Facebook Reels / TikTok (3 clip ngắn kéo traffic tự nhiên).

## 2. Vấn đề cốt lõi (chỉ 1)
Làm thế nào để dạy một cánh tay robot 6 bậc tự do tự tìm đường vươn tới tọa độ mục tiêu 3D mượt mà bằng Học tăng cường (Reinforcement Learning) mà không bị kẹt ở điểm kỳ dị hay giật khớp như khi giải phương trình động học nghịch (IK) truyền thống?

## 3. Thông điệp chính (Key takeaway)
Reinforcement Learning không chỉ là lý thuyết trên giấy: nếu thiết kế đúng không gian quan sát và hàm thưởng chống rung giật trong MuJoCo, bạn có thể huấn luyện mô hình trên Google Colab và nhúng thẳng bộ não AI đó vào một node ROS 2 chuẩn công nghiệp để điều khiển robot.

## 4. Mục tiêu demo
- **Demo chứng minh điều gì:** Cánh tay robot 6 DOF từ trạng thái ngẫu nhiên ban đầu (vung tay hỗn loạn hoặc mắc bẫy Reward Hacking) sau khi huấn luyện hội tụ có thể di chuyển đầu gắp (End-Effector) bám trúng các điểm mục tiêu 3D ngẫu nhiên một cách mượt mà, đồng thời nhận lệnh và xuất quỹ đạo qua kiến trúc topic của ROS 2.
- **Loại demo:** Mô phỏng vật lý trong MuJoCo (Gymnasium API) + Huấn luyện GPU trên Google Colab + Chạy node suy luận (Inference Node) trên ROS 2 Humble (WSL2 Ubuntu 22.04).
- **Bằng chứng đầu ra mong muốn:**
  1. Video quay màn hình so sánh trực quan 2 giai đoạn: Trước huấn luyện / khi bị lỗi Reward Hacking vs Sau khi hội tụ mượt mà trong MuJoCo.
  2. Đồ thị đường cong hội tụ thực tế (Reward Curve & Sai số khoảng cách Euclid theo số bước huấn luyện) trích xuất từ log huấn luyện Colab.
  3. Màn hình terminal / đồ thị xác nhận node ROS 2 Humble đang đọc trạng thái khớp và xuất lệnh điều khiển thời gian thực từ mô hình đã huấn luyện.

## 5. Từ khóa & SEO
- **Từ khóa chính:** Reinforcement Learning Robot Arm ROS 2 MuJoCo
- **Từ khóa phụ:** Điều khiển cánh tay robot 6 bậc tự do, Học tăng cường Robotics, MuJoCo Gymnasium Python, ROS 2 Humble điều khiển robot, Soft Actor Critic Robot Arm.

## 6. Định dạng đầu ra
- [x] Video dài (5–8 phút) trên YouTube (CTA Phase 1: Follow kênh, bình luận câu hỏi kỹ thuật, lưu video để đón xem Tập 2 về World Model — tuyệt đối không chèn CTA bán hàng).
- [x] 3 clip ngắn (45–60s) cho Shorts / Reels / TikTok.
- [x] Bài viết phân tích kỹ thuật kèm hình ảnh đồ thị trên Facebook.

## 7. Câu hỏi nghiên cứu gửi R&D
1. Với mẫu cánh tay robot 6 DOF đã chốt là **Universal Robots UR5e** (sử dụng mô hình chuẩn `universal_robots_ur5e` trong kho MuJoCo Menagerie xuyên suốt cả 3 tập EP01–EP03), bảng thông số động học DH (Denavit-Hartenberg) và giới hạn vật lý từng khớp (góc quay, vận tốc góc tối đa, mô-men cực đại, dải lực điều khiển actuator trong `ur5e.xml`) từ tài liệu gốc của hãng Universal Robots và MuJoCo Menagerie là gì?
2. Giữa các thuật toán RL cho không gian hành động liên tục (SAC, PPO, TD3), thuật toán nào tối ưu nhất về hiệu suất mẫu (sample efficiency) cho bài toán vươn tới điểm đích 3D (Reaching task) của robot 6 DOF trong ngân sách huấn luyện ngắn trên Google Colab, và cấu trúc siêu tham số chuẩn từ bài báo gốc là gì?
3. Thành phần toán học của Không gian quan sát (Observation Space), Không gian hành động (Action Space) và Hàm thưởng (Reward Function) cần thiết kế cụ thể ra sao để: (a) tránh gián đoạn góc quay, (b) triệt tiêu hiện tượng rung giật khớp (jerkiness), và (c) ngăn chặn hành vi lách luật (Reward Hacking)?
4. Chuẩn giao tiếp giữa bộ suy luận AI (Policy Inference) và ROS 2 Humble cần sử dụng loại message/topic nào và tần số lấy mẫu bao nhiêu để đồng bộ với bước thời gian vật lý (timestep/decimation) trong MuJoCo?

## 8. Ràng buộc & phạm vi
- **Trong phạm vi:** Bài toán điều khiển đầu cuối cánh tay 6 DOF vươn tới tọa độ mục tiêu 3D ngẫu nhiên (3D Target Reaching) trong không gian làm việc; huấn luyện trên Google Colab; chạy kiểm chứng mô phỏng MuJoCo kết hợp node ROS 2 Humble trên máy local (WSL2).
- **Ngoài phạm vi:** Chưa xử lý bài toán kẹp gắp vật thể biến dạng phức tạp (Grasping/Manipulation có ma sát trượt phức tạp), chưa dùng cảm biến hình ảnh camera RGB-D đầu vào, và chưa triển khai lên mạch phần cứng robot thật ở tập này (chỉ dừng ở Sim-to-ROS 2).
- **Ràng buộc chuỗi (Series Continuity):** Toàn bộ mô hình robot 6 DOF và giao diện môi trường được chọn ở EP01 bắt buộc phải tái sử dụng được nguyên vẹn cho EP02 (World Model) và EP03 (So sánh đối đầu).
- **Ngân sách thời gian demo:** Tổng thời gian chạy huấn luyện trên Colab không quá 60 phút; tổng thời gian chuẩn bị code & chạy demo trong khung ~3 giờ cuối tuần.
- **Hạn chót:** 2026-11-22
