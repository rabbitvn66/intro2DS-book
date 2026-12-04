---
title: 5. Kết quả thu thập dữ liệu
short_title: 05. Kết quả
label: m1-05-results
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

# 5. Kết quả thu thập dữ liệu

Thống kê được tính khi build từ JSON/CSV của từng range trong `data/corpus_results/`.
Kết quả bao phủ bốn tập 5.000 ID; các tổng được tính từ cùng phạm vi dữ liệu của từng tập.

```{code-cell} python
:tags: [remove-input]
import sys
import json
from pathlib import Path
for base in [Path.cwd(), *Path.cwd().parents]:
    if (base / "corpus_results.py").is_file():
        sys.path.insert(0, str(base)); break
import corpus_results as cr
import pandas as pd
import plotly.graph_objects as go
from IPython.display import display
ranges, pending = cr.load_ranges()
print("Range có số liệu: " + ", ".join(r["member"] for r in ranges))
if pending:
    print("Range chưa có nguồn thống kê, không đưa vào tổng: " + ", ".join(pending))
```

## 5.1. Số bài và tỷ lệ hoàn tất thu thập nguồn

Một bài hoàn tất nguồn khi metadata `ok`, danh sách version khai báo và quan sát
khớp nhau, không hở version, và mọi version đều tải `ok`, extraction `ok` hoặc
`empty`. `partial`, `pending`, `failed` và nguồn thiếu không được tính hoàn tất
đầy đủ. `empty` vẫn là bản ghi hợp lệ khi không có TeX. References được đo riêng.
Mẫu số là toàn bộ ID được giao của range, bao gồm ID chưa có dữ liệu.

```{code-cell} python
:tags: [remove-input]
rows = [{"Range": r["member"], "ID được giao": r["m1"]["assigned"],
         "Có bản ghi corpus": r["m1"]["observed"], "Hoàn tất nguồn": r["m1"]["complete"],
         "Tỷ lệ hoàn tất": r["m1"]["complete"] / r["m1"]["assigned"]} for r in ranges]
total = {k: sum(x[k] for x in rows) for k in ("ID được giao", "Có bản ghi corpus", "Hoàn tất nguồn")}
rows.append({"Range": "Tổng có dữ liệu", **total,
             "Tỷ lệ hoàn tất": total["Hoàn tất nguồn"] / total["ID được giao"]})
display(cr.table(rows, percent=["Tỷ lệ hoàn tất"]))
cr.stacked(ranges, "m1", "Trạng thái extraction M1 theo version").show()
```

### Nguyên nhân chưa hoàn tất

Toàn bộ 20.000 ID được giao đều nằm trong mẫu số thống kê. Các bài thu thập
thất bại đã được xác nhận được tính vào nhóm chưa hoàn tất, cùng các bài lỗi
download hoặc extraction. Mỗi bài chỉ thuộc một nhóm nguyên nhân chính;
các version và dung lượng chỉ được đếm khi có dữ liệu thực tế.

```{code-cell} python
:tags: [remove-input]
incomplete_rows = []
for r in ranges:
    m = r["m1"]; reasons = m["incomplete_by_reason"]
    shown = ["download_failed", "extract_failed", "extract_partial", "collection_failed"]
    incomplete_rows.append({"Range": r["member"], "ID đã xét": m["assigned"],
        "Chưa hoàn tất đã xác nhận": m["assigned"] - m["complete"],
        "Download lỗi": reasons.get("download_failed", 0),
        "Extraction lỗi": reasons.get("extract_failed", 0),
        "Extraction partial": reasons.get("extract_partial", 0),
        "Thu thập lỗi khác": reasons.get("collection_failed", 0),
        "Metadata/coverage/trạng thái khác": sum(v for k,v in reasons.items() if k not in shown)})
incomplete_rows.append({"Range": "Tổng", **{
    key: sum(row[key] for row in incomplete_rows) for key in incomplete_rows[0] if key != "Range"}})
display(cr.table(incomplete_rows))
failure_rows = [{"Range": r["member"], "Công đoạn": f["stage"], "Mã lỗi": f["error_code"],
                 "Version lỗi": f["versions"], "Bài bị ảnh hưởng": f["publications"]}
                for r in ranges for f in r["m1"]["failure_counts"] + r["m1"].get("collection_failure_counts", [])]
display(cr.table(failure_rows))
```

`NOT_FOUND` ở download ghi nhận nguồn không tìm thấy. `UNSUPPORTED_FORMAT`
ở extraction biểu thị nội dung không được hỗ trợ. Các ca trong bảng định dạng
dưới đây có lớp nén gzip nhưng payload là **HTML**, không cung cấp source TeX.

```{code-cell} python
:tags: [remove-input]
formats = pd.read_csv(cr.DATA / "unsupported_formats.csv", dtype={"member": str, "arxiv_id": str})
display(formats[["member", "arxiv_id", "versions", "outer_format", "inner_format"]]
    .rename(columns={"member": "Range", "arxiv_id": "Publication", "versions": "Version",
                     "outer_format": "Lớp nén", "inner_format": "Nội dung sau giải nén"})
    .style.hide(axis="index"))
```

Extraction `pending` sau download `failed` là bước trích xuất bị chặn bởi tải
lỗi. Một bài có thể có nhiều version lỗi, nên số version và số bài bị ảnh hưởng
được thống kê riêng. Validation publication với extraction `partial` ghi lỗi
nguồn chưa hoàn chỉnh; số bài hoàn tất không được suy từ riêng trạng thái validator.

## 5.2. Phân bố số phiên bản

Mỗi publication được tính một lần theo danh sách version trong metadata.
Nhóm 0 biểu diễn chưa có danh sách version, không phải bài không có revision.
Biểu đồ cho phép bật/tắt từng range và xem số lượng qua hover.

```{code-cell} python
:tags: [remove-input]
fig = go.Figure()
for r in ranges:
    histogram = r["m1"]["version_histogram"]
    keys = sorted(histogram, key=int)
    fig.add_bar(x=[int(k) for k in keys], y=[histogram[k] for k in keys], name=r["member"],
                hovertemplate="%{x} version: %{y:,} bài<extra>%{fullData.name}</extra>")
fig.update_layout(barmode="group", template="plotly_white", xaxis_title="Số version khai báo",
                  yaxis_title="Số publication", title="Phân bố version theo range")
fig.show()
```

## 5.3. Kích thước trung bình trước và sau lọc

So sánh theo **cùng tập publication đủ số đo ở mọi version**: trước lọc là byte
nguồn giải nén gốc được audit quét đủ; sau lọc là corpus `m1_source/`.
Không dùng `source/` dẫn xuất của M2 hoặc `original_assets/` thay cho corpus M1.
Chênh lệch gồm ảnh và các tài nguyên khác, không được diễn giải toàn bộ là byte ảnh.
Bài thiếu số đo bị loại khỏi cả hai vế và được đếm riêng.

```{code-cell} python
:tags: [remove-input]
size_rows = []
for r in ranges:
    s = r["m1"]["sizes"]; n = s["papers_measured"]
    size_rows.append({"Range": r["member"], "Bài đủ số đo": n,
        "Bài thiếu số đo": s["papers_unmeasured"],
        "Trước lọc (byte/bài)": s["before_bytes"] / n if n else None,
        "Corpus M1 (byte/bài)": s["after_m1_bytes"] / n if n else None,
        "Giảm byte": 1 - s["after_m1_bytes"] / s["before_bytes"] if s["before_bytes"] else None})
pooled = {key: sum(r["m1"]["sizes"][key] for r in ranges)
          for key in ("papers_measured", "papers_unmeasured", "before_bytes", "after_m1_bytes")}
n = pooled["papers_measured"]
size_rows.append({"Range": "Tổng có dữ liệu", "Bài đủ số đo": n,
    "Bài thiếu số đo": pooled["papers_unmeasured"],
    "Trước lọc (byte/bài)": pooled["before_bytes"] / n if n else None,
    "Corpus M1 (byte/bài)": pooled["after_m1_bytes"] / n if n else None,
    "Giảm byte": 1 - pooled["after_m1_bytes"] / pooled["before_bytes"] if pooled["before_bytes"] else None})
display(cr.table(size_rows, percent=["Giảm byte"], decimals=["Trước lọc (byte/bài)", "Corpus M1 (byte/bài)"]))
fig = go.Figure()
for c in ["Trước lọc (byte/bài)", "Corpus M1 (byte/bài)"]:
    fig.add_bar(x=[x["Range"] for x in size_rows[:-1]], y=[x[c] for x in size_rows[:-1]], name=c,
                hovertemplate="Range %{x}<br>%{y:,.2f} byte/bài<extra>%{fullData.name}</extra>")
fig.update_layout(barmode="group", template="plotly_white", xaxis_type="category",
                  yaxis_title="Byte/bài đủ số đo", title="Kích thước trung bình trên tập đo ghép cặp")
fig.show()
```

## 5.4. Metadata references

References trung bình là tổng reference lưu cục bộ chia số ID được giao, gồm cả
bài thu thập lỗi hoặc không có reference. Tỷ lệ hoàn tất truy vấn là
`(ok + empty) / ID được giao`; không diễn giải là độ chính xác hoặc độ đầy đủ
của metadata. Số reference có arXiv ID là phần đủ điều kiện định danh cho bảng
references cuối, khác tổng reference lưu nội bộ.

```{code-cell} python
:tags: [remove-input]
ref_rows = []
for r in ranges:
    m = r["m1"]; status = m["references_status"]
    ref_rows.append({"Range": r["member"], "Tổng references": m["references_total"],
        "References/bài": m["references_total"] / m["assigned"],
        "Có arXiv ID": m["references_with_arxiv"],
        "Truy vấn ok": status.get("ok", 0), "Truy vấn empty": status.get("empty", 0),
        "Tỷ lệ hoàn tất truy vấn": (status.get("ok", 0) + status.get("empty", 0)) / m["assigned"]})
ref_total = sum(r["m1"]["references_total"] for r in ranges)
assigned_total = sum(r["m1"]["assigned"] for r in ranges)
ref_rows.append({"Range": "Tổng có dữ liệu", "Tổng references": ref_total,
    "References/bài": ref_total / assigned_total,
    "Có arXiv ID": sum(x["Có arXiv ID"] for x in ref_rows),
    "Truy vấn ok": sum(x["Truy vấn ok"] for x in ref_rows),
    "Truy vấn empty": sum(x["Truy vấn empty"] for x in ref_rows),
    "Tỷ lệ hoàn tất truy vấn": sum(x["Truy vấn ok"]+x["Truy vấn empty"] for x in ref_rows) / assigned_total})
display(cr.table(ref_rows, percent=["Tỷ lệ hoàn tất truy vấn"], decimals=["References/bài"]))
```

## 5.5. Thời gian và RAM trên Colab

Benchmark dùng Google Colab CPU trên bốn tập 5.000 ID. Wall time tính từ lúc
bắt đầu discovery đến khi các ID kết thúc download, extraction, references,
storage và validation; RAM là RSS cực đại trong cùng khoảng đo. Các range
được đối chiếu với cùng phạm vi công đoạn và chính sách cache. Ô chưa có phép
đo được giữ trống trong bảng và biểu đồ.

```{code-cell} python
:tags: [remove-input]
import colab_benchmarks as cb
import plotly.io as pio
pio.renderers.default = "plotly_mimetype"
runs = cb.load_runs("m1")
display(cb.table(runs, "m1"))
for figure in cb.figures(runs):
    figure.show()
```

### 5.5.1. Trạng thái phép đo của 24120058

Phạm vi riêng của thành viên là 5.000 ID, từ 2507.01659 đến 2507.06658.
Kết quả thu thập và các ID chưa có đầu ra đã được trình bày ở các mục trên;
độ bao phủ corpus không phải phép đo thời gian hay RAM.

Tại thời điểm đối chiếu artifact, gói [M1 benchmark 24120058](https://drive.google.com/file/d/14ksrMd_cL0z6etf7PzWmhCio-f8duXEN/view)
của commit `222d1a4` ghi trạng thái **NOT_MEASURED**.
Đây là gói chuẩn bị cho phép so sánh cấu hình chung 1.000 ID của bốn thành viên
(250 ID/range, seed 42; pilot 40 ID), không phải lượt đo riêng toàn 5.000 ID.

```{code-cell} python
:tags: [remove-input]
import json
import pandas as pd
evidence_058 = json.loads((cb.DATA / "benchmarks" / "24120058_evidence.json").read_text(encoding="utf-8"))
cohort = evidence_058["m1_new_code_handoff"]["official_shared_cohort"]
availability = pd.DataFrame([
    {"Tập": "Benchmark chung", "ID có đầu vào local": cohort["benchmark_available_local"], "ID yêu cầu": cohort["benchmark_count"]},
    {"Tập": "Pilot chung", "ID có đầu vào local": cohort["pilot_available_local"], "ID yêu cầu": cohort["pilot_count"]},
])
availability["Độ bao phủ (%)"] = 100 * availability["ID có đầu vào local"] / availability["ID yêu cầu"]
display(availability.style.hide(axis="index").format({"Độ bao phủ (%)":"{:.2f}"}))
```

Chỉ có 247/1.000 ID và 10/40 ID tương ứng trong đầu vào local được ghi nhận.
Gói không có phép chạy crawler mới, không có raw metrics và thiếu manifest
chuẩn bị đầy đủ cho benchmark chung. Handoff cũng nêu run.json lịch sử chỉ
chứa một ID, warm/resumed, không có commit; không thể ghép thời gian từ đó
với số publication của các lần thu thập khác để tính throughput 5.000 bài.

Vì vậy, hàng 24120058 trong bảng Colab phía trên vẫn giữ null cho wall time và
RSS. Đây là thiếu bằng chứng đo đúng phạm vi, không phải thời gian bằng 0.
Số liệu thí nghiệm chọn cấu hình trên pilot được dẫn tại
[Chương 06 — Kiểm nghiệm và lựa chọn cấu hình crawler](06_evaluation.md).

### 5.5.2. Quy trình bổ sung phép đo toàn range trên Colab CPU

Dùng danh sách ID thành viên từ repo code và cấu hình thống nhất với các
range còn lại. Nếu dùng cấu hình đã chọn ở Chương 06, lấy thông số
A_PIPELINE từ cấu hình đã kiểm nghiệm, kết hợp policy preserve nguồn đã chốt
và giữ pacing/retry như repo. Ghi commit, hash danh sách ID, cấu hình và
cache mode vào artifact; không trộn một lượt cold với các lần resume.

- Chuẩn bị Colab CPU, cài dependencies và staging đầu vào trước khoảng đo.
- Chạy crawler với run ID/output mới và toàn bộ 5.000 ID, giữ các ID lỗi trong mẫu số.
- Lưu run.json, metrics_events.jsonl, bản tóm tắt resource, status các ID và
  log kết thúc. Ghi nhận Colab runtime/CPU/RAM, cấu hình và mốc bắt đầu/kết thúc.
- Dùng wall time và peak process-tree RSS thuộc cùng khoảng đo. Nếu runtime
  bị ngắt, giữ từng phiên với trạng thái incomplete/resumed; không trình bày
  tổng cộng các phiên như một cold run liên tục.

Hướng dẫn lệnh và cách cập nhật JSON: [Benchmark Colab](../data/benchmarks/README.md).
Tham chiếu implementation: [M1 main](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/main.py),
[ResourceMonitor](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/metrics.py),
[benchmark chung](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/docs/benchmark.md).
