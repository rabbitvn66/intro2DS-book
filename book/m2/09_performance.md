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

## 9.1. Phạm vi và phương pháp đo

Benchmark M2 xét bốn range, mỗi range 5.000 ID, dùng Google Colab CPU và
snapshot M1 đã staging. CLI `python -m m2.src.parsing.cli` tự gọi
`run_benchmark()` khi xử lý và xuất dữ liệu; không cần gọi bộ đo riêng.

Theo [benchmark.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/benchmark.py),
`end_to_end_wall_seconds` bao gồm processing, export parts, merge;
validation và checksum được đo thành stage riêng, không nằm trong
end_to_end. `peak_rss_bytes` là RSS cây tiến trình cực đại trong cùng
stage (khoảng 50 ms/lần lấy mẫu). Kiểm tra `peak_rss_source`: lifetime
RSS fallback không tương đương sampled process-tree RSS. Thời gian
staging, crawl M1 và upload không thuộc phép đo. Giây/ID dùng mẫu số 5.000,
bao gồm bài thiếu TeX hoặc lỗi. Dung lượng là tổng byte đúng ba bảng
công khai elements, hierarchy, bibtex, không cộng hierarchy_internal.
Nguồn: [cli.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/cli.py).

## 9.2. Kết quả đo chuẩn hóa trên Colab CPU

Bảng chung giữ đủ bốn range, cùng phạm vi native end_to_end. Chỉ điền số
đo đã xác minh, không dùng số liệu máy khác, nhiều phiên có phạm vi khác
hoặc dự toán để lấp ô trống.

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

## 9.3. Đối chiếu nguồn số liệu của các range

Bảng tham chiếu giữ bốn hàng theo cùng cấu trúc: môi trường, phạm vi,
thời gian, RAM, dung lượng và trạng thái số liệu. Chỉ ghi dữ liệu được
thành viên phụ trách cung cấp; dấu — là ô chờ bổ sung. Các artifact có
khác biệt về môi trường hoặc cửa sổ đo không được coi là cùng benchmark.

```{code-cell} python
:tags: [remove-input]
display(cb.reference_table("m2"))
```

Số liệu đã có của 24120058 là sáu phiên Colab CPU ngày 22–23/11/2026:
10.159,5 giây (2,82 giờ), 5.615 lượt ID gồm rerun, RSS notebook lớn nhất
1,90 GiB và khoảng 480,3 MB của ba bảng công khai. Đây là số thực đo
lịch sử từ [báo cáo M2](../../m2_report.md), không phải một cold run
toàn range theo phạm vi native end_to_end của code hiện tại. Chi tiết
được lưu trong `24120058_evidence.json`. Không tính speedup từ các
số liệu chưa đồng nhất.

## 9.4. Dự toán hiệu năng (nếu chưa có phép đo chuẩn)

**Dự toán không phải kết quả thực nghiệm cuối.** Thành viên tự bổ sung
giá trị dự toán (nếu cần) và nguồn của range mình; không dùng số liệu
của thành viên khác để suy ra kết quả.

Với 24120058, hai phiên Colab lịch sử lớn nhất xử lý 5.151 lượt ID trong
9.598,7 giây. Dự toán wall time được chuẩn hóa về 5.000 ID:

$$
\widehat T=\frac{9598.7}{5151}\times 5000
\approx 9317.3\ \text{giây}.
$$

Tương ứng khoảng 2,59 giờ và 1,86 giây/ID. RAM dự trù 3 GiB là giả định
dựa trên peak RSS notebook cũ 1,90 GiB và nhu cầu hợp nhất toàn range,
không phải số đo của cây tiến trình. Dung lượng dự toán khoảng 505 MB,
tính từ MB/dòng của từng bảng lịch sử nhân với số dòng của snapshot
hiện tại rồi cộng ba bảng; không phải kích thước file đã đo. Căn cứ
và số liệu từng bảng được lưu trong artifact evidence.

```{code-cell} python
:tags: [remove-input]
display(cb.planning_table("m2"))
for figure in cb.planning_figures("m2"):
    figure.show()
```

## 9.5. Nhận xét và giới hạn

Số version có TeX, độ dài văn bản, số entry và độ phức tạp LaTeX ảnh
hưởng parsing; I/O và compression ảnh hưởng thời gian merge và dung
lượng Parquet. Không suy ra hiệu năng của range khác từ dự toán của
một thành viên, không tổng hợp hay xếp hạng khi chưa có đủ số liệu.

Kết quả chất lượng xem [Chương 08](08_results_qa.md). Các thành viên
cập nhật đúng hàng của mình trong JSON theo [hướng dẫn benchmark Colab](../data/benchmarks/README.md).
