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

## 9.4. Số đo Colab lịch sử của 24120058

Báo cáo [M2 trước đây](https://github.com/rabbitvn66/intro2DS-book/blob/d797c3fb9f8b9d3be438f35da8a2dad32476e03b/m2_report.md) ghi lại sáu phiên xử lý
ngày 22–23/11/2026 trên Google Colab CPU cho dải 5.000 publication.
Bộ số liệu gốc nằm tại
[run_metrics.json](https://github.com/rabbitvn66/intro2DS-book/blob/d797c3fb9f8b9d3be438f35da8a2dad32476e03b/m2_report_data/run_metrics.json) và
[table_sizes.json](https://github.com/rabbitvn66/intro2DS-book/blob/d797c3fb9f8b9d3be438f35da8a2dad32476e03b/m2_report_data/table_sizes.json).
Các record dưới đây được giữ nguyên trong artifact evidence; không dùng
số liệu này để điền benchmark toàn range chuẩn hóa ở mục 9.2.

Phép đo cũ tính wall time qua nhiều phiên, bao gồm chạy lại ID lỗi và
chạy lại sau thay đổi bộ gom. RAM là RSS của tiến trình notebook (gồm
Pandas và PyArrow), lấy mẫu mỗi 0,2 giây; không có bằng chứng rằng đây là
RSS cây tiến trình trong cùng cửa sổ đo như quy ước hiện tại.
Không có commit parser được xác minh cho sáu phiên này.

```{code-cell} python
:tags: [remove-input]
import json
import pandas as pd
import plotly.express as px

evidence_058 = json.loads((cb.DATA / "benchmarks" / "24120058_evidence.json").read_text(encoding="utf-8"))
history = evidence_058["m2_historical_colab"]
sessions = pd.DataFrame(history["sessions"])
sessions["Phiên"] = [f"Phiên {i}" for i in range(1, len(sessions)+1)]
sessions["Wall time (giờ)"] = sessions["wall_seconds"] / 3600
sessions["RAM notebook đỉnh (MiB)"] = sessions["peak_rss_bytes"] / 2**20
display(sessions[["Phiên","started","ids_attempted","batches","wall_seconds","Wall time (giờ)","RAM notebook đỉnh (MiB)"]]
    .rename(columns={"started":"Bắt đầu","ids_attempted":"Lượt ID","batches":"Số batch","wall_seconds":"Wall time (giây)"})
    .style.hide(axis="index").format({"Wall time (giây)":"{:,.1f}","Wall time (giờ)":"{:.3f}","RAM notebook đỉnh (MiB)":"{:,.2f}"}))
wall_sum = sessions["wall_seconds"].sum()
peak_rss = sessions["peak_rss_bytes"].max()
attempts = sessions["ids_attempted"].sum()
print(f"Tổng wall time các phiên: {wall_sum:,.1f} giây ({wall_sum/3600:.2f} giờ)")
print(f"RSS notebook lớn nhất: {peak_rss/2**20:,.2f} MiB ({peak_rss/2**30:.2f} GiB)")
print(f"Tổng lượt ID: {attempts:,}; có ID được xử lý nhiều lần.")
for column, title in [("wall_seconds", "Wall time từng phiên Colab lịch sử"),
                      ("RAM notebook đỉnh (MiB)", "RSS notebook cực đại từng phiên")]:
    fig = px.bar(sessions, x="Phiên", y=column, title=title, template="plotly_white",
                 labels={"wall_seconds":"Wall time (giây)"}, hover_data=["started","ids_attempted"])
    fig.show()
display(pd.DataFrame([{"Bảng": k, "Dung lượng đã báo cáo (MB)": v}
                      for k,v in history["reported_table_sizes_mb"].items()]))
print(f"Tổng dung lượng ba bảng công khai (số đã làm tròn): {sum(history['reported_table_sizes_mb'].values()):.1f} MB")
```

**Nhận xét.** Tổng thời gian là 10.159,5 giây (khoảng 2,82 giờ), với
5.615 lượt ID và RSS notebook lớn nhất 2.039.627.776 byte (khoảng 1,90 GiB).
Hai phiên đầu có nhiều lượt ID nhất, chiếm khoảng 94,5% tổng wall time;
các phiên sau phục vụ rerun và sửa lỗi. Không coi 5.615 lượt là 5.615
publication duy nhất, không lấy 5.000 chia cho tổng thời gian rồi trình bày
như throughput một cold run, và không cộng peak RAM của các phiên.
Dung lượng ba bảng công khai cũ là khoảng 480,3 MB theo số đã làm tròn
trong nguồn; không cộng hierarchy_internal và không chuyển thành byte
chính xác để điền schema benchmark.

## 9.5. Đối chiếu artifact code mới và điều kiện bổ sung benchmark

Gói [M2 benchmark 24120058](https://drive.google.com/file/d/1uP23mJo2lMWkS0DPt-iNcoOK0Ti0jzBT/view) của
commit `222d1a4` có một lượt parser thật trên 20 bài local,
31 version được xuất, wall time end_to_end 5,144 giây. Tuy nhiên môi trường
là Darwin arm64 (macOS, Python 3.14.8) và peak RSS dùng
`getrusage_process_lifetime` thay vì lấy mẫu cây tiến trình. Đây là
LOCAL_TRIAL, không phải Google Colab, không đủ 5.000 ID và không dùng để
so sánh hiệu năng giữa các range hoặc kết luận speedup. Kết quả kiểm định
chất lượng được phân tích ở [Chương 08](08_results_qa.md).

Code [benchmark.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/benchmark.py)
định nghĩa `end_to_end_wall_seconds` là process + export parts + merge,
**không gồm** validate/checksum. Trường `peak_rss_bytes` cũng chỉ thuộc
cửa sổ end_to_end đó. Mục 9.1 của Book dùng khoảng đo rộng hơn, có validation;
vì vậy không chép trực tiếp hai trường native này vào hàng benchmark mục 9.2.
Giữ cả số đo native theo stage và số đo ngoài CLI từ cùng lượt chạy trên Colab.

Phép đo mới cho 24120058 cần toàn bộ danh sách 5.000 ID, snapshot M1/overlay
đã chốt và thư mục đầu ra riêng. Những bài thiếu source từ M1 vẫn nằm trong
danh sách ID và phải được ghi rõ trong kết quả; không thay bằng dữ liệu giả,
không chỉ đo các bài đã parse thành công. Đo từ lúc CLI bắt đầu đọc nguồn đã
staging đến khi kết thúc export/validation/QA, ghi exit status và
benchmark JSON gốc. Tổng byte đầu ra được tính từ đúng ba tệp Parquet công
khai; trường output.total_bytes của benchmark native có thể bao gồm cả
hierarchy_internal. Chỉ khi đã kiểm tra phạm vi, môi trường, status và file
output mới cập nhật wall_seconds, rss_peak_bytes, output_bytes của 24120058
trong `book/data/benchmarks/m2_results.json`.

Xem [hướng dẫn tái lập benchmark Colab](../data/benchmarks/README.md).
