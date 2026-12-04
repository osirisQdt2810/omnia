# Auto Flip

Auto Flip ôn giúp bạn, rảnh tay: nó hiện câu hỏi trong vài giây, lật thẻ, rồi vài giây sau trả lời
**Good** thay bạn.

![Trang của Auto Flip trong cài đặt của Omnia: công tắc ở trên, dòng thời gian của một thẻ ngay dưới, các cài đặt bên dưới](images/settings-pane.png)

## Tác dụng

- **Lật và trả lời theo giờ.** Câu hỏi hiện vài giây rồi lật sang đáp án; vài giây sau thẻ được trả
  lời **Good** và thẻ tiếp theo hiện ra.
- **Chờ âm thanh.** Nó chờ âm thanh của thẻ phát xong trước, và một vòng tròn ở góc màn hình đếm
  ngược tới bước tiếp theo.
- **Nhường bạn khi cần.** Nhấn `Enter` để tự xử lý một thẻ; nút trả lời dùng được bất cứ lúc nào.

**Nên dùng cho**

- Deck luyện nghe và những lúc ôn thụ động: thẻ bạn chỉ nhìn và nghe.
- Thẻ gõ, ở chế độ **Bán tự động**: bạn tự lật thẻ sau khi gõ, rồi mặt đáp án mới được tính giờ.
- Thẻ cued nói to của Memory Stages (*Cách trả lời: Say*), ở chế độ **Bán tự động**: khi bạn lật mặt
  câu hỏi, thẻ hỏi bạn đánh dấu, Auto Flip chờ bạn, và thẻ được chấm theo đánh dấu đó.

**Tránh dùng cho**

- Thẻ có template chạy một bài kiểm tra lâu hơn khoảng chờ ở câu hỏi, ở chế độ *Tự động*: bài kiểm
  tra chưa xong thì không báo điểm, nên thẻ chỉ nhận Good bình thường. Thẻ Order của mẫu Interview
  Speaking là một ví dụ: nó không được chờ. (Bảng trả lời của Memory Stages thì khác: Auto Flip chờ
  lựa chọn hoặc ô gõ của nó.)
- Thẻ cued nói to của Memory Stages, ở chế độ *Tự động*: Auto Flip tự lật mặt câu hỏi, nên gợi ý chỉ
  là gợi ý thường, không có gì được đo, và thẻ nhận Good của Auto Flip.
- Thẻ **Truth** của Memory Stages không có ô gõ: đồng hồ chấm nó Good, điều đó không nói gì về việc
  bạn có nhớ hay không.
- Thẻ bạn trả lời bằng giọng nói: đồng hồ vẫn chạy trong lúc bạn ghi âm.

## Ở đâu

- *Tools → Omnia* → **Auto Flip** ở thanh bên, trong mục **Ôn tập**. Công tắc ở góc trên bên phải trang của nó, các cài đặt nằm bên dưới.
- *Tools → Omnia · Auto-Flip (Ctrl+J)*: chạy hoặc tạm dừng nó trong lúc ôn.
- Trong danh sách deck, menu bánh răng của từng deck → **Omnia: Auto-Flip…**: khoảng chờ riêng cho
  deck đó, hoặc tắt Auto Flip trong deck đó.

## Cách dùng

1. Bật Auto Flip và đặt hai khoảng chờ trên trang của nó (**Câu hỏi hiện trong** và **Đáp án hiện
   trong**, mặc định mỗi khoảng 3 giây). Thay đổi được lưu ngay khi bạn chỉnh; **Hoàn tác** trong
   thông báo hiện ra sẽ lấy lại thay đổi đó. Dòng thời gian ở đầu trang đổi theo cài đặt của bạn:
   âm thanh nó chờ, câu hỏi, lúc lật, đáp án, rồi Good, cùng vòng đếm ngược bên cạnh.
2. Bắt đầu ôn. Mỗi lần mở Anki, Auto Flip bắt đầu ở trạng thái **tạm dừng**: nhấn `Ctrl+J`
   (`Cmd+J` trên macOS) để chạy. Nhấn lần nữa để tạm dừng.
3. Một vòng tròn ở góc đếm ngược. Khi hết giờ, câu hỏi lật sang đáp án; khi vòng tiếp theo hết
   giờ, thẻ được trả lời Good và thẻ tiếp theo hiện ra.
4. Muốn tự xử lý một thẻ, nhấn `Enter` khi vòng tròn đang đếm: đếm ngược dừng lại và vòng tròn báo
   đã hủy. Nhấn `Enter` lần nữa để tự lật hoặc tự trả lời. Bạn luôn có thể nhấn nút trả lời bất cứ
   lúc nào.
5. Muốn đặt khoảng chờ riêng cho một deck, mở menu bánh răng của deck → **Omnia: Auto-Flip…**. Bỏ
   chọn **Dùng khoảng chờ chung cho deck này** rồi đặt hai khoảng chờ, hoặc bỏ chọn **Tự lật trong
   deck này** để Auto Flip không chạy trong deck đó.

Chế độ **Bán tự động** (*Chế độ* trên trang của nó) để câu hỏi cho bạn: bạn tự lật thẻ bằng
`Enter` hoặc `Space`, sau đó đáp án được chấm Good khi hết khoảng chờ của đáp án. Khi đó dòng thời
gian vẽ câu hỏi bằng nét đứt: nó chờ bạn, không chờ đồng hồ.

### Ví dụ

Trở lại chế độ *Tự động*, giả sử câu hỏi hiện trong 4 giây và đáp án trong 2 giây, với **Chờ audio
của thẻ** đang bật. Một thẻ hiện ra, mặt trước phát một từ dài 3 giây, mặt sau phát một câu dài
5 giây:

| Thời điểm | Chuyện gì xảy ra |
|---|---|
| 0–3 s | Từ được phát. |
| 3–7 s | Vòng tròn đếm ngược 4 giây. |
| 7 s | Đáp án hiện ra và câu được phát. |
| 12–14 s | Vòng tròn đếm ngược 2 giây. |
| 14 s | Thẻ được trả lời Good; thẻ tiếp theo hiện ra. |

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

> **⚠ Good của Auto Flip là một lần bấm nút, không phải một phép đo**
>
> - Điểm Good này đi qua các tính năng chấm điểm khác của Omnia giống như khi bạn tự nhấn nút: với
>   thẻ quá hạn, **Overdue Guard** có thể hạ nó xuống Hard, và với thẻ có ô gõ, **Typing Accuracy**
>   chấm theo những gì bạn đã gõ.
> - **Chế độ** là một cài đặt chung cho mọi deck. Menu bánh răng của deck chỉ đổi khoảng chờ của
>   deck đó, hoặc tắt Auto Flip ở đó.
> - Khoảng chờ riêng của deck được ưu tiên hơn các giá trị trên trang của Auto Flip. Thẻ ôn trong
>   filtered deck dùng cài đặt của deck gốc của nó.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Chế độ** | *Tự động*: Omnia lật câu hỏi và trả lời thẻ. *Bán tự động*: bạn tự lật câu hỏi; chỉ đáp án được tính giờ. |
| **Câu hỏi hiện trong** | Câu hỏi hiện bao lâu trước khi lật, tính bằng giây (`0` = lật ngay). Không dùng ở chế độ Bán tự động. |
| **Đáp án hiện trong** | Đáp án hiện bao lâu trước khi thẻ được trả lời Good, tính bằng giây (`0` = ngay lập tức). |
| **Chờ audio của thẻ** | Chỉ bắt đầu đếm khi âm thanh của mặt đó đã phát xong, kể cả âm thanh template tự phát. |
| **Hiện vòng đếm ngược** | Hiện vòng tròn đếm ngược. Tắt: đồng hồ vẫn chạy, chỉ không hiện vòng tròn. |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có gì xảy ra | Auto Flip đang tạm dừng: nhấn `Ctrl+J`. Mỗi lần mở Anki nó đều bắt đầu ở trạng thái tạm dừng. |
| Chạy ở mọi deck trừ một deck | Trong menu bánh răng của deck đó → **Omnia: Auto-Flip…**, mục **Tự lật trong deck này** đang bỏ chọn. |
| Khoảng chờ không như bạn đặt | Deck đó có khoảng chờ riêng (menu bánh răng của deck → **Omnia: Auto-Flip…**). |
| Thẻ lật giữa chừng khi âm thanh đang phát | **Chờ audio của thẻ** đang tắt. |
| Câu hỏi không bao giờ tự lật | Đang ở chế độ *Bán tự động*, hoặc thẻ đang hỏi bạn một câu trước (câu hỏi của Memory Stages), và Auto Flip chờ bạn trả lời. |
| Thẻ bị chấm Hard hoặc Again, không phải Good | Overdue Guard hoặc Typing Accuracy đã đổi điểm. Khi **Grading Status** đang bật, nhãn của nó cho biết tính năng nào. |
| Thẻ tự lật khi bạn đang trả lời bằng giọng nói | Đồng hồ vẫn chạy trong lúc bạn ghi âm. Tạm dừng bằng `Ctrl+J` hoặc đặt khoảng chờ dài hơn cho deck đó. |
