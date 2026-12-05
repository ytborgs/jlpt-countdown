# Hướng dẫn bảo trì repository

## Cập nhật README cùng tính năng

- Khi thêm tính năng, đổi luồng sử dụng hoặc thêm/bớt bộ tài liệu, cập nhật mục tương ứng trong `README.md` trong cùng commit/PR.
- Ghi rõ chức năng, cách dùng, đường dẫn và giới hạn đã có trong source; không mô tả kế hoạch như tính năng đã triển khai.
- Count và danh mục phải đối chiếu `study-data/topics.json`; trang ôn tủ độc lập ghi ở mục riêng. Sửa thông tin cũ mâu thuẫn thay vì chỉ nối ghi chú cuối file.
- Khi đổi lưu trữ, giao diện, offline hoặc cách chạy/kiểm thử, cập nhật hướng dẫn liên quan.
- Sửa lỗi chỉ cần cập nhật README khi cách dùng hoặc giới hạn được mô tả thay đổi. Thay đổi thuần tài liệu không cần bump cache/release.

## Giữ hành vi khi cập nhật dữ liệu

- Giữ ID/key lưu tiến độ và thông tin nguồn đáp án; không tự bổ sung đáp án chưa có căn cứ.
- Với trang được sinh từ script, sửa generator và giữ các liên kết CSS/JS để không mất layout hoặc ghi nhớ khi tái tạo.
- Chạy kiểm tra phù hợp với thay đổi; xem `.github/workflows/pages.yml` để biết các bước CI hiện tại. Không commit `_work` hoặc runtime cục bộ.

## Không lộ thông tin cá nhân / tổ chức

- Không hardcode path máy, username, tên tổ chức/trung tâm vào code, data, README hay commit.
- PDF/JSON/HTML nguồn local: env (`N3_VOCAB_DAY2_PDF_DIR`, `N3_VOCAB_DAY2_DATA`, `N3_KANJI_DAY1_PDF_DIR`, `N3_SYNONYM_DAY3_PDF_DIR`, `N3_DAY3_HTML_DIR`, …) hoặc `study-materials/` trong repo.
- Chi tiết: `.cursor/rules/repo-hygiene-exam-prep.mdc`.

## Ôn tủ — Hán Việt & katakana

- HV trên HTML/JSON ôn tủ: **IN HOA** (giữ casing nguồn; không title-case khi render).
- Mục katakana: thêm tiếng Anh (`meaning_en`, `lang="en"`) khi nguồn có; không bịa.

## Branch sau khi merge

- Sau khi PR vào branch mặc định đã merge và CI đạt, xóa branch feature trên GitHub; kiểm tra branch thực sự đã biến mất.
- Workflow `Cleanup merged branches` thực hiện tự động; nếu chưa chạy xong, theo dõi trong Actions trước khi kết luận đã dọn.
- Chỉ xóa branch khi HEAD hiện tại khớp chính xác HEAD của một PR đã merge vào branch mặc định. Không xóa branch mặc định, branch được bảo vệ, branch còn PR mở hoặc branch đã có commit mới chưa merge.
- Khi GitHub dùng squash merge, dựa vào trạng thái merge và HEAD của PR; không force-delete chỉ vì tên branch trông giống branch cũ.
- Xóa branch remote không đồng nghĩa xóa branch local trên máy người dùng. Không xóa branch local nếu chưa được yêu cầu.
- Commit do Codex hỗ trợ giữ tác giả chính theo rule và thêm `Co-authored-by: Codex <noreply@openai.com>`.
