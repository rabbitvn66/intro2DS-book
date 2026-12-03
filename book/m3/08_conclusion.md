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

## 8.2. Tổng hợp ý nghĩa của kết quả

Ba milestone giải quyết ba tầng vấn đề phụ thuộc lẫn nhau: độ bao phủ nguồn, chất lượng biểu diễn có cấu trúc và khả năng đối sánh tham chiếu. Dữ liệu thiếu ở M1 không thể được khôi phục chỉ bằng mô hình ở M3; lỗi extraction hoặc canonical key ở M2 có thể làm sai đầu vào matching; một ranking hợp lệ về schema chưa chứng minh ground truth đúng. Do đó cần đọc kết quả theo toàn bộ chuỗi thay vì chỉ nhìn vào điểm MRR.

Số liệu thu thập xem [M1 — Chương 05: Kết quả thu thập dữ liệu](../m1/05_results.md). Kết quả parsing, dedup và kiểm thử chất lượng xem [M2 — Chương 08: Parsing Results & Data Quality](../m2/08_results_qa.md), hiệu năng xem [M2 — Chương 09: Performance Evaluation](../m2/09_performance.md). Các kết quả baseline, so sánh model, ablation, mask ID và MRR@5 theo từng nhóm được tập trung tại [M3 — Chương 06: Experiments & Evaluation](06_evaluation.md). Tình trạng dataset công bố xem [Chương 07 — Final Dataset & Reproducibility](07_dataset.md).

Phần kết luận chỉ tổng hợp ý nghĩa của các kết quả đã được xác minh ở các chương trên, không tạo một bộ bảng hay biểu đồ thực nghiệm riêng. Hiện chưa có artifact M3 cuối trong Book, nên chưa khẳng định model thắng hoặc MRR cụ thể.

## 8.3. Hạn chế

Metadata Semantic Scholar có thể thiếu hoặc khác bibliography gốc; một citation đúng về học thuật nhưng không có candidate arXiv hợp lệ không thể được giải bằng mô hình hiện tại. Các trường title, author và year không đồng nhất gây khó cho luật auto và feature. Pseudo-label có thể thiên về trường hợp dễ nên điểm trên auto pool cần được diễn giải thận trọng.

Tích Descartes theo publication vẫn có chi phí tăng theo m × n, đặc biệt với bibliography dài. Việc khử trùng lặp và kiểm tra đầy đủ candidate matrix giúp tránh lặp dữ liệu hoặc đánh giá trên pool bị cắt sai, nhưng không loại bỏ chi phí tính feature.

Việc benchmark M2 trên Colab CPU và đánh giá M3 trên dữ liệu thực cần artifact đo độc lập. Test chức năng và validator schema không thay thế các phép đo thực nghiệm này.

## 8.4. Hướng đánh giá và cải tiến

Ưu tiên hoàn tất nhãn manual trên snapshot cuối, tăng độ bao phủ candidate, xử lý các ca metadata thiếu hoặc mơ hồ và giữ quy trình split nhất quán. Thảo luận phương pháp và số liệu đánh giá easy/hard, baseline, mask ID tại [Chương 06 — Experiments & Evaluation](06_evaluation.md); không tách thêm một mục thực nghiệm tại chương kết luận.

Sau khi xuất dataset, đối chiếu số dòng, shard, partition, candidate coverage và checker với manifest gốc, rồi kiểm tra viewer trên Hugging Face. Có thể nghiên cứu mở rộng candidate ngoài arXiv hoặc phương pháp semantic matching trong thí nghiệm riêng, với quy định external knowledge và schema phù hợp; không coi đây là phần đã triển khai.

Khi có kết quả thực nghiệm cuối, cập nhật phần tổng hợp bằng các nhận định rút ra từ chương Evaluation và dẫn chiếu tới kết quả đã xác minh ở đó. Poster nên ưu tiên những đóng góp có bằng chứng định lượng thay vì chỉ liệt kê các module đã viết.
