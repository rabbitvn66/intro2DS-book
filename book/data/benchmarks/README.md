# Dữ liệu benchmark Colab

Hai file đầu vào dùng chung schema phiên bản 2:

- M1: `book/data/m1_colab_time_ram.json`.
- M2: `book/data/benchmarks/m2_results.json`.

Giữ đủ bốn phần tử trong `runs`, ứng với `24120027`, `24120046`, `24120058`,
`24120085`. Mỗi phần tử có `input_count: 5000`. Chỉ dùng phép đo trên
**Google Colab CPU**; trường `environment` giữ giá trị `Google Colab CPU`.

Điền số thực đo vào dòng của range tương ứng:

```json
{
  "member": "24120046",
  "input_count": 5000,
  "wall_seconds": null,
  "rss_peak_bytes": null,
  "output_bytes": null
}
```

- `wall_seconds`: thời gian đầu–cuối, đơn vị giây; phạm vi công đoạn ghi tại trang benchmark của từng milestone.
- `rss_peak_bytes`: RSS cực đại của cây tiến trình trong cùng khoảng đo, đơn vị byte.
- `output_bytes`: chỉ dùng cho M2, tổng byte của ba bảng công khai `elements`, `hierarchy`, `bibtex`.
- Giá trị chưa đo là `null`, không điền `0`, không suy số đo từ máy khác hoặc pilot nhỏ.

Sau khi điền JSON, build lại Book. `colab_benchmarks.py` tự tạo bảng cho bốn
range và hai biểu đồ cột tương tác cho wall time/RAM; không cần sửa code trang.
Không đổi tên trường hoặc chia trước đơn vị giờ/MiB trong JSON: helper thực
hiện phép đổi đơn vị khi hiển thị.

## Evidence và tái lập cho 24120058

`24120058_evidence.json` ghi nguồn tách biệt:
- M1 code mới: NOT_MEASURED (ZIP handoff 1.000/40 ID chung).
- M2 Colab cũ: sáu phiên có rerun, không đủ điều kiện điền dòng benchmark chuẩn.
- M2 code mới: local trial 20 publication trên macOS, không phải Colab.

Cả hai ZIP handoff đã được đọc và kiểm tra checksum toàn bộ các file kê trong
manifest. Không copy corpus/log gốc vào Git. Số liệu lịch sử lấy từ
`m2_report_data/run_metrics.json`, với môi trường và phương pháp đo được
mô tả trong `m2_report.md`.

### Chuẩn bị trên Colab

Từ runtime Google Colab CPU mới, clone repo code, checkout commit đã thống nhất
toàn nhóm, cài dependencies. Ví dụ lấy commit của handoff hiện có:

```bash
git clone https://github.com/qaztyhn/intro2DS.git /content/intro2DS
cd /content/intro2DS
git checkout 222d1a4bc07043feae1df593b61f409445d55fcc
python -m pip install -r requirements.txt
git rev-parse HEAD
sha256sum m1/configs/team/ids_24120058.txt
```

Chuẩn bị M1 config riêng với ID file toàn range, output root mới, run_id duy
nhất; nếu dùng A_PIPELINE thì thống nhất thông số với Chương 06 M1 và các
range khác. Copy từ config `m1/configs/team/preserve_24120058.yaml`, không
sửa config nguồn trong Git, không đổi pacing và không công bố API key.
Chú ý config gốc dùng đường dẫn tương đối theo thư mục m1; nên đặt đường dẫn
tuyệt đối tới ID file và output root trong config dùng trên Colab.
M2 staging snapshot đầu vào đã được kiểm định/overlay trước khi bắt đầu đo;
không lấy pilot 20 bài làm toàn range.

### Chạy và ghi tài nguyên cùng cửa sổ đo

M1 (từ root repo code):

```bash
python -m m1.src.main /content/benchmark_24120058.yaml
```

Lưu run.json và metrics_events.jsonl của run mới; cần đủ 5.000 ID, status
kết thúc và chính sách cache đã ghi nhận. Tham khảo
[metrics implementation](https://github.com/qaztyhn/intro2DS/blob/222d1a4bc07043feae1df593b61f409445d55fcc/m1/src/metrics.py). Nếu dùng wall time
native M1 và RSS ResourceMonitor, kiểm tra hai trường có cùng phạm vi đo
như Chương 05 trước khi so sánh.

M2 (từ root repo code):

```bash
python -m m2.src.parsing.cli \
  --run-dir /content/m1_snapshot_24120058 \
  --ids-file m1/configs/team/ids_24120058.txt \
  --output-dir /content/m2_benchmark_24120058 \
  --label colab_full_24120058_r1
```

Các đường dẫn /content chỉ là ví dụ; thay snapshot thực tế, áp dụng root
choices đã review nếu cần. Không dùng `--allow-recovered-subset` để gọi
một pilot là run toàn range. Nếu lệnh trả mã khác 0, lưu log/status và
phân biệt lượt đã duyệt đủ ID nhưng có publication lỗi với lượt ngắt giữa
chừng; không tự ghi benchmark hoàn tất khi chưa xác minh.

Để đo cùng một khoảng từ lúc gọi CLI đến khi tiến trình kết thúc
(bao gồm validation và QA), dùng ví dụ Python sau trong Colab. Cài psutil
nếu chưa có; ví dụ này là công cụ đo bổ sung, không thay thế artifact
native. Chạy một CLI mỗi lần, giữ cwd ở root repo code, không chạy song
song các benchmark.

```python
import subprocess, time, json, platform
from pathlib import Path
import psutil

def measure_command(command, log_path, report_path):
    log_path, report_path = Path(log_path), Path(report_path)
    if log_path.exists() or report_path.exists():
        raise FileExistsError("Use new artifact names")
    peak = None
    started = time.perf_counter()
    with log_path.open("x", encoding="utf-8") as log:
        process = psutil.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        try:
            while process.poll() is None:
                try:
                    descendants = process.children(recursive=True)
                    rss = 0
                    sampled = False
                    for child in [process, *descendants]:
                        try:
                            rss += child.memory_info().rss
                            sampled = True
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                    if sampled:
                        peak = rss if peak is None else max(peak, rss)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
                try:
                    process.wait(timeout=0.05)
                except psutil.TimeoutExpired:
                    pass
            returncode = process.wait()
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait()
    result = {
        "command": command,
        "wall_seconds": time.perf_counter() - started,
        "rss_peak_bytes": peak,
        "rss_sample_interval_seconds_approx": 0.05,
        "rss_definition": "sampled sum of CLI and current descendant RSS",
        "returncode": returncode,
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "cpu_count": psutil.cpu_count(),
        "total_ram_bytes": psutil.virtual_memory().total,
    }
    with report_path.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    return result
```

Ví dụ: truyền danh sách command tương ứng ở trên vào measure_command thay vì
chạy CLI một lần nữa. Thời gian của wrapper là cửa sổ cả tiến trình, gồm
khởi động và dọn dẹp CLI; dùng cùng định nghĩa khi so sánh các range.
RSS lấy mẫu có thể bỏ qua spike ngắn và có thể đếm vùng nhớ chia sẻ nhiều
lần, đúng với cách cộng RSS cây tiến trình; không gọi đây là mức sử dụng RAM
của cả máy. Không trộn với peak lifetime từ benchmark native. Ghi thêm
commit, cache mode, hash ID, snapshot và thông tin runtime Colab cùng báo cáo.

M2 native `benchmark_<label>.json` tách end_to_end (process, export, merge)
khỏi validate/checksum; không chép số native vào bảng có phạm vi bao gồm
validation. Lấy tổng byte ba bảng `elements.parquet`, `hierarchy.parquet`,
`bibtex.parquet` từ file thực hoặc ba mục tương ứng trong output.files
của benchmark native; bỏ hierarchy_internal.

Sau khi có phép đo đủ phạm vi, xác minh môi trường, ID list, tình trạng
run và định nghĩa cửa sổ đo. Chỉ cập nhật record 24120058 trong hai JSON
schema 2 và lưu provenance đã làm sạch (không commit credential, raw corpus,
đường dẫn chứa thông tin bí mật). Giá trị chưa xác minh vẫn là null.
