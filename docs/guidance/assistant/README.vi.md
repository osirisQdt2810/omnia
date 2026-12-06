# Trợ lý

## Cách dùng

Trả lời câu hỏi của bạn về Omnia, Anki và các deck của bạn, và cho biết mỗi phần lấy từ đâu.

Trợ lý đọc:

- **Hướng dẫn của Omnia**, luôn luôn. Mỗi tính năng bạn nhắc tên đều có các mục hướng dẫn của riêng nó.
- **Code của Omnia**, và của omnia-infer cùng các clipper, khi code nói chính xác một việc chạy thế nào
  (thứ tự các tính năng chấm điểm). Câu trả lời nói lại bằng lời thường; hãy hỏi xin code nếu muốn xem.
- **Bộ sưu tập của bạn**, khi bật **Dùng bộ sưu tập của tôi**: deck, note type và thẻ bạn hỏi tới, và
  card template (mặt trước, mặt sau, styling) của note type hay thẻ bạn nhắc tên.
- **Các note của bạn**, chỉ khi bật **Kèm nội dung thẻ**, khi bạn hỏi về nội dung một thẻ.
- **Kiến thức chung về Anki**, có ghi rõ, kèm liên kết tới hướng dẫn của Anki.

Không cần tải gì: nó tìm thứ cần đọc theo từ ngữ. Nó cần một model văn bản.

Bạn hỏi hai tính năng chạy cùng nhau thế nào, rồi hỏi về một deck của bạn.

1. **Mở nó.** *Tools → Omnia* → nút bong bóng hội thoại cạnh Sync, ở đầu thanh bên.

   ![Trợ lý: các tùy chọn và câu hỏi gợi ý](images/01-open.vi.png)

2. **Hỏi.** Gõ câu hỏi, hoặc bấm một câu gợi ý. **Enter** để gửi; **Shift+Enter** để xuống dòng.

   ![Một câu hỏi gõ trong ô của Trợ lý](images/02-question.vi.png)

3. **Đọc câu trả lời.** Trong lúc model viết, một bản nháp mờ hiện ra. Bản nháp được đối chiếu với nguồn,
   rồi câu trả lời thay chỗ nó. Mỗi phần có một nguồn đánh số. **Esc** (hoặc **Dừng**) dừng câu trả lời.

   ![Câu trả lời: mỗi phần có nguồn đánh số, các nguồn liệt kê bên dưới](images/03-answer.vi.png)

4. **Mở một nguồn.** Bấm số của nó: mục hướng dẫn đó mở bên cạnh câu trả lời. **Mở trong trang của nó**
   đưa bạn tới chính tính năng đó. Một đoạn code cho thấy file và dòng của nó; một template hay một note
   cho thấy đúng những gì đã đọc, và một note có nút **Mở trong Browse**.

   ![Nguồn mở bên cạnh câu trả lời: Memory Stages, Lưu ý](images/04-source.vi.png)

5. **Hỏi về deck của bạn.** Gọi tên deck đúng như danh sách deck ghi. Phần đọc từ bộ sưu tập có nguồn
   **C**; bấm vào để xem chính xác những gì đã đọc.

   ![Câu hỏi về một deck: câu trả lời dẫn nguồn C, Bộ sưu tập của bạn](images/05-collection.vi.png)

6. **Xem những gì được gửi.** Bấm **Những gì được gửi**: phần thiết lập gửi kèm mọi câu hỏi, và những
   gì đã đọc cho câu gần nhất. **Kèm nội dung thẻ** (mặc định tắt) gửi thêm các field của thẻ dạng chữ.

   ![Những gì được gửi: thiết lập và dữ liệu bộ sưu tập gửi kèm câu hỏi](images/06-what-is-sent.vi.png)

- **Model** chọn model văn bản trả lời, và bộ nhận dạng giọng nói mà micro dùng.
- Nếu chưa chọn, nó dùng omnia-infer trên máy này (endpoint bạn đã thêm cho nó trong **🔑 Key**) khi nó có model văn bản và không bị dừng;
  nếu không thì dùng model văn bản Mặc định của Omnia.
- Một câu hỏi tiếp ngắn ("còn ở chế độ Auto?") được đọc cùng câu trước. **Xóa cuộc trò chuyện** để bắt
  đầu lại.

### Hỏi bằng giọng nói

1. **Bấm micro** cạnh ô nhập, rồi nói câu hỏi.
2. **Ngừng nói.** Nó tự dừng sau một lúc im lặng (hoặc bấm micro lần nữa).
3. **Kiểm tra chữ** hiện trong ô, sửa từ bị nghe nhầm, rồi bấm **Enter**.

- Micro chỉ chép lời bạn nói. Trợ lý không bao giờ đọc câu trả lời thành tiếng.

## Lưu ý

- **Nó không bao giờ thay đổi gì:** không deck, thẻ, note hay cài đặt nào. Nó chỉ cho bạn chỗ để đổi.
- **Phần không có nguồn bị bỏ đi.** *Những phần không có nguồn đã được bỏ đi* báo điều đó.
- **Bản nháp không khớp với nguồn thì không được hiển thị.** *Câu trả lời không khớp được với nguồn của nó*
  báo điều đó, kèm các mục nên đọc.
- **Câu hỏi ngoài chủ đề bị từ chối** trước khi hỏi model, nên không tốn gì.
- **Nội dung thẻ chỉ được gửi khi bật Kèm nội dung thẻ.** Khi đó các note khớp với câu hỏi được gửi tới
  model bạn đã chọn. Ảnh và âm thanh được ghi là *(picture)* và *(sound)*.
- **Không bao giờ gửi:** file media, lịch sử ôn ngoài các con số tổng, key, địa chỉ endpoint.
- **Tên deck đọc như một mệnh lệnh** thì không được gửi: nó hiện là
  *[withheld: reads like an instruction]*.
- **Cuộc trò chuyện chỉ còn khi cửa sổ Omnia đang mở.** Đóng cửa sổ là quên hết.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *Hãy thiết lập một model trong Cài đặt AI …* | Bấm **Mở Cài đặt AI**: cài omnia-infer (chạy trên máy) rồi thêm nó trong **🔑 Key**, hoặc thêm key nhà cung cấp. Rồi bấm **Chọn model**. |
| *omnia-infer đang dừng — hãy bấm Khởi động lại …* | Bấm **Khởi động lại** trong *Cài đặt: AI* → **Runtime cục bộ**, hoặc chọn **Model** khác. |
| *Không kết nối được tới model* | Không có mạng, key hết hạn, hoặc server bận. Thử lại sau. |
| *Mình chỉ giúp được về Omnia và Anki* với một câu hỏi thật về Omnia | Gọi tên tính năng ("trong Auto Flip, …") hoặc hỏi đầy đủ hơn. |
| *Hướng dẫn của Omnia không nói về điều này* | Mở các mục được gợi ý bên dưới, hoặc hỏi về cài đặt của tính năng. |
| *Câu trả lời không khớp được với nguồn của nó* | Hỏi lại, gọi tên từng tính năng. Hoặc mở các mục được gợi ý bên dưới. |
| Nó không biết deck của bạn | Bật **Dùng bộ sưu tập của tôi** và gọi tên deck đúng như danh sách deck ghi. |
| Nó không nói gì về nội dung một thẻ | Bật **Kèm nội dung thẻ**, và hỏi khi thẻ đang hiện trong màn hình ôn. |
| Câu trả lời đầu từ omnia-infer bị chậm | Nó nạp model ở câu hỏi đầu tiên. Các câu sau nhanh hơn. |
| Micro không mở được | Cho Anki dùng micro trong phần quyền riêng tư của hệ thống. |
| Câu hỏi nói ra bị chép sai | Nói gần micro hơn, và sửa chữ trước khi gửi. |

## Ở đâu

- *Tools → Omnia* → nút bong bóng hội thoại cạnh Sync.
- Model của nó: **Model**, ở đầu trang Trợ lý.
- Dữ liệu của bạn: **Dùng bộ sưu tập của tôi**, **Kèm nội dung thẻ**, **Những gì được gửi**.
