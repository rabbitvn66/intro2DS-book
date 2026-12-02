---
title: 7. Final Dataset & Reproducibility
short_title: 07. Dataset
label: m3-07-dataset
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 7. Final Dataset & Reproducibility

## 7.1. Tổ chức dataset cuối

M3 tích hợp kết quả của cả ba milestone thành sáu bảng Parquet phẳng. Nhóm dùng một pipeline và một split chung, sau đó lọc theo dải publication được giao cho từng thành viên. Nhờ vậy partition không thay đổi khi xuất riêng và dữ liệu công bố không lẫn các bảng trung gian.

| Bảng | Khóa logic | Nội dung |
| --- | --- | --- |
| papers | arxiv_id | title, authors, submission_date, revised_dates, venue |
| references | arxiv_id, ref_arxiv_id | ref_title, ref_authors, ref_submission_date, ref_s2_id |
| elements | element_id | arxiv_id, kind, content đã chuẩn hóa và dedup |
| hierarchy | arxiv_id, version, element_id | parent_id theo từng phiên bản |
| bibtex | arxiv_id, citation_key | entry_type, title, authors, year, doi, journal, url |
| predictions | arxiv_id, citation_key | partition, groundtruth_arxiv_id, cand_1 đến cand_5 |

Reference có thể thuộc một công trình nằm ngoài dải publication của thành viên; arxiv_id ở đây là bài trích dẫn, không phải ID của candidate. Hierarchy chia sẻ element qua nhiều version nhưng quan hệ parent được giữ riêng theo version.

### 7.1.1. Schema vật lý và ngữ nghĩa

Theo [contracts.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/contracts.py) và [export.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/export.py), dữ liệu dùng kiểu Arrow phẳng. String list một cấp được phép cho danh sách authors và revised_dates. Các trường bắt buộc non-null được quy định riêng; dictionary dùng cho cột phân loại có tập giá trị lặp.

| Bảng | String bắt buộc | Các kiểu khác |
| --- | --- | --- |
| papers | arxiv_id | authors, revised_dates: list of string; các trường còn lại string |
| references | arxiv_id, ref_arxiv_id | ref_authors: list of string; các trường còn lại string |
| elements | element_id, arxiv_id | kind: dictionary(int32, string); content: string |
| hierarchy | arxiv_id, element_id, parent_id | version: int32, validator yêu cầu version dương |
| bibtex | arxiv_id, citation_key | entry_type: dictionary; authors: list of string; year: int32 nullable |
| predictions | arxiv_id, citation_key | partition: dictionary non-null; groundtruth và cand_1..5: string nullable |

Các bảng đều dùng base ID, không lưu hậu tố version trong arxiv_id; version của hierarchy là cột riêng. ref_s2_id giữ định danh Semantic Scholar để truy xuất metadata, không thay thế ref_arxiv_id trong bài toán arXiv-only. ref_submission_date có thể là ngày xuất bản S2 theo giải đáp M1; không phải lúc nào cũng là ngày đăng arXiv.

### 7.1.2. Quan hệ giữa bảng và ví dụ join

```{mermaid}
flowchart LR
  P[papers] --> R[references]
  P --> E[elements]
  P --> H[hierarchy]
  P --> B[bibtex]
  E --> H
  B --> X[predictions]
  R --> X
```

Ví dụ giả định paper A trích hai công trình B và C. Bảng references chứa (A,B) và (A,C); bảng bibtex chứa (A,key1); predictions chứa (A,key1,test,B,C,B,null,null,null). Khi join predictions với bibtex dùng đồng thời arxiv_id và citation_key; khi kiểm tra candidate, nối (A,cand_1) vào (arxiv_id,ref_arxiv_id) của references. Nếu chỉ nối theo citation_key, key1 của bài khác có thể bị ghép nhầm. Nếu chỉ nối candidate vào papers, công trình B hoặc C ở ngoài dải publication có thể bị đánh giá sai là reference không hợp lệ. Việc join hierarchy với elements thực hiện qua element_id và cùng arxiv_id; mỗi version có cây riêng.

Trong ví dụ trên, ground truth B nằm ở cand_2 nên reciprocal rank là 1/2; chỉ hai candidate tồn tại nên ba slot cuối null. Đây là ví dụ logic, không phải dòng trong dataset dự án.

## 7.2. Quy trình xuất

[export.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/export.py) sử dụng PyArrow, lọc bảng theo publication IDs và ép về schema công bố. Các trường nội bộ như position và provenance không được đưa vào schema cuối. Hệ thống bảo toàn thứ tự dòng hierarchy thay vì sắp xếp lại theo ID, do M2 đã mã hóa thứ tự tài liệu qua thứ tự dòng. Các bảng còn lại được sắp theo khóa. Số dòng mặc định mỗi shard là 100.000.

```text
dataset/
  README.md
  data/
    papers/
    references/
    elements/
    hierarchy/
    bibtex/
    predictions/
```

Dataset Card khai báo sáu config, mỗi config đọc `data/<table>/*.parquet` với Hugging Face split tên train. Tên split này là cách loader tổ chức bảng, không phải split huấn luyện; partition thật nằm trong predictions và có giá trị train, valid hoặc test.

Nhóm chọn scope `all_entries`: mỗi entry của publication thuộc split có một prediction kể cả khi chưa có nhãn. groundtruth_arxiv_id null biểu thị chưa có nhãn; không được tính là nhãn âm. cand_1 đến cand_5 là thứ tự xếp hạng, null ở các vị trí còn lại nếu pool có dưới năm candidate. Publication ngoài split không có prediction, nhưng vẫn có thể xuất hiện trong năm bảng dữ liệu còn lại.

### 7.2.1. Tại sao chọn Parquet và sharding?

Parquet lưu theo cột, có schema, hỗ trợ compression và đọc một phần cột. Khi chỉ cần metadata hoặc predictions, người đọc không phải tải toàn bộ nội dung LaTeX từ elements. Sharding giúp tránh một tệp đơn quá lớn và phù hợp Dataset Viewer/streaming. Code _write_shards chia theo số dòng với giới hạn mặc định 100.000; một bảng có 230.000 dòng sẽ có ba shard theo giới hạn này. Số shard thực tế còn phụ thuộc số dòng của bảng và cách xử lý bảng rỗng; không suy ra dung lượng byte từ số dòng vì content có độ dài khác nhau.

Dataset Card dùng YAML khai báo cấu hình; ví dụ hai trong sáu config (bản thật phải có đủ sáu):

```yaml
configs:
- config_name: papers
  data_files:
  - split: train
    path: data/papers/*.parquet
- config_name: predictions
  data_files:
  - split: train
    path: data/predictions/*.parquet
```

Khi dùng thư viện datasets, chọn config name và split train. Sau đó lọc trường partition nếu chỉ cần test. Không đọc train trong YAML rồi mặc định đó là dữ liệu đã dùng huấn luyện.

### 7.2.2. Các bước thực hiện bên trong stage_export

1. Kiểm tra member được khai báo trong members.yaml; đọc assignments đã xác minh, chọn đúng ID thuộc member.
2. Đọc manifest labeling và model, đối chiếu chuỗi provenance trước khi đọc dữ liệu; đọc đúng bảng nguồn và kiểm tra checksum.
3. Tạo DatasetInputs; lọc sáu bảng theo citing publication, chọn/cast schema Arrow cuối, kiểm tra coverage của predictions đối chiếu splits và labels.
4. Ghi các shard và README vào thư mục staging tạm. Chạy checker trên dataset vừa tạo.
5. Nếu checker báo lỗi hoặc manifest thay đổi trong lúc xuất, dừng; không công bố staging dở dang. Nếu hợp lệ, ghi manifest export ở ngoài thư mục dataset rồi rename staging thành thư mục đích. Không ghi đè một run ID đã tồn tại.

Cơ chế staging và rename là biện pháp an toàn ghi dữ liệu của pipeline CLI; gọi trực tiếp export_dataset cấp thấp không thay thế quy trình kiểm tra manifest ở stage_export.

## 7.3. Kiểm định và truy xuất nguồn gốc

Pipeline đối chiếu chuỗi checksum của các artifact pairing, labeling, model input và model output. Snapshot M2 phải được xác minh từ checksum bàn giao trước pairing; không bổ sung checksum ngược vào một run cũ rồi xem như đã xác minh. Assignment và hai registry manual/auto cũng được kiểm tra trước export. Bản preview không tương đương bản chính thức.

Bộ kiểm tra độc lập `check_dataset` kiểm tra schema/nullability, ID, khóa, foreign key, phạm vi member, candidate cùng publication và hierarchy theo từng version (root, parent, cycle). Nó nhận splits độc lập để phát hiện cả việc mất đồng thời toàn bộ BibTeX và predictions của một publication thuộc split. Bản chính thức cần đầy đủ predictions, đúng partition và ground truth theo đầu vào. ID được kiểm tra cú pháp base arXiv hiện đại hoặc legacy; không xác minh sự tồn tại qua API.

Những kiểm tra này xác nhận contract và tính toàn vẹn, không chứng minh mọi nhãn hay mọi dự đoán là đúng về ngữ nghĩa.

### 7.3.1. Checksum và provenance xuyên suốt

```{mermaid}
flowchart TD
  A[TV2: M2 tables và checksum bàn giao] --> B[Pairing manifest]
  C[Catalog M1 và assignments] --> B
  B --> D[Labeling manifest]
  D --> E[Prepare input manifest]
  E --> F[Model manifest]
  F --> G[Export manifest]
  D --> G
  A --> G
  C --> G
```

SHA-256 được dùng để phát hiện dữ liệu thay đổi, kể cả field không được model sử dụng. Nếu M2 sửa BibTeX sau khi labeling thì tên citation key có thể còn giống nhưng identity thay đổi, làm nhãn cũ không còn hợp lệ. Vì vậy final export yêu cầu cả bibtex_snapshot_verified và manual_fingerprints_verified, kiểm tra snapshot ba bảng M2 ngay từ pairing và bảo toàn manifest liên kết. Với sharded snapshot, đường dẫn shard tương đối và checksum từng file phải nhất quán. Không vá manifest cũ để bypass kiểm tra.

### 7.3.2. Các trường hợp checker phải phát hiện

| Invariant | Phản ví dụ | Hậu quả nếu bỏ qua |
| --- | --- | --- |
| Đúng 6 thư mục/config và schema | predictions có thêm cột nội bộ, thiếu config hierarchy | Viewer không đọc theo contract |
| Phạm vi publication | Bảng chứa ID của member khác | Xuất nhầm dữ liệu |
| Khóa chính | Hai dòng predictions cho cùng (arxiv_id, key) | Ranking không xác định |
| Coverage độc lập | Xóa toàn bộ BibTeX và predictions của một bài thuộc split | Mất paper mà checker tự suy từ dữ liệu còn lại không phát hiện |
| Candidate membership | cand_1 thuộc reference của bài khác | Sai phạm vi đối sánh |
| Top-5 | Candidate lặp, null ở giữa khi vẫn còn ứng viên | Danh sách xếp hạng không hợp lệ |
| Hierarchy | Hai parent khác nhau trong cùng version, self-loop, cycle | Cấu trúc không còn là cây |
| Base ID | 2413.12345, arXiv:2401.12345, 2401.12345v2 | Khóa join sai cú pháp |

Checker đọc Parquet theo batch, giữ chỉ mục SQLite trên đĩa cho kiểm tra hierarchy qua nhiều shard. Việc xác minh dựa trên splits gốc đã kiểm tra checksum, không dựng splits từ predictions. Nếu split paper mất tất cả BibTeX, checker báo lỗi ngay cả khi predictions cũng đã mất. Kiểm tra membership không yêu cầu ref_arxiv_id nằm trong papers vì papers là tập bài trích dẫn thuộc dải được giao. Kiểm tra ID theo valid_arxiv_id của M1 chỉ là kiểm tra cú pháp, không gọi API xác minh bài tồn tại.

Bản preview có ích để kiểm tra sơ bộ schema trước khi có model, nhưng nới một số yêu cầu coverage. Vì vậy kết quả preview pass không được dùng thay cho kiểm định final. Các test liên quan: [test_export.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/tests/test_export.py), [test_snapshot_pipeline.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/tests/test_snapshot_pipeline.py), [test_provenance.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/tests/test_provenance.py).

## 7.4. Tái lập bản xuất của thành viên

Cài dependencies và chuẩn bị các đường dẫn M1/M2, catalog, labeling, model đúng snapshot theo [EXPERIMENTS.md](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/docs/EXPERIMENTS.md). Sau khi model chạy xong, từ root repo code:

```bash
python -m m3.src.pipeline --stage export \
  --config m3/configs/members.yaml --run-id final-r1 --member 24120058 \
  --labeling-dir /data/m3/labeling-r1 --model-dir /data/m3/model-r1
```

Đường dẫn minh họa phải thay bằng thư mục thực tế. Kiểm định độc lập có thể chạy như sau:

```python
from pathlib import Path
import pyarrow.parquet as pq
from m3.src.export import check_dataset

report = check_dataset(
    "/data/final-r1/export_24120058/dataset",
    publication_ids=Path("/data/member_ids.txt").read_text().split(),
    splits=pq.read_table("/data/label-run/splits.parquet"),
)
if not report["ok"]:
    raise ValueError(report["errors"])
```

Sau khi kiểm tra thành công, upload thư mục dataset lên Hugging Face Dataset repository công khai, kiểm tra sáu config trong viewer, và dùng link thực tế để nộp. Không upload nhầm manifest nội bộ hay dữ liệu ngoài phạm vi member.

## 7.5. Trạng thái công bố

Chưa có link Hugging Face cuối hoặc manifest export thực nghiệm trong snapshot Book được đối chiếu. Do đó không khẳng định dataset đã upload hoặc checker đã pass trên bản cuối. Khi có artifact kiểm định thực tế, cần bổ sung link, run ID, số dòng và shard từng bảng, checksum và kết quả kiểm tra; không dùng số liệu pilot M2 để thay cho thống kê dataset M3.

Nguồn: [pipeline.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/pipeline.py), [contracts.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/contracts.py), [export.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/export.py), [yêu cầu M3](https://hcmus-cs-ta.github.io/lab-book/intro-ds/statement/matching/).

## 7.6. Cách đọc dataset sau khi công bố và ghi kết quả

Ví dụ sử dụng sau khi có repo ID thực tế (không chạy mạng trong quá trình build Book):

```python
from datasets import load_dataset

repo_id = "OWNER/DATASET_NAME"  # thay bằng repo đã xác minh
predictions = load_dataset(repo_id, "predictions", split="train", streaming=True)
test_predictions = predictions.filter(lambda row: row["partition"] == "test")
for row in test_predictions.take(3):
    print(row["arxiv_id"], row["citation_key"], row["cand_1"])
```

Lệnh trên chỉ dùng để minh họa cách đọc sau khi upload. Các thao tác so sánh ground truth và candidate cần xử lý null đúng cách. Để xác minh bản xuất, lưu manifest cùng run ID bên ngoài repo dataset và công bố một bản tổng hợp đã đối chiếu gồm row count, shard count, kích thước byte và checker status. Không tải dữ liệu Hub trong code cell của Book.

Các con số chính cần báo khi có kết quả final:

| Chỉ số | Cách tính/nguồn | Ý nghĩa |
| --- | --- | --- |
| Số publication | papers.num_rows và phạm vi assignments | Độ bao phủ dải |
| Số reference arXiv | references.num_rows | Kích thước candidate pool |
| Số element/hierarchy | manifest row_counts | Mức độ cấu trúc hóa |
| Số BibTeX | bibtex.num_rows | Số query tiềm năng |
| Số predictions | count theo partition | Độ bao phủ matching |
| Ground truth non-null | count theo partition | Số nhãn có thể đánh giá |
| Số shard và dung lượng | Parquet metadata, file sizes | Chi phí lưu trữ/truy cập |
| Trạng thái checker | check_dataset với splits xác minh | Tính toàn vẹn của bản xuất |

Không dùng số row của M2 lịch sử cho bảng final, đặc biệt khi đã sửa root recovery, bibliography và key mapping. Để tái lập, phải giữ đúng commit, seed 2026 (hoặc seed thực tế được ghi trong manifest), đường dẫn snapshot, phiên bản thư viện, assignments, nhãn đã review, split và artifact model. Các URL Hugging Face chỉ bổ sung khi đã xác minh viewer và repo thực tế.
