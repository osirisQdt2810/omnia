# Display Interval

Display Interval đặt một nhãn nhỏ **interval: X** ở mặt đáp án: bao lâu nữa bạn sẽ gặp lại thẻ nếu
trả lời **Good**.

![Tab Display Interval của phần cài đặt Chấm điểm, ngay trong cài đặt của Omnia](images/settings-tab.png)

## Tác dụng

- **Hiện interval tiếp theo.** Ở mặt đáp án, góc dưới bên phải thanh Again / Hard / Good / Easy,
  nhãn cho biết khi nào thẻ quay lại nếu bạn trả lời Good.
- **Tính cả phần chấm điểm của Omnia.** Khi Overdue Guard, Typing Accuracy hay Voice Answer sắp đổi
  điểm, nhãn hiện interval mà thẻ thật sự nhận. Thời gian Anki tự hiện phía trên các nút trả lời
  không biết tới những tính năng đó; nhãn này thì có.
- **Có thể đưa con số cho template** (tùy chọn), dành cho những template được viết để dùng nó.

## Ở đâu

- *Tools → Omnia* → nút ⚙ bên trái mục **Chấm điểm** ở thanh bên (**Cài đặt: Chấm điểm**) →
  tab **Display Interval**. Đây là một cài đặt, không phải tính năng có công tắc riêng: bật
  **Hiện interval** ở đó.
- Nếu trước đây bạn đã bật Display Interval trong một phiên bản Omnia cũ, nhãn vẫn đang bật.
- Trong màn hình ôn, ở mặt đáp án, góc dưới bên phải thanh Again / Hard / Good / Easy. Nhãn được ẩn
  khi câu hỏi đang hiện.

## Cách dùng

1. Bật **Hiện interval** (xem *Ở đâu*). Thay đổi có hiệu lực ngay. Đầu tab hiện nhãn trên thanh
   trả lời của Anki, ở giao diện sáng và giao diện tối của Anki, bằng màu bạn chọn, kèm mức dễ đọc
   trên từng giao diện (*dễ đọc*, hoặc *khó đọc*).
2. Ôn như bình thường và mở đáp án.
3. Đọc nhãn ở góc dưới bên phải các nút trả lời, ví dụ *interval: 4d*.

Đơn vị được viết tắt:

| Nhãn | Nghĩa là |
|---|---|
| `<5m` | dưới mười phút |
| `25m` | phút |
| `3h` | giờ |
| `4d` | ngày |
| `2mo` | tháng |
| `1.3y` | năm |

### Ví dụ

Nhãn ghi gì trong ba tình huống:

- **Đúng hạn:** một thẻ có interval 3 ngày đến lượt ôn đúng ngày đến hạn. Anki hiện khoảng *8d*
  phía trên nút Good, và nhãn ghi *interval: 8d*: không có gì đổi điểm.
- **Trễ 4 ngày, khi Overdue Guard đang bật:** Overdue Guard sẽ hạ Good xuống Hard, nên nhãn ghi
  interval ngắn hơn mà Hard mang lại, ví dụ *interval: 5d*, trong khi thời gian của Anki phía trên
  nút Good vẫn hiện một con số dài. Nhãn mới là đúng: đó là interval thẻ sẽ nhận dù bạn nhấn Hard,
  Good hay Easy.
- **Thẻ gõ, khi Typing Accuracy đang bật:** nhãn được vẽ lại một chút sau khi đáp án hiện ra, lúc
  câu bạn gõ đã được chấm.

## Lưu ý

> **⚠ Nhãn chỉ hiện điểm, không bao giờ đổi điểm**
>
> - Nhãn hiện interval của điểm mà các tính năng chấm điểm của Omnia sẽ ghi nhận. Ai quyết định điểm
>   đó, và theo thứ tự nào, được giải thích trong [hướng dẫn Grading Status](../grading-status/README.md).
> - **Đưa vào card template** chỉ có tác dụng khi một tính năng đổi điểm (Overdue Guard, Typing
>   Accuracy) đang bật.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Hiện interval** | Hiện nhãn. Tắt sẵn, trừ khi trước đây bạn đã bật Display Interval trong một phiên bản Omnia cũ. Hai cài đặt bên dưới mờ đi khi nó đang tắt; giá trị của chúng vẫn được giữ. |
| **Màu chữ** | Màu của nhãn (mặc định là đỏ trầm). Bản xem trước ở đầu tab cho biết màu đó dễ đọc tới đâu trên thanh trả lời sáng và tối của Anki. |
| **Đưa vào card template** | Đưa luôn interval dự kiến cho card template, dành cho những template được viết để dùng nó (ví dụ phát phần định nghĩa khi thẻ còn mới với bạn, phát câu ví dụ khi bạn đã thuộc chắc). Chỉ có tác dụng khi một tính năng đổi điểm (Overdue Guard, Typing Accuracy) đang bật. Template không dùng tới thì không bị ảnh hưởng. |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không thấy nhãn | Nhãn chỉ hiện ở mặt đáp án. Kiểm tra **Hiện interval** đang bật (⚙ Cài đặt: Chấm điểm → Display Interval), rồi mở thẻ tiếp theo. |
| Nhãn khác với thời gian phía trên nút Good | Bình thường khi một tính năng của Omnia sắp đổi điểm. Khi **Grading Status** đang bật, nhãn của nó cho biết tính năng nào và vì sao. |
| Nhãn đổi một chút sau khi đáp án hiện ra | Typing Accuracy hoặc Voice Answer vừa chấm xong câu trả lời, và nhãn giờ hiện interval của điểm đó. |
| Khó đọc trên giao diện của bạn | Chọn **Màu chữ** khác: bản xem trước ở đầu tab ghi *dễ đọc* cho giao diện nào màu đó đọc tốt. |
