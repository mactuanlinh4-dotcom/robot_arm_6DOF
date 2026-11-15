# GEMINI.md — Hiến pháp vận hành AI Studio

> File này là luật chung cho MỌI agent làm việc trong workspace `ai-studio-base`.
> Khi bắt đầu bất kỳ phiên làm việc nào, agent phải đọc file này trước tiên.

## 1. Mô hình tổ chức

Workspace vận hành như một công ty nội dung kỹ thuật tinh gọn, các phòng ban giao tiếp **qua file** (không qua hội thoại tự do).

| Mã | Phòng ban | Công cụ chính | Phase kích hoạt |
| :-- | :-- | :-- | :-- |
| `01_strategy` | Ban Chiến lược & Kiến trúc | Gemini 4 Argon + Giám đốc sản phẩm (người dùng) | Phase 1 |
| `02_rnd` | Phòng R&D & Chuẩn hóa Tri thức | Deep Research + Gemini Notebook | Phase 1 |
| `03_tech_demo` | Phòng Kỹ thuật & Demo | Antigravity (Hydrogen) + Google Colab | Phase 1 |
| `04_media_prod` | Phòng Sản xuất Nội dung & Media | Hydrogen + Google Flow | Phase 1 |
| `05_growth_community` | Phòng Tăng trưởng & Cộng đồng | Hydrogen + GitHub / Facebook Group | Phase 2 (chờ trong `_expansion_slots/`) |
| `06_digital_products` | Phòng Sản phẩm Số & Hạ tầng Bán hàng | Firebase Studio + Argon/Hydrogen + Gumroad | Phase 3 (chờ trong `_expansion_slots/`) |
| `07_data_automation` | Phòng Dữ liệu & Tự động hóa | Colab + Google Cloud Credits | Phase 4 (chờ trong `_expansion_slots/`) |

**Luồng chuẩn (Phase 1):**

```
01_strategy ──c01_brief──▶ 02_rnd ──c02_tech_spec──▶ 03_tech_demo ──c03_demo_package──▶ 04_media_prod ──c05_media_package──▶ Giám đốc
      ▲                       ▲                            │                                  │
      └───────────────────────┴──── c04_feedback_ticket (_bus/FEEDBACK_LOG.md) ◀──────────────┘
```

**System Prompt các phòng ban (Antigravity workspace skills — `.agents/skills/`):**

| Vai | Skill | Khi nào dùng |
| :-- | :-- | :-- |
| Điều phối viên | `studio-orchestrator` | "Chạy pipeline", "tiếp tục EPxx", "studio status" — tự chọn phòng ban kế tiếp |
| 01_strategy | `dept-01-strategy` | Backlog ý tưởng, viết brief, phân xử |
| 02_rnd | `dept-02-rnd` | Yêu cầu nghiên cứu, tech spec có trích dẫn |
| 03_tech_demo | `dept-03-tech-demo` | Code/mô phỏng, demo package |
| 04_media_prod | `dept-04-media-prod` | Kịch bản, B-roll, SEO, media package |

Mỗi thư mục phòng ban có `GEMINI.md` riêng nhắc agent kích hoạt đúng skill khi làm việc trong thư mục đó.

## 2. Luật bắt buộc

### Điều 1 — Đọc trước khi làm
Trước khi bắt đầu, agent phải đọc theo thứ tự:
1. `GEMINI.md` (file này)
2. `_bus/FEEDBACK_LOG.md` → xử lý mọi phiếu `OPEN` gửi cho phòng mình **trước** khi làm việc mới.
3. `_bus/DECISION_LOG.md` → không hỏi lại / không làm trái các quyết định đã chốt.
4. `_bus/BOARD.md` → xác định task đang ở đâu.
5. `README.md` của phòng ban mình (Input / Output / Gate).

### Điều 2 — Chỉ làm việc trong phạm vi phòng mình
- Mỗi phòng chỉ **ghi** vào thư mục của mình và vào `_bus/`.
- Được **đọc** output của phòng trước, **không được sửa** file của phòng khác. Muốn sửa → mở phiếu feedback.

### Điều 3 — Output phải khớp Contract
- Mọi file bàn giao phải theo đúng khuôn mẫu trong `_contracts/` (giữ nguyên tiêu đề mục, không xoá mục; mục không áp dụng ghi `N/A` kèm lý do).
- Mọi file bàn giao phải mở đầu bằng YAML frontmatter:

```yaml
---
task_id: "EP01"
owner: "02_rnd"
next_dept: "03_tech_demo"
status: "DRAFT"   # DRAFT -> REVIEW_NEEDED -> REVISION_REQUESTED -> APPROVED
version: "v1.0"
---
```

- Quy ước đặt tên: `EPxx_<loại>.md` (vd. `EP01_brief.md`, `EP01_spec.md`); sản phẩm nhiều file đặt trong thư mục con `EPxx/`.

### Điều 4 — Cấm suy đoán
- **Tuyệt đối không bịa** thông số kỹ thuật, địa chỉ thanh ghi, công thức, số liệu, trích dẫn.
- Thiếu dữ liệu → dừng phần bị ảnh hưởng, mở phiếu `BLOCKING` gửi phòng trước.
- Mọi thông số trong `02_rnd` phải có nguồn (datasheet, chuẩn, tài liệu) kèm số trang/mục.

### Điều 5 — Vòng lặp Feedback
1. **Pull Check:** phòng nhận kiểm tra input có đủ để làm không.
2. **Reject & Ticket:** thiếu/sai → đổi `status` file nguồn thành `REVISION_REQUESTED`, ghi phiếu vào `_bus/FEEDBACK_LOG.md` theo mẫu `_contracts/c04_feedback_ticket.md`.
3. **Patch & Re-verify:** phòng nguồn sửa file, tăng `version` (v1.0 → v1.1), đổi phiếu thành `RESOLVED`, đổi `status` về `REVIEW_NEEDED`.
4. **Feedback xuôi dòng:** kết quả thực nghiệm khác lý thuyết → ghi vào mục `Empirical_Notes` của demo package để Media khai thác.
5. Chỉ phòng nhận (hoặc Giám đốc sản phẩm) mới được đổi `status` sang `APPROVED`.

### Điều 6 — Ghi nhận quyết định
Mọi quyết định kỹ thuật/chiến lược đã chốt phải ghi vào `_bus/DECISION_LOG.md`.

### Điều 7 — Kết thúc phiên
Trước khi kết thúc mỗi công đoạn:
1. Cập nhật `_bus/BOARD.md`.
2. Chạy `python _scripts/gatekeeper.py` và xử lý mọi `[LỖI]`.
3. Commit Git với message dạng: `<dept>(<task_id>): <mô tả>` — vd. `02_rnd(EP01): add spec v1.1`.

### Điều 8 — Cầu nối công cụ web (`_bridge/`)
- `_bridge/to_notebook/`: tài liệu gốc (PDF/datasheet) để nạp vào Gemini Notebook.
- `_bridge/colab_jobs/`: script Python chạy mô phỏng/vẽ đồ thị trên Colab; kết quả tải về đặt cạnh script.
- `_bridge/flow_assets/`: prompt B-roll và file video tải về từ Google Flow.
- File nhị phân lớn (PDF, video) không commit lên Git (xem `.gitignore`), chỉ commit prompt/script/metadata.

## 3. Phase hiện tại

**Phase 1 — Xây dựng Uy tín (Zero-Sales).** Không bán hàng. Mục tiêu: 1.000–5.000 follower YouTube/Facebook, 8–10 dự án demo có chiều sâu.

Kích hoạt phòng ban mới: di chuyển thư mục từ `_expansion_slots/` ra gốc, thêm contract mới vào `_contracts/`, cập nhật bảng ở Mục 1 và ghi vào `DECISION_LOG.md`.
