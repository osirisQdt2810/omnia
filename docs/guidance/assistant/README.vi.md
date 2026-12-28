# Trợ lý

## Cách dùng

Trả lời câu hỏi của bạn về Omnia, Anki, các deck, các từ của bạn và ngôn ngữ bạn đang học. Phần nào
nói về Omnia, Anki và deck của bạn đều ghi rõ nguồn. Trước khi trả lời, nó tự tra cứu:

- **Hướng dẫn của Omnia**: mỗi tính năng làm gì và các tính năng chạy cùng nhau ra sao.
- **Code của Omnia**, và của [omnia-infer](../glossary/README.vi.md#omnia-infer) cùng các clipper, khi chỉ code mới nói chính xác một việc chạy
  thế nào (thứ tự các tính năng chấm điểm). Câu trả lời nói lại bằng lời thường; hãy hỏi xin code nếu
  muốn xem.
- **Các deck của bạn**, khi bật **Bộ sưu tập**: số thẻ hôm nay, thẻ theo trạng thái,
  retention, options preset, và [card template](../glossary/README.vi.md#card-template) (mặt trước, mặt sau, styling) của [note type](../glossary/README.vi.md#note-type) hay thẻ bạn
  nhắc tên.
- **Note và thẻ của bạn**, khi bật thêm **Đọc thẻ** (mặc định đang bật): nó tìm
  trong note của bạn và đọc các [field](../glossary/README.vi.md#field) của một note cùng lịch ôn của từng thẻ (đến hạn, [interval](../glossary/README.vi.md#interval),
  [stability](../glossary/README.vi.md#fsrs-stability-và-retrievability), khả năng nhớ, số lần quên).
- **Kiến thức chung về Anki**, có ghi rõ, kèm liên kết tới hướng dẫn của Anki.
- **Điều chính model biết về ngôn ngữ**: nghĩa, sắc thái và cách dùng của một từ, ngữ pháp, một câu.
  Bạn có thể hỏi thật ngắn: *viable là gì*, *cách dùng viable*, *viable vs feasible*. Khi đang mở một thẻ, từ bạn hỏi không cần có trên thẻ.
  Phần này không cần nguồn; một dòng dưới câu trả lời nhắc rằng nó có thể sai.

Trong lúc tra cứu, một dòng mờ cho biết nó đang làm gì (*Đang tìm trong note của bạn: resilient…*). Nó
chỉ đọc: không bao giờ thay đổi deck, thẻ, note hay cài đặt nào. Nó trả lời bằng ngôn ngữ bạn hỏi.
Không cần tải gì. Nó cần một model văn bản.

Bạn hỏi hai tính năng chạy cùng nhau thế nào, rồi hỏi về một deck của bạn.

1. **Mở nó.** *Tools → Omnia* → nút bong bóng hội thoại cạnh Sync, ở đầu thanh bên.
   Ở trên cùng: tên cuộc hội thoại, rồi **?** (hướng dẫn này), **Đánh dấu**, **Lịch sử** và **Cuộc
   hội thoại mới**. Dưới ô câu hỏi: hai công tắc **Bộ sưu tập** và **Đọc thẻ**, và nút **Model**. Trỏ
   chuột vào một nút để đọc nó làm gì.

   ![Trợ lý: tên và các biểu tượng ở trên cùng, câu hỏi gợi ý, và ô câu hỏi với các công tắc và nút Model](images/01-open.vi.png)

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

- Nút **Model** ghi tên model đang trả lời. Bấm vào để chọn model văn bản, và bộ nhận dạng giọng nói
  mà micro dùng.
- Nếu chưa chọn, nó dùng omnia-infer trên máy này ([endpoint](../glossary/README.vi.md#endpoint) bạn đã thêm cho nó trong **🔑 Key**) khi nó có model văn bản và không bị dừng;
  nếu không thì dùng model văn bản [Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia).

### Các cuộc hội thoại

1. **Hỏi tiếp.** Hỏi "bước đó dùng để làm gì?" hay "còn ở chế độ Auto?" mà không cần gọi lại tên
   tính năng: Trợ lý đọc cả cuộc hội thoại, nên nó hiểu bạn đang nói về gì. Muốn nghe lại câu trả
   lời vừa rồi, hãy nhờ "trả lời bằng tiếng Anh", "ngắn gọn hơn", "đơn giản hơn" hay "cho ví dụ":
   nó trả lời lại câu hỏi vừa rồi từ cùng các nguồn.
2. **Bắt đầu cuộc mới.** **Cuộc hội thoại mới** (bong bóng hội thoại có dấu **+**, góc trên bên phải)
   làm trống trang cho một chủ đề mới. Cuộc đang dở vẫn được giữ. Tên ở trên cùng ghi *Cuộc hội thoại
   mới* cho tới khi bạn hỏi; sau đó nó là câu hỏi đầu tiên của bạn.
3. **Quay lại một cuộc cũ.** **Lịch sử** (hình đồng hồ) mở các cuộc hội thoại của bạn đè lên trang,
   mới nhất trước, mỗi cuộc theo câu hỏi đầu tiên và cách đây bao lâu (*4 phút*, *2 giờ*, *3 ngày*, rồi
   ngày). Cuộc đang mở được tô sáng. Gõ vào ô tìm kiếm để tìm một cuộc theo câu hỏi đầu tiên: chữ hoa
   và dấu không quan trọng. Bấm vào một cuộc để đọc lại và hỏi tiếp. **×**, hiện khi bạn trỏ chuột vào
   một dòng, xóa cuộc đó. **Esc** hoặc bấm ra ngoài để đóng Lịch sử.

   ![Lịch sử mở đè lên trang: ô tìm kiếm, hai cuộc hội thoại kèm thời gian, cuộc đang mở được tô sáng, và Đã đánh dấu đang thu gọn với 1](images/06-history.vi.png)

4. **Giữ lại một cuộc.** **Đánh dấu** (góc trên bên phải) giữ cuộc đang mở dù sau đó có bao nhiêu cuộc
   mới hơn. Nó được tô đầy khi đang bật; bấm lần nữa để bỏ. Các cuộc đã đánh dấu nằm trong nhóm **Đã
   đánh dấu** ở cuối Lịch sử; bấm vào để mở nhóm.

   ![Một cuộc đã đánh dấu: dấu đánh dấu tô đầy ở trên cùng, và trong Lịch sử, nhóm Đã đánh dấu mở với cuộc đó](images/07-bookmarked.vi.png)

- Các cuộc hội thoại được lưu **chỉ trên máy tính này**, trong thư mục riêng của Omnia. Chúng không được
  đồng bộ sang các máy tính khác của bạn.
- Giữ 50 cuộc mới nhất, và thêm mọi cuộc đã đánh dấu; các cuộc cũ hơn bị xóa.
- Một cuộc hội thoại đánh dấu được khi nó đã có câu trả lời đầu tiên.
- Một cuộc hội thoại giữ cả những gì Trợ lý đã đọc từ note của bạn cho nó. Xóa cuộc đó để bỏ đi.
- Đổi ngôn ngữ của Omnia giữa tiếng Anh và tiếng Việt vẫn giữ cuộc hội thoại đang mở.

### Hỏi trong lúc ôn

Hỏi về thẻ đang hiện mà không cần rời thẻ.

1. **Mở bảng.** Nhấn **💬**, ngay sau Edit ở thanh dưới của Anki, hoặc `Ctrl + Shift + E`
   (`⌘ + Shift + E` trên Mac). Dùng được ở cả hai mặt thẻ; nhấn lần nữa, hoặc **Esc**, để đóng. Kéo
   mép bảng để đổi độ rộng.
2. **Chọn một câu hỏi nhanh, hoặc nhập.** Câu hỏi nhanh là các nút ở trên cùng: bấm vào, hoặc nhấn số
   của nó (**1** đến **9**). Hoặc nhập câu hỏi rồi nhấn **Enter**; micro có thể chép lời giúp bạn.
3. **Bôi chọn một từ trước** để hỏi về từ đó: bôi chọn trên thẻ, nó hiện phía trên ô nhập ở **Đang
   chọn**. Nó được gửi cùng câu hỏi kế tiếp.
4. **Hỏi thêm.** "Ngắn gọn hơn", "thêm một ví dụ", "sao không dùng *tough*?": nó nhớ cuộc hội thoại
   cho tới thẻ sau.
5. **Giữ câu trả lời.** Bấm **Lưu vào field** bên dưới, chọn field, rồi **Thêm** (vào sau nội dung đang
   có) hoặc **Thay thế**. Undo của Anki lấy lại nội dung cũ.

- Khi bảng còn mở, Auto Flip, Voice Answer và Auto Advance của Anki đều chờ.
- Nó trả lời bằng ngôn ngữ Omnia đang hiển thị. Muốn ngôn ngữ khác, hãy nói trong câu hỏi.
- Câu trả lời được nhớ trên máy tính này. Hỏi lại về một thẻ không đổi, nó hiện ngay kèm *Đã trả lời
  trước đây*; **Hỏi lại** để hỏi model lần nữa.
  Câu trả lời về lượt ôn hay cài đặt của bạn thì không được nhớ, vì chúng thay đổi.

**Tự viết câu hỏi nhanh:** nút ⚡ ở đầu Trợ lý, hoặc ⚙ trong bảng.

- **Câu hỏi** là điều được hỏi. Khi để trống, câu đã lưu trước đó vẫn được giữ; bấm **×** để xóa. **Chèn field…** đưa vào một field của note, như `{{Word}}`, hoặc
  `{{Selection}}`: phần bạn bôi chọn trên thẻ.
- **Hiện ở** giới hạn câu hỏi cho một note type, hoặc một thẻ của nó. Để trống thì có ở mọi thẻ.
- **Phím tắt riêng (không bắt buộc)** mở bảng và hỏi luôn.
- **Nhớ câu trả lời** (mặc định bật) hiện lại câu trả lời đã có khi thẻ không đổi. Hãy tắt với câu hỏi cần
  khác đi mỗi lần, như câu đố.
- **Nút khi ôn thẻ** ẩn hoặc hiện nút 💬; **Mở hoặc đóng bảng** đặt phím cho bảng.
- Một số mẫu thêm câu hỏi nhanh của riêng chúng. Câu nào bạn đã sửa hay xóa thì giữ nguyên như vậy.

### Hỏi bằng giọng nói

1. **Bấm micro** cạnh ô nhập, rồi nói câu hỏi.
2. **Xem chữ hiện ra** trong ô khi bạn nói, màu xám: đó là **Chép lời trực tiếp**, với một model
   giọng nói có dấu *trực tiếp trong Trợ lý*.
3. **Ngừng nói.** Nó tự dừng sau một lúc im lặng (hoặc bấm micro lần nữa, hoặc **Esc**). Chữ xám
   được sửa lại một lần nữa và chuyển sang màu đen.
4. **Kiểm tra chữ**, sửa chữ bị nghe nhầm, rồi bấm **Enter**.

- **Chép lời trực tiếp** là một công tắc trong phần **Model** (nút **Model**), dưới model giọng
  nói. Mặc định bật. Dòng bên cạnh cho biết câu hỏi tới có được chép trực tiếp không, và vì sao.
- Model giọng nói trực tiếp là một model của omnia-infer: **Parakeet TDT 0.6B v2** trên Mac (chế độ
  GPU), **Nemotron Speech Streaming** trên server Linux có GPU NVIDIA. Phần **Model** đánh dấu mỗi
  model đó là *trực tiếp trong Trợ lý*.
- Không có model đó, hoặc công tắc tắt, chữ hiện ra một lần khi bạn nói xong. Dòng trên ô nhập
  cho biết điều đó khi đang nghe.
- Micro chỉ chép lời bạn nói. Trợ lý không bao giờ đọc câu trả lời thành tiếng.

## Lưu ý

- **Nó không bao giờ thay đổi gì:** không deck, thẻ, note hay cài đặt nào. Nó chỉ cho bạn chỗ để đổi.
- **Phần nói về Omnia, Anki hay deck của bạn mà không có nguồn thì bị bỏ đi.** *Những phần không có nguồn
  đã được bỏ đi* báo điều đó. Điều model biết về ngôn ngữ thì được giữ, không cần nguồn.
- **Bản nháp không khớp với nguồn thì không được hiển thị.** *Câu trả lời không khớp được với nguồn của nó*
  báo điều đó, kèm các mục nên đọc.
- **Con số phải lấy từ nguồn.** Một phần nói "30 thẻ đến hạn" trong khi bộ sưu tập của bạn ghi 80
  sẽ bị bỏ, giống một phần không có nguồn.
- **Câu hỏi ngoài chủ đề bị từ chối** (tin tức, lập trình) trước khi hỏi model, nên không tốn gì. Trong
  bảng mở trên một thẻ, câu hỏi về điều thẻ đó dạy đều được trả lời, dù là chủ đề nào.
- **Nó chỉ đọc thẻ của bạn khi bật Đọc thẻ.** Khi đó các note nó tra cứu được gửi tới model bạn đã
  chọn. Ảnh và âm thanh được ghi là *(picture)* và *(sound)*. Tắt đi thì nó không tìm hay đọc note của
  bạn nữa; deck và [template](../glossary/README.vi.md#card-template) vẫn cần **Bộ sưu tập**.
- **Model không tự tra cứu được** (một số server chạy trên máy) thì trả lời một lần, từ hướng dẫn và
  những phần bộ sưu tập mà câu hỏi nhắc tới, như trước.
- **Hỏi về một thẻ thì chữ trong note đó được gửi** tới model bạn đã chọn, kể cả khi tắt **Bộ sưu tập**
  và **Đọc thẻ**: các field, phần bạn bôi chọn, câu hỏi và, ở thẻ bài học,
  các câu trả lời của bạn tới lúc đó. Note rất dài (hơn khoảng 2.500 từ) bị cắt bớt, và bảng báo điều đó.
  Hình ảnh và âm thanh không được gửi.
- **Bảng đóng khi sang thẻ sau**, và cuộc hội thoại trong đó không nằm trong **Lịch sử**.
- **Nó không giấu đáp án.** Hỏi ở mặt trước, nó có thể nói ra điều ở mặt sau.
- **Không bao giờ gửi:** file media, lịch sử ôn ngoài các con số tổng, key, địa chỉ [endpoint](../glossary/README.vi.md#endpoint).
- **Tên deck đọc như một mệnh lệnh** thì không được gửi: nó hiện là
  *[withheld: reads like an instruction]*.
- **Chép lời trực tiếp theo ngôn ngữ Omnia đang hiển thị.** Khi Omnia hiển thị tiếng Việt, chưa có
  model trực tiếp nào nghe được tiếng Việt: câu hỏi tiếng Việt được chép lời khi bạn nói xong, bằng
  model giọng nói của bạn (Whisper nghe được tiếng Việt).
- **Esc giữ câu hỏi trực tiếp, và bỏ câu hỏi chép một lần.** Với câu hỏi trực tiếp, Esc dừng nghe và
  giữ chữ; nếu không, Esc bỏ câu hỏi đang nói.
- **Mỗi cửa sổ Omnia mở ra với một cuộc hội thoại mới.** Các cuộc trước nằm trong **Lịch sử**.
- **Cuộc hội thoại dài được đọc từ phần mới nhất.** Khi nó không còn vừa với model, các câu hỏi cũ nhất
  bị bỏ ra. Hãy bắt đầu **Cuộc hội thoại mới** cho một chủ đề mới.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *Hãy thiết lập một model trong Cài đặt AI …* | Bấm **Mở Cài đặt AI**: cài [omnia-infer](../glossary/README.vi.md#omnia-infer) (chạy trên máy) rồi thêm nó trong **🔑 Key**, hoặc thêm key [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp). Rồi bấm **Chọn model**. |
| *omnia-infer đang dừng — hãy bấm Khởi động lại …* | Bấm **Khởi động lại** trong *Cài đặt: AI* → **[Model trên máy](../glossary/README.vi.md#model-trên-máy)**, hoặc chọn model khác bằng nút **Model**. |
| *Không kết nối được tới model* | Không có mạng, key hết hạn, hoặc server bận. Thử lại sau. |
| *… Model không viết câu trả lời* | Model đã dùng hết lượt trả lời để suy nghĩ. Hỏi lại, hoặc chọn model khác bằng nút **Model**. |
| *Mình chỉ giúp được về Omnia, Anki và ngôn ngữ bạn đang học* với một câu hỏi thật về Omnia | Gọi tên tính năng ("trong Auto Flip, …") hoặc hỏi đầy đủ hơn. |
| *Hướng dẫn của Omnia không nói về điều này* | Mở các mục được gợi ý bên dưới, hoặc hỏi về cài đặt của tính năng. |
| *Câu trả lời không khớp được với nguồn của nó* | Hỏi lại, gọi tên từng tính năng. Hoặc mở các mục được gợi ý bên dưới. |
| Nó không biết deck của bạn | Bật **Bộ sưu tập**, dưới ô câu hỏi, và gọi tên deck đúng như danh sách deck ghi. |
| Nó không nói gì về nội dung một thẻ | Bật **Đọc thẻ**, dưới ô câu hỏi, và nhắc tên từ hoặc thẻ đó. |
| *Mình chỉ giúp được về Omnia, Anki và ngôn ngữ bạn đang học* sau "chào" hay "cảm ơn" | Câu đó dành cho câu hỏi về chủ đề khác. Lời chào chỉ nhận một câu chào ngắn; hãy hỏi tiếp câu của bạn. |
| Không có 💬 ở thanh dưới | Bật **Nút khi ôn thẻ**: nút ⚡ ở đầu Trợ lý. |
| Một câu hỏi nhanh bị mờ | Trỏ chuột vào nó: nó cần một field mà note type này không có, hoặc một từ được bôi chọn trên thẻ. |
| Thiếu một câu hỏi nhanh | Xem mục **Hiện ở** của nó: có thể nó dành cho note type hay thẻ khác. |
| Phím tắt mới không chạy | Nó có tác dụng từ lần mở ôn tiếp theo. |
| Câu trả lời đầu từ omnia-infer bị chậm | Nó nạp model ở câu hỏi đầu tiên. Các câu sau nhanh hơn. |
| Micro không mở được | Cho Anki dùng micro trong phần quyền riêng tư của hệ thống. |
| Câu hỏi nói ra bị chép sai | Nói gần micro hơn, và sửa chữ trước khi gửi. |
| Không có chữ nào hiện ra khi bạn nói | Mở phần **Model**: dòng cạnh **Chép lời trực tiếp** cho biết vì sao (công tắc tắt, model giọng nói không trực tiếp, Omnia đang hiển thị tiếng Việt). Chọn một model giọng nói có dấu *trực tiếp trong Trợ lý*. |
| *Chép lời trực tiếp đã dừng …* khi bạn đang nói | Model trực tiếp gặp lỗi (server bận hoặc cũ). Cứ nói tiếp: câu hỏi được chép lời khi bạn dừng. Cập nhật omnia-infer lên 1.5 trở lên. |
| *Không nghe được micro trực tiếp …* | Bấm micro lần nữa: câu hỏi được ghi âm và chép lời khi bạn dừng, cho tới khi mở lại khung. Thường do micro của tai nghe Bluetooth: hãy chọn micro của máy tính. |
| Câu hỏi tiếp được trả lời về chuyện khác | Gọi tên tính năng trong câu hỏi, hoặc bắt đầu **Cuộc hội thoại mới** cho chủ đề mới. |
| Một cuộc hội thoại bạn cần không còn trong Lịch sử | Chỉ 50 cuộc mới nhất được giữ. Hãy **Đánh dấu** những cuộc bạn muốn giữ, và tìm chúng trong **Đã đánh dấu**. |
| Không bấm được **Đánh dấu** | Hãy hỏi câu đầu tiên: cuộc hội thoại được lưu từ câu trả lời đầu tiên. |

## Ở đâu

- *Tools → Omnia* → nút bong bóng hội thoại cạnh Sync.
- Khi đang ôn: nút 💬 sau Edit ở thanh dưới của Anki, hoặc `Ctrl + Shift + E`.
- Các câu hỏi nhanh: nút ⚡ ở góc trên bên phải của Trợ lý.
- Hướng dẫn này: **?**, ở góc trên bên phải của Trợ lý.
- Các cuộc hội thoại của bạn: **Đánh dấu**, **Lịch sử** và **Cuộc hội thoại mới**, ở góc trên bên phải.
- Model của nó: nút **Model**, dưới ô câu hỏi.
- Dữ liệu của bạn: hai công tắc **Bộ sưu tập** và **Đọc thẻ**, dưới ô câu hỏi.
