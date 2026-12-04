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

Benchmark M2 dùng Google Colab CPU và đầu vào M1 đã staging, theo bốn tập
5.000 ID. CLI `python -m m2.src.parsing.cli` tự gọi `run_benchmark()`
trong hàm `run()`: vừa xử lý corpus vừa đo thời gian và RSS, không cần
gọi thêm một hàm benchmark riêng.

Theo [benchmark.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/benchmark.py), trường
`end_to_end_wall_seconds` đo processing, export parts và merge. Validation
và checksum được đo thành hai stage riêng; không cộng chúng vào trường
end_to_end. `peak_rss_bytes` là peak RSS cây tiến trình trong stage
end_to_end, lấy mẫu khoảng 50 ms. Nếu không lấy mẫu được, code có fallback
sang lifetime RSS; cần kiểm tra `peak_rss_source` trước khi so sánh.

Để nhất quán với implementation, bảng 9.2 dùng cặp số đo native
end_to_end/peak RSS của cùng stage; validation/checksum được báo riêng nếu
cần. Thời gian staging corpus, crawl M1 và upload không thuộc phép đo.
Giây/publication = wall time / 5.000 ID, gồm cả ID không có TeX hoặc lỗi.
Dung lượng đầu ra là tổng byte của đúng ba bảng công khai `elements`,
`hierarchy`, `bibtex`, không cộng `hierarchy_internal` hay log.
Nguồn triển khai: [cli.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/cli.py).

## 9.2. Thời gian và RAM theo range

Bảng chính thức chỉ nhận phép đo trực tiếp trên Colab CPU theo phạm vi
9.1. Giá trị chưa xác minh giữ trống.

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

## 9.3. Tham chiếu thực nghiệm Colab của 24120058

Báo cáo M2 lịch sử ghi lại sáu phiên thực hiện ngày 22–23/11/2026 trên
Google Colab CPU. Các record đã đo được lưu tại
[run_metrics.json](https://github.com/rabbitvn66/intro2DS-book/blob/d797c3fb9f8b9d3be438f35da8a2dad32476e03b/m2_report_data/run_metrics.json),
phương pháp tại [m2_report.md](https://github.com/rabbitvn66/intro2DS-book/blob/d797c3fb9f8b9d3be438f35da8a2dad32476e03b/m2_report.md).
Đây là lượt chạy notebook cũ, gồm các lần sửa lỗi/rerun; RAM lấy mẫu RSS
của notebook mỗi 0,2 giây, không xác minh là cùng định nghĩa cây tiến trình
và stage end_to_end của CLI hiện tại.

```{code-cell} python
:tags: [remove-input]
import json
import pandas as pd
import plotly.express as px
evidence_058 = json.loads((cb.DATA / "benchmarks" / "24120058_evidence.json").read_text(encoding="utf-8"))
history = evidence_058["m2_historical_colab"]
sessions = pd.DataFrame(history["sessions"])
sessions["Phiên"] = [f"Phiên {i}" for i in range(1,len(sessions)+1)]
sessions["RAM notebook đỉnh (MiB)"] = sessions["peak_rss_bytes"]/2**20
display(sessions[["Phiên","ids_attempted","wall_seconds","RAM notebook đỉnh (MiB)"]].rename(columns={"ids_attempted":"Lượt ID","wall_seconds":"Giây"}).style.hide(axis="index").format({"Giây":"{:,.1f}","RAM notebook đỉnh (MiB)":"{:,.1f}"}))
print(f"Tổng thời gian các phiên: {sessions['wall_seconds'].sum()/3600:.2f} giờ")
print(f"Peak RSS notebook lớn nhất: {sessions['peak_rss_bytes'].max()/2**30:.2f} GiB")
print(f"Lượt ID (gồm rerun): {sessions['ids_attempted'].sum():,}")
px.bar(sessions,x="Phiên",y="wall_seconds",title="Thời gian các phiên Colab lịch sử",labels={"wall_seconds":"Wall time (giây)"},template="plotly_white").show()
```

Tổng thực đo lịch sử là 10.159,5 giây (2,82 giờ), 5.615 lượt ID và peak RSS
notebook 1,90 GiB. Hai phiên lớn nhất xử lý 5.151 lượt ID trong 9.598,7
giây. Dữ liệu này thích hợp làm mốc dự toán quy mô, nhưng không phải
benchmark cold run duy nhất của commit mới.

## 9.4. Dự toán benchmark toàn range 24120058

**Kịch bản giả định, không phải kết quả đo trên Colab của code hiện tại.**
Từ hai phiên Colab lịch sử lớn nhất, giả định chi phí trung bình mỗi lượt
ID giữ nguyên khi xử lý 5.000 ID. RAM dự trù 3 GiB (khoảng kế hoạch 2–4
GiB, không phải khoảng tin cậy) vì lượt toàn range phải hợp nhất nhiều
part; mốc cũ 1,90 GiB chỉ là RSS notebook. Dung lượng dự toán bằng MB/dòng
của ba bảng cũ nhân với số dòng của bảng xuất hiện tại; đây là phép ước
lượng dung lượng, không phải số byte thực đo.

```{code-cell} python
:tags: [remove-input]
scenario = evidence_058["planning_scenario"]["m2"]
rows = pd.DataFrame(scenario["output_rows"])
rows["MB ước tính"] = rows["historical_reported_mb"] * rows["current_rows"] / rows["historical_rows"]
display(rows.rename(columns={"table":"Bảng","historical_rows":"Số dòng cũ","current_rows":"Số dòng hiện tại","historical_reported_mb":"MB cũ"}).style.hide(axis="index").format({"Số dòng cũ":"{:,.0f}","Số dòng hiện tại":"{:,.0f}","MB cũ":"{:.1f}","MB ước tính":"{:.1f}"}))
estimate = pd.DataFrame([
    {"Chỉ số":"Wall time", "Giá trị":f"{scenario['wall_seconds_estimate']/3600:.2f} giờ", "Trạng thái":"Ước tính"},
    {"Chỉ số":"Giây/publication", "Giá trị":f"{scenario['wall_seconds_estimate']/5000:.2f}", "Trạng thái":"Ước tính"},
    {"Chỉ số":"Peak RAM", "Giá trị":f"{scenario['rss_planning_gib']} GiB", "Trạng thái":"Giả định dự trù RAM"},
    {"Chỉ số":"Dung lượng ba bảng", "Giá trị":f"{scenario['output_size_estimate_reported_mb']:.0f} MB", "Trạng thái":"Ước tính"},
])
display(estimate.style.hide(axis="index"))
```

Dự toán wall time khoảng **2,59 giờ**, tương đương 1,86 giây/ID; dung lượng
khoảng **505 MB**. Số liệu Colab cũ và số dòng xuất hiện tại có phạm vi khác
nhau; phương pháp, mức nén và môi trường có thể thay đổi. Không suy ra
speedup giữa hai commit. Pilot mới 20 bài trên macOS có thời gian
end_to_end 5,144 giây, nhưng khác môi trường và phạm vi nên không được dùng
để thay số đo Colab.

Khi chạy CLI thật trên Colab, trích trực tiếp
`end_to_end_wall_seconds`, `peak_rss_bytes`, `stages` và kích thước
ba bảng từ `benchmark_<label>.json` sau khi xác minh đủ 5.000 ID và
trạng thái run. Chỉ khi đó mới cập nhật bảng chính thức tại 9.2.
Xem [hướng dẫn đo native](../data/benchmarks/README.md). Kết quả kiểm định
chất lượng dữ liệu được trình bày tại [Chương 08](08_results_qa.md).
