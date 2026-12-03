---
title: 7. Data Profiling
short_title: 07. Profiling
label: m2-07-profiling
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 7. Data Profiling

## 7.1. Mục tiêu profiling

Trước khi đánh giá parser, nhóm khảo sát cấu trúc thực tế của corpus M1 để nhận diện các trường hợp cần hỗ trợ. Data profiling khác với benchmark: profiling mô tả dữ liệu đầu vào, trong khi benchmark đo thời gian, RAM và dung lượng của quá trình xử lý.

Module [profiling.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/profiling.py) làm việc offline trên manifest và tệp nguồn đã lưu. Đơn vị quan sát cơ bản là một version của publication; thống kê số version và độ bao phủ còn được tổng hợp ở cấp publication.

## 7.2. Phương pháp khảo sát

Hàm `profile_paper` phát hiện các version trong thư mục paper; `profile_version` và `profile_version_data` đọc manifest, phân loại tình trạng và khảo sát nguồn. Bộ đọc giới hạn kích thước mỗi tệp ở 8.000.000 byte. Các biểu thức nhận dạng loại bỏ comment và dò documentclass, input/include/subfile, bibliography/addbibresource, bibitem, BBL entry và một số dạng bibliography khác.

Đồ thị include được dùng để ước lượng độ sâu, phát hiện cạnh thiếu hoặc chu trình. Số root candidate giúp nhận diện bài không có root rõ ràng hoặc có nhiều root cạnh tranh. Việc đếm pattern là chỉ báo cấu trúc, không phải chứng minh rằng toàn bộ LaTeX biên dịch thành công.

| Nhóm chỉ số | Mẫu số | Ý nghĩa |
| --- | --- | --- |
| Có TeX, no_tex, download/extract bất thường | Tất cả version quan sát | Độ sẵn sàng của đầu vào |
| Multi-file, include lồng nhau, include thiếu, cycle | Version có TeX | Độ phức tạp của gathering |
| Root duy nhất, thiếu root, nhiều root | Version có TeX | Rủi ro chọn compilation root |
| Có .bib, bibitem, BBL, bibliography không phục hồi được | Version có TeX | Nhu cầu hỗ trợ nhiều dialect |
| Multi-version, version mismatch | Publication tìm thấy | Độ bao phủ và nhu cầu dedup xuyên version |

Một version có thể thỏa nhiều chỉ số đồng thời; không cộng các tỷ lệ chồng lấp thành 100%. `summarize` lưu cả numerator, denominator và diễn giải mẫu số; đồng thời tạo phân phối số version, root candidate, định dạng bibliography, source format, include depth và thống kê số tệp/dung lượng. `select_samples` chọn các mẫu đại diện cho những tình huống cần kiểm tra sâu.

### 7.2.1. Dữ liệu đầu vào và đơn vị quan sát

Profiler nhận một M1 run directory và danh sách base arXiv ID. Với mỗi ID, nó tìm thư mục theo paper_key, đọc metadata.json và hợp danh sách version khai báo với các version tồn tại trên đĩa. Việc dùng phép hợp, thay vì chỉ đọc những thư mục tồn tại, giúp phát hiện version khai báo nhưng chưa có dữ liệu. Publication thiếu thư mục được giữ ở trạng thái missing_paper_dir, không biến mất khỏi mẫu số publications_requested.

Ở mức version, manifest cung cấp download_status, extract_status, source_format, error_code và danh sách source_files. _safe_read từ chối đường dẫn tuyệt đối, traversal bằng .., symlink trực tiếp và tệp nằm ngoài source_dir; chỉ đọc tối đa 8.000.000 byte nhưng ghi kích thước tệp đầy đủ. UTF-8 lỗi được thay bằng ký tự replacement. Đây là khảo sát read-only trên prefix, không chạy LaTeX; macro động hoặc pattern nằm sau giới hạn đọc có thể bị bỏ sót.

### 7.2.2. Quy trình xây dựng đặc trưng profiling

```{mermaid}
flowchart TD
  A[Assigned IDs] --> B[Publication metadata và version trên đĩa]
  B --> C[Manifest từng version]
  C --> D[Đọc prefix tệp nguồn an toàn]
  D --> E[Đếm root và đồ thị include]
  D --> F[Phát hiện dạng bibliography]
  D --> G[Thống kê số tệp và bytes]
  E --> H[Version record]
  F --> H
  G --> H
  H --> I[Summary theo range]
  I --> J[Merge range và chọn mẫu review]
```

Đồ thị include có mỗi tệp TeX là một đỉnh, các lệnh include là cạnh có hướng. Profiler thử resolve tên tệp trong thư mục nguồn hoặc thư mục hiện tại, cả dạng có/không đuôi .tex và đối chiếu case-insensitive. DFS có memoization và visiting set để ước lượng độ sâu và phát hiện vòng lặp trên đường duyệt. Ví dụ main.tex → sections/a.tex → sections/b.tex có độ sâu hai cạnh. Khi không thấy documentclass, các đỉnh chưa được tệp khác trỏ tới được dùng làm điểm bắt đầu khảo sát; điều này không phải quyết định compilation root thật của gathering.

Cần phân biệt multi_file (nhiều hơn một tệp TeX đọc được) và uses_includes (có lệnh include). Một archive chứa nhiều tệp nhưng chỉ một tệp được biên dịch có thể thuộc nhóm thứ nhất mà không thuộc nhóm thứ hai. Tương tự, root_none trong profiler không nhất thiết khiến parser thất bại nếu gathering áp dụng cơ chế recovery phù hợp.

### 7.2.3. Tỷ lệ, phân phối và mẫu số

Với chỉ số bất kỳ, _rate trả về count, denominator, denominator_desc và rate làm tròn 4 chữ số thập phân. Nếu denominator bằng 0, kết quả là null. Ví dụ giả định có 100 version, 80 version có TeX và 20 version có TeX sử dụng include: tỷ lệ has_tex là 80/100 = 80%; uses_includes là 20/80 = 25%, không phải 20%.

| Chỉ số | Ý nghĩa thực tế đối với quyết định triển khai |
| --- | --- |
| root_multiple / root_none | Cần đồ thị dependency, diagnostics và phương án review thay vì dựa vào tên main.tex |
| include_cycle / has_missing_includes | Cần kiểm tra chu trình, đường dẫn không resolve và ghi trạng thái phù hợp |
| bbl_only_no_bib | Nếu bỏ BBL có thể mất nguồn bibliography |
| bib_cmd_without_bib_file | Phải phân biệt tài sản thiếu, BBL thay thế và lỗi liên kết tệp |
| unparsed_format_candidate | Tìm các kiểu harvarditem, reference hoặc danh sách item chưa nhận diện |
| version_mismatch | Kiểm tra độ bao phủ M1 trước khi tính tỷ lệ thành công M2 |
| source_bytes_per_version | Lập kế hoạch tài nguyên; code thống kê tex_bytes + bib_bytes, không phải toàn bộ archive |

Ngoài tỷ lệ, _stats trả n, min, median, mean, p90 và max. P90 của code là phần tử tại chỉ số min(n−1, int(0.9*n)) trên danh sách đã sắp, không phải percentile nội suy. Nêu đúng định nghĩa khi đối chiếu với Pandas/Numpy. Median và p90 giúp phân tích độ lệch của phân phối kích thước tệp mà mean có thể che khuất.

### 7.2.4. Kiểm tra định tính và giới hạn

select_samples dùng các quy tắc đại diện cho ca khó, giúp nhóm chọn version có cấu trúc bất thường để kiểm tra thủ công. Đây là purposive sampling phục vụ debugging, không phải mẫu ngẫu nhiên đại diện cho toàn corpus. Kết quả profiling chỉ phản ánh pattern được quan sát trong nguồn đã crawl; không dùng nó làm nhãn chính xác rằng một bài có/không có reference. Ví dụ BBL đã được M1 chuyển thành .bib có thể được đếm theo phần mở rộng đầu ra; nên kiểm tra source_assets_audit khi muốn nghiên cứu định dạng gốc.

## 7.3. Tái tạo profiling

Tại root repo code, dùng run M1 thực tế và danh sách ID của từng thành viên:

```bash
python -m m2.src.parsing.profiling scan --run-dir "$M1_RUN_DIR" --ids-file "$IDS_FILE" --label member --out profile-member.json
python -m m2.src.parsing.profiling merge --inputs profile-member.json --out-json profile-merged.json --out-md profile-merged.md
```

Khi tổng hợp toàn nhóm, truyền tất cả scan JSON tương ứng vào merge; công cụ báo các publication trùng và chỉ giữ range xuất hiện đầu tiên; label range trùng bị từ chối. Summary chung được tính lại từ các record giữ lại, không lấy trung bình giản đơn tỷ lệ của từng range. Cần kiểm tra lỗi scan, phạm vi ID và version mismatch trước khi diễn giải. Để Book tạo bảng và biểu đồ chi tiết, lưu bản tổng hợp đã kiểm tra dưới `book/data/m2_profiling.json` (định dạng có trường overall do merge sinh ra). Không thay thế số liệu chưa đo bằng 0.

```{code-cell} python
:tags: [remove-input]
import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

def locate(name):
    return next((p for p in [Path("data")/name, Path("../data")/name, Path("book/data")/name] if p.is_file()), None)

p = locate("m2_profiling.json")
if p:
    profile = json.loads(p.read_text(encoding="utf-8"))
    summary = profile["overall"]
    display(pd.DataFrame.from_dict(summary["rates"], orient="index"))
    for name in ("bib_format", "include_depth", "root_candidates"):
        dist = summary["distributions"][name]
        if dist and all(isinstance(v, (int,float)) for v in dist.values()):
            pd.Series(dist).plot.bar(title=name, ylabel="Số version", rot=30)
            plt.tight_layout()
            plt.show()
else:
    print("Chưa có artifact source profiling đầy đủ; không suy diễn phân phối cấu trúc nguồn từ số liệu QA.")
```

## 7.4. Vai trò của profiling đối với các bước tiếp theo

Profiling mô tả đầu vào và giúp chọn ưu tiên cho gathering, xử lý bibliography và recovery. Khi khảo sát các snapshot khác nhau, cần đối chiếu cùng dải ID và khóa (arxiv_id, version), ghi rõ mẫu số, phiên bản code và provenance. Source profiling không thay thế kiểm thử parser hoặc benchmark. Độ bao phủ, trạng thái parsing, lỗi/cảnh báo và thống kê dedup được trình bày tập trung tại [Chương 08 — Parsing Results & Data Quality](08_results_qa.md); thời gian, RAM và dung lượng được trình bày tại [Chương 09 — Performance Evaluation](09_performance.md). Chương này chỉ sinh bảng và biểu đồ profiling từ artifact m2_profiling.json khi có dữ liệu.
