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

### 8.2.1. Đối chiếu với kết quả lịch sử của thành viên

Ngoài pilot, snapshot 5.000 publication của 24120058 trong Book cho thấy pipeline từng xử lý 8.125 version; 7.366 version có trạng thái parsed trong state cũ. Bảng dưới đây được sinh từ tổng hợp có provenance, không phải dữ liệu cuối M3.

```{code-cell} python
:tags: [remove-input]
import json
from pathlib import Path
import pandas as pd
from IPython.display import display

p = next((p for p in [Path("data/m2_24120058_historical.json"), Path("../data/m2_24120058_historical.json"), Path("book/data/m2_24120058_historical.json")] if p.is_file()), None)
if p:
    h = json.loads(p.read_text(encoding="utf-8"))
    s = h["sums"]
    rows = [("BibTeX", s["bib_before"], s["bib_after"]), ("Elements",s["elements_before"],s["elements_after"])]
    df = pd.DataFrame(rows, columns=["Đối tượng","Trước","Sau"])
    df["Giảm (%)"] = (100*(1-df["Sau"]/df["Trước"])).round(2)
    display(df)
    cov = h["validation"]["citation_coverage"]
    print(f"Citation coverage: {cov['numerator']:,}/{cov['denominator']:,} ({100*cov['value']:.2f}%) — validator cũ.")
else:
    print("Chưa có snapshot lịch sử.")
```

Các kết quả này phản ánh quy mô xử lý và khả năng giảm dư thừa của lượt cũ. Tuy nhiên validation cũ ghi nhận 94.135 cảnh báo, gồm 46.937 cite_key_missing, 21.177 duplicate_edge, 26.020 multi_parent và một reference_heading. Không thể coi các cảnh báo này là đã được khắc phục trên toàn bộ corpus chỉ vì code hiện tại có regression tests hoặc checker nghiêm ngặt hơn. Đây là lý do phải tách bằng chứng lịch sử, pilot sau cải tiến và kết quả final.

### 8.2.2. Trạng thái bằng chứng và kết luận được phép

| Câu hỏi nghiên cứu | Bằng chứng hiện có | Kết luận hiện tại |
| --- | --- | --- |
| Có giảm trùng bibliography không? | Pilot và snapshot M2 cũ có số trước/sau | Có giảm số lượng; cần kiểm tra false merge |
| Có bảo toàn cây qua version không? | Chính sách occurrence pool, graph validator và test trong code | Có cơ chế bảo vệ; cần QA corpus cuối |
| Feature nào hiệu quả nhất? | Công thức và công cụ feature_analysis | Chưa đủ số liệu train thực để kết luận |
| Model nào đạt MRR cao nhất? | Thiết kế CV, baseline, LR và LightGBM | Chưa có metrics của corpus cuối |
| Dataset cuối hợp lệ? | Schema, export pipeline và checker | Chưa có artifact final/link đã xác minh |

Phân tích này tránh suy luận từ test tổng hợp sang dữ liệu thật. Các phép đo MRR, số lượng nhãn và CI phải đến từ cùng một lượt chạy, sau khi M1/M2 và fingerprint được chốt.

## 8.3. Hạn chế

Metadata Semantic Scholar có thể thiếu hoặc khác bibliography gốc; một citation đúng về học thuật nhưng không có candidate arXiv hợp lệ không thể được giải bằng mô hình hiện tại. Các trường title, author và year không đồng nhất gây khó cho luật auto và feature. Pseudo-label có thể thiên về trường hợp dễ nên điểm trên auto pool cần được diễn giải thận trọng.

Tích Descartes theo publication vẫn có chi phí tăng theo m × n, đặc biệt với bibliography dài. Việc khử trùng lặp và kiểm tra đầy đủ candidate matrix giúp tránh lặp dữ liệu hoặc đánh giá trên pool bị cắt sai, nhưng không loại bỏ chi phí tính feature.

Việc benchmark M2 trên Colab CPU và đánh giá M3 trên dữ liệu thực cần artifact đo độc lập. Test chức năng và validator schema không thay thế các phép đo thực nghiệm này.

## 8.4. Hướng đánh giá và cải tiến

Ưu tiên hoàn tất nhãn manual trên snapshot cuối, báo số cặp theo publication, owner và mức độ khó. Dùng cùng split để so sánh baseline và các mô hình; trình bày MRR@5 toàn test cùng manual/auto, và easy/hard khi đủ metadata. Thí nghiệm mask ID giúp đánh giá mức phụ thuộc vào định danh trực tiếp, nhưng cần giữ kết quả không mask làm chính.

Sau khi xuất dataset, đối chiếu số dòng, shard, partition, candidate coverage và checker với manifest gốc, rồi kiểm tra viewer trên Hugging Face. Có thể nghiên cứu mở rộng candidate ngoài arXiv hoặc phương pháp semantic matching trong thí nghiệm riêng, với quy định external knowledge và schema phù hợp; không coi đây là phần đã triển khai.

Khi có kết quả thực nghiệm cuối, cập nhật kết luận bằng số liệu từ cùng một run đã xác minh, nêu rõ tập dữ liệu, mẫu số, model được chọn, hạn chế và link dataset. Poster nên ưu tiên những đóng góp có bằng chứng định lượng thay vì chỉ liệt kê các module đã viết.

## 8.5. Phân tích lỗi theo chuỗi nguyên nhân

Một matching error có thể bắt nguồn từ nhiều công đoạn, không chỉ từ model:

| Nhóm lỗi | Biểu hiện | Cách phân tích |
| --- | --- | --- |
| Candidate coverage | Reference đúng không có trong R_p | Đối chiếu metadata M1 và candidate catalog; ranking không thể khôi phục candidate không tồn tại |
| Bibliography extraction | Title sai/thiếu, tác giả thiếu, key không resolve | Đối chiếu TeX/BibTeX/BBL gốc, diagnostics M2 |
| Identity merge | Hai công trình bị gộp hoặc một công trình bị tách nhiều key | Review cluster, DOI/arXiv ID và mapping theo version |
| Labeling | Nhãn sai hoặc không nhất quán với snapshot | Kiểm tra fingerprint, evidence và review manual |
| Feature ambiguity | Nhiều candidate có title/author tương tự | Xem score, title margin, year/identifier và các ca hard |
| Ranking | Ground truth tồn tại nhưng ngoài top-5 | So sánh rank, baseline và model trên cùng candidate pool |

Các trường hợp easy thường có bằng chứng trực tiếp hoặc metadata rõ; hard có thể thiếu title, khác định dạng tên hoặc nhiều candidate gần nhau. Đây là mô tả các dạng khó, không tự động gán difficulty nếu chưa review. Khi phân tích MRR riêng easy/hard, cần nêu số lượng từng nhóm và không dùng các ca test để chọn threshold, feature hay hyperparameter.

## 8.6. Kết luận thực nghiệm M3 cần hoàn thiện

Sau khi run cuối có artifacts đã xác minh, phần kết luận nên trả lời theo trình tự: candidate pool và Q có đủ hay không; random/title baseline đạt bao nhiêu; model được chọn theo CV; chênh lệch MRR@5 valid/test; manual so với auto; easy so với hard; thay đổi khi mask ID; sau cùng là ý nghĩa, CI và giới hạn. Nếu LightGBM không khả dụng hoặc một mức mask bị skip, phải ghi nguyên nhân thay vì xem kết quả thiếu là 0.

Các nguồn cần lấy: metrics.json (model cuối, train_counts, valid/test, scope), experiments.json (data_summary, candidate_distribution, baseline, ablation, mask, by_difficulty), manifest.json (checksum và commit) và báo cáo export. Tất cả số liệu phải thuộc cùng snapshot; một lần rerun M2 có thể làm thay đổi citation key, số entry, labels và cả MRR. Đó là lý do quy trình provenance đóng vai trò thiết yếu, không chỉ là bước hành chính cuối.

Về phương pháp, điểm nổi bật của pipeline là kết hợp xử lý ngôn ngữ học thuật có cấu trúc, quy tắc identity thận trọng, supervised ranking cục bộ và contract dữ liệu xuyên ba milestone. Về kết quả, những gì đã được xác minh tại thời điểm viết là số liệu M2 lịch sử và pilot; chất lượng M3 cuối vẫn cần được chứng minh bằng artifact thực nghiệm. Phần này sẽ là cơ sở để nhóm tổng hợp các kết quả được kiểm chứng vào README và poster A2 theo yêu cầu môn học.
