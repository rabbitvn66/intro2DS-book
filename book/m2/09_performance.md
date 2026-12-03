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
và thời gian train M3. Các phép đo local có môi trường, workload và commit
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
rows=[{"Range":r["member"],"Lượt":r.get("label","—"),"Môi trường":r["environment"],"Commit":r["code_commit"][:7],
       "Paper thử":r["attempted"],"Wall (s)":r["wall_seconds"],"Giây/paper thử":r["mean_seconds_per_publication"],
       "Peak RSS (MiB)":r["peak_rss_bytes"]/2**20,"Output (MiB)":r["output_bytes"]/2**20} for r in measured]
display(pd.DataFrame(rows).style.hide(axis="index").format({"Paper thử":"{:,}",**{k:"{:,.3f}" for k in ["Wall (s)","Giây/paper thử","Peak RSS (MiB)","Output (MiB)"]}},escape="html"))
```

Windows là phép đo trên toàn range; macOS là pilot nhỏ; range `24120085` được
xử lý thành năm lượt chạy tuần tự trên WSL2, mỗi lượt là một dòng riêng. Không
suy mức tăng tốc giữa các máy hoặc ngoại suy tuyến tính pilot thành kết quả
5.000 bài.
`publications_ok` của benchmark đếm publication kết thúc không lỗi, có thể
gồm `no_tex`; số này không thay strict `ok` hay usage của chương 8.

Output Windows lấy trường tổng byte report. Tổng macOS gồm thêm
`hierarchy_internal.parquet`; ba bảng cuối và byte tổng được ghi riêng trong
JSON, nên hai cột dung lượng không phải một đối chứng cùng cách tính. Với
`24120085`, cột output là tổng byte của bốn file (gồm `hierarchy_internal.parquet`)
trong thư mục kết quả của lượt đó; ba bảng cuối được ghi riêng trong JSON.

**Năm lượt của `24120085`.** Range 5.000 ID được chạy thành năm lượt, theo thứ tự
gộp của bản Parquet cuối: `selected_r1`, `autoreserve_r1`, `manual15_r2`,
`rest_r1`, `rest_d1_r1`. Mỗi lượt có danh sách ID, workload và report riêng nên
được giữ thành một dòng, không gộp thành một phép đo toàn range. Môi trường lấy
từ chính report: Linux trên WSL2, 16 CPU, khoảng 9,7 GiB RAM, Python 3.12.16,
`pyarrow` 26.0.1 và cùng commit `7b378f4`, cũ hơn commit `222d1a4` của M3 71
commit. Trong thư mục `m2/`, hai commit chỉ khác nhau ở mức nghiêm trọng của hai
kiểm tra validator (cảnh báo ở `7b378f4`, lỗi ở `222d1a4`; xem mục 6.6 của
[](#m2-06-element-dedup)). Giây/paper của các lượt không so sánh trực
tiếp với nhau vì mỗi lượt xử lý một tập bài khác nhau. Lượt `manual15_r1` (mã cũ,
bị `manual15_r2` thay thế trong bản gộp) không được đưa vào.

Bảy publication được xử lý ở cả `selected_r1` và `manual15_r2`; bản gộp giữ chúng
từ `manual15_r2`. Vì vậy tổng số paper thử của năm lượt là 5.007 cho 5.000 ID
được giao. Bảng sau cộng các lượt **chạy tuần tự** từ các record ở trên; đây không
phải một lần chạy duy nhất. Thời gian bắt đầu của các lượt không chồng nhau (kiểm
tra bằng `started_at_utc` cộng thời gian `end_to_end`, `validate` và `checksum`
của lượt trước). Peak RSS là đỉnh của một lượt, không cộng giữa các tiến trình.

```{code-cell} python
:tags: [remove-input]
from datetime import datetime, timedelta
runs085=sorted([r for r in measured if r["member"]=="24120085"],key=lambda r:r["started_at_utc"])
for earlier,later in zip(runs085,runs085[1:]):
    finished=datetime.fromisoformat(earlier["started_at_utc"])+timedelta(
        seconds=sum(earlier["stages"][k] for k in ("end_to_end","validate","checksum")))
    assert finished<=datetime.fromisoformat(later["started_at_utc"]),(earlier["label"],later["label"])
passes=provenance["local_passes_24120085"]
assigned,overlap=passes["ids_assigned"],passes["overlapping_publications"]
attempted=sum(r["attempted"] for r in runs085)
assert attempted-overlap==assigned
failed=sum(r["publications_failed"] for r in runs085)
wall=sum(r["wall_seconds"] for r in runs085)
display(pd.DataFrame([{"Số lượt":len(runs085),"Tổng wall end_to_end (s)":wall,"Tổng wall (phút)":wall/60,
    "Paper thử (cộng các lượt)":attempted,"Trong đó đếm hai lần":overlap,"ID được giao":assigned,
    "Paper lỗi":failed,"Lỗi / ID được giao":f"{failed/assigned:.2%}",
    "Peak RSS lớn nhất của một lượt (MiB)":max(r["peak_rss_bytes"] for r in runs085)/2**20}])
    .style.hide(axis="index").format({"Paper thử (cộng các lượt)":"{:,}","Trong đó đếm hai lần":"{:,}",
    "ID được giao":"{:,}","Tổng wall end_to_end (s)":"{:,.1f}","Tổng wall (phút)":"{:,.1f}",
    "Peak RSS lớn nhất của một lượt (MiB)":"{:,.1f}"},escape="html"))
```

**Lỗi.** Hai lượt `rest_r1` (65 bài) và `rest_d1_r1` (20 bài) có tổng 85
publication lỗi; ba lượt còn lại không có lỗi. Các thông điệp lỗi trong report đều
là `RuntimeError: all recorded versions failed or were skipped`: CLI ném lỗi này
khi mọi version đã ghi nhận của bài đều `failed` hoặc `skipped`
([`cli.py`](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/cli.py#L177-L179)).
Report chỉ lưu tối đa 50 mẫu lỗi đầu tiên, nên `rest_r1` liệt kê 50 trên 65 bài:
70 trên 85 thông điệp được thấy trực tiếp, 15 bài còn lại không có thông điệp trong
report. Số 85 khớp với 85 publication toàn version `failed`/`skipped` ở mục 8.2 của
[](#m2-08-results-qa), nên cùng nguyên nhân là hợp lý, nhưng đó là suy ra từ số
khớp chứ không phải thông điệp quan sát được. Bài lỗi vẫn nằm trong mẫu số "paper
thử" và không có dòng trong ba bảng. Validator của cả năm lượt không báo lỗi.
Log chạy cục bộ (không đưa vào Book) ghi mã thoát 1 ở hai lượt có bài lỗi; mã này
đến từ các bài lỗi, không từ validation.

## 9.2. Thời gian theo công đoạn

```{code-cell} python
:tags: [remove-input]
fig=go.Figure()
labels=[]
for position,record in enumerate(measured):
    label=record["member"]+(" ["+record["label"]+"]" if "label" in record else "")+" — "+record["environment"]+f' — {record["attempted"]:,} paper'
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
        "24120085":"Có 5 lượt đo local WSL2 phủ cả range; chưa có benchmark Colab CPU cùng điều kiện"}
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
`data/benchmarks/provenance.json`; build chỉ đọc dữ liệu nội bộ Book. Report của
`24120085` là JSON do CLI sinh trong các thư mục chạy cục bộ, được sao nguyên văn
vào `data/benchmarks/sources/`; script `code-repo-tools/export_m2_benchmark_085.py`
chuẩn hóa chúng và ghi checksum vào file này.
