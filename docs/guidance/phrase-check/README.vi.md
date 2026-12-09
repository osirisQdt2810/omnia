# Phrase Check

## Cách dùng

Sửa cụm từ bạn chọn trên bất kỳ trang nào, kèm lý do.

- Nó chạy qua các clipper của Omnia, trong Chrome hoặc bất kỳ ứng dụng nào trên máy tính.
- Một câu có thể đúng khi nói mà sai khi viết, nên bạn chọn xét theo kiểu nào.

Bạn đọc thấy *I am agree with you* trên một trang web và muốn viết cho đúng.

1. **Bật nó.** *Tools → Omnia* → **Phrase Check**. Nó dùng model văn bản [Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia), hoặc model
   ở dòng **Model** của nó. **Sửa sang (ngôn ngữ)** đặt ngôn ngữ của cụm từ đã sửa; **Giải thích bằng
   (ngôn ngữ)** đặt ngôn ngữ của lý do.

   ![Trang Phrase Check: các ngôn ngữ, Model và Kiểm tra theo](images/01-pane.vi.png)

2. **Bôi đen cụm từ.** Một hàng nút tròn hiện cạnh nó: **+**, kính lúp và một cây đũa thần màu xanh lá.

   ![Các nút của clipper dưới phần bôi đen: thêm, tra cứu và cây đũa thần màu xanh lá](../clippers/images/pill.png)

3. **Nhấn cây đũa thần.** Khung **Correction** mở ra theo **Kiểm tra theo** (văn viết hay văn nói).
   - Mỗi chỗ sửa là một thẻ: chữ trước → sau. **Why?** hiện lý do.
   - **Writing** / **Speaking** ở trên cùng kiểm tra theo kiểu còn lại.
   - Khung liệt kê tối đa số chỗ sửa ở **Hiện tối đa**, quan trọng nhất trước.

   ![Khung Correction: "I am agree with you" thành "I agree with you", kèm Why?](../clippers/images/fix.png)

4. **Giữ lại.** Dưới **Corrected**, cả cụm từ được viết lại. **Copy** sao chép nó; **Save to Anki** thêm
   một note vào deck và [note type](../glossary/README.vi.md#note-type) đặt cho clipper đó: **Deck**
   và **Note type** dưới **🪄 Sửa một câu** trên [trang Clipper](../clippers/README.vi.md). Mỗi
   clipper có nơi lưu riêng.

## Lưu ý

- **Anki phải đang chạy.** Clipper hỏi Omnia, và Omnia hỏi model văn bản của bạn.
- **Mỗi cụm từ mới là một lượt gọi** tới model văn bản. Cụm từ đã kiểm tra rồi được trả lời từ máy này,
  không tốn gì.
- **Một chỗ sửa làm bạn bất ngờ** có thể do đang xét theo kiểu còn lại: chuyển **Writing** / **Speaking**.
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

## Ở đâu

- *Tools → Omnia* → **Phrase Check**, trong mục **AI**.
- Dùng nó từ Omnia Web Clipper hoặc Desktop Clipper, không phải từ cửa sổ của Anki.
- Bản sửa đã lưu: deck **Omnia::Phrase Check**, trừ khi bạn đổi **Deck** của một clipper ở trang **Clipper**.
