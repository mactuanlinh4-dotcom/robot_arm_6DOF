---
task_id: "EPxx"
owner: "03_tech_demo"
next_dept: "04_media_prod"
status: "DRAFT"
version: "v1.0"
---

# [EPxx] Demo Package — <Tiêu đề>

> Contract c03 — Output của Phòng Kỹ thuật, Input của Phòng Media.
> Lưu tại: `03_tech_demo/EPxx/EPxx_demo_package.md` (cùng thư mục với mã nguồn & kết quả)

## 1. Tham chiếu Spec
- **Spec:** `02_rnd/EPxx_spec.md` (version: vX.X)

## 2. Mô tả demo
<Demo làm gì, chứng minh điều gì trong brief>

## 3. Môi trường chạy
| Hạng mục | Giá trị |
| :-- | :-- |
| Phần cứng / Nền tảng | <ESP32 DevKit / Colab / PC> |
| Toolchain / Thư viện | <STM32CubeIDE 1.x / Python 3.x + numpy> |
| Lệnh build / chạy | `<lệnh>` |

## 4. Danh sách file
| File | Vai trò |
| :-- | :-- |
| `src/...` | <...> |
| `results/...png` | <đồ thị kết quả> |

## 5. Kết quả & Bằng chứng
| Chỉ số | Kỳ vọng (theo spec) | Thực tế | Bằng chứng (file) |
| :-- | :-- | :-- | :-- |
| <...> | <...> | <...> | `results/...` |

## 6. Empirical_Notes (khác biệt thực nghiệm vs lý thuyết)
- <Điểm thực tế khác spec, nguyên nhân giả định → chất liệu "wow" cho Media>

## 7. Gợi ý cảnh quay cho Media
| Cảnh | Nội dung quay màn hình / thiết bị | File / Timestamp nguồn |
| :-- | :-- | :-- |
| 1 | <...> | <...> |

## 8. Tự kiểm (Gate)
- [ ] Code build/chạy không lỗi
- [ ] Có số liệu đầu ra thực tế
- [ ] Mọi thông số dùng trong code khớp spec (hoặc đã mở phiếu feedback)
