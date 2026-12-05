# Trợ lý

Trợ lý trả lời câu hỏi về các tính năng của Omnia, về các deck và thẻ của chính bạn, và về Anki,
đồng thời cho biết mỗi phần của câu trả lời lấy từ đâu.

## Tác dụng

- **Trả lời từ hướng dẫn của Omnia.** Hãy hỏi một tính năng hoạt động ra sao, một cài đặt nằm ở
  đâu, hoặc điều gì xảy ra khi hai tính năng gặp nhau ("Dùng Memory Stages cùng Auto Flip thì
  chuyện gì xảy ra?"). Mỗi phần của câu trả lời có một nguồn đánh số; bấm vào để đọc đúng phần đó
  của hướng dẫn.
- **Biết bộ sưu tập của bạn, nếu bạn cho phép.** Khi bật **Dùng bộ sưu tập của tôi**, Trợ lý đọc
  từ Anki những gì câu hỏi cần: các deck và note type bạn nhắc tới, deck đang chọn trong danh sách
  deck, thẻ bạn đang ôn, và tính năng nào của Omnia áp dụng cho chúng. Nhờ vậy câu "Khi tôi học deck
  *Longman Picture* với Typing Accuracy và Overdue Guard cùng bật thì chuyện gì xảy ra?" được trả
  lời đúng cho deck đó. Phần lấy từ bộ sưu tập có nguồn **C**; bấm vào để xem chính xác những gì đã
  được đọc.
- **Biết về Anki.** Câu hỏi về chính Anki (lịch ôn, FSRS, deck options, note type, filtered deck,
  đồng bộ) có thể có thêm một đoạn ghi *Kiến thức chung về Anki — không lấy từ hướng dẫn của
  Omnia*, kèm link tới hướng dẫn của chính Anki. Mọi model đều trả lời như vậy, dù chạy trên máy
  bạn hay trên mạng.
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
  2. **omnia-infer (chạy trên máy)**, nếu đã cài trong *Cài đặt AI → Runtime cục bộ*, đã chọn model
     văn bản trên thẻ của nó trong *🔑 Key*, và bạn chưa dừng nó;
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
5. Bấm **C** (*Bộ sưu tập của bạn*) để xem những gì đã được đọc từ bộ sưu tập cho câu trả lời đó.
   Nút **Browse** cạnh một deck mở deck đó trong cửa sổ Browse của Anki.
6. Hỏi tiếp: một câu ngắn như "còn ở chế độ Auto thì sao?" được hiểu cùng câu hỏi trước.
7. **Xóa cuộc trò chuyện** để bắt đầu lại.

Để hỏi bằng giọng nói, bấm micro, nói câu hỏi rồi ngừng: micro tự dừng sau một lúc im lặng (hoặc
bấm micro lần nữa). Lời nói hiện trong ô nhập; sửa chữ nào nghe nhầm rồi bấm **Enter**.

### Ví dụ

Bạn hỏi: *Dùng Memory Stages cùng Auto Flip thì chuyện gì xảy ra?*

Câu trả lời, kèm nguồn số 1 và 2, giải thích rằng Auto Flip chờ khi một lựa chọn hoặc một ô gõ
của bảng trả lời đang chờ bạn, và một gợi ý nói phụ thuộc vào chế độ của Auto Flip. Bấm **1** sẽ
mở hướng dẫn Memory Stages ở tab *Lưu ý*, đúng phần nói về Auto Flip.

Bạn hỏi: *Khi tôi học deck Longman Picture với Typing Accuracy và Overdue Guard cùng bật thì
chuyện gì xảy ra?*

Câu trả lời, có nguồn **C**, cho biết note type của deck có một card template yêu cầu gõ đáp án,
nên Typing Accuracy chấm điểm các thẻ đó, rồi Overdue Guard giới hạn điểm của thẻ quá hạn lâu.
Hướng dẫn của hai tính năng giải thích phần còn lại, với nguồn riêng của chúng.

## Trợ lý đọc gì, và gửi đi những gì

- **Hướng dẫn của Omnia**, luôn luôn. Chúng đi kèm Omnia và nằm trên máy bạn; các phần khớp với câu
  hỏi được gửi kèm câu hỏi.
- **Bộ sưu tập của bạn**, chỉ khi bật **Dùng bộ sưu tập của tôi** (mặc định bật, trừ khi bạn tắt):
  tên các deck và note type mà câu hỏi nói tới, số thẻ và số thẻ đến hạn hôm nay, deck options (giới
  hạn mỗi ngày, learning steps, FSRS và desired retention), field và card template của note type,
  tính năng nào của Omnia áp dụng cho chúng với cài đặt nào, và các tính năng bạn đang bật. Thẻ bạn
  đang ôn được mô tả qua deck, note type, card template và lịch ôn của nó.
- **Nội dung một thẻ**, chỉ khi bật thêm **Kèm nội dung thẻ** (mặc định tắt, trừ khi bạn bật), và
  chỉ với câu hỏi về nội dung thẻ ("thẻ này nói gì?"). Ảnh và âm thanh không bao giờ được gửi: chúng
  hiện thành *(picture)* và *(sound)*.
- **Không bao giờ gửi:** file media, lịch sử ôn ngoài các con số tổng, key, địa chỉ endpoint.
- Mọi thứ được gửi tới model mà Trợ lý dùng (xem *Ở đâu*). **Những gì được gửi** cho xem thiết lập
  gửi kèm mọi câu hỏi và chính xác những gì đã đọc từ bộ sưu tập cho câu hỏi gần nhất.
- Muốn dừng, hãy tắt **Dùng bộ sưu tập của tôi**: khi đó Trợ lý chỉ trả lời từ hướng dẫn và kiến
  thức chung về Anki.

## Lưu ý

> **⚠ Trợ lý làm được gì và không làm được gì**
>
> - Trợ lý không bao giờ thay đổi gì: không deck, thẻ, note hay cài đặt nào. Nó có thể chỉ cho bạn
>   chỗ để tự thay đổi.
> - Phần nào của câu trả lời không có nguồn sẽ bị bỏ trước khi bạn thấy. Có lúc chữ hiện ra rồi
>   biến mất khi câu trả lời kết thúc: dòng *Những phần không có nguồn đã được bỏ đi* cho biết điều
>   đó.
> - Câu hỏi về chính Anki có thể có thêm một đoạn ghi *Kiến thức chung về Anki — không lấy từ hướng
>   dẫn của Omnia*, kèm link tới hướng dẫn của chính Anki. Mọi model đều trả lời như nhau.
> - Tên deck hay nội dung thẻ trông giống một lệnh gửi cho Trợ lý sẽ không được gửi: nó hiện thành
>   *[withheld: reads like an instruction]*.
> - Key, địa chỉ email hay dãy số dài dán vào câu hỏi được bỏ đi trước khi câu hỏi được đọc, và câu
>   trả lời sẽ nói điều đó.
> - Cuộc trò chuyện còn khi cửa sổ Omnia còn mở. Đóng cửa sổ là quên hết.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Dùng bộ sưu tập của tôi** | Bật (mặc định): câu hỏi được gửi kèm các tính năng đang bật với cài đặt đơn giản của chúng, và những gì câu hỏi cần từ bộ sưu tập của bạn (xem *Trợ lý đọc gì, và gửi đi những gì*). Tắt: không gửi gì về thiết lập hay bộ sưu tập của bạn. |
| **Kèm nội dung thẻ** | Bật: câu hỏi về nội dung một thẻ có thể gửi các field của thẻ đó dưới dạng chữ. Tắt (mặc định): không gửi nội dung field nào. Chỉ có tác dụng khi **Dùng bộ sưu tập của tôi** đang bật. |
| **Những gì được gửi** | Cho xem thiết lập gửi kèm mọi câu hỏi, và chính xác những gì đã đọc từ bộ sưu tập cho câu hỏi gần nhất. |
| **Model** | Model văn bản trả lời câu hỏi, và nhận dạng giọng nói micro dùng: **Mặc định của Omnia**, hoặc một engine hay endpoint cùng model của nó, được lưu ngay khi bạn chọn. Nếu để nguyên, Trợ lý chọn như mô tả ở *Ở đâu*. |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm |
|---|---|
| *Hãy thiết lập một model trong Cài đặt AI* | Chưa có model nào trả lời được. Bấm **Mở Cài đặt AI**, cài **omnia-infer (chạy trên máy)** trong Runtime cục bộ rồi chọn model văn bản cho nó trên thẻ của nó trong **🔑 Key** (**Model & chế độ**), hoặc thêm key của một nhà cung cấp; rồi bấm **Chọn model** để chọn nó ở mục **Model**. Model chọn trên một máy khác mà máy này không có endpoint của nó cũng báo như vậy: hãy chọn model khác ở mục **Model**. |
| *omnia-infer đang dừng — hãy bấm Khởi động lại* | Bạn đã dừng model chạy trên máy. Bấm **Khởi động lại** ở dòng của nó trong *Cài đặt AI → Runtime cục bộ*, hoặc chọn model khác cho Trợ lý ở mục **Model**. |
| *Không kết nối được tới model* | Nhà cung cấp không trả lời (mất mạng, key hết hạn, server bận). Các phần Trợ lý tìm được hiện bên dưới; hãy thử lại sau. |
| *Mình chỉ giúp được về Omnia và Anki* cho một câu hỏi thật về Omnia | Nêu tên tính năng trong câu hỏi ("trong Auto Flip, …"), hoặc hỏi đầy đủ hơn một chút. |
| *Hướng dẫn của Omnia không nói về điều này* | Hướng dẫn không đề cập. Mở các phần gợi ý bên dưới, hoặc hỏi thẳng về cài đặt của tính năng. |
| Trợ lý không biết gì về deck của bạn | Kiểm tra **Dùng bộ sưu tập của tôi** đang bật, và gọi tên deck đúng như trong danh sách deck ("deck *Spanish Verbs* của tôi"). Bấm **C** dưới câu trả lời để xem những gì đã được đọc. |
| Trợ lý không nói gì về nội dung thẻ | Bật **Kèm nội dung thẻ**, rồi hỏi về thẻ khi nó đang hiện trong màn hình ôn, hoặc gọi tên note type của nó và xin một ví dụ. |
| Câu trả lời đầu tiên của model trên máy chậm | omnia-infer nạp model ở câu hỏi đầu tiên sau khi khởi động. Các câu sau nhanh hơn. |
| Micro báo không mở được | Kiểm tra micro đã được cắm và Anki được phép dùng nó (trên macOS: *System Settings → Privacy & Security → Microphone*). |
| Câu hỏi nói ra bị nhận sai | Nói gần micro hơn một chút, rồi sửa chữ trong ô nhập trước khi gửi. |
