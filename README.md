# JLPT N3 Countdown

Web app hỗ trợ ôn JLPT N3: đếm ngược đến ngày thi, tra cứu ngữ pháp, học từ vựng, luyện trắc nghiệm và theo dõi tiến độ trên thiết bị. Dự án dùng **HTML, CSS và JavaScript thuần**, chạy trên GitHub Pages, không cần tài khoản hoặc máy chủ ứng dụng.

**[Mở website](https://ytborgs.github.io/jlpt-countdown/)** · **[Tài liệu ôn tập](https://ytborgs.github.io/jlpt-countdown/study.html)** · **[Cài đặt](https://ytborgs.github.io/jlpt-countdown/settings.html)**

> **Quy định bảo trì:** Khi thêm tính năng, thay đổi cách sử dụng hoặc thêm bộ tài liệu, hãy cập nhật phần tương ứng trong README **trong cùng commit/PR**. Chỉ mô tả chức năng đã có; mục chưa triển khai phải ghi rõ trạng thái. Xem [Quy trình cập nhật](#cap-nhat) và [AGENTS.md](AGENTS.md).

## Mục lục

- [Giới thiệu và tính năng](#tinh-nang)
- [Hướng dẫn học](#huong-dan)
- [Ôn tủ trước thi](#on-tu)
- [Danh mục tài liệu](#danh-muc)
- [Dữ liệu và nguồn đáp án](#du-lieu)
- [Nguồn tài liệu và bản quyền](#ban-quyen)
- [Lưu tiến độ, giao diện và offline](#luu-tru)
- [Chạy trên máy cá nhân và kiểm thử](#chay-local)
- [Cấu trúc source](#cau-truc)
- [Quy trình cập nhật](#cap-nhat)
- [Triển khai GitHub Pages](#trien-khai)

<a id="tinh-nang"></a>
## Giới thiệu và tính năng

| Khu vực | Chức năng chính |
| --- | --- |
| Trang chủ | Countdown, lời chào theo tên, ngạn ngữ Nhật–Việt và 6 mẫu ngữ pháp ngẫu nhiên. |
| Thư viện ngữ pháp | Tra cứu đủ 80 mẫu, cấu trúc, cách dùng, ví dụ Nhật–Việt và furigana khi có dữ liệu hợp lệ. |
| Tài liệu ôn tập | 58 bộ, tìm kiếm, lọc nhóm, tiến độ trên thẻ danh mục và lối vào theo thư mục collection. |
| Luyện bài | Danh sách hoặc Phiên một câu/lần, chấm đúng/sai, modal giải thích, lọc câu sai và lưu lựa chọn. |
| Ghi nhớ | Đã thuộc/Chưa thuộc, bộ lọc và Ôn nhanh bằng flashcard cho các bộ học không phải practice. |
| Ôn tủ trước thi | Danh sách tổng hợp trắc nghiệm, thi mô phỏng, Tổng ôn ưu tiên, Kanji ngày 1, từ vựng ngày 2, đồng nghĩa / cách dùng ngày 3, ngữ pháp ngày 4 và đối chiếu 75 cấu trúc ngày 4b. |
| Cá nhân hóa | Tên hiển thị; giao diện Theo hệ thống / Sáng / Tối. |
| Web app | Responsive PC/mobile, thêm biểu tượng mở web trên màn hình chính, cache offline và thông báo cập nhật. |

Countdown hiện hướng tới **00:00 ngày 06/12/2026 theo giờ Việt Nam (UTC+7)**; đây là mốc ngày thi, không phải giờ bắt đầu ca thi. Thời gian tính từ đồng hồ thiết bị và cập nhật mỗi giây khi trang mở. Trang Home không hiển thị thanh tiến trình hay dòng “Chặng nước rút từ 05/10”.

<a id="huong-dan"></a>
## Hướng dẫn học

### Trang chủ và ngữ pháp

- Mỗi lượt mở/quay lại trang chủ chọn 6 mẫu khác nhau từ bộ 80 mẫu; tránh các mẫu của lượt trước khi đủ dữ liệu.
- Mở phần cách dùng/ví dụ trên thẻ để đọc chi tiết; vào **Cài đặt → Danh sách ngữ pháp** để tra cứu toàn bộ.
- Ngạn ngữ Nhật–Việt thay đổi theo lượt truy cập. Tên được nhập tại **Cài đặt → Chỉnh sửa tên**.
- Nút nổi **Học** dẫn tới tài liệu ôn tập hoặc luyện nhanh. Khi cuộn trang chủ, countdown thu gọn được ghim trên thanh đầu trang.

### Tìm tài liệu

1. Mở **Tài liệu ôn tập N3 tổng hợp**.
2. Tìm bằng tiếng Nhật/tiếng Việt hoặc chọn nhóm Ngữ pháp, Từ vựng & Hán tự, Trắc nghiệm, Mẹo & bí kíp.
3. Chọn bộ để học. Danh sách hiển thị toàn bộ kết quả, không cần bấm “Xem thêm”.

Mỗi bộ có đường dẫn riêng: `study.html#<topic-id>`. Tìm kiếm được kết hợp với bộ lọc tiến độ của bộ đang học; hỗ trợ tìm tiếng Việt không dấu.

### Trắc nghiệm: Danh sách và Phiên

| Chế độ/thao tác | Hành vi |
| --- | --- |
| Danh sách | Xem nhiều câu, tìm kiếm và lọc trong cùng bộ. |
| Phiên | Một câu mỗi lần; có Trước / Bỏ qua / Tiếp, tiếp tục câu chưa làm và lựa chọn phiên 20 câu chưa làm. |
| Chọn đáp án | Đúng tô xanh; sai tô đỏ và đồng thời tô xanh đáp án đúng; có phản hồi và badge ✓/✗. |
| Xem giải thích | Mở modal sau khi chọn, hiển thị tóm tắt và phân tích từng phương án khi dữ liệu có cung cấp. Đóng bằng Đóng, Escape hoặc chạm nền. |
| Tiến độ | Đúng / Sai / Còn; lọc Tất cả / Chưa làm / Câu sai / Câu đúng. |
| Làm lại | Làm lại riêng câu sai, giữ câu đúng; xóa tiến độ cả bộ cần xác nhận. |

Trên desktop, Phiên dùng chữ lớn và hai cột câu hỏi/lựa chọn; bài đọc dài có vùng cuộn riêng. Mobile dùng bố cục gọn; thanh tiến độ nằm trong header cố định, các thao tác phụ ở menu **⋯**.

Phím tắt trong Phiên: **1–9** chọn phương án theo số lựa chọn hiện có, **Enter** tiếp tục theo trạng thái câu, **←/→** chuyển câu. Không áp dụng khi đang nhập tìm kiếm hoặc mở modal.

**Câu không có đáp án không được chấm.** Ví dụ `hard-quiz` và `kanji-quiz-192` chỉ cho chọn để tự ôn, không tạo kết quả đúng/sai giả. Với bài dấu sao, đáp án là phương án nằm tại vị trí **★**, không phải toàn bộ thứ tự sắp xếp.

### Đã thuộc và Ôn nhanh

Các bộ từ vựng, ngữ pháp, từ nối và tips đủ điều kiện, không chứa câu practice, có đánh dấu **Đã thuộc**, bộ đếm và bộ lọc **Tất cả / Chưa thuộc / Đã thuộc**. Bộ chỉ gồm thẻ `kanji` hiện không bật chế độ này.

**Ôn nhanh** mở flashcard: xem từ/mẫu trước, nhấn **Hiện đáp án** để đọc nghĩa/ví dụ, rồi chọn **Đã thuộc / Chưa thuộc / Tiếp**. Có lựa chọn ôn chưa thuộc, ôn tất cả và xáo trộn; Thoát hoặc Escape trở về danh sách. Flashcard và danh sách dùng chung trạng thái đã thuộc của topic.

Furigana và phần tô từ đích trong ví dụ được giữ khi có dữ liệu phù hợp. Ôn nhanh không thay thế chế độ Phiên của trắc nghiệm.

<a id="on-tu"></a>
## Ôn tủ trước thi

Trên mobile, nội dung ôn tủ Ngày 1–3 dùng cỡ chữ lớn hơn. Các bài trắc nghiệm ôn tủ ẩn ghi chú chung đầu trang trên cả desktop và mobile để dành diện tích cho câu hỏi; phản hồi từng câu và quy tắc chấm đáp án tương đương giữ nguyên.

Vào **Cài đặt → Ôn tủ trước thi**. Thứ tự hiện tại: **Danh sách tổng hợp trắc nghiệm → Thi mô phỏng JLPT N3 → Tổng ôn → Ngày 1 Kanji → Ngày 2 Từ vựng → Ngày 3 Đồng nghĩa & cách dùng → Ngày 4 Ngữ pháp (kèm Ngày 4b)**. Mỗi ngày đặt danh sách trước bài luyện; có thể ưu tiên Tổng ôn khi thời gian còn ít. Các danh sách Ngày 1–3 là phần chọn lọc/trọng điểm, không phải toàn bộ kiến thức N3; thứ tự tài liệu không bắt buộc học đủ bốn ngày.

Các trang **Ngày 1 – Danh sách Kanji**, **Ngày 2 – Từ vựng**, **Ngày 3 – Đồng nghĩa** và [`Ngày 4 – Ngữ pháp`](https://ytborgs.github.io/jlpt-countdown/study.html#grammar-day-4) có nút **Bảng tổng hợp** ngay trên trang. Nhấn để chuyển sang danh sách dạng bảng gọn; nhấn **Dạng thẻ** để quay lại. Desktop có hàng tên cột cố định; mobile dùng dòng gọn tự xuống hàng, không kéo ngang. Từ và cách đọc đi chung một cột; bản chữ nét thường, màu nhạt và không furigana vẫn hiện cạnh chữ gốc như dạng thẻ; riêng Ngày 3, cả cặp đồng nghĩa nét thường nằm ngay dưới cặp gốc trong cùng cột từ; Hán Việt và nghĩa đi chung một cột. Ngữ pháp có cột cấu trúc và phần mở cách dùng/ví dụ. Dùng nguyên các mục và nút Đã nhớ/Đã thuộc hiện có nên bộ lọc, trạng thái và ID không thay đổi; chế độ xem chỉ giữ trong lần mở trang, không ghi thêm khóa lưu trữ. Các bộ khác và chế độ Ôn nhanh giữ nguyên.

Các trang tài liệu tĩnh dùng header gọn: tiêu đề và nút luyện tập ở hàng trên; bộ lọc cùng menu **Đi tới** ở dưới. Mô tả và cách xác định trọng điểm nằm trong **Thông tin** (nhấn để mở, nhấn ngoài hoặc Escape để đóng). Tiến độ/Đã nhớ và cỡ chữ thẻ học giữ nguyên.

### Danh sách tổng hợp trắc nghiệm

Trong [Ôn tủ trước thi](https://ytborgs.github.io/jlpt-countdown/exam-prep.html#prep-quiz-summaries), mở nhóm rồi chọn bộ để xem **Danh sách tổng hợp**: câu hỏi, bản dịch câu/từ hỏi, đủ phương án và đáp án hiện sẵn với dấu ✓ màu xanh. Có 28 bộ / 2.269 câu trong 7 nhóm, kèm bảng **Katakana N3 · 121 từ trọng điểm** trong nhóm Từ vựng, bao gồm bộ practice nằm trong các topic Từ vựng, các trang Ngày 1–4 và mock/nghe. Không liệt kê lại bản HTML như một bộ khác khi dùng cùng JSON.

- Bảng Katakana giữ thứ tự 1–121, cột nghĩa/ghi chú và English từ PDF 10 trang. Hai dòng vắt trang #46/#75 đã ghép lại; English trống của パン/コップ được giữ nguyên. Đây là bảng từ vựng, không sinh trắc nghiệm hay key đáp án. Script nhập: `N3_KATAKANA_PDF=/path/to/source.pdf python3 scripts/build-katakana-summary.py` (PyMuPDF chỉ cần khi nhập PDF); sau đó dựng lại danh mục.
- Đây là chế độ đọc ôn nhanh; key nguồn và lời giải tự biên soạn hiển thị riêng, không chấm và không ghi vào các khóa lưu tiến độ hiện có. Nút **Luyện tập** mở chế độ làm bài cũ.
- Desktop chia phương án thành 2–4 cột tùy độ dài; mobile một cột, tự xuống dòng. Có đổi bộ, tìm tiếng Nhật/nghĩa/Hán Việt, và **Xem thêm** theo 60 câu để giữ trang gọn, nhẹ.
- Câu/từ hỏi của cả 28 bộ có bản dịch tiếng Việt. Câu có key có giải thích trong **Giải thích**; lựa chọn có nghĩa, ngoại trừ chuỗi đọc sai của bài Kanji và mảnh ghép ★ (dùng cách đọc đúng/câu hoàn chỉnh để học). Furigana của các phương án Ngày 1–3 được trích lại từ bản HTML đang dùng; các file `*-facts.json` chỉ chứa chữ/ruby hiển thị, không chứa key đáp án.
- Phần thiếu được lưu riêng trong `study-data/quiz-summary/*-language.json`: 23 bộ / 1.418 câu có bổ sung bản dịch, nghĩa lựa chọn hoặc giải thích. Đây là nội dung ngôn ngữ biên soạn bằng AI, **chưa có người duyệt**, không phải giải thích chính thức. Nguồn câu hỏi, `correct_answer`/đáp án tương đương và tiến độ không bị sửa. Các điểm mâu thuẫn key/bản chép được ghi chú tại câu; không tự sửa key. Có bản dịch toàn văn cho 115 bài đọc (50 ngắn, 30 trung bình, 20 dài, 15 tìm thông tin), dùng chung cho 250 câu. Bản dịch giữ số liệu, mốc thời gian và điều kiện theo tài liệu; không coi thông tin cũ là hướng dẫn hiện hành. Hai bộ Mock dùng lại 15 bản dịch đoạn văn có sẵn.
- Mở **Bài đọc / đoạn văn** để xem hai tab **日本語 / Tiếng Việt**; mặc định tiếng Nhật, giữ nguyên chữ và furigana. Chạm tab để đổi toàn văn trong cùng khung; có điều khiển bàn phím ←/→, Home/End. Mobile tự xuống dòng, không kéo ngang. Tab không ghi vào tiến độ. Nội dung dịch bổ sung là bản tham khảo AI chưa có người duyệt, được lưu theo nhóm bài và hash nguyên văn; CI kiểm tra đủ 115 bản dịch, không nhân bản theo từng câu.
- Bài đọc trên mobile dùng chữ Nhật 16px và giãn dòng dành chỗ cho furigana; desktop giữ 19px. 115 bài đọc có furigana theo từ, giữ nguyên okurigana và nguyên văn. Cách đọc là hỗ trợ ngôn ngữ tự động (`linguistic_auto_tokenizer`), chưa được người duyệt; tên riêng chưa chắc cách đọc giữ nguyên. Dữ liệu nằm trong supplement, không sửa nguồn đề. Sinh lại bằng `scripts/build-reading-passage-ruby.py` với `fugashi==1.5.2`, `unidic-lite==1.0.8`; chạy `--check` chỉ cần Python chuẩn. Từ điển chỉ dùng khi build, không tải vào trình duyệt.
- Bài ★ giữ thứ tự và câu hoàn chỉnh của nguồn; bài đọc dùng chung đoạn văn giữa các câu liên quan; hội thoại nghe nằm trong phần mở rộng (không tự phát âm thanh).
- Toàn bộ **2.269 câu / 28 bộ** có nội dung đối chiếu để đọc nhanh. Với **224 câu thiếu key gốc** (192 Kanji, 30 câu khó, 2 câu đồng nghĩa Ngày 3), trang dùng các file `*-solutions.json`: 222 câu có lựa chọn tự giải được đánh dấu xanh và giải thích ngắn; 2 câu đồng nghĩa có lỗi phương án được ghi **Cách diễn đạt đúng để nhớ**, không tô một lựa chọn sai. Nhãn **Tự giải** phân biệt với đáp án nguồn; nội dung do AI biên soạn, chưa có người duyệt, không phải key chính thức. Có chú thích khi phương án trùng hoặc từ điển ghi nhận nhiều cách đọc/viết. Dòng chưa có đáp án chỉ còn là fallback nếu dùng dữ liệu không có lời giải; khi tải lỗi có **Thử lại**. Không tự suy từ `choice_analyses.status`.
- Danh mục được cache offline; bộ dữ liệu/phần furigana và ngôn ngữ bổ sung xem offline sau khi đã tải thành công. Nếu tải lỗi có **Thử lại**; không treo ở trạng thái đang tải vô hạn.

Khi thêm bộ trắc nghiệm: chạy `python3 scripts/build-quiz-summary-catalog.py` để quét `study-data/` (cả thư mục con), dựng lại danh mục / liên kết Ôn tủ / các thông tin ruby. CI chạy chế độ `--check`, phát hiện bộ bị bỏ sót hoặc danh mục cũ. Nguồn build đầu vào và ví dụ lý thuyết đơn lẻ được ghi riêng trong audit; không tính thành bộ đề trùng. Không sửa JSON câu hỏi gốc khi dựng danh mục. `python3 scripts/check-quiz-summary-solutions.py` kiểm tra đủ lời giải cho mọi câu thiếu key, hash nguồn, lựa chọn hợp lệ và hai trường hợp sửa lỗi đề. Các đáp án tự giải chỉ áp dụng ở Danh sách tổng hợp; chế độ luyện và tiến độ cũ giữ nguyên, kể cả trạng thái không chấm của hard-quiz/kanji-quiz-192. `python3 scripts/enrich-quiz-summary-language.py --fill` chỉ tái dùng bản dịch trùng chính xác có sẵn; phần còn thiếu phải biên tập. `--check` kiểm tra đủ bản dịch/giải thích, hash nguồn, ID và cấm trường đáp án trong supplement; CI sẽ chặn nếu còn thiếu. Khi nguồn đổi phải đối chiếu lại supplement trước khi cập nhật hash.

Trang **Tổng ôn trước giờ thi** có 24 thẻ mẹo trong 7 nhóm: kế hoạch giữ điểm, cụm từ, kiểm tra ngữ pháp, 6 dạng câu hỏi đọc hiểu, tìm căn cứ/điều kiện, chức năng và cách xử lý bài nghe, bài ★. Menu **Đi tới** đánh số 0–8 khớp tiêu đề. Chạm tiêu đề để thu gọn/mở toàn bộ mục; chọn menu tự mở mục đang thu gọn. Khi cuộn trong một mục đang mở, tiêu đề mục đó neo dưới thanh đầu trang và nhường chỗ khi sang mục khác (desktop/mobile); các mục đang đóng không được ghim. Liên kết bên trong chừa khoảng cho cả hai thanh, kể cả tiêu đề xuống dòng. Mục 0 phân biệt ngưỡng 95/180 và 19/60 mỗi phần với số câu đúng; mốc chia thời gian chỉ là gợi ý, có liên kết nguồn JLPT. Nhấn từng thẻ để mở ví dụ; bài ★ có phần xem thứ tự riêng. Đây là nội dung ôn tập đã biên tập, ví dụ tự luyện không phải câu hỏi JLPT gốc. Nguồn và trang đối chiếu lưu tại `scripts/data/final-review-tips.json`; không tải ảnh/PDF nguồn lên website. Không đổi 43 câu luyện hay khóa tiến độ.

Phần **5. Đọc hiểu** và **6. Nghe hiểu** có 12 thẻ lý thuyết tóm tắt từ 5 buổi học: kỹ năng đọc chung; Đọc Mondai 4–7; Nghe Mondai 1–5. Các thẻ mở/đóng và có liên kết nhảy nhanh tới từng Mondai; mẹo/ví dụ cũ nằm trong nhóm bổ sung. Chỉ nhập lý thuyết, không nhập bài tập, đề, ảnh hay PDF. Nội dung lặp giữa các buổi đã gộp; mẹo tuyệt đối được diễn đạt có điều kiện, không dùng bảng điểm cố định theo câu. Nguồn buổi/trang và ghi chú biên tập lưu ở `scripts/data/final-review-reading-listening-theory.json`. Các thẻ có phần **Cụm từ cần nhớ**, chia nhóm theo nội dung bài giảng: bảng Cụm từ – Nghĩa – Cách nhận diện/lưu ý. Mondai 1 có đủ nhóm thứ tự, yêu cầu/gợi ý, nhận lời, không cần/đã làm; các Mondai khác có bảng nhận diện riêng. Trên mobile, mỗi hàng bảng xếp dọc; mở thẻ trên desktop sẽ dùng đủ chiều rộng. Mondai 7 không có bảng cụm từ riêng trong nguồn nên chỉ giữ hướng dẫn tra điều kiện, không tự tạo thêm bảng.

Các trang sau nằm trong section **Ôn tủ trước thi** của danh mục; danh sách tĩnh không cộng vào count topic practice (các bộ MCQ ngày 1–3 vẫn nằm trong `topics.json`).

| Tài liệu | Nội dung | Cách học |
| --- | --- | --- |
| [Tổng ôn trước giờ thi](https://ytborgs.github.io/jlpt-countdown/exam-final-review.html) | Mở đầu bằng **0. Kế hoạch giữ điểm sát ngày thi**: tự nhớ từ chưa thuộc → làm câu luyện và sửa lỗi → rà ngữ pháp, đọc, nghe và bài ★; ưu tiên phần yếu. Có 100 từ ưu tiên, 43 câu luyện và 10 nhóm ngữ pháp. Các trường hợp lặp lại có ví dụ, dịch nghĩa và giải thích trong phần mở rộng. Lọc: Top 100 · Top 101–300 (chỉ mục đã kiểm chứng; hiện 144, không thêm mục chưa kiểm chứng) · **Thiếu ở Ngày 1–3** (không thấy mặt chữ) · **Chưa đồng bộ** (chưa có mapping chính xác, gồm cả mục thiếu) · Đã/Chưa thuộc. Số lượng lấy từ dữ liệu, không ghi cứng trong JS. | **Đã nhớ đồng bộ hai chiều** với Ngày 1–3 qua `sync_targets` (khớp từ+đọc): mục đã đánh dấu ở Ngày 1–3 tự hiện đã nhớ, đánh dấu/bỏ đánh dấu ở Tổng ôn ghi lại cả trang Ngày 1–3. Mục chưa đồng bộ chỉ lưu ở trang Tổng ôn. Giữ khóa localStorage và ID cũ. |
| [Tổng ôn — bảng CTNP N3](https://ytborgs.github.io/jlpt-countdown/exam-final-review.html#grammar-condensed-n3) | Trong mục **3. Ngữ pháp**, mở/thu gọn **Bảng tổng hợp CTNP N3**: tra theo câu 1–13, xem 77 cụm mẫu trong 12 nhóm; mỗi nhóm mở riêng. Desktop dùng bảng, mobile xếp dọc không kéo ngang. | Trích mẫu và nghĩa từ phần N3 của bản cô đọng, trang 5–17 bản đính kèm. Tần suất/vị trí là thống kê của nguồn, chưa đối chiếu độc lập; không gán mẫu cụ thể vào từng vị trí câu. Dữ liệu: `scripts/data/final-review-condensed-grammar.json`. Không thêm bài tập hay thay đáp án/tiến độ. |
| [Tổng ôn — câu luyện](https://ytborgs.github.io/jlpt-countdown/study.html#final-review-quiz) | 43 câu biên soạn (`ai_compiled`), không phải đề gốc; câu thuộc loại trùng nguyên văn / cùng câu đề đã được viết câu mới. Furigana cho từ Kanji trong đề, trừ phần được hỏi ở câu Kanji. | Chấm bình thường; giải thích từng phương án; câu ★ có thứ tự đầy đủ, câu hoàn chỉnh có furigana. Nội dung do AI biên soạn, **chưa có người review** (`review_status`). Hạn chế: đề câu ★ hiển thị không furigana (chỉ câu hoàn chỉnh trong giải thích có). |
| [Ngày 1 - Danh sách Kanji](https://ytborgs.github.io/jlpt-countdown/exam-kanji-day-1-list.html) | 282 mục chọn lọc: cách đọc, Hán–Việt và nghĩa Việt; XH cũ chỉ giữ trong dữ liệu, không hiển thị. | Đã nhớ từng mục, bộ đếm và lưu trên thiết bị; desktop 3 cột, mobile một cột với Kanji lớn. Bên cạnh chữ đậm có furigana là bản chữ nét thường, màu nhạt, không furigana để luyện nhận diện như đề thi. Chip trọng điểm (khi khớp chính xác với phân tích đề) + lọc **Trọng điểm**; thống kê 32 kỳ trong `<details>`. Nút **Trắc nghiệm →** mở tài liệu 215 câu ngày 1; tiếp tục bằng **Ôn nhanh** để làm bài. |
| [Ngày 1 - Trắc nghiệm kanji: tài liệu đọc](https://ytborgs.github.io/jlpt-countdown/exam-kanji-day-1.html) | 215 câu với đáp án/chú giải hiển thị sẵn. | Đọc ôn, chuyển mốc câu và bấm Ôn nhanh để làm bài. |
| [Ngày 1 - Trắc nghiệm kanji: làm bài](https://ytborgs.github.io/jlpt-countdown/study.html#kanji-day-1-quiz) | 215 câu, dùng hệ thống practice chung. | Lọc câu sai, Phiên, giải thích; sau chọn hiện Kanji, cách đọc, Hán–Việt và nghĩa của đáp án đúng. |
| [Ngày 2 - Danh sách từ vựng](https://ytborgs.github.io/jlpt-countdown/exam-vocab-day-2.html) | 540 từ chọn lọc; 496 mục hiện có Hán–Việt; giữ cách đọc và nghĩa. XH cũ chỉ giữ trong dữ liệu, không hiển thị. | Đã nhớ từng từ và bộ đếm; desktop 3 cột từ 900px, mobile một cột với Kanji 28px ở dạng thẻ. Từ có Kanji kèm bản chữ nét thường, màu nhạt, không furigana; từ chỉ có kana không thêm bản lặp. Chip/lọc trọng điểm và thống kê kỳ giống Ngày 1 khi id khớp phân tích đề. |
| [Ngày 2 - Trắc nghiệm từ vựng: tài liệu đọc](https://ytborgs.github.io/jlpt-countdown/exam-vocab-day-2-quiz.html) | 240 câu MCQ; HV IN HOA; katakana kèm EN khi có. | Đọc ôn đáp án/chú giải; chuyển sang Ôn nhanh để làm bài. |
| [Ngày 2 - Trắc nghiệm từ vựng: làm bài](https://ytborgs.github.io/jlpt-countdown/study.html#vocab-day-2-quiz) | 240 câu, practice chung (Phiên / 2 phiên). | Sau khi chọn: hiện ngay đáp án đúng + nghĩa + giải thích ngắn; bấm **Xem giải thích** nếu muốn chi tiết. |
| [Ngày 3 - 100 câu đồng nghĩa](https://ytborgs.github.io/jlpt-countdown/exam-synonym-day-3.html) | 100 cặp đồng nghĩa; HV IN HOA khi có. | Đã nhớ từng câu; desktop 3 cột, mobile một cột. Cặp có Kanji thêm dòng đầy đủ nét thường, màu nhạt, không furigana dưới cặp đậm; cặp chỉ có kana không thêm dòng lặp. Chip/lọc trọng điểm + thống kê kỳ khi khớp id phân tích đề. |
| [Ngày 3 - Cách dùng đúng của từ](https://ytborgs.github.io/jlpt-countdown/exam-usage-day-3.html) | 140 câu chọn câu dùng đúng; HV IN HOA. | Đọc ôn đáp án/sửa sai; Ôn nhanh để làm bài. |
| [Ngày 3 - Cách dùng: làm bài](https://ytborgs.github.io/jlpt-countdown/study.html#usage-day-3-quiz) | 140 câu practice chung. | Sau chọn: đáp án đúng + nghĩa + giải thích ngắn; **Xem giải thích** để xem chi tiết. |
| [Ngày 3 - Trắc nghiệm đồng nghĩa](https://ytborgs.github.io/jlpt-countdown/exam-synonym-day-3-quiz.html) | 150 câu; HV IN HOA; EN khi có. | Đọc ôn; câu 16 & 104 không có ✓ trong nguồn. |
| [Ngày 3 - Đồng nghĩa: làm bài](https://ytborgs.github.io/jlpt-countdown/study.html#synonym-day-3-quiz) | 150 câu practice chung. | Giống các phiên ôn nhanh khác; câu không có đáp án không chấm. |
| [Ngày 4 – 50 mẫu ngữ pháp hay ra trong JLPT](https://ytborgs.github.io/jlpt-countdown/study.html#grammar-day-4) | 50 mẫu xếp hạng từ thống kê 32 kỳ. Mỗi mẫu: nghĩa, cấu trúc, cách dùng, ví dụ (furigana + dịch), phân biệt mẫu dễ nhầm, nguồn nội dung; thống kê kỳ giữ nguyên số liệu phân tích đề. | Nội dung biên soạn theo mapping rank → mẫu explicit trong `scripts/data/grammar-day-4-curated.json`, ví dụ tự viết; AI biên soạn, **chưa có người review**. |
| [Ngày 4 - Luyện mẫu ngữ pháp](https://ytborgs.github.io/jlpt-countdown/study.html#grammar-day-4-quiz) | 50 câu, mỗi câu kiểm tra đúng một mẫu tương ứng; 4 phương án, một đáp án, giải thích từng phương án, dịch tiếng Việt. | `answer_source=ai_compiled`; vị trí đáp án phân bố đều; không có câu fallback/placeholder. |
| [Ngày 4b – 75 cấu trúc chủ yếu của N3](https://ytborgs.github.io/jlpt-countdown/grammar-75.html) | Đối chiếu danh sách 75 cấu trúc ôn tủ với Ngày 4: 32 cấu trúc đã có (hiện luôn nghĩa, cấu trúc, ví dụ lấy từ Ngày 4, không phải bấm sang trang khác) và 43 cấu trúc bổ sung với nghĩa, ví dụ tự biên soạn (furigana, dịch), ghi chú phân biệt; số kỳ trong thống kê 32 kỳ chỉ hiện khi có dữ liệu. | Chỉ đọc, lọc Đã có / Bổ sung, bật tắt furigana; không ghi tiến độ và không nằm trong `topics.json`. Ngày 4 giữ nguyên Top 50. |

**Đã nhớ** trên ba danh sách Ngày 1–3 lưu theo từng trang, không tự chuyển thành điểm trắc nghiệm; các mục có `sync_targets` được đồng bộ hai chiều với Tổng ôn như mô tả ở trên. **XH** cũ chỉ còn trong dữ liệu nguồn, không hiển thị; bộ lọc Trọng điểm dùng hạng trong thống kê 32 kỳ.

Trắc nghiệm Kanji ngày 1 ẩn furigana ở từ cần hỏi. Năm câu có phương án in trùng nhau chấp nhận các key tương đương đã đánh dấu trong tài liệu; không tự tạo đáp án mới.

### Thi mô phỏng JLPT N3

Nhóm nằm sau Danh sách tổng hợp trắc nghiệm trên màn hình Ôn tủ. Đề **tự biên soạn** theo xu hướng đề N3 2010–2026 (không phải đề chính thức của JEES, không dự đoán chắc chắn đề thi). Đáp án và giải thích ở trạng thái `self_checked`: đã soát nội bộ, **chưa có người bản ngữ duyệt**; không dùng nhãn `verified`/`official`.

| Trang | Nội dung |
| --- | --- |
| `mock.html?set=mock-n3-01` | Mock Test 01: 73 câu viết (từ vựng 35, ngữ pháp 22, đọc hiểu 16). |
| `mock.html?set=mini-mock-n3-01` | Mini Mock 01: 40 câu trọng điểm (từ vựng 26, ngữ pháp và đọc hiểu 14). |
| `mock-listening.html` | Luyện nghe mô phỏng: 16 câu (Mock 10 + Mini 6), tách riêng vì âm thanh do giọng máy tạo ra và cấu trúc rút gọn, không giống đề nghe thật. |

- **Thi thử (tính giờ):** chia hai phần như đề thật. Mock Test: 文字・語彙 30 phút, 文法・読解 70 phút. Mini Mock: 20 + 25 phút (tỷ lệ theo số câu). Trước khi nộp không hiện đáp án, dịch, giải thích hay furigana thêm. Chuyển câu tự do, đánh dấu xem lại, danh sách câu (đã chọn / đánh dấu), đếm số câu chưa làm. Bài đang làm và thời gian còn lại tự lưu; mở lại trang thì đồng hồ tiếp tục từ số phút còn lại lúc đóng. Chấm khi nộp hoặc khi hết giờ từng phần. Kết quả chỉ là **tỷ lệ câu đúng** theo Mondai, không quy đổi sang điểm JLPT chính thức.
- **Luyện tập:** hiện đáp án và giải thích ngay sau khi chọn (dịch, lý do đúng/sai từng phương án, câu ★ hoàn chỉnh); furigana bật/tắt; lọc Chưa làm / Đúng / Sai và theo Mondai; Phiên; **Làm lại câu sai**.
- **Nghe:** âm thanh chỉ phát khi chạm nút phát (Safari iOS). Lời thoại, câu hỏi và đáp án chỉ hiện sau khi chọn. Dạng 概要理解 và 即時応答 không hiện lựa chọn như đề thật (có nút hiện để luyện).
- Tiến độ lưu riêng ở `localStorage` key `jlpt-mock-v1`; không đọc hay ghi các key của bộ học khác. Service worker không chặn yêu cầu âm thanh (Range), nên nghe cần mạng.
- Dữ liệu ở `study-data/mock/` (`mock-n3-01.json`, `mini-mock-n3-01.json`, `*-listening.json`, `audio/*.m4a`); không thêm vào `topics.json`. Furigana của đề tạo tự động, đã đối chiếu khớp văn bản; Mondai 1 không ghi ruby cho từ gạch chân, Mondai 2 không ruby ở phương án.

<a id="danh-muc"></a>
## Danh mục tài liệu

Nguồn danh mục là [`study-data/topics.json`](study-data/topics.json): **58 topic**. Các bảng dưới phản ánh `group` dùng cho bộ lọc giao diện; một số bộ thuộc nhóm Từ vựng & Hán tự vẫn chứa câu hỏi `type: practice`. Danh sách ôn tủ tĩnh, bảng Ngày 4b, bảng Katakana và các đề mock độc lập được mô tả riêng, không cộng thêm vào 58 topic.

### Ngữ pháp — 10 bộ

| Bộ tài liệu | Số mục/câu | ID |
| --- | ---: | --- |
| Ngữ pháp cơ bản | 80 | `grammar` |
| Ngữ pháp N3–N2 theo SET | 42 | `grammar-set` |
| Bí kíp ngữ pháp N3 | 30 | `bi-kip` |
| Ngữ pháp Ebook N3 | 39 | `ebook-grammar` |
| Ngữ pháp N4 nâng cao hay gặp ở N3 | 11 | `grammar-n4-nang-cao` |
| 10 ngữ pháp ～ない hay gặp | 10 | `grammar-nai-10` |
| 15 mẫu giao tiếp hay dùng | 15 | `grammar-15-mau` |
| Phó từ đi kèm mẫu câu đặc định | 15 | `grammar-pho-tu-mau` |
| NP N3 theo chủ đề (partial) | 48 | `grammar-theo-chu-de` |
| Ngày 4 - Ngữ pháp trọng điểm | 50 | `grammar-day-4` |

### Từ vựng & Hán tự — 23 bộ

| Bộ tài liệu | Số mục/câu | ID |
| --- | ---: | --- |
| Hán tự N3 | 420 | `kanji` |
| Động từ phức hợp | 78 | `verbs` |
| Tự động từ / Tha động từ | 141 | `jido-tado` |
| Thành ngữ / tượng thanh (sổ tay) | 70 | `so-tay-idioms` |
| Mondai 3 từ vựng — Phần 1 | 80 | `mondai3-vocab-p1` |
| Mondai 3 từ vựng — Phần 2 | 100 | `mondai3-vocab-p2` |
| Cách dùng từ HQ — Mondai 5 | 90 | `cach-dung-tu-hq` |
| Từ gần nghĩa HQ — Phần 1 | 90 | `gan-nghia-hq-p1` |
| Từ gần nghĩa HQ — Phần 2 | 60 | `gan-nghia-hq-p2` |
| Tổng hợp phó từ N3 | 81 | `adverbs` |
| Phó từ với mẫu câu đặc định | 25 | `adverb-patterns` |
| Từ nối đọc hiểu | 43 | `connectors` |
| Soumatome N3 Kanji | 282 | `soumatome-kanji` |
| 87 từ láy thường gặp | 87 | `tu-lay-87` |
| 100 từ láy tiếng Nhật | 100 | `tu-lay-100` |
| Từ đồng âm khác nghĩa | 73 | `dong-am` |
| Quán dụng ngữ (cơ thể) | 54 | `quan-dung-ngu` |
| Tượng thanh / tượng hình | 19 | `tuong-thanh` |
| Speed Master N3 (chủ đề) | 952 | `speed-master-n3` |
| Phó từ đuôi り | 19 | `pho-tu-duoi-ri` |
| Từ liên quan chi phí | 41 | `tu-chi-phi` |
| Từ nối (collection 7 trang) | 48 | `tu-noi-collection` |
| Sổ tay phó từ N3 | 180 | `so-tay-pho-tu` |

### Trắc nghiệm — 19 bộ

| Bộ tài liệu | Số mục/câu | ID |
| --- | ---: | --- |
| Trắc nghiệm Hán tự | 96 | `kanji-quiz` |
| 192 câu TN Kanji N3 | 192 | `kanji-quiz-192` |
| Từ đồng nghĩa dễ nhầm | 30 | `synonyms` |
| 50 câu cách dùng từ | 50 | `usage-quiz` |
| Câu hỏi khó dễ lừa | 30 | `hard-quiz` |
| Từ gần nghĩa các năm | 70 | `near-synonyms` |
| Chuyên Kanji — Phần 1 | 40 | `chuyen-kanji-p1` |
| Chuyên Kanji — Phần 2 | 40 | `chuyen-kanji-p2` |
| 84 câu sắp xếp dấu sao N3 | 84 | `star-rearrange` |
| Đọc hiểu N3 (pilot ngắn) | 50 | `dokkai-n3-pilot` |
| Đọc hiểu N3 (trung bình) | 90 | `dokkai-n3-medium` |
| Đọc hiểu N3 (dài) | 80 | `dokkai-n3-long` |
| Đọc hiểu N3 (tìm thông tin) | 30 | `dokkai-n3-info` |
| Ngày 4 - Luyện mẫu ngữ pháp | 50 | `grammar-day-4-quiz` |
| Tổng ôn — 43 câu tái dùng (biên soạn) | 43 | `final-review-quiz` |
| Ngày 1 - Trắc nghiệm kanji | 215 | `kanji-day-1-quiz` |
| Ngày 2 - Trắc nghiệm từ vựng | 240 | `vocab-day-2-quiz` |
| Ngày 3 - Cách dùng đúng của từ | 140 | `usage-day-3-quiz` |
| Ngày 3 - Trắc nghiệm đồng nghĩa | 150 | `synonym-day-3-quiz` |

### Mẹo & bí kíp — 6 bộ

| Bộ tài liệu | Số mục/câu | ID |
| --- | ---: | --- |
| Bí kíp N3 (bản đáp án) | 30 | `bi-kip-answers` |
| Bí kíp trúng tủ N3 | 84 | `exam-tips` |
| Điểm quan trọng nghe Mondai 1 | 7 | `nghe-mondai1-tips` |
| Bí kíp Choukai Mondai 4 | 8 | `choukai-md4-tips` |
| Bí kíp Choukai Mondai 5 | 4 | `choukai-md5-tips` |
| Bí kíp bài dấu sao | 5 | `bikip-dau-sao-tips` |

### Collection theo thư mục

Lối vào **Tài liệu tổng hợp kiến thức N3** dùng [`study-data/collections.json`](study-data/collections.json), trỏ tới các topic đã có và dùng chung tiến độ, không nhân bản nội dung:

| Thư mục | Số bộ đã gắn |
| --- | ---: |
| Chuyên từ vựng các năm | 7 |
| Hán tự | 2 |
| Nghe hiểu | 3 |
| Ngữ pháp | 8 |
| Từ vựng | 12 |
| Đọc hiểu | 4 |

Route collection: `#pack/tong-hop`; thư mục: `#pack/tong-hop/<folder-id>`; bài học tiếp tục dùng `#<topic-id>`. Tìm kiếm trong collection/thư mục chỉ áp dụng cho phạm vi đang mở. Các bộ nghe hiện là **mẹo đọc, chưa có audio**.

<a id="du-lieu"></a>
## Dữ liệu và nguồn đáp án

- Dữ liệu học nằm trong `study-data/`; `grammar.json` ở root là nguồn cho trang countdown/thư viện ngữ pháp.
- Các kiểu thẻ chính: `grammar`, `vocabulary`, `kanji`, `practice`, `reading`, `tips`. Trường hiển thị và giải thích phụ thuộc dữ liệu từng bộ.
- Giữ nguyên `correct_answer`, `correct_answers` nếu có, `answer_source`, thông tin nguồn và `needs_verify`. Các nguồn như `visual_annotation`, `visual_transcription`, `source_printed` hoặc `linguistic` **không tự đồng nghĩa với official JLPT**.
- Phần giải thích `linguistic` là nội dung bổ sung ôn tập, tách biệt với bằng chứng của đáp án. Không suy đoán key cho câu đang để `null`.
- Furigana dùng `*_ruby`: các đoạn `text` phải ghép đúng văn bản gốc và có `reading` mới dựng ruby; sai khớp thì fallback. Không tự sinh furigana bằng dịch vụ ngoài ở client.
- Trắc nghiệm đọc Kanji ẩn cách đọc tại từ đích để không lộ đáp án. Ví dụ học từ vựng/từ nối có thể tô từ đích mà vẫn giữ ruby.
- Bộ còn OCR, bản trích một phần hoặc `needs_verify` cần đối chiếu tiếp; số lượng hợp lệ không chứng minh toàn bộ nội dung đã được kiểm chứng ngôn ngữ.

Không đưa `_work`, PDF nguồn hoặc thư mục runtime vào bản website. Các script tạo dữ liệu cần nguồn và dependency riêng; việc chạy website không cần trích xuất lại PDF.

<a id="ban-quyen"></a>
## Nguồn tài liệu và bản quyền

Tài liệu được tổng hợp từ các nguồn chia sẻ công khai để ôn tập JLPT, miễn phí và không kinh doanh. Quyền đối với tài liệu gốc thuộc tác giả hoặc chủ sở hữu tương ứng.

Việc tài liệu được chia sẻ công khai hoặc sử dụng phi thương mại không đồng nghĩa với việc được tự do sao chép, sửa đổi hay phân phối lại. Việc sử dụng cần tuân thủ giấy phép, sự cho phép của chủ sở hữu hoặc ngoại lệ pháp luật áp dụng.

Dự án không nhận quyền sở hữu đối với tài liệu bên thứ ba; thông báo này không cấp lại giấy phép cho các tài liệu đó. Các bản dịch, furigana và giải thích bổ sung phục vụ việc học, có thể có sai sót và không đại diện cho tác giả gốc.

Nếu bạn là tác giả/chủ sở hữu hoặc phát hiện vấn đề về nguồn, vui lòng gửi URL trang, nội dung liên quan và thông tin nguồn để đề nghị ghi nhận tác giả, chỉnh sửa hoặc gỡ tài liệu. Dự án sẽ xem xét và xử lý sau khi xác minh. [Mở yêu cầu trên GitHub](https://github.com/ytborgs/jlpt-countdown/issues/new).

Thông báo cũng có tại **[Cài đặt → Nguồn tài liệu & bản quyền](https://ytborgs.github.io/jlpt-countdown/settings.html#copyright)**; mở phần chi tiết để xem hướng dẫn gửi yêu cầu. Khi thêm tài liệu, ghi nguồn và điều kiện sử dụng nếu xác định được; không mặc định một bản chia sẻ công khai đã có quyền tái phân phối. Tham khảo [hướng dẫn bản quyền của WIPO](https://www.wipo.int/en/web/copyright/faq-copyright).

<a id="luu-tru"></a>
## Lưu tiến độ, giao diện và offline

### Lưu trên thiết bị

| Dữ liệu | Nơi lưu |
| --- | --- |
| Lựa chọn và kết quả practice theo topic | `localStorage`: `jlpt-study-progress-v1` |
| Đã thuộc và Đã nhớ của các danh sách ôn tủ | `localStorage`: `jlpt-study-known-v1`, tách theo topic/trang |
| Thi mô phỏng: bài đang làm, giờ còn lại, luyện tập, nghe | `localStorage`: `jlpt-mock-v1` |
| Giao diện Theo hệ thống / Sáng / Tối | `localStorage`: `jlpt-n3-theme-v1` |
| Tên, ngạn ngữ và ngữ pháp lượt trước | Các key `jlpt-n3-*` trong `localStorage` |
| Vị trí danh mục, tìm kiếm, ngữ cảnh quay về thư mục | `sessionStorage` |

Không cần tài khoản; tiến độ **không đồng bộ lên server hoặc giữa thiết bị/trình duyệt**. Xóa dữ liệu website có thể làm mất tiến độ. Khi sửa source, không đổi key hoặc ID ổn định tùy tiện.

### Giao diện và biểu tượng màn hình chính

Chọn **Cài đặt → Giao diện → Theo hệ thống / Sáng / Tối**. Lựa chọn áp dụng trên các trang và được đồng bộ giữa các tab cùng trình duyệt.

Trên iPhone, có thể dùng **Safari → Chia sẻ → Thêm vào Màn hình chính** để mở web app bằng biểu tượng. Đây là lối mở ứng dụng; countdown chỉ cập nhật khi trang đang chạy, không phải widget Home Screen realtime.

### Offline và cập nhật phiên bản

`sw.js` precache các tài nguyên trong `ASSETS`; các trang/dữ liệu tải thành công cũng được cache khi truy cập. Để học offline, mở trước trang và bộ cần dùng khi có mạng; không mặc định toàn bộ 58 topic và các bộ độc lập đã được tải sẵn.

Khi có bản mới, website hiện **Đã có phiên bản mới → Cập nhật**. Worker chờ người dùng bấm cập nhật; không tự ép kích hoạt lúc cài. Trang Study có trạng thái lỗi tải và thao tác thử lại/tải bản mới. Cập nhật thông thường không cần xóa dữ liệu học.

<a id="chay-local"></a>
## Chạy trên máy cá nhân và kiểm thử

### Chạy website

Cần Git, Python 3 và trình duyệt hiện đại. Website không có bước npm install, bundler hoặc build ứng dụng.

```bash
git clone https://github.com/ytborgs/jlpt-countdown.git
cd jlpt-countdown
python3 -m http.server 8000
```

Mở [http://localhost:8000](http://localhost:8000). Không mở trực tiếp bằng `file://`: module/JSON cần HTTP; service worker cần localhost hoặc HTTPS.

### Kiểm tra tự động

Cần **Node.js 20+** để chạy các script kiểm tra; workflow hiện dùng Node 20.

```bash
node scripts/validate-study-data.mjs
node scripts/check-asset-versions.mjs
node scripts/test-theme.mjs
node scripts/test-module-upgrade.mjs
node scripts/test-branch-cleanup.mjs
```

Các test có import module kèm `?v=` dùng hook có sẵn:

```bash
for test in test-storage-merge test-star-rearrange test-collections-nav test-kanji-day-1 test-kanji-day-1-list test-vocab-day-2 test-synonym-day-3 test-day-3-mcq test-final-review test-grammar-day-4; do
  node --import ./scripts/strip-asset-query-hook.mjs "scripts/$test.mjs" || exit 1
done
```

Kiểm tra dữ liệu ôn tủ và vệ sinh dữ liệu công khai:

```bash
node scripts/test-exam-stats-day-1-3.mjs
node scripts/test-public-data-hygiene.mjs
node --import ./scripts/strip-asset-query-hook.mjs scripts/test-mock-n3.mjs
node scripts/test-grammar-75.mjs
node scripts/test-exam-summary-view.mjs
node --import ./scripts/strip-asset-query-hook.mjs scripts/test-quiz-summary.mjs
python3 scripts/build-quiz-summary-catalog.py --check
python3 scripts/enrich-quiz-summary-language.py --check
python3 scripts/build-reading-passage-ruby.py --check
python3 scripts/check-quiz-summary-solutions.py
```

`test-exam-summary-view` kiểm tra chuyển Bảng tổng hợp/Dạng thẻ và giữ các nút ghi nhớ. `test-quiz-summary` kiểm tra danh mục 28 bộ, 2.269 câu, câu không key, bản dịch, ruby và tab Nhật–Việt; các lệnh Python `--check` đối chiếu dữ liệu đã sinh mà không cần cài từ điển. Khi sinh lại furigana mới cần các dependency nêu ở mục Danh sách tổng hợp trắc nghiệm.

`test-mock-n3` kiểm tra schema và số câu (73 / 40 / 10 / 6), đáp án và phân tích từng phương án, ruby khớp văn bản, đường dẫn và số file âm thanh, đồng hồ (hết giờ, nộp, khôi phục sau tải lại), không lộ đáp án ở chế độ thi, và dữ liệu không chứa đường dẫn máy cá nhân.

`test-grammar-day-4` và `test-final-review` kiểm tra câu trùng, placeholder/fallback, phân bố vị trí đáp án, đáp án khớp đúng mẫu, trường bắt buộc, ruby có reading và ghép đúng chuỗi, đồng bộ Đã nhớ hai chiều và số lượng bộ lọc. Các test này không thay thế việc người review nội dung tiếng Nhật.

Tạo lại dữ liệu: `python3 scripts/build-grammar-day-4.py` (Ngày 4) và `python3 scripts/build-final-review.py` (Tổng ôn; đọc thêm `scripts/data/final-review-tips.json`, áp overlay `scripts/data/final-review-curation.json` theo ID lên dữ liệu đã biên dịch).

Workflow [`pages.yml`](.github/workflows/pages.yml) kiểm tra và deploy từ main; [`validate-pr.yml`](.github/workflows/validate-pr.yml) chạy cùng các bước validation trên PR vào main, không deploy. Release 71 bỏ lựa chọn/kết quả cũ của 50 câu Ngày 4 và 35 câu Tổng ôn đã đổi nội dung hoặc thứ tự phương án; giữ 8 câu Tổng ôn không đổi, các bộ đề khác và trạng thái Đã nhớ.

### Kiểm tra giao diện khi thay đổi tính năng

- Desktop/mobile và Sáng/Tối; header, mốc chuyển câu, nội dung dài và thao tác bàn phím.
- Practice: đúng/sai, câu không key, modal, bộ lọc, tải lại giữ tiến độ.
- Học ghi nhớ: đánh dấu/bỏ dấu, flashcard và tải lại.
- Trang danh sách riêng: đủ mục, Hán–Việt/furigana còn nguyên, Đã nhớ hoạt động và layout không bị mất sau khi tạo lại HTML.
- Khi đổi cache/module: mở tab bản cũ rồi cập nhật sang bản mới; không xóa tiến độ để né lỗi.

<a id="cau-truc"></a>
## Cấu trúc source

| File/thư mục | Vai trò |
| --- | --- |
| `index.html` | Countdown, lời chào, ngạn ngữ, ngữ pháp ngẫu nhiên và lối vào học. |
| `grammar.html`, `grammar.js`, `grammar.css`, `grammar.json` | Thư viện ngữ pháp, tìm kiếm, thẻ và helper ruby dùng chung. |
| `study.html`, `study.js`, `study.css` | Shell tài liệu, điều hướng, danh mục, bộ lọc và kết nối các module học. |
| `study-render.js` | Dựng thẻ, stem/target, phản hồi và modal giải thích. |
| `study-session.js` | Đáp án hợp lệ, hàng đợi và điều khiển Phiên. |
| `study-flash.js` | Flashcard, lật thẻ, hàng đợi và cập nhật ghi nhớ. |
| `study-storage.js` | Lưu/khôi phục tiến độ, Đã thuộc và trạng thái danh mục. |
| `study-data/topics.json`, `collections.json`, `*.json` | Danh mục, quan hệ thư mục và dữ liệu bài học. |
| `exam-prep.html` | Danh mục Ôn tủ: tổng hợp trắc nghiệm, thi mô phỏng, Tổng ôn và Ngày 1–4b. |
| `exam-quiz-summary.*`, `exam-quiz-summary-render.js`, `exam-quiz-summary-catalog.css` | Xem nhanh câu hỏi/đáp án, ngôn ngữ bổ sung và tab Nhật–Việt, không ghi tiến độ. |
| `study-data/quiz-summary-catalog.json`, `study-data/quiz-summary/` | Danh mục tự sinh, dữ liệu hiển thị/ruby và bản dịch/giải thích bổ sung. |
| `exam-summary-view.*` | Chuyển Bảng tổng hợp/Dạng thẻ trên danh sách Ngày 1–3 và Ngày 4. |
| `exam-review-header.*`, `exam-prep-list-stats.*` | Header gọn, menu Đi tới, lọc và thống kê danh sách. |
| `exam-final-review.*`, `exam-final-review-sync.js` | Tổng ôn, nhóm mẹo/lý thuyết, thu gọn và đồng bộ Đã nhớ với Ngày 1–3. |
| `grammar-75.*`, `study-data/grammar-75-crosscheck.json` | Ngày 4b: đối chiếu 32 cấu trúc đã có và 43 cấu trúc bổ sung. |
| `exam-kanji-day-1.html` | Tài liệu đọc 215 câu có sẵn đáp án. |
| `exam-kanji-day-1-list.*`, `exam-vocab-day-2.*` | Danh sách ôn tủ, layout responsive và Đã nhớ. |
| `mock.html`, `mock.js`, `mock-core.js`, `mock-render.js`, `mock-listening.html`, `mock-listening.js`, `mock.css` | Thi mô phỏng: logic thuần (giờ, chấm, lưu), dựng giao diện, trang nghe. |
| `study-data/mock/` | Đề mô phỏng (JSON) và âm thanh `.m4a`. |
| `settings.html`, `profile.html`, `settings.js`, `settings.css` | Cài đặt, sửa tên và thông báo nguồn/bản quyền với liên kết gửi yêu cầu. |
| `theme.js`, `theme.css` | Lựa chọn và token màu Sáng/Tối. |
| `release.js`, `sw.js`, `register-sw.js` | Phiên bản tài nguyên, cache và thông báo cập nhật. |
| `manifest.webmanifest`, `icon.svg`, `apple-touch-icon.png` | Metadata và biểu tượng web app. |
| `scripts/` | Tạo dữ liệu/trang, validator và kiểm tra hồi quy. |
| `.github/workflows/pages.yml` | Kiểm tra và triển khai Pages từ `main`. |
| `.github/workflows/cleanup-merged-branches.yml`, `.github/scripts/cleanup-merged-branches.cjs` | Tự dọn branch feature đã merge, giữ các branch chưa đủ điều kiện. |
| `AGENTS.md` | Hướng dẫn bảo trì source và cập nhật tài liệu. |

<a id="cap-nhat"></a>
## Quy trình cập nhật

### README phải đi cùng tính năng

Khi thêm hoặc đổi một tính năng, cập nhật **trong cùng commit/PR**:

- Mô tả chức năng và thao tác sử dụng ở đúng mục; tên hiển thị/đường dẫn phải khớp UI.
- Bộ dữ liệu mới hoặc count đổi: cập nhật danh mục từ `topics.json`; tài liệu độc lập cập nhật mục Ôn tủ trước thi.
- Nếu đổi lưu trữ, offline, cài đặt hoặc công cụ: cập nhật mục tương ứng và ghi rõ giới hạn thực tế.
- Gỡ/sửa mô tả cũ gây mâu thuẫn; không chỉ nối thêm ghi chú ở cuối README.

Với sửa lỗi không đổi cách dùng, chỉ cập nhật README nếu hướng dẫn/giới hạn hiện có không còn đúng. Thay đổi thuần tài liệu không cần tăng cache hoặc phiên bản tài nguyên.

### Dữ liệu và trang được sinh bằng script

1. Giữ ID ổn định để bảo toàn tiến độ; kiểm tra `items.length === topic.count` cho từng topic.
2. Giữ đáp án/nguồn gốc, kiểm tra ruby, field bắt buộc và các trường chưa xác minh.
3. Nếu chỉnh trang sinh tự động, sửa cả generator để lần tái tạo sau giữ CSS, JS, Hán–Việt và Đã nhớ.
4. Chạy validator và test phù hợp; kiểm tra diff không vô tình đưa `_work` hoặc dữ liệu trung gian vào repo.

Các generator hiện có: `scripts/build-kanji-day-1.py`, `scripts/build-kanji-day-1-list.py`, `scripts/build-vocab-day-2.py`, `scripts/build-vocab-day-2-quiz.py`, `scripts/build-synonym-day-3.py`, `scripts/build-day-3-mcq.py`, `scripts/build-exam-stats-day-1-3.py` (xuất `study-data/exam-stats-day-1-3.json`; nguồn phân tích đề qua `N3_CLAUDE_ANALYSIS_DIR` trên máy build, không commit thư mục đó). PDF/JSON/HTML nguồn local qua env (`N3_KANJI_DAY1_PDF_DIR`, `N3_VOCAB_DAY2_PDF_DIR`, `N3_VOCAB_DAY2_DATA`, `N3_SYNONYM_DAY3_PDF_DIR`, `N3_DAY3_HTML_DIR`) hoặc `study-materials/…` trong repo — không hardcode path máy. HV trên trang ôn tủ/quiz: IN HOA; katakana kèm EN khi nguồn có. Không coi bước regenerate là bắt buộc để chạy website.

### Tác giả commit và ghi nhận hỗ trợ

Giữ tác giả chính **`ytb997 <ytb.997.main@gmail.com>`** theo quy định repository. Với commit có Codex hỗ trợ, thêm một dòng riêng sau dòng trống ở cuối thông điệp commit:

```text
Co-authored-by: Codex <noreply@openai.com>
```

Giữ nguyên dòng này khi gộp commit hoặc squash. Không sửa lại lịch sử commit cũ chỉ để thêm ghi nhận.

### Dọn branch sau khi merge

Sau khi PR vào branch mặc định đã merge, workflow **Cleanup merged branches** tự dọn branch feature trên GitHub. Workflow cũng rà các branch cũ khi cài đặt/cập nhật phần cleanup; có thể chạy lại qua **Actions → Cleanup merged branches → Run workflow**.

Chỉ xóa khi HEAD hiện tại trùng HEAD của PR đã merge; hỗ trợ cả merge commit và squash. Giữ branch mặc định, branch được bảo vệ, branch có PR đang mở hoặc đã nhận thêm commit chưa merge. Trước khi xóa, đọc lại HEAD/trạng thái bảo vệ để tránh xóa branch vừa thay đổi. Workflow chỉ chạy mã từ branch mặc định, không chạy mã của PR/fork; đóng PR chưa merge không kích hoạt dọn.

Sau khi merge, kiểm tra Actions và danh sách branch để xác nhận kết quả. Việc này chỉ dọn **branch remote**; branch local và dữ liệu học không bị thay đổi. Quy tắc áp dụng cho các lần làm việc sau được ghi trong `AGENTS.md` và `.cursor/rules/git-author-ytb997.mdc`.

### Phiên bản tài nguyên

Khi đổi JS/CSS/data/HTML được cache, tăng `CACHE` trong `sw.js`; thêm tài nguyên mới vào `ASSETS` nếu cần dùng offline. Khi đổi release của module graph, đồng bộ `release.js`, `?v=` trong HTML/import, cấu hình bootstrap và `RELEASE` trong service worker. Dùng `node scripts/check-asset-versions.mjs` để kiểm tra; không ghi cứng số phiên bản hiện tại trong README.

<a id="trien-khai"></a>
## Triển khai GitHub Pages

1. Thiết lập repository **Settings → Pages → Source: GitHub Actions**.
2. Tạo branch và PR vào `main`; chờ workflow **Validate pull request** đạt rồi merge. Push vào `main` sẽ chạy deploy; có thể chạy lại **Deploy GitHub Pages** bằng `workflow_dispatch`.
3. Theo dõi [GitHub Actions](https://github.com/ytborgs/jlpt-countdown/actions): các kiểm tra phải đạt và bước deploy hoàn thành.
4. Mở website, nhận bản cập nhật và kiểm tra trang/tính năng vừa đổi; thử tải lại giữ tiến độ.

Ứng dụng được phục vụ dưới `/jlpt-countdown/`; giữ đường dẫn tài nguyên tương đối để chạy đúng trên project Pages và localhost.

### Chuẩn hóa giao diện ôn tủ

Các thẻ học và phần giải thích chỉ hiển thị kiến thức cần học; thông báo nguồn lặp lại được ẩn ở nhóm Ôn tủ. Metadata nguồn, trạng thái kiểm chứng và cảnh báo câu không chấm vẫn được giữ. Một số cách đọc, nghĩa từ và cấu trúc ngữ pháp được hiệu chỉnh theo review ngôn ngữ; không gán trạng thái người review.

Bộ lọc danh sách Ngày 1–3 dùng hạng ≤300 trong dữ liệu 32 kỳ, không dùng XH. XH cũ chỉ được giữ trong dữ liệu, không hiển thị; bộ lọc hiển thị số mục và hỗ trợ Đã thuộc/Chưa thuộc. Khi thống kê không tải được, Trọng điểm bị vô hiệu hóa thay vì lọc sai.

Release 73: thống nhất thống kê Ngày 1–4, chỉ hiện một chỉ số chính; chi tiết mở rộng phân biệt số kỳ và số lần, không thay đổi dữ liệu gốc.

Release 74: Ôn tủ trước thi có màn hình riêng `exam-prep.html`, mở từ Cài đặt; giữ nguyên URL các tài liệu và tiến độ.

Release 75: Tổng ôn dùng chữ Nhật 28px trên mobile và lặp lại nguyên mặt chữ không furigana màu nhạt cho mục có furigana; giữ nguyên tiến độ học.

Release 75: giải thích nhanh ưu tiên lý do ngôn ngữ, bỏ ghi chú nguồn khỏi nội dung học; giữ metadata gốc.

Release 76: thêm nhóm **Thi mô phỏng JLPT N3** (Mock Test 01, Mini Mock 01, Luyện nghe mô phỏng) trong Ôn tủ; không thay đổi dữ liệu hay tiến độ của các bộ hiện có.

Release 77: hiệu chỉnh ngữ pháp, cách dùng từ, phương án nhiễu và furigana trong đề mô phỏng. Hai câu nghe chấp nhận phản hồi tự nhiên thay thế; giữ audio, ID, dữ liệu tiến độ, và trạng thái self_checked.

Release 78: thêm **Ngày 4b – Đối chiếu 75 cấu trúc** (`grammar-75.html`, dữ liệu `study-data/grammar-75-crosscheck.json`); Ngày 4 và tiến độ học không đổi. Ví dụ mục bổ sung `ai_compiled`, chưa có người bản ngữ duyệt.

Release 79: Ngày 4b hiện trực tiếp nội dung của cấu trúc đã có ở Ngày 4 và ẩn dòng thống kê khi không có dữ liệu.

Release 80: sửa lỗi hiện chữ "null" ở các mục Ngày 4b không có số liệu thống kê (và một nhánh tương tự trong đáp án câu ★).

Release 81: ghi rõ phạm vi từng danh sách ở màn Ôn tủ để tránh hiểu nhầm N3 chỉ có chừng đó: Ngày 1–3 đánh dấu "trọng điểm / chọn lọc, không phải toàn bộ N3"; Ngày 4 đổi tên thành "50 mẫu ngữ pháp hay ra trong JLPT" (xác định qua các năm); Ngày 4b đổi thành "75 cấu trúc chủ yếu của N3".

Release 82: trang Danh sách tổng hợp trắc nghiệm có thêm một dòng ghi rõ kỳ thi JLPT N3 (tháng 7 / tháng 12 của năm nào) mà bộ câu lấy ra, chỉ khi dữ liệu có nhãn kỳ thi xác thực (hiện là "Câu hỏi khó dễ lừa"; "Tổng ôn" ghi là câu biên soạn tham chiếu từ các kỳ thi). Bộ nào không có dữ liệu kỳ thi thì không ghi gì.

Release 83: rà soát toàn bộ trang con của Ôn tủ và ghi **kỳ thi JLPT N3 thật** (`N3: T7/2018`, lặp lại thì `N3: T7/2018, T12/2020`) theo đối chiếu với dữ liệu 32 kỳ. Dữ liệu nằm ở `study-data/exam-sources.json`, sinh bởi `scripts/build-exam-sources.py` (cần `N3_CLAUDE_ANALYSIS_DIR`): câu trắc nghiệm chỉ được ghi khi trùng thân câu và phương án/đích với một câu trong đề; từ, kanji, đồng nghĩa và mẫu ngữ pháp ghi các kỳ mà mục đó được hỏi trực tiếp. Không khớp thì không ghi gì (bộ Mock, Tổng ôn, đọc hiểu, dấu sao, Hán tự… không có câu trùng đề). Nhãn kỳ thi in sẵn trong PDF nguồn ("Câu hỏi khó dễ lừa") không còn được coi là bằng chứng vì 7/30 nhãn lệch so với đề thật.

Release 84: sắp xếp lại các trang con của Ôn tủ theo kỳ thi đã đối chiếu (**STT Order**): mục chưa xác định kỳ đứng trước, sau đó kỳ mới nhất trước (T7/2026 → T7/2010); mục lặp nhiều kỳ xếp theo kỳ gần nhất, và nhãn cũng ghi mới → cũ (`N3: T7/2021, T7/2010`). Chỉ đổi thứ tự hiển thị bằng `exam-order.js` (trang tĩnh) và `exam-quiz-summary.js` (Danh sách tổng hợp); dữ liệu, id và STT gốc không đổi — STT gốc giữ ở `data-source-no`, ẩn khỏi giao diện nên các trang khác dùng chung dữ liệu không bị ảnh hưởng. Ngày 4 (thẻ ngữ pháp) không có cột STT nên giữ nguyên.

Release 85: bài ôn tập ở chế độ **Phiên**: chọn đúng thì sau 5 giây tự sang câu kế (chọn sai thì không tự chuyển; bấm Tiếp/Trước/Bỏ qua hoặc đổi chế độ sẽ hủy bộ đếm).

Release 86: tự sang câu sau khi chọn đúng áp dụng cho **mọi phiên luyện tập** liên kết từ Ôn tủ (24 bộ trong Danh sách tổng hợp, không gồm Mock/nghe vì là bài thi), và hiện đếm ngược 5 → 4 → 3 → 2 → 1 → 0 rồi chuyển (trên dòng trạng thái và nút "Tiếp (n)"). `scripts/test-auto-next-topics.mjs` giữ danh sách này khớp catalog.

