# Add a Film

## Cách dùng

Biến một video hoặc podcast bạn có thành một deck gồm nhiều cảnh để học. Chỉ cần có file đó: phụ
đề là tùy chọn. Âm thanh của từng đoạn được kiểm tra trước khi thêm bất cứ thứ gì. Tính năng này đi kèm mẫu
**Movie Listening**, và mỗi cảnh là một [note](../glossary/README.md#note) thuộc
[note type](../glossary/README.md#note-type) của mẫu.

1. **Cài mẫu một lần.** *Tools → Omnia* → **Mẫu** → **Movie Listening** → **Cài**.
2. **Chọn các model**, cũng ở khung đó, trong phần **Add a Film**: **Model nghe phim** và **Model dịch**, model
   này cũng đặt tên cho các cảnh. Nếu đã có phụ đề tiếng Anh và tiếng Việt thì không cần model nào, khi đó
   các cảnh chỉ có số thứ tự. Câu hỏi cho [Quiz và Chat](../scene-quiz/README.md) cũng được viết luôn, bằng model chọn
   trong phần **Scene Quiz**.
3. **Bấm Thêm phim…** ở đó, hoặc *Omnia · Thêm phim* trong menu *Tools* của Anki. Lần đầu, hãy bấm **Cài** trong cửa sổ: Omnia
   cần bộ mã hóa âm thanh để đọc phim.
4. **Bấm Chọn video hoặc podcast…** Omnia đọc những gì có trong phim và điền phần còn lại:
   - **Lời thoại tiếng Anh:** phụ đề nằm cạnh phim hoặc trong phim. Khi không có, hoặc khi bạn muốn, *Model
     giọng nói nghe và viết*.
   - **Lời thoại tiếng Việt:** một phụ đề, *Model văn bản dịch*, hoặc *Không*.
   - **Hình:** *Video nhỏ*, *Video rõ hơn* hoặc *Chỉ âm thanh*.
   - **Đoạn:** để trống nếu muốn cả phim, hoặc thử 5 phút trước: *12:30* đến *17:30*.

   ![Cửa sổ Thêm phim: phim không có phụ đề, nên model giọng nói sẽ nghe](images/01-choose.vi.png)
5. **Bấm Tạo các cảnh.** Bạn vẫn dùng Anki được trong lúc này. Cả một bộ phim mất từ 10 phút trở lên, lâu hơn nếu model chậm.
6. **Xem các cảnh.** ✓ là ổn. ⚠ có câu cần xem lại, liệt kê ở dưới. ✗ là không qua kiểm tra âm thanh và không
   được đánh dấu. Nhấp đúp vào một cảnh để nghe đoạn phim.

   ![Các cảnh đã tạo, kèm kết quả kiểm tra âm thanh](images/02-review.vi.png)
7. **Bấm Thêm cảnh.** Phim giờ là một deck riêng: *Movie Listening::(tên phim)*, hoặc nằm trong deck bạn chọn ở
   phần cài đặt bên dưới. Một lần Undo sẽ hoàn tác tất cả.

### Podcast

Chọn file âm thanh của nó: *mp3*, *m4a*, *m4b*, *wav*, *ogg*, *opus* hoặc *flac*. Các bước vẫn vậy, còn cửa sổ nói
về một tập podcast và các phần của nó:

- **Không có hình để chọn.** Thay vào đó, thẻ hiện một sóng âm, đầy dần khi bạn nghe.
- **Nó được cắt ở cuối câu,** thành các phần dài khoảng 35 đến 75 giây: người trong podcast nói gần như không
  nghỉ.
- **Có transcript thì tốt hơn.** File *.srt* hoặc *.vtt* cùng tên nằm cạnh nó được dùng như phụ đề.

Ví dụ: một tập 30 phút cho khoảng 40 thẻ và 9 MB.

![Cửa sổ khi chọn podcast: một tập, không có hình để chọn, và nút Tạo các phần](images/03-podcast.vi.png)

![Thẻ của một podcast: sóng âm thay cho hình](images/04-podcast-card.png)

### Phần kiểm tra âm thanh xem những gì

| Tìm thấy | Điều xảy ra |
|---|---|
| Đoạn phim không có tiếng, hoặc im lặng ở phần lớn các câu | ✗ cảnh không được đánh dấu |
| Phụ đề sớm hoặc trễ một khoảng như nhau ở mọi chỗ | mốc giờ được sửa lại, và bạn được báo |
| Phần lớn từ của phụ đề không nghe thấy: phim khác, bản khác hoặc ngôn ngữ khác | ✗ |
| Một câu không nghe thấy đúng như đã viết, hoặc không có tiếng | ⚠ ở câu đó |
| Câu do model viết trông như bịa ra: một câu lặp đi lặp lại, *Thank you* khi không ai nói, quá nhiều từ, câu mà nó không chắc | ⚠ ở câu đó |

Lời thoại chỉ được so sánh khi đã chọn model giọng nói.

### Cài đặt

Nằm ở trang của mẫu: *Tools → Omnia* → **Mẫu** → **Movie Listening** → **Add a Film**:

- **Model nghe phim** (model giọng nói mặc định của Omnia). Các model Whisper và Parakeet cho mốc giờ từng từ.
- **Model dịch** (model văn bản mặc định của Omnia).
- **Hình của phim mới** (*Video nhỏ*).
- **Deck chứa các phim mới** (*Movie Listening*). Chọn một deck bất kỳ, hoặc **Thêm deck…** để tạo deck mới.
  Phim đã thêm trước đó vẫn ở deck hiện tại của nó, và các cảnh mới cũng vào đó.
- **So phụ đề với âm thanh** (bật).
- **Đặt tên cho từng cảnh** (bật): một tên và một câu về chuyện đang diễn ra, ở đầu thẻ của cảnh.
- **Thêm phim vào note type này** (bật).

## Lưu ý

- **Dung lượng.** Cả một bộ phim chiếm khoảng 70 đến 180 MB ở dạng video nhỏ, 20 đến 30 MB nếu chỉ có âm
  thanh. Tất cả đều được đồng bộ lên AnkiWeb và về các máy khác của bạn.
- **Model có thể nghe nhầm.** Hãy sửa câu trong trình soạn thảo của Anki: field **Lines** có mỗi câu một dòng.
- **Nhạc có thể che một câu bịa.** Phần kiểm tra chỉ nghe độ to, không nghe nghĩa. Hãy tin tai bạn.
- **Model trên đám mây sẽ nhận âm thanh của phim.** Model trên máy bạn thì giữ nó lại.
- **Chỉ dùng phim bạn được phép dùng**, và cho riêng bạn. Omnia không tải phim hay phụ đề.
- **Phụ đề dạng ảnh** (từ DVD hoặc Blu-ray) không đọc được: hãy để model giọng nói nghe.

## Khi có gì đó không ổn

| Bạn thấy | Cách xử lý |
|---|---|
| *Để viết lời thoại, cần một model giọng nói* | Chọn một model trong [Cài đặt AI](../ai-settings/README.md), hoặc chọn file phụ đề. |
| *Không tìm thấy câu thoại nào* | Chọn **Track âm thanh** khác, hoặc nguồn khác cho **Lời thoại tiếng Anh**. |
| *Model giọng nói nghe ra …, không phải tiếng Anh* | Track này là bản lồng tiếng: hãy chọn track tiếng Anh. |
| Nhiều cảnh có dấu ✗ | Phụ đề dành cho bản phim khác: hãy chọn *Model giọng nói nghe và viết*. |
| *Các đoạn phim chưa được so với phụ đề* | Chưa có model giọng nói: chỉ mới kiểm tra âm thanh. |
| Các cảnh đã thêm trước đó không được thêm lại | Chúng được giữ nguyên. Hãy xóa chúng trước nếu muốn tạo lại. |

## Ở đâu

- *Tools* → **Omnia · Thêm phim** (⇧⌘F, hoặc Ctrl+Shift+F trên Windows và Linux)
- *Tools → Omnia* → **Mẫu** → **Movie Listening** → **Thêm phim…**, các cài đặt của **Add a Film**
  nằm ngay bên dưới.

Hình: *Tears of Steel*, (CC) Blender Foundation | mango.blender.org (CC BY 3.0).
