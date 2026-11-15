# Contract c04 — Phiếu Feedback (Feedback Ticket)

> Dùng khi phòng nhận phát hiện input thiếu/sai, hoặc cần phòng khác sửa đổi.
> Ghi phiếu (append) vào cuối `_bus/FEEDBACK_LOG.md`. Số phiếu tăng dần, không tái sử dụng.

## Khuôn mẫu

```markdown
### [TICKET-NNN] EPxx - <Tóm tắt vấn đề>
- **Từ phòng:** <dept gửi> -> **Gửi trả:** <dept nhận>
- **File liên quan:** `<đường dẫn file>` (version: vX.X)
- **Mức độ:** BLOCKING | MAJOR | MINOR
- **Vấn đề cụ thể:** <mục nào, thiếu/sai gì>
- **Yêu cầu đầu ra:** <cần bổ sung gì, tăng version lên bao nhiêu>
- **Ngày mở:** YYYY-MM-DD
- **Trạng thái:** OPEN
- **Phản hồi xử lý:** <phòng nhận ghi khi đóng phiếu>
```

## Mức độ
| Mức | Ý nghĩa |
| :-- | :-- |
| `BLOCKING` | Dừng thực thi, phòng gửi không thể tiếp tục |
| `MAJOR` | Có thể làm tiếp một phần, nhưng phải sửa trước khi APPROVED |
| `MINOR` | Góp ý cải thiện, không chặn bàn giao |

## Vòng đời trạng thái
`OPEN` → `IN_PROGRESS` → `RESOLVED` (phòng nguồn sửa xong) → `CLOSED` (phòng gửi xác nhận)
Hoặc `OPEN` → `REJECTED` (phòng nhận phản biện, ghi lý do và ghi quyết định vào `DECISION_LOG.md`).

## Quy tắc
1. Khi mở phiếu: đổi `status` của file liên quan thành `REVISION_REQUESTED`.
2. Khi xử lý xong: tăng `version` file, đổi `status` về `REVIEW_NEEDED`, phiếu → `RESOLVED`.
3. Không xoá phiếu cũ — đây là lịch sử học hỏi của hệ thống.
