# Auto Flip

Auto Flip ôn giúp bạn, rảnh tay: nó hiện câu hỏi trong vài giây, lật thẻ, rồi vài giây sau trả lời
**Good** thay bạn. Nó chờ âm thanh của thẻ phát xong trước, và một vòng tròn ở góc màn hình đếm
ngược tới bước tiếp theo. Rất hợp với deck luyện nghe và những lúc ôn thụ động.

## Ở đâu

*Tools → Omnia* → ô **Ôn tập** → **Auto Flip** → bật công tắc → *Thiết lập…*.

Khi tính năng đang bật, bạn có thêm:

- *Tools → Omnia · Auto-Flip (Ctrl+J)*: chạy hoặc tạm dừng nó trong lúc ôn.
- Trong danh sách deck, menu bánh răng của từng deck → **Omnia: Auto-Flip…**: khoảng chờ riêng cho
  deck đó, hoặc tắt Auto Flip trong deck đó.

## Cách dùng

1. Bật Auto Flip, đặt hai khoảng chờ trong *Thiết lập…* (mặc định mỗi khoảng 3 giây) rồi nhấn
   **Lưu**.
2. Bắt đầu ôn. Mỗi lần mở Anki, Auto Flip bắt đầu ở trạng thái **tạm dừng**: nhấn `Ctrl+J` (`Cmd+J`
   trên macOS) để chạy. Nhấn lần nữa để tạm dừng.
3. Một vòng tròn ở góc đếm ngược. Khi hết giờ, câu hỏi lật sang đáp án; khi vòng tiếp theo hết giờ,
   thẻ được trả lời Good và thẻ tiếp theo hiện ra.
4. Muốn tự xử lý một thẻ, nhấn `Enter` khi vòng tròn đang đếm: đếm ngược dừng lại và vòng tròn báo
   đã hủy. Nhấn `Enter` lần nữa để tự lật hoặc tự trả lời. Bạn luôn có thể nhấn nút trả lời bất cứ
   lúc nào.
5. Muốn đặt khoảng chờ riêng cho một deck, mở menu bánh răng của deck → **Omnia: Auto-Flip…**. Bỏ
   chọn **Dùng khoảng chờ chung cho deck này** rồi đặt hai khoảng chờ, hoặc bỏ chọn **Tự lật trong
   deck này** để Auto Flip không chạy trong deck đó.

Chế độ **Bán tự động** (*Chế độ* trong *Thiết lập…*) để câu hỏi cho bạn: bạn tự lật thẻ bằng
`Enter` hoặc `Space`, sau đó đáp án được chấm Good khi hết khoảng chờ của đáp án.

## Ví dụ

Chế độ *Tự động*, 4 giây ở câu hỏi, 2 giây ở đáp án, **Chờ âm thanh** đang bật. Mặt trước phát một
từ dài 3 giây, mặt sau phát một câu dài 5 giây:

| Thời điểm | Chuyện gì xảy ra |
|---|---|
| 0–3 s | Từ được phát. |
| 3–7 s | Vòng tròn đếm ngược 4 giây. |
| 7 s | Đáp án hiện ra và câu được phát. |
| 12–14 s | Vòng tròn đếm ngược 2 giây. |
| 14 s | Thẻ được trả lời Good; thẻ tiếp theo hiện ra. |

Điểm Good này đi qua các tính năng chấm điểm khác của Omnia giống như khi bạn tự nhấn nút: với thẻ
quá hạn, **Overdue Guard** có thể hạ nó xuống Hard, và với thẻ có ô gõ, **Typing Accuracy** chấm
theo những gì bạn đã gõ. **Grading Status** cho bạn biết tính năng nào sẽ tác động.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Chế độ** | *Tự động*: Omnia lật câu hỏi và trả lời thẻ. *Bán tự động*: bạn tự lật câu hỏi; chỉ đáp án được tính giờ. |
| **Chờ ở câu hỏi (giây)** | Câu hỏi hiện bao lâu trước khi lật (`0` = lật ngay). Không dùng ở chế độ Bán tự động. |
| **Chờ ở đáp án (giây)** | Đáp án hiện bao lâu trước khi thẻ được trả lời Good (`0` = ngay lập tức). |
| **Chờ âm thanh** | Chỉ bắt đầu đếm khi âm thanh của mặt đó đã phát xong, kể cả âm thanh template tự phát. |
| **Hiện đồng hồ** | Hiện vòng tròn đếm ngược. Tắt: đồng hồ vẫn chạy, chỉ không hiện vòng tròn. |

Khoảng chờ riêng của deck được ưu tiên hơn các giá trị này. Thẻ ôn trong filtered deck dùng cài đặt
của deck gốc của nó.

## Khi có gì đó không đúng

| Bạn thấy | Nguyên nhân thường gặp / cách xử lý |
|---|---|
| Không có gì xảy ra | Auto Flip đang tạm dừng: nhấn `Ctrl+J`. Mỗi lần mở Anki nó đều bắt đầu ở trạng thái tạm dừng. |
| Chạy ở mọi deck trừ một deck | Trong menu bánh răng của deck đó → **Omnia: Auto-Flip…**, mục **Tự lật trong deck này** đang bỏ chọn. |
| Khoảng chờ không như bạn đặt | Deck đó có khoảng chờ riêng (menu bánh răng của deck → **Omnia: Auto-Flip…**). |
| Thẻ lật giữa chừng khi âm thanh đang phát | **Chờ âm thanh** đang tắt. |
| Câu hỏi không bao giờ tự lật | Đang ở chế độ *Bán tự động*, hoặc thẻ đang hỏi bạn một câu trước (câu hỏi của Memory Stages), và Auto Flip chờ bạn trả lời. |
| Thẻ bị chấm Hard hoặc Again, không phải Good | Overdue Guard hoặc Typing Accuracy đã đổi điểm. Khi **Grading Status** đang bật, nhãn của nó cho biết tính năng nào. |
| Thẻ tự lật khi bạn đang trả lời bằng giọng nói | Đồng hồ vẫn chạy trong lúc bạn ghi âm. Tạm dừng bằng `Ctrl+J` hoặc đặt khoảng chờ dài hơn cho deck đó. |
