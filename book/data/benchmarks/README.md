# Dữ liệu benchmark Colab

Các số đo chính thức dùng schema 2 tại `book/data/m1_colab_time_ram.json`
và `book/data/benchmarks/m2_results.json`. Giữ bốn range, mỗi range
5.000 ID. Giá trị chưa đo là null; **không điền dự toán vào bảng số đo**.
File `group_reference.json` giữ mẫu chung cho bốn range. Mỗi thành viên tự cập nhật đúng hàng MSSV của mình. Chỉ 24120058 đã bổ sung số tham chiếu và dự toán trên nhánh này; các trường của ba thành viên còn lại là null. Nguồn chi tiết giữ trong artifact riêng của từng thành viên. M1/05 và M2/09 dùng cùng bố cục.

## Đo bằng CLI chuẩn

Cả hai pipeline đã tích hợp bộ đo thời gian và RSS. Không cần wrapper
tự viết để có số đo native.

- M1: `m1.src.main` tự khởi tạo Stopwatch và ResourceMonitor.
- M2: `m2.src.parsing.cli` tự gọi run_benchmark; đọc stage end_to_end
  (processing, export, merge). Validation/checksum được đo riêng.
- Chạy các hàm cấp thấp trực tiếp trong notebook không đảm bảo kích hoạt
  bộ đo toàn pipeline.

Trên Colab CPU, clone repo code, checkout commit đã thống nhất, cài
dependencies và chuẩn bị input/output trước khi đo.

```bash
git clone https://github.com/qaztyhn/intro2DS.git /content/intro2DS
cd /content/intro2DS
git checkout 222d1a4bc07043feae1df593b61f409445d55fcc
python -m pip install -r requirements.txt
```

Thay MEMBER bằng một trong 24120027, 24120046, 24120058, 24120085.

M1: chuẩn bị YAML theo cấu hình thành viên, đủ 5.000 ID, output root mới,
run_id duy nhất và ghi rõ cold/warm, config_name, policy preserve, pacing
và retry. Không công bố API key.

```bash
python -m m1.src.main /content/benchmark_MEMBER.yaml
```

Lưu run.json, metrics_events.jsonl, log stdout và trạng thái từng ID.
Lấy wall_seconds từ run.json; lấy rss_peak_bytes từ event resources/summary
của lượt tương ứng. Với nhiều batch/resume, lưu toàn bộ artifact từng lượt,
cộng wall time các lượt hoàn tất và lấy max RSS, nhưng ghi rõ là multi-session,
không giả định một cold run liên tục. Không dùng run.json cuối cùng để đại
diện toàn range. Xác minh nền tảng Colab, CPU, commit, ID list và lỗi.

M2: staging đầy đủ M1 snapshot và chạy CLI:

```bash
python -m m2.src.parsing.cli \
  --run-dir /content/m1_snapshot_MEMBER \
  --ids-file m1/configs/team/ids_MEMBER.txt \
  --output-dir /content/m2_benchmark_MEMBER \
  --label colab_full_MEMBER_r1
```

Lưu benchmark_<label>.json, kết quả validation/QA và log. Dùng trường
end_to_end_wall_seconds và peak_rss_bytes, kiểm tra stages/end_to_end/
peak_rss_source và số ID. Ghi thời gian validate/checksum riêng. Dung lượng
chỉ lấy tổng kích thước elements.parquet, hierarchy.parquet và bibtex.parquet,
không cộng hierarchy_internal. Nếu chỉ chạy pilot/subset hoặc fallback RSS
lifetime thì không thay vào số đo chính thức của cả range.

Bảng 9.2 thống nhất theo phạm vi native end_to_end; nếu nhóm quyết định
đo toàn CLI bao gồm validation thì phải sử dụng một quy ước khác nhất quán
cho cả bốn range, không trộn hai định nghĩa.

## Cập nhật khi đã đo thực tế

Điền wall_seconds (giây), rss_peak_bytes (byte) và output_bytes (byte,
M2) trong record member tương ứng của hai JSON chính thức. Không điền 0
cho thiếu dữ liệu, không nội suy từ máy khác. Giữ provenance về commit,
environment, input ID hash, cache mode và phạm vi đo. Helper
colab_benchmarks.py đổi đơn vị khi hiển thị.

## Điền dữ liệu tham chiếu và dự toán

- Trong `group_reference.json`, `members` chứa số liệu tham chiếu và
  provenance; `planning.members` chứa dự toán riêng của từng MSSV.
  Dùng null cho dữ liệu chưa cung cấp. Không điền hộ thành viên khác.
- Nếu bổ sung dự toán, ghi status ESTIMATED_NOT_MEASURED, versions,
  wall_seconds, rss_budget_mib, nguồn/căn cứ; M2 có thêm tex_versions
  và output_mb. Chỉ ghi giá trị có căn cứ do thành viên cung cấp.
- Helper chỉ hiển thị giá trị được khai báo trong từng record; không tự
  đọc corpus để ngoại suy, không tự điền RAM của range khác. Hàng trống
  vẫn được hiển thị, không xuất hiện cột giả bằng 0.
- Bảng số đo chuẩn hóa và bảng tham chiếu/dự toán tách biệt. Không đưa
  số dự toán vào schema 2. Khi có số đo đúng phạm vi, điền JSON chính
  thức và cập nhật provenance. Không sửa phần của người khác.
