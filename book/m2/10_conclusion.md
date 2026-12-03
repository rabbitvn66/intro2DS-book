---
title: 10. Conclusion & Limitations
short_title: 10. Conclusion
label: m2-10-conclusion
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 10. Kết luận và giới hạn

## 10.1. Kết quả của luồng xử lý

Pipeline M2 xử lý theo publication, từ adapter M1 đến ba bảng `elements`, `hierarchy`, `bibtex`. Thu gom theo root và dependency giúp giới hạn nội dung ở các tệp đang tham gia tài liệu. Hợp nhất bibliography trước hierarchy cho phép dùng citation key thống nhất; element dedup dùng lại nội dung đã làm sạch qua các version, còn quan hệ cha–con vẫn lưu riêng theo version.

Các ca không có source, không xác định được root, dependency thiếu và điều kiện chưa giải được có trạng thái/diagnostics riêng. Thiết kế này giúp tách nội dung đã xử lý được khỏi phần còn bất định, thay vì coi mọi output có dòng dữ liệu là hoàn tất. Chi tiết triển khai được nối trong [pipeline.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m2/src/parsing/pipeline.py).

## 10.2. Bằng chứng định lượng và cách diễn giải

Bảng dưới được tính khi build từ pilot QA offline 60 publication. Các tỷ lệ `ok` và `ok + partial` được tách riêng: `partial` có thể còn nội dung dùng được nhưng không được gộp vào thành công hoàn toàn.

```{code-cell} python
:tags: [remove-input]
import json
from pathlib import Path
import pandas as pd
from IPython.display import display
for base in [Path.cwd(), *Path.cwd().parents]:
    data_dir = base / "data"
    if (data_dir / "m2_qa_report.json").is_file():
        break
else:
    raise FileNotFoundError("Thiếu book/data/m2_qa_report.json")
qa = json.loads((data_dir / "m2_qa_report.json").read_text(encoding="utf-8"))
counts = qa["versions"]["counts"]
status = counts["by_status"]
tex = counts["versions_with_tex"]
elements = qa["tables"]["element_dedup"]
bib = qa["tables"]["bibtex"]
rows = [
    ("Publication / version", f"{counts['publications']} / {counts['versions']}"),
    ("Version ok / partial / no_tex", f"{status['ok']} / {status['partial']} / {status['no_tex']}"),
    ("Ok trên version có TeX", f"{status['ok']}/{tex} ({status['ok']/tex:.2%})"),
    ("Ok + partial trên version có TeX", f"{status['ok']+status['partial']}/{tex} ({(status['ok']+status['partial'])/tex:.2%})"),
    ("Element không phải root: trước → sau dedup", f"{elements['non_root_occurrences']:,} → {elements['unique_non_root_elements']:,}"),
    ("BibTeX entry: trước → sau dedup", f"{bib['entries_before_dedup']:,} → {bib['entries_after_dedup']:,}"),
    ("Lỗi / cảnh báo validator của pilot", f"{qa['validation']['error_total']} / {qa['validation']['warning_total']}"),
]
display(pd.DataFrame(rows, columns=["Chỉ số của pilot", "Giá trị"]).style.hide(axis="index"))
```

Pilot cho thấy pipeline tạo được bảng có cấu trúc và validator không ghi lỗi trong phạm vi mẫu này. Kết quả không tương đương kiểm chứng thủ công toàn văn: một cây hợp lệ vẫn có thể thiếu nội dung do nguồn hoặc macro không được hỗ trợ. `no_tex` vẫn nằm trong 94 version quan sát, không biến mất khỏi coverage.

Tập 5.000 publication của `24120058` trong [profiling](07_profiling.md) có phạm vi snapshot riêng: các bộ đếm xử lý và kết quả validator của nó không thay thế số liệu pilot hay đại diện cho cả bốn range. Chẳng hạn `multi_parent` và `duplicate_edge` trong snapshot là các vấn đề cấu trúc cần đối chiếu theo chính version, không phải chỉ là tiết kiệm dung lượng do dedup. Final checker yêu cầu mỗi node không phải root có đúng một parent phân biệt trong một version.

## 10.3. Các giới hạn ảnh hưởng dữ liệu

| Ca xử lý | Cách hệ thống biểu diễn | Hệ quả cần đọc đúng |
|---|---|---|
| PDF-only hoặc nguồn `/src/` 404 xác nhận | Version rỗng, provenance phân biệt nguyên nhân | Không có element không có nghĩa parser bỏ quên version |
| Nhiều root hợp lệ | Evidence review; root choice phải có lý do và khớp asset | Không thể suy root đúng chỉ từ tên file |
| Macro/conditionals ngoài tập hỗ trợ | Giữ chẩn đoán; tách phần active và phần chưa giải | Thu gom tĩnh không bảo đảm tương đương TeX engine |
| Dependency/bibliography thiếu | Giữ nội dung dùng được và diagnostics | Số entry thấp có thể do nguồn thiếu, không chỉ do dedup |
| Metadata/key bibliography mâu thuẫn | Hợp nhất theo policy, lưu trường hợp cần review | Không suy mọi trường hợp gần giống đều là cùng công trình |
| Nội dung trùng nhưng vị trí khác | Dùng element chung; kiểm tra cạnh trong từng version | Dedup không cho phép tạo nhiều parent cho cùng node trong một version |

## 10.4. Điều kiện dùng đầu ra cho matching

M3 cần snapshot BibTeX nhất quán với nhãn manual và candidate catalog M1. Vì vậy mỗi bản bàn giao cần giữ checksum, phạm vi ID, trạng thái version và kết quả QA. Khi citation key/title thay đổi, phải đối chiếu nhãn theo nội dung thay vì ghép lại chỉ bằng key. BibTeX entry chưa tìm được candidate không tự trở thành nhãn âm.

Đánh giá M2 đầy đủ cần đồng thời có coverage từng version, bộ đếm trước/sau dedup và benchmark parser trên Colab CPU. Trong tệp pilot, `benchmark.available` là false; không suy wall time hoặc RAM parser từ số dòng bảng hay số đo M1. Thống kê và hiệu năng thuộc [chương 8](08_results_qa.md) và [chương 9](09_performance.md). Các giới hạn trên xác định phạm vi sử dụng của dữ liệu, không phủ nhận những phần có cấu trúc và provenance có thể kiểm tra được.
