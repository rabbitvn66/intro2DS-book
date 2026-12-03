---
title: Tổng quan
---

# arXiv Project — Nhóm 5 (intro2DS)

Báo cáo Jupyter Book cho đồ án môn học **Nhập môn Khoa học Dữ liệu** (Introduction to Data Science), trình bày luồng xử lý từ thu thập nguồn đến dữ liệu có cấu trúc và đối sánh tham chiếu. Mô tả triển khai được phân biệt với phạm vi dữ liệu và kết quả thực nghiệm của từng snapshot.

| Milestone | Nội dung chính | Phạm vi đầu ra |
|:--|:--|:--|
| [Milestone 1](#m1-01-overview) | **Data Crawling**: khám phá các version, tải và bảo toàn nguồn, thu thập metadata trích dẫn. | Corpus, trạng thái công đoạn, audit và provenance theo snapshot |
| [Milestone 2](#m2-index) | **Data Parsing**: thu gom nguồn, dựng hierarchy, chuẩn hóa và khử trùng lặp. | `elements`, `hierarchy`, `bibtex` cùng coverage/diagnostics |
| [Milestone 3](#m3-index) | **Reference Matching & Dataset**: tạo ứng viên, gán nhãn, chia tập, xếp hạng và xuất dữ liệu. | [Report model, CV/MRR@5, baseline, ablation và masking](m3/06_evaluation.md); [dataset công bố](m3/07_dataset.md) cần evidence xuất và kiểm định riêng |

---

## Thông tin Dự án và Thành viên
- **Kho lưu trữ mã nguồn:** [https://github.com/qaztyhn/intro2DS](https://github.com/qaztyhn/intro2DS)
- **Danh sách thành viên nhóm:**
  - `24120027` – **Lý Ngọc Châu**
  - `24120046` – **Nguyễn Hà Minh Hiền**
  - `24120058` – **Nguyễn Lưu Hương**
  - `24120085` – **Lê Nguyễn Thuỳ Linh**

---

