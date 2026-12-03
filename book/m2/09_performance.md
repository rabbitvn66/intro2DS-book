---
title: 9. Đánh giá hiệu năng
short_title: 09. Hiệu năng
label: m2-09-performance
execute:
  cache: false
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 9. Đánh giá hiệu năng

## 9.1. Phạm vi phép đo

Benchmark chạy parser trên **Google Colab CPU**, theo bốn tập 5.000 ID. Wall time
đo từ lúc bắt đầu đọc đầu vào M1 đến khi hoàn tất phân tích, hợp nhất, kiểm định
và xuất ba bảng `elements`, `hierarchy`, `bibtex`. Thời gian tải corpus lên
runtime và thời gian thu thập M1 không nằm trong phép đo parser.

RAM được báo bằng **RSS cực đại của cây tiến trình** trong cùng khoảng đo.
Thời gian trung bình/publication bằng wall time chia 5.000 ID, bao gồm ID
không có TeX hoặc kết thúc với lỗi. Dung lượng đầu ra chỉ tính ba bảng Parquet
công khai, không cộng bản hierarchy nội bộ hoặc log.

## 9.2. Thời gian và RAM theo range

Các ô chưa có phép đo được giữ trống. Bảng và hai biểu đồ đọc chung dữ liệu
Colab; khi điền số liệu của một range, cột tương ứng được cập nhật khi build.

```{code-cell} python
:tags: [remove-input]
import sys
from pathlib import Path
from IPython.display import display
import plotly.io as pio
for base in [Path.cwd(), *Path.cwd().parents]:
    if (base / "colab_benchmarks.py").is_file():
        sys.path.insert(0, str(base)); break
import colab_benchmarks as cb
pio.renderers.default = "plotly_mimetype"
runs = cb.load_runs("m2")
display(cb.table(runs, "m2"))
for figure in cb.figures(runs):
    figure.show()
```

## 9.3. Cách đọc kết quả

So sánh giữa các range cần cùng phạm vi công đoạn và chính sách cache. Số version,
khối lượng source và tài nguyên Colab được cấp có thể khác nhau, nên thời gian
toàn range chưa tách riêng được ảnh hưởng của từng yếu tố. Tỷ lệ `ok` và
`ok + partial` được trình bày ở [kết quả phân tích](08_results_qa.md).
