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

## 7.3. Kiểm định và truy xuất nguồn gốc

Pipeline đối chiếu chuỗi checksum của các artifact pairing, labeling, model input và model output. Snapshot M2 phải được xác minh từ checksum bàn giao trước pairing; không bổ sung checksum ngược vào một run cũ rồi xem như đã xác minh. Assignment và hai registry manual/auto cũng được kiểm tra trước export. Bản preview không tương đương bản chính thức.

Bộ kiểm tra độc lập `check_dataset` kiểm tra schema/nullability, ID, khóa, foreign key, phạm vi member, candidate cùng publication và hierarchy theo từng version (root, parent, cycle). Nó nhận splits độc lập để phát hiện cả việc mất đồng thời toàn bộ BibTeX và predictions của một publication thuộc split. Bản chính thức cần đầy đủ predictions, đúng partition và ground truth theo đầu vào. ID được kiểm tra cú pháp base arXiv hiện đại hoặc legacy; không xác minh sự tồn tại qua API.

Những kiểm tra này xác nhận contract và tính toàn vẹn, không chứng minh mọi nhãn hay mọi dự đoán là đúng về ngữ nghĩa.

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
