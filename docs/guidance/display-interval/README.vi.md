# Display Interval

Display Interval đặt một nhãn nhỏ **interval: X** ở mặt đáp án: bao lâu nữa bạn sẽ gặp lại thẻ nếu
trả lời **Good**. Nhãn tính cả phần chấm điểm của chính Omnia, nên khi Overdue Guard, Typing
Accuracy hay Voice Answer sắp đổi điểm, nhãn hiện interval mà thẻ thật sự nhận. Thời gian Anki tự
hiện phía trên các nút trả lời không biết tới những tính năng đó; nhãn này thì có.

## Ở đâu

*Tools → Omnia* → ô **Ôn tập** → **Display Interval** → bật công tắc → *Thiết lập…*.

Nhãn hiện trong màn hình ôn, ở mặt đáp án, góc dưới bên phải thanh Again / Hard / Good / Easy. Nhãn
được ẩn khi câu hỏi đang hiện.

## Cách dùng

1. Bật tính năng.
2. Ôn như bình thường và mở đáp án.
3. Đọc nhãn ở góc dưới bên phải các nút trả lời, ví dụ *interval: 4d*.

Đơn vị được viết tắt: `<5m` (dưới mười phút), `25m`, `3h`, `4d` (ngày), `2mo` (tháng), `1.3y`
(năm).

## Ví dụ

Một thẻ có interval 3 ngày đến lượt ôn đúng ngày đến hạn. Anki hiện khoảng *8d* phía trên nút Good,
và nhãn ghi *interval: 8d*: không có gì đổi điểm.

Cũng thẻ đó đến lượt ôn trễ 4 ngày, khi **Overdue Guard** đang bật. Overdue Guard sẽ hạ Good xuống
Hard, nên nhãn ghi interval ngắn hơn mà Hard mang lại, ví dụ *interval: 5d*, trong khi thời gian
của Anki phía trên nút Good vẫn hiện một con số dài. Nhãn mới là đúng: đó là interval thẻ sẽ nhận dù
bạn nhấn Hard, Good hay Easy.

Với thẻ có ô gõ và **Typing Accuracy** đang bật, nhãn được vẽ lại một chút sau khi đáp án hiện ra,
lúc câu bạn gõ đã được chấm.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Màu chữ** | Màu của nhãn (mặc định là đỏ trầm). |
| **Đưa vào card template** | Đưa luôn interval dự kiến cho card template, dành cho những template được viết để dùng nó (ví dụ phát phần định nghĩa khi thẻ còn mới với bạn, phát câu ví dụ khi bạn đã thuộc chắc). Chỉ có tác dụng khi một tính năng đổi điểm (Overdue Guard, Typing Accuracy) đang bật. Template không dùng tới thì không bị ảnh hưởng. |

## Khi có gì đó không đúng

| Bạn thấy | Nguyên nhân thường gặp / cách xử lý |
|---|---|
| Không thấy nhãn | Nhãn chỉ hiện ở mặt đáp án. Kiểm tra Display Interval đang bật, rồi mở thẻ tiếp theo. |
| Nhãn khác với thời gian phía trên nút Good | Bình thường khi một tính năng của Omnia sắp đổi điểm. Khi **Grading Status** đang bật, nhãn của nó cho biết tính năng nào và vì sao. |
| Nhãn đổi một chút sau khi đáp án hiện ra | Typing Accuracy hoặc Voice Answer vừa chấm xong câu trả lời, và nhãn giờ hiện interval của điểm đó. |
| Khó đọc trên giao diện của bạn | Chọn **Màu chữ** khác. |
