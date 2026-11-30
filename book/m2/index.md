---
title: Milestone 2 — Phân tích cấu trúc và chuẩn hóa
short_title: Milestone 2
label: m2-index
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# Milestone 2 — Phân tích cấu trúc và chuẩn hóa

M2 tìm gốc theo `\documentclass`, gom các file trên đường biên dịch và xây cây cho từng version. Nội dung của conditional chưa xác định được lưu trong audit của lượt chạy. Version PDF-only hoặc thiếu source đã xác nhận vẫn xuất hiện trong thống kê coverage.

Các phần tử được chuẩn hoá trước khi so khớp chính xác giữa các version. Mỗi lần xuất hiện trong một version có một ID riêng để cây giữ đúng cha và thứ tự. Công thức giữ label, tag và cấu trúc đánh số theo dòng. Citation được đổi sang key canonical một lần. Các trường reference bổ sung được hợp nhất khi có bằng chứng cùng tác phẩm.

## Coverage, khử trùng lặp và tài nguyên

Biểu đồ và bảng được tạo lúc biên dịch Book từ `data/m2_qa_report.json`. Phạm vi lấy từ QA của lượt chạy. Số liệu trên danh sách đầy đủ của lượt chạy trước nằm trong [báo cáo M2 trên 5.000 bài](https://github.com/rabbitvn66/intro2DS-book/blob/main/m2_report.md).

```{code-cell} python
:tags: [remove-input]
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px

for folder in (Path.cwd(), *Path.cwd().parents):
    if (folder / "bookdata.py").is_file():
        sys.path.insert(0, str(folder))
        break
import bookdata as bd

qa = bd.read_json_data("m2_qa_report.json")
if not qa:
    print("Chưa có QA của lượt chạy được chọn trong data/m2_qa_report.json.")
else:
    counts = qa["versions"]["counts"]
    print(qa.get("scope") or "Phạm vi được ghi trong artifact của lượt chạy.")
    print(f'{counts["publications"]} bài, {counts["versions"]} version có kết quả QA.')
    status = pd.Series(counts["by_status"], name="Số version").rename_axis("Trạng thái").reset_index()
    px.bar(status, x="Trạng thái", y="Số version", text_auto=True).show()
    tables = qa.get("tables") or {}
    nodes = tables.get("element_dedup") or {}
    bib = tables.get("bibtex") or {}
    display(pd.DataFrame([
        ("Phần tử không kể gốc", nodes.get("non_root_occurrences"), nodes.get("unique_non_root_elements")),
        ("BibTeX", bib.get("entries_before_dedup"), bib.get("entries_after_dedup")),
    ], columns=["Đơn vị", "Trước dedup xuyên version", "Sau dedup xuyên version"]))
    benchmark = qa.get("benchmark") or {}
    if benchmark.get("available"):
        seconds = benchmark["end_to_end_wall_seconds"]
        total = benchmark["counts"].get("publications_attempted", counts["publications"])
        display(pd.Series({
            "Wall time (giây)": seconds,
            "Giây/bài": seconds / total if total else None,
            "Peak RSS (byte)": benchmark["peak_rss_bytes"],
            "Dung lượng đầu ra (byte)": benchmark["output_total_bytes"],
        }).to_frame("Giá trị"))
    else:
        print("Lượt chạy này chưa đo thời gian và RAM trên Colab.")
    validation = qa["validation"]
    print(f'Kiểm tra Parquet ghi nhận {validation["error_total"]} lỗi và '
          f'{validation["warning_total"]} cảnh báo.')
```
