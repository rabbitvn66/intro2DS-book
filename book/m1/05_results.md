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
Mỗi range có snapshot và bằng chứng nguồn riêng; không ghép số lượng từ corpus
này với dung lượng hay trạng thái references của corpus khác. Bảng chỉ cộng các
range đã có nguồn xác minh. Phạm vi nguồn nằm ở cuối trang.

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

### Phạm vi đã đối chiếu và nguyên nhân chưa hoàn tất

Toàn bộ danh sách ID được giao của mỗi range đã được đối chiếu với snapshot,
bao gồm ID không có metadata hay thư mục nguồn trong corpus bàn giao. Coverage
corpus và trạng thái attempt được đo riêng: đã đối chiếu một ID chưa tự chứng
minh đã thử crawl; evidence state/log xác nhận attempt khi có. Một bài chưa
hoàn tất vẫn có thể có một số version dùng được.

Bảng sau phân nhóm mỗi bài chưa hoàn tất đúng một lần theo nguyên nhân chính.
Nếu có nhiều vấn đề, ưu tiên thiếu bản ghi, metadata chưa đạt, download lỗi,
extraction lỗi/partial rồi vấn đề coverage hoặc trạng thái còn lại.

```{code-cell} python
:tags: [remove-input]
incomplete_rows = []
for r in ranges:
    m = r["m1"]; reasons = m["incomplete_by_reason"]
    shown = ["missing_record", "download_failed", "extract_failed", "extract_partial"]
    incomplete_rows.append({"Range": r["member"], "ID đã đối chiếu": m["assigned"],
        "Chưa hoàn tất nguồn": m["assigned"] - m["complete"],
        "Vắng trong corpus": reasons.get("missing_record", 0),
        "Download lỗi": reasons.get("download_failed", 0),
        "Extraction lỗi": reasons.get("extract_failed", 0),
        "Extraction partial": reasons.get("extract_partial", 0),
        "Metadata/coverage/trạng thái khác": sum(v for k,v in reasons.items() if k not in shown)})
incomplete_rows.append({"Range": "Tổng có dữ liệu", **{
    key: sum(row[key] for row in incomplete_rows) for key in incomplete_rows[0] if key != "Range"}})
display(cr.table(incomplete_rows))
failure_rows = [{"Range": r["member"], "Công đoạn": f["stage"], "Mã lỗi trong manifest": f["error_code"],
                 "Version lỗi": f["versions"], "Bài bị ảnh hưởng": f["publications"]}
                for r in ranges for f in r["m1"]["failure_counts"]]
if failure_rows:
    display(cr.table(failure_rows))
```

(m1-05-collection-audit)=
### Đối chiếu corpus với state và retry

State thu thập và log retry được giữ riêng với corpus. Các bảng dưới chỉ xét
range có evidence state đã đối chiếu đúng danh sách ID; không suy số attempt
cho range chưa có evidence. Mỗi bài trong bảng nguyên nhân được xếp đúng một
nhóm để tránh cộng hai lần bài lỗi cả download lẫn References.

```{code-cell} python
:tags: [remove-input]
collection_rows = []
collection_failures = []
for r in ranges:
    relative = r["m1"].get("collection_audit_file")
    if not relative:
        continue
    audit = json.loads((cr.DATA / relative).read_text(encoding="utf-8"))
    collection_rows.append({"Range": r["member"], "ID được giao": audit["assigned_ids"],
        "ID có attempt trong state": audit["assigned_ids_with_positive_attempt_count"],
        "Có corpus bàn giao": audit["corpus_publications"], "ID retry": audit["retried_ids"],
        "Retry thành công": audit["successful_retry"], "Còn ngoài corpus": audit["remaining"]})
    groups = audit["failure_groups"]
    collection_failures.append({"Range": r["member"], "Chỉ download lỗi": groups.get("download_only", 0),
        "Chỉ References lỗi": groups.get("references_only", 0),
        "Cả download và References lỗi": groups.get("download_and_references", 0),
        "NOT_FOUND cấp paper": audit["retry_error_counts"].get("paper:NOT_FOUND", 0),
        "HTTP_429 cấp paper": audit["retry_error_counts"].get("paper:HTTP_429", 0)})
if collection_rows:
    display(cr.table(collection_rows))
    display(cr.table(collection_failures))
```

Với `24120058`, 44 ID vắng trong 35 ZIP corpus trùng đúng tập ID còn lại sau
retry. State gốc có 5.000 ID đã có lượt xử lý và 4.956 ID `promoted`; retry
không bổ sung publication thành công. Trong 44 ID còn lại, 35 chỉ lỗi download,
7 chỉ lỗi References và 2 lỗi cả hai. State retry ghi 41 `paper:NOT_FOUND` và
3 `paper:HTTP_429`; mã cấp paper có thể bắt nguồn từ S2, không đồng nghĩa tất
cả 41 trường hợp đều không có source arXiv. Chi tiết ID, công đoạn và checksum
nguồn nằm trong `data/corpus_results/evidence/`.

Evidence xác nhận đã thử xử lý, nhưng không thay thế source/manifest còn thiếu
trong corpus bàn giao. Vì vậy không nâng số publication có corpus từ 4.956 lên
5.000, không điền thêm byte/version chưa có artifact và không gọi cả 44 bài là
không tải được source. Số lượt xử lý paper trong state cũng khác số request HTTP.

Ở công đoạn download, `NOT_FOUND` ghi nhận nguồn không tìm thấy (HTTP 404).
`UNSUPPORTED_FORMAT` ở extraction là định dạng không thuộc tập nhận diện/hỗ trợ;
`CORRUPT_SOURCE` có thể bao gồm archive hỏng, kiểm tra an toàn hoặc giới hạn
trích xuất không đạt. Bảng chỉ sử dụng mã có trong record; mã không được ghi
được giữ là `NOT_RECORDED`, không suy đoán nguyên nhân.

Trong các ca `UNSUPPORTED_FORMAT` được kiểm tra của các snapshot này,
manifest ghi `source_format = gz`, nhưng sau giải nén nội dung là **HTML**
(trang giới thiệu/tập hợp bài), không phải tar hoặc tệp TeX. Gzip là lớp nén
được nhận diện; lỗi nằm ở loại nội dung bên trong không được extractor hỗ trợ.
Không diễn giải các trường hợp này là archive gzip hỏng hay PDF-only hợp lệ.

```{code-cell} python
:tags: [remove-input]
format_file = cr.DATA / "unsupported_formats.csv"
if format_file.is_file():
    formats = pd.read_csv(format_file, dtype={"member": str, "arxiv_id": str})
    formats = formats[formats["member"].isin([r["member"] for r in ranges])]
    display(formats[["member", "arxiv_id", "versions", "outer_format", "inner_format"]]
        .rename(columns={"member": "Range", "arxiv_id": "Publication", "versions": "Version",
                         "outer_format": "Lớp nén", "inner_format": "Nội dung sau giải nén"})
        .style.hide(axis="index"))
```

Bảng dựa trên header được đọc trực tiếp từ archive đã tải; không chạy nội dung
HTML và không suy định dạng chỉ từ hậu tố. Đầu vào HTML được tải thành công
nhưng không cung cấp source TeX cho extraction, nên các version này giữ trạng
thái `failed` với `UNSUPPORTED_FORMAT` theo policy của extractor.

Extraction `pending` sau download `failed` nghĩa là chưa thể trích xuất do tải
lỗi, **không phải** bằng chứng bài chưa từng được xử lý. Nếu không có evidence
state/log, ID vắng trong corpus chỉ chứng minh thiếu dữ liệu bàn giao; với nhóm
44 ID của `24120058`, evidence ở trên xác nhận đã thử và retry nhưng không được
bổ sung vào corpus. Một bài có thể có nhiều version lỗi, nên số version
lỗi khác số bài bị ảnh hưởng; các dòng mã lỗi cũng có thể chồng lấp ở cấp bài.
Chi tiết ID/version và mã lỗi được giữ trong CSV coverage của từng range.

Validation `ok` không đồng nghĩa đã đủ mọi nội dung: warning về metadata vẫn
có thể tồn tại. Với extraction `partial`, kiểm tra manifest có thể ghi warning,
nhưng validator publication hiện tại còn ghi lỗi nguồn chưa hoàn chỉnh và trả
`failed`. Chỉ số trên dùng trạng thái nguồn/version, không thay bằng số record
`validation.json` có `ok` hoặc tái gán trạng thái của các snapshot cũ.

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

## 5.5. Benchmark thực tế 5.000 bài

Bảng này dùng các trích đoạn report benchmark Colab được cung cấp, tách khỏi evidence corpus/state ở mục 5.1–5.4. Chỉ hiển thị benchmark của các range đang được thống kê và giữ nguyên số đo được cung cấp. Đường dẫn nguồn được lưu cùng số liệu; các trích đoạn này chưa có checksum file report gốc trong bộ evidence corpus, nên việc kiểm tra số đếm/QA corpus không đồng nghĩa đã xác minh lại phép đo Colab.
Số liệu thời gian và RAM từ các report được lưu trong `data/m1_colab_time_ram.json`.

Gói `M1_benchmark_24120058_main_222d1a4.zip` trong Drive ghi trạng thái
`NOT_MEASURED` cho workload benchmark của gói. Các nguồn Drive được kiểm tra
chưa cung cấp file report Colab gốc để đối chiếu bảng trích đoạn này. Kết quả
kiểm tra nguồn và phân biệt benchmark local/Colab nằm tại
[phần đối chiếu benchmark](../m2/09_performance.md).

```{code-cell} python
:tags: [remove-input]
import json
import bookdata as bd
benchmark = json.loads((bd.DATA / "m1_colab_time_ram.json").read_text(encoding="utf-8"))
mib = 1024 ** 2
metrics = []
for run in benchmark["runs"]:
    if run["member"] not in {r["member"] for r in ranges}:
        continue
    seconds = run["checkpointed_wall_seconds_sum"]
    metrics.append({
        "MSSV": run["member"],
        "Tổng thời gian (giây)": seconds,
        "Tổng thời gian (giờ)": seconds / 3600,
        "Trung bình (giây/bài)": seconds / run["input_count"],
        "RAM RSS cực đại (MiB)": run["rss_peak_bytes"] / mib,
        "RAM RSS TB có trọng số (MiB)": run["rss_mean_bytes_weighted"] / mib,
    })
table = pd.DataFrame(metrics)
display(table.style.hide(axis="index").format({
    column: "{:,.2f}" for column in table.columns if column != "MSSV"
}))
```

Đây là benchmark tổng hợp theo cơ chế streaming/discard: mỗi batch dùng một
`run_id` riêng với cache lạnh; dữ liệu bài chỉ được xóa sau khi metrics và report
của batch đã lưu vào Drive. Tổng thời gian là tổng wall time đã checkpoint,
**không gồm** các lượt bị ngắt chưa commit và thời gian runtime ngừng hoạt động.
Trung bình/bài được tính bằng tổng này chia 5.000, không phải độ trễ đo riêng
của từng bài. RAM là RSS theo các trường peak và trung bình có trọng số trong report.


## 5.6. Nguồn dữ liệu và độ bao phủ

```{code-cell} python
:tags: [remove-input]
display(pd.DataFrame([{"Range": r["member"], "Nguồn": r["source"].get("url", r["source"].get("m1_snapshot", "")),
                       "Publication trong phạm vi": r["expected_publications"]} for r in ranges]).style.hide(axis="index"))
```

File `<MSSV>_papers.csv` lưu coverage từng publication; `<MSSV>_versions.csv`
lưu từng version M1. JSON theo range giữ định nghĩa chỉ số và checksum của
report/bản ghi được đọc. Tổng trong bảng cộng các range có dữ liệu xác minh.
Các phép tính và biểu đồ chỉ đọc `data/` khi build.

Nguồn chia sẻ của `24120085` gồm JSON/JSONL M1. Mỗi publication lấy nguyên
snapshot mới nhất có validation `ok` theo thứ tự nguồn; nếu không có snapshot
đạt, giữ bản ghi mới nhất để thống kê lỗi. Trạng thái version và dung lượng
được tính từ manifest/audit, không phải đo lại các tệp TeX hoặc archive gốc
vốn không có trong thư mục chia sẻ. Vì vậy validation `ok`, hoàn tất nguồn
và trạng thái References vẫn là ba phép đếm riêng. Bản chọn từng ID nằm trong
`evidence/24120085_snapshot_selection.csv`.

Ca `24120085 / 2505.19078v1` ghi `UNSUPPORTED_FORMAT`; chưa có archive gốc để
kiểm tra header nên chưa xác định nội dung thực là HTML hay định dạng khác.
Các ca đã kiểm tra trực tiếp header được lưu riêng trong `unsupported_formats.csv`.
