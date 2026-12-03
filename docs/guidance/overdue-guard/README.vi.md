# Overdue Guard

Khi bạn ôn một thẻ rất lâu sau ngày đến hạn, nhấn Good hay Easy có thể đẩy thẻ đi xa hơn nữa dù bạn
gần như đã quên nó. Overdue Guard hạ điểm của những thẻ như vậy: Hard, Good hay Easy đều thành
**Hard**, và nếu Hard vẫn xếp lịch thẻ xa hơn một tuần thì thành **Again**. Nó chỉ hạ điểm, không
bao giờ nâng, và để nguyên điểm đã được đo (bởi Typing Accuracy hoặc Voice Answer).

## Ở đâu

*Tools → Omnia* → ô **Chấm điểm** → **Overdue Guard** → bật công tắc → *Thiết lập…*.

Tính năng này không có nút riêng: nó tác động trong màn hình ôn khi bạn trả lời một thẻ quá hạn. Khi
**Grading Status** đang bật, nhãn trong màn hình ôn báo trước cho bạn, ví dụ *→ Hard do Overdue
Guard*. Khi **Display Interval** đang bật, nhãn của nó hiện interval ngắn hơn mà thẻ sẽ nhận.

## Cách dùng

1. Bật tính năng. Giá trị mặc định là điểm khởi đầu tốt: **Tỉ lệ quá hạn** `0.8`, **Số ngày tối
   thiểu** `2`, **Ép Again sau số ngày** `7`.
2. Ôn như bình thường và nhấn nút nào tùy bạn.
3. Với thẻ quá hạn, điểm được hạ như mô tả bên dưới. **Again** không bao giờ bị đổi.

Một thẻ được tính là **quá hạn** khi cả hai điều sau đều đúng:

- số ngày trễ ÷ interval của thẻ ≥ **Tỉ lệ quá hạn**, và
- số ngày trễ ≥ **Số ngày tối thiểu**.

"Số ngày trễ" tính từ ngày đến hạn của thẻ, nên thẻ ôn đúng hạn là trễ 0 ngày. Thẻ mới và thẻ đang
learning chưa có interval tính theo ngày nên không bao giờ quá hạn.

## Ví dụ

Với giá trị mặc định (tỉ lệ `0.8`, số ngày tối thiểu `2`):

| Interval | Số ngày trễ | Số ngày trễ ÷ interval | Quá hạn? |
|---|---|---|---|
| 10 ngày | 3 | 0.3 | Không |
| 10 ngày | 8 | 0.8 | Có |
| 1 ngày | 1 | 1.0 | Không: dưới Số ngày tối thiểu |
| 2 ngày | 3 | 1.5 | Có |

Thẻ 2 ngày, trễ 3 ngày: bạn nhấn Good, Overdue Guard hạ xuống Hard. Hard sẽ đưa thẻ quay lại sau
khoảng 3 ngày, dưới 7, nên điểm giữ là **Hard**.

Thẻ 10 ngày, trễ 8 ngày: Hard thường xếp lịch thẻ xa hơn 7 ngày, nên điểm thành **Again** và thẻ
được học lại. Đặt **Ép Again sau số ngày** về `0` thì thẻ sẽ giữ ở Hard.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Tỉ lệ quá hạn** | Trễ bao nhiêu thì tính là quá hạn, theo tỉ lệ của interval. `1.0` = trễ trọn một interval; cao hơn thì ít khi kích hoạt hơn. |
| **Số ngày tối thiểu** | Thẻ không bao giờ quá hạn cho tới khi trễ ít nhất ngần này ngày, bất kể tỉ lệ. Giúp thẻ có interval ngắn không bị bắt chỉ vì trễ một ngày. |
| **Ép Again sau số ngày** | Sau khi hạ xuống Hard, dùng Again thay vào nếu Hard sẽ xếp lịch thẻ xa hơn ngần này ngày. `0` = không bao giờ Again. |

**Với FSRS:** FSRS vốn đã tính tới việc ôn trễ, và Again ghi nhận thẻ là đã quên. Bạn nên cân nhắc
đặt **Ép Again sau số ngày** về `0`, để một phỏng đoán dựa trên số ngày trễ không bao giờ đánh dấu là
đã quên một thẻ mà có thể bạn vẫn nhớ.

## Khi có gì đó không đúng

| Bạn thấy | Nguyên nhân thường gặp / cách xử lý |
|---|---|
| Bạn nhấn Good mà thẻ bị chấm Hard hoặc Again | Overdue Guard đã tính thẻ là quá hạn. Bảng chi tiết của Grading Status cho biết lý do, ví dụ *Trễ 12 ngày với interval 10 ngày*. |
| Quá nhiều thẻ thành Again | Đặt **Ép Again sau số ngày** về `0`, hoặc tăng nó lên. |
| Thẻ chỉ trễ một hai ngày cũng bị bắt | Tăng **Số ngày tối thiểu** hoặc **Tỉ lệ quá hạn**. |
| Một thẻ trễ rất lâu mà không bị hạ điểm | Điểm của nó đã được đo (câu trả lời gõ hoặc nói), và Overdue Guard để nguyên điểm đó; hoặc đó là thẻ mới hay thẻ đang learning. |
| Display Interval và thời gian của Anki phía trên nút Good khác nhau | Bình thường với thẻ quá hạn: Display Interval hiện interval sau khi Overdue Guard đã tác động. |
