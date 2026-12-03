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

Các cơ chế xử lý và kiểm tra đầu vào của nhóm gồm:

- Đọc các định dạng bibliography được hỗ trợ và ghi chẩn đoán cho nguồn chưa diễn giải đầy đủ trước matching.
- Dùng gate định danh/metadata để hạn chế rủi ro gộp nhầm; ánh xạ citation key theo version. Mức giảm false merge cần đánh giá độc lập, không suy từ việc có các gate này.
- Chia tập theo publication để các cặp thuộc cùng một bài không nằm ở nhiều partition; giữ manual/auto registry tách rời.
- Loại chẩn đoán auto rule khỏi feature model tránh đưa trực tiếp quyết định sinh pseudo-label vào đầu vào huấn luyện.
- Kiểm tra checksum xuyên suốt và kiểm định sáu bảng giúp phát hiện sự không nhất quán giữa các lượt chạy.

## 8.2. Tổng hợp ý nghĩa của kết quả

Ba milestone giải quyết ba tầng vấn đề phụ thuộc lẫn nhau: độ bao phủ nguồn, chất lượng biểu diễn có cấu trúc và khả năng đối sánh tham chiếu. Dữ liệu thiếu ở M1 không thể được khôi phục chỉ bằng mô hình ở M3; lỗi extraction hoặc canonical key ở M2 có thể làm sai đầu vào matching; một ranking hợp lệ về schema chưa chứng minh ground truth đúng. Do đó cần đọc kết quả theo toàn bộ chuỗi thay vì chỉ nhìn vào điểm MRR.

Số liệu thu thập xem [M1 — Chương 05: Kết quả thu thập dữ liệu](../m1/05_results.md). Kết quả parsing, dedup và kiểm thử chất lượng xem [M2 — Chương 08: Parsing Results & Data Quality](../m2/08_results_qa.md), hiệu năng xem [M2 — Chương 09: Performance Evaluation](../m2/09_performance.md). Các kết quả baseline, so sánh model, ablation, mask ID và MRR@5 theo từng nhóm được tập trung tại [M3 — Chương 06: Experiments & Evaluation](06_evaluation.md). Tình trạng dataset công bố xem [Chương 07 — Final Dataset & Reproducibility](07_dataset.md).

Kết quả replay rule trên manual ở [chương gán nhãn](03_labelling.md) chỉ đánh giá rule trên phạm vi manual đó. Nó không thay thế MRR@5 của model, chất lượng toàn auto pool hoặc kiểm định dataset xuất cuối. Các nhận định về model và đóng góp của feature cần artifact đánh giá tương ứng; không suy từ việc code đã hỗ trợ train, masking hoặc ablation.

## 8.3. Hạn chế

Metadata Semantic Scholar có thể thiếu hoặc khác bibliography gốc; một citation đúng về học thuật nhưng không có candidate arXiv hợp lệ không thể được giải bằng mô hình hiện tại. Các trường title, author và year không đồng nhất gây khó cho luật auto và feature. Pseudo-label có thể thiên về trường hợp dễ nên điểm trên auto pool cần được diễn giải thận trọng.

Tích Descartes theo publication vẫn có chi phí tăng theo m × n, đặc biệt với bibliography dài. Việc khử trùng lặp và kiểm tra đầy đủ candidate matrix giúp tránh lặp dữ liệu hoặc đánh giá trên pool bị cắt sai, nhưng không loại bỏ chi phí tính feature.

Việc benchmark M2 trên Colab CPU và đánh giá M3 trên dữ liệu thực cần artifact đo độc lập. Test chức năng và validator schema không thay thế các phép đo thực nghiệm này.

## 8.4. Điều kiện sử dụng và bàn giao

Nhãn manual phải khớp entry và candidate catalog của snapshot đưa vào model. Entry thiếu bằng chứng không tự trở thành mẫu âm; candidate vắng trong catalog không thể được khôi phục chỉ bằng xếp hạng. Registry và split cần đi cùng checksum để phạm vi train/valid/test không thay đổi giữa các bước.

Quy trình xuất đối chiếu số dòng, shard, partition, candidate coverage và checker với manifest. Dataset công bố phải được xác minh riêng; preview hoặc validator schema đạt không chứng minh nhãn/dự đoán đúng về ngữ nghĩa. Luồng hiện tại dùng candidate arXiv của chính publication; các phương án mở rộng candidate hoặc semantic matching nằm ngoài phạm vi xử lý được mô tả ở đây.

Các so sánh model, baseline, ablation và masking phải dùng cùng định nghĩa query, candidate pool và split tương ứng. Kết luận về cải thiện chỉ áp dụng trong phạm vi đối chứng và mẫu đánh giá thực có, không đồng nhất độ khớp của pseudo-label với khả năng tổng quát hóa của model.
