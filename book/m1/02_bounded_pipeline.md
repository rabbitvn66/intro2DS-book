---
title: 2. Điều phối quy trình có giới hạn
short_title: 02. Điều phối quy trình
label: m1-02-bounded-pipeline
jupytext:
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  name: python3
  display_name: Python 3
---

# 2. Điều phối quy trình có giới hạn
## 2.1. Tổng quan
Trong quá trình thu thập dữ liệu từ arXiv, hệ thống phải đi qua nhiều công đoạn liên tiếp bao gồm: khám phá siêu dữ liệu (xác định phiên bản), tải mã nguồn bài báo (tải nguồn), giải nén và trích xuất các tệp cần thiết (trích xuất), thu thập thông tin tài liệu tham khảo (tài liệu tham khảo), và lưu trữ kết quả (lưu trữ). Nếu thực hiện tuần tự, công đoạn hiện tại phải hoàn thành trước khi di chuyển sang công đoạn tiếp theo. Để tiết kiệm thời gian xử lý và tận dụng tài nguyên, quy trình được thiết kế cho phép các công đoạn khác nhau hoạt động chồng lấp.

## 2.2. Kiến trúc
Quy trình gồm các công đoạn sau:
- Xác định phiên bản: Tiếp nhận danh sách arXiv ID, truy xuất siêu dữ liệu và xác định các phiên bản của từng bài báo.

- Tải nguồn: Tải gói mã nguồn tương ứng với các phiên bản cần thu thập.

- Trích xuất: Giải nén có kiểm soát, nhận diện và bảo toàn tài nguyên văn bản cần thiết, xây dựng kho dữ liệu M1 và chuyển đổi các tài nguyên phù hợp thành đầu vào cho Milestone 2.

- Tài liệu tham khảo: Truy vấn Semantic Scholar API để thu thập danh sách tài liệu được bài báo tham chiếu.

- Lưu trữ: Tổng hợp trạng thái xử lý và lưu kết quả xuống hệ thống tệp.

Mô tả kiến trúc xử lý như sau:

```{mermaid}
sequenceDiagram
    autonumber
    participant M as Luồng chính arXiv
    participant E as Hai luồng trích xuất
    participant R as Luồng tài liệu tham khảo
    Note over M,R: Xác định phiên bản theo lô
    M->>M: Giành suất xử lý bài n
    M-->>R: Đưa bài n vào hàng đợi tài liệu tham khảo
    par Thu thập tài liệu tham khảo
        R->>R: Truy vấn Semantic Scholar cho bài n
    and Tải nguồn
        M->>M: Tải mã nguồn các phiên bản của bài n
    end
    M-->>E: Đưa bài n vào hàng đợi trích xuất
    par Xử lý bài n+1
        M->>M: Chờ suất, đưa tác vụ tham khảo và tải nguồn
    and Trích xuất bài n
        E->>E: Trích xuất và chuyển đổi tài nguyên
        E->>E: Ghi nhận nhánh trích xuất đã kết thúc
    and Nhánh tài liệu tham khảo
        R->>R: Ghi nhận nhánh tham khảo đã kết thúc
    end
    Note over E,R: Nhánh kết thúc sau cùng thực hiện lưu trữ, kiểm định và trả suất xử lý
    M-->>E: Đưa bài n+1 vào hàng đợi trích xuất
    Note over M,R: Semaphore và hàng đợi có giới hạn kiểm soát số bài đang xử lý
```

Sơ đồ biểu diễn nhánh Trích xuất gồm **hai luồng xử lý** cùng nhận tác vụ từ một hàng đợi (`pipeline_extract_workers: 2`). Mỗi luồng xử lý xử lý một bài báo; số luồng gửi yêu cầu tới arXiv và Semantic Scholar được điều tiết riêng.

Ba nhánh trong kiến trúc đại diện cho ba nhóm chức năng:

- **nhánh arXiv:** Một luồng chính thực hiện Xác định phiên bản và Download.
- **Nhánh trích xuất:** Hai luồng xử lý xử lý mã nguồn cục bộ.
- **Nhánh thu thập tài liệu tham khảo:** Một luồng xử lý thu thập tài liệu tham khảo.

Nhờ đó, hệ thống có thể tăng khả năng xử lý các công việc giải nén và chuyển đổi tài nguyên mà vẫn duy trì cơ chế điều tiết truy cập đối với các dịch vụ bên ngoài.

Sau khi Xác định phiên bản cung cấp siêu dữ liệu của bài báo thứ n, hệ thống thực hiện các bước sau:

1. Luồng chính tạo một PaperJob để theo dõi trạng thái xử lý bài báo n.

2. Tác vụ Tài liệu tham khảo được đưa vào references_queue. Luồng thu thập tài liệu tham khảo có thể bắt đầu truy vấn Semantic Scholar.

3. Luồng chính tải tuần tự mã nguồn các phiên bản của bài báo n từ arXiv và ghi xuống ổ đĩa.

4. Khi Tải nguồn kết thúc, tác vụ Trích xuất của bài báo n được đưa vào extract_queue.

5. Luồng trích xuất tiếp nhận tác vụ và bắt đầu giải nén, trích xuất mã nguồn.

6. Ngay sau khi bàn giao công việc Trích xuất, luồng chính có thể chuyển sang Tải nguồn bài báo n + 1, không cần chờ Trích xuất của bài n hoàn thành.

7. Khi cả Trích xuất và Tài liệu tham khảo của bài báo n đã kết thúc, luồng xử lý hoàn thành sau cùng thực hiện Storage/Validation và giải phóng vị trí xử lý của bài báo đó.

Mặc dù các công đoạn được thực hiện gối đầu, quy trình vẫn phải đảm bảo dữ liệu của mỗi bài báo được kiểm tra đầy đủ trước khi đánh dấu hoàn tất.

Mỗi PaperJob có hai trạng thái quan trọng:

- extract_done: Cho biết nhánh Trích xuất đã kết thúc.

- refs_done: Cho biết nhánh Tài liệu tham khảo đã kết thúc.

Sau khi một luồng xử lý hoàn thành công việc, hệ thống cập nhật trạng thái tương ứng. Chỉ khi cả hai trạng thái đều được đánh dấu hoàn tất, Storage/Validation mới được kích hoạt.


Việc cho phép các giai đoạn xử lý chồng lấn lên nhau có thể khiến số lượng tác vụ tăng nhanh nếu không có cơ chế kiểm soát. Do đó hệ thống đặt giới hạn số bài xử lý tại một thời điểm bằng threading.BoundedSemaphore thông qua tham số pipeline_max_inflight và đặt hàng đợi có giới hạn cho 2 tác vụ trích xuất và references.

Bên cạnh việc gối đầu các giai đoạn, quy trình còn hỗ trợ cơ chế chuẩn bị trước giữa các lô discovery. Khi số lượng ID còn lại trong lô giảm đến ngưỡng pipeline_prefetch_remaining, luồng chính có thể bắt đầu truy vấn trước siêu dữ liệu của lô tiếp theo để tránh gián đoạn các công đoạn sau. Cơ chế này không sử dụng một luồng Xác định phiên bản riêng. Xác định phiên bản và Tải nguồn vẫn chia sẻ cùng một nhánh arXiv, do đó các yêu cầu đến arXiv tiếp tục được thực hiện tuần tự và tuân theo cơ chế điều tiết tốc độ.




## 2.3. Kiểm soát tài nguyên bằng điều tiết tải ngược

Khi các công đoạn có tốc độ xử lý khác nhau, những công việc chưa hoàn thành có thể tích lũy trong hệ thống. Nếu Tải nguồn liên tục tạo công việc trong khi Trích xuất hoặc Tài liệu tham khảo chưa xử lý kịp, số lượng bài báo đang chờ sẽ tăng lên và gây áp lực lên bộ nhớ cũng như dung lượng lưu trữ.

Để kiểm soát vấn đề này, hệ thống kết hợp hai cơ chế:

| Cơ chế | Vai trò |
|:---|:---|
| `BoundedSemaphore` | Giới hạn tổng số bài báo đang được xử lý nhưng chưa hoàn tất |
| `extract_queue` | Giới hạn số công việc đang chờ Trích xuất |
| `references_queue` | Giới hạn số công việc đang chờ Tài liệu tham khảo |

Trước khi bắt đầu xử lý một bài báo, luồng chính phải lấy được một suất xử lý từ semaphore. Suất xử lý chỉ được giải phóng sau khi bài báo đã kết thúc quá trình xử lý, bao gồm Storage/Validation.

Nếu semaphore hết suất xử lý hoặc hàng đợi đạt kích thước tối đa, luồng chính phải chờ cho đến khi có tài nguyên khả dụng. Cơ chế này tạo ra **Điều tiết tải ngược**, giúp tốc độ sinh công việc thích ứng với khả năng xử lý của các công đoạn phía sau.

```{mermaid}
flowchart TD
    A["Bài báo đã xác định phiên bản"] --> B["Chờ và giành suất xử lý"]
    B --> C["Đưa tác vụ tham khảo vào hàng đợi"]
    C --> D["Tải mã nguồn các phiên bản"]
    D --> E["Đưa tác vụ trích xuất vào hàng đợi kể cả khi tải lỗi"]
    E --> A
    C -.-> R["Luồng tài liệu tham khảo"]
    E -.-> X["Hai luồng trích xuất"]
    R --> J{"Cả hai nhánh đã kết thúc?"}
    X --> J
    J -->|Có, giành quyền kết thúc dưới khóa| V["Lưu trữ và kiểm định"]
    V --> F["Trả suất trong finally"]
    F -.-> B
```

Các hàng đợi chỉ lưu đối tượng `PaperJob`, chứa mã định danh, trạng thái và thông tin điều phối. Nội dung tệp nén và mã nguồn được xử lý trên hệ thống tệp thay vì lưu toàn bộ trong hàng đợi.

Cơ chế này giới hạn số lượng công việc đồng thời, nhưng không bảo đảm một ngưỡng RAM tuyệt đối vì kích thước và độ phức tạp của từng bài báo có thể khác nhau. Các giới hạn kích thước tệp nén và tài nguyên giải nén được kiểm soát riêng tại công đoạn Extract.

## 2.4. Đồng bộ trạng thái giữa các luồng xử lý

Do Trích xuất và Tài liệu tham khảo được thực hiện độc lập, thứ tự hoàn thành của hai công đoạn không thể xác định trước. Hệ thống cần bảo đảm Storage/Validation chỉ được thực hiện một lần sau khi cả hai nhánh đã kết thúc.

Mỗi `PaperJob` chứa ba biến trạng thái điều phối:

| Biến | Ý nghĩa |
|:---|:---|
| `extract_done` | Nhánh Trích xuất đã kết thúc |
| `refs_done` | Nhánh Tài liệu tham khảo đã kết thúc |
| `finalizing` | Bài báo đã được một luồng xử lý tiếp nhận để hoàn tất |

Các biến trạng thái được bảo vệ bởi `state_lock`. Khi một luồng xử lý kết thúc công việc, nó cập nhật trạng thái và kiểm tra điều kiện hoàn tất trong cùng một vùng khóa.

```python
with state_lock:
    if error:
        job.errors.append(error)

    setattr(job, done_name, True)

    ready = (
        job.extract_done
        and job.refs_done
        and not job.finalizing
    )

    if ready:
        job.finalizing = True

if ready:
    complete(job)
```

Điều kiện `finalizing` ngăn hai luồng xử lý cùng thực hiện Storage/Validation khi chúng kết thúc gần như đồng thời.

Luồng xử lý đầu tiên thỏa mãn điều kiện hoàn tất sẽ đánh dấu `finalizing = True` trước khi giải phóng khóa. Do đó, các luồng xử lý khác không thể tiếp nhận cùng bài báo để hoàn tất lần thứ hai.

Hàm `complete()` thực hiện kiểm định, tổng hợp kết quả, ghi sự kiện kết thúc bài báo và giải phóng suất xử lý trong khối `finally`.

Cơ chế này giúp tránh Race Condition trong quá trình điều phối, đồng thời bảo đảm suất xử lý không bị giữ lại khi phát sinh lỗi trong bước hoàn tất.

## 2.5. Chuẩn bị trước siêu dữ liệu

Xác định phiên bản được tổ chức theo lô nhằm giảm số lần truy vấn siêu dữ liệu và cung cấp dữ liệu đầu vào cho các công đoạn phía sau.

Hệ thống hỗ trợ chuẩn bị siêu dữ liệu của lô tiếp theo trước khi lô hiện tại được xử lý hết.

Chuẩn bị trước được thực hiện khi đồng thời thỏa mãn các điều kiện:

- Vẫn còn lô tiếp theo.
- Batch tiếp theo chưa được truy vấn trước.
- Số ID còn lại trong lô hiện tại không vượt quá `pipeline_prefetch_remaining`.
- Số bài báo đang xử lý chưa đạt giới hạn `pipeline_max_inflight`.

Hệ thống chỉ chuẩn bị trước tối đa một batch. Xác định phiên bản và Tải nguồn vẫn được thực hiện bởi cùng một nhánh arXiv, không tạo thêm luồng gửi yêu cầu tới arXiv.

Trong thời gian luồng chính thực hiện Chuẩn bị trước, các Luồng trích xuất và Luồng thu thập tài liệu tham khảo vẫn có thể tiếp tục xử lý những bài báo đã được bàn giao.

Việc kiểm tra trạng thái bão hòa trước khi Chuẩn bị trước giúp tránh tích lũy siêu dữ liệu không cần thiết khi các công đoạn phía sau đang chịu áp lực xử lý.

## 2.6. Các tham số điều phối

| Tham số | Cấu hình sử dụng | Ý nghĩa |
|:---|---:|:---|
| `discovery_batch_size` | 20 | Số ID trong một lô |
| `pipeline_max_inflight` | 5 | Số bài báo chưa hoàn tất tối đa |
| `pipeline_extract_queue` | 2 | Kích thước hàng đợi Trích xuất |
| `pipeline_references_queue` | 4 | Kích thước hàng đợi Tài liệu tham khảo |
| `pipeline_extract_workers` | 2 | Số luồng xử lý thực hiện Trích xuất |
| `pipeline_prefetch_remaining` | 5 | Ngưỡng kích hoạt Chuẩn bị trước |

Cấu hình sử dụng hai Trích xuất worker. Số luồng xử lý xử lý tài nguyên cục bộ và số luồng truy cập dịch vụ ngoài được điều tiết độc lập.




