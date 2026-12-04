# Grading Status

Grading Status đặt một nhãn nhỏ trong thanh dưới cùng của Anki, ngay sau nút **Edit**, cho biết
những tính năng nào của Omnia sẽ đổi điểm của thẻ đang hiện, và thẻ sắp được chấm điểm gì.

![Mặt câu hỏi: nhãn liệt kê Good của Auto Flip, Gõ và Quá hạn, cùng kết quả của thẻ trước](images/question-label.png)

## Tác dụng

- **Gọi tên các tính năng sẽ tác động.** Một vài tính năng của Omnia có thể đổi điểm của thẻ:
  **Typing Accuracy** chấm theo những gì bạn gõ, **Memory Stages** theo một câu đố trong card
  template, **Overdue Guard** hạ điểm của thẻ bạn để quá lâu, và **Auto Flip** trả lời Good thay
  bạn sau một khoảng chờ. Khi bật vài tính năng, một thẻ bị chấm Hard có thể trông như một điều bí
  ẩn; nhãn cho biết ai đã làm.
- **Hiện điểm sắp chấm.** Ở mặt đáp án, nhãn cho biết điểm thẻ sắp nhận và ai quyết định.
- **Tự giải thích.** Rê chuột lên nhãn để xem trạng thái và một dòng lý do của mọi tính năng đang
  hoạt động, trong một bảng mở ra phía trên thanh; nhấn vào nhãn để giữ bảng mở.

**Nên dùng cho**

- Mọi bộ sưu tập có hơn một tính năng chấm điểm đang bật. Nhãn hiện sẵn.

**Tránh dùng cho**

- Không cần ẩn nó: khi nhãn vướng, hãy bật **Chỉ biểu tượng** thay vì ẩn hẳn, để lý do vẫn chỉ
  cách một lần rê chuột.

## Ở đâu

- *Tools → Omnia* → nút ⚙ bên trái mục **Chấm điểm** ở thanh bên (**Cài đặt: Chấm điểm**) →
  tab **Grading Status**. Grading Status không phải một tính năng để bật: nhãn lúc nào cũng có
  sẵn, và tab này chứa phần cài đặt của nó.
- Trong màn hình ôn: thanh dưới cùng của Anki, ngay sau nút **Edit** (sau nút 🎤 của Voice Answer
  khi tính năng đó bật). **Vị trí** có thể dời nhãn sang một góc của vùng thẻ.

## Cách dùng

1. Bật các tính năng chấm điểm bạn muốn. Nhãn hiện sẵn.
2. Ôn như thường lệ. Ở **mặt câu hỏi**, nhãn liệt kê những tính năng sẽ tác động lên thẻ này.
3. Lật đáp án. Nhãn giờ ghi điểm sắp chấm, ví dụ *→ Good do Typing Accuracy*.
4. **Rê chuột** lên nhãn: bảng chi tiết mở ra phía trên thanh. **Nhấn** vào nhãn để giữ bảng mở;
   nhấn lần nữa, nhấn **Esc** hoặc bấm vào bất kỳ chỗ nào trên thẻ để đóng. Thẻ kế tiếp cũng đóng
   nó.

### Ví dụ

Giả sử một thẻ gõ hiện ra khi Auto Flip đang chạy và Overdue Guard đang bật. Ở mặt câu hỏi,
nhãn ghi:

> ⚖ Tự lật Good · Gõ · Quá hạn
>
> Thẻ trước: Hard do Overdue Guard

Bạn gõ từ thiếu một chữ cái và đáp án hiện ra. Nhãn ghi *→ Good do Typing Accuracy*, và bảng của
nó giải thích: Auto Flip *sẽ chấm Good*, Typing Accuracy *đã đo: Good* (gõ đúng 89%), Overdue
Guard *nhường lại*.

![Mặt đáp án: "→ Good do Typing Accuracy", với bảng chi tiết đang mở](images/typed-answer.png)

## Nhãn hiện gì

**Ở mặt câu hỏi**, những tính năng sẽ tác động lên thẻ này:

> ⚖ Tự lật Good · Gõ · Quá hạn

- Tính năng đang bật nhưng không động tới thẻ này (không có ô gõ, thẻ chưa quá hạn, Auto Flip đang
  tạm dừng) không có mặt trong nhãn.
- Khi không tính năng nào tác động, nhãn ghi *nút bạn nhấn được giữ nguyên*: nút bạn nhấn chính là
  điểm.
- Khi mọi tính năng chấm điểm đều tắt thì không có nhãn nào.
- Nếu một tính năng đã quyết định điểm của thẻ trước, một dòng thứ hai nhỏ hơn sẽ cho biết, ví dụ
  *Thẻ trước: Hard do Overdue Guard*.

**Ở mặt đáp án**, điểm thẻ sắp nhận và ai quyết định:

> ⚖ → Hard do Overdue Guard

| Nhãn ghi | Nghĩa là |
|---|---|
| *→ Good do Typing Accuracy* | Câu bạn gõ đã được đo; điểm đó thay cho nút bạn nhấn, nút nào cũng vậy. |
| *→ Hard do Overdue Guard* | Thẻ đang quá hạn, nên Good bị hạ xuống Hard (hoặc Again, với thẻ đã để quá lâu). |
| *→ Good do Auto Flip* | Auto Flip sẽ trả lời Good khi đồng hồ của nó hết giờ. |
| *→ nút bạn nhấn được giữ nguyên* | Không gì đổi nút bạn nhấn. |

Câu trả lời gõ hoặc câu đố trong template được chấm một chút sau khi đáp án hiện ra; nhãn tự cập
nhật khi có điểm.

## Bảng chi tiết

Rê chuột lên nhãn, hoặc nhấn vào để giữ nó mở, để xem mọi tính năng đang hoạt động, mỗi tính năng có:

- **trạng thái** của nó, như *đang bật*, *đã đo: Good*, *quá hạn → Hard*, *đang chờ trả lời bài
  kiểm tra*, *tạm dừng (Ctrl+J)* hoặc *không áp dụng*;
- **một dòng lý do**, như *Trễ 12 ngày với interval 10 ngày* hoặc *Gõ đúng 82%*.

Ngoài ra trong bảng:

- Tính năng không tác động lên thẻ này được liệt kê mờ đi.
- Ở mặt đáp án, khi đã có điểm đo được (từ phần gõ hoặc câu đố), Overdue Guard hiện là *nhường
  lại*: nó chỉ hạ những điểm không do đo đạc.
- Ở mặt câu hỏi, bảng còn cho biết kết quả của thẻ trước và lý do.
- Tính năng đang tắt không bao giờ được liệt kê.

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
> **Grading Status** hiện quyết định này ngay trong thanh dưới cùng của Anki, sau nút Edit.

> **⚠ Ẩn nhãn, hoặc cho nó khỏi vướng**
>
> - Muốn nhãn không vướng mà vẫn ở ngay đó khi cần, bật **Chỉ biểu tượng**.
> - Muốn bỏ hẳn, tắt **Hiện nhãn** (⚙ Cài đặt: Chấm điểm → Grading Status).
> - Trong thanh dưới cùng, nhãn không bao giờ che thẻ, và không bao giờ xê dịch hay che các nút trả
>   lời của Anki: nhãn dài được cắt ngắn (bảng chi tiết ghi đầy đủ); khi cửa sổ hẹp chỉ còn ⚖, và
>   khi rất hẹp thì nhãn được bỏ đi.
> - Ở một góc, nhãn nổi trên thẻ mà không đẩy thẻ đi. Nó không bao giờ che các nút trả lời của
>   Anki, và các góc trên chừa chỗ cho cờ và ngôi sao đánh dấu của Anki.
> - Khi bật tùy chọn **Hide bottom bar during review** của Anki, nhãn hiện cùng thanh khi bạn đưa
>   chuột xuống đó. Muốn nhãn luôn trong tầm mắt, hãy chọn một góc.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Hiện nhãn** | Bật sẵn; tắt đi để bỏ nhãn. Nếu trước đây bạn đã tắt Grading Status trong một phiên bản Omnia cũ, nhãn bắt đầu ở trạng thái ẩn; bật mục này để nhãn hiện lại. |
| **Vị trí** | Nơi nhãn nằm: **Thanh dưới cùng, sau nút Edit** (mặc định), hoặc một góc của vùng thẻ: trên bên phải, trên bên trái, dưới bên phải hoặc dưới bên trái. Dưới bên phải chừa chỗ cho vòng đếm ngược của Auto Flip. Góc đã chọn ở một phiên bản Omnia cũ được giữ nguyên. |
| **Chỉ biểu tượng** | Chỉ hiện biểu tượng ⚖; rê chuột hoặc nhấn vào để xem phần còn lại. |

**Vị trí** và **Chỉ biểu tượng** mờ đi khi **Hiện nhãn** đang tắt; giá trị của chúng vẫn được giữ.
Thay đổi có hiệu lực ngay khi bạn chỉnh; nhãn theo nó từ thẻ kế tiếp. Đầu tab hiện mặt đáp án của
một thẻ ví dụ, với nhãn nằm ở chỗ **Vị trí** đặt nó, đúng như nó sẽ hiện.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không thấy nhãn | Kiểm tra **Hiện nhãn** đang bật (⚙ Cài đặt: Chấm điểm → Grading Status) và có ít nhất một tính năng chấm điểm (Typing Accuracy, Memory Stages, Overdue Guard, Auto Flip) đang bật, rồi mở thẻ tiếp theo: nhãn được vẽ khi một thẻ hiện ra. |
| Một tính năng bạn đã bật không được liệt kê | Nó chỉ được liệt kê khi đang bật; tính năng đang bật nhưng không tác động lên thẻ này có trong bảng chi tiết, mờ đi, kèm lý do. |
| Gõ được liệt kê là "không áp dụng" | Mặt trước của thẻ không có ô gõ, nên không có gì để đo. |
| Memory Stages không được liệt kê cho một thẻ câu đố | Nó được liệt kê ngay khi template báo điểm. Trước đó, nó chỉ được liệt kê là *đang chờ trả lời bài kiểm tra* khi template gửi điểm theo cách mà [hướng dẫn Memory Stages](../memory-stages/README.md) mô tả. |
| Auto Flip ghi "tạm dừng (Ctrl+J)" | Auto Flip bắt đầu ở trạng thái tạm dừng mỗi phiên; nhấn Ctrl+J trong màn hình ôn để chạy nó. |
| Nhãn che mất một phần thẻ | Đặt **Vị trí** là **Thanh dưới cùng, sau nút Edit** hoặc một góc khác, hoặc bật **Chỉ biểu tượng**. |
| Sau khi cập nhật, nhãn vẫn ở một góc | Cài đặt của bạn giữ góc mà phiên bản cũ đã lưu. Đặt **Vị trí** là **Thanh dưới cùng, sau nút Edit**. |
| Không có nhãn sau nút **Edit**, hoặc chỉ có ⚖ | Cửa sổ quá hẹp: nhãn nhường chỗ cho các nút trả lời của Anki, trước hết chỉ còn ⚖, rồi bỏ hẳn, và dưới khoảng 580 pixel thì Anki ẩn luôn nút Edit. Hãy kéo rộng cửa sổ, hoặc chọn một góc. |
