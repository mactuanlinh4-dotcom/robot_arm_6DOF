# DECISION LOG — Nhật ký quyết định đã chốt

> Agent phải đọc file này trước khi làm việc và không được làm trái các quyết định dưới đây.
> Muốn thay đổi một quyết định → ghi quyết định mới tham chiếu `Thay thế: Dxxx`.

| ID | Ngày | Quyết định | Lý do | Người chốt | Thay thế |
| :-- | :-- | :-- | :-- | :-- | :-- |
| D001 | 2026-11-13 | Phase 1 (tháng 1–2) tập trung xây uy tín, KHÔNG bán hàng | Ngách kỹ thuật cần bằng chứng năng lực trước | Giám đốc sản phẩm | — |
| D002 | 2026-11-13 | Các phòng ban giao tiếp qua file chuẩn hóa (contract) trên Git | Tránh mất ngữ cảnh, có lịch sử và khôi phục được | Giám đốc sản phẩm + Argon | — |
| D003 | 2026-11-13 | Kích hoạt 4 phòng 01–04 cho Phase 1; 05–07 chờ trong `_expansion_slots/` | Mở rộng tinh gọn theo phase | Giám đốc sản phẩm | — |
| D004 | 2026-11-13 | Hoàn thiện Base trước, viết System Prompt từng phòng sau | Cấu trúc ổn định thì prompt mới trỏ đúng đường dẫn | Giám đốc sản phẩm | — |
| D005 | 2026-11-13 | System Prompt mỗi phòng là workspace skill (`.agents/skills/dept-*`), có thêm `studio-orchestrator` điều phối | Antigravity nạp skill theo nhu cầu, không tốn ngữ cảnh khi không dùng | Giám đốc sản phẩm | — |
| D006 | 2026-11-13 | Thêm contract `c05_media_package.md` cho đầu ra Phòng Media | Đầu ra phòng 04 cần khuôn mẫu và bảng đối chiếu thông số | Giám đốc sản phẩm | — |
| D007 | 2026-11-13 | Ngân sách Google Flow mặc định ≤ 150 credits/tập; Veo 3.1 Quality tối đa 1 cảnh/tập | Quota 1.000 credits/tháng, ~4–5 tập/tháng | Giám đốc sản phẩm | — |
| D008 | 2026-11-13 | Công cụ web (Deep Research, Notebook, Colab, Flow) do Giám đốc thao tác; agent soạn yêu cầu và DỪNG chờ kết quả trong `_bridge/` | Agent trong Antigravity không truy cập trực tiếp các công cụ này | Giám đốc sản phẩm | — |
| D009 | 2026-11-14 | Ưu tiên chạy mô phỏng/code trực tiếp tại local terminal trong Antigravity; chỉ chuyển sang Colab khi tác vụ cần GPU/tính toán nặng | Giảm độ trễ, tiết kiệm thao tác mở web Colab, máy local đã có sẵn Python 3.13 | Giám đốc sản phẩm | — |
| D010 | 2026-11-14 | Dùng script `_scripts/watch_downloads.py` tự động nhặt video B-roll từ Flow vào `_bridge/flow_assets/` | Giảm thiểu thao tác đổi tên và copy-paste thủ công giữa web Flow và workspace | Giám đốc sản phẩm | — |
| D011 | 2026-11-15 | Chốt mẫu robot 6 DOF chuẩn cho toàn bộ chuỗi EP01–EP03 là **Universal Robots UR5e** (`universal_robots_ur5e` trong MuJoCo Menagerie) | Phổ biến nhất trong nghiên cứu lẫn công nghiệp, có sẵn mô hình MJCF XML chuẩn xác và gói ROS 2 chính thức | Giám đốc sản phẩm | — |
