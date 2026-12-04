# Typing Accuracy

Typing Accuracy chấm thẻ bạn trả lời bằng cách gõ theo phần bạn gõ đúng được bao nhiêu, để một câu
suýt đúng không bị chấm như một câu bỏ trống.

![Một câu gõ thiếu một chữ cái, được Typing Accuracy chấm Good; nhãn giải thích vì sao](../grading-status/images/typed-answer.png)

## Tác dụng

- **Chấm phần bạn gõ.** Với thẻ bắt bạn gõ đáp án, Anki đánh dấu từng ký tự bạn gõ là đúng, sai
  hay thiếu. Typing Accuracy biến kết quả đó thành một điểm số: số ký tự đúng chia cho tổng số ký
  tự Anki đánh dấu.
- **Chọn điểm ôn từ điểm số.** Điểm được chọn ngay khi mặt đáp án hiện ra. Nút trả lời nào bạn nhấn
  sau đó (kể cả Enter và Space) cũng ghi nhận đúng điểm này.
- **Lưu lại kết quả.** Mọi kết quả cũng được lưu cho một bảng thống kê trên màn hình *Statistics*
  của Anki.

**Nên dùng cho**

- Thẻ có card template chứa ô gõ của chính Anki, như note type có sẵn **Basic (type in the
  answer)**.
- Đáp án là một chuỗi đúng duy nhất, gõ từng ký tự: một từ, một cách viết, một cụm ngắn.

**Tránh dùng cho**

- Thẻ không có ô gõ của Anki: không có gì để chấm, và thẻ được chấm như bình thường.
- Đáp án đúng theo nhiều cách diễn đạt (một câu bạn tự nói lại). Anki so từng ký tự với đáp án duy
  nhất trong field, nên một cách diễn đạt khác dù đúng vẫn bị điểm thấp.
- Bài kiểm tra gõ riêng của template (như thẻ wordweb của mẫu AnkiVocabulary): các ô của nó không
  phải ô của Anki, nên Typing Accuracy không bao giờ thấy chúng.

## Ở đâu

- *Tools → Omnia* → **Typing Accuracy** ở thanh bên, trong mục **Chấm điểm**. Công tắc ở góc trên bên phải trang của nó, các cài đặt nằm bên dưới.
- Dòng **Các dải điểm** trên trang của nó là một thanh trượt với ba tay kéo (**Again khi dưới**,
  **Mốc đạt**, **Easy từ**) và bốn dải nằm giữa chúng.
- Dưới thanh trượt, ô cạnh tên mỗi mốc nhận một giá trị chính xác (`0.72` cũng được; tay kéo nhích
  từng bước `0.05`).
- Nếu **Display Interval** đang bật, nhãn "interval: …" của nó hiện interval của điểm sẽ thật sự
  được ghi nhận.

## Cách dùng

1. Bật Typing Accuracy.
2. Ôn một thẻ có ô gõ: gõ đáp án rồi nhấn Enter.
3. Mặt đáp án hiện phép so sánh của Anki, và Typing Accuracy chọn điểm theo điểm số của bạn.
4. Nhấn nút trả lời nào cũng được: điểm đã chọn được ghi nhận.

Điểm số rơi vào một trong bốn dải, từ thấp đến cao. Mỗi dải luôn cho cùng một điểm:

| Điểm số | Điểm ôn |
|---|---|
| dưới mốc Again | Again |
| từ mốc Again tới dưới mốc đạt | Hard |
| từ mốc đạt tới dưới mốc Easy | Good |
| từ mốc Easy trở lên | Easy |

- Mỗi mốc thuộc về dải phía trên nó: điểm số đúng bằng mốc đạt là Good.
- Dải được chuyển sang **Không** thì không chọn điểm nào: nút bạn nhấn được tính như bình thường.
- Mặc định không có dải Again (mốc của nó ở `0`) và không có dải Easy, nên điểm chỉ là Hard (dưới
  mốc đạt `0.70`) hoặc Good.

### Chỉnh các dải

- **Dời một mốc:** kéo tay kéo của nó, hoặc gõ giá trị vào ô của nó. Tay kéo dừng lại ở mốc bên
  cạnh; nó không bao giờ đẩy mốc khác đi theo.
- **Thêm dải Again:** kéo tay kéo bên trái lên khỏi `0`, ví dụ tới `0.40`. Với FSRS, một câu trả
  lời sai gần hết sẽ được ghi là đã quên, còn câu suýt đúng vẫn là Hard.
- **Thêm dải Easy:** khi chưa có dải này, tay kéo Easy chờ dưới dạng một vòng tròn rỗng ngay sau
  đầu phải của thanh trượt. Kéo nó vào, hoặc gõ giá trị vào ô **Easy từ**.
- **Chỉ cho Easy khi gõ đúng hoàn toàn:** kéo tay kéo Easy tới đầu phải của thanh trượt và thả ở
  đó, gõ `1` vào ô **Easy từ**, hoặc chọn tay kéo Easy rồi nhấn mũi tên phải cho tới khi nó ghi
  `1`. Dải Easy khi đó là một dải hẹp ở đầu phải.
- **Mọi câu đạt đều Easy:** đặt mốc Easy bằng mốc đạt.
- **Bỏ dải Easy:** kéo tay kéo của nó ra khỏi đầu phải của thanh trượt và thả ở đó, nhấn **End**
  khi đang chọn nó, xóa trống ô **Easy từ**, hoặc gõ `0` (hay bất kỳ giá trị nào dưới mốc đạt) vào
  ô đó.
- **Chuyển một dải sang Không:** nhấn vào dải đó. Nó sẽ ghi **Không**; nhấn lần nữa để bật lại.
- **Hai tay kéo cùng một chỗ:** nhấn vào đó rồi kéo. Kéo sang phải lấy mốc cao hơn, kéo sang trái
  lấy mốc thấp hơn.
- **Bàn phím:** khi đang chọn một tay kéo, phím mũi tên dời nó một bước, Page Up / Page Down dời
  mười bước.

### Ví dụ

Thẻ hỏi từ có nghĩa *làm ai đó cực kỳ hứng thú*. Bạn gõ `fasinate`: đúng 89%, nên Typing Accuracy
chấm **Good** với các mốc mặc định, dù bạn hay Auto Flip nhấn nút nào. Nếu gõ `fasc` thì thẻ bị chấm
**Hard**.

Giờ thêm một dải Easy từ `0.95` (xem *Chỉnh các dải*), giữ mốc đạt `0.70` và không có dải Again.
Với từ `necessary`:

| Bạn gõ | Điểm số | Điểm ôn |
|---|---|---|
| `necessary` | 1.00 | Easy |
| `necesary` | 0.89 | Good |
| `nesesary` | 0.74 | Good |
| `nesry` | 0.56 | Hard |
| không gõ gì | 0 | Hard |

## Cách tính điểm số

- Điểm số **không phải** là "số chữ cái đúng trên số chữ cái của từ".
- Khi bạn gõ sai, Anki hiện dòng bạn gõ và, dưới một mũi tên, dòng đúng. Mọi ký tự được đánh dấu
  trên cả hai dòng đều được tính: chữ khớp được tính hai lần, mỗi chỗ thiếu một lần.
- Các điểm số trên đây đúng như phép so sánh của chính Anki cho ra.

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

> **⚠ Nút bạn bấm không đổi được điểm đã đo**
>
> - Điểm đã đo thay cho nút bạn nhấn: Easy sau một câu gõ đúng hoàn toàn vẫn được ghi là Good khi
>   chưa có dải Easy.
> - Muốn tự chấm thẻ gõ trong một dải, chuyển dải đó sang **Không**.
> - Câu trả lời trống được 0 điểm, nên rơi vào dải thấp nhất (mặc định là Hard).

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Các dải điểm** | Ba mốc (Again khi dưới, Mốc đạt, Easy từ) và bốn dải giữa chúng; nhấn vào một dải để chuyển nó sang **Không**. |
| **Hiện thống kê** | Thêm một thẻ Typing Accuracy vào màn hình *Statistics* của Anki: một biểu đồ vòng và phần chia Good / Bad / Miss / Empty của các câu bạn đã gõ. Khi tắt, việc chấm điểm vẫn chạy; chỉ bảng thống kê bị ẩn. |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có điểm nào được chọn | Thẻ không có field để gõ, hoặc dải đó đang được chuyển sang **Không**. |
| Luôn là **Hard** | Câu trả lời để trống, hoặc mốc đạt cao hơn bạn nghĩ: kiểm tra giá trị trong ô của nó. |
| Không bao giờ ra **Again** | Không có dải Again: mốc của nó đang ở `0`. |
| Không bao giờ ra **Easy** | Không có dải Easy (ô của nó đang trống), hoặc mốc Easy cao hơn mức bạn đạt được (`1.00` cần gõ đúng hoàn toàn). |
| Điểm thay đổi sau khi đồng bộ | Một thiết bị dùng Omnia cũ hơn đã lưu cài đặt riêng của nó: cập nhật Omnia trên thiết bị đó nữa. |
| Nhãn interval hiện sai điểm | Omnia bản cũ vẽ nhãn trước khi chọn điểm: cập nhật Omnia. |
