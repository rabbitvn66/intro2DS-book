---
title: 1. Problem Definition & Pipeline Overview
short_title: 01. M3 Overview
label: m3-index
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 1. Problem Definition & Pipeline Overview

## 1.1. Định nghĩa bài toán

Milestone 3 liên kết bibliography đã chuẩn hóa từ M2 với metadata tài liệu tham khảo do M1 thu thập từ Semantic Scholar. Hai nguồn không hoàn toàn tương đương: một bên là entry do tác giả khai báo, có thể thiếu title, sai năm, viết tắt tên hoặc thay đổi citation key; bên kia là metadata đã được lập chỉ mục, có thể thiếu bài hoặc thiếu arXiv ID.

Nhóm chọn bài toán supervised learning trên cặp entry–reference, sau đó xếp hạng ứng viên cho từng entry. Với publication p có m entry BibTeX và n reference mang arXiv ID, tập ứng viên là tích Descartes gồm m × n cặp trong chính publication p. Không tìm ứng viên từ toàn bộ corpus vì điều đó làm thay đổi bài toán và tăng chi phí không cần thiết.

Một query được định danh bởi (arxiv_id, citation_key), một candidate bởi ref_arxiv_id; khóa cặp gồm cả ba trường. Nhãn dương chỉ ra reference đúng. Khi đã có nhãn dương cho query, những candidate khác là âm; query chưa xác nhận không tự động trở thành tập mẫu âm để train.

## 1.2. Luồng dữ liệu

```{mermaid}
flowchart TD
  A[M1 papers và references] --> C[Catalog và queries]
  B[M2 bibtex] --> C
  C --> D[Pairing và features]
  D --> E[Manual và automatic labels]
  E --> F[Publication-level splits]
  D --> G[Prepare model input]
  F --> G
  G --> H[Train và rank top-5]
  H --> I[MRR@5 và phân tích]
  H --> J[Export dataset]
  A --> J
  B --> J
  K[M2 elements và hierarchy] --> J
```

1. Catalog chuẩn hóa ID, metadata và tập reference của từng bài, đồng thời theo dõi crawl status và số candidate.
2. Pairing tạo các cặp và đặc trưng so sánh title, author, year, identifier. Những trường chẩn đoán luật auto được giữ riêng, không làm feature huấn luyện.
3. Manual labels được kiểm tra theo snapshot BibTeX, fingerprint và candidate pool. Auto labels được tạo bằng luật cố định `auto_rule_v8`, trước huấn luyện.
4. Chia train, valid, test theo publication trên toàn nhóm; manual và auto registries tách rời.
5. Chuẩn bị model input, kiểm tra tính đầy đủ của candidate matrix, train Logistic Regression hoặc LightGBM Ranker, chọn theo validation rồi báo test.
6. Xếp hạng tối đa năm reference cho mỗi query, tính MRR@5, sau đó xuất sáu bảng Parquet theo dải ID từng thành viên.

Nguồn: [inputs.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/inputs.py), [pairing.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/pairing.py), [labeling.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/labeling.py), [model.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/model.py), [pipeline.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/pipeline.py).

## 1.3. Ràng buộc thiết kế

Theo đề và giải đáp của giảng viên được nhóm ghi lại trong [REQUIREMENTS.md](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/docs/REQUIREMENTS.md), mỗi thành viên cần tối thiểu năm publication manual, mỗi bài tối thiểu 20 cặp match, tổng ít nhất 100 cặp; auto pool đạt ít nhất 10% số publication ngoài manual. Entry không tìm được match không thuộc Q đánh giá. Một publication manual và một auto được chọn cho mỗi tập valid và test theo chiến lược split của đề; các publication còn lại thuộc train.

Nhóm giữ bài toán chính arXiv-only và sử dụng dữ liệu cục bộ ở bước matching; không bổ sung pretrained model hay truy vấn API bên ngoài để tạo feature. Thí nghiệm che identifier là phân tích phụ nhằm đo mức phụ thuộc vào tín hiệu ID, không thay thế kết quả chính không mask.

## 1.4. Tiêu chí đánh giá

Với Q là tập entry có nhãn trong test, điểm được tính:

$$
\operatorname{MRR@5}=\frac{1}{|Q|}\sum_{q\in Q} RR_5(q),
\qquad
RR_5(q)=\begin{cases}1/r_q & r_q\leq 5,\\0 & \text{otherwise.}\end{cases}
$$

Trong đó r là thứ hạng của reference đúng. MRR phản ánh cả khả năng tìm đúng ứng viên và chất lượng thứ tự xếp hạng. Điểm manual và auto nên được đọc riêng cùng số query; nhãn auto là pseudo-label và không thay thế kiểm chứng độc lập bằng nhãn người.

Chương này trình bày thiết kế đã hiện thực trong repo code; chưa công bố điểm thực nghiệm M3 vì Book hiện chưa chứa artifact model trên corpus thật. Các chương tiếp theo mô tả chi tiết preprocessing, labeling, features, modeling và evaluation. Phần M3 trong Book là tài liệu bổ sung; theo Q&A STT 10, sản phẩm đánh giá chính thức vẫn là README, dataset và poster theo yêu cầu.
