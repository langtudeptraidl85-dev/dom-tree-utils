# Sanitized Technical Handoff
_Last updated: 2026-12-28_

## Trạng Thái Hiện Tại
- Phiên bản: V7.4e; implementation SHA: `ace971ac7690c8d1b260f7b3a4c7dac9cb4a0f7f`.
- Code đang khóa; chưa được phép sửa implementation hoặc chạy lại CI.
- Run #162 (ID `52168822896`) xác minh đúng implementation SHA nêu trên.
- Kết quả cuối: `static-build` PASS; `mobile-portrait-core`, `mobile-portrait-slot`, `mobile-landscape-clean` FAIL; `one-screen-qa-scorecard` SKIPPED.
- Các browser shard đều dừng ở bước nạp XML; log có `ERR_XML_DOM_PARSER_L1_C34`. Chromium là engine đầu tiên; WebKit chưa được xác nhận chạy.
- Fixture metadata: 2,212,090 bytes; không có UTF-8 BOM; có thẻ header và tail. Không công khai nội dung hoặc đường dẫn fixture.
- Chẩn đoán tĩnh: parser chính chạy trên văn bản gốc sau `sanitizeXmlForParser`; preflight bỏ BOM. Hàm tách envelope loại bỏ BOM đầu và XML declaration đầu (nếu có), cùng khoảng trắng sau declaration. Probe lỗi thoát bare ampersand, tách envelope, bọc `<HMBY_V7_ROOT>...` nếu chưa có root rồi gọi DOMParser.
- Nếu fixture là fragment bắt đầu bằng header (không có root), wrapper dài 14 ký tự; C34 khi đó tương ứng có điều kiện với ký tự thứ 20 của body sau khi tách declaration/khoảng trắng. Chưa thể xác nhận fixture thuộc nhánh này hoặc ký tự thực tế.
- Chưa xác định được byte/ký tự gây lỗi tại L1_C34: đường dẫn fixture lấy từ GitHub Secret, không được connector đọc; log cố ý không xuất prefix/XML. Không suy đoán XML declaration, quote hoặc escape là thủ phạm.
- `verified_impl_sha=null`; chưa có CI PASS, Browser QA PASS hoặc QA thiết bị thật.

## Bảng Tiến Độ %
| Hạng mục | % | Trạng thái chi tiết |
|---|---:|---|
| V7.4e implementation | 100% | Đã commit; khóa code |
| CI đúng implementation | 100% | Run #162 đã kiểm tra đúng SHA nhưng tổng thể FAIL |
| Static build | 100% | PASS |
| Browser QA Chromium/WebKit | 0% | Ba shard FAIL ở XML load; WebKit chưa được xác nhận chạy |
| Xác định ký tự L1_C34 | 50% | Đã xác định luồng parser, envelope và fixture metadata; chưa đọc được prefix fixture |
| iPhone Safari QA | 0% | OWNER chưa nghiệm thu |

## Quy Tắc Kỹ Thuật Bất Biến
- Bảo vệ baseline, dữ liệu gốc, cơ chế xuất và vùng tail; không serialize/ghi đè dữ liệu gốc ngoài phạm vi được duyệt.
- Phân biệt static audit, build, CI, browser QA và QA thiết bị thật; không nâng trạng thái nếu thiếu bằng chứng.
- Giữ code khóa sau lỗi; không tự sửa hoặc re-run khi chưa có chỉ thị mới.
- Public chỉ lưu metadata đã khử nhạy cảm; không đưa đường dẫn fixture, nội dung XML/save, tên riêng, dữ liệu cá nhân, mã nguồn riêng tư, token hoặc thông tin xác thực.
- Commit snapshot dùng `[skip ci]` khi chủ đích không kích hoạt CI; muốn CI tự chạy theo push thì commit kích hoạt phải không có skip marker.
- Giữ nguyên bốn mục snapshot và dưới 120 dòng; ghi đè đồng bộ cả hai tệp.

## Thẻ Tiếp Sức Vĩnh Viễn
- **Điều Phối:** kiến trúc, phân tích yêu cầu/log, chủ động chia sẻ mẹo thực chiến và bóc tách rủi ro từ đầu.
- **Thực Thi:** kiểm tra nguồn chuẩn; chủ động phản biện kỹ thuật, nêu phương án tối ưu dựa trên cấu trúc repo thực tế; trao đổi hai chiều để thống nhất trước khi thực hiện.
- **Cập nhật tiếp sức:** mỗi khi thay đổi mốc phiên bản, SHA, CI PASS/FAIL, quy tắc hoặc giai đoạn, Điều Phối chủ động ra lệnh cập nhật ngay; Thực Thi ghi đè đồng thời `CONTEXT_SNAPSHOT.md` và `snapshot.txt` trên `main`. Dùng `[skip ci]` nếu chưa muốn kích hoạt CI.
- **OWNER** giữ quyền quyết định và phê duyệt cuối cùng; không tự mở rộng quyền.
- Báo cáo tiến độ theo bảng ba cột: **Hạng mục | % | Trạng thái chi tiết**. Nhịp CI: không polling; đọc kết quả ở lượt sau.
