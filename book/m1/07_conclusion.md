---
title: 7. Kết luận và Hướng phát triển
short_title: 07. Kết luận
label: m1-07-conclusion
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 7. Kết luận và Hướng phát triển

## 7.1. Kết quả đạt được

Milestone 1 xây dựng hệ thống thu thập dữ liệu khoa học từ arXiv, kết hợp truy vấn metadata, tải mã nguồn theo phiên bản, trích xuất tài nguyên và thu thập metadata tài liệu tham khảo từ Semantic Scholar.

Hệ thống đạt được các kết quả chính:

**Xây dựng pipeline thu thập dữ liệu có tổ chức.** Các công đoạn Discovery, Download, Extract, References và Storage được phân chia theo trách nhiệm rõ ràng và sử dụng hợp đồng dữ liệu thống nhất.

**Tổ chức xử lý đồng thời có kiểm soát.** Bounded Pipeline cho phép chồng lấp các công đoạn giữa nhiều publication. Hệ thống kết hợp semaphore, bounded queue, worker synchronization và prefetch nhằm kiểm soát tài nguyên và nâng cao hiệu quả xử lý.

**Bảo toàn tài nguyên nguồn.** Chính sách preserve/convert phân tách tài nguyên gốc, corpus M1 và đầu vào M2. Các tài nguyên văn bản cần thiết được lựa chọn và chuyển đổi có kiểm soát, bao gồm các trường hợp bibliography từ BBL và tệp nguồn sử dụng phần mở rộng không phổ biến.

**Bảo đảm tính nhất quán và khả năng phục hồi.** Hệ thống tích hợp cơ chế Retry, Backoff, Rate Limiting, Atomic Write, kiểm tra cache, Warm Resume và Corpus Validation.

**Hỗ trợ phục hồi có chọn lọc.** Selective Source Recovery và Overlay Recovery cho phép xử lý lại những version cần thiết mà không ghi đè corpus gốc hoặc làm mất các phiên bản còn lại của publication.

**Hỗ trợ truy xuất nguồn gốc.** Manifest, audit, provenance và nhật ký thực thi cung cấp thông tin phục vụ kiểm tra chất lượng, phân tích lỗi và quản lý snapshot dữ liệu.

**Đánh giá hiệu năng thực nghiệm.** Nhóm thực hiện các phép đo thời gian xử lý, RAM và tỷ lệ hoàn thành để lựa chọn bộ công cụ và chiến lược điều phối phù hợp.

## 7.2. Khó khăn và hạn chế

### Phụ thuộc vào dịch vụ bên ngoài

Quá trình thu thập chịu ảnh hưởng từ giới hạn tần suất, độ trễ mạng, timeout và khả năng cung cấp dữ liệu của arXiv cũng như Semantic Scholar.

Mặc dù hệ thống hỗ trợ retry và backoff, những lỗi kéo dài hoặc dữ liệu không khả dụng vẫn có thể làm publication không được thu thập hoàn chỉnh.

### Sự đa dạng của mã nguồn

Nguồn bài báo có thể chứa nhiều định dạng, cách tổ chức thư mục, macro và cơ chế quản lý bibliography khác nhau.

Việc nhận diện và chuyển đổi tài nguyên dựa trên các quy tắc có phạm vi hỗ trợ nhất định. Một số tài nguyên không thể được chuyển đổi đầy đủ hoặc cần thông tin bổ sung để xác định vai trò chính xác.

Hệ thống không thực hiện biên dịch toàn bộ tài liệu LaTeX. Do đó, việc thu thập và trích xuất thành công không bảo đảm mọi nguồn đều có thể được phân tích hoàn chỉnh trong Milestone 2.

### Sự không đầy đủ của metadata References

Semantic Scholar có thể không cung cấp đầy đủ arXiv ID, tác giả, tiêu đề hoặc ngày xuất bản của từng tài liệu tham khảo.

Danh sách References được thu thập ở cấp publication, không phân biệt riêng từng version.

Điều này giới hạn phạm vi những entry BibTeX có thể đối sánh và ảnh hưởng đến các tín hiệu sử dụng trong Milestone 3.

### Chi phí lưu trữ và xử lý

Việc bảo toàn archive và nhiều lớp tài nguyên nguồn làm tăng nhu cầu lưu trữ.

Các thao tác nhận diện nội dung, chuyển đổi tài nguyên và kiểm định cũng phát sinh chi phí xử lý bổ sung.

Đây là sự đánh đổi giữa hiệu năng thu thập, dung lượng lưu trữ và khả năng bảo toàn thông tin cho các milestone tiếp theo.

### Giới hạn của thực nghiệm

Kết quả benchmark phụ thuộc vào môi trường thực thi, kích thước corpus, cấu hình điều phối và trạng thái dịch vụ bên ngoài.

Các phép đo trên tập pilot cung cấp căn cứ đánh giá phương pháp, nhưng không đủ để khẳng định hiệu năng hoặc mức độ cải thiện chất lượng dữ liệu trên mọi publication.

## 7.3. Hướng phát triển và liên kết với các Milestone tiếp theo

### Liên kết với Milestone 2

Dữ liệu từ `source/` được sử dụng để phân tích cấu trúc phân cấp của tài liệu, chuẩn hóa nội dung LaTeX, trích xuất bibliography và loại bỏ trùng lặp giữa các phiên bản.

Các tài nguyên trong `original_assets/` cùng thông tin audit và provenance hỗ trợ kiểm tra những trường hợp nguồn dẫn xuất không đầy đủ hoặc gặp vấn đề trong quá trình phân tích.

### Liên kết với Milestone 3

Metadata publication và References được sử dụng để xây dựng catalog dữ liệu, kết hợp với bảng BibTeX từ Milestone 2 nhằm tạo tập ứng viên cho bài toán Reference Matching.

Việc duy trì định danh, trạng thái thu thập và nguồn gốc của dữ liệu giúp các bước đối sánh sử dụng tập đầu vào có phạm vi rõ ràng và hỗ trợ kiểm tra tính nhất quán giữa các milestone.

### Hướng hoàn thiện

Các hướng nghiên cứu và hoàn thiện bao gồm:

- Mở rộng khả năng nhận diện và chuyển đổi các định dạng nguồn không phổ biến.
- Cải thiện phương pháp phục hồi bibliography và tài nguyên phụ thuộc.
- Đánh giá chi phí lưu trữ và chất lượng nguồn trên phạm vi dữ liệu lớn hơn.
- Tự động hóa việc xác định các version cần kiểm tra hoặc phục hồi.
- Tăng cường kiểm định và truy xuất nguồn gốc giữa các snapshot dữ liệu.

Nhìn chung, Milestone 1 cung cấp nền tảng dữ liệu và cơ chế vận hành cần thiết cho toàn bộ dự án, kết hợp hiệu quả thu thập với khả năng kiểm soát chất lượng và bảo toàn nguồn thông tin.