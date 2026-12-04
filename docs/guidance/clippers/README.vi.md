# Note clippers

Phần lớn từ mới không xuất hiện trong Anki mà trong một bài báo, một file PDF, một email hay phụ
đề video. Các clipper gửi từ đó vào Anki chỉ bằng một cú nhấn, kèm câu chứa nó, để khi bạn mở
Anki thì cả từ lẫn câu vẫn còn. Sau đó Smart Notes viết phần còn lại của thẻ.

![Thanh nhỏ của Web Clipper dưới một từ đã chọn: thêm, tra cứu (có số 1) và sửa](images/pill.png)

## Tác dụng

- **Hai clipper, cùng một cách dùng:**
  - **Omnia Web Clipper**: một tiện ích Chrome, cho mọi trang web.
  - **Omnia Desktop Clipper**: một ứng dụng cho macOS, Windows và Linux. Nó chạy trên mọi chương
    trình trong máy tính (trình đọc PDF, Word, ứng dụng đọc sách), và còn đọc được chữ bạn không
    chọn được, như chữ trong ảnh hay trang scan.
- **Một thanh nhỏ với ba nút** hiện cạnh từ bạn nhấn đúp hoặc cụm từ bạn kéo chọn:

| Nút | Câu hỏi nó trả lời | Điều gì xảy ra |
|---|---|---|
| **(+) Thêm** | *Tôi muốn từ này trong Anki.* | Một note mới được gửi vào Anki với từ và câu chứa nó. Smart Notes điền định nghĩa, âm thanh, hình ảnh và phần còn lại. |
| **🔍 Tra cứu** (Word Lookup) | *Từ này đã có trong bộ sưu tập chưa?* | Nút trả lời ngay trước khi bạn nhấn: một con số nhỏ nghĩa là bạn có từng ấy thẻ cho từ này, nút mờ nghĩa là chưa có. Nhấn vào để xem note với mọi field, phát âm thanh hoặc mở nó trong Anki. |
| **🪄 Sửa** (Phrase Check) | *Câu này đúng chưa?* | Mỗi lỗi thành một chỗ sửa nhỏ riêng, lý do nằm sau nút **Why?**, rồi cả cụm được viết lại. **Copy** nó, hoặc **Save to Anki** để luyện sau. |

- Desktop Clipper có cùng ba nút và cùng các bảng, nhưng trên mọi chương trình thay vì trong
  Chrome.

## Ở đâu

- Cài đặt: *Tools → Omnia* → **Smart Notes** → **Mở Smart Notes…** → **⚙ Tùy chọn** →
  **Tích hợp**.
- Trang riêng của mỗi clipper:
  [Omnia Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper) ·
  [Omnia Desktop Clipper](https://github.com/osirisQdt2810/omnia-desktop-clipper).
- Nút 🪄 cần **Phrase Check**: *Tools → Omnia* → **AI** → **Phrase Check** (xem
  [hướng dẫn Phrase Check](../phrase-check/README.md)). Word Lookup luôn bật.

## Cách dùng

1. **Cài một clipper.** Trong **Tích hợp**, nhấn **Install app** cạnh Desktop Clipper, hoặc
   **Set up…** cạnh Web Clipper, rồi làm theo các bước trên màn hình. Web Clipper yêu cầu bạn nạp
   nó một lần trong trang tiện ích của Chrome; trang mở ra sẽ chỉ bạn cách làm.
2. **Cài AnkiConnect**, một add-on miễn phí mà nút **(+)** dùng để thêm note: *Tools → Add-ons →
   Get Add-ons…*, mã **`2055492159`**, rồi khởi động lại Anki. Web Clipper còn cần AnkiConnect cho
   phép tiện ích; các bước có trên
   [trang của Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper#ankiconnect-setup-required).
3. **Với nút 🪄**, bật **Phrase Check** trong *Tools → Omnia* → **AI**.
4. **Để Anki mở** trong lúc bạn đọc.
5. **Chọn rồi bấm một nút.** Nhấn đúp một từ hoặc kéo chọn một cụm, rồi nhấn **(+)**, **🔍** hoặc
   **🪄**. Trong Desktop Clipper bạn còn có thể nhấn:
   - `Ctrl+Shift+A` (`Cmd+Shift+A` trên Mac): lấy phần bạn đã chọn;
   - `Ctrl+Shift+O` (`Cmd+Shift+O` trên Mac): khoanh một vùng chữ trên màn hình.

![Word Lookup: note của "resilient" đã có trong bộ sưu tập, với các field của nó](images/lookup.png)

### Ví dụ

Ba nút đó được dùng thế nào trong lúc bạn đọc:

| Bạn gặp… | Bạn làm | Bạn nhận được |
|---|---|---|
| *resilient* trong một bài báo | nhấn đúp; 🔍 hiện số **1** | một cú nhấn mở thẻ của nó: bạn xem lại nghĩa rồi đọc tiếp |
| *ubiquitous* ở dòng sau | nút 🔍 của nó mờ, nên bạn nhấn **(+)** | một note mới trong Anki với từ và câu chứa nó; Smart Notes điền định nghĩa, âm thanh và hình ảnh |
| *I am agree with you*, trong câu trả lời của chính bạn | chọn nó rồi nhấn 🪄 | *I agree with you*; **Why?** giải thích rằng *agree* đã là động từ, nên không cần *am* |

![Phrase Check: "I am agree with you" thành "I agree with you", kèm lý do](images/fix.png)

## Lưu ý

> **⚠ Trước lần nhấn đầu tiên**
>
> - Anki phải đang mở: các clipper làm việc với nó trong lúc bạn đọc.
> - **(+)** cần add-on AnkiConnect; Web Clipper còn cần AnkiConnect cho phép nó.
> - **🪄** cần bật Phrase Check và đã thiết lập một model văn bản trong
>   [Cài đặt: AI](../ai-settings/README.md).
> - Smart Notes chỉ điền note mới của note type đã được thiết lập cho nó (xem
>   [hướng dẫn Smart Notes](../smart-notes/README.md)).

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| **(+)** không thêm gì | Kiểm tra Anki đang mở và AnkiConnect đã được cài (mã `2055492159`); với Web Clipper, kiểm tra AnkiConnect cho phép tiện ích. |
| Không có cây đũa thần màu xanh lá cạnh phần đã chọn | Tra từ đang tắt trong clipper đó (cũng không có kính lúp), hoặc clipper đã cũ: cập nhật nó từ **Tích hợp**. |
| *Phrase Check is switched off in Omnia* | Bật Phrase Check trong *Tools → Omnia* → **AI**. |
| Note mới chỉ có từ và câu chứa nó | Smart Notes đang tắt, hoặc chưa được thiết lập cho note type đó: xem [hướng dẫn Smart Notes](../smart-notes/README.md). |
