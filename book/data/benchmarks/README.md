# Dữ liệu benchmark Colab

Các số đo chính thức dùng schema 2 tại `book/data/m1_colab_time_ram.json`
và `book/data/benchmarks/m2_results.json`. Giữ bốn range, mỗi range
5.000 ID. Giá trị chưa đo là null; **không điền dự toán vào bảng số đo**.
File `group_reference.json` lưu bảng tham chiếu đủ bốn range và một phương pháp dự toán chung, trạng thái ESTIMATED_NOT_MEASURED. Các nguồn chi tiết (trong đó có `24120058_evidence.json`) được giữ tách biệt. M1/05 và M2/09 dùng cùng bố cục: phương pháp, số đo chuẩn hóa, nguồn tham chiếu, dự toán và giới hạn.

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

## Phân biệt dữ liệu và giả định

- `group_reference.json`: đủ bốn range, mỗi milestone cùng các trường
  môi trường, phạm vi, status và số tham chiếu. 027 M2 là bản tổng hợp có
  estimated timing; 058 M2 là Colab lịch sử nhiều phiên; 085 M2 là WSL2
  nhiều lượt; 046 chưa có benchmark xác minh. Không so sánh như các phép
  đo cùng điều kiện. Nguồn dữ liệu được ghi theo MSSV.
- Dự toán chung dùng cùng reference lịch sử, tỷ lệ version M1/TeX version
  M2, MB/dòng cho dung lượng, và RAM budget chung (128 MiB / 4 GiB).
  `colab_benchmarks.py` đọc trực tiếp workload từ corpus_results và
  tính bảng/biểu đồ dự toán khi build. Không đưa dự toán vào schema 2.
- Khi có số liệu trực tiếp, bổ sung artifact, xác minh phạm vi/môi trường
  và điền record tương ứng. Cùng một cách trình bày cho mọi thành viên,
  không thêm tiểu chương riêng theo MSSV.
