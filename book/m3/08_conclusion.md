---
title: 8. Conclusion & Key Findings
short_title: 08. Conclusion
label: m3-08-conclusion
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 8. Conclusion & Key Findings

## 8.1. Tổng kết pipeline

Dự án triển khai một chuỗi xử lý từ mã nguồn học thuật đến dữ liệu có cấu trúc và bài toán entity resolution. M1 cung cấp metadata, nguồn LaTeX theo version và reference metadata. M2 tái tạo compilation path, phân tích hierarchy, chuẩn hóa nội dung và hợp nhất bibliography. M3 sử dụng BibTeX và reference pool của từng publication để tạo cặp, gán nhãn, huấn luyện mô hình và xếp hạng.

Các quyết định thiết kế liên kết trực tiếp với chất lượng downstream:

- Giữ nhiều định dạng bibliography và hòa giải nguồn giúp giảm mất entry trước matching.
- Dedup theo bằng chứng định danh và metadata, kết hợp ánh xạ key theo version, giúp tránh gộp nhầm và giữ tính nhất quán của citation.
- Chia tập theo publication và tách manual/auto registry giảm rò rỉ do các cặp thuộc cùng một bài.
- Loại chẩn đoán auto rule khỏi feature model tránh đưa trực tiếp quyết định sinh pseudo-label vào đầu vào huấn luyện.
- Kiểm tra checksum xuyên suốt và kiểm định sáu bảng giúp phát hiện sự không nhất quán giữa các lượt chạy.

## 8.2. Những gì dữ liệu hiện tại chứng minh

Snapshot QA M2 trong Book ghi nhận pilot offline 60 publication, 94 version, trong đó 93 version có TeX. Số entry bibliography giảm từ 6.633 xuống 4.582 sau dedup. Đây là bằng chứng về khả năng giảm dư thừa trên phạm vi pilot; không phải phép đo precision/recall dedup hoặc chất lượng matching.

```{code-cell} python
:tags: [remove-input]
import json
from pathlib import Path
import pandas as pd
from IPython.display import display

paths = [Path("data/m2_qa_report.json"), Path("../data/m2_qa_report.json"), Path("book/data/m2_qa_report.json")]
p = next((p for p in paths if p.is_file()), None)
if p:
    qa = json.loads(p.read_text(encoding="utf-8"))
    b = qa["tables"]["bibtex"]
    e = qa["tables"]["element_dedup"]
    rows = [("BibTeX", b["entries_before_dedup"], b["entries_after_dedup"]),
            ("Non-root elements", e["non_root_occurrences"], e["unique_non_root_elements"])]
    df = pd.DataFrame(rows, columns=["Đối tượng", "Trước", "Sau"])
    df["Giảm (%)"] = ((df["Trước"]-df["Sau"])/df["Trước"].where(df["Trước"]!=0)*100).round(2)
    print(qa.get("scope", ""))
    display(df)
else:
    print("Chưa có snapshot QA M2.")
```

Repo code có các thí nghiệm Logistic Regression, LightGBM Ranker và đánh giá MRR@5. Tuy nhiên, [EXPERIMENTS.md](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/docs/EXPERIMENTS.md) phân biệt rõ các ví dụ test tổng hợp với kết quả trên corpus thật. Tại snapshot Book đang viết chưa có metrics.json, experiments.json hoặc kết quả Hugging Face final được xác minh. Vì vậy chưa thể kết luận model nào tốt nhất, MRR test đạt bao nhiêu hoặc mức độ cải thiện khi thêm feature.

## 8.3. Hạn chế

Metadata Semantic Scholar có thể thiếu hoặc khác bibliography gốc; một citation đúng về học thuật nhưng không có candidate arXiv hợp lệ không thể được giải bằng mô hình hiện tại. Các trường title, author và year không đồng nhất gây khó cho luật auto và feature. Pseudo-label có thể thiên về trường hợp dễ nên điểm trên auto pool cần được diễn giải thận trọng.

Tích Descartes theo publication vẫn có chi phí tăng theo m × n, đặc biệt với bibliography dài. Việc khử trùng lặp và kiểm tra đầy đủ candidate matrix giúp tránh lặp dữ liệu hoặc đánh giá trên pool bị cắt sai, nhưng không loại bỏ chi phí tính feature.

Việc benchmark M2 trên Colab CPU và đánh giá M3 trên dữ liệu thực cần artifact đo độc lập. Test chức năng và validator schema không thay thế các phép đo thực nghiệm này.

## 8.4. Hướng đánh giá và cải tiến

Ưu tiên hoàn tất nhãn manual trên snapshot cuối, báo số cặp theo publication, owner và mức độ khó. Dùng cùng split để so sánh baseline và các mô hình; trình bày MRR@5 toàn test cùng manual/auto, và easy/hard khi đủ metadata. Thí nghiệm mask ID giúp đánh giá mức phụ thuộc vào định danh trực tiếp, nhưng cần giữ kết quả không mask làm chính.

Sau khi xuất dataset, đối chiếu số dòng, shard, partition, candidate coverage và checker với manifest gốc, rồi kiểm tra viewer trên Hugging Face. Có thể nghiên cứu mở rộng candidate ngoài arXiv hoặc phương pháp semantic matching trong thí nghiệm riêng, với quy định external knowledge và schema phù hợp; không coi đây là phần đã triển khai.

Khi có kết quả thực nghiệm cuối, cập nhật kết luận bằng số liệu từ cùng một run đã xác minh, nêu rõ tập dữ liệu, mẫu số, model được chọn, hạn chế và link dataset. Poster nên ưu tiên những đóng góp có bằng chứng định lượng thay vì chỉ liệt kê các module đã viết.
