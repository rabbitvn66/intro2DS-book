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

### 1.1.1. Mô hình hóa toán học

Ký hiệu B_p là tập entry BibTeX của bài p và R_p là tập reference có arXiv ID sau hợp nhất. Tập cặp:

$
\mathcal{C}_p=B_p\times R_p,\qquad |\mathcal{C}_p|=m_pn_p.
$

Một hàm đặc trưng $\phi(b,r)$ biểu diễn độ tương đồng của entry b và reference r. Mô hình học hàm điểm $s(b,r)=f(\phi(b,r))$. Với mỗi b, sắp xếp các r trong R_p theo điểm giảm dần, lấy tối đa năm ID. Đây là cách kết hợp classification trên cặp và learning-to-rank; đầu ra yêu cầu thứ tự, không chỉ nhãn yes/no.

Ví dụ minh họa một bài có 3 entry và 4 reference. Entry A xác nhận khớp r2, entry B khớp r4, entry C chưa tìm được reference đúng.

| Entry | r1 | r2 | r3 | r4 | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| A | 0 | 1 | 0 | 0 | Có nhãn |
| B | 0 | 0 | 0 | 1 | Có nhãn |
| C | ? | ? | ? | ? | Chưa có nhãn |

Pairing tạo đủ 12 cặp. Tập học từ A và B có 2 mẫu dương và 6 mẫu âm; C không sinh mẫu train âm chỉ vì chưa xác nhận. Khi export all_entries, cả C vẫn nhận kết quả ranking, ground truth null. Cách biểu diễn này bám theo giải đáp Q&A M3 về Q là các cặp match đã xác nhận.

### 1.1.2. Độ phức tạp và tính mất cân bằng

Tổng số cặp của nhóm publication được chọn là $\sum_p m_p n_p$, không phải tích giữa tổng số entry và tổng số reference toàn nhóm. Nếu một bài có 100 entry và 40 candidate, chỉ riêng bài đó cần 4.000 cặp. Với một query có nhãn và n candidate, số mẫu âm là n−1, nên classification thường mất cân bằng. Logistic Regression của nhóm dùng class_weight=balanced; LightGBM Ranker học theo nhóm query. Cả hai đều phải kiểm tra candidate matrix đầy đủ trước khi huấn luyện để không vô tình bỏ các đối thủ khó.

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
5. Chuẩn bị model input, kiểm tra tính đầy đủ của candidate matrix, train Logistic Regression hoặc LightGBM Ranker, chọn bằng cross-validation ở cấp publication chỉ trên tập train rồi báo valid/test.
6. Xếp hạng tối đa năm reference cho mỗi query, tính MRR@5, sau đó xuất sáu bảng Parquet theo dải ID từng thành viên.

Nguồn: [inputs.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/inputs.py), [pairing.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/pairing.py), [labeling.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/labeling.py), [model.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/model.py), [pipeline.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/pipeline.py).

### 1.2.1. Contract giữa các công đoạn

| Công đoạn | Đầu vào chính | Đầu ra chính | Kiểm tra |
| --- | --- | --- | --- |
| Catalog | M1, BibTeX, assignments | papers, references, crawl_status, queries | Chuẩn hóa ID, dedup references, candidate count |
| Pairing | Catalog, BibTeX snapshot | pairs, manifest | Tập ứng viên trong từng publication; checksum M2 |
| Labeling | Pairs, BibTeX, CSV đã review, registries | labels, splits, label metadata | Fingerprint, quota, owner, full candidate matrix |
| Prepare input | Pairing và labeling đã xác minh | pairs/queries theo splits, labels, registries, manifest | Không dựng lại registry từ các dòng labels |
| Model | Input đã chuẩn bị | predictions, metrics, experiments, manifest | Train-only CV, top-5, MRR, checksum |
| Export | M1, M2 và model/labeling đã xác minh | Sáu config Parquet | Schema, FK, phạm vi owner, coverage |

Catalog giữ crawl status riêng: nguồn references thiếu hoặc crawl failed không đồng nghĩa tập reference rỗng hợp lệ. Reference dedup hợp nhất các field bổ sung cho cùng (arxiv_id, ref_arxiv_id). Pairing cần biết số reference kỳ vọng độc lập từ catalog để xác minh đủ mọi candidate, không chỉ nhìn vào các cặp còn sót.

### 1.2.2. Tại sao nhóm kết hợp nhiều tín hiệu?

Title có thể bị cắt, đổi hoa thường, dấu cách hoặc ký hiệu LaTeX. Một điểm title similarity duy nhất không đủ phân biệt hai bài cùng chủ đề. Theo [FEATURES.md](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/docs/FEATURES.md), nhóm bổ sung token-set, partial, compact, token Jaccard, char trigram và length ratio; tác giả được so sánh qua họ đầu/cuối, overlap và chênh lệch số lượng; năm là hiệu tuyệt đối; arxiv_id_match chỉ có giá trị khi trích được ID. Các feature tương đối như title rank, gap tới điểm cao nhất và margin giúp model xét candidate trong bối cảnh các đối thủ cùng query. Giá trị thiếu được giữ null hoặc feature missing riêng thay vì gán điểm giống nhau với mismatch.

Mô hình Logistic Regression thực hiện median imputation, standard scaling và class weighting; LightGBM Ranker sử dụng objective lambdarank và group size theo query. Cột ground truth, partition, owner, label_source và toàn bộ tiền tố auto_ không được đưa vào feature. Với nhãn auto, đây là một biện pháp chống leakage trực tiếp; vẫn cần đánh giá nhãn manual độc lập vì một phần tín hiệu metadata được dùng cả trong luật auto và model.

### 1.2.3. Quy trình chọn model thực tế

Code [experiments.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/experiments.py) làm CV ở cấp publication trong tập train, tối đa năm fold, yêu cầu đủ paper có nhãn để các fold huấn luyện có cả hai lớp. Điều này khác với việc chia ngẫu nhiên từng pair hoặc chọn model trực tiếp bằng test. Các hyperparameter được đánh giá trên các publication train giữ lại theo fold; [run_tv3.py](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/src/run_tv3.py) chọn model bằng CV-MRR@5 (hòa ưu tiên logistic_regression), fit lại trên train và đối chiếu MRR từ predictions cuối với kết quả experiment. Valid/test là các tập báo cáo riêng. Chương Modeling và Evaluation sẽ trình bày chi tiết các biến thể và công thức.

## 1.3. Ràng buộc thiết kế

Theo đề và giải đáp của giảng viên được nhóm ghi lại trong [REQUIREMENTS.md](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m3/docs/REQUIREMENTS.md), mỗi thành viên cần tối thiểu năm publication manual, mỗi bài tối thiểu 20 cặp match, tổng ít nhất 100 cặp; auto pool đạt ít nhất 10% số publication ngoài manual. Entry không tìm được match không thuộc Q đánh giá. Implementation chia theo từng thành viên và pool: mặc định mỗi thành viên chọn một publication manual và một auto vào mỗi tập valid/test; tất cả publication còn lại trong các registry thuộc train. Bốn thành viên tương ứng 8 publication valid và 8 publication test nếu chạy theo mặc định. Đây là thiết kế chia tập chung của nhóm, không phải tuyên bố số lượng split thực tế đã chạy.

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

## 1.5. Chiến lược gán nhãn, chia tập và đánh giá minh họa

Auto quota theo mỗi thành viên dùng ceil(0,10 × (assigned − manual)). Ví dụ giả định được giao 5.000 ID và đăng ký đúng 5 manual publication, mức tối thiểu auto là ceil(499,5) = 500. Đây là quota lý thuyết, không phải số publication đã auto-label thành công. Ngưỡng 10 nhãn auto cho paper được chọn valid/test là lựa chọn chất lượng của nhóm, không phải quota của giảng viên. Manual packet lưu fingerprint của title và có thể lưu easy/hard, reason, evidence_url; khi M2 thay đổi snapshot cần review lại các nhãn, không giả định citation key cũ vẫn đại diện cùng công trình.

```{code-cell} python
:tags: [remove-input]
import pandas as pd
from IPython.display import display

# Ví dụ lý thuyết, không phải dữ liệu dự án.
demo = pd.DataFrame({"Query":["A","B","C","D"], "Rank đúng":[1,2,5,None]})
demo["RR@5"] = demo["Rank đúng"].map(lambda r: 1/r if pd.notna(r) and 1<=r<=5 else 0.0)
display(demo)
print(f"MRR@5 minh họa = {demo['RR@5'].mean():.3f}")
```

Ví dụ bốn query có rank 1, 2, 5 và ngoài top-5 thì MRR@5 = (1 + 1/2 + 1/5 + 0)/4 = 0,425. Random baseline lý thuyết cho một query có n candidate là tổng 1/k với k từ 1 đến min(5,n), chia cho n; candidate ít làm random baseline cao hơn. Vì vậy khi báo cáo kết quả cần kèm phân bố candidate count và Q, tránh so sánh MRR giữa hai tập có độ khó khác nhau mà không giải thích.

Chỉ đánh giá các entry có ground truth thuộc partition tương ứng. Thiếu prediction cho entry test có nhãn là lỗi, không được âm thầm bỏ khỏi mẫu số. MRR chung là trung bình theo entry; khi phân tích manual/auto, easy/hard hoặc theo thành viên, phải ghi số query từng nhóm. Khoảng tin cậy bootstrap theo paper được model báo để phản ánh phụ thuộc giữa các query cùng publication. Đây là khung giải thích kết quả; các giá trị thực nghiệm phải lấy từ artifact cuối.
