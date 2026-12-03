Thư mục này chứa dữ liệu tóm tắt để Book tính bảng và biểu đồ khi build.
Code cell không gọi crawler, API hoặc đọc corpus ngoài repo.

| Nguồn | Phạm vi sử dụng |
|---|---|
| `corpus_results/` | JSON/CSV theo snapshot từng range cho kết quả M1 và M2; contract ở `corpus_results/README.md` |
| `corpus_results/evidence/` | State/retry đã đối chiếu ID, nguyên nhân và checksum; không thay thế corpus hoặc output parser |
| `m1_colab_time_ram.json` | Trích đoạn report benchmark Colab, tách khỏi snapshot corpus và giữ nguồn của phép đo |
| `evaluation_benchmarks.json` | Số đo từng run pilot M1, với commit nguồn và điều kiện thực nghiệm riêng |
| `label_audit/` | Replay rule trên manual, không phải kết quả model hoặc đánh giá toàn auto pool |
| `m3/model_results/` | Report model toàn nhóm, split, test-entry ranks và checksum nguồn; MRR/CI đã tính lại từ predictions, tách khỏi replay nhãn và kiểm định dataset cuối |
| `m2_profiling.json` | Profiling byte nguồn trên bốn snapshot local, giữ mẫu số và nguồn riêng với QA corpus |
| `m3/feature_analysis*.json` | Phân tích chẩn đoán 23 feature trên train của input local 24120046; tách toàn bộ nhãn và manual, kèm provenance; không mặc định là pairs đã dùng cho model toàn nhóm |
| `benchmarks/` | Report benchmark parser local, bản tóm tắt có ước tính và kết quả kiểm tra Drive; giữ nguyên môi trường và phạm vi, không đồng nhất với Colab |
| `m1_preserve_summary.json`, `m2_qa_report.json` | Pilot offline 60 publication/94 version, không cộng vào kết quả toàn range |

Mỗi phép đo cần giữ scope, snapshot, mẫu số và provenance tương ứng. State xác
nhận đã thử một ID không tự tăng số publication có corpus; lỗi M1 không tự tạo
trạng thái M2 nếu chưa có record parser. Phép đo Windows không được đổi nhãn
thành Colab và không dùng thời gian crawl làm thời gian parser.

Raw archive, corpus và log được giữ ngoài `data/`; chỉ công bố bảng tóm tắt,
coverage và checksum cần cho tái lập. Range chưa có nguồn giữ trạng thái pending,
không mã hóa số liệu chưa biết bằng 0. Các artifact nguồn/profiling/feature hoặc
model chỉ được dùng trong phạm vi đã xác minh, không suy kết quả từ việc code
có hỗ trợ chức năng đó.
