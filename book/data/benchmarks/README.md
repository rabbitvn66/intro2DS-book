# Dữ liệu benchmark Colab

Các số đo chính thức dùng schema 2 tại `book/data/m1_colab_time_ram.json`
và `book/data/benchmarks/m2_results.json`. Giữ bốn range, mỗi range
5.000 ID. Giá trị chưa đo là null; **không điền dự toán vào bảng số đo**.
File `24120058_evidence.json` lưu evidence lịch sử và planning_scenario
có trạng thái ESTIMATED_NOT_MEASURED; các chương M1/05 và M2/09 hiển thị
kịch bản riêng với bảng đo chính thức.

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

M1: chuẩn bị YAML theo cấu hình thành viên, đủ 5.000 ID, output root mới,
run_id duy nhất và ghi rõ cold/warm, config_name, policy preserve, pacing
và retry. Không công bố API key.

```bash
python -m m1.src.main /content/benchmark_24120058.yaml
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
  --run-dir /content/m1_snapshot_24120058 \
  --ids-file m1/configs/team/ids_24120058.txt \
  --output-dir /content/m2_benchmark_24120058 \
  --label colab_full_24120058_r1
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
M2) trong record member 24120058 của hai JSON chính thức. Không điền 0
cho thiếu dữ liệu, không nội suy từ máy khác. Giữ provenance về commit,
environment, input ID hash, cache mode và phạm vi đo. Helper
colab_benchmarks.py đổi đơn vị khi hiển thị.

## Phân biệt dữ liệu và giả định

- M1: mẫu log lịch sử và resource summary của retry44 là số đọc trực tiếp;
  dự toán tổng wall time dùng ngoại suy theo nhóm file log; RAM 128 MiB là
  giả định dự trù. Không có số đo full-range Colab được xác minh.
- M2: sáu phiên Colab cũ là số thực đo lịch sử, không cùng phạm vi native
  hiện tại; wall time toàn range, RAM và dung lượng dự toán ghi riêng.
  Pilot 20 ID trên macOS không phải số đo Colab.
- Các kết quả dự toán không được đưa vào biểu đồ số đo chính thức, hoặc
  dùng làm kết luận thực nghiệm khi chưa chạy và xác minh.
