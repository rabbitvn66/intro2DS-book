---
title: 3. Các bước trong Pipeline
short_title: 03. Các bước Pipeline
label: m1-03-pipeline-stages
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 3. Các bước trong Pipeline

Quy trình thu thập dữ liệu (crawling pipeline) được xây dựng theo kiến trúc phân tách rõ ràng thành 5 công đoạn liên hoàn: Discovery, Download, Extract, References và Storage. Mỗi công đoạn có đầu vào, trạng thái và bản ghi riêng để theo dõi kết quả và thời gian xử lý.

---

## 3.1. Discovery (Khám phá siêu dữ liệu)

Giai đoạn Discovery có nhiệm vụ thu thập thông tin mô tả của các bài báo khoa học từ arXiv, tạo cơ sở cho các công đoạn xử lý tiếp theo. Đầu vào của giai đoạn này là danh sách mã định danh arXiv (arxiv_id) không chứa hậu tố phiên bản, được đọc từ tệp cấu hình ids_file. Thông qua arXiv API, hệ thống xác định các thông tin như tiêu đề, tác giả, ngày nộp, thông tin xuất bản và đặc biệt là số lượng phiên bản của từng bài báo.
Hệ thống gửi yêu cầu tới arXiv API theo từng batch. Danh sách ID đầu vào được chia thành các nhóm có kích thước xác định bởi discovery_batch_size. Quy trình thực hiện gồm các bước:
1. Đọc danh sách arXiv ID và chia thành các batch.
2. Kiểm tra dữ liệu đã tồn tại để bỏ qua những bài báo có metadata hoàn chỉnh.
3. Gửi truy vấn arXiv API cho các ID cần thu thập trong batch.
4. Ánh xạ kết quả trả về với đúng arXiv ID, không phụ thuộc vào thứ tự phản hồi.
5. Xác định phiên bản mới nhất và xây dựng danh sách các phiên bản của từng bài.
6. Thu thập ngày sửa đổi của các phiên bản và lưu metadata vào tệp JSON.


Đối với mỗi bài báo, arXiv API cung cấp thông tin của phiên bản mới nhất. Từ hậu tố phiên bản vN, hệ thống xác định được tổng số phiên bản và xây dựng danh sách từ v1 đến vN. Bên cạnh đó, Discovery thu thập thời điểm nộp phiên bản đầu tiên và thời điểm sửa đổi của các phiên bản tiếp theo.

Đối với các arXiv ID dạng mới, hệ thống có thể gom những phiên bản trung gian vào các truy vấn theo batch để lấy ngày cập nhật. Ngày cập nhật của phiên bản mới nhất được lấy trực tiếp từ kết quả Discovery ban đầu.

Trong trường hợp truy vấn lịch sử phiên bản không thành công hoặc không trả về đầy đủ dữ liệu, hệ thống sử dụng cơ chế dự phòng (fallback), bao gồm truy vấn riêng từng bài báo. Nếu không thể thu thập đầy đủ ngày sửa đổi nhưng vẫn xác định được danh sách phiên bản, bài báo vẫn có thể được tiếp tục xử lý. Khi đó, revised_dates được để là null và thông tin cảnh báo được ghi vào nhật ký.


## 3.2. Download (Tải mã nguồn và tầng HTTP)

Sau khi Discovery xác định danh sách phiên bản, khâu Download tải gói mã nguồn nguyên bản của **từng phiên bản** `v1 … vN` về máy cục bộ. Mỗi phiên bản là một request riêng, các request chạy tuần tự và dùng chung một bộ điều tốc.

### Điểm cuối phục vụ mã nguồn

arXiv phục vụ mã nguồn qua máy chủ mirror `export.arxiv.org`. Thay vì tải tệp PDF đã biên dịch, pipeline gọi trực tiếp endpoint có hậu tố phiên bản:

```text
https://export.arxiv.org/src/{arxiv_id}v{version}
```

| Lựa chọn | Lý do |
|:--|:--|
| `export.arxiv.org`, không phải `arxiv.org` | Đề bài yêu cầu trỏ tải tự động vào mirror này. Cào dày đặc trang chính `arxiv.org` sẽ bị nhận diện là robot và bị chặn HTTP 403 |
| Hậu tố `vN` trong URL | Đây là cách duy nhất lấy từng bản sửa đổi riêng lẻ, đúng yêu cầu thu thập mọi phiên bản |
| Tải từng bài, không tải kho S3 | Kho nguồn đầy đủ cỡ nhiều TB và tính phí theo người yêu cầu (requester-pays); nhóm chỉ cần 5.000 bài trong dải được giao |
| `requests` cùng tầng HTTP tự viết | Giãn cách, retry, ghi nguyên tử và đo lường nằm ở một chỗ (`utils/http.py`) và dùng chung cho các module gọi HTTP |

### Quy trình cho mỗi bài (`m1/src/downloader/http.py`)

1. Đọc `metadata.json`. Nếu Discovery chưa `ok` hoặc không có danh sách phiên bản thì bỏ qua bài (ghi event `skipped`).
2. Với mỗi phiên bản trong `versions`: nếu `manifest.json` đã có `download_status = ok` thì bỏ qua (resume).
3. Tải về `tmp/<paper_key>/v<N>/source.archive`. Phản hồi rỗng (0 byte) bị coi là lỗi `INVALID_RESPONSE` và tệp rỗng bị xóa.
4. Nhận diện định dạng, rồi ghi `manifest.json` với `download_status = ok`.
5. Nếu lỗi, `manifest.json` được ghi với `download_status = failed` kèm `error_code`; ngoại lệ ngoài dự kiến cũng để lại manifest (mã `INVALID_RESPONSE`). Một phiên bản lỗi **không** làm dừng các phiên bản còn lại của bài. Hàm trả về số phiên bản `ok / failed / skipped`.

### Tầng HTTP chung (`m1/src/utils/http.py`)

- **Điều tốc tập trung (`Throttle`).** Giãn cách tối thiểu $\ge 3.0$ giây (tham số `arxiv_delay_seconds`) giữa hai request, đo bằng đồng hồ đơn điệu `time.monotonic()`. `Throttle.wait()` được gọi trước **mọi** lần thử, kể cả lần thử lại, nên retry không làm vượt giới hạn của arXiv.
- **Streaming và ghi nguyên tử.** Request dùng `stream=True` và đọc theo khối 64 KB (`chunk_size=65536`). Dữ liệu được ghi vào tệp tạm `.part` trong cùng thư mục (`NamedTemporaryFile`); chỉ khi tải xong mới `os.replace()` sang tên chính thức. Lần thử lỗi sẽ xóa tệp tạm và không đụng tới tệp đích cũ.
- **Thử lại và lùi cấp số nhân.** Các tình huống được thử lại: mã 408, 429, 500, 502, 503, 504, timeout (30 giây mỗi request), mất kết nối và luồng dữ liệu bị cắt. Với `max_retries = 3`, mỗi lần tải có tối đa 4 request, và mỗi lần thử lại tải lại từ đầu. Nếu có `Retry-After` hợp lệ thì dùng số giây hoặc HTTP-date trong header: trần 300 giây cho HTTP 429/503 và 30 giây cho các mã còn lại. Thiếu hoặc sai header thì dùng exponential backoff có trần 30 giây:

$$\text{delay} = \min\left(\text{base\_delay} \times 2^{\text{attempt}},\ 30\right), \quad \text{base\_delay} = 2\ \text{s}$$

- **Không thử lại.** Lỗi TLS (`SSLError`, báo `NETWORK_ERROR`), HTTP 404 (`NOT_FOUND`) và các mã 4xx khác (`HTTP_4XX`), vì không thuộc chính sách retry tự động. Danh sách mã lỗi đầy đủ ở [](#m1-04-fault-tolerance).
- **Nhận diện bằng header.** Mỗi request mang `User-Agent` mô tả rõ nhóm và email liên hệ, theo yêu cầu của arXiv.
- **Hook đo lường.** Mỗi lần thử gọi hook `on_attempt` ghi mã trạng thái và thời lượng thuần của request (không tính thời gian chờ) phục vụ thống kê ở [](#m1-05-results).

### Nhận diện định dạng và manifest (`m1/src/downloader/http.py`)

Hàm `detect_format` chỉ đọc *magic bytes* (512 byte đầu của tệp):

| Dấu hiệu | `source_format` |
|:--|:--|
| Bắt đầu bằng `\x1f\x8b`; sau khi giải nén gzip, byte 257–261 là `ustar` | `tar.gz` |
| Bắt đầu bằng `\x1f\x8b`, không có `ustar` bên trong | `gz` (một tệp đơn) |
| `ustar` tại offset 257 | `tar` |
| Bắt đầu bằng `%PDF` | `pdf` (bài chỉ có PDF, không có nguồn TeX) |
| Không khớp mẫu nào | `unknown` |

- Gzip không đọc được gây lỗi `CORRUPT_SOURCE` ngay tại bước này, và phiên bản được đánh dấu `failed`.
- Định dạng `pdf` và `unknown` **không** bị coi là lỗi tải: `download_status` vẫn là `ok`. Việc chúng có dùng được hay không (mã `NO_TEX_SOURCE`, `UNSUPPORTED_FORMAT`) do bước Extract quyết định ở mục 3.3.

Mỗi phiên bản có một `versions/vN/manifest.json`. Khâu Download điền các trường sau, còn các trường của Extract giữ trạng thái chờ:

| Nhóm trường | Trường | Giá trị sau Download |
|:--|:--|:--|
| Định danh | `arxiv_id`, `version`, `versioned_id` | Ví dụ `2507.01659`, `2`, `2507.01659v2` |
| Kết quả tải | `download_status`, `error_code`, `source_format`, `archive_path`, `archive_bytes` | `ok` hoặc `failed`; đường dẫn tương đối so với thư mục chạy |
| Dành cho Extract | `extract_status`, `parse_status`, `source_files`, `unpacked_total_bytes`, `kept_source_bytes` | `pending` hoặc rỗng, được điền ở bước sau |

---

## 3.3. Extract (Trích xuất và chuẩn bị nguồn)

### Ba nhóm tài nguyên và vai trò

Extraction đọc archive cục bộ của từng version. Với `preserve_source_assets: true` (mặc định trong cấu hình), module giữ tài nguyên văn bản được chọn và thực hiện các phép chuyển đổi được hỗ trợ; ảnh không được đưa vào corpus văn bản. Chính sách này độc lập với việc chạy baseline tuần tự hay Bounded Pipeline.

| Nhóm | Nội dung | Dùng cho |
|:---|:---|:---|
| `m1_source/` | `.tex`/`.bib` gốc giữ byte và đường dẫn; `.bib` từ BBL chuyển đổi đầy đủ; BBL gốc khi chuyển đổi không đầy đủ cùng phần `.bib` dùng được | Corpus M1 và đo kích thước corpus |
| `original_assets/` | Tài nguyên văn bản gốc được chọn, gồm dependency có hậu tố khác hoặc không hậu tố và BBL nguyên bản | Audit và chuyển đổi lại |
| `source/` | `.tex`/`.bib` dẫn xuất, có thể đổi đường dẫn dependency hoặc biểu diễn phần trích dẫn BBL thành đầu vào TeX | Adapter/gathering M2; được `source_files` trong manifest lập chỉ mục |

Ví dụ tệp không hậu tố `paper` gọi `sections/body.inc` có thể được giữ nguyên trong `original_assets/` và tạo `paper.tex`, `sections/body.inc.tex` trong `source/`. Trường hợp này `m1_source/` có thể không chứa TeX gốc, dù M2 có đầu vào dẫn xuất. Vì vậy không dùng dung lượng hay sự tồn tại của một nhóm để suy ra nội dung của nhóm khác.

### Luồng xử lý từng version

```{mermaid}
flowchart TD
    A["Metadata và manifest version"] --> B{"Nguồn hoàn tất khớp cache?"}
    B -->|Có| C["Dùng lại và kiểm tra audit"]
    B -->|Chưa có| D{"Download ok?"}
    D -->|Không| E["Giữ trạng thái chưa trích xuất / lỗi tải"]
    D -->|Có| F["Nhận diện archive và trích xuất có giới hạn"]
    F --> G["Chọn original assets, tạo corpus M1 và source M2"]
    G --> H["Ghi inventory, checksum, conversion diagnostics"]
    H --> I["Công bố kết quả và cập nhật manifest"]
```

`extract_paper` duyệt tất cả version đã discovery; `extract_version` kiểm tra manifest/cache, chọn nhánh preserve/convert hoặc extraction whitelist theo cấu hình. Cache không khớp được báo lỗi để kiểm tra thay vì ghi đè. Tắt `preserve_source_assets` dùng nhánh `.tex/.bib/.bbl`; không tự chuyển một cache đã hoàn tất sang policy khác. `SOURCE_POLICY_NOT_APPLIED` trong log cho biết cache không mang policy được yêu cầu.

### Nhận diện, lựa chọn và chuyển đổi

Tar/gzip được mở bằng bộ đọc có giới hạn; dữ liệu TeX đơn được nhận diện theo mẫu lệnh. PDF-only không được coi là TeX có thể parsing. Tài nguyên văn bản có hậu tố khác được xem xét bằng dấu hiệu nội dung và dependency có giới hạn, không chỉ lấy tất cả file trong archive. Tên file bị lọc vẫn được ghi inventory; heuristic xét prefix không đảm bảo nhận ra mọi định dạng nguồn.

Đường dẫn tuyệt đối, traversal hoặc thành phần không an toàn không được dùng làm đầu ra. Khi đường dẫn core TeX/BibTeX phải bị loại, kết quả được đánh dấu `partial` với `CORE_ASSETS_SKIPPED`, không báo hoàn tất đầy đủ. Lỗi archive và giới hạn tài nguyên được giữ riêng để tránh nhầm với nguồn thực sự không có TeX.

Chuyển đổi BBL cố gắng tạo BibTeX dùng được và giữ provenance. BBL không chuyển đổi đầy đủ được giữ để review; có tệp `.bib` dẫn xuất không chứng minh mọi mục bibliography đã khôi phục. Tương tự, đổi một tài nguyên sang đuôi `.tex` không phải bằng chứng nó đã compile hoặc parser đã giải được toàn bộ macro.

### Audit, trạng thái và số đo

`source_assets_audit.json` lưu danh sách archive member, suffix, byte, quyết định giữ/lọc, checksum và kết quả chuyển đổi. Archive scan thất bại hoặc chưa hoàn tất được ghi rõ; không coi inventory một phần là kiểm kê đầy đủ. Archive tải về được giữ mặc định ở `tmp/`; nếu bật `delete_archive_after_extract`, khả năng xóa còn phụ thuộc kiểm tra hoàn tất trong code.

| Trường/trạng thái | Cách đọc |
|:---|:---|
| `archive_bytes` | Byte archive tải về, không phải dung lượng giải nén |
| `kept_source_bytes`, `source_files` | Kích thước và file của đầu vào parser `source/` |
| `m1_source_bytes`, `m1_source_files` | Corpus M1 được giữ theo policy, khi có |
| `unpacked_total_bytes` | Có thể null với đầu vào dẫn xuất vì chuyển đổi có thể làm tăng byte; số đo giải nén gốc nằm trong audit |
| `ok` | Extraction có TeX và thỏa hợp đồng; chưa phải parsing thành công |
| `empty` + `NO_TEX_SOURCE` | Không có TeX theo kết quả extraction |
| `partial` + `CORE_ASSETS_SKIPPED` | Có core path không an toàn bị loại; cần giữ chẩn đoán |
| `failed` | Không có kết quả extraction hợp lệ được công bố |

Không lấy `kept_source_bytes / unpacked_total_bytes` làm tỷ lệ loại ảnh nếu hai vế mô tả hai nhóm dữ liệu khác nhau hoặc mẫu số null. Audit cung cấp byte gốc, byte giữ và các quyết định lọc để thống kê theo đúng phạm vi.

### Bàn giao và recovery

M2 nhận source cùng manifest/audit, giữ các cảnh báo chuyển đổi và các version không có TeX. Chọn root, theo include và dựng hierarchy thuộc M2; M1 không xác nhận khả năng biên dịch PDF.

Công cụ `recover_sources` tạo một run riêng cho các version được chọn, không ghi đè canonical input. Metadata recovery mang `version_scope=recovered_subset`; danh sách version của tập này không được hiểu là toàn bộ revision của publication. Overlay ghép các version đã xác minh vào snapshot bàn giao và giữ provenance/checksum. Không dùng số version trong recovery subset để kết luận mức bao phủ của lần crawl đầy đủ.

Nguồn: [Extract][extract-pipeline-code], [schema][schema-code] và [SOURCE_RECOVERY.md](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/docs/SOURCE_RECOVERY.md).

---

## 3.4. References (Thu thập trích dẫn Semantic Scholar)

Giai đoạn References sử dụng Semantic Scholar Academic Graph API để thu thập danh sách các tài liệu khoa học được một bài báo trích dẫn. Đầu vào của giai đoạn này là mã định danh arXiv của bài báo nguồn. Đầu ra là danh sách các tài liệu được bài báo đó trích dẫn, cùng những thông tin mô tả như tiêu đề, tác giả và mã định danh.

Hệ thống gửi yêu cầu đến endpoint của Semantic Scholar Academic Graph API theo cấu trúc:

https://api.semanticscholar.org/graph/v1/paper/ARXIV:{arxiv_id}/references

Trong đó, {arxiv_id} là mã định danh của bài báo cần thu thập tài liệu tham khảo.
Semantic Scholar có thể trả về nhiều tài liệu tham khảo cho một bài báo. Do đó, hệ thống sử dụng cơ chế pagination để thu thập dữ liệu qua nhiều trang. Mỗi request yêu cầu tối đa 1000 references. Sau khi nhận phản hồi, hệ thống kiểm tra trường next. Nếu next chứa offset của trang tiếp theo, hệ thống tiếp tục gửi request với offset tương ứng. Ngược lại, nếu next là null hoặc không tồn tại, quá trình thu thập kết thúc.
Trước khi tiếp tục sang trang mới, hệ thống kiểm tra cấu trúc phản hồi, tính hợp lệ của các trường và việc offset có thực sự tăng hay không. Điều này giúp tránh xử lý dữ liệu sai cấu trúc hoặc lặp vô hạn khi API trả về thông tin phân trang không hợp lệ.

Dữ liệu nhận được từ Semantic Scholar được chuyển đổi về một schema thống nhất để phục vụ lưu trữ và xử lý ở các milestone tiếp theo.
| Trường dữ liệu | Ý nghĩa |
|---|---|
| `arxiv_id` | Mã arXiv của bài báo nguồn đang trích dẫn |
| `ref_arxiv_id` | Mã arXiv của tài liệu được trích dẫn, nếu xác định được |
| `ref_title` | Tiêu đề tài liệu được trích dẫn |
| `ref_authors` | Danh sách tác giả của tài liệu được trích dẫn |
| `ref_submission_date` | Ngày xuất bản của tài liệu được trích dẫn, lấy từ trường `publicationDate` của Semantic Scholar |


Trong quá trình chuẩn hóa, hệ thống lấy ref_arxiv_id từ trường externalIds.ArXiv. Nếu Semantic Scholar không cung cấp mã arXiv, giá trị này được lưu là null thay vì loại bỏ toàn bộ reference. Việc giữ lại các references không có arXiv ID giúp hạn chế mất dữ liệu và tạo điều kiện sử dụng các thuộc tính khác, chẳng hạn tiêu đề, tác giả hoặc Semantic Scholar ID, cho các bước đối sánh sau này. Nếu một mục trích dẫn không có đối tượng citedPaper, hệ thống bỏ qua mục đó vì không có đủ đối tượng dữ liệu để chuẩn hóa.

Ngoài ra, Semantic Scholar trả về danh sách tài liệu tham khảo ở mức bài báo; hệ thống hiện chưa phân biệt danh sách references riêng cho từng phiên bản v1, v2, ... của cùng một bài báo arXiv.

Kết quả thu thập References được lưu vào tệp `references.json` trong thư mục dữ liệu của từng bài báo. Mỗi tệp bao gồm mã arXiv của bài báo nguồn, trạng thái thu thập, mã lỗi (nếu có), nguồn dữ liệu, thời điểm thu thập và danh sách references đã chuẩn hóa.

Các trạng thái được sử dụng gồm:

| Trạng thái | Ý nghĩa |
|---|---|
| `ok` | API trả về references và quá trình thu thập hoàn tất |
| `empty` | API không trả về tài liệu tham khảo |
| `failed` | Quá trình thu thập thất bại |

Dữ liệu được ghi dưới định dạng JSON để giữ nguyên cấu trúc danh sách và các trường có thể thiếu giá trị. Đồng thời, sự kiện của giai đoạn References được ghi vào `events.jsonl`, phục vụ việc theo dõi tiến độ, kiểm tra lỗi và đánh giá kết quả thu thập.

Sau khi cả Extract và References kết thúc, Storage/Validation kiểm tra dữ liệu của bài báo trước khi ghi nhận trạng thái hoàn tất.

Đối với Semantic Scholar API có thể giới hạn tần suất truy cập. Do đó, giữa các yêu cầu gửi được cách nhau tối thiểu 3 giây. Nếu gặp các lỗi HTTP có thể thử lại. Khi phản hồi có header Retry-After, hệ thống ưu tiên thời gian chờ do máy chủ cung cấp. Trong các trường hợp khác, thời gian chờ giữa những lần thử lại được tính theo exponential backoff

Cấu hình pilot sử dụng:

| Tham số | Giá trị | Ý nghĩa |
|---|---:|---|
| `pipeline_references_queue` | 4 | Số công việc tối đa trong hàng đợi References |
| `s2_max_retries` | 3 | Số lần thử lại bổ sung tối đa |
| `s2_backoff_base_seconds` | 5 | Thời gian cơ sở tính exponential backoff |


## 3.5. Storage (Tổ chức lưu trữ và mô hình dữ liệu)

### Vai trò và cấu trúc lưu trữ

Dữ liệu của từng bài báo được tổ chức độc lập theo ba cấp: lần chạy, bài báo và phiên bản. Các công đoạn ghi kết quả trực tiếp vào vị trí chuẩn; [hàm tích hợp `store_paper()`][storage-hook-code] ở cuối pipeline kiểm định dữ liệu đã có và ghi `validation.json`. Module không sao chép corpus sang một hệ lưu trữ thứ hai hoặc tạo cơ sở dữ liệu.

```text
experiments/<run_id>/
├── run.json                         # Cấu hình, danh sách ID, môi trường và trạng thái lần chạy
├── events.jsonl                     # Nhật ký nghiệp vụ của pipeline
├── metrics_events.jsonl             # Thời gian thao tác/attempt, mẫu RAM và dung lượng đĩa
├── papers/
│   └── <paper_key>/                 # Ví dụ: 2507-01659
│       ├── metadata.json           # Metadata và danh sách version của bài
│       ├── references.json         # References cấp bài, dùng chung các version
│       ├── validation.json         # Báo cáo kiểm định dữ liệu của bài
│       └── versions/
│           ├── v1/
│           │   ├── manifest.json   # Định danh, trạng thái và danh sách tệp của version
│           │   ├── source_assets_audit.json
│           │   ├── m1_source/      # Corpus M1
│           │   ├── original_assets/ # Tài nguyên gốc được chọn
│           │   └── source/         # Đầu vào .tex/.bib dẫn xuất cho M2
│           │       ├── main.tex
│           │       └── references.bib
│           └── v2/
│               ├── manifest.json
│               └── source/
└── tmp/<paper_key>/v<N>/
    └── source.archive              # Archive trung gian do Download ghi
```

`experiments` là `output_root` mặc định; tên tệp trong sơ đồ chỉ minh họa cách tổ chức, không yêu cầu mỗi version có `main.tex` hoặc `.bib`. Hàm [`paper_key()`][common-io-code] đổi `.` thành `-` và `/` thành `__`, chẳng hạn `hep-th/9901001` thành `hep-th__9901001`; ID gốc vẫn nằm trong JSON. `papers/` chứa corpus và bản ghi mô tả, `tmp/` chứa archive trung gian, còn JSONL phục vụ theo dõi thực thi. Archive được giữ mặc định; tùy chọn xóa sau extraction phải tuân theo kiểm tra hoàn tất của module.

### Thiết kế schema và hợp đồng dữ liệu

Pipeline nhiều module cần thống nhất tên trường, kiểu dữ liệu và ý nghĩa trạng thái để một công đoạn có thể đọc kết quả của công đoạn trước. Trong bản triển khai, hợp đồng dữ liệu (*Data Contract*) được thể hiện qua [`schema.py`][schema-code] và [các hàm validation][validation-records-code]: Discovery cung cấp ID và danh sách version; Download khởi tạo manifest; Extract bổ sung danh sách tệp và số đo vào manifest; References tạo các bản ghi cùng ID bài trích dẫn; Storage đối chiếu các thành phần đó. Không phải mọi điểm ghi đều gọi validator trước khi ghi, nên hợp đồng còn được kiểm tra ở bước cuối.

Về mặt kỹ thuật, ba cấp lưu trữ phân tách ba loại ngữ cảnh: `run` lưu cấu hình, đầu vào và môi trường; `paper` giữ metadata cùng references của một bài; `version` giữ archive, nguồn và trạng thái riêng của từng bản nộp. Base ID nhận diện bài xuyên suốt pipeline, còn `versioned_id = <arxiv_id>v<N>` xác định chính xác bản được tải. Cấu trúc này hỗ trợ đối chiếu nhiều phiên bản mà không trộn tệp nguồn của chúng.

| Biểu diễn | Ý nghĩa trong hợp đồng dữ liệu |
|:---|:---|
| `null` | Chưa biết giá trị hoặc chưa có số đo; không thay bằng 0 |
| `[]` | Danh sách không có phần tử; ý nghĩa phụ thuộc trường và trạng thái đi kèm |
| `empty` | Kết quả rỗng đã được công đoạn xác nhận, như nguồn không có TeX |
| `pending` | Công đoạn chưa hoàn tất; chưa thể kết luận kết quả rỗng |
| `failed` | Công đoạn thất bại; mã lỗi và báo cáo kiểm định hỗ trợ truy nguyên |

Các quy ước này cho phép validator phân biệt thiếu dữ liệu với kết quả rỗng, giúp các module quyết định tái sử dụng kết quả, đồng thời hỗ trợ gỡ lỗi qua ID/version. [Ngữ cảnh trong `run.json`][run-record-code] hỗ trợ truy vết điều kiện thực nghiệm; các điều kiện resume cụ thể thuộc [mục 4.5](04_fault_tolerance.md).

Bản triển khai hiện sử dụng JSON cho bản ghi và JSONL cho nhật ký. Xét về kỹ thuật, cách tổ chức này thuận tiện để kiểm tra từng bài và trao đổi dữ liệu mà chưa cần dịch vụ cơ sở dữ liệu; đổi lại, truy vấn tổng hợp cần quét nhiều tệp và chưa có giao dịch chung giữa các bản ghi.

### Schema nội bộ phục vụ Milestone 1

Metadata, manifest và references lưu kết quả thu thập; validation lưu kết quả kiểm tra. `run.json` cùng các nhật ký lưu ngữ cảnh vận hành. Chúng phục vụ pipeline M1, chưa phải bộ bảng bàn giao cuối. Các bảng dưới mô tả field nội bộ; một trường phải hiện diện không đồng nghĩa giá trị luôn khác `null`.

**Metadata bài báo — `metadata.json`.** Bản ghi có đủ các trường sau:

| Nhóm trường | Kiểu và ý nghĩa |
|:---|:---|
| `arxiv_id` | Chuỗi base ID, không có hậu tố version |
| `title`, `authors` | Tiêu đề và danh sách chuỗi tên tác giả; cho phép `null` khi chưa biết |
| `submission_date`, `revised_dates` | Ngày v1 và danh sách ngày v2…vN theo ISO-8601; dữ liệu thiếu được giữ là `null`, một version không có revision dùng `[]` |
| `venue` | Chuỗi tên nơi công bố hoặc `null` |
| `versions`, `latest_version` | Danh sách số nguyên dương và version lớn nhất; có thể `null` khi discovery chưa xác định được |
| `status`, `error_code` | Trạng thái thu thập và mã lỗi dạng chuỗi hoặc `null` |

Metadata `ok` phải có danh sách version không rỗng, không trùng hoặc bị hở, với `latest_version` khớp version lớn nhất. Một số giá trị metadata thiếu được validator báo cảnh báo thay vì lỗi; Discovery có thể áp dụng điều kiện chặt hơn trước khi tạo bản ghi. Các trường bổ sung của từng nguồn discovery vẫn được giữ.

**Manifest phiên bản — `manifest.json`.** Manifest là bản ghi liên kết archive, source và trạng thái xử lý. Bộ trạng thái chung gồm `pending`, `running`, `ok`, `empty`, `failed` và `skipped`:

| Nhóm trường | Kiểu và ý nghĩa |
|:---|:---|
| `arxiv_id`, `version`, `versioned_id` | ID bài, số nguyên dương của version và định danh có hậu tố tương ứng |
| `download_status`, `extract_status`, `parse_status` | Trạng thái của từng công đoạn; M1 chưa thực hiện Parsing |
| `source_format`, `source_files` | Định dạng nguồn hoặc `null`; danh sách đường dẫn nguồn tương đối với `source/`; contract cho phép `.tex`/`.bib`/`.bbl`, policy preserve/convert tạo `.tex`/`.bib` dẫn xuất |
| `archive_path` | Đường dẫn tương đối với thư mục run hoặc `null` |
| `archive_bytes`, `unpacked_total_bytes`, `kept_source_bytes` | Số nguyên không âm hoặc `null`; định nghĩa tại mục 3.3 |
| `error_code` | Mã lỗi hoặc `null` |

**References — `references.json`.** Bản ghi bao ngoài gồm `arxiv_id`, `status`, `error_code`, `source`, `fetched_at` và danh sách `references`. Các trường `source`, `fetched_at` và `error_code` nhận chuỗi hoặc `null`; thời điểm thu thập khi có giá trị phải theo ISO-8601. Mỗi phần tử trong danh sách có schema:

| Trường | Kiểu và ý nghĩa |
|:---|:---|
| `arxiv_id` | ID bài đang trích dẫn, khớp ID trong bản ghi bao ngoài |
| `ref_arxiv_id` | ID arXiv của bài được trích dẫn, được phép `null` |
| `ref_title` | Tiêu đề bài được trích dẫn hoặc `null` |
| `ref_authors` | Danh sách chuỗi tên tác giả; có thể là `[]` |
| `ref_submission_date` | Ngày nộp bài được trích dẫn theo ISO-8601 hoặc `null` |
| `ref_s2_id` | ID Semantic Scholar của bài được trích dẫn hoặc `null` |

References đã chuẩn hóa không bị loại chỉ vì thiếu arXiv ID. Trong [hàm chuẩn hóa hiện tại][references-normalize-code], `ref_submission_date` luôn là `null` vì request không lấy ngày nộp; mục có `citedPaper = null` bị loại trước khi đến Storage. Storage kiểm tra những bản ghi đã nhận, không bổ sung lại các mục đó.

**Báo cáo kiểm định — `validation.json`.** Báo cáo gồm `arxiv_id`, `status` và `issues`; mỗi issue có `code`, `path`, `message`, `severity`. Đây là kết quả kiểm tra dữ liệu tại thời điểm thực hiện, không thay thế metadata hoặc manifest. `schema_version` được lưu ở [cấp cấu hình/run][run-record-code]; hiện chưa có cơ chế chuyển đổi giữa các phiên bản schema cho các bản ghi này.

### Luồng dữ liệu và kiểm định

Sơ đồ phân định module tạo dữ liệu và bước Storage đọc, kiểm định dữ liệu. [`download_version()`][download-manifest-code] tạo manifest/archive, Extract cập nhật manifest và source, còn [hàm tích hợp References][references-hook-code] ghi references:

```text
Discovery  ── ghi ──> metadata.json
Download   ── ghi ──> manifest.json + source.archive
                                  │
Extract    <── đọc ────────────────┘
           └── ghi ──> source/ + manifest.json cập nhật
References ── ghi ──> references.json

metadata.json + manifest.json + source/ + references.json
    │
    ▼
store_paper() ── gọi ──> validate_paper() [chỉ đọc]
    ▲                        │
    └──── issues + status ────┘
    │
    └── ghi validation.json + log → báo kết quả cho pipeline
```

[`validate_paper()`][validation-paper-code] chỉ đọc: kiểm tra định danh/schema, đối chiếu version, manifest, tệp nguồn, kích thước khi có số đo và references. Báo cáo ưu tiên `failed` khi có lỗi; nếu không, còn công đoạn đang chạy thì `running`, còn dữ liệu chưa thu thập thì `pending`, còn lại là `ok`. Cảnh báo và kết quả rỗng hợp lệ không tự làm báo cáo thất bại. [`store_paper()`][storage-hook-code] ghi báo cáo và nhật ký, trả báo cáo khi `ok`, còn trạng thái khác ném `CrawlError` với mã `SCHEMA_ERROR`. Tiêu chí và mã issue chi tiết nằm ở [mục 4.6](04_fault_tolerance.md#m1-04-validation).

[API đọc Storage][storage-api-code] còn cung cấp `load_metadata()`, `load_references()`, `load_manifest()` và `load_paper()` để nạp dữ liệu; hàm cuối trả các manifest theo khóa version nguyên. Các API `save_*` có kiểm tra và bảo vệ riêng, nhưng những điểm ghi của pipeline chính gọi trực tiếp `write_json_atomic()`, chưa dùng chúng làm chính sách ghi chung.

[`write_json_atomic()`][common-io-code] ghi JSON UTF-8 qua tệp tạm rồi `os.replace()` theo từng tệp; đây chưa phải giao dịch nhiều tệp hoặc bảo đảm bền vững tuyệt đối khi mất điện. [Nhật ký nghiệp vụ][business-log-code] dùng `stage`/`status`, còn [nhật ký phép đo][metrics-log-code] dùng `stage`/`event`; cả hai ghi nối tiếp từng đối tượng JSON UTF-8 trên một dòng. Chi tiết ghi nguyên tử, chống ghi đè và phục hồi được dẫn sang [mục 4.3–4.5](04_fault_tolerance.md).

### Phân biệt với schema bàn giao toàn dự án

Theo [yêu cầu chung của đồ án][course-project], dữ liệu được bàn giao cuối ở Milestone 3. Bộ bảng được xác định theo từng milestone:

| Bảng đầu ra | Milestone quy định | Nguồn dữ liệu hoặc vai trò |
|:---|:---|:---|
| `papers` | M1 | Metadata bài báo thu thập được |
| `references` | M1 | Metadata trích dẫn đủ điều kiện xuất |
| `elements` | M2 | Các phần tử nội dung đã phân tích và loại trùng |
| `hierarchy` | M2 | Quan hệ nút–cha theo phiên bản |
| `bibtex` | M2 | Các mục BibTeX đã chuẩn hóa và hợp nhất |
| `predictions` | M3 | Kết quả đối sánh references |

[Yêu cầu M1][course-crawling] cho phép nhóm tự tổ chức corpus và yêu cầu giữ mọi reference đã thu thập cục bộ; bảng `references` bàn giao chỉ chứa bản ghi có `ref_arxiv_id` khác `null`. Vì vậy, nullable trong JSON nội bộ không mâu thuẫn với ràng buộc ID bắt buộc ở bảng cuối. Metadata/references M1 là nguồn để ánh xạ sang hai bảng tương ứng, không phải xuất nguyên bản ghi bao ngoài kèm trạng thái vận hành. Manifest và validation không phải hai bảng đầu ra cuối.

[Yêu cầu M2][course-parsing] quy định đầu ra phân tích cấu trúc; [M3][course-matching] quy định đối sánh và bàn giao dữ liệu dưới dạng Parquet phân mảnh. Công đoạn M1 không tạo `elements`, `hierarchy`, `bibtex`, `predictions` hoặc xuất sáu bảng Parquet. Manifest và báo cáo validation hỗ trợ chuẩn bị đầu vào cho các bước đó; `parse_status = pending` không làm M1 chưa hoàn tất, nhưng `ok` ở M1 cũng chưa chứng minh TeX/BibTeX phân tích được hoặc references đầy đủ. Giới hạn kiểm định được trình bày tại [mục 4.6](04_fault_tolerance.md#m1-04-validation).

[extract-pipeline-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/extract.py
[extract-source-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/extract.py
[extract-tar-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/extract.py
[extract-cache-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/extract.py
[schema-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/schema.py
[storage-hook-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/storage.py
[storage-api-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/storage.py
[validation-records-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/validation.py
[validation-paper-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/validation.py
[common-io-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/utils/common.py
[references-normalize-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/stages/references.py
[download-manifest-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/downloader/http.py
[references-hook-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/main.py
[business-log-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/utils/common.py
[metrics-log-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/metrics.py
[run-record-code]: https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/main.py
[course-project]: https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/
[course-crawling]: https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/crawling/
[course-parsing]: https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/parsing/
[course-matching]: https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/matching/
