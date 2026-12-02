---
title: 5. Bibliography Extraction & Deduplication
short_title: 05. Bibliography
label: m2-05-bibliography
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 5. Bibliography Extraction & Deduplication

## 5.1. Bài toán và thiết kế

Bibliography là cầu nối giữa văn bản LaTeX ở M2 và bài toán đối sánh ở M3. Một tài liệu có thể khai báo tài liệu tham khảo trong cơ sở dữ liệu .bib, trong tệp .bbl đã biên dịch, hoặc trực tiếp bằng lệnh `\bibitem`. Cùng một công trình có thể xuất hiện với nhiều citation key qua các phiên bản, trong khi một key giống nhau chưa chắc đại diện cho cùng một công trình.

Nhóm tách hai nhiệm vụ: trích xuất và hòa giải các nguồn trong từng phiên bản, sau đó hợp nhất các entry của toàn bộ phiên bản thuộc cùng publication. Không khử trùng lặp giữa các publication độc lập vì mỗi bài có không gian citation key riêng.

## 5.2. Trích xuất và chuẩn hóa

Hàm [extract_bibliography_detailed](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/bibliography.py) nhận tài liệu đã được gathering, thay vì tự duyệt mọi tệp trong archive. Thứ tự xử lý là cơ sở dữ liệu BibTeX gốc trước, dữ liệu BBL sau, cuối cùng là bibliography trong phần LaTeX đã gather. Với nguồn bổ sung, chỉ giữ entry liên quan đến các key đang hoạt động (key được trích dẫn hoặc đã có trong nguồn chính).

- `parse_bib`: đọc các entry từ .bib; các nguồn chuyển đổi .bbl.bib được ưu tiên thấp hơn .bib gốc.
- `parse_bibitems`: chuyển các mục bibliography in sẵn và các lệnh bibitem thành entry có cấu trúc.
- `parse_biblatex_bbl` và `parse_amsrefs_bbl`: xử lý các dạng BBL có cấu trúc riêng, không ép toàn bộ BBL về cùng một cú pháp.
- `normalize_entry`: chuẩn hóa trường metadata trước khi đối sánh và xuất bảng.

Việc giữ BBL có ý nghĩa đặc biệt khi tác giả không cung cấp .bib. M1 có thể giữ nguyên tài sản văn bản gốc và tạo đầu vào chuyển đổi cho parser; M2 lựa chọn nguồn BBL có liên hệ với compilation root. Khi hai BBL cạnh tranh không thể phân giải an toàn, hệ thống ghi chẩn đoán thay vì đoán. BBL bị cắt cụt hoặc cú pháp không được hỗ trợ cũng được ghi nhận để kiểm tra.

Khi .bib và .bbl cùng chứa một key, các giá trị gốc đã có được giữ, metadata bổ sung tương thích có thể điền vào trường còn thiếu. Hai bản ghi bổ sung cho nhau không phải lỗi; metadata thực sự xung đột được lưu dấu vết phục vụ QA.

## 5.3. Nhận diện cùng công trình qua các phiên bản

Hàm `unify_bibliography` chuẩn hóa entry, xây dựng chữ ký và lập chỉ mục candidate cluster. Quy tắc không dựa duy nhất vào citation key:

1. Tạo cluster từ entry có DOI hoặc arXiv ID trước để tránh một entry thiếu định danh vô tình nối hai công trình khác nhau.
2. Xét các entry còn lại bằng những khóa chỉ mục từ chữ ký; kiểm tra tính tương thích với cluster và ít nhất một thành viên.
3. DOI hoặc arXiv ID trùng là bằng chứng mạnh; với metadata không có định danh, so sánh title chuẩn hóa, tác giả, năm và các điều kiện bảo vệ như type hoặc URL cùng tài liệu. Title ngắn hay thiếu tác giả cần thêm bằng chứng.
4. Nếu nhiều cluster đều phù hợp, ưu tiên chữ ký khớp chính xác; trong trường hợp đủ điều kiện có thể xét lineage của key qua phiên bản. Trường hợp còn mơ hồ được giữ thận trọng thay vì gộp tùy ý.

Thiết kế này ưu tiên tránh false merge: gộp nhầm hai công trình sẽ làm sai cả nội dung BibTeX và nhãn matching về sau.

## 5.4. Hợp nhất trường và đổi citation key

Sau khi xác định cluster, hệ thống hợp nhất các trường không rỗng, thay vì chỉ chọn nguyên một entry. Với trường tương đương, lựa chọn giá trị phù hợp hơn; xung đột thực sự tuân theo chính sách ưu tiên giá trị sớm trong cùng phiên bản và giá trị mới hơn giữa các phiên bản, có ngoại lệ bảo vệ metadata phong phú như danh sách tác giả đầy đủ. Các biến thể được giữ trong provenance nội bộ, không thêm cột vào schema công bố.

Ví dụ minh họa (không phải dữ liệu thực nghiệm): v1 có key `smith2020` với title, authors, year; v2 đổi key thành `smith_paper` và thêm DOI. Nếu đủ bằng chứng cùng công trình, kết quả giữ một key canonical, hợp nhất title, authors, year, DOI và ánh xạ key cũ theo từng phiên bản. Các lệnh cite trong nội dung được đổi theo ánh xạ trước khi khử trùng lặp elements. Việc lưu ánh xạ theo phiên bản tránh nhầm khi cùng key được dùng cho công trình khác ở phiên bản khác.

Bảng `bibtex` cuối có khóa (arxiv_id, citation_key), cùng entry_type, title, authors, year, doi, journal và url. Các chẩn đoán không được nhồi vào cột JSON trong Parquet.

## 5.5. Đo hiệu quả khử trùng lặp

Tỷ lệ giảm entry được tính bằng (số trước − số sau) / số trước. Đây là tỷ lệ giảm số bản ghi, không phải độ chính xác nhận diện trùng lặp.

```{code-cell} python
:tags: [remove-input]
import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

p = next((p for p in [Path("data/m2_qa_report.json"), Path("../data/m2_qa_report.json"), Path("book/data/m2_qa_report.json")] if p.is_file()), None)
if p is None:
    print("Chưa có snapshot QA M2.")
else:
    qa = json.loads(p.read_text(encoding="utf-8"))
    b = qa["tables"]["bibtex"]
    before, after = b["entries_before_dedup"], b["entries_after_dedup"]
    print(qa.get("scope", ""))
    display(pd.DataFrame({"Chỉ số": ["Trước dedup", "Sau dedup", "Giảm", "Tỷ lệ giảm (%)"],
                          "Giá trị": [before, after, before-after, round(100*(before-after)/before, 2) if before else None]}))
    ax = pd.Series({"Trước": before, "Sau": after}).plot.bar(rot=0, ylabel="Số entry", title="BibTeX trước và sau dedup")
    plt.tight_layout()
    plt.show()
```

Snapshot pilot trong Book có 6.633 entry trước và 4.582 sau hợp nhất, giảm 2.051 entry (khoảng 30,92%). Đây là kết quả trên 60 publication và 94 phiên bản nguồn, không đại diện toàn bộ dải được giao. Để đánh giá chất lượng merge cần rà các cluster xung đột, trường thiếu, key không giải được và kiểm tra mẫu đối chiếu nguồn, bên cạnh số lượng giảm.

Nguồn triển khai: [bibliography.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/bibliography.py), [bibitem.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/bibitem.py), [bibliography_fields.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/bibliography_fields.py), [BBL support](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/docs/bbl_support.md).
