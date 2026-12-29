# Sanitized Technical Handoff
_Last updated: 2026-12-28_

## Trạng Thái Hiện Tại
- V7.4e implementation SHA: `ace971ac7690c8d1b260f7b3a4c7dac9cb4a0f7f`; code LOCKED.
- Run #162 / `52168822896` xác minh đúng implementation SHA; `static-build` PASS.
- `mobile-portrait-core`, `mobile-portrait-slot`, `mobile-landscape-clean`: FAIL cùng `ERR_XML_DOM_PARSER_L1_C34`; `one-screen-qa-scorecard`: SKIPPED.
- Chromium là engine được gọi trước; log không chứng minh WebKit đã chạy qua bước load. Các shard đều không đạt.
- `verified_impl_sha=null`; chưa có Browser QA PASS hoặc device QA PASS.
- Fixture metadata đã log: 2,212,090 bytes, không có UTF-8 BOM, có header và tail. Không lưu/hiển thị prefix, nội dung hoặc đường dẫn fixture.
- Read-only: Pre-Flight bỏ BOM đầu, gọi parser chính trên dữ liệu gốc; fallback escape bare ampersand, tách XML declaration/envelope, bọc root tổng hợp nếu fragment rồi gọi DOMParser.
- `L1_C34` là tọa độ parser trên chuỗi fallback đã chuẩn bị; wrapper có thể làm lệch tọa độ so với fixture. Fixture nằm sau secret nên chưa xác định được ký tự gốc ở cột 34. Không kết luận BOM, declaration, quote hay escape là thủ phạm.
- Implementation và state tiếp tục khóa; không sửa code, không chạy CI mới khi chưa có chỉ thị.

## Bảng Tiến Độ %
| Hạng mục | % | Trạng thái chi tiết |
|---|---:|---|
| V7.4e implementation | 100% | Đã commit; khóa code |
| SHA đối chiếu Run #162 | 100% | Đúng implementation SHA |
| Static build | 100% | PASS |
| Browser QA | 0% | Ba shard FAIL; scorecard SKIPPED |
| Chẩn đoán L1_C34 | 50% | Đã đọc preflight và log; chưa đọc được 50 ký tự đầu fixture |
| Device QA | 0% | Chưa nghiệm thu |
| Memory/manifest | 80% | Records archived; Gate 11 integrated; runtime write-back awaits secret configuration and a future authorized CI run |

## Quy Tắc Kỹ Thuật Bất Biến
- Bảo vệ dữ liệu gốc, định danh, ID, quan hệ và vùng tail; mọi thao tác thay đổi phải có Undo 1 chạm và xác minh trước/sau.
- **Ghim Khóa Thực Thể [📌]:** từng mục/hồ sơ có ghim và bộ lọc riêng; thực thể đã ghim miễn nhiễm 100% với mọi lệnh chỉnh hàng loạt, chỉ cho phép chỉnh thủ công trực tiếp.
- **[? Chú thích]:** mở bảng tra cứu riêng, giải thích tác dụng, phạm vi ảnh hưởng và lưu ý an toàn của từng nút.
- **18 công cụ [Toàn năng]**, một chạm, tôn trọng [📌], có Undo và bảo toàn `<tail>`:
  1. Auto-Portrait: xóa bóng đen, giữ icon gốc; khớp Nam/Nữ × Văn/Võ.
  2. Auto-Equip: trang bị theo hệ Võ/Văn, lấp ô trống, instance ID riêng = max(id)+1.
  3. Auto-Skill & Traits: điền kỹ năng/đặc tính chuẩn hệ.
  4. AI Boss Booster: tăng chỉ số/đồ cho một phe địch.
  5. Empire Recovery: nâng tối đa 10 công trình; đầy tài nguyên/trung thành; hồi phục toàn phe.
  6. Free-Agent Recruit: chiêu mộ thực thể tại dã về thủ đô.
  7. Dynasty & Bond: gắn kết nghĩa/phu thê, sinh đời sau, chống vòng lặp gia phả.
  8. Global Youth: tuổi thực 22–28 và tăng tuổi thọ toàn bản đồ.
  9. Mega-Faction Merger: sáp nhập phe nhỏ thành đại thế lực đối trọng.
  10. Global Truce/Total War: hòa bình hoặc tuyên chiến toàn bản đồ.
  11. Max Tech Tree: mở toàn bộ công nghệ phe.
  12. Max Army Prep: đầy quân số, sĩ khí 100, huấn luyện 100, đủ khí giới toàn phe.
  13. Shop Refresh: bổ sung vật phẩm quý vào thương hội các thành lớn.
  14. Siege Relief: giải vây thành tuyến đầu; đầy lương, tường thành, hồi thương.
  15. Elite Troop Spec: tối ưu binh chủng cấp cao theo sở trường.
  16. Talent & Prisoner Radar: quét thực thể chỉ số cao bị giam/ở ẩn để chiêu mộ một chạm.
  17. Time Control & Anchor: chỉnh năm/tháng trong `<header>`; neo lịch, đồng bộ trừ lùi tuổi thực, giữ cờ sự kiện đã nổ.
  18. 3-Tier Rebellion & Chaos: cấp 1 phân hóa ngẫu nhiên 15–20% thực thể trung thành thấp; cấp 2 bạo loạn tách phe/lật đổ tại thành chọn; cấp 3 đại loạn, tuyên chiến chéo toàn bản đồ, tùy chọn miễn nhiễm phe người chơi.
- Phân biệt audit, build, CI, browser QA và device QA; không nâng trạng thái khi thiếu bằng chứng.
- Public snapshot chỉ chứa metadata/đặc tả đã làm sạch; không chứa tên game, định danh kho riêng, tên file riêng tư, dữ liệu save, đường dẫn fixture, token hoặc mã nguồn riêng tư.
- Commit snapshot dùng `[skip ci]` nếu chưa muốn kích hoạt CI; muốn CI tự chạy theo push thì bỏ skip marker.
- Gate 11 chỉ xác nhận 4/4 khi static-build và cả ba browser matrix shards đều success; lỗi giữ nguyên verified SHA.
- Giữ đúng bốn mục cố định, dưới 120 dòng; ghi đè đồng bộ cả hai snapshot.

## Thẻ Tiếp Sức Vĩnh Viễn
- **Điều Phối chủ động:** chia sẻ mẹo thực chiến, bóc tách rủi ro từ đầu và trao đổi hai chiều.
- **Thực Thi chủ động:** phản biện kỹ thuật dựa trên cấu trúc repo thực tế, nêu bằng chứng/giới hạn và phương án để hai bên thống nhất.
- **Cập nhật vĩnh viễn:** mỗi mốc phiên bản, SHA, CI PASS/FAIL, quy tắc hoặc chuyển giai đoạn, Điều Phối chủ động ra lệnh cập nhật; Thực Thi ghi đè đồng thời `CONTEXT_SNAPSHOT.md` và `snapshot.txt` trên `main`. Gắn `[skip ci]` nếu chưa muốn chạy CI.
- OWNER giữ quyền quyết định/phê duyệt cuối; không tự mở rộng quyền.
- Báo cáo theo bảng **Hạng mục | % | Trạng thái chi tiết**; không polling CI.
- **Nhắc nhở bộ nhớ/tiếp nối:** trước khi bắt đầu phiên mới, đọc snapshot này và kiểm tra trạng thái thực tế từ nguồn repo được OWNER chỉ định; không dựa riêng vào tóm tắt hội thoại hoặc SHA cũ.
- Ưu tiên hiện tại: tập trung hoàn thiện kiến trúc dữ liệu và giao diện theo nguồn chuẩn đã xác minh; tạm dừng đầu việc phụ cho đến khi OWNER đổi chỉ thị.
- Phân lớp dữ liệu đúng cấu trúc nguồn (mục chính → mục con); mọi trường phải có ánh xạ nguồn, kiểu dữ liệu và trạng thái đọc/ghi. Trường chưa rõ schema chỉ tra cứu, không tự tạo quyền ghi.
- Giữ nguyên thuật ngữ chuẩn từ nguồn ngôn ngữ gốc; chỉ sửa nhãn giao diện khi có bằng chứng đối chiếu. Không tự ý đổi thuật ngữ đã được OWNER chốt.
- Không suy diễn kết quả kiểm thử: ghi rõ đúng revision/blob đã chạy, từng cổng kiểm tra và mức QA thực tế; PASS của revision cũ không áp dụng cho revision mới.
- Mọi thay đổi phải bảo toàn dữ liệu gốc và có thể truy vết; tuân thủ quy tắc commit/CI do OWNER đặt ra, không tự kích hoạt CI hoặc mở khóa build.
- Giao tiếp ngắn gọn, theo từng bước, tối ưu thao tác trên iPhone; nêu rõ tiến độ, bằng chứng, giới hạn và bước kế tiếp. OWNER giữ quyền phê duyệt cuối cùng.
