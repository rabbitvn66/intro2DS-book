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

Các artifact hiện có không cùng phương pháp/môi trường: một bản tổng hợp
có timing ước tính và thiếu thông tin đo RSS; một báo cáo Colab lịch sử
gồm nhiều phiên notebook có rerun; một bộ native benchmark nhiều lượt
trên WSL2; và một range chưa có artifact hiệu năng xác minh. Trạng thái,
phạm vi, môi trường và số tham chiếu được trình bày chung dưới đây.

```{code-cell} python
:tags: [remove-input]
display(cb.reference_table("m2"))
```

Các số thời gian/RSS/dung lượng trong bảng tham chiếu không nhất thiết
thuộc cùng cửa sổ đo. Đặc biệt, 5 lượt WSL2 có 5.007 lượt ID, trong đó
7 publication trùng, chưa gồm thời gian merge cuối; dung lượng của
snapshot hợp nhất được lấy độc lập từ ba Parquet đã kiểm checksum.
Báo cáo Colab lịch sử có 5.615 lượt ID, 6 phiên, gồm rerun và RSS notebook,
không tương đương native end_to_end. Bản tổng hợp 5.000 ID còn lại có
trường thời gian estimated, chưa đủ provenance môi trường/RSS để coi là
số đo Colab. Dữ liệu chi tiết và checksum xem
`data/benchmarks/group_reference.json`. Không tính speedup giữa các hàng.

## 9.4. Dự toán cùng phương pháp cho toàn nhóm

**Kịch bản giả định, không phải số đo Colab của code hiện tại.** Dùng
hai phiên Colab lịch sử lớn nhất của 24120058 (5.151 lượt ID trong
9.598,7 giây), chuẩn hóa về 5.000 ID để có mốc 2,59 giờ ứng với 7.552
version có TeX. Áp dụng một giả định chi phí/version có TeX cho cả bốn range:

$$
\widehat T_i=T_{ref}\frac{V_{i,tex}}{V_{ref,tex}},
\qquad \widehat t_i=\frac{\widehat T_i}{5000}.
$$

Dung lượng dự toán sử dụng MB/dòng của ba bảng lịch sử nhân số dòng
tương ứng của snapshot hiện tại, rồi cộng lại:

$$
\widehat S_i=\sum_{b\in\{elements,hierarchy,bibtex\}}
\frac{S_{ref,b}}{N_{ref,b}}N_{i,b}.
$$

Đây là MB theo quy ước báo cáo cũ, không phải byte chính xác của file.
RAM 4 GiB là mức dự trù RSS chung (được chọn cao hơn đỉnh khoảng 3,04 GiB
đã quan sát trong lượt WSL2), không phải số đo hoặc bảo đảm peak của mỗi
range. Dùng cùng giả định cho mọi thành viên để tránh tạo khác biệt
không có bằng chứng.

```{code-cell} python
:tags: [remove-input]
display(cb.planning_table("m2"))
for figure in cb.planning_figures("m2"):
    figure.show()
```

## 9.5. Nhận xét và giới hạn

Cùng 5.000 ID không đồng nghĩa cùng khối lượng parsing: số version có
TeX, độ dài văn bản, số entry và mức độ phức tạp cấu trúc LaTeX khác nhau.
Dự toán thời gian theo số version và dung lượng theo số dòng là mô hình
đơn giản, chưa mô tả khác biệt độ dài nội dung, compression, tốc độ I/O,
bộ nhớ merge hoặc thay đổi implementation. Khi có byte thực của file,
ưu tiên dùng số thực trong phạm vi phù hợp; không coi dự toán là số đã đo.

Kết quả chất lượng và coverage xem [Chương 08](08_results_qa.md). Sau khi
đo đủ bốn range bằng cùng protocol, cập nhật bảng 9.2 và biểu đồ tự động
từ JSON; quy trình thu số đo native và provenance xem
[Benchmark Colab](../data/benchmarks/README.md).
