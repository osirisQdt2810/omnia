# Trợ lý

## Cách dùng

Trả lời câu hỏi của bạn về Omnia, Anki, các deck và các từ của bạn, và cho biết mỗi phần lấy từ đâu.
Trước khi trả lời, nó tự tra cứu:

- **Hướng dẫn của Omnia**: mỗi tính năng làm gì và các tính năng chạy cùng nhau ra sao.
- **Code của Omnia**, và của [omnia-infer](../glossary/README.vi.md#omnia-infer) cùng các clipper, khi chỉ code mới nói chính xác một việc chạy
  thế nào (thứ tự các tính năng chấm điểm). Câu trả lời nói lại bằng lời thường; hãy hỏi xin code nếu
  muốn xem.
- **Các deck của bạn**, khi bật **Dùng bộ sưu tập của tôi**: số thẻ hôm nay, thẻ theo trạng thái,
  retention, options preset, và [card template](../glossary/README.vi.md#card-template) (mặt trước, mặt sau, styling) của [note type](../glossary/README.vi.md#note-type) hay thẻ bạn
  nhắc tên.
- **Note và thẻ của bạn**, khi bật thêm **Cho Trợ lý đọc thẻ của tôi** (mặc định đang bật): nó tìm
  trong note của bạn và đọc các [field](../glossary/README.vi.md#field) của một note cùng lịch ôn của từng thẻ (đến hạn, [interval](../glossary/README.vi.md#interval),
  [stability](../glossary/README.vi.md#fsrs-stability-và-retrievability), khả năng nhớ, số lần quên).
- **Kiến thức chung về Anki**, có ghi rõ, kèm liên kết tới hướng dẫn của Anki.

Trong lúc tra cứu, một dòng mờ cho biết nó đang làm gì (*Đang tìm trong note của bạn: resilient…*). Nó
chỉ đọc: không bao giờ thay đổi deck, thẻ, note hay cài đặt nào. Nó trả lời bằng ngôn ngữ bạn hỏi.
Không cần tải gì. Nó cần một model văn bản.

Bạn hỏi hai tính năng chạy cùng nhau thế nào, rồi hỏi về một deck của bạn.

1. **Mở nó.** *Tools → Omnia* → nút bong bóng hội thoại cạnh Sync, ở đầu thanh bên.

   ![Trợ lý: các tùy chọn, Các cuộc hội thoại và Cuộc hội thoại mới, và câu hỏi gợi ý](images/01-open.vi.png)

2. **Hỏi.** Gõ câu hỏi, hoặc bấm một câu gợi ý. **Enter** để gửi; **Shift+Enter** để xuống dòng.

   ![Một câu hỏi gõ trong ô của Trợ lý](images/02-question.vi.png)

3. **Đọc câu trả lời.** Ba chấm nhấp nháy cho tới khi model bắt đầu. Trong lúc model viết, một bản
   nháp mờ hiện ra. Bản nháp được đối chiếu với nguồn, rồi câu trả lời thay chỗ nó. Mỗi phần có một
   nguồn đánh số. **Esc** (hoặc **Dừng**) dừng câu trả lời.

   ![Câu trả lời: mỗi phần có nguồn đánh số, các nguồn liệt kê bên dưới](images/03-answer.vi.png)

4. **Mở một nguồn.** Bấm số của nó: mục hướng dẫn đó mở bên cạnh câu trả lời. **Mở trong trang của nó**
   đưa bạn tới chính tính năng đó. Một đoạn code cho thấy file và dòng của nó; một template hay một note
   cho thấy đúng những gì đã đọc, và một note có nút **Mở trong Browse**.

   ![Nguồn mở bên cạnh câu trả lời: Memory Stages, Lưu ý](images/04-source.vi.png)

5. **Hỏi về deck của bạn.** Gọi tên deck đúng như danh sách deck ghi. Phần đọc từ bộ sưu tập có nguồn
   **C**; bấm vào để xem chính xác những gì đã đọc.

   ![Câu hỏi về một deck: câu trả lời dẫn nguồn C, Bộ sưu tập của bạn](images/05-collection.vi.png)

6. **Hỏi về một từ của bạn.** "Từ *resilient* của tôi học tới đâu rồi?" Nó tìm note, đọc lịch ôn của
   các thẻ, và trả lời kèm một nguồn **Note**. Bấm vào để xem những gì đã đọc, rồi **Mở trong Browse**
   để xem note đó trong Anki.

- **Model** chọn model văn bản trả lời, và bộ nhận dạng giọng nói mà micro dùng.
- Nếu chưa chọn, nó dùng omnia-infer trên máy này ([endpoint](../glossary/README.vi.md#endpoint) bạn đã thêm cho nó trong **🔑 Key**) khi nó có model văn bản và không bị dừng;
  nếu không thì dùng model văn bản [Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia).

### Các cuộc hội thoại

1. **Hỏi tiếp.** Hỏi "bước đó dùng để làm gì?" hay "còn ở chế độ Auto?" mà không cần gọi lại tên
   tính năng: Trợ lý đọc cả cuộc hội thoại, nên nó hiểu bạn đang nói về gì.
2. **Bắt đầu cuộc mới.** **Cuộc hội thoại mới** làm trống trang cho một chủ đề mới. Cuộc đang dở vẫn
   được giữ.
3. **Quay lại một cuộc cũ.** **Các cuộc hội thoại** liệt kê những cuộc đã giữ, mới nhất trước, mỗi
   cuộc theo câu hỏi đầu tiên và ngày. Cuộc đang mở được tô sáng. Bấm vào một cuộc để đọc lại và hỏi
   tiếp; **×** để xóa nó.

   ![Các cuộc hội thoại đang mở: hai cuộc đã lưu, mới nhất trước, cuộc đang mở được tô sáng](images/06-conversations.vi.png)

- Các cuộc hội thoại được lưu **chỉ trên máy tính này**, trong thư mục riêng của Omnia. Chúng không được
  đồng bộ sang các máy tính khác của bạn.
- Giữ 50 cuộc mới nhất; các cuộc cũ hơn bị xóa.
- Một cuộc hội thoại giữ cả những gì Trợ lý đã đọc từ note của bạn cho nó. Xóa cuộc đó để bỏ đi.
- Đổi ngôn ngữ của Omnia giữa tiếng Anh và tiếng Việt vẫn giữ cuộc hội thoại đang mở.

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
- **Nó chỉ đọc thẻ của bạn khi bật Cho Trợ lý đọc thẻ của tôi.** Khi đó các note nó tra cứu được gửi tới
  model bạn đã chọn. Ảnh và âm thanh được ghi là *(picture)* và *(sound)*. Tắt đi thì nó không tìm hay
  đọc note của bạn nữa; deck và [template](../glossary/README.vi.md#card-template) vẫn cần **Dùng bộ sưu tập của tôi**.
- **Model không tự tra cứu được** (một số server chạy trên máy) thì trả lời một lần, từ hướng dẫn và
  những phần bộ sưu tập mà câu hỏi nhắc tới, như trước.
- **Không bao giờ gửi:** file media, lịch sử ôn ngoài các con số tổng, key, địa chỉ [endpoint](../glossary/README.vi.md#endpoint).
- **Tên deck đọc như một mệnh lệnh** thì không được gửi: nó hiện là
  *[withheld: reads like an instruction]*.
- **Mỗi cửa sổ Omnia mở ra với một cuộc hội thoại mới.** Các cuộc trước nằm trong **Các cuộc hội thoại**.
- **Cuộc hội thoại dài được đọc từ phần mới nhất.** Khi nó không còn vừa với model, các câu hỏi cũ nhất
  bị bỏ ra. Hãy bắt đầu **Cuộc hội thoại mới** cho một chủ đề mới.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *Hãy thiết lập một model trong Cài đặt AI …* | Bấm **Mở Cài đặt AI**: cài [omnia-infer](../glossary/README.vi.md#omnia-infer) (chạy trên máy) rồi thêm nó trong **🔑 Key**, hoặc thêm key [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp). Rồi bấm **Chọn model**. |
| *omnia-infer đang dừng — hãy bấm Khởi động lại …* | Bấm **Khởi động lại** trong *Cài đặt: AI* → **[Runtime cục bộ](../glossary/README.vi.md#runtime-cục-bộ)**, hoặc chọn **Model** khác. |
| *Không kết nối được tới model* | Không có mạng, key hết hạn, hoặc server bận. Thử lại sau. |
| *… Model không viết câu trả lời* | Model đã dùng hết lượt trả lời để suy nghĩ. Hỏi lại, hoặc chọn **Model** khác. |
| *Mình chỉ giúp được về Omnia và Anki* với một câu hỏi thật về Omnia | Gọi tên tính năng ("trong Auto Flip, …") hoặc hỏi đầy đủ hơn. |
| *Hướng dẫn của Omnia không nói về điều này* | Mở các mục được gợi ý bên dưới, hoặc hỏi về cài đặt của tính năng. |
| *Câu trả lời không khớp được với nguồn của nó* | Hỏi lại, gọi tên từng tính năng. Hoặc mở các mục được gợi ý bên dưới. |
| Nó không biết deck của bạn | Bật **Dùng bộ sưu tập của tôi** và gọi tên deck đúng như danh sách deck ghi. |
| Nó không nói gì về nội dung một thẻ | Bật **Cho Trợ lý đọc thẻ của tôi**, và nhắc tên từ hoặc thẻ đó. |
| *Mình chỉ giúp được về Omnia và Anki* sau "chào" hay "cảm ơn" | Câu đó dành cho câu hỏi về chủ đề khác. Lời chào chỉ nhận một câu chào ngắn; hãy hỏi tiếp câu của bạn. |
| Câu trả lời đầu từ omnia-infer bị chậm | Nó nạp model ở câu hỏi đầu tiên. Các câu sau nhanh hơn. |
| Micro không mở được | Cho Anki dùng micro trong phần quyền riêng tư của hệ thống. |
| Câu hỏi nói ra bị chép sai | Nói gần micro hơn, và sửa chữ trước khi gửi. |
| Câu hỏi tiếp được trả lời về chuyện khác | Gọi tên tính năng trong câu hỏi, hoặc bắt đầu **Cuộc hội thoại mới** cho chủ đề mới. |

## Ở đâu

- *Tools → Omnia* → nút bong bóng hội thoại cạnh Sync.
- Model của nó: **Model**, ở đầu trang Trợ lý.
- Các cuộc hội thoại của bạn: **Các cuộc hội thoại** và **Cuộc hội thoại mới**, ở đầu trang Trợ lý.
- Dữ liệu của bạn: **Dùng bộ sưu tập của tôi**, **Cho Trợ lý đọc thẻ của tôi**.
