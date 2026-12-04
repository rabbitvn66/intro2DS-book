---
title: 6. Kiểm nghiệm và lựa chọn cấu hình hệ thống thu thập
short_title: 06. Kiểm nghiệm cấu hình
label: m1-06-evaluation
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 6. Kiểm nghiệm và lựa chọn cấu hình hệ thống thu thập

Việc lựa chọn được thực hiện theo hai bước: **chọn công cụ xác định phiên bản và tải nguồn**, sau đó **chọn cách tổ chức xử lý đồng thời** trên bộ công cụ đã chọn. Các tiêu chí là kết quả crawl, thời gian thực chạy toàn quy trình và RAM. Mục tiêu là hoàn thành cùng lượng công việc với thời gian thấp, bộ nhớ được kiểm soát và không đánh đổi tính hợp lệ của dữ liệu.

Việc tinh chỉnh tham số giữ cùng tập ID và điều kiện đo trong từng phép đối chiếu. Các bảng, tỷ lệ, độ lệch chuẩn và biểu đồ được tính khi dựng sách từ số liệu từng lần chạy trong `data/evaluation_benchmarks.json`.

```{code-cell} python
:tags: [remove-input]
import json
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots
pio.renderers.default = 'plotly_mimetype'
from IPython.display import display

for candidate in [Path.cwd(), *Path.cwd().parents]:
    data_file = candidate / "data" / "evaluation_benchmarks.json"
    if data_file.is_file():
        break
else:
    raise FileNotFoundError("Cần có book/data/evaluation_benchmarks.json")

benchmark = json.loads(data_file.read_text(encoding="utf-8"))
assert benchmark["schema_version"] == 1
phase_data = {p["key"]: p for p in benchmark["phases"]}
names = {"batch": "Batch lanes", "bounded": "Bounded pipeline", "parallel": "Parallel papers"}
colors = {"batch": "#CB8C2C", "bounded": "#168678", "parallel": "#6C79A8"}
order = ["batch", "bounded", "parallel"]
def summarize_phase(key):
    phase = phase_data[key]
    rows = []
    for variant in order:
        runs = [r for r in phase["runs"] if r["variant"] == variant]
        if not runs:
            continue
        assert len(runs) == phase["repeats_per_setting"]
        assert sorted(r["repeat"] for r in runs) == list(range(1, len(runs) + 1))
        wall = pd.Series([r["wall_seconds"] for r in runs], dtype=float)
        peak = pd.Series([r["rss_peak_bytes"] / 2**20 for r in runs], dtype=float)
        mean_rss = pd.Series([r["rss_mean_bytes"] / 2**20 for r in runs], dtype=float)
        denominator = sum(r["n_ids"] for r in runs)
        ok = sum(r["validated_ok"] for r in runs)
        rows.append(dict(variant=variant, n=len(runs), ids_per_run=phase["n_ids"],
                         wall_mean=wall.mean(), wall_sd=wall.std(ddof=1),
                         wall_per_id=wall.mean()/phase["n_ids"],
                         peak_mean=peak.mean(), peak_sd=peak.std(ddof=1),
                         rss_mean=mean_rss.mean(), ok=ok, denominator=denominator,
                         success_rate=ok/denominator,
                         http429=sum(r["observed_http_429_attempts"] for r in runs)))
    return pd.DataFrame(rows).set_index("variant")

def show_summary(stats):
    table = pd.DataFrame({
        "Cấu hình": [names[v] for v in stats.index],
        "Số lượt": stats["n"].to_numpy(),
        "Wall time (s), TB ± SD": [f"{r.wall_mean:.3f} ± {r.wall_sd:.3f}" for r in stats.itertuples()],
        "Wall / ID (s)": [f"{x:.3f}" for x in stats["wall_per_id"]],
        "RAM đỉnh (MiB), TB ± SD": [f"{r.peak_mean:.3f} ± {r.peak_sd:.3f}" for r in stats.itertuples()],
        "RAM TB/run (MiB)": [f"{x:.3f}" for x in stats["rss_mean"]],
        "Thành công": [f"{r.ok}/{r.denominator} ({r.success_rate:.2%})" for r in stats.itertuples()],
    })
    display(table.style.hide(axis="index"))

def plot_phase(stats, title):
    axes = [("wall_mean", "wall_sd", "Wall time (giây)"),
            ("peak_mean", "peak_sd", "RAM RSS đỉnh (MiB)")]
    fig = make_subplots(rows=1, cols=2, subplot_titles=[axis[2] for axis in axes])
    for column, (mean, sd, label) in enumerate(axes, 1):
        fig.add_bar(x=[names[v] for v in stats.index], y=stats[mean].to_list(),
                    error_y=dict(type="data", array=stats[sd].to_list()),
                    marker_color=[colors[v] for v in stats.index],
                    hovertemplate="%{x}<br>Trung bình %{y:.3f}<extra></extra>",
                    row=1, col=column)
        fig.update_yaxes(title_text=label, rangemode="tozero", row=1, col=column)
    fig.update_layout(template="plotly_white", title=title + " — trung bình và độ lệch chuẩn mẫu",
                      showlegend=False, height=440)
    fig.show()

def show_stages(key):
    phase = phase_data[key]
    stage_rows = []
    for variant in order:
        runs = [r for r in phase["runs"] if r["variant"] == variant]
        if not runs:
            continue
        values = {"Discovery": [r["discovery_seconds"] for r in runs]}
        values.update({stage.title(): [r["stages"][stage] for r in runs]
                       for stage in ("download", "extract", "references", "storage")})
        row = {"Cấu hình": names[variant]}
        for stage, measurements in values.items():
            row[stage + " (s)"] = f"{np.mean(measurements):.3f} ± {np.std(measurements, ddof=1):.3f}"
        stage_rows.append(row)
    display(pd.DataFrame(stage_rows).style.hide(axis="index"))
```

## 6.1. Chọn công cụ: thay xác định phiên bản và tải nguồn, giữ các công đoạn chung

Trước khi tối ưu xử lý đồng thời, nhóm so sánh ba cách lấy siêu dữ liệu và tải source. Khối chức năng chung từ **trích xuất → thu thập tài liệu tham khảo → lưu trữ và kiểm định** được giữ làm cơ sở đối chiếu. Ba phương án đều hướng tới cùng lược đồ đầu ra; khác nhau ở nguồn xác định phiên bản và cách đưa dữ liệu vào pipeline.

```{mermaid}
flowchart LR
    IDs["Cùng tập arXiv ID"] --> B["B: arXiv API"]
    IDs --> K["K: Kaggle bản chụp dữ liệu"]
    IDs --> D["D1: OAI-PMH"]
    B --> HTTP["HTTP /src/: nguồn các phiên bản"]
    K --> HTTP
    D --> HTTP
    HTTP --> Common["Trích xuất → Tài liệu tham khảo → Lưu trữ / Kiểm định"]
```

Đầu vào gồm cùng 40 ID theo cùng thứ tự; các lần chạy là cold, không resume. Delay arXiv là 3 giây, thời gian chờ 30 giây và tối đa 3 retry.

```{code-cell} python
:tags: [remove-input]
tools = pd.DataFrame(benchmark["tool_runs"])
tools["success_rate"] = tools["paper_ok"] / tools["n_ids"]
tools["wall_per_id"] = tools["wall_seconds"] / tools["n_ids"]
tools["rss_peak_mib"] = tools["rss_peak_bytes"].map(
    lambda value: value / 2**20 if pd.notna(value) else np.nan)
tool_table = tools[["variant", "discovery", "n_ids", "paper_ok", "paper_failed",
                    "success_rate", "wall_seconds", "wall_per_id"]].copy()
tool_table.columns = ["Công cụ", "Discovery", "ID đầu vào", "Thành công", "Thất bại",
                      "Tỷ lệ đạt", "Wall time (s)", "Wall / ID (s)"]
display(tool_table.style.hide(axis="index").format(
    {"Tỷ lệ đạt": "{:.1%}", "Wall time (s)": "{:.3f}",
     "Wall / ID (s)": "{:.3f}"}, na_rep="Chưa cung cấp"))

fig = make_subplots(rows=1, cols=2, subplot_titles=["Wall time (giây)", "Paper thành công (%)"])
for column, (key, factor, label) in enumerate([
    ("wall_seconds", 1, "Wall time (giây)"), ("success_rate", 100, "Paper thành công (%)")], 1):
    fig.add_bar(x=tools["variant"].to_list(), y=(tools[key] * factor).to_list(),
                marker_color=["#168678", "#CB8C2C", "#6C79A8"],
                hovertemplate="%{x}<br>%{y:.3f}<extra></extra>", row=1, col=column)
    fig.update_yaxes(title_text=label, rangemode="tozero", row=1, col=column)
fig.update_layout(template="plotly_white", title="Chọn công cụ — cùng 40 ID, số lượt chạy còn ít",
                  showlegend=False, height=430)
fig.show()

base_wall = tools.set_index("variant").loc["B", "wall_seconds"]
for variant in ("K", "D1"):
    wall = tools.set_index("variant").loc[variant, "wall_seconds"]
    print(f"{variant} lâu hơn B: {wall-base_wall:.3f} s, tương ứng {(wall/base_wall-1)*100:.2f}%.")
```

**Lựa chọn công cụ: arXiv API kết hợp HTTP Download.**

Trong phạm vi thực nghiệm trên cùng tập 40 ID, phương án B đạt 40/40 bài báo thành công và có Thời gian thực chạy thấp nhất trong ba phương án được khảo sát.

Hai phương án Kaggle Snapshot và OAI-PMH đều đạt 35/40 bài báo thành công. Nhật ký xử lý cho thấy một số bài báo thất bại do giới hạn truy cập Semantic Scholar.

Vì số lượt chạy của mỗi phương án còn ít, kết quả chưa đủ để khẳng định khác biệt quan sát được hoàn toàn xuất phát từ phương pháp Discovery.

Tuy nhiên, xét trên mức độ hoàn thành, thời gian thực hiện và khả năng tích hợp với quy trình, nhóm lựa chọn arXiv API kết hợp HTTP Download làm bộ công cụ chính.


## 6.2. Ba cách tổ chức xử lý đồng thời

Trên bộ công cụ arXiv API + HTTP, nhóm đối chiếu ba cách điều phối công việc. Các hàm trích xuất, tài liệu tham khảo và lưu trữ giữ mục tiêu xử lý chung; thứ tự và khả năng chồng lấp giữa các paper/stage phụ thuộc phương án. Tiêu chí chính là **thời gian thực chạy từ bắt đầu đến khi mọi ID kết thúc**.

| Phương án | Cách xử lý đã kiểm tra từ nguồn | Setting dùng trong các thử nghiệm quy mô nhỏ |
|---|---|---|
| **Batch lanes** | Xác định phiên bản theo batch. Với từng bài báo, tài liệu tham khảo chạy song song nhánh tải nguồn → trích xuất; chờ hai nhánh xong mới storage. Vòng bài báo không dùng pool nhiều paper. | xác định phiên bản lô size = 20. |
| **Bounded quy trình** | Một producer thực hiện xác định phiên bản và tải nguồn; hai Luồng trích xuất và một Luồng thu thập tài liệu tham khảo chồng lấp công việc giữa các paper. Chỉ lưu trữ khi hai nhánh hoàn tất; semaphore giới hạn bài báo đang xử lý. | Max inflight = **5**; trích xuất hàng đợi = 2, tài liệu tham khảo hàng đợi = 4, chuẩn bị trước remaining = 5; xác định phiên bản lô size = 20. Số Luồng trích xuất = **2**. |
| **Parallel papers** | Pool xử lý nhiều paper. Trong mỗi bài báo, trích xuất → tài liệu tham khảo → lưu trữ tuần tự sau tải nguồn; khóa dùng chung giới hạn truy cập arXiv và references. | `max_workers` = **2**; xác định phiên bản lô size mặc định = 1 trong bản chụp dữ liệu thực nghiệm. |

Các lượt thực nghiệm sử dụng **hai Luồng trích xuất**, max inflight = 5. Đây là cấu hình chạy của nhóm; số luồng xử lý Trích xuất độc lập với số luồng xử lý xử lý bài báo của phương án Parallel papers.

**Quy tắc đo:** cùng tập ID và thứ tự trong từng đợt; bộ nhớ đệm ứng dụng rỗng, output/run ID riêng; cùng pacing/retry và chế độ tài liệu tham khảo không API key. Các lần chạy chạy tuần tự, xáo thứ tự cấu hình theo vòng; không loại lần chạy chậm hoặc bài báo lỗi. RAM là RSS của cây tiến trình do ResourceMonitor đo; mỗi thanh RAM là trung bình đỉnh của các lần chạy, không phải một đỉnh toàn bộ các lần chạy.

Các bảng dùng trung bình và **độ lệch chuẩn mẫu (SD)** qua các lần chạy, không phải sai số chuẩn. Thành công trong thử nghiệm quy mô nhỏ là kiểm định đạt; khác tiêu chí hoàn tất metadata/source ở mục 5.1. Với n ID/run và k lần lặp, mẫu số tỷ lệ là n × k lượt bài báo, không phải số bài báo duy nhất.

## 6.3. Đối chiếu trên tập 40 ID

Mỗi cấu hình chạy **5 lần**, tổng 15 run. Đây là tập 40 ID của đợt thử nghiệm quy mô nhỏ xử lý đồng thời, khác tập đối chiếu B/K/D1 trước đó; nhóm không dùng hai tập để suy ra trực tiếp mức tăng tốc từ baseline sang đa luồng.

```{code-cell} python
:tags: [remove-input]
s40 = summarize_phase("pilot40")
show_summary(s40)
plot_phase(s40, "Pilot 40 ID — 5 run/cấu hình")
gap40 = s40.loc["batch", "wall_mean"] - s40.loc["bounded", "wall_mean"]
print(f"Bounded thấp hơn Batch trung bình {gap40:.3f} s ({100*gap40/s40.loc['batch','wall_mean']:.2f}%).")
```

Cả ba phương án đều đạt 38/40 bài báo trong từng run. Hai ID `2507.15396` và `2507.16398` thất bại tại tài liệu tham khảo với `NOT_FOUND`, nên tỷ lệ của mỗi cấu hình là 190/200 lượt paper. Bounded có thời gian thực chạy trung bình thấp nhất, nhưng chênh lệch với Batch chỉ khoảng một giây và nhỏ so với độ biến thiên quan sát được. RAM của hai phương án cũng gần nhau; Batch có SD wall nhỏ hơn trong đợt này.

Trong thử nghiệm quy mô nhỏ 40 ID này, Parallel papers có thời gian thực chạy cao hơn dù cùng số bài báo đạt validation. Phép đối chiếu Batch và Bounded trên 100 ID được báo riêng theo tập ID và số lượt lặp, không suy ra kết quả của nó từ thử nghiệm quy mô nhỏ 40 ID.

## 6.4. Thử nghiệm quy mô nhỏ 100 ID với ba lượt lặp

Batch và Bounded mỗi cấu hình chạy **3 lần** trên cùng 100 ID. Tập 100 ID khác tập thử nghiệm quy mô nhỏ 40 ID; mọi so sánh hiệu năng được thực hiện giữa các cấu hình trong cùng đợt.

```{code-cell} python
:tags: [remove-input]
s100a = summarize_phase("pilot100_first")
show_summary(s100a)
plot_phase(s100a, "Pilot 100 ID, đợt 1 — 3 run/cấu hình")
first_runs = pd.DataFrame([{
    "Vòng": r["repeat"], "Cấu hình": names[r["variant"]],
    "Wall time (s)": r["wall_seconds"], "Validation đạt": f"{r['validated_ok']}/{r['n_ids']}",
    "Attempt HTTP 429 được ghi nhận": r["observed_http_429_attempts"],
    "Attempt NETWORK_ERROR được ghi nhận": sum(e["count"] for e in r["observed_request_errors"] if e["error_code"] == "NETWORK_ERROR"),
} for r in phase_data["pilot100_first"]["runs"]])
display(first_runs.style.hide(axis="index").format({"Wall time (s)":"{:.3f}"}))
```

Ở đợt này, Batch có trung bình thời gian thực chạy thấp hơn. Tuy nhiên, Bounded vòng 1 kéo dài 1.786,047 giây, chỉ đạt 89/100 và ghi nhận 37 lần thử HTTP 429 cùng 70 lần thử NETWORK_ERROR ở download. Hai lần chạy Bounded sau đạt 100/100, với thời gian thực chạy quanh 512–525 giây. Batch vòng 1 cũng có lỗi tải và đạt 97/100; hai vòng sau đạt 100/100.

Các quan sát này phù hợp với giả thuyết thời gian chờ/retry dịch vụ bên ngoài góp phần làm tăng biến thiên. Chúng **không tách được chính xác phần ảnh hưởng của mạng khỏi cách điều phối**. Bounded vòng 1 được giữ trong trung bình và SD, không bị loại để cải thiện kết quả. Ba lượt có độ biến thiên lớn chưa đủ để kết luận một phương án nhanh hơn ổn định.

Tổng thời gian thao tác từng công đoạn dưới đây được tính lại từ từng run. Xác định phiên bản gồm cả lô và thao tác từng bài báo; các công đoạn chồng lấp, nên không cộng chúng để suy ra wall time.

```{code-cell} python
:tags: [remove-input]
show_stages("pilot100_first")
```

## 6.5. Thử nghiệm quy mô nhỏ 100 ID với năm lượt lặp

Giữ nguyên setting và cùng tập 100 ID của đợt 1, nhóm chạy **5 lần mới cho mỗi cấu hình**, tổng 10 run. Đợt này được báo cáo độc lập, không gộp thành tám lần chạy với đợt trước; mọi lượt lỗi/chậm vẫn được tính.

```{code-cell} python
:tags: [remove-input]
s100b = summarize_phase("pilot100_repeat")
show_summary(s100b)
plot_phase(s100b, "Pilot 100 ID, đợt 2 — 5 run/cấu hình")

paired = pd.DataFrame(phase_data["pilot100_repeat"]["runs"]).pivot(
    index="repeat", columns="variant", values="wall_seconds").sort_index()
paired["Bounded giảm wall (%)"] = (1 - paired["bounded"] / paired["batch"]) * 100
display(paired.rename(columns={"batch":"Batch (s)","bounded":"Bounded (s)"})
        .rename_axis("Vòng").style.format("{:.3f}"))
gain = 100*(1-s100b.loc["bounded","wall_mean"]/s100b.loc["batch","wall_mean"])
seconds_saved = s100b.loc["batch","wall_mean"]-s100b.loc["bounded","wall_mean"]
win_count = int((paired["bounded"] < paired["batch"]).sum())
ram_gap = s100b.loc["batch","peak_mean"]-s100b.loc["bounded","peak_mean"]
print(f"Bounded giảm thời gian thực chạy trung bình: {seconds_saved:.3f} s, tương ứng {gain:.2f}%.")
print(f"Bounded có wall thấp hơn trong {win_count}/{len(paired)} vòng quan sát.")
print(f"Chênh lệch RAM đỉnh trung bình (Batch - Bounded): {ram_gap:.3f} MiB.")
```

Bounded có thời gian thực chạy trung bình thấp hơn và SD nhỏ hơn Batch trong đợt kiểm chứng này. Nó đạt 500/500 lượt bài báo; Batch đạt 499/500. Lỗi duy nhất làm Batch thất bại ở vòng 5 là lỗi truy cập tệp khi cập nhật bản ghi trạng thái trong trích xuất của `2507.01720v4`; không có bằng chứng để quy lỗi đó cho thiết kế Batch.

RAM đỉnh trung bình của Bounded thấp hơn nhẹ, nhưng chênh lệch chỉ khoảng vài phần mười MiB và nằm trong vùng biến thiên của các run. RAM trung bình theo lần chạy lại cao hơn Batch rất nhẹ; vì vậy **không kết luận Bounded tiết kiệm RAM đáng kể**. Lợi thế quan sát rõ hơn ở thời gian thực chạy và mức hoàn thành trong đợt cuối.

```{code-cell} python
:tags: [remove-input]
show_stages("pilot100_repeat")
```

Xác định phiên bản + tải nguồn gần tương đương giữa hai phương án ở đợt cuối, trong khi thời gian thực chạy toàn quy trình của Bounded thấp hơn. Kết quả này cho thấy chỉ đánh giá xác định phiên bản và tải nguồn sẽ bỏ qua ảnh hưởng của chồng lấp trích xuất, tài liệu tham khảo và storage. Tuy nhiên, số HTTP 429 cũng khác nhau; chưa đủ dữ liệu để quy toàn bộ mức giảm thời gian thực chạy cho cơ chế pipeline.

## 6.6. Quyết định cấu hình

| Bước lựa chọn | Phương án chọn | Căn cứ và giới hạn |
|---|---|---|
| Công cụ xác định phiên bản và tải nguồn | **arXiv API + HTTP** | Thời gian thực chạy thấp nhất và 40/40 bài báo thành công trong phép đối chiếu công cụ. Chưa có RAM B/K/D1; số lượt chạy công cụ còn ít. |
| Cách tổ chức xử lý | **Bounded quy trình** | Thử nghiệm quy mô nhỏ 40 ID gần ngang Batch; đợt 100 ID đầu biến thiên lớn; đợt 100 ID lặp 5 lần cho thời gian thực chạy thấp hơn, RAM tương đương và 500/500 lượt bài báo đạt. |
| Phạm vi số đo Bounded | **Max inflight = 5, hai Luồng trích xuất** | Cấu hình chạy của các thử nghiệm quy mô nhỏ; giới hạn số bài báo đồng thời và chồng lấp trích xuất với các công đoạn khác. |

Cấu hình `A_PIPELINE` sử dụng trong thực nghiệm:

```yaml
config_name: A_PIPELINE
discovery_batch_size: 20
pipeline_max_inflight: 5
pipeline_extract_workers: 2
pipeline_extract_queue: 2
pipeline_references_queue: 4
pipeline_prefetch_remaining: 5
```

Nhóm dùng Bounded Pipeline để cho phép chồng lấp công việc và giới hạn số bài báo đang xử lý. Trong các lần chạy được trình bày, lợi thế thời gian thực chạy phụ thuộc tập thử và điều kiện dịch vụ; đây là căn cứ lựa chọn trong phạm vi các lần chạy đó, không phải chứng minh cấu hình này tối ưu.

Xác định phiên bản và Tải nguồn chịu ảnh hưởng đáng kể từ độ trễ mạng và giới hạn truy cập arXiv. Trong khi đó, Trích xuất chủ yếu thực hiện xử lý dữ liệu cục bộ và Tài liệu tham khảo truy cập một dịch vụ độc lập.

Các nhánh cho phép Trích xuất và Tài liệu tham khảo chạy khi producer xử lý công việc khác, trong khi truy cập từng dịch vụ vẫn chịu pacing. Mức giảm thời gian thực chạy do riêng sự chồng lấp cần phép đối chứng giữ các điều kiện còn lại tương đương; các số đo hiện có chưa tách được ảnh hưởng đó khỏi mạng và retry.

Cơ chế semaphore và bounded hàng đợi giúp kiểm soát số lượng bài báo đang xử lý, hạn chế tích lũy công việc khi một công đoạn có tốc độ xử lý thấp hơn.

Tuy nhiên, kết quả không chứng minh rằng cấu hình này tối ưu đối với mọi workload. Hiệu năng còn phụ thuộc vào số phiên bản của từng bài báo, kích thước tệp nén, tốc độ xử lý tài nguyên và trạng thái dịch vụ bên ngoài.

Các kết luận về hiệu năng được giới hạn trong phạm vi môi trường, dữ liệu, cấu hình và chính sách xử lý của những lượt thực nghiệm đã ghi nhận.

SD mô tả biến thiên quan sát được, không phải kiểm định khác biệt có ý nghĩa thống kê. Thử lại, giới hạn tần suất và trạng thái dịch vụ bên ngoài vẫn ảnh hưởng kết quả; cấu hình điều phối và policy preserve/convert cần được xác nhận từ `run.json` của từng bản chụp dữ liệu, không suy từ tên range.
