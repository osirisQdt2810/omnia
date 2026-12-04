# Overdue Guard

Khi bạn ôn một thẻ rất lâu sau ngày đến hạn, nhấn Good hay Easy có thể đẩy thẻ đi xa hơn nữa dù bạn
gần như đã quên nó. Overdue Guard hạ điểm của những thẻ như vậy.

![Mặt đáp án của một thẻ quá hạn: "→ Hard do Overdue Guard", với lý do trong bảng chi tiết](images/answer-label.png)

## Tác dụng

- **Hạ điểm thẻ trễ hạn.** Hard, Good hay Easy đều thành **Hard**; và nếu Hard vẫn xếp lịch thẻ xa
  hơn một tuần thì thành **Again**.
- **Chỉ hạ, không bao giờ nâng.** Nó không bao giờ nâng điểm, và **Again** không bao giờ bị đổi.
- **Để nguyên điểm đã đo.** Điểm đo bởi Typing Accuracy, Voice Answer hay một bài kiểm tra của
  Memory Stages được giữ nguyên, dù thẻ trễ bao lâu.

**Nên dùng cho**

- Thẻ được chấm bằng một lần nhấn nút hoặc bằng Good của Auto Flip, khi không gì đo xem bạn nhớ
  được bao nhiêu.
- Bộ sưu tập bạn quay lại sau một thời gian nghỉ.

**Tránh dùng cho** (nó không có tác dụng ở đó)

- Thẻ có điểm được đo: gõ, nói khi bật chấm theo độ bao phủ, hoặc qua bài kiểm tra.
- Thẻ mới và thẻ đang learning: chưa có interval tính theo ngày nên không bao giờ quá hạn.

## Ở đâu

- *Tools → Omnia* → **Overdue Guard** ở thanh bên, trong mục **Chấm điểm**. Công tắc ở góc trên bên phải trang của nó, các cài đặt nằm bên dưới.
- Tính năng này không có nút riêng: nó tác động trong màn hình ôn khi bạn trả lời một thẻ quá hạn.
- Khi **Grading Status** đang bật, nhãn trong màn hình ôn báo trước cho bạn, ví dụ *→ Hard do
  Overdue Guard*.
- Khi **Display Interval** đang bật, nhãn của nó hiện interval ngắn hơn mà thẻ sẽ nhận.

## Cách dùng

1. Bật tính năng. Giá trị mặc định là điểm khởi đầu tốt: **Trễ ít nhất** `0.8×`, **Và trễ ít
   nhất** `2 ngày`, **Again khi Hard vẫn chờ quá** `7 ngày`.
   **Đường đi của điểm** ở đầu trang của nó cho thấy các cài đặt này làm gì với một thẻ ví dụ:
   chọn interval của thẻ, số ngày trễ và nút bạn nhấn, nó dẫn thẻ qua các tính năng chấm điểm theo
   thứ tự, tới mức chấm Anki nhận được. Nó thay đổi theo cài đặt khi bạn chỉnh.
2. Ôn như bình thường và nhấn nút nào tùy bạn.
3. Với thẻ quá hạn, điểm được hạ như mô tả bên dưới. **Again** không bao giờ bị đổi.

Một thẻ được tính là **quá hạn** khi cả hai điều sau đều đúng:

- số ngày trễ ÷ interval của thẻ ≥ **Trễ ít nhất**, và
- số ngày trễ ≥ **Và trễ ít nhất**.

"Số ngày trễ" tính từ ngày đến hạn của thẻ, nên thẻ ôn đúng hạn là trễ 0 ngày.

### Ví dụ

Quy tắc đó với giá trị mặc định (tỉ lệ `0.8`, số ngày tối thiểu `2`):

| Interval | Số ngày trễ | Số ngày trễ ÷ interval | Quá hạn? |
|---|---|---|---|
| 10 ngày | 3 | 0.3 | Không |
| 10 ngày | 8 | 0.8 | Có |
| 1 ngày | 1 | 1.0 | Không: dưới "Và trễ ít nhất" |
| 2 ngày | 3 | 1.5 | Có |

- **Thẻ 2 ngày, trễ 3 ngày:** bạn nhấn Good, Overdue Guard hạ xuống Hard. Hard sẽ đưa thẻ quay lại
  sau khoảng 3 ngày, dưới 7, nên điểm giữ là **Hard**.
- **Thẻ 10 ngày, trễ 8 ngày:** Hard thường xếp lịch thẻ xa hơn 7 ngày, nên điểm thành **Again** và
  thẻ được học lại. Tắt **Again khi Hard vẫn chờ quá** (*Không bao giờ*) thì thẻ sẽ giữ ở Hard
  (như trong hình ở đầu *Tác dụng*).

## Lưu ý

> **⚠ Ai quyết định mức chấm**
>
> Các tính năng chấm điểm của Omnia chạy theo một thứ tự cố định. Mỗi tính năng bắt đầu từ mức
> chấm mà tính năng trước để lại, nên **tính năng sau thắng**:
>
> - **0 · Nút bạn bấm**, hoặc **Good** của Auto Flip: mức chấm ban đầu.
> - **1 · Typing Accuracy**: thẻ có ô gõ.
> - **2 · Voice Answer**: chỉ khi bật *Chấm thẻ nói theo độ bao phủ*, và không bao giờ trên thẻ
>   có ô gõ.
> - **3 · Memory Stages**: điểm bài kiểm tra: bài kiểm tra riêng của template (như thẻ Order của
>   mẫu Interview Speaking), hoặc lựa chọn, ô gõ hay phần tự đánh dấu câu nói (cued) của bảng
>   trả lời.
> - **4 · Overdue Guard**: cuối cùng. Nó chỉ hạ mức chấm mà không gì đo được (bước 1 đến 3).
>
> *Tính năng sau thắng:* bạn gõ đáp án của một thẻ đúng 89% (Typing Accuracy: **Good**), và bài
> kiểm tra trong template của thẻ được 1 trên 2 (Memory Stages: **Hard**). Memory Stages đến
> sau, nên **Hard** được ghi lại, dù bạn bấm nút nào. Overdue Guard không đụng tới, kể cả khi
> thẻ trễ hạn.
>
> **Grading Status** hiện quyết định này ngay trên thẻ, ở một góc.

> **⚠ Với FSRS**
>
> - FSRS vốn đã tính tới việc ôn trễ, và Again ghi nhận thẻ là đã quên.
> - Bạn nên cân nhắc tắt **Again khi Hard vẫn chờ quá** (*Không bao giờ*), để một phỏng đoán dựa
>   trên số ngày trễ không bao giờ đánh dấu là đã quên một thẻ mà có thể bạn vẫn nhớ.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Trễ ít nhất** | Trễ bao nhiêu thì tính là quá hạn, theo tỉ lệ của interval. `1.0×` = trễ trọn một interval; cao hơn thì ít khi kích hoạt hơn. |
| **Và trễ ít nhất** | Thẻ không bao giờ quá hạn cho tới khi trễ ít nhất ngần này ngày, bất kể tỉ lệ. Giúp thẻ có interval ngắn không bị bắt chỉ vì trễ một ngày. |
| **Again khi Hard vẫn chờ quá** | Sau khi hạ xuống Hard, dùng Again thay vào nếu Hard sẽ xếp lịch thẻ xa hơn ngần này ngày. Khi tắt, nó ghi *Không bao giờ*: không bao giờ Again. |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Bạn nhấn Good mà thẻ bị chấm Hard hoặc Again | Overdue Guard đã tính thẻ là quá hạn. Bảng chi tiết của Grading Status cho biết lý do, ví dụ *Trễ 12 ngày với interval 10 ngày*. |
| Quá nhiều thẻ thành Again | Tắt **Again khi Hard vẫn chờ quá**, hoặc tăng nó lên. |
| Thẻ chỉ trễ một hai ngày cũng bị bắt | Tăng **Và trễ ít nhất** hoặc **Trễ ít nhất**. |
| Đường đi của điểm ghi "khoảng" một interval | Đó là ước tính theo tùy chọn deck mặc định của Anki: trang cài đặt không có thẻ thật để hỏi Anki. Các mức chấm nó hiện là của quy tắc thật. |
| Một thẻ trễ rất lâu mà không bị hạ điểm | Điểm của nó đã được đo (câu trả lời gõ hoặc nói), và Overdue Guard để nguyên điểm đó; hoặc đó là thẻ mới hay thẻ đang learning. |
| Display Interval và thời gian của Anki phía trên nút Good khác nhau | Bình thường với thẻ quá hạn: Display Interval hiện interval sau khi Overdue Guard đã tác động. |
