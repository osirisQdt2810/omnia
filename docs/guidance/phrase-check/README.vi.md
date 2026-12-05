# Phrase Check

Phrase Check cho bạn biết một câu bạn đang đọc hay đang viết sai ở đâu, và vì sao. Nó chạy từ các
clipper của Omnia, trên mọi trang web hay ứng dụng trên máy tính.

![Phrase Check: "I am agree with you" thành "I agree with you", kèm lý do](../clippers/images/fix.png)

## Tác dụng

- **Mỗi chỗ sửa một thẻ nhỏ.** Bôi đen một cụm từ, nhấn cây đũa thần màu xanh lá của một clipper của
  Omnia, và mỗi chỗ sửa hiện ra thành một thẻ riêng, lý do nằm sau nút **Why?**.
- **Cả cụm từ được viết lại.** Dưới các chỗ sửa, cụm từ được trả về đã sửa; bạn chép nó hoặc lưu nó
  vào Anki.
- **Văn viết hay văn nói.** Nó xét cụm từ theo văn viết hoặc văn nói, vì một câu có thể đúng ở kiểu
  này mà sai ở kiểu kia.

## Ở đâu

- *Tools → Omnia* → **Phrase Check** ở thanh bên, trong mục **AI**. Công tắc ở góc trên bên phải trang của nó, các cài đặt nằm bên dưới.
- Bạn dùng nó từ **Omnia Web Clipper** (trong Chrome) hoặc **Omnia Desktop Clipper** (trong mọi ứng
  dụng), không phải từ các cửa sổ của Anki. Xem [hướng dẫn Note clippers](../clippers/README.md).
- Những bản sửa bạn lưu sẽ vào deck **Omnia::Phrase Check**.

Trước lần kiểm tra đầu tiên, bạn cần:

- một model văn bản: *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên (**Cài đặt: AI**) (xem
  [Cài đặt: AI](../ai-settings/README.md)). Phrase Check dùng model văn bản mặc định của Omnia, trừ
  khi bạn cho nó model riêng ở dòng **Model** trên trang của Phrase Check;
- một clipper: *Tools → Omnia* → **Smart Notes** → **⚙ Tùy chọn** →
  **Tích hợp**;
- bật tra từ (word lookup) trong clipper: cây đũa thần nằm cạnh kính lúp của nó.

## Cách dùng

1. Bôi đen một cụm từ, hoặc một hai câu (tối đa 2.000 ký tự).
2. Một hàng nút tròn nhỏ hiện cạnh phần bôi đen: **+**, kính lúp và một cây đũa thần màu xanh lá.
   Nhấn cây đũa thần (*Check this phrase for mistakes*).

   ![Thanh nhỏ của clipper dưới một từ đã chọn: thêm, tra cứu và cây đũa thần màu xanh lá](../clippers/images/pill.png)

3. Khung **Correction** mở ra. Ở trên cùng, **Writing** / **Speaking** cho biết cụm từ đang được
   xét theo văn viết hay văn nói; nhấn vào nút còn lại để kiểm tra theo kiểu kia.
4. Mỗi chỗ sửa là một thẻ: phần chữ trước → sau. Nhấn **Why?** để đọc lý do, **Hide** để đóng lại.
5. Dưới **Corrected**, cả cụm từ được viết lại với các chỗ sửa được đánh dấu. **Copy** chép nó dưới
   dạng chữ thường; **Save to Anki** thêm nó thành một note.

- Khi không có gì cần sửa, khung báo *This reads correctly as writing. Nothing to change.*
- Kết quả được ghi nhớ trên máy tính này: kiểm tra lại cùng cụm từ sẽ có câu trả lời ngay mà không
  gọi model thêm lần nữa.

### Ví dụ

Giả sử bạn bôi đen *I ain't got none* rồi nhấn cây đũa thần. Khung hiện gì tùy vào cách cụm
từ được xét:

| Xét theo | Khung hiện |
|---|---|
| **Writing** | Các chỗ sửa như *ain't got → don't have* và *none → any*, mỗi chỗ có **Why?** giải thích đây là cách nói thân mật hoặc phủ định kép. **Corrected** ghi *I don't have any*. |
| **Speaking** | Cùng câu đó có thể được chấp nhận như lời nói chuyện bình thường. |

**Save to Anki** thêm một note vào **Omnia::Phrase Check**: cụm từ ở mặt trước, các chỗ sửa và cụm
từ đã sửa ở mặt sau.

## Lưu ý

> **⚠ Trước khi dựa vào nó**
>
> - Anki phải đang chạy: clipper hỏi Omnia, và Omnia hỏi model văn bản của bạn.
> - Mỗi cụm từ mới là một lượt gọi tới model văn bản của bạn; cụm từ đã kiểm tra rồi được trả lời từ
>   bộ nhớ của máy tính này, không tốn gì.
> - Một câu có thể đúng ở văn nói mà sai ở văn viết: khi một chỗ sửa làm bạn bất ngờ, hãy chuyển giữa
>   **Writing** và **Speaking**.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Sửa sang (ngôn ngữ)** | Ngôn ngữ của cụm từ sau khi sửa. Cụm từ viết bằng ngôn ngữ khác sẽ được dịch sang ngôn ngữ này. |
| **Giải thích bằng (ngôn ngữ)** | Chỉ là ngôn ngữ của các lý do sau nút **Why?**. |
| **Model** | Model văn bản Phrase Check dùng: **Mặc định của Omnia — …** (cho biết mặc định hiện là gì), hoặc một dịch vụ hay endpoint remote, với tên model gõ vào ô bên cạnh danh sách, khi bạn muốn một model rẻ hơn hoặc mạnh hơn chỉ cho riêng nó. Được lưu ngay khi bạn chọn. |
| **Kiểm tra theo** | Khung mở ra ở *văn viết* hay *văn nói*. Bạn đổi được cho từng cụm từ. |
| **Hiện tối đa** | Khung liệt kê bao nhiêu chỗ sửa cùng lúc (mặc định 5), quan trọng nhất trước. Cụm từ đã sửa và note đã lưu vẫn giữ mọi chỗ sửa. |
| **Lưu vào deck** | Nơi lưu các bản sửa (mặc định **Omnia::Phrase Check**). Chọn một deck của bạn, hoặc gõ tên mới rồi nhấn Enter; deck chưa có sẽ được tạo ở lần lưu đầu tiên. |
| **Note type** | Note type cho các bản sửa đã lưu (mặc định **Omnia Phrase Check**). Chọn một note type, hoặc gõ tên mới; nó được tạo ở lần lưu đầu tiên. |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có cây đũa thần cạnh phần bôi đen | Tra từ đang tắt trong clipper đó (cũng không có kính lúp), hoặc clipper đã cũ: cập nhật nó từ **Tích hợp**. |
| *Phrase Check is switched off in Omnia — turn it on to correct a phrase* | Bật Phrase Check trong *Tools → Omnia*. Anki phải đang chạy. |
| *Đoạn này quá dài để kiểm tra một lần* | Chỉ bôi đen một hai câu. |
| *Có lỗi khi hỏi model — xem log của Omnia.* | Kiểm tra key và model văn bản trong **AI → Cài đặt**; thử lại. |
| Khung báo *Omnia did not return a correction for that phrase.* | Thử lại, hoặc cho Phrase Check một model khác ở dòng **Model** trên trang của nó. |
| Một câu bạn nghĩ là đúng lại bị sửa | Nó đang được xét theo kiểu còn lại: chuyển giữa **Writing** và **Speaking**. |
| Note đã lưu không nằm ở chỗ bạn nghĩ | Kiểm tra **Lưu vào deck** trên trang của Phrase Check. |
