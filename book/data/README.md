Đặt các file CSV/JSONL do export_for_book.py sinh ra vào thư mục này.

## Snapshot preserve cho chương M1 và M2

Hai JSON hiện tại là số liệu tổng hợp của cùng một lượt pilot offline trên
60 bài và 94 phiên bản nguồn. Chúng gồm số đo dung lượng M1, trạng thái và khử
trùng lặp M2, cùng số lỗi và cảnh báo Parquet. Lượt này chưa đo thời gian hoặc
RAM trên Colab.

Từ repo source, lấy báo cáo cho đúng lượt chạy. Khi thay snapshot công khai,
ghi phạm vi lượt chạy vào trường `scope` và giữ các trường tổng hợp Book đọc.

```sh
python -m m1.src.tools.size_report "$M1_RUN_DIR" > "$BOOK_REPO/book/data/m1_preserve_summary.json"
```

Báo cáo M2 nằm tại `$M2_OUTPUT_DIR/tables/qa_report.json`. Snapshot công khai
lấy `schema_version`, `scope`, `versions.counts`, các số đếm trong
`tables.element_dedup` và `tables.bibtex`, trạng thái và tổng lỗi/cảnh báo
trong `validation`, cùng số đo tổng hợp trong `benchmark` nếu có.

Chương M1 đọc bản tổng hợp audit, gồm cả version thiếu thư mục hoặc thiếu phép
đo. Chương M2 lấy trạng thái, dedup và benchmark từ cùng artifact QA.
