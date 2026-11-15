---
task_id: "EPxx"
owner: "02_rnd"
next_dept: "03_tech_demo"
status: "DRAFT"
version: "v1.0"
---

# [EPxx] Tech Spec — <Tiêu đề>

> Contract c02 — Output của Phòng R&D, Input của Phòng Kỹ thuật & Phòng Media.
> Lưu tại: `02_rnd/EPxx_spec.md`
> Quy tắc: mọi thông số PHẢI có nguồn. Không có nguồn → ghi `CHƯA XÁC MINH` và liệt kê ở Mục 7.

## 1. Tham chiếu Brief
- **Brief:** `01_strategy/EPxx_brief.md` (version: vX.X)
- **Vấn đề cốt lõi:** <chép lại từ brief>

## 2. Kiến thức nền (tóm tắt)
<Giải thích khái niệm ngắn gọn, đủ cho Media viết kịch bản>

## 3. Thông số kỹ thuật
### 3.1 Phần cứng / Đối tượng
| Thành phần | Model / Phiên bản | Ghi chú | Nguồn |
| :-- | :-- | :-- | :-- |
| <MCU> | <STM32F103C8> | <...> | [S1] tr.xx |

### 3.2 Thông số cấu hình
| Tham số | Giá trị | Đơn vị | Sai số / Giới hạn | Nguồn |
| :-- | :-- | :-- | :-- | :-- |
| <Clock> | <72> | MHz | <...> | [S1] mục x.y |

### 3.3 Thanh ghi / Giao thức / API (nếu có)
| Thanh ghi / Lệnh | Địa chỉ / Mã | Bit / Trường | Ý nghĩa | Nguồn |
| :-- | :-- | :-- | :-- | :-- |

## 4. Công thức & Mô hình
- <Công thức> — giải thích biến, đơn vị — Nguồn: [Sx]

## 5. Điều kiện biên & giả định cho demo/mô phỏng
- <Điều kiện đầu, giới hạn, tham số mô phỏng>

## 6. Sai lầm thường gặp (chất liệu cho nội dung)
1. <...>

## 7. Điểm chưa xác minh / Rủi ro
- <Thông số chưa có nguồn, mâu thuẫn giữa các tài liệu>

## 8. Nguồn tham khảo
- [S1] <Tên tài liệu, phiên bản, URL / file trong `_bridge/to_notebook/`>
