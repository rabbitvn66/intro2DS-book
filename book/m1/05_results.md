---
title: 5. Kết quả thu thập dữ liệu
short_title: 05. Kết quả
label: m1-05-results
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 5. Kết quả thu thập dữ liệu

```{code-cell} python
:tags: [remove-input]
import sys, pathlib
for _p in [pathlib.Path.cwd(), *pathlib.Path.cwd().parents]:
    if (_p / "bookdata.py").exists():
        sys.path.insert(0, str(_p)); break
import bookdata as bd
import pandas as pd
import matplotlib.pyplot as plt
```

Các bảng dưới đây được tính từ snapshot corpus M1 của bốn thành viên.
Benchmark Colab 5.000 bài được trình bày ở mục 5.5.

## 5.1. Số bài và tỷ lệ thành công

Chất lượng thu thập dữ liệu được đánh giá thông qua hai nhóm chỉ số: độ bao phủ corpus và mức độ hoàn thành các công đoạn xử lý.

**Coverage** đo tỷ lệ publication được ghi nhận so với tổng số publication được phân công.

$$
Coverage = \frac{N_{observed}}{N_{assigned}}
$$

Trong đó:

- $N_{assigned}$ là số publication được phân công.
- $N_{observed}$ là số publication có bản ghi trong snapshot được thống kê.

Một publication được xem là hoàn thành việc thu thập metadata và mã nguồn khi đáp ứng các điều kiện:

- Metadata được thu thập thành công.
- Có đủ các phiên bản cần thu thập.
- Tất cả version có `download_status = ok`.
- Tất cả version có `extract_status` thuộc `ok` hoặc `empty`.

Trạng thái `partial`, `failed`, `pending` và các trạng thái chưa xác định không được tính là hoàn thành trong chỉ số này.

Tỷ lệ hoàn thành được tính trên số publication được ghi nhận:

$$
CompletionRate = \frac{N_{completed}}{N_{observed}}
$$

Các publication có nguồn hợp lệ nhưng không chứa TeX vẫn được tính là hoàn thành quá trình thu thập.

References được đánh giá riêng để phân biệt khả năng thu thập mã nguồn với khả năng lấy metadata tài liệu tham khảo từ Semantic Scholar.

Chỉ số hoàn thành metadata và mã nguồn không đồng nghĩa với tỷ lệ publication vượt qua toàn bộ Corpus Validation.

```{code-cell} python
:tags: [remove-input]
if bd.need_data():
    versions = bd.versions.copy()
    versions["complete"] = (versions["download_status"].eq("ok")
                            & versions["extract_status"].isin(["ok", "empty"]))
    status = versions.groupby(["member", "arxiv_id"]).agg(
        complete=("complete", "all"), observed_versions=("version", "nunique")
    ).reset_index()
    papers = bd.papers.merge(status, on=["member", "arxiv_id"],
                             how="left", validate="one_to_one")
    papers["success"] = (papers["metadata_status"].eq("ok")
                         & papers["complete"].eq(True)
                         & papers["observed_versions"].eq(papers["latest_version"]))
    coverage = papers.groupby("member").agg(
        collected=("arxiv_id", "size"), successful=("success", "sum"))
    coverage.loc["Tổng"] = coverage.sum()
    coverage["Tỷ lệ thành công"] = coverage["successful"] / coverage["collected"]
    display(coverage.rename(columns={"collected": "Số bài", "successful": "Thành công"})
            .rename_axis("MSSV").style.format({"Số bài": "{:,.0f}",
            "Thành công": "{:,.0f}", "Tỷ lệ thành công": "{:.2%}"}))
```


```{code-cell} python
:tags: [remove-input]

if len(bd.m1_member_summary):
    coverage = bd.m1_member_summary.set_index("member")[[
        "expected_publications",
        "observed_publications",
        "missing_ids",
    ]].copy()

    coverage.loc["Tổng"] = coverage.sum()

    coverage["Coverage"] = (
        coverage["observed_publications"]
        / coverage["expected_publications"]
    )

    coverage = coverage.rename(columns={
        "expected_publications": "Số bài được giao",
        "observed_publications": "Số bài ghi nhận",
        "missing_ids": "Số bài còn thiếu",
    })

    display(
        coverage.rename_axis("MSSV").style.format({
            "Số bài được giao": "{:,.0f}",
            "Số bài ghi nhận": "{:,.0f}",
            "Số bài còn thiếu": "{:,.0f}",
            "Coverage": "{:.2%}",
        })
    )
```

*Bảng. Độ bao phủ corpus trên phạm vi publication được phân công.*

## 5.2. Phân bố số phiên bản

```{code-cell} python
:tags: [remove-input]
if bd.need_data():
    counts = bd.papers["latest_version"].value_counts().sort_index()
    ax = counts.plot.bar(figsize=(7, 3.5), color="#4C72B0")
    ax.set(xlabel="Số phiên bản", ylabel="Số bài", title="Phân bố số phiên bản corpus M1")
    for i, value in enumerate(counts):
        ax.text(i, value, str(value), ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.show()
```

## 5.3. Kích thước dữ liệu trước và sau trích xuất

Một trong những mục tiêu của công đoạn Extract là giảm dung lượng dữ liệu cần thiết cho quá trình phân tích, đồng thời bảo toàn các tài nguyên văn bản có giá trị.

Hệ thống phân biệt các phạm vi đo sau:

| Phạm vi | Ý nghĩa |
|:---|:---|
| Dung lượng trước lọc | Tổng dung lượng tài nguyên gốc sau giải nén |
| TeX/BibTeX gốc | Dung lượng các tệp `.tex` và `.bib` gốc |
| Corpus M1 | Dung lượng dữ liệu trong `m1_source/` |
| Original Assets | Dung lượng tài nguyên được bảo toàn trong `original_assets/` |
| Đầu vào M2 | Dung lượng nguồn dẫn xuất trong `source/` |

Tỷ lệ giảm dung lượng corpus được xác định theo công thức:

$$
ReductionRate = 1 -
\frac{S_{M1}}{S_{unpacked}}
$$

Trong đó $S_{M1}$ là dung lượng corpus M1 và $S_{unpacked}$ là tổng dung lượng nguồn giải nén trước lọc.

Hai đại lượng phải được tính trên cùng tập publication có đầy đủ số đo.

Ngoài dung lượng corpus, chính sách preserve/convert còn duy trì các tài nguyên gốc và đầu vào dẫn xuất để phục vụ kiểm tra, phân tích và phục hồi dữ liệu.

Do đó, tổng dung lượng lưu trữ thực tế có thể lớn hơn dung lượng corpus M1. Tỷ lệ giảm dung lượng corpus không đồng nghĩa với tỷ lệ giảm toàn bộ dung lượng sử dụng trên đĩa.

Các thống kê preserve/convert trong mục này được thực hiện trên pilot gồm 60 publication và 94 version có archive lưu cục bộ. Kết quả phản ánh đặc điểm của tập thực nghiệm này, không được sử dụng để suy rộng trực tiếp cho toàn bộ 20.000 publication.

```{code-cell} python
:tags: [remove-input]
import pandas as pd
preserve = bd.read_json_data("m1_preserve_summary.json")
if preserve:
    means = preserve["mean_bytes_per_paper"]
    observed = preserve["papers_measured"]
    if preserve.get("scope"):
        print(preserve["scope"])
    print(f'Lượt đo {preserve["run_id"]} · {observed} bài đủ số đo trên '
          f'{observed + preserve["papers_unmeasured"]} bài ghi nhận')
    values = [
        ("Trước lọc", means["before"], observed),
        ("Tệp gốc .tex và .bib", means["rule"], observed),
        ("Corpus M1 trong m1_source/", preserve["mean_m1_corpus_bytes_per_paper"],
         preserve["m1_corpus_papers_measured"]),
        ("Cache original_assets/", means["preserve"], observed),
        ("Đầu vào M2 trong source/", means["m2_input"], observed),
    ]
    display(pd.DataFrame(values, columns=["Phạm vi", "Trung bình byte/bài", "Số bài có mẫu số"]))
    scans = preserve["archive_scan_versions"]
    print(f'{scans["complete"]} version được quét đủ, {scans["excluded"]} bị loại, '
          f'gồm {scans.get("missing_version_directory", 0)} version thiếu thư mục.')
    display(pd.DataFrame.from_dict(preserve["archive_skips"], orient="index").rename(columns={
        "inventory_rows": "Dòng inventory",
        "unique_paths": "Đường dẫn duy nhất theo version",
        "affected_versions": "Version bị ảnh hưởng",
        "successful_affected_versions": "Version extract hoàn tất",
    }))
elif len(bd.m1_size_summary) and len(bd.m1_member_summary):
    print("Snapshot lịch sử trước khi tách corpus preserve.")
    sizes = bd.m1_size_summary.merge(
        bd.m1_member_summary[["member", "observed_publications"]],
        on="member", validate="one_to_one").set_index("member")
    sizes.loc["Tổng"] = sizes.sum()
    table = pd.DataFrame({
        "Trước lọc (byte/bài)": sizes["raw_bytes"] / sizes["observed_publications"],
        "Sau lọc (byte/bài)": sizes["kept_tex_bib_bytes"] / sizes["observed_publications"],
        "Giảm dung lượng": 1 - sizes["kept_tex_bib_bytes"] / sizes["raw_bytes"]})
    display(table.rename_axis("MSSV").style.format({
        "Trước lọc (byte/bài)": "{:,.2f}", "Sau lọc (byte/bài)": "{:,.2f}",
        "Giảm dung lượng": "{:.2%}"}))
```


Kết quả thực nghiệm cho thấy việc lựa chọn tài nguyên văn bản giúp giảm đáng kể dung lượng dữ liệu cần đưa vào quá trình phân tích.

Dung lượng của `original_assets/` lớn hơn dung lượng corpus M1 do thư mục này chứa các tài nguyên hỗ trợ, tệp phụ thuộc và thông tin cần thiết cho việc chuyển đổi hoặc kiểm tra nguồn.

Dung lượng đầu vào M2 có thể khác dung lượng corpus M1 vì hai tập dữ liệu phục vụ các mục tiêu khác nhau.

Việc duy trì nhiều lớp dữ liệu thể hiện sự đánh đổi giữa chi phí lưu trữ và khả năng bảo toàn thông tin, kiểm tra nguồn cũng như phục hồi dữ liệu.

## 5.4. Chất lượng dữ liệu References

Dữ liệu References được đánh giá theo hai khía cạnh: khả năng hoàn tất quá trình truy vấn Semantic Scholar và mức độ đầy đủ của metadata được thu thập.

### Tỷ lệ hoàn tất thu thập

Một thao tác References được xem là hoàn tất khi có trạng thái `ok` hoặc `empty`.

$$
ReferenceCompletionRate =
\frac{N_{ok}+N_{empty}}{N_{observed}}
$$

Trạng thái `empty` biểu thị kết quả truy vấn rỗng hợp lệ, trong khi các thao tác thất bại hoặc chưa xác định không được tính là hoàn tất.

Số reference trung bình trên mỗi publication được xác định theo công thức:

$$
MeanReferences =
\frac{N_{references}}{N_{observed}}
$$

Mẫu số bao gồm cả các publication không có reference hoặc thu thập References thất bại.

### Mức độ đầy đủ của metadata

Để đánh giá khả năng sử dụng dữ liệu trong Milestone 3, nhóm thống kê thêm tỷ lệ reference có arXiv ID và tỷ lệ reference có thông tin ngày.

$$
ArxivIDRate =
\frac{N_{references\ with\ arxivID}}
{N_{references}}
$$

$$
DateAvailabilityRate =
\frac{N_{references\ with\ date}}
{N_{references}}
$$

Tỷ lệ có arXiv ID phản ánh mức độ sẵn có của tín hiệu định danh trong dữ liệu M1. Tập ứng viên chính thức của M3 còn phải trải qua bước chuẩn hóa và loại bỏ trùng lặp.

```{code-cell} python
:tags: [remove-input]

import pandas as pd
from IPython.display import display

if len(bd.m1_member_summary):
    refs = bd.m1_member_summary.set_index("member")[[
        "observed_publications",
        "references_total",
        "references_ok",
        "references_empty",
        "references_with_arxiv_id",
        "references_with_date",
    ]].copy()

    refs.loc["Tổng"] = refs.sum()

    table = pd.DataFrame({
        "Tổng references": refs["references_total"],

        "References/bài": (
            refs["references_total"]
            / refs["observed_publications"]
        ),

        "Tỷ lệ hoàn tất": (
            (
                refs["references_ok"]
                + refs["references_empty"]
            )
            / refs["observed_publications"]
        ),

        "Tỷ lệ có arXiv ID": (
            refs["references_with_arxiv_id"]
            / refs["references_total"]
        ),

        "Tỷ lệ có ngày": (
            refs["references_with_date"]
            / refs["references_total"]
        ),
    })

    display(
        table.rename_axis("MSSV").style.format({
            "Tổng references": "{:,.0f}",
            "References/bài": "{:.2f}",
            "Tỷ lệ hoàn tất": "{:.2%}",
            "Tỷ lệ có arXiv ID": "{:.2%}",
            "Tỷ lệ có ngày": "{:.2%}",
        })
    )
```

*Bảng. Kết quả thu thập và mức độ đầy đủ của metadata References.*

Tỷ lệ hoàn tất truy vấn không đồng nghĩa với mức độ đầy đủ của metadata trong từng reference.

Các trường hợp thiếu arXiv ID, ngày xuất bản hoặc thông tin tác giả phản ánh hạn chế của dữ liệu được cung cấp bởi Semantic Scholar.

Ngoài ra, References được thu thập ở cấp publication, nên danh sách thu được không nhất thiết bao phủ bibliography của tất cả các phiên bản.

Những đặc điểm này ảnh hưởng trực tiếp đến việc xây dựng tập ứng viên và tính toán đặc trưng trong Milestone 3.

## 5.5. Benchmark trên phạm vi 5.000 publication

Để đánh giá khả năng xử lý dữ liệu quy mô lớn, nhóm thực hiện benchmark trên Google Colab với phạm vi 5.000 arXiv ID được phân công cho mỗi thành viên.

Các lượt benchmark sử dụng cơ chế streaming/discard, trong đó dữ liệu được xử lý theo từng batch. Kết quả đo và báo cáo của batch được lưu trước khi giải phóng dữ liệu cục bộ.

Mỗi batch sử dụng một run ID riêng với cache lạnh.

Các chỉ số được ghi nhận bao gồm:

- Tổng Wall Time đã checkpoint.
- Thời gian xử lý trung bình trên mỗi ID đầu vào.
- RAM RSS cực đại.
- RAM RSS trung bình có trọng số.

Thời gian xử lý trung bình được tính theo:

$$
MeanTimePerID =
\frac{T_{checkpointed}}{N_{input}}
$$

Chỉ số này phản ánh thời gian phân bổ trung bình trên một ID đầu vào, không phải độ trễ xử lý riêng của từng publication trong pipeline đồng thời.

Tổng Wall Time không bao gồm thời gian runtime ngừng hoạt động hoặc những lượt thực thi bị gián đoạn chưa được checkpoint.

Kết quả benchmark phản ánh cấu hình điều phối và chính sách quản lý dữ liệu của các lượt thực nghiệm được ghi nhận. Chi phí lưu trữ và chuyển đổi tài nguyên của chính sách preserve/convert cần được đánh giá bằng phép đo tương ứng.

```{code-cell} python
:tags: [remove-input]
import json
benchmark = json.loads((bd.DATA / "m1_colab_time_ram.json").read_text(encoding="utf-8"))
mib = 1024 ** 2
metrics = []
for run in benchmark["runs"]:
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
