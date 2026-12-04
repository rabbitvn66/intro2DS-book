# Số liệu M3 dùng vẽ poster

Ba bảng CSV giữ nguyên độ chính xác của report, dùng MRR@5 trên thang **0–1**.

| File | Số dòng | Nội dung |
| --- | ---: | --- |
| `01_mrr_at_5.csv` | 4 | Title similarity, Logistic Regression, LightGBM Ranker và kỳ vọng ngẫu nhiên |
| `02_ablation_feature_groups.csv` | 8 | Đầy đủ 23 đặc trưng và lần lượt bỏ bảy nhóm; LightGBM và LR đối chiếu |
| `03_robustness_test.csv` | 24 | Sáu nhánh che × bốn mức che trên tập test |

## So sánh MRR@5

`cv_train_manual_macro` là macro-MRR@5 theo paper manual trên train, dùng chọn
mô hình học. Validation/test là micro-MRR@5 theo entry có GT. Validation có
357 entry trên 8 paper; test có 399 entry trên 8 paper, gồm 301 entry manual
và 98 entry auto. LightGBM được chọn theo CV. Ô trống là chỉ số không áp dụng.

Nguồn: [`experiments.json`](../model_results/experiments.json).

## Ablation theo nhóm đặc trưng

Các cột `lightgbm_*` mô tả mô hình được chọn; `lr_*` cung cấp đối chiếu.
`delta = MRR sau khi bỏ nhóm − MRR đầy đủ`, với cùng mô hình và phép đo.
Mỗi cấu hình được huấn luyện lại với tham số cố định; MRR validation đều bằng 1.

| Nhóm | Số đặc trưng |
| --- | ---: |
| `title_base` | 4 |
| `title_fuzzy` | 5 |
| `title_relative` | 5 |
| `author` | 5 |
| `year` | 2 |
| `id` | 1 |
| `other` | 1 |

Nguồn: [`ablation_lgbm.json`](../ablation_lgbm/ablation_lgbm.json) và
[`experiments.json`](../model_results/experiments.json).

## Độ bền khi che tín hiệu

Sáu nhánh là `title`, `author`, `id`, `title+id`, `title+author`, `title+author+id`.
Dùng `mask_percent` làm trục X và các cột `*_mrr_at_5` làm trục Y.

Model fit trên train đủ đặc trưng; chỉ che lúc đánh giá, không huấn luyện lại.
GT, split và tập ứng viên giữ nguyên. Mức che 0%, 25%, 50%, 100% tương ứng thực
tế 0, 109, 200, 399 entry test, cùng tập entry giữa các nhánh, seed 2026.

| Đường biểu diễn | Cột | Màu |
| --- | --- | --- |
| Title similarity | `title_baseline_mrr_at_5` | `#C58B2A` |
| Logistic Regression | `logistic_regression_mrr_at_5` | `#4C72B0` |
| LightGBM Ranker | `lightgbm_ranker_mrr_at_5` | `#168678` |
| Kỳ vọng ngẫu nhiên | `random_expected_mrr_at_5` | `#555555`, nét đứt |

Đường ngẫu nhiên có giá trị cố định `0.04082665032512477`. Khi toàn bộ title bị
che, baseline phá hòa bằng `ref_arxiv_id`, khác với xếp hạng ngẫu nhiên.

Nguồn: [`robustness_eval.json`](../robustness_eval/robustness_eval.json).
