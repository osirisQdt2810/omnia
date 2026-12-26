# Auto Flip

## Cách dùng

Auto Flip tự lật thẻ và bấm **Good** giúp bạn sau một khoảng chờ.

Bản cải tiến của add-on [Automatically flip cards 2](https://ankiweb.net/shared/info/1226543617).

Bạn ôn một deck luyện nghe, rảnh tay:

1. **Đặt hai khoảng chờ.** Bật Auto Flip. Trên trang của nó, đặt **Câu hỏi hiện trong** và
   **Đáp án hiện trong** (mặc định mỗi khoảng 3 giây). Dòng thời gian ở đầu trang đổi theo cài đặt.
   - **Cách lật thẻ** có ba chế độ, nằm cạnh nhau:
     - *Tự động*: nó lật câu hỏi, rồi tự qua thẻ ở đáp án.
     - *Bán tự động: chỉ tự qua thẻ*: bạn tự lật câu hỏi bằng `Enter` hoặc `Space`; chỉ đáp án
       được tính giờ.
     - *Bán tự động: chỉ tự lật*: nó lật câu hỏi khi hết giờ; bạn tự qua thẻ ở đáp án, bằng nút
       trả lời hoặc bằng giọng nói ([Voice Answer](../voice-answer/README.vi.md#qua-thẻ-bằng-giọng-nói)).
   - Qua thẻ ghi mức điểm mặc định, **Good**, hoặc mức điểm Voice Answer hay Answer Grading đã đo.
   - Nút ⓘ sau tên một cài đặt giải thích nó theo từng phần, kèm một ví dụ và điều cần chú ý.

   ![Trang của Auto Flip: dòng thời gian của một thẻ, rồi Cách lật thẻ và hai khoảng chờ](images/01-pane.vi.png)

   ![Nút ⓘ của Câu hỏi hiện trong đang mở, chia thành các phần có tiêu đề in đậm](images/07-info-sections.vi.png)
2. **Cho nó chạy.** Bắt đầu ôn và nhấn `Ctrl+J` (`Cmd+J` trên macOS). Mỗi lần mở Anki, Auto Flip
   bắt đầu ở trạng thái tạm dừng. Một vòng tròn ở góc đếm ngược thời gian của câu hỏi.
   - Khi **Chờ audio của thẻ** đang bật, vòng chỉ bắt đầu đếm khi audio phát xong.
   - Tắt **Hiện vòng đếm ngược** thì vòng tròn ẩn đi; đồng hồ vẫn chạy.

   ![Mặt câu hỏi: vòng đếm ngược ở góc dưới bên phải](images/02-question-ring.vi.png)
3. **Nghe đáp án.** Khi vòng tròn hết giờ, thẻ lật sang đáp án. Đáp án được phát, và vòng tròn
   đếm ngược lần nữa.

   ![Mặt đáp án, với vòng đếm ngược của nó](images/03-answer-ring.vi.png)
4. **Để nó chấm.** Khi vòng tròn hết giờ lần nữa, thẻ được trả lời Good và thẻ tiếp theo hiện ra.
   Nhãn sau nút **Edit** báo trước điều đó: *Tự lật Good*.

   ![Thanh dưới cùng: nhãn sau Edit ghi "Tự lật Good"](images/04-label.vi.png)
5. **Tự xử lý một thẻ.** Nhấn `Enter` khi vòng tròn đang đếm: đếm ngược dừng lại và vòng tròn báo
   đã hủy. Nhấn `Enter` lần nữa để tự lật hoặc tự trả lời. Nút trả lời luôn dùng được.

   ![Một thẻ đã hủy: vòng tròn đã dừng, nhãn ghi "nút bạn nhấn được giữ nguyên"](images/05-cancelled.vi.png)
6. **Đặt khoảng chờ riêng cho một deck.** Trong danh sách deck, mở menu bánh răng của deck →
   **Omnia: Auto-Flip…**. Bỏ chọn **Dùng khoảng chờ chung cho deck này** rồi đặt hai khoảng chờ.
   Bỏ chọn **Tự lật trong deck này** để Auto Flip không chạy trong deck đó.

   ![Hộp thoại của deck: Dùng khoảng chờ chung cho deck này, Tự lật trong deck này, hai khoảng chờ](images/06-deck-dialog.vi.png)

## Lưu ý

- **Các tính năng chấm điểm khác:** Good của nó là một lần bấm nút, không phải một phép đo. Answer
  Grading và Voice Answer thay nó, còn Overdue Guard có thể hạ nó xuống Hard. Thứ tự
  chấm điểm: xem [Grading Status](../grading-status/README.md).
- **Thẻ gõ:** ở chế độ *Tự động*, đồng hồ lật thẻ trong lúc bạn đang gõ. Dùng *Bán tự động: chỉ
  tự qua thẻ*, hoặc bỏ chọn **Tự lật trong deck này** cho deck đó.
- **Lượt 1 của Voice Answer:** với **Khi trả lời đúng: qua thẻ**, **Khi trả lời sai: nói lại** hay
  *“done”* của Voice Answer, Auto Flip không tạm dừng: bên nào qua thẻ trước thì thắng, bên kia dừng
  lại. Nếu nó qua thẻ trước khi bạn kịp nói lại, hãy tăng thời gian chờ mặt sau của nó, hoặc dùng *Bán
  tự động: chỉ tự lật* để mặt đáp án chỉ do giọng nói của bạn quyết định.
- **Hỏi Trợ lý:** khi [bảng 💬](../assistant/README.vi.md) còn mở, thẻ không tự lật hay qua thẻ. Đóng bảng thì nó
  đếm lại từ đầu.
- **Bảng trả lời của Memory Stages:** lựa chọn (choice) giữ câu hỏi lại cho tới khi bạn chọn. Gợi ý
  (cue) và [ô gõ](../glossary/README.vi.md#ô-gõ) thì không chờ.
- **Bài kiểm tra riêng của template** (Learning Quiz, thẻ Order của Interview Speaking) không được
  chờ: đồng hồ lật nó khi chưa làm xong. Tắt Auto Flip cho các deck đó.
- **Voice Answer:** ở chế độ *Thủ công* của nó, đồng hồ vẫn chạy trong lúc bạn ghi âm. Chế độ *Tự
  động (rảnh tay)* giữ câu hỏi lại cho tới khi bạn trả lời xong.
- **Thẻ hỏi theo từng bước** (thẻ bài học, [Idea by Idea](../idea-by-idea/README.vi.md)) được tính giờ từng
  bước: hết khoảng chờ câu hỏi thì hiện đáp án của bước đó, hết khoảng chờ đáp án thì sang bước sau. Ở đó
  Voice Answer không giữ đồng hồ: bên nào xong trước thì đi tiếp.
- **Pronunciation check:** khi bảng của nó đang mở, đáp án không bị đồng hồ chấm.
- **Deck chỉ đổi khoảng chờ.** Menu bánh răng của deck đổi khoảng chờ của deck đó, hoặc tắt Auto
  Flip ở đó; một [note type, hoặc một thẻ của nó](../glossary/README.vi.md#cài-đặt-theo-note-type),
  có thể có **Cách lật thẻ** và khoảng chờ riêng (**Note type / thẻ**). Khoảng chờ riêng của deck được ưu tiên
  hơn của thẻ, của thẻ hơn của note type, và của note type hơn mặc định. Thẻ trong filtered deck
  dùng khoảng chờ của deck gốc.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có gì xảy ra | Auto Flip đang tạm dừng: nhấn `Ctrl+J`. Mỗi lần mở Anki nó đều bắt đầu ở trạng thái tạm dừng. |
| Chạy ở mọi deck trừ một deck | Trong menu bánh răng của deck đó → **Omnia: Auto-Flip…**, mục **Tự lật trong deck này** đang bỏ chọn. |
| Khoảng chờ không như bạn đặt | Deck đó có khoảng chờ riêng (menu bánh răng của deck → **Omnia: Auto-Flip…**). |
| Thẻ lật giữa chừng khi audio đang phát | **Chờ audio của thẻ** đang tắt. |
| Câu hỏi không bao giờ tự lật | **Cách lật thẻ** là *Bán tự động: chỉ tự qua thẻ*, hoặc thẻ đang hỏi bạn trước (bảng của Memory Stages), và Auto Flip chờ bạn. |
| Đáp án không bao giờ tự qua | **Cách lật thẻ** là *Bán tự động: chỉ tự lật*: nhấn nút trả lời, hoặc qua thẻ bằng giọng nói. |
| Thẻ bị chấm Hard hoặc Again, không phải Good | Một tính năng chấm điểm khác đã đổi điểm. Nhãn sau nút **Edit** cho biết tính năng nào. |
| Thẻ tự lật khi bạn đang trả lời bằng giọng nói | Voice Answer đang ở chế độ *Thủ công*. Tạm dừng bằng `Ctrl+J`, đặt khoảng chờ dài hơn cho deck, hoặc dùng chế độ *Tự động (rảnh tay)* của Voice Answer. |

## Ở đâu

- *Tools → Omnia* → **Auto Flip**, trong mục **Ôn tập**: công tắc và các cài đặt.
- **Note type / thẻ** cạnh **Hướng dẫn** trên trang đó: chế độ và khoảng chờ [riêng của một note type hay một thẻ](../glossary/README.vi.md#cài-đặt-theo-note-type).
- *Tools → Omnia · Auto-Flip (Ctrl+J)*: chạy hoặc tạm dừng nó trong lúc ôn.
- Danh sách deck → menu bánh răng của deck → **Omnia: Auto-Flip…**: khoảng chờ riêng của deck đó.
