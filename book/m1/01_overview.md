---
title: 1. Tổng quan thu thập dữ liệu
short_title: 01. Tổng quan
label: m1-01-overview
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 1. Tổng quan thu thập dữ liệu

M1 xây dựng quy trình thu thập dữ liệu từ kho lưu trữ mở arXiv. Với danh sách mã định danh (ID) được phân công, hệ thống xác định toàn bộ phiên bản của từng bài báo, tải mã nguồn $\LaTeX$, trích xuất và chuẩn bị văn bản cho bước phân tích, đồng thời thu thập thông tin tài liệu tham khảo qua API của Semantic Scholar. Kết quả gồm tệp nguồn, bản ghi JSON, nhật ký JSONL và báo cáo kiểm định. Kho dữ liệu M1, tài nguyên gốc phục vụ kiểm tra và đầu vào dẫn xuất cho M2 được lưu riêng để phân biệt nội dung gốc với nội dung chuyển đổi.

Dữ liệu này là đầu vào cho M2 (phân tích cấu trúc LaTeX, trích xuất BibTeX và khử trùng lặp) và M3 (đối sánh BibTeX với siêu dữ liệu tài liệu tham khảo bằng học máy).

## 1.1. Phạm vi dữ liệu

Nhóm được giao 20.000 ID arXiv, chia thành bốn tập gồm 5.000 ID mỗi tập. Đơn vị xử lý là một bài báo cùng toàn bộ phiên bản được hệ thống phát hiện. Dải ID của từng thành viên được xác định như sau:

| MSSV | ID bắt đầu | ID kết thúc | Số ID |
|:---|:---|:---|---:|
| 24120027 | 2507.21659 | 2508.02871 | 5.000 |
| 24120046 | 2507.11659 | 2507.16658 | 5.000 |
| 24120058 | 2507.01659 | 2507.06658 | 5.000 |
| 24120085 | 2505.15666 | 2505.20665 | 5.000 |
| **Tổng cộng** | | | **20.000** |

Hai đầu mút được lấy từ danh sách ID được giao; số ID không đồng nghĩa với số bài thu thập thành công hoặc số phiên bản thực tế.

## 1.2. Công nghệ và cấu hình

Hệ thống được viết bằng Python 3.10 trở lên. Các thư viện chính gồm:

| Thư viện | Vai trò |
|:---|:---|
| `arxiv` | Truy vấn siêu dữ liệu và xác định các phiên bản trong phương án cơ sở |
| `requests` | Gửi yêu cầu HTTP, tải mã nguồn và truy vấn Semantic Scholar |
| `PyYAML` | Đọc tệp cấu hình YAML |
| `psutil` | Đo bộ nhớ và dung lượng đĩa trong quá trình chạy |
| `kagglehub` | Đọc bản dữ liệu siêu dữ liệu trên Kaggle để tham khảo |
| `pytest` | Kiểm thử các thành phần mà không cần kết nối mạng |
| `certifi` | Cung cấp chứng chỉ CA cho kết nối HTTPS |

Các thiết lập được lưu trong tệp YAML. Khi bắt đầu, hệ thống kiểm tra sự hiện diện và kiểu dữ liệu của các tham số bắt buộc. Bảng dưới đây trình bày các tham số của cấu hình cơ sở:

| Tham số | Giá trị | Ý nghĩa |
|:---|:---:|:---|
| `arxiv_delay_seconds` | 3 | Khoảng cách tối thiểu giữa hai yêu cầu tới arXiv (giây) |
| `timeout` | 30 | Thời gian chờ tối đa cho mỗi yêu cầu (giây) |
| `max_retries` | 3 | Số lần thử lại sau lần gọi đầu tiên |
| `s2_max_retries`, `s2_backoff_base_seconds` | 3, 5 | Tối đa ba lần thử lại với thời gian chờ cơ sở năm giây cho Semantic Scholar |
| `user_agent` | Chuỗi nhận diện có địa chỉ email liên hệ | Nhận diện ứng dụng thu thập và cung cấp thông tin liên hệ của người vận hành |
| `run_id` | Mã lần chạy; hỗ trợ `auto` hoặc `{timestamp}` | Tạo mã mới theo thời điểm hoặc giữ mã cũ để tiếp tục lần chạy dang dở |
| `preserve_source_assets` | `true` (mặc định) | Bảo toàn tài nguyên gốc, tạo kho dữ liệu M1 và đầu vào dẫn xuất cho M2 |
| `delete_archive_after_extract` | `false` (mặc định) | Giữ tệp nén nguồn để kiểm tra hoặc chuyển đổi lại |

Khóa API `S2_API_KEY` (nếu có) được đọc từ biến môi trường, không lưu trong kho mã nguồn. Tham số `config_name` xác định phương án thu thập và điều phối:

| `config_name` | Vai trò |
|:---|:---|
| `B` | Phương án cơ sở tuần tự: truy vấn arXiv API và tải mã nguồn qua HTTP |
| `D1` | Phương án so sánh: truy vấn OAI-PMH và tải mã nguồn qua HTTP |
| `A_BATCH` | Biến thể của `B` tổ chức truy vấn theo lô |
| `A_PIPELINE` | Biến thể của `B` điều phối các công đoạn đồng thời bằng hàng đợi có giới hạn |

Nhóm cũng triển khai phương án sử dụng bản dữ liệu Kaggle để tham khảo. Sau khi so sánh các công cụ thu thập, nhóm chọn arXiv API kết hợp HTTP của phương án `B`, rồi tiếp tục đánh giá các cách điều phối để lựa chọn `A_PIPELINE`. Căn cứ của hai quyết định này và số liệu thực nghiệm được trình bày tại [chương 6](06_evaluation.md).

## 1.3. Sơ đồ kiến trúc quy trình

Hệ thống sử dụng phương pháp **Bounded Pipeline** (`A_PIPELINE`) để thực hiện đồng thời các công đoạn của nhiều bài báo. Thay vì chờ một bài hoàn thành toàn bộ quy trình mới chuyển sang bài tiếp theo, hệ thống cho phép các công đoạn hoạt động gối đầu.

Ba nhánh chức năng gồm:

- **Nhánh arXiv:** Luồng chính xác định phiên bản theo lô và tải mã nguồn của từng phiên bản.
- **Nhánh trích xuất:** Hai luồng xử lý thực hiện giải nén, trích xuất và bảo toàn mã nguồn.
- **Nhánh tài liệu tham khảo:** Một luồng thu thập siêu dữ liệu tài liệu tham khảo qua API của Semantic Scholar.

Sau khi xác định phiên bản, luồng chính giành một suất xử lý cho bài báo, đưa tác vụ tài liệu tham khảo vào hàng đợi rồi tải mã nguồn. Khi bước tải kết thúc, tác vụ trích xuất được chuyển vào hàng đợi chung của hai luồng trích xuất. Luồng chính có thể tiếp tục với bài kế tiếp mà không phải chờ toàn bộ bài trước hoàn thành.

```{mermaid}
flowchart TD
  A["Danh sách ID và xác định phiên bản theo lô"] --> B["Giành suất xử lý bài báo"]
  B --> C["Đưa tác vụ tham khảo vào hàng đợi"]
  C --> D["Tải mã nguồn"]
  C -.-> R["Một luồng thu thập tài liệu tham khảo"]
  D --> E["Đưa tác vụ trích xuất vào hàng đợi"]
  E -.-> X["Hai luồng trích xuất nguồn"]
  R --> J{"Cả hai nhánh đã kết thúc?"}
  X --> J
  J -->|Có| V["Lưu trữ và kiểm định"]
  V --> F["Trả suất xử lý"]
  F -.-> B
```

Hệ thống sử dụng semaphore và hàng đợi có giới hạn để kiểm soát tài nguyên. Cấu hình điều phối được lựa chọn có các giới hạn sau:

| Thành phần | Giá trị |
|:---|:---:|
| Số bài báo đang xử lý tối đa | 5 |
| Số luồng trích xuất | 2 |
| Số luồng thu thập tài liệu tham khảo | 1 |
| Sức chứa hàng đợi trích xuất | 2 |
| Sức chứa hàng đợi tài liệu tham khảo | 4 |

Lưu trữ và kiểm định không có luồng xử lý riêng. Nhánh kết thúc sau cùng của mỗi bài báo thực hiện bước kết thúc dưới cơ chế đồng bộ, lưu trữ và kiểm định rồi giải phóng suất xử lý. Lỗi của một bài được ghi nhận riêng, không làm dừng toàn bộ lần chạy. Nhờ vậy, hệ thống tận dụng thời gian chờ phản hồi mạng cho các công việc cục bộ trong khi giới hạn lượng công việc đang xử lý.

Các cấu hình cơ sở `B` và `D1` thực hiện các công đoạn tuần tự nhưng dùng chung định dạng đầu ra. Chi tiết điều phối được trình bày tại [chương 2](02_bounded_pipeline.md); kết quả lựa chọn cấu hình xem [chương 6](06_evaluation.md).

## 1.4. Cấu trúc dữ liệu đầu ra

Mỗi lần chạy ghi kết quả vào thư mục được xác định bởi `output_root` và `run_id`. Tên thư mục của một bài (`paper_key`) được tạo từ ID gốc bằng cách đổi `.` thành `-` và `/` thành `__`.

```text
<output_root>/<run_id>/
├── run.json
├── events.jsonl
├── metrics_events.jsonl
├── papers/<paper_key>/
│   ├── metadata.json
│   ├── references.json
│   ├── validation.json
│   └── versions/v<N>/
│       ├── manifest.json
│       ├── source_assets_audit.json
│       ├── m1_source/
│       ├── original_assets/
│       ├── recovery_provenance.json
│       ├── recovery_compilation.json
│       └── source/
└── tmp/<paper_key>/v<N>/
    └── source.archive
```

| Thành phần | Nội dung |
|:---|:---|
| `run.json` | Cấu hình, danh sách ID, môi trường và trạng thái lần chạy |
| `events.jsonl` | Nhật ký các công đoạn xử lý |
| `metrics_events.jsonl` | Số đo thời gian, bộ nhớ và dung lượng đĩa |
| `metadata.json`, `references.json`, `validation.json` | Siêu dữ liệu, tài liệu tham khảo và báo cáo kiểm định cấp bài báo |
| `manifest.json` | Định danh, trạng thái và danh sách tệp của phiên bản |
| `source_assets_audit.json` | Danh mục tài nguyên, quyết định lọc, chuyển đổi và mã kiểm tra toàn vẹn |
| `m1_source/` | Kho dữ liệu M1 gồm TeX, BibTeX và dữ liệu BBL theo kết quả chuyển đổi |
| `original_assets/` | Tài nguyên văn bản gốc được bảo toàn |
| `recovery_provenance.json` | Thông tin nguồn gốc và quyết định chuyển đổi |
| `recovery_compilation.json` | Thông tin tệp biên dịch gốc khi xác định được |
| `source/` | Tệp dẫn xuất phục vụ phân tích M2 |
| `source.archive` | Tệp nén nguồn được tải về |

Đây là cấu trúc minh họa khi bảo toàn tài nguyên nguồn; các tệp phục hồi và thông tin biên dịch chỉ xuất hiện khi công đoạn tương ứng tạo ra chúng. Tên tệp nguồn bên trong mỗi thư mục phụ thuộc bài báo.

`original_assets/` giữ tài nguyên văn bản được chọn với nội dung gốc; `m1_source/` là kho dữ liệu để lưu trữ/thống kê M1; `source/` là đầu vào parser. Các tệp provenance/compilation chỉ hiện diện khi bước xử lý tương ứng tạo chúng.

Các trạng thái chung là `pending`, `running`, `ok`, `empty`, `failed`, `skipped`. Trích xuất còn có `partial` khi phải loại đường dẫn core không an toàn (`CORE_ASSETS_SKIPPED`); giữ thông tin chẩn đoán để M2 đánh giá phần nguồn còn dùng được. `empty` với `NO_TEX_SOURCE` biểu thị kết quả không có TeX, khác với tải lỗi hoặc chưa xử lý. `source_files` và `kept_source_bytes` trong bản ghi trạng thái mô tả đầu vào parser ở `source/`, không phải tổng dung lượng của cả ba nhóm tài nguyên.

## 1.5. Bố cục báo cáo

1. Tổng quan thu thập dữ liệu
2. Điều phối quy trình có giới hạn
3. Các bước xử lý
4. Xử lý lỗi và tính nhất quán dữ liệu
5. Kết quả thu thập dữ liệu
6. Kiểm nghiệm và lựa chọn cấu hình thu thập
7. Kết luận và phạm vi sử dụng kho dữ liệu
