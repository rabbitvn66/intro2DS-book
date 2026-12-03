---
title: 1. Tổng quan Milestone 1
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

# 1. Tổng quan Milestone 1 — Data Crawling

Milestone 1 xây dựng pipeline thu thập dữ liệu từ kho lưu trữ mở arXiv. Với danh sách mã định danh (ID) được phân công, pipeline thực hiện bốn việc: xác định toàn bộ phiên bản (version) của từng bài báo, tải mã nguồn $\LaTeX$ của mọi version, trích xuất và chuẩn bị nguồn văn bản cho parsing, và thu thập danh sách trích dẫn có cấu trúc qua Semantic Scholar API. Kết quả gồm tệp nguồn, các bản ghi JSON, nhật ký JSONL và báo cáo kiểm định. Corpus M1, tài nguyên gốc phục vụ kiểm tra và đầu vào dẫn xuất cho M2 được lưu thành các nhóm riêng để không nhầm nội dung gốc với nội dung chuyển đổi.

Corpus này là đầu vào cho Milestone 2 (phân tích cấu trúc LaTeX, trích xuất BibTeX, loại trùng) và Milestone 3 (đối sánh BibTeX với metadata trích dẫn bằng học máy).

## 1.1. Phạm vi dữ liệu

Nhóm được giao 20.000 ID arXiv, chia thành bốn range, mỗi range 5.000 ID. Các range không liền kề nhau; khoảng từ ID nhỏ nhất đến lớn nhất không phải một dải thu thập liên tục.

| MSSV | Dải ID | Danh sách ID trong repo code |
|:---|:---|:---|
| `24120027` | `2507.21659`–`2508.02871` | `m1/configs/team/ids_24120027.txt` |
| `24120046` | `2507.11659`–`2507.16658` | `m1/configs/team/ids_24120046.txt` |
| `24120058` | `2507.01659`–`2507.06658` | `m1/configs/team/ids_24120058.txt` |
| `24120085` | `2505.15666`–`2505.20665` | `m1/configs/team/ids_24120085.txt` |

Phương pháp thu thập dùng arXiv API để discovery và HTTP để tải source. `B` là cách điều phối baseline tuần tự; `A_PIPELINE` dùng cùng các module nhưng chồng lấp công việc bằng hàng đợi có giới hạn. Chính sách giữ/chuyển đổi nguồn là một thiết lập độc lập với cách điều phối. Các file `baseline_<MSSV>.yaml` và `preserve_<MSSV>.yaml` trong repo đặt `config_name: B`; không suy cấu hình điều phối của một lần chạy từ tên file hay tên range. Cấu hình thực thi được ghi trong `run.json` của lần chạy đó.

## 1.2. Công nghệ và cấu hình

Hệ thống viết bằng Python 3.10+. Các thư viện chính được khai báo trong `requirements.txt`:

| Thư viện | Vai trò |
|:---|:---|
| `arxiv` | Truy vấn metadata và danh sách version (discovery của baseline) |
| `requests` | Gửi request HTTP, tải mã nguồn, gọi Semantic Scholar |
| `PyYAML` | Đọc tệp cấu hình chạy (`m1/configs/*.yaml`) |
| `psutil` | Lấy mẫu RAM và đĩa trong lúc chạy |
| `kagglehub` | Đọc Kaggle metadata snapshot (phương án tham khảo) |
| `pytest` | Kiểm thử offline cho các module |
| `certifi` | Bộ chứng chỉ CA cho kết nối HTTPS (cố định phiên bản trong `requirements.txt`) |

Toàn bộ thiết lập của một lần chạy nằm trong một tệp YAML (`m1/src/config.py` kiểm tra các khóa bắt buộc). Những tham số quan trọng nhất của cấu hình baseline `m1/configs/baseline.yaml`:

| Tham số | Giá trị | Ý nghĩa |
|:---|:---:|:---|
| `arxiv_delay_seconds` | 3 | Khoảng cách tối thiểu giữa hai request tới arXiv |
| `timeout` | 30 | Thời gian chờ mỗi request (giây) |
| `max_retries` | 3 | Số lần thử lại sau lần gọi đầu tiên |
| `s2_max_retries`, `s2_backoff_base_seconds` | 3, 5 | Ngân sách retry riêng cho Semantic Scholar |
| `user_agent` | có email liên hệ | arXiv yêu cầu User-Agent mô tả rõ người chạy |
| `run_id` | Theo file cấu hình | Giá trị có timestamp tạo run mới; dùng cùng ID để resume |
| `preserve_source_assets` | `true` mặc định | Giữ tài nguyên gốc, tạo corpus M1 và đầu vào dẫn xuất cho M2 |
| `delete_archive_after_extract` | `false` mặc định | Giữ archive để audit hoặc chuyển đổi lại |

Mã `S2_API_KEY` (nếu có) được đọc từ biến môi trường, không lưu trong repo. Chiến lược chạy được chọn bằng khóa `config_name`. Mã nguồn hiện hỗ trợ bốn giá trị, với vai trò khác nhau trong báo cáo:

| `config_name` | Vai trò |
|:---|:---|
| `B` | Baseline tuần tự: discovery qua arXiv API; tải source qua HTTP |
| `D1` | Phương án so sánh: discovery qua OAI-PMH, tải source qua HTTP |
| `A_BATCH` | Biến thể điều phối theo batch của **B**: gộp request discovery theo lô |
| `A_PIPELINE` | Biến thể điều phối của **B**: Bounded Pipeline với hàng đợi có chặn trên |

Ngoài ra, Kaggle snapshot (`m1/src/alternative_methods/kaggle.py`) được triển khai như một phương án tham khảo. Cơ chế của từng phương pháp discovery được mô tả ở [](03_pipeline_stages.md), còn lý do chọn phương pháp arXiv API + HTTP của `B` và cấu hình điều phối `A_PIPELINE` cùng số liệu so sánh nằm ở [](06_evaluation.md).

## 1.3. Sơ đồ kiến trúc pipeline

Đơn vị xử lý là **từng bài báo**: mỗi bài đi qua chuỗi stage dưới đây, lỗi của một bài không làm dừng toàn bộ lần chạy. Ở cấu hình baseline `B` (và `D1`), các stage chạy tuần tự theo thứ tự này trong `m1/src/main.py`:

```{mermaid}
flowchart LR
  A[Danh sách ID<br/>ids_file] --> B[Discovery<br/>metadata.json]
  B --> C[Download từng version<br/>export.arxiv.org/src/]
  C --> D[Extract<br/>giữ nguồn và tạo đầu vào M2]
  D --> E[References<br/>Semantic Scholar]
  E --> F[Storage và Validation<br/>validation.json]
  M[ResourceMonitor<br/>psutil] -.-> A
  M -.-> F
```

Ở cấu hình `A_PIPELINE`, Extract và References là hai nhánh xử lý độc lập, chồng lấp với khâu tải của luồng chính. Nhánh Extract có một hoặc nhiều worker theo `pipeline_extract_workers`; nhánh References có một worker. Storage và Validation chỉ chạy khi cả hai nhánh đã xử lý xong publication. Chiến lược này được trình bày ở [](02_bounded_pipeline.md). Cả hai kiến trúc dùng chung các module stage và cùng định dạng dữ liệu đầu ra. Số worker thực sự gắn với benchmark được đối chiếu riêng ở [](06_evaluation.md).

## 1.4. Cấu trúc dữ liệu đầu ra

Mỗi lần chạy ghi toàn bộ kết quả vào `experiments/<run_id>/`. Tên thư mục của một bài (`paper_key`) được tạo từ ID gốc bằng cách đổi `.` thành `-` và `/` thành `__`.

```text
experiments/<run_id>/
├── run.json                           # cấu hình, thời điểm chạy, run_status, cache_mode
├── events.jsonl                       # nhật ký từng stage, mỗi bài kết thúc bằng một event "paper"
├── metrics_events.jsonl               # số đo thời gian và tài nguyên
├── tmp/<paper_key>/v<N>/source.archive  # tệp nén tạm của từng version
└── papers/<paper_key>/
    ├── metadata.json                  # kết quả discovery: tiêu đề, tác giả, danh sách version
    ├── references.json                # trích dẫn thu thập từ Semantic Scholar
    ├── validation.json                # báo cáo kiểm định của bài
    └── versions/v<N>/
        ├── manifest.json              # trạng thái tải/trích xuất, dung lượng, danh sách tệp giữ lại
        ├── source_assets_audit.json   # inventory, quyết định lọc/chuyển đổi, checksum
        ├── m1_source/                 # corpus M1: TeX/BibTeX gốc, kết quả BBL và BBL cần review
        ├── original_assets/           # tài nguyên văn bản gốc được chọn
        ├── recovery_provenance.json  # nguồn gốc và quyết định chuyển đổi
        ├── recovery_compilation.json # thông tin compilation root khi có
        └── source/                    # .tex/.bib dẫn xuất cho parser M2
```

`original_assets/` giữ tài nguyên văn bản được chọn với nội dung gốc; `m1_source/` là corpus để lưu trữ/thống kê M1; `source/` là đầu vào parser. Các tệp provenance/compilation chỉ hiện diện khi bước xử lý tương ứng tạo chúng.

Các trạng thái chung là `pending`, `running`, `ok`, `empty`, `failed`, `skipped`. Extraction còn có `partial` khi phải loại đường dẫn core không an toàn (`CORE_ASSETS_SKIPPED`); giữ diagnostics để M2 đánh giá phần nguồn còn dùng được. `empty` với `NO_TEX_SOURCE` biểu thị kết quả không có TeX, khác với tải lỗi hoặc chưa xử lý. `source_files` và `kept_source_bytes` trong manifest mô tả đầu vào parser ở `source/`, không phải tổng dung lượng của cả ba nhóm tài nguyên.

## 1.5. Cấu trúc của báo cáo

Báo cáo Milestone 1 gồm bảy mục:

1. [](01_overview.md): mục tiêu, phạm vi, kiến trúc tổng thể và cấu trúc dữ liệu đầu ra.
2. [](02_bounded_pipeline.md): chiến lược điều phối đa luồng có chặn trên (Three-Lane Bounded Concurrency).
3. [](03_pipeline_stages.md): các bước kỹ thuật gồm Discovery, Download, Extract, References và Storage.
4. [](04_fault_tolerance.md): retry, phân loại mã lỗi, ghi tệp nguyên tử, khả năng chạy lại và kiểm định tính nhất quán.
5. [](05_results.md): thống kê số bài thành công, dung lượng trước và sau khi loại bỏ hình ảnh, phân bố version và trích dẫn.
6. [](06_evaluation.md): đánh giá thời gian chạy, RAM và so sánh các cấu hình đã triển khai.
7. [](07_conclusion.md): tổng kết, khó khăn, hạn chế và hướng phát triển.
Nguồn triển khai: [main.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/main.py), [config.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/config.py), [chính sách nguồn](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/docs/SOURCE_RECOVERY.md).
