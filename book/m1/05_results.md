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

Các thống kê được tổng hợp từ dữ liệu JSON và CSV của bốn thành viên. Phạm vi đánh giá gồm 20.000 ID được giao, chia thành bốn tập như sau:

| MSSV | ID bắt đầu | ID kết thúc | Số ID |
|:---|:---|:---|---:|
| 24120027 | 2507.21659 | 2508.02871 | 5.000 |
| 24120046 | 2507.11659 | 2507.16658 | 5.000 |
| 24120058 | 2507.01659 | 2507.06658 | 5.000 |
| 24120085 | 2505.15666 | 2505.20665 | 5.000 |
| **Tổng cộng** | | | **20.000** |

Các tổng được tính theo cùng phạm vi dữ liệu của từng tập; số ID được giao không đồng nghĩa với số bài thu thập thành công.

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
if pending:
    print("Dải ID chưa có nguồn thống kê, không đưa vào tổng: " + ", ".join(pending))
```

## 5.1. Kết quả thu thập và tỷ lệ thành công

Một bài được tính là thu thập nguồn thành công khi siêu dữ liệu có trạng thái
`ok`, danh sách phiên bản khai báo khớp với dữ liệu quan sát, không thiếu phiên
bản và mọi phiên bản đều tải thành công (`ok)), đồng thời trích xuất thành công
(`ok`) hoặc có kết quả rỗng hợp lệ (`empty`). Các trạng thái `partial`,
`pending`, `failed` và dữ liệu nguồn thiếu không đạt tiêu chí này.
Kết quả thu thập tài liệu tham khảo được đánh giá riêng. Mẫu số luôn là toàn bộ
ID được giao, kể cả những ID có kết quả thất bại.

Toàn bộ 20.000 ID thuộc phạm vi thống kê cuối cùng. Các trường hợp không đạt
tiêu chí thu thập được ghi nhận với nguyên nhân cụ thể, không đồng nghĩa với
việc nhóm còn bỏ ngỏ công việc thu thập dữ liệu.

```{code-cell} python
:tags: [remove-input]
rows = [{"MSSV": r["member"], "ID được giao": r["m1"]["assigned"],
         "Có bản ghi dữ liệu": r["m1"]["observed"], "Thu thập nguồn thành công": r["m1"]["complete"],
         "Tỷ lệ thành công": r["m1"]["complete"] / r["m1"]["assigned"]} for r in ranges]
total = {k: sum(x[k] for x in rows) for k in ("ID được giao", "Có bản ghi dữ liệu", "Thu thập nguồn thành công")}
rows.append({"MSSV": "Tổng cộng", **total,
             "Tỷ lệ thành công": total["Thu thập nguồn thành công"] / total["ID được giao"]})
display(cr.table(rows, percent=["Tỷ lệ thành công"]))
cr.stacked(ranges, "m1", "Trạng thái trích xuất M1 theo phiên bản").show()
```

### Phân tích các trường hợp thu thập thất bại

Bảng dưới đây thống kê kết quả sau quá trình thu thập và các lần thử lại.
Những bài gặp lỗi từ dịch vụ cung cấp hoặc có định dạng nguồn không được
hỗ trợ vẫn được tính trong mẫu số 20.000 ID. Mỗi bài được xếp vào một
nhóm nguyên nhân chính, tránh đếm trùng khi có lỗi ở nhiều công đoạn.
Đây là kết quả thất bại đã ghi nhận trong bộ dữ liệu bàn giao, không phải
danh sách công việc chưa thực hiện.

```{code-cell} python
:tags: [remove-input]
incomplete_rows = []
for r in ranges:
    m = r["m1"]
    reasons = m["incomplete_by_reason"]
    shown = ["download_failed", "extract_failed", "extract_partial", "collection_failed"]
    incomplete_rows.append({"MSSV": r["member"], "ID đã xét": m["assigned"],
        "Không đạt tiêu chí": m["assigned"] - m["complete"],
        "Lỗi tải nguồn": reasons.get("download_failed", 0),
        "Lỗi trích xuất": reasons.get("extract_failed", 0),
        "Trích xuất một phần": reasons.get("extract_partial", 0),
        "Lỗi thu thập khác": reasons.get("collection_failed", 0),
        "Nguyên nhân khác": sum(v for k,v in reasons.items() if k not in shown)})
incomplete_rows.append({"MSSV": "Tổng", **{
    key: sum(row[key] for row in incomplete_rows) for key in incomplete_rows[0] if key != "MSSV"}})
display(cr.table(incomplete_rows))
```

Đối với dải 24120058, cả 5.000 ID đều đã được thử thu thập. Có 4.956 bài được đưa vào bộ dữ liệu bàn giao và 44 bài thu thập thất bại. Nhật ký ngày 01/12/2026 ghi nhận bốn lượt xử lý cho mỗi ID lỗi (176 lượt); cả 44 ID đều từng nhận mã `NOT_FOUND`. Ba ID có mã `HTTP_429` ở lượt cuối cũng đã nhận `NOT_FOUND` trong các lượt trước. Phản hồi giới hạn tần suất không chứng minh lỗi không tìm thấy trước đó đã được khắc phục.

Bảng phân loại sử dụng lịch sử lỗi đối với dải 24120058, thay vì chỉ dựa trên mã lỗi cuối cùng. Mỗi bài được xếp vào công đoạn chính; nếu lỗi cả tải nguồn và thu thập tài liệu tham khảo, bài được xếp vào nhóm tải nguồn. Số phiên bản tải lỗi được lấy từ hồ sơ từng ID, không suy ra từ số bài lỗi. Mã lỗi cuối và lịch sử từng lượt vẫn được giữ riêng trong dữ liệu kiểm tra.

```{code-cell} python
:tags: [remove-input]
stage_names = {"download": "Tải nguồn", "extract": "Trích xuất",
               "collection": "Thu thập", "references": "Tài liệu tham khảo"}
failure_rows = []
for r in ranges:
    m = r["m1"]
    for f in m["failure_counts"]:
        failure_rows.append({"MSSV": r["member"],
            "Công đoạn": stage_names.get(f["stage"], f["stage"]),
            "Mã lỗi": f["error_code"], "Số phiên bản lỗi": f["versions"],
            "Số bài bị ảnh hưởng": f["publications"]})
    if m.get("collection_audit_file"):
        audit_path = cr.DATA / m["collection_audit_file"]
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        details = pd.read_csv(audit_path.parent / audit["coverage_file"],
                              dtype=str, keep_default_na=False)
        assert details["arxiv_id"].is_unique
        assert len(details) == audit["remaining"]
        assert details["retry_error_code"].value_counts().to_dict() == audit["retry_error_counts"]
        details["report_error_code"] = details["retry_error_code"].str.removeprefix("paper:")
        if audit.get("retry_history_file"):
            history = pd.read_csv(audit_path.parent / audit["retry_history_file"], dtype={"arxiv_id": str})
            history = history.sort_values(["arxiv_id", "attempt"])
            assert set(history["arxiv_id"]) == set(details["arxiv_id"])
            assert not history.duplicated(["arxiv_id", "attempt"]).any()
            assert (history.groupby("arxiv_id").size() == 4).all()
            last_codes = history.groupby("arxiv_id")["error_code"].last()
            assert details.set_index("arxiv_id")["report_error_code"].to_dict() == last_codes.to_dict()
            had_not_found = set(history.loc[history["error_code"] == "NOT_FOUND", "arxiv_id"])
            assert len(had_not_found) == audit["retry_history_summary"]["ids_with_not_found_history"]
            details.loc[details["arxiv_id"].isin(had_not_found), "report_error_code"] = "NOT_FOUND"
        details["n_failed_versions"] = details["failed_download_versions"].map(
            lambda value: len(value.split(";")) if value else 0)
        details["Công đoạn"] = details["failure_group"].map({
            "download_only": "Tải nguồn",
            "download_and_references": "Tải nguồn",
            "references_only": "Tài liệu tham khảo"})
        assert details["Công đoạn"].notna().all()
        assert int(details["n_failed_versions"].sum()) == audit["failed_download_versions"]
        for (stage, code), group in details.groupby(["Công đoạn", "report_error_code"], sort=False):
            failure_rows.append({"MSSV": r["member"], "Công đoạn": stage,
                "Mã lỗi": code,
                "Số phiên bản lỗi": int(group["n_failed_versions"].sum()) if stage == "Tải nguồn" else None,
                "Số bài bị ảnh hưởng": len(group)})
    else:
        for f in m.get("collection_failure_counts", []):
            failure_rows.append({"MSSV": r["member"],
                "Công đoạn": stage_names.get(f["stage"], f["stage"]),
                "Mã lỗi": f["error_code"], "Số phiên bản lỗi": f["versions"],
                "Số bài bị ảnh hưởng": f["publications"]})
failure_rows.sort(key=lambda r: (r["MSSV"], {"Tải nguồn": 0, "Trích xuất": 1,
    "Tài liệu tham khảo": 2}.get(r["Công đoạn"], 3), r["Mã lỗi"] != "NOT_FOUND", r["Mã lỗi"]))
failure_table = cr.table(failure_rows)
display(failure_table.format(na_rep="Không áp dụng", subset=["Số phiên bản lỗi"], precision=0))
```

Có 37 bài lỗi tải nguồn (38 phiên bản) và bảy bài chỉ lỗi thu thập tài
liệu tham khảo trong dải 24120058. Trong 37 bài lỗi tải có hai bài đồng
thời lỗi thu thập tài liệu tham khảo, nên tổng số bài lỗi ở công đoạn
tài liệu tham khảo là chín nếu xét riêng từng công đoạn. Trong bảng phân
loại theo nguyên nhân chính, hai bài này không được đếm lần thứ hai.
Lỗi tài liệu tham khảo ở cấp bài không có đơn vị phiên bản tương ứng.
Mã `NOT_FOUND` không nhất thiết có nghĩa là toàn bộ bài báo không tồn
tại trên arXiv; lỗi có thể xảy ra khi tải một phiên bản hoặc truy vấn
tài liệu tham khảo. `HTTP_429` là phản hồi giới hạn tần suất truy cập.

`UNSUPPORTED_FORMAT` biểu thị định dạng nguồn không được hỗ trợ. Các
trường hợp trong bảng sau có lớp nén gzip nhưng nội dung sau giải nén
là HTML, không cung cấp mã nguồn TeX.

```{code-cell} python
:tags: [remove-input]
formats = pd.read_csv(cr.DATA / "unsupported_formats.csv", dtype={"member": str, "arxiv_id": str})
display(formats[["member", "arxiv_id", "versions", "outer_format", "inner_format"]]
    .rename(columns={"member": "MSSV", "arxiv_id": "ID bài báo", "versions": "Phiên bản",
                     "outer_format": "Lớp nén", "inner_format": "Nội dung sau giải nén"})
    .style.hide(axis="index"))
```

Khi tải nguồn thất bại, bước trích xuất tương ứng có thể giữ trạng thái
`pending` vì không có đầu vào, chứ không phải một lỗi trích xuất độc lập.
Một bài có thể có nhiều phiên bản lỗi; vì vậy số phiên bản và số bài bị
ảnh hưởng được thống kê riêng.

## 5.2. Phân bố số phiên bản

Mỗi bài báo được tính đúng một lần theo số phiên bản khai báo trong siêu
dữ liệu. Nhóm 0 biểu thị ID không có danh sách phiên bản trong bộ dữ liệu
bàn giao, không có nghĩa bài báo có 0 phiên bản. Các nhóm từ 1 đến 16
biểu thị số phiên bản khai báo; mỗi nhóm có bốn cột theo thứ tự MSSV.
Các nhóm không có bài được biểu diễn bằng số 0. Có thể bật hoặc tắt từng
thành viên trong chú giải và xem số lượng khi đưa con trỏ lên cột.

```{code-cell} python
:tags: [remove-input]
# A common categorical axis keeps every member's bars aligned at integer counts.
histograms = [{int(k): int(v) for k,v in r["m1"]["version_histogram"].items()} for r in ranges]
for r, histogram in zip(ranges, histograms):
    assert sum(histogram.values()) == r["m1"]["assigned"]
    assert sum(k*v for k,v in histogram.items()) == r["m1"]["versions"]
max_version = max(max(h) for h in histograms)
counts = list(range(max_version + 1))
categories = [str(k) for k in counts]
fig = go.Figure()
for r, histogram in zip(ranges, histograms):
    member = str(r["member"])
    fig.add_bar(x=categories, y=[histogram.get(k, 0) for k in counts],
                name=member, offsetgroup=member,
                hovertemplate="Số phiên bản: %{x}<br>Số bài báo: %{y:,}<extra>%{fullData.name}</extra>")
fig.update_layout(barmode="group", bargap=0.18, bargroupgap=0.06,
                  template="plotly_white", title="Phân bố số phiên bản theo thành viên",
                  xaxis=dict(title="Số phiên bản khai báo (0: chưa có dữ liệu)",
                             type="category", categoryorder="array", categoryarray=categories,
                             tickmode="array", tickvals=categories, ticktext=categories),
                  yaxis=dict(title="Số bài báo", rangemode="tozero"),
                  legend_title_text="MSSV", height=460)
fig.show()
```

## 5.3. Kích thước trung bình trước và sau lọc

So sánh theo **cùng tập bài báo đủ số đo ở mọi phiên bản**: trước lọc là byte
nguồn giải nén gốc được kiểm tra quét đủ; sau lọc là kho dữ liệu `m1_source/`.
Không dùng `source/` dẫn xuất của M2 hoặc `original_assets/` thay cho kho dữ liệu M1.
Chênh lệch gồm ảnh và các tài nguyên khác, không được diễn giải toàn bộ là byte ảnh.
Bài thiếu số đo bị loại khỏi cả hai vế và được đếm riêng.

```{code-cell} python
:tags: [remove-input]
size_rows = []
for r in ranges:
    s = r["m1"]["sizes"]; n = s["papers_measured"]
    size_rows.append({"MSSV": r["member"], "Bài đủ số đo": n,
        "Bài thiếu số đo": s["papers_unmeasured"],
        "Trước lọc (byte/bài)": s["before_bytes"] / n if n else None,
        "Corpus M1 (byte/bài)": s["after_m1_bytes"] / n if n else None,
        "Giảm byte": 1 - s["after_m1_bytes"] / s["before_bytes"] if s["before_bytes"] else None})
pooled = {key: sum(r["m1"]["sizes"][key] for r in ranges)
          for key in ("papers_measured", "papers_unmeasured", "before_bytes", "after_m1_bytes")}
n = pooled["papers_measured"]
size_rows.append({"MSSV": "Tổng cộng", "Bài đủ số đo": n,
    "Bài thiếu số đo": pooled["papers_unmeasured"],
    "Trước lọc (byte/bài)": pooled["before_bytes"] / n if n else None,
    "Corpus M1 (byte/bài)": pooled["after_m1_bytes"] / n if n else None,
    "Giảm byte": 1 - pooled["after_m1_bytes"] / pooled["before_bytes"] if pooled["before_bytes"] else None})
display(cr.table(size_rows, percent=["Giảm byte"], decimals=["Trước lọc (byte/bài)", "Corpus M1 (byte/bài)"]))
fig = go.Figure()
for c in ["Trước lọc (byte/bài)", "Corpus M1 (byte/bài)"]:
    fig.add_bar(x=[x["MSSV"] for x in size_rows[:-1]], y=[x[c] for x in size_rows[:-1]], name=c,
                hovertemplate="Range %{x}<br>%{y:,.2f} byte/bài<extra>%{fullData.name}</extra>")
fig.update_layout(barmode="group", template="plotly_white", xaxis_type="category",
                  yaxis_title="Byte/bài đủ số đo", title="Kích thước trung bình trên tập đo ghép cặp")
fig.show()
```

## 5.4. Siêu dữ liệu tài liệu tham khảo

Tài liệu tham khảo trung bình là tổng tài liệu tham khảo lưu cục bộ chia số ID được giao, gồm cả
bài thu thập lỗi hoặc không có reference. Tỷ lệ hoàn tất truy vấn là
`(ok + empty) / ID được giao`; không diễn giải là độ chính xác hoặc độ đầy đủ
của metadata. Số tài liệu tham khảo có arXiv ID là phần đủ điều kiện định danh cho bảng
tài liệu tham khảo cuối, khác tổng tài liệu tham khảo lưu nội bộ.

```{code-cell} python
:tags: [remove-input]
ref_rows = []
for r in ranges:
    m = r["m1"]; status = m["references_status"]
    ref_rows.append({"MSSV": r["member"], "Tổng references": m["references_total"],
        "References/bài": m["references_total"] / m["assigned"],
        "Có arXiv ID": m["references_with_arxiv"],
        "Truy vấn ok": status.get("ok", 0), "Truy vấn empty": status.get("empty", 0),
        "Tỷ lệ hoàn tất truy vấn": (status.get("ok", 0) + status.get("empty", 0)) / m["assigned"]})
ref_total = sum(r["m1"]["references_total"] for r in ranges)
assigned_total = sum(r["m1"]["assigned"] for r in ranges)
ref_rows.append({"MSSV": "Tổng cộng", "Tổng references": ref_total,
    "References/bài": ref_total / assigned_total,
    "Có arXiv ID": sum(x["Có arXiv ID"] for x in ref_rows),
    "Truy vấn ok": sum(x["Truy vấn ok"] for x in ref_rows),
    "Truy vấn empty": sum(x["Truy vấn empty"] for x in ref_rows),
    "Tỷ lệ hoàn tất truy vấn": sum(x["Truy vấn ok"]+x["Truy vấn empty"] for x in ref_rows) / assigned_total})
display(cr.table(ref_rows, percent=["Tỷ lệ hoàn tất truy vấn"], decimals=["References/bài"]))
```

## 5.5. Hiệu năng thu thập trên Colab

Đo hiệu năng dùng Google Colab CPU trên bốn tập 5.000 ID. Thời gian thực chạy tính từ lúc
bắt đầu xác định phiên bản đến khi các ID kết thúc tải nguồn, trích xuất, tài liệu tham khảo,
lưu trữ và validation. Các dải ID được đối chiếu với cùng phạm vi công đoạn và
chính sách cache. Ô chưa có phép đo được giữ trống trong bảng và biểu đồ.
Dấu **≈** nhận diện giá trị ước lượng theo tỷ lệ, được phân biệt với số đo độc lập.

### 5.5.1. Thời gian toàn dải ID, xác định phiên bản và theo bài

Trung bình giây/bài bằng thời gian thực chạy chia 5.000 ID được giao, gồm cả các ID kết
thúc với lỗi hoặc không có TeX. Đây là chi phí bình quân của toàn lượt chạy,
không phải độ trễ của một bài đang xử lý khi quy trình chạy song song. Thời
gian bài đo riêng đi kèm arXiv ID; xác định phiên bản được ghi bằng phép đo riêng trong
cùng lượt chạy. Các khoảng này được so sánh cạnh nhau, không cộng thành wall time.

```{code-cell} python
:tags: [remove-input]
import colab_benchmarks as cb
import plotly.io as pio
pio.renderers.default = "plotly_mimetype"
runs = cb.load_runs("m1")
display(cb.table(runs, "m1", section="time"))
for figure in cb.figures(runs, "m1", section="time"):
    figure.show()
```

### 5.5.2. Bộ nhớ và dung lượng lưu trữ

RAM là RSS của toàn cây tiến trình: báo cả cực đại và trung bình trong cùng
cửa sổ đo. Trung bình được tính từ các mẫu RSS; khi tổng hợp nhiều phiên cần
cân theo thời gian lấy mẫu. Đĩa cực đại phản ánh workspace dữ liệu của quy trình
trong lúc chạy, gồm cả tệp tạm. Đầu ra là tổng kích thước kho dữ liệu M1 cuối cùng.
RAM và dung lượng đĩa được vẽ trong hai khung riêng, với các cột ghép cạnh nhau.

```{code-cell} python
:tags: [remove-input]
display(cb.table(runs, "m1", section="resources"))
for figure in cb.figures(runs, "m1", section="resources"):
    figure.show()
```
