# Trợ lý

Trợ lý trả lời câu hỏi về các tính năng của Omnia và về Anki, dựa trên các hướng dẫn đi kèm Omnia,
và cho biết mỗi câu trả lời lấy từ hướng dẫn nào.

## Tác dụng

- **Trả lời từ hướng dẫn của Omnia.** Hãy hỏi một tính năng hoạt động ra sao, một cài đặt nằm ở
  đâu, hoặc điều gì xảy ra khi hai tính năng gặp nhau ("Dùng Memory Stages cùng Auto Flip thì
  chuyện gì xảy ra?"). Mỗi phần của câu trả lời có một nguồn đánh số; bấm vào để đọc đúng phần đó
  của hướng dẫn.
- **Biết thiết lập của bạn, nếu bạn cho phép.** Khi bật **Dùng thiết lập của tôi**, câu hỏi được
  gửi kèm danh sách tính năng bạn đang bật và các cài đặt đơn giản của chúng, nên câu "vì sao thẻ
  của tôi bị chấm Hard?" được trả lời đúng với thiết lập của bạn. **Những gì được gửi** cho xem
  chính xác nội dung đó.
- **Không lạc đề.** Trợ lý chỉ trả lời về Omnia và Anki. Câu hỏi về chuyện khác, hoặc tìm cách
  đổi quy tắc của nó, bị từ chối trước khi hỏi bất kỳ model nào, nên không tốn gì.
- **Nói rõ khi hướng dẫn không đề cập.** Nếu không hướng dẫn nào nói về câu hỏi, Trợ lý nói vậy và
  đưa các phần gần nhất thay vì đoán.
- **Nhận câu hỏi bằng giọng nói.** Micro ghi lời bạn nói vào ô nhập, để bạn kiểm tra rồi gửi. Trợ
  lý không bao giờ đọc to câu trả lời.

## Ở đâu

- *Tools → Omnia* → nút hình bóng thoại cạnh chữ **Omnia** ở đầu thanh bên, bên cạnh Đồng bộ.
  Tiêu đề cửa sổ đổi thành *Omnia — Trợ lý*.
- Trợ lý dùng một model ngôn ngữ, chọn theo thứ tự:
  1. model đã chọn ở mục **Model**, trên cùng trang của Trợ lý;
  2. **omnia-llm (chạy trên máy)**, nếu đã cài trong *Cài đặt AI → Runtime cục bộ* và bạn chưa
     dừng nó;
  3. model văn bản mặc định của Omnia, nếu đã có key;
  4. nếu không có, Trợ lý nhắc bạn thiết lập model, kèm nút **Chọn model** (mục **Model** của nó)
     và **Mở Cài đặt AI**.
- Câu hỏi bằng giọng nói dùng nhận dạng giọng nói đã chọn ở mục **Model** của Trợ lý, hoặc nhận
  dạng giọng nói mặc định của Omnia. Không cần bật Voice Answer.

## Cách dùng

1. Mở Trợ lý (xem *Ở đâu*).
2. Gõ câu hỏi, hoặc bấm một câu hỏi gợi ý. **Enter** để gửi; **Shift+Enter** để xuống dòng.
3. Xem câu trả lời hiện ra dần. **Esc** (hoặc **Dừng**) để dừng.
4. Bấm một nguồn đánh số, trong câu trả lời hoặc bên dưới, để đọc phần hướng dẫn đó cạnh câu trả
   lời (hoặc đè lên, khi cửa sổ hẹp). **Mở trong trang của nó** chuyển sang tính năng mà hướng dẫn
   đó thuộc về.
5. Hỏi tiếp: một câu ngắn như "còn ở chế độ Auto thì sao?" được hiểu cùng câu hỏi trước.
6. **Xóa cuộc trò chuyện** để bắt đầu lại.

Để hỏi bằng giọng nói, bấm micro, nói câu hỏi rồi ngừng: micro tự dừng sau một lúc im lặng (hoặc
bấm micro lần nữa). Lời nói hiện trong ô nhập; sửa chữ nào nghe nhầm rồi bấm **Enter**.

### Ví dụ

Bạn hỏi: *Dùng Memory Stages cùng Auto Flip thì chuyện gì xảy ra?*

Câu trả lời, kèm nguồn số 1 và 2, giải thích rằng Auto Flip chờ khi một lựa chọn hoặc một ô gõ
của bảng trả lời đang chờ bạn, và một gợi ý nói phụ thuộc vào chế độ của Auto Flip. Bấm **1** sẽ
mở hướng dẫn Memory Stages ở tab *Lưu ý*, đúng phần nói về Auto Flip.

## Lưu ý

> **⚠ Trợ lý làm được gì và không làm được gì**
>
> - Trợ lý chỉ đọc hướng dẫn của Omnia. Nó không bao giờ đọc note, deck hay lịch sử ôn của bạn, và
>   không thể đổi cài đặt giúp bạn.
> - Phần nào của câu trả lời không có nguồn sẽ bị bỏ trước khi bạn thấy. Có lúc chữ hiện ra rồi
>   biến mất khi câu trả lời kết thúc: dòng *Những phần không có nguồn đã được bỏ đi* cho biết điều
>   đó.
> - Với model chạy trên máy (omnia-llm), Trợ lý chỉ trả lời từ hướng dẫn. Với model đám mây, câu hỏi
>   về chính Anki có thể có thêm một đoạn ghi *Kiến thức chung về Anki — không lấy từ hướng dẫn của
>   Omnia*. Dù dùng model nào, câu hỏi về Anki đều có link tới hướng dẫn của chính Anki.
> - Key, địa chỉ email hay dãy số dài dán vào câu hỏi được bỏ đi trước khi câu hỏi được đọc, và câu
>   trả lời sẽ nói điều đó.
> - Cuộc trò chuyện còn khi cửa sổ Omnia còn mở. Đóng cửa sổ là quên hết.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Dùng thiết lập của tôi** | Bật: câu hỏi được gửi kèm các tính năng đang bật, thứ tự chấm điểm, và các cài đặt dạng bật/tắt, số, lựa chọn, phím tắt hoặc màu. Không bao giờ gửi deck, note type, field, chữ bạn tự viết, key, địa chỉ endpoint hay nội dung thẻ. Tắt: không gửi gì về thiết lập của bạn. |
| **Những gì được gửi** | Cho xem chính xác những gì **Dùng thiết lập của tôi** đang thêm vào câu hỏi. |
| **Model** | Model văn bản trả lời câu hỏi, và nhận dạng giọng nói micro dùng: **Mặc định của Omnia**, hoặc một engine hay endpoint cùng model của nó, được lưu ngay khi bạn chọn. Nếu để nguyên, Trợ lý chọn như mô tả ở *Ở đâu*. |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm |
|---|---|
| *Hãy thiết lập một model trong Cài đặt AI* | Chưa có model nào trả lời được. Bấm **Mở Cài đặt AI** rồi cài **omnia-llm (chạy trên máy)** trong Runtime cục bộ, hoặc thêm key của một nhà cung cấp; rồi bấm **Chọn model** để chọn nó ở mục **Model**. Model chọn trên một máy khác mà máy này không có endpoint của nó cũng báo như vậy: hãy chọn model khác ở mục **Model**. |
| *omnia-llm đang dừng — hãy bấm Khởi động lại* | Bạn đã dừng model chạy trên máy. Bấm **Khởi động lại** ở dòng của nó trong *Cài đặt AI → Runtime cục bộ*, hoặc chọn model khác cho Trợ lý ở mục **Model**. |
| *Không kết nối được tới model* | Nhà cung cấp không trả lời (mất mạng, key hết hạn, server bận). Các phần Trợ lý tìm được hiện bên dưới; hãy thử lại sau. |
| *Mình chỉ giúp được về Omnia và Anki* cho một câu hỏi thật về Omnia | Nêu tên tính năng trong câu hỏi ("trong Auto Flip, …"), hoặc hỏi đầy đủ hơn một chút. |
| *Hướng dẫn của Omnia không nói về điều này* | Hướng dẫn không đề cập. Mở các phần gợi ý bên dưới, hoặc hỏi thẳng về cài đặt của tính năng. |
| Câu trả lời đầu tiên của model trên máy chậm | omnia-llm nạp model ở câu hỏi đầu tiên sau khi khởi động. Các câu sau nhanh hơn. |
| Micro báo không mở được | Kiểm tra micro đã được cắm và Anki được phép dùng nó (trên macOS: *System Settings → Privacy & Security → Microphone*). |
| Câu hỏi nói ra bị nhận sai | Nói gần micro hơn một chút, rồi sửa chữ trong ô nhập trước khi gửi. |
