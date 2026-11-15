# Yêu cầu Nghiên cứu & Chất liệu Gemini Notebook — EP01

> File này phục vụ 2 mục đích:
> 1. Lưu vết truy vấn R&D chuẩn hóa cho `EP01`.
> 2. Nếu Giám đốc sản phẩm muốn xuất **Audio Overview (Podcast 2 host)** trên web Gemini Notebook (NotebookLM) để lấy cảm hứng viết Hook kịch bản (theo quyết định `D008`/`D009`), có thể nạp trực tiếp các nguồn trong `sources.md` và dùng bộ câu hỏi bên dưới.

## 1. Tài liệu đã thu thập tự động về máy Local
Phòng `02_rnd` đã tải trực tiếp bộ mô hình gốc `universal_robots_ur5e` từ kho **Google DeepMind MuJoCo Menagerie** về:
- `03_tech_demo/EP01/models/universal_robots_ur5e/ur5e.xml`
- `03_tech_demo/EP01/models/universal_robots_ur5e/scene.xml`
- `03_tech_demo/EP01/models/universal_robots_ur5e/assets/*.obj` (20 file mesh 3D)

## 2. Prompt gợi ý cho Gemini Notebook (Tùy chọn khi cần tạo Podcast Audio Overview)
Nếu mở NotebookLM, bạn có thể dán URL bài báo SAC (`https://arxiv.org/pdf/1812.05905`) cùng file `02_rnd/EP01_spec.md` và đặt lệnh cho Audio Overview:
```plaintext
Hãy thảo luận dưới góc nhìn của hai kỹ sư Robotics thực chiến:
1. Tại sao giải bài toán điều khiển cánh tay 6 bậc UR5e bằng phương trình Inverse Kinematics cổ điển lại hay gặp ác mộng ở điểm kỳ dị (Singularity), và thuật toán Soft Actor-Critic (SAC) giải quyết vấn đề đó bằng cơ chế Maximum Entropy như thế nào?
2. Những cú lừa hài hước (Reward Hacking) nào thường xảy ra khi mới huấn luyện cánh tay robot trong MuJoCo nếu quên phạt độ giật khớp (Action Smoothness Penalty)?
```
