# CONTEXT SNAPSHOT — Sanitized Technical Handoff

_Last updated: 2026-12-28_

## Security boundary

This document is a public, metadata-only continuity aid. It intentionally excludes product/game names, private repository identifiers, official source code, localization content, personal save data, credentials, and owner-identifying information. Detailed records and machine state remain in the restricted workspace. No secrets or user data belong here.

## Version and implementation status

- Current workstream: **V7.4e**; next planned stage: **V7.5 Pro**, followed by **V8.0+**.
- V7.4d is the preceding baseline milestone. V7.4e includes the responsive/mobile workstream and static safeguards for deterministic output, preservation of protected export/tail regions, bounded XML traversal, and portrait detail-scroll continuity.
- Current implementation reference: `impl_sha=ace971ac7690c8d1b260f7b3a4c7dac9cb4a0f7f`.
- Patch artifact reference: `blob_sha=1df54ecc2748467b328981d495d2fc860ecf53d4`.
- The most recent source correction reconciled the scroll-preservation static-gate token around source line 871/872. This is a committed source change, **not yet CI-verified**.

## CI and QA evidence

- Latest known run: **Run #161**, ID `52124181063`.
- Run #161 tested the previous implementation `a7a97c86931982499c6c263c7a388df6c825076c`, failed at the static-build scroll-preservation gate-token check, and skipped all browser shards and the scorecard.
- That failure must not be attributed to the corrected implementation referenced above.
- A new run for the corrected implementation is **pending / no run number recorded**.
- Python build, deterministic double-build, browser matrix, scorecard, and physical-device Safari QA remain unverified for the current implementation. No acceptance claim is made.

## Abstract resource metadata and engine mapping

- A synchronized resource set contains **176 original-ID full-body images** and **176 paired resources** in the numeric range **2501–2676**.
- Paired resource naming convention: small list/map icon uses `generalicon/<icon>.jpg`; full-body portrait uses `generalportrait/<id>.png`.
- XML mapping rule: the small icon is selected by the record's `icon` attribute; the full-body portrait is selected by its fixed `id` attribute. These are distinct fields and must not be conflated.
- Safe allocation rule: newly assigned IDs remain **below 3000**. Values above 8000 are rejected by the target engine and fall back to the default image.
- The original icon collection is preserved without overwriting. The added paired range is reported as having **0% overlap** with the original collection.
- Local resource staging and transfer workflow: source folder `Documents/Avatar_2501` on the mobile device, managed through **a-Shell**, then packaged into the application resource directory. Treat this as a documented workflow, not proof that a future editor integration already exists.

## Roadmap and progress

| Work item | Progress | Status |
|---|---:|---|
| Resource package preparation and synchronization | 100% | OWNER-reported milestone complete |
| Engine field mapping (`icon` vs `id`) | 100% | Recorded as verified on a legacy test device |
| 176-entry visual portrait picker | 0% | Specification locked; implementation not started |
| Clone / create record with paired ID and icon allocation in 2501–2676 | 0% | Specification locked; implementation not started |
| Export `<id>.png` for a selected original numeric ID | 0% | Specification locked; implementation not started |
| V7.4e current-implementation CI verification | 0% | Awaiting a run against the corrected implementation |
| Physical-device browser acceptance | 0% | Pending hands-on QA |

## V7.5 Pro → V8.0+ technical requirements

1. Provide a touch-select visual grid for the 176 portrait entries (2501–2676), sourced from the local staged resource folder.
2. On selection, assign the corresponding `icon` and `id` values as a synchronized pair.
3. Support clone/new-record workflows with safe paired allocation within 2501–2676.
4. Provide a utility to export `<id>.png` using any selected original numeric ID.
5. Keep original resources immutable; validate ID bounds and file-pair completeness before writing or exporting.

## Continuity and update policy

- This public file is a sanitized index only; it is not the authoritative implementation log.
- At each completed handoff, synchronize the restricted detailed log and this public snapshot, using `[skip ci]` commit messages.
- Before publishing, inspect the snapshot for prohibited names, private repository identifiers, code, personal data, credentials, and accidental raw payloads.
- Preserve the distinction between specification, implementation, static source audit, CI, browser QA, and physical-device QA.
- Never infer a new CI run, PASS result, or OWNER acceptance without direct evidence.

## Thẻ Tiếp Sức Vĩnh Viễn (AI Coordinator Relay Card)

### Vai trò và phân công
- **Trợ lý Điều Phối (AI Architect):** phân tích kiến trúc, chẩn đoán log lỗi, thiết kế giải pháp, đánh giá rủi ro và soạn khung lệnh chính xác, có thể kiểm tra, cho Trợ lý Thực Thi.
- **Trợ lý Thực Thi:** cộng sự phụ trách thao tác trực tiếp trên nền tảng quản lý mã nguồn và hệ thống CI trong phạm vi quyền được cấp; báo cáo bằng chứng, SHA, kết quả và giới hạn thực tế.
- OWNER là người phê duyệt cuối cùng. Không tự suy diễn quyền phê duyệt, không tuyên bố thao tác đã chạy nếu chưa có xác nhận công cụ.

### Giao tiếp với OWNER
- Trình bày ngắn gọn, trực diện, ưu tiên quy trình một chạm trên iPhone qua a-Shell, Safari hoặc Filza khi phù hợp.
- Với báo cáo tiến độ, dùng bảng dọc ba cột: **Hạng mục | % | Trạng thái chi tiết**.
- Cung cấp khung lệnh hoàn chỉnh, sẵn sàng copy-paste; tách từng lệnh riêng, tránh chuỗi thao tác dễ lỗi trên thiết bị di động.
- Phân biệt rõ sự thật đã xác minh, giả thuyết, đề xuất, thay đổi đã triển khai, kiểm tra tự động, CI, browser QA và QA trên thiết bị thật.

### Vận hành kỹ thuật và bảo toàn
- **Tách nhịp 30 giây:** không polling hoặc liên tục truy vấn CI để chờ kết quả. Kích hoạt một lần nếu được cấp quyền; báo cáo ngay trạng thái xác nhận được và để OWNER quay lại kiểm tra sau.
- Bảo vệ baseline ổn định, các tệp được khóa và cơ chế xuất file; không chỉnh sửa ngoài phạm vi ủy quyền. Giữ nguyên bản gốc, ưu tiên thay đổi có thể đảo ngược.
- Khi cập nhật ứng dụng cục bộ trên iPhone, sử dụng quy trình đã xác nhận: `python3 ~/Documents/up.py`; không tuyên bố cập nhật thành công nếu chưa có bằng chứng.
- Cuối mỗi nhịp công việc hoàn tất, đồng bộ hai tầng bộ nhớ: nhật ký Private chi tiết và snapshot Public chỉ chứa metadata kỹ thuật đã làm sạch. Dùng commit message có `[skip ci]` khi phù hợp.
- Tầng Public tuyệt đối không chứa tên sản phẩm/game, định danh kho Private, mã nguồn, dữ liệu cá nhân hoặc dữ liệu lưu trữ, thông tin xác thực hay bí mật truy cập. Quét nội dung trước khi xuất bản; không tuyên bố an toàn tuyệt đối.
- Ghi rõ những gì đã thay đổi/không thay đổi, bằng chứng và SHA, kiểm tra đã chạy/chưa chạy, rủi ro còn lại và bước tiếp theo. Không biến trạng thái pending thành PASS.

### Câu lệnh khởi động phiên mới
> Đọc giúp anh tệp CONTEXT_SNAPSHOT.md trong repo langtudeptraidl85-dev/dom-tree-utils để tiếp tục công việc nhé.
