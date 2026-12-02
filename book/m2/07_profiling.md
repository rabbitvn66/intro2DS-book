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

## 7.3. Tái tạo profiling

Tại root repo code, dùng run M1 thực tế và danh sách ID của từng thành viên:

```bash
python -m m2.src.parsing.profiling scan --run-dir "$M1_RUN_DIR" --ids-file "$IDS_FILE" --label member --out profile-member.json
python -m m2.src.parsing.profiling merge --inputs profile-member.json --out-json profile-merged.json --out-md profile-merged.md
```

Khi tổng hợp toàn nhóm, truyền tất cả scan JSON tương ứng vào merge; công cụ báo các publication trùng. Cần kiểm tra lỗi scan, phạm vi ID và version mismatch trước khi diễn giải. Để Book tạo bảng và biểu đồ chi tiết, lưu bản tổng hợp đã kiểm tra dưới `book/data/m2_profiling.json` (định dạng có trường overall do merge sinh ra). Không thay thế số liệu chưa đo bằng 0.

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
    print("Chưa có artifact profiling đầy đủ; bên dưới chỉ là QA pilot, không phải phân phối cấu trúc nguồn.")
```

## 7.4. Dữ liệu hiện có và giới hạn

```{code-cell} python
:tags: [remove-input]
p = locate("m2_qa_report.json")
if p:
    qa = json.loads(p.read_text(encoding="utf-8"))
    print(qa.get("scope", ""))
    counts = qa["versions"]["counts"]
    display(pd.DataFrame({"Chỉ số": ["Publication", "Version", "Version có TeX"],
                          "Số lượng": [counts["publications"], counts["versions"], counts["versions_with_tex"]]}))
    status = pd.Series(counts["by_status"])
    status.plot.bar(rot=0, ylabel="Số version", title="Trạng thái xử lý M2")
    plt.tight_layout()
    plt.show()
else:
    print("Chưa có snapshot QA.")
```

Pilot hiện có 93/94 version có TeX (98,94%); 72 version ok và 21 partial, một no_tex. Partial không đồng nghĩa với lỗi hoàn toàn: nó cho biết đầu ra cần được xem cùng chẩn đoán. Không thể suy ra phân phối root, BBL hay include từ các số đếm QA này. Snapshot chưa có benchmark Colab CPU và chưa phải khảo sát toàn bộ corpus.

Kết quả profiling giúp ưu tiên xử lý multi-file, BBL và các trường hợp thiếu nguồn; kết quả QA sau parsing giúp kiểm tra liệu những ưu tiên đó có cải thiện dữ liệu đầu ra hay không. Cần chạy cùng một phạm vi và giữ provenance khi so sánh các lần cải tiến.
