---
title: 4. Xử lý lỗi và Tính nhất quán dữ liệu
short_title: 04. Xử lý lỗi & Nhất quán
label: m1-04-fault-tolerance
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 4. Xử lý lỗi và tính nhất quán dữ liệu

Pipeline dùng trạng thái lưu trên đĩa để phân biệt công việc hoàn tất, kết quả rỗng, phần nguồn chưa đầy đủ và lỗi cần thử lại. Cơ chế này hỗ trợ resume và truy nguyên theo publication/version; không bảo đảm mọi sự cố đều tự phục hồi hoặc mọi request cuối cùng đều thành công.

## 4.1. Phân loại lỗi

Tầng HTTP và các module nghiệp vụ dùng mã lỗi để phân biệt nguyên nhân. Event của lớp bọc stage còn có thể ghi tên lớp ngoại lệ; vì vậy khi phân tích lỗi phải đối chiếu manifest, references và event gốc, không chỉ đếm chuỗi trong event `paper`.

| Nhóm | Ví dụ và cách xử lý |
|:---|:---|
| Lỗi mạng tạm thời | `TIMEOUT`, `NETWORK_ERROR`: retry trong ngân sách; lỗi TLS được xử lý riêng, không mặc định retry |
| Phản hồi HTTP | Retry 408, 429, 500, 502, 503, 504; 404 và lỗi client khác không được retry vô hạn |
| Phản hồi sai nội dung | `INVALID_RESPONSE`: thiếu/sai cấu trúc, nội dung không đúng kỳ vọng |
| Nguồn hỏng hoặc không hỗ trợ | `CORRUPT_SOURCE`, `UNSUPPORTED_FORMAT`: giữ bằng chứng để kiểm tra định dạng và archive |
| Core path không an toàn bị loại | `CORE_ASSETS_SKIPPED`: extraction `partial`, danh sách path bị loại được giữ trong audit |
| Kiểm định không đạt | `SCHEMA_ERROR`: Storage không xác nhận bài hợp lệ; cần tìm nguyên nhân sâu hơn ở từng record |

`NO_TEX_SOURCE` và `NO_REFERENCES_RETURNED` mô tả kết quả rỗng có trạng thái đi kèm, không được gộp với lỗi mạng. Một version không tải được vì 404 vẫn khác với một archive tải thành công nhưng chỉ có PDF; M2 có thể biểu diễn cả hai là không có nguồn parsing nhưng phải giữ provenance để phân biệt.

## 4.2. Pacing và retry

`Throttle` dùng đồng hồ đơn điệu để giãn các lần gọi arXiv, kể cả retry. Với Bounded Pipeline, discovery và download chia sẻ một arXiv lane; tăng extract worker không tăng số request arXiv đồng thời. Semantic Scholar có điều tốc/ngân sách retry riêng.

`max_retries` đếm số lần gọi thêm sau request đầu tiên. `get_retry_delay` đọc `Retry-After` dạng số giây nguyên hoặc HTTP-date có timezone; giá trị sai định dạng chuyển sang exponential backoff. Backoff thường có trần 30 giây; `Retry-After` hợp lệ của HTTP 429/503 có trần 300 giây. Thời điểm trong quá khứ tạo delay bằng 0. Sau retry vẫn áp dụng throttle trước request; không dùng retry để bỏ qua pacing.

Số attempt lỗi là số lần thử, không phải số publication thất bại. Một request có thể lỗi nhiều lần rồi thành công; ngược lại, `completed` của run không có nghĩa mọi paper đã đạt validation.

## 4.3. Ghi nguyên tử và công bố tài nguyên

`write_json_atomic` ghi UTF-8 vào tệp tạm cùng thư mục rồi dùng `os.replace`. Downloader stream vào `.part` và chỉ thay archive đích sau khi tải hoàn tất. Extraction/chuyển đổi chuẩn bị các thư mục và record liên quan trước khi công bố, kiểm tra nguồn đã có thay vì tự ghi đè dữ liệu khác biệt.

Đây là cơ chế theo từng tệp hoặc nhóm tài nguyên có kiểm tra, không phải giao dịch duy nhất cho cả run. Mất điện hoặc dừng tiến trình đột ngột vẫn có thể để lại các record chưa đồng bộ; resume phải kiểm tra manifest, file và audit trước khi tái sử dụng. Nhật ký JSONL ghi nối tiếp không có cùng bảo đảm thay thế nguyên tử như JSON snapshot.

Trong policy giữ/chuyển đổi nguồn, `source_assets_audit.json` liên kết tài nguyên gốc, corpus M1, file dẫn xuất và conversion records. Kiểm tra kích thước đơn thuần không chứng minh nội dung nguyên vẹn; policy này còn dùng checksum/provenance được ghi trong audit. Corpus chỉ được coi là đủ điều kiện dùng lại khi các kiểm tra cache tương ứng đều đạt.

(m1-04-root-cause)=
## 4.4. Cô lập lỗi và truy nguyên

Lỗi download được ghi ở từng version để các version khác còn được xử lý. Các stage được bọc để ghi kết quả và tiếp tục luồng điều phối; khi một paper kết thúc, event `paper` ghi trạng thái và nguyên nhân tổng hợp. `root_error_code` ưu tiên discovery, lỗi download/extract trong manifest, references rồi lỗi stage, tránh để lỗi storage che nguyên nhân dữ liệu thiếu.

Trong `A_PIPELINE`, mỗi job theo dõi `extract_done`, `refs_done` và trạng thái finalizing dưới khóa. Worker hoàn tất sau cùng gọi Storage/Validation rồi giải phóng slot. `finally` của producer gửi tín hiệu dừng và chờ các consumer xử lý hàng đợi khi tiến trình Python còn hoạt động. Cơ chế này không bảo đảm chạy nốt khi runtime bị kill hoặc máy chủ mất kết nối; khi đó dữ liệu bền vững trên đĩa là căn cứ resume.

Nếu không tìm thấy mã nghiệp vụ ở record gốc, event tổng hợp có thể dùng tên lớp ngoại lệ. Báo cáo nguyên nhân cần giữ khác biệt giữa mã ổn định và thông điệp tổng hợp đó.

## 4.5. Resume và phục hồi nguồn

| Công đoạn | Điều kiện tái sử dụng chính |
|:---|:---|
| Discovery | Metadata đạt `ok` và thông tin ngày/version thỏa điều kiện cache; metadata chưa đủ lịch sử ngày có thể được truy vấn lại |
| Download | Manifest ghi download `ok`; giữ archive để phục vụ các bước kiểm tra/trích xuất khi cần |
| Extract | Trạng thái được công bố (`ok`, `empty`, `partial`) và `_completed_source` xác nhận source/manifest/audit nhất quán |
| References | Record `ok` hoặc `empty` theo hợp đồng; lỗi thu thập được thử lại theo luồng chạy |

Dùng lại cùng `run_id` mới là resume của một run; timestamp hoặc ID mới tạo output riêng. Cache đã hoàn tất không được tự chuyển sang policy khác. Khi phát hiện cache không khớp, hệ thống báo lỗi để kiểm tra thay vì tự thay nguồn. `SOURCE_POLICY_NOT_APPLIED` cho biết policy yêu cầu chưa áp dụng lên cache được tái sử dụng.

Các hàm `save_*` của Storage có kiểm tra chống làm giảm thông tin, trong đó manifest hoàn tất được bảo vệ riêng. Tuy nhiên các hook chính cũng dùng `write_json_atomic` trực tiếp; không diễn giải chính sách `save_*` như một lớp bảo vệ chung cho mọi điểm ghi.

Phục hồi chọn lọc dùng `recover_sources` tạo output riêng. Metadata mang `version_scope=recovered_subset`, có thể chứa danh sách version không liên tiếp; đây không phải bằng chứng discovery đã tìm toàn bộ version. `overlay_recovery` ghép các tài nguyên đã xác minh và giữ nguồn gốc của bản thay thế. Checksum, phạm vi ID và version cần theo cùng snapshot được bàn giao cho M2.

(m1-04-validation)=
## 4.6. Kiểm định corpus

`validate_paper` đọc metadata, manifest, nguồn và references; `store_paper` ghi `validation.json`. Validator không tự sửa nội dung nguồn. Báo cáo kiểm tra các nhóm sau:

| Đối tượng | Điều cần kiểm tra |
|:---|:---|
| Định danh | Base ID/version hợp lệ, khớp record và thư mục, không có đường dẫn thoát source root hoặc symlink |
| Metadata | Danh sách version và ngày nhất quán; phân biệt full publication với recovery subset |
| Manifest/source | Trường, trạng thái, định dạng, tệp khai báo, kích thước khi có số đo; chấp nhận các loại nguồn được contract cho phép |
| Nguồn theo policy | Audit/provenance đúng publication/version; đối chiếu extraction với core path bị loại |
| `ok` / `empty` / `partial` | `ok` có TeX hợp lệ theo contract; `empty` không có TeX kèm `NO_TEX_SOURCE`; `partial` có bằng chứng core path bị loại và `CORE_ASSETS_SKIPPED` |
| References | Record rỗng phải nhất quán với trạng thái; thiếu field metadata và reference trùng được báo theo severity |

`source_files` có thể chứa `.tex`, `.bib`, `.bbl` theo hợp đồng; nguồn dẫn xuất của policy preserve/convert dùng `.tex`/`.bib`. `unpacked_total_bytes` có thể null, vì byte dẫn xuất không nhất thiết nhỏ hơn byte giải nén gốc. Không ép một bất đẳng thức giữa hai số đo không cùng phạm vi.

Báo cáo ưu tiên `failed` nếu có error; nếu không, stage còn chạy cho trạng thái `running`, công đoạn chưa thu thập cho `pending`, còn lại `ok`. Warning/info tự nó không biến báo cáo thành failed. Vì vậy cảnh báo `CORE_ASSETS_SKIPPED` và báo cáo validation `ok` có thể cùng xuất hiện: điều đó không xóa extraction `partial` hay xác nhận đã thu đủ nội dung. `store_paper` dùng `SCHEMA_ERROR` khi báo cáo khác `ok`; nguyên nhân gốc vẫn phải đọc ở record liên quan.

`validate_run` còn kiểm tra trùng ID, paper ngoài danh sách và danh tính thư mục. Các kiểm tra này xác nhận hợp đồng/cấu trúc, không chứng minh metadata S2 hoàn toàn đúng, bibliography đầy đủ hoặc mọi nguồn TeX compile được.

Nguồn triển khai: [HTTP](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/utils/http.py), [Extract](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/extract.py), [Storage](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/storage.py), [Validation](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/validation.py), [Bounded Pipeline](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/pipeline.py).
