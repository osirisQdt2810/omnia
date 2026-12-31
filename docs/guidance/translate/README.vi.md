# Translate

## Cách dùng

Hiện phần bạn chọn bằng ngôn ngữ của bạn, trên mọi trang web hay ứng dụng.

- Nó chạy qua các clipper của Omnia, trong Chrome hoặc bất kỳ ứng dụng nào trên máy tính.
- Mỗi clipper có ngôn ngữ riêng: là tiếng Việt, cho tới khi bạn đổi.

Bạn đọc thấy *It completely slipped my mind.* trên một trang web và muốn chắc nó nghĩa là gì.

1. **Bật nó.** *Tools → Omnia* → **Translate**. Nó dùng model văn bản
   [Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia), hoặc model ở dòng **Model** của nó.

   ![Trang Translate: dòng Model và phần yêu cầu](images/01-pane.vi.png)

2. **Bôi đen đoạn chữ.** Các nút tròn của clipper hiện cạnh nó. Bấm nút dịch, nút màu xanh dương nằm
   sau cây đũa thần xanh lá.
3. **Đọc bản dịch.** Khung **Translation** giữ nguyên chỗ xuống dòng. **Copy** sao chép bản dịch.
   - Muốn đọc bằng ngôn ngữ khác, chọn ở đầu khung. Chỉ khung đó đổi.
   - Muốn đổi hẳn, mở cài đặt của chính clipper: **Translate into**.

## Nói bạn muốn dịch thế nào

**Yêu cầu cho mọi bản dịch** nhận lời của bạn, như *dùng từ miền Nam* hoặc *giữ thuật ngữ bằng tiếng
Anh*. Để trống nếu chỉ cần dịch bình thường.

## Chọn model

- **Model ngôn ngữ nào** cũng dịch được. **Mặc định của Omnia** là lựa chọn đơn giản nhất.
- **Model chuyên để dịch** (Hunyuan-MT, HY-MT hoặc TranslateGemma) nhỏ và nhanh. Chạy nó trên
  [server của bạn](../local-server/README.vi.md), rồi chọn server đó ở dòng **Model**: các model dịch
  được xếp trước. Những model này không đọc yêu cầu của bạn.

## Lưu ý

- **Anki phải đang chạy.** Clipper hỏi Omnia, và Omnia hỏi model của bạn.
- **Mỗi đoạn mới là một lượt gọi** tới model. Đoạn đã dịch rồi được trả lời từ máy này, không tốn gì.
- **Tối đa 5.000 ký tự một lần**, khoảng một trang.
- **Ngôn ngữ gốc** chỉ hiện khi Omnia chắc chắn.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có nút dịch cạnh phần bôi đen | Bật Translate trong *Tools → Omnia*. Sau đó xem **🌐 Dịch phần đã chọn** trong khung của clipper đó ở [trang Clipper](../clippers/README.vi.md), và cập nhật clipper ở đó. |
| *Translate is switched off in Omnia* | Bật Translate trong *Tools → Omnia*. |
| *That is too long to translate at once* | Bôi đen một phần ngắn hơn. |
| *Could not translate that — …* | Phần sau dấu gạch là lời của chính model. Kiểm tra key của nó trong *Cài đặt AI*, hoặc xem server của bạn có đang chạy không. |
| *The model answered with no translation* | Bấm **Try again**, hoặc chọn model khác ở dòng **Model**. |
| Bản dịch đọc không hay | Thêm một yêu cầu, hoặc chọn model mạnh hơn ở dòng **Model**. |
| Dịch sai ngôn ngữ | Đổi **Translate into** trong cài đặt của chính clipper. |

## Ở đâu

- *Tools → Omnia* → **Translate**, trong mục **AI**: công tắc, model và yêu cầu của bạn.
- *Tools → Omnia* → **AI** → **Tính năng** → **Clipper**: mỗi clipper có hiện nút dịch hay không.
- Cài đặt của chính clipper: **Translate into**.
