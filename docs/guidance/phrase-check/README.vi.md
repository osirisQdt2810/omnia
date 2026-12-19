# Phrase Check

## Cách dùng

Sửa cụm từ bạn chọn trên bất kỳ trang nào, kèm lý do.

- Nó chạy qua các clipper của Omnia, trong Chrome hoặc bất kỳ ứng dụng nào trên máy tính.
- Một câu có thể đúng khi nói mà sai khi viết, nên bạn chọn xét theo kiểu nào.
- Nó cũng sửa các câu trong note của bạn: thử một câu trên trang của nó, rồi để một quy tắc sửa cả
  một note type (xem [Sửa các câu trong note](#sửa-các-câu-trong-note)).

Bạn đọc thấy *I am agree with you* trên một trang web và muốn viết cho đúng.

1. **Bật nó.** *Tools → Omnia* → **Phrase Check**. Nó dùng model văn bản [Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia), hoặc model
   ở dòng **Model** của nó. **Sửa sang (ngôn ngữ)** đặt ngôn ngữ của cụm từ đã sửa; **Giải thích bằng
   (ngôn ngữ)** đặt ngôn ngữ của lý do.

   ![Trang Phrase Check: các ngôn ngữ, Model và Kiểm tra theo](images/01-pane.vi.png)

2. **Bôi đen cụm từ.** Một hàng nút tròn hiện cạnh nó: **+**, kính lúp và một cây đũa thần màu xanh lá.

   ![Các nút của clipper dưới phần bôi đen: thêm, tra cứu và cây đũa thần màu xanh lá](../clippers/images/pill.png)

3. **Nhấn cây đũa thần.** Khung **Correction** mở ra theo **Kiểm tra cụm từ theo** (văn viết hay văn nói).
   - Mỗi chỗ sửa là một thẻ: chữ trước → sau. **Why?** hiện lý do.
   - **Writing** / **Speaking** ở trên cùng kiểm tra theo kiểu còn lại.
   - Khung liệt kê tối đa số chỗ sửa ở **Hiện tối đa**, quan trọng nhất trước.

   ![Khung Correction: "I am agree with you" thành "I agree with you", kèm Why?](../clippers/images/fix.png)

4. **Giữ lại.** Dưới **Corrected**, cả cụm từ được viết lại. **Copy** sao chép nó; **Save to Anki** thêm
   một note vào deck và [note type](../glossary/README.vi.md#note-type) đặt cho clipper đó: **Deck**
   và **Note type** dưới **🪄 Sửa một câu** trên [trang Clipper](../clippers/README.vi.md). Mỗi
   clipper có nơi lưu riêng.

## Sửa các câu trong note

Note type *Sentence practice* của bạn giữ một câu bạn viết trong field **Sentence**. Bạn muốn có câu
đã kiểm tra nằm ngay cạnh, trong **Sentence (fixed)**.

1. **Thử một câu.** Trên trang Phrase Check, bên dưới phần cài đặt, gõ *She don't like apples.* vào
   **Thử một câu** rồi bấm **Chạy thử**.
   - Mỗi chỗ sửa là một thẻ: chữ trước → sau, lý do nằm sau **Vì sao?**.
   - Dưới **Đã sửa**, câu được viết lại, những từ đã đổi được đánh dấu.
   - **Model** cạnh nút là model ở dòng **Model** phía trên.

   ![Thử một câu: "She don't like apples." thành "She doesn't like apples."](images/02-try.vi.png)

2. **Thêm một quy tắc.** Dưới **Quy tắc theo note type**, bấm **+ Thêm quy tắc**.
   - **Note type** *Sentence practice*, **Đọc từ field** **Sentence**, **Ghi vào field**
     **Sentence (fixed)**.
   - **Ghi gì**: **Câu đã sửa**, hoặc **Câu đã sửa, đánh dấu chỗ sửa** (những từ đã đổi được tô
     nền xanh nhạt, trong trình soạn thảo và trên thẻ).
   - **Khi field đích đã có nội dung**: **Bỏ qua** giữ nguyên nó; **Ghi đè** thay nó.
   - Bấm **Lưu**. **Sửa** và **Xóa** để đổi một quy tắc sau này.

   ![Một quy tắc: Sentence practice · Sentence → Sentence (fixed), đang mở để sửa](images/03-rule.vi.png)

3. **Sửa các note.** Trong Browser, chọn các note, rồi chuột phải (hoặc mở menu **Notes**) →
   **🪄 Omnia · Sửa câu…**. Một cửa sổ tiến độ đếm các note; đóng nó để dừng.

   ![Menu chuột phải của Browser với Omnia · Sửa câu…](images/04-menu.vi.png)

4. **Đọc phần tóm tắt.** Một dòng cho biết bao nhiêu note đã sửa, bỏ qua và lỗi. Câu không có lỗi được
   chép nguyên văn. **Edit → Undo** hoàn tác cả lượt chạy trong một bước.

   ![Tóm tắt sau lượt chạy: 3 đã sửa, 0 bỏ qua, 0 lỗi](images/05-fixed.vi.png)

   ![Một note sau lượt chạy: Sentence (fixed) chứa câu với "doesn't" được đánh dấu](images/06-note.vi.png)

5. **Để Smart Notes làm việc này.** Bật **Dùng làm công cụ của Smart Notes** trên trang Phrase Check.
   Trong [Smart Notes](../smart-notes/README.vi.md), mở **Tools** của field **Sentence (fixed)** rồi
   chọn **Sửa câu**: quy tắc của bạn điền sẵn **Field cần kiểm tra** và cách ghi. Từ đó Smart Notes sửa câu
   khi một note được thêm hoặc tạo lại.

   ![Công tắc Dùng làm công cụ của Smart Notes trên trang Phrase Check](images/07-tool.vi.png)

## Lưu ý

- **Anki phải đang chạy.** Clipper hỏi Omnia, và Omnia hỏi model văn bản của bạn.
- **Mỗi cụm từ mới là một lượt gọi** tới model văn bản. Cụm từ đã kiểm tra rồi được trả lời từ máy này,
  không tốn gì.
- **Một chỗ sửa làm bạn bất ngờ** có thể do đang xét theo kiểu còn lại: chuyển **Writing** / **Speaking**.
- **Mỗi note một lượt gọi model.** **Sửa câu…** và công cụ **Sửa câu** hỏi model văn bản của bạn một
  lần cho mỗi note được kiểm tra. Câu đã kiểm tra rồi được trả lời từ máy này, không tốn gì.
- **Bỏ qua hay Ghi đè.** Với **Bỏ qua**, field đích đã có gì đó, kể cả một ảnh, được giữ nguyên và
  tính là bỏ qua, model không bị hỏi. **Ghi đè** thay nó, kể cả chỗ bạn tự sửa: **Edit → Undo**
  hoàn tác một lượt chạy.
- **Note bạn sửa trong lúc đang chạy được giữ nguyên**, và tính là bỏ qua.
- **Tắt Sửa câu.** Khi **Dùng làm công cụ của Smart Notes** tắt, Smart Notes không đưa nó ra nữa;
  field nào đã dùng nó vẫn giữ, hiện là không dùng được, và bỏ qua nó.
- **Không bật tra từ thì không có cây đũa thần.** Cây đũa thần nằm cạnh kính lúp của clipper.
- **Các clipper được thiết lập** ở Tools → Omnia → **AI** → **Tính năng** → **Clipper**: xem
  [Note clippers](../clippers/README.md).

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có cây đũa thần cạnh phần bôi đen | **🪄 Sửa một câu** đang tắt trong khung của clipper đó ở trang **Clipper**, tra từ đang tắt trong chính clipper, hoặc clipper đã cũ: cập nhật nó ở trang **Clipper**. |
| *Phrase Check is switched off in Omnia — turn it on to correct a phrase* | Bật Phrase Check trong *Tools → Omnia*, và để Anki chạy. |
| *Đoạn này quá dài để kiểm tra một lần* | Chỉ bôi đen một hai câu (tối đa 2.000 ký tự). |
| *Có lỗi khi hỏi model — xem log của Omnia.* | Kiểm tra key và model văn bản trong *Cài đặt: AI*, rồi thử lại. |
| *Omnia did not return a correction for that phrase.* | Thử lại, hoặc chọn model khác ở dòng **Model** của Phrase Check. |
| Một câu bạn nghĩ là đúng lại bị sửa | Nó được xét theo kiểu còn lại: chuyển **Writing** / **Speaking**. |
| Note đã lưu không nằm ở chỗ bạn nghĩ | Kiểm tra **Deck** dưới **🪄 Sửa một câu** trong khung của clipper đó ở trang **Clipper**. |
| *chưa có quy tắc Phrase Check nào cho note type của các note này* | Thêm một quy tắc cho note type đó dưới **Quy tắc theo note type**. |
| *Phrase Check đang tắt — hãy bật để kiểm tra một câu.* | Bật Phrase Check ở đầu trang của nó. |
| Một quy tắc báo *… không có field …* | Field đã bị đổi tên hoặc xóa: **Sửa** quy tắc rồi chọn lại field. |
| *Một quy tắc khác đã ghi vào … của …* | Hai quy tắc không ghi cùng một field: sửa quy tắc kia, hoặc chọn field khác. |
| **Sửa câu** bị làm mờ trong Smart Notes, *Không dùng được ở đây* | Bật Phrase Check và **Dùng làm công cụ của Smart Notes**. |

## Ở đâu

- *Tools → Omnia* → **Phrase Check**, trong mục **AI**.
- Dùng nó từ Omnia Web Clipper hoặc Desktop Clipper, không phải từ cửa sổ của Anki.
- **Thử một câu** và **Quy tắc theo note type**: trên trang Phrase Check, bên dưới phần cài đặt.
- **Sửa câu…**: menu **Notes** của Browser, hoặc chuột phải vào các note đang chọn.
- **Sửa câu** (công cụ): Smart Notes, **Tools** của một field, khi **Dùng làm công cụ của Smart
  Notes** đang bật.
- Bản sửa đã lưu: deck **Omnia::Phrase Check**, trừ khi bạn đổi **Deck** của một clipper ở trang **Clipper**.
