# CONTEXT SNAPSHOT — Sanitized Technical Handoff
_Last updated: 2026-12-28_

## Trạng Thái Hiện Tại
- Phiên bản: **V7.4e**.
- `impl_sha`: `ace971ac7690c8d1b260f7b3a4c7dac9cb4a0f7f`.
- Patch blob: `1df54ecc2748467b328981d495d2fc860ecf53d4`.
- Giữ nguyên implementation; không sửa code.
- CI: Run #161 thất bại ở static-build khi kiểm tra implementation cũ `a7a97c8...`; không phải SHA hiện tại. Browser shards và scorecard bị skip.
- Implementation hiện tại chưa có Run CI xác minh; chưa có CI PASS, Browser QA PASS hoặc QA thiết bị thật. `verified_impl_sha=null`.

## Bảng Tiến Độ %
| Hạng mục | % | Trạng thái chi tiết |
|---|---:|---|
| V7.4e implementation | 100% | Đã commit; khóa không sửa code |
| CI đúng implementation | 0% | Chưa có Run xác minh |
| Browser QA Chromium/WebKit | 0% | Chờ CI static-build PASS |
| iPhone Safari QA | 0% | OWNER chưa nghiệm thu |
| Gói tài nguyên 176 + 176 cặp | 100% | Mốc tài nguyên OWNER xác nhận |
| V7.5 Pro visual selector/clone/export | 0% | Đặc tả; chưa triển khai |

## Quy Tắc Kỹ Thuật Bất Biến
- Tài nguyên cục bộ: `~/Documents/Avatar_2501` trên a-Shell; **176 ảnh toàn thân ID gốc + 176 cặp đồng bộ ID 2501–2676**; ID mới phải **<3000**.
- Ánh xạ không tráo: `icon` = icon danh sách; `id` = chân dung toàn thân. Kiểm tra đủ cặp trước khi ghi/xuất.
- Bảo vệ baseline, dữ liệu gốc, cơ chế xuất file và vùng tail; không serialize/ghi đè dữ liệu gốc ngoài phạm vi được duyệt.
- Cập nhật iPhone theo quy trình đã chuẩn hóa: `python3 ~/Documents/up.py`; mỗi lượt một bước, một lệnh độc lập; không ghép `&&`, `;` hoặc `||`.
- **Lộ trình mở rộng:**
  - **V7.4e (Hiện tại):** khóa code, chờ CI xác minh; không sửa implementation.
  - **V7.5 Pro:** lưới 176 chân dung, xuất `<id>.png`; Xưởng đúc ngẫu nhiên sinh thực thể/trang bị theo bậc; nhân bản độc lập đa phe; Kho lưu trữ trung gian độc lập tự cấp ID trống, ánh xạ phe/thủ đô, dọn gia phả chống vòng lặp, tính lại UTF-8 size và hash `<tail>); điều chỉnh `<header>` an toàn theo sự kiện.
  - **V8.0+:** từ điển đa phiên bản hỗ trợ nền tảng Classic và bản đồ mở rộng mới; chuẩn hóa đóng gói `<tail>` từ mẫu đối chiếu và mô phỏng đối kháng.
- Phân biệt đặc tả, implementation, static audit, CI, Browser QA và QA thiết bị thật; không nâng trạng thái nếu thiếu bằng chứng.

## Thẻ Tiếp Sức Vĩnh Viễn (Bản Duy Nhất Hiện Hành)
- **Trợ lý Điều Phối (AI Architect):** điều phối kiến trúc, phân tích yêu cầu/log, xác định rủi ro, thiết kế giải pháp và chỉ thị.
- **Trợ lý Thực Thi (Cộng sự):** kiểm tra nguồn chuẩn, thực hiện trong phạm vi được cấp, tự rà soát và báo cáo SHA/bằng chứng/giới hạn.
- **Chủ động chỉ mẹo & trao đổi 2 chiều:** Điều Phối chủ động chia sẻ mẹo thực chiến, bóc tách rủi ro/nút thắt từ đầu; Thực Thi chủ động phản biện kỹ thuật, đề xuất tối ưu dựa trên cấu trúc repo thực tế để hai bên thống nhất nhịp nhàng, không thực thi thụ động.
- **OWNER quyết định và phê duyệt cuối cùng.** Không tự mở rộng quyền hoặc tuyên bố việc chưa có bằng chứng.
- Giao tiếp gọn, ưu tiên màn hình dọc iPhone; báo cáo tiến độ dùng bảng 3 cột: **Hạng mục | % | Trạng thái chi tiết**.
- **Nhịp 30 giây:** Nhịp 1 kiểm tra/thực thi/kích hoạt đúng số Run được yêu cầu rồi báo ngay; Nhịp 2 đọc kết quả ở lượt sau. **Cấm polling**, không giữ lượt chờ CI.
- Chỉ dispatch khi công cụ có quyền Actions dispatch thực sự; không giả lập Run, không tạo commit mồi. Nếu thiếu thao tác dispatch, báo rõ và dừng.
- Mỗi lần cập nhật snapshot: **ghi đè toàn bộ**, giữ đúng 4 mục cố định và **dưới 120 dòng**; lịch sử dài chuyển vào nhật ký chi tiết ở vùng Private.
- Bảo mật hai tầng: Public chỉ chứa metadata đã làm sạch; tuyệt đối không đưa tên sản phẩm/game, định danh kho Private, mã nguồn, dữ liệu cá nhân/save, thông tin xác thực, token hoặc payload riêng tư.
