# ai-studio-base

Workspace đa tác tử (File-Driven Multi-Agent Workspace) cho studio nội dung kỹ thuật & sản phẩm số.
Các phòng ban AI giao tiếp qua file chuẩn hóa (contract), có cổng kiểm duyệt tự động và vòng lặp feedback 2 chiều.

> Luật vận hành chi tiết: xem [`GEMINI.md`](GEMINI.md).

## Cấu trúc thư mục (Base → Full)

```plaintext
ai-studio-base/
├── GEMINI.md                     # Luật vận hành chung & bản đồ điều phối cho toàn bộ AI
├── README.md
├── .agents/skills/               # SYSTEM PROMPT CÁC PHÒNG BAN (Antigravity skills)
│   ├── studio-orchestrator/      # Điều phối viên pipeline
│   ├── dept-01-strategy/
│   ├── dept-02-rnd/
│   ├── dept-03-tech-demo/
│   └── dept-04-media-prod/
├── _bus/                         # TRẠM TRUNG CHUYỂN & VÒNG LẶP FEEDBACK
│   ├── BOARD.md                  # Bảng Kanban theo dõi tiến độ từng tập nội dung/dự án
│   ├── FEEDBACK_LOG.md           # Hàng đợi phiếu yêu cầu sửa đổi (Feedback Tickets)
│   └── DECISION_LOG.md           # Nhật ký các quyết định đã chốt (tránh AI hỏi lại)
├── _contracts/                   # KHUÔN MẪU INPUT / OUTPUT BẮT BUỘC
│   ├── c01_brief.md              # Output Ban Chiến lược -> Input Phòng R&D
│   ├── c02_tech_spec.md          # Output Phòng R&D -> Input Phòng Kỹ thuật & Media
│   ├── c03_demo_package.md       # Output Phòng Kỹ thuật -> Input Phòng Media
│   ├── c04_feedback_ticket.md    # Khuôn mẫu phiếu báo lỗi ngược dòng
│   └── c05_media_package.md      # Output Phòng Media -> Giám đốc sản phẩm
├── _scripts/                     # CỔNG KIỂM DUYỆT TỰ ĐỘNG (QA GATE)
│   └── gatekeeper.py
├── _bridge/                      # CẦU NỐI CÔNG CỤ WEB (GÓI PRO)
│   ├── to_notebook/              # PDF/datasheet đẩy lên Gemini Notebook
│   ├── colab_jobs/               # Script Python chạy trên Colab
│   └── flow_assets/              # Prompt & B-roll từ Google Flow
├── 01_strategy/                  # [PHASE 1] Ban Chiến lược (Gemini 4 Argon)
├── 02_rnd/                       # [PHASE 1] Phòng R&D Tri thức (Deep Research + Notebook)
├── 03_tech_demo/                 # [PHASE 1] Phòng Kỹ thuật Demo (Hydrogen + Colab)
├── 04_media_prod/                # [PHASE 1] Phòng Sản xuất Media (Hydrogen + Flow)
└── _expansion_slots/             # [PHASE 2-4] PHÒNG BAN MỞ RỘNG (Cắm là chạy)
    ├── 05_growth_community/      # Phase 2: Tái chế Shorts/Reels & phân tích comment
    ├── 06_digital_products/      # Phase 3: Đóng gói sản phẩm số & Storefront
    └── 07_data_automation/       # Phase 4: Phân tích retention & tự động hóa
```

## Ma trận hợp đồng dữ liệu

| Phòng ban | Input | Output | Gate |
| :-- | :-- | :-- | :-- |
| 01. Chiến lược (Argon) | Ý tưởng thô + `BOARD.md` | `01_strategy/EPxx_brief.md` (c01) | Rõ đối tượng, 1 vấn đề cốt lõi, mục tiêu demo, từ khóa |
| 02. R&D (Deep Research + Notebook) | `EPxx_brief.md` + `_bridge/to_notebook/` | `02_rnd/EPxx_spec.md` (c02) | Đủ thông số, có trích nguồn, không suy đoán |
| 03. Kỹ thuật Demo (Hydrogen + Colab) | `EPxx_spec.md` | `03_tech_demo/EPxx/` + `EPxx_demo_package.md` (c03) | Code chạy được, có số liệu thực tế |
| 04. Media (Hydrogen + Flow) | `EPxx_spec.md` + `EPxx_demo_package.md` | `04_media_prod/EPxx/EPxx_media_package.md` (c05) | Khớp 100% spec/demo, có timecode chèn cảnh |

## Lộ trình

| Phase | Thời gian | Mục tiêu | Phòng ban kích hoạt |
| :-- | :-- | :-- | :-- |
| 1 | Tháng 1–2 | Xây uy tín, Zero-Sales | 01, 02, 03, 04 |
| 2 | Tháng 3 | Lead magnet, kiểm chứng nhu cầu | + 05 |
| 3 | Tháng 4–5 | Thương mại hóa sản phẩm số | + 06 |
| 4 | Tháng 6+ | Tự động hóa & mở rộng | + 07 |

## Sử dụng

Trong Antigravity, mở workspace này và ra lệnh, ví dụ:

- `Dùng skill studio-orchestrator: studio status` — xem trạng thái và việc tiếp theo
- `Dùng skill studio-orchestrator: lập backlog ý tưởng cho Phase 1`
- `Dùng skill studio-orchestrator: tiếp tục EP01`


```bash
python _scripts/gatekeeper.py   # kiểm tra contract, metadata, phiếu feedback treo
```
