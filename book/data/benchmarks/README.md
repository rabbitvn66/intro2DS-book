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
