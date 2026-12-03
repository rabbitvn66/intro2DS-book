---
title: 9. Performance Evaluation
short_title: 09. Performance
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

# 9. Performance Evaluation

## 9.1. Phạm vi và định nghĩa phép đo

Hiệu năng parser được đọc từ `data/benchmarks/`, tách khỏi thời gian crawl M1
và thời gian train M3. Hai phép đo local có môi trường, workload và commit
riêng. Wall `end_to_end` tính xử lý, xuất phần và merge; validation/checksum
được ghi thành công đoạn riêng. Đỉnh RSS là trường peak của report; cách lấy
mẫu hoặc lấy đỉnh theo tiến trình phải được đọc cùng nguồn.

```{code-cell} python
:tags: [remove-input]
import hashlib
import json
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from IPython.display import display
pio.renderers.default="plotly_mimetype"
root=next(base/"data/benchmarks" for base in [Path.cwd(),*Path.cwd().parents]
          if (base/"data/benchmarks/m2_results.json").is_file())
data=json.loads((root/"m2_results.json").read_text(encoding="utf-8"))
provenance=json.loads((root/"provenance.json").read_text(encoding="utf-8"))
for name,digest in provenance["source_files_sha256"].items():
    assert hashlib.sha256((root/"sources"/name).read_bytes()).hexdigest()==digest
measured=[r for r in data["records"] if r["kind"].startswith("measured_")]
rows=[{"Range":r["member"],"Môi trường":r["environment"],"Commit":r["code_commit"][:7],
       "Paper thử":r["attempted"],"Wall (s)":r["wall_seconds"],"Giây/paper thử":r["mean_seconds_per_publication"],
       "Peak RSS (MiB)":r["peak_rss_bytes"]/2**20,"Output (MiB)":r["output_bytes"]/2**20} for r in measured]
display(pd.DataFrame(rows).style.hide(axis="index").format({k:"{:,.3f}" for k in ["Wall (s)","Giây/paper thử","Peak RSS (MiB)","Output (MiB)"]},escape="html"))
```

Windows là phép đo trên toàn range; macOS là pilot nhỏ. Không suy mức tăng
tốc giữa hai máy hoặc ngoại suy tuyến tính pilot thành kết quả 5.000 bài.
`publications_ok` của benchmark đếm publication kết thúc không lỗi, có thể
gồm `no_tex`; số này không thay strict `ok` hay usage của chương 8.

Output Windows lấy trường tổng byte report. Tổng macOS gồm thêm
`hierarchy_internal.parquet`; ba bảng cuối và byte tổng được ghi riêng trong
JSON, nên hai cột dung lượng không phải một đối chứng cùng cách tính.

## 9.2. Thời gian theo công đoạn

```{code-cell} python
:tags: [remove-input]
fig=go.Figure()
labels=[]
for position,record in enumerate(measured):
    label=record["member"]+" — "+record["environment"]+f' — {record["attempted"]:,} paper'
    labels.append(label)
    stages={k:v for k,v in record["stages"].items() if k not in ["end_to_end"]}
    fig.add_bar(x=list(stages),y=list(stages.values()),name=label,visible=position==0,
        hovertemplate="%{x}<br>%{y:.3f} s<extra>%{fullData.name}</extra>")
buttons=[dict(label=label,method="update",args=[{"visible":[i==j for i in range(len(measured))]},
         {"title":"Thời gian công đoạn — "+label}]) for j,label in enumerate(labels)]
fig.update_layout(template="plotly_white",title="Thời gian công đoạn — "+labels[0],yaxis_title="Giây",
    showlegend=False,updatemenus=[dict(buttons=buttons,x=1,xanchor="right",y=1.2)])
fig.show()
```

Không cộng `end_to_end` với các stage con. Chi phí validation/checksum được
hiển thị để đọc phạm vi, không tự đưa vào wall đã ghi của report.

## 9.3. Bản tóm tắt có ước tính

Drive `24120027` cung cấp `M2_benchmark.json` cho 5.000 publication. File có
thời gian processing ước tính và wall được báo, nhưng không nêu môi trường,
số paper thực đo hoặc protocol của wall. Bảng giữ nguyên các trường nguồn;
không xếp cùng nhóm phép đo local có provenance ở trên.

```{code-cell} python
:tags: [remove-input]
reported=[r for r in data["records"] if r["kind"]=="provided_summary_with_estimate"]
rows=[{"Range":r["member"],"Paper trong summary":r["attempted"],
       "Processing ước tính (s)":r["estimated_processing_seconds"],"Wall được báo (s)":r["wall_seconds"],
       "Peak RSS được báo (MiB)":r["peak_rss_bytes"]/2**20,"Môi trường":r["environment"]} for r in reported]
display(pd.DataFrame(rows).style.hide(axis="index").format({k:"{:,.3f}" for k in ["Processing ước tính (s)","Wall được báo (s)","Peak RSS được báo (MiB)"]},escape="html"))
```

## 9.4. Bằng chứng Colab và giới hạn kết luận

```{code-cell} python
:tags: [remove-input]
labels={"24120027":"Có summary/ước tính; không ghi môi trường",
        "24120058":"Có pilot macOS; chưa có benchmark Colab trong gói",
        "24120085":"Chưa thấy report benchmark riêng trong cây Drive đã kiểm tra"}
display(pd.DataFrame([{"Range":r["member"],"Bằng chứng M2":labels[r["member"]]}
    for r in provenance["availability"]]).style.hide(axis="index").format(escape="html"))
```

Các nguồn đã kiểm tra chưa cung cấp một bộ benchmark M2 Colab CPU có cùng
điều kiện đo cho các range. Gói M1 mang tên benchmark trong Drive `24120058`
ghi `NOT_MEASURED`; môi trường đóng gói không phải môi trường chạy. Nó không
thay thế các trích đoạn benchmark M1 streaming/discard ở [M1 chương 5](../m1/05_results.md).

Các phép đo local hỗ trợ mô tả chi phí của workload tương ứng; chưa có phép
đối chứng đủ điều kiện để kết luận parser nhanh hơn theo commit hoặc cấu
hình. Source ZIP/JSON, checksum và kết quả kiểm tra Drive được giữ trong
`data/benchmarks/provenance.json`; build chỉ đọc dữ liệu nội bộ Book.
