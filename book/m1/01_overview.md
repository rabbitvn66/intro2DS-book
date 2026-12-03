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

Milestone 1 xây dựng pipeline thu thập dữ liệu từ kho lưu trữ mở arXiv. Với danh sách mã định danh (ID) được phân công, pipeline thực hiện bốn việc: xác định toàn bộ phiên bản (version) của từng bài báo, tải mã nguồn $\LaTeX$ của mọi version, trích xuất có chọn lọc, bảo toàn các tài nguyên văn bản cần thiết và chuyển đổi chúng thành đầu vào phù hợp cho quá trình phân tích LaTeX và BibTeX., và thu thập danh sách trích dẫn có cấu trúc qua Semantic Scholar API. Kết quả là một corpus được lưu trên đĩa dưới dạng JSON, có nhật ký chạy đầy đủ và được kiểm định tự động.

Corpus này là đầu vào cho Milestone 2 (phân tích cấu trúc LaTeX, trích xuất BibTeX, loại trùng) và Milestone 3 (đối sánh BibTeX với metadata trích dẫn bằng học máy).

## 1.1. Phân công nhiệm vụ và dải ID

Nhóm được giao 20.000 bài báo arXiv (`configs/solo/ids_all.txt`, từ `2505.15666` đến `2508.02871`), chia cho bốn thành viên, mỗi người **5.000 ID**. Bốn dải ID không liền kề nhau. Bảng dưới sắp xếp theo mã số sinh viên.

| Thành viên | MSSV | Dải ID được giao | Nhiệm vụ phụ trách |
|:---|:---:|:---|:---|
| **Lý Ngọc Châu** | `24120027` | `2507.21659` – `2508.02871`<br/>(`configs/team/ids_24120027.txt`) | - Chiến lược điều phối Bounded Pipeline.<br/>- Cơ chế xử lý lỗi và đảm bảo tính nhất quán dữ liệu.<br/>- Discovery qua “Kaggle Dataset Snapshot” (phương án tham khảo, không dùng trong cấu hình chính).<br/>- Module thu thập trích dẫn qua Semantic Scholar API. |
| **Nguyễn Hà Minh Hiền** | `24120046` | `2507.11659` – `2507.16658`<br/>(`configs/team/ids_24120046.txt`) | - Benchmark và Metrics.<br/>- Đo tài nguyên: RAM, CPU, đĩa, thời gian chạy.<br/>- Thu thập log, tổng hợp benchmark.<br/>- Cập nhật dữ liệu thực nghiệm vào báo cáo. |
| **Nguyễn Lưu Hương** | `24120058` | `2507.01659` – `2507.06658`<br/>(`configs/team/ids_24120058.txt`) | - Kiến trúc baseline (cấu hình `B`).<br/>- Discovery qua arXiv API.<br/>- Tải mã nguồn qua HTTP endpoint `export.arxiv.org/src/`.<br/>- Quản trị repo sách, duyệt Pull Request. |
| **Lê Nguyễn Thùy Linh** | `24120085` | `2505.15666` – `2505.20665`<br/>(`configs/team/ids_24120085.txt`) | - Discovery qua OAI-PMH.<br/>- Extract: giải nén, chỉ giữ `.tex`/`.bib`, loại bỏ các tệp còn lại (gồm hình ảnh).<br/>- Storage: lưu trữ và kiểm định corpus. |

Mỗi thành viên được cung cấp danh sách arXiv ID và tệp cấu hình tương ứng với phạm vi dữ liệu được phân công.

Nhóm sử dụng Bounded Pipeline (`A_PIPELINE`) làm chiến lược điều phối chính cho quá trình thu thập quy mô lớn. Các cấu hình chạy độc lập với chính sách preserve/convert cũng được cung cấp để phục vụ thu thập và kiểm định nguồn dữ liệu.

Các lượt thực thi được phân biệt bằng `run_id`, cho phép quản lý kết quả, theo dõi tiến độ và truy xuất nguồn gốc của từng snapshot dữ liệu.

## 1.2. Công nghệ và cấu hình

Hệ thống viết bằng Python 3.10+. Các thư viện chính được khai báo trong `requirements.txt`:

| Thư viện | Vai trò |
|:---|:---|
| `arxiv` | Truy vấn metadata và danh sách version (discovery của baseline) |
| `requests` | Gửi request HTTP, tải mã nguồn, gọi Semantic Scholar |
| `PyYAML` | Đọc tệp cấu hình chạy (`configs/*.yaml`) |
| `psutil` | Lấy mẫu RAM và đĩa trong lúc chạy |
| `kagglehub` | Đọc Kaggle metadata snapshot (phương án tham khảo) |
| `pytest` | Kiểm thử offline cho các module |
| `certifi` | Bộ chứng chỉ CA cho kết nối HTTPS (cố định phiên bản trong `requirements.txt`) |

Toàn bộ thiết lập của một lần chạy nằm trong một tệp YAML (`src/config.py` kiểm tra các khóa bắt buộc). Những tham số quan trọng nhất của cấu hình baseline `configs/baseline.yaml`:

| Tham số | Giá trị | Ý nghĩa |
|:---|:---:|:---|
| `arxiv_delay_seconds` | 3 | Khoảng cách tối thiểu giữa hai request tới arXiv |
| `timeout` | 30 | Thời gian chờ mỗi request (giây) |
| `max_retries` | 3 | Số lần thử lại sau lần gọi đầu tiên |
| `s2_max_retries`, `s2_backoff_base_seconds` | 3, 5 | Ngân sách retry riêng cho Semantic Scholar |
| `user_agent` | có email liên hệ | arXiv yêu cầu User-Agent mô tả rõ người chạy |
| `run_id` | `B_{timestamp}` | Chạy mới mỗi lần; đặt giá trị cố định để tiếp tục (resume) một lần chạy dở |
| `preserve_source_assets` | `true` | Bảo toàn tài nguyên văn bản gốc và tạo nguồn dẫn xuất cho M2 |
| `delete_archive_after_extract` | `false` | Kiểm soát việc xóa archive sau khi trích xuất và xác minh thành công |
| `pipeline_extract_workers` | 1 | Số worker thực hiện trích xuất mã nguồn |
| `extraction_limits` | Theo `ExtractionLimits` | Giới hạn kích thước archive, tệp nguồn và tài nguyên giải nén |

Mã `S2_API_KEY` (nếu có) được đọc từ biến môi trường, không lưu trong repo. Chiến lược chạy được chọn bằng khóa `config_name`. Mã nguồn hiện hỗ trợ bốn giá trị, với vai trò khác nhau trong báo cáo:

| `config_name` | Vai trò |
|:---|:---|
| `B` | **Baseline tuần tự** Discovery qua arXiv API; tải source qua HTTP|
| `D1` | Phương án so sánh: discovery qua OAI-PMH, tải source qua HTTP |
| `A_BATCH` | Biến thể điều phối theo batch của **B**: gộp request discovery theo lô |
| `A_PIPELINE` | **Cấu hình chính** Biến thể tối ưu của **B**: Bounded Pipeline với hàng đợi có chặn trên, dùng thu thập corpus cuối |

Ngoài ra, Kaggle snapshot (`src/discovery/kaggle.py`) được triển khai như một phương án tham khảo. Cơ chế của từng phương pháp discovery được mô tả ở [](03_pipeline_stages.md), còn lý do chọn phương pháp arXiv API + HTTP của `B` và cấu hình điều phối `A_PIPELINE` cùng số liệu so sánh nằm ở [](06_evaluation.md).

## 1.3. Sơ đồ kiến trúc pipeline

Đơn vị xử lý là **từng bài báo**: mỗi bài đi qua chuỗi stage dưới đây, lỗi của một bài không làm dừng toàn bộ lần chạy. Ở cấu hình baseline `B` (và `D1`), các stage chạy tuần tự theo thứ tự này trong `src/main.py`:

```{mermaid}
flowchart LR
    A[Danh sách arXiv ID] --> B[Discovery]
    B --> C[Download]
    C --> D[Extract: Preserve and Convert]
    D --> E[References]
    E --> F[Storage and Validation]

    B -.-> G[Metadata]
    C -.-> H[Raw archive]
    D -.-> I[Source assets and audit]
    E -.-> J[Reference metadata]
    F -.-> K[Validation report]

    M[Resource Monitor] -.-> B
    M -.-> F
```

Sơ đồ thể hiện thứ tự xử lý logic của các công đoạn trong cấu hình tuần tự. Đối với `A_PIPELINE`, các công đoạn Download, Extract và References được thực hiện chồng lấp giữa nhiều publication, trong khi Storage/Validation chỉ được kích hoạt sau khi các nhánh xử lý của publication tương ứng đã kết thúc.

Các cấu hình sử dụng chung các module nghiệp vụ và hợp đồng dữ liệu, nhưng khác nhau về chiến lược điều phối công việc.

Ở cấu hình `A_PIPELINE`, Extract và References trở thành hai worker độc lập chạy song song với khâu tải của luồng chính, còn Storage và Validation chỉ chạy khi cả hai worker đã xử lý xong bài đó. Chiến lược này được trình bày ở [](02_bounded_pipeline.md). Cả hai kiến trúc dùng chung các module stage và cùng định dạng dữ liệu đầu ra.

## 1.4. Cấu trúc dữ liệu đầu ra

Dữ liệu được tổ chức theo ba cấp: lần thực thi (run), bài báo (publication) và phiên bản (version).

Mỗi lần thực thi có một `run_id` riêng, chứa thông tin cấu hình, nhật ký xử lý, số liệu tài nguyên và corpus thu thập được.

```text
<output_root>/<run_id>/
├── run.json
├── events.jsonl
├── metrics_events.jsonl
├── tmp/
│   └── <paper_key>/v<N>/source.archive
└── papers/
    └── <paper_key>/
        ├── metadata.json
        ├── references.json
        ├── validation.json
        └── versions/
            └── v<N>/
                ├── manifest.json
                ├── original_assets/
                ├── m1_source/
                ├── source/
                ├── source_assets_audit.json
                ├── recovery_provenance.json
                └── recovery_compilation.json
```

Cấu trúc trên minh họa một version được xử lý thành công theo chính sách preserve/convert. Các tệp bổ sung phụ thuộc vào kết quả xử lý; chẳng hạn `recovery_compilation.json` chỉ được tạo khi có thông tin biên dịch phù hợp.

| Thành phần | Vai trò |
|:---|:---|
| `metadata.json` | Metadata và danh sách phiên bản của publication |
| `references.json` | Metadata tài liệu tham khảo |
| `validation.json` | Kết quả kiểm định publication |
| `manifest.json` | Trạng thái, định dạng nguồn, dung lượng và danh sách tệp của version |
| `source.archive` | Gói mã nguồn tải từ arXiv |
| `original_assets/` | Tài nguyên văn bản gốc được lựa chọn và bảo toàn |
| `m1_source/` | Corpus làm việc của Milestone 1 |
| `source/` | Các tệp nguồn dẫn xuất phục vụ Milestone 2 |
| `source_assets_audit.json` | Thông tin lựa chọn, loại bỏ và chuyển đổi tài nguyên |
| `recovery_provenance.json` | Thông tin truy xuất nguồn gốc và quá trình chuyển đổi |
| `recovery_compilation.json` | Thông tin hỗ trợ xác định compilation root, nếu có |

Việc phân tách dữ liệu gốc, corpus M1 và đầu vào M2 giúp hệ thống vừa đáp ứng yêu cầu lưu trữ của Milestone 1, vừa bảo toàn các tài nguyên cần thiết để phân tích cấu trúc bài báo.

Các trạng thái xử lý chung bao gồm `pending`, `running`, `ok`, `empty`, `failed` và `skipped`. Riêng công đoạn Extract hỗ trợ thêm trạng thái `partial`, biểu thị trường hợp kết quả trích xuất đã được công bố nhưng thiếu một số tài nguyên nguồn thiết yếu.

Trạng thái `empty` biểu thị kết quả rỗng hợp lệ và không đồng nghĩa với lỗi thu thập.

## 1.5. Cấu trúc của báo cáo

Báo cáo Milestone 1 gồm bảy mục:

1. [](01_overview.md): mục tiêu, phân công, kiến trúc tổng thể và cấu trúc dữ liệu đầu ra.
2. [](02_bounded_pipeline.md): chiến lược điều phối đa luồng có chặn trên (Three-Lane Bounded Concurrency).
3. [](03_pipeline_stages.md): các bước kỹ thuật gồm Discovery, Download, Extract, References và Storage.
4. [](04_fault_tolerance.md): retry, phân loại mã lỗi, ghi tệp nguyên tử, khả năng chạy lại và kiểm định tính nhất quán.
5. [](05_results.md): thống kê số bài thành công, dung lượng trước và sau khi loại bỏ hình ảnh, phân bố version và trích dẫn.
6. [](06_evaluation.md): đánh giá thời gian chạy, RAM và so sánh các cấu hình đã triển khai.
7. [](07_conclusion.md): tổng kết, khó khăn, hạn chế và hướng phát triển.