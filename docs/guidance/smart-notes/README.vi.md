# Smart Notes

## Cách dùng

Bạn gõ từ; Omnia viết phần còn lại của note: chữ, ảnh và audio.

- Bạn mô tả mỗi [field](../glossary/README.vi.md#field) một lần, cho từng [note type](../glossary/README.vi.md#note-type).
- Các field dựa vào nhau: audio đọc câu ví dụ, câu ví dụ dùng từ gốc.

Bạn thiết lập một note type từ vựng, rồi thêm từ *resilient*.

1. **Thiết lập nhà cung cấp.** Trong [Cài đặt: AI](../ai-settings/README.md), thêm key và chọn Mặc định
   của Omnia. Giọng `edge_tts` và `google_translate` không cần key.
2. **Chọn note type.** *Tools → Omnia* → **Smart Notes**, bật nó lên. Trong câu ở trên cùng, chọn note
   type và field bạn gõ, chẳng hạn `Word`. **Mọi deck** giới hạn ở một số deck.

   ![Smart Notes: Điền các note Vocabulary (demo) từ field Word của chúng, trong Mọi deck](images/01-sentence.vi.png)

3. **Mô tả từng field.** Trong **Field**, với mỗi dòng:
   - bật **Tạo** và chọn **Kiểu**: văn bản, ảnh hoặc âm thanh;
   - viết **Prompt**, chẳng hạn `One natural example sentence using {{Word}}.`; `{{Word}}` được thay bằng
     field đó của note;
   - để **[Nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp)** và **Model** ở *[(kế thừa)](../glossary/README.vi.md#kế-thừa)* để dùng model riêng của Smart Notes (**Đổi**, cạnh
     **Model mà các field này dùng**: **Văn bản**, **Hình ảnh** và **Âm thanh**) hoặc Mặc định của
     Omnia; dòng âm thanh chọn **Nhà cung cấp**, rồi **Model**, rồi **Giọng**, với mọi nhà cung cấp.
   - **Giọng** của dòng âm thanh có thể là **Tự nhận diện (theo ngôn ngữ)**: mỗi note được đọc bằng
     giọng đặt cho ngôn ngữ của nó trong *Cài đặt: AI* → **Âm thanh** → **Chọn giọng…**. Ở dòng có
     **Nhà cung cấp** là *(kế thừa)*, **Giọng** có *(kế thừa)* và **Tự nhận diện (theo ngôn ngữ)**;
     *(kế thừa)* đọc bằng model **Âm thanh**, một nhà cung cấp cùng model và giọng của nó, và giọng
     đó cũng có thể là **Tự nhận diện** (có khi đã có ngôn ngữ được đặt giọng). Khi bạn chưa chọn,
     nó là Mặc định của Omnia với giọng **Tự nhận diện**.
   - muốn nghe nhiều người đọc, đặt **Giọng** của dòng là **Giọng ngẫu nhiên** với ngôn ngữ bạn
     cần, chẳng hạn **Giọng ngẫu nhiên (Tiếng Việt)**: mỗi note được một trong các giọng hiện ra khi
     bạn trỏ vào đó, và giữ giọng ấy khi tạo lại audio. Server của riêng bạn cũng có lựa chọn này khi
     **Model âm thanh** trên thẻ của nó có từ hai giọng của một ngôn ngữ. Mở *Cài đặt: AI* →
     **Âm thanh** một lần lúc server đang chạy để Omnia biết các giọng của nó.
   - dòng ảnh vẽ đúng **Prompt** đã viết, nên hãy viết một cảnh ngắn, cụ thể (model ảnh chỉ đọc
     khoảng 50 từ đầu); riêng dòng **Image** của mẫu AnkiVocabulary nhờ model **Văn bản** đổi prompt
     của nó thành một cảnh như vậy, rồi mới vẽ.
   - dòng chỉ dành cho một loại note thì chọn, dưới tên của nó, **Chỉ note có** một field mà loại
     note đó điền, chẳng hạn field tạo ra thẻ của nó. Trên note để trống field đó, dòng này được để
     nguyên: không tạo, không *bị chặn*, không bị tính. Mặc định là **Mọi note**.
   - Chưa biết viết gì? **✨ Auto-prompt** soạn sẵn các prompt.

   ![Bảng Field cuộn sang phải: Kiểu, Prompt, Nhà cung cấp và Model của mỗi dòng, và Giọng của dòng âm thanh](images/02-fields.vi.png)

4. **Lưu.** *Có thay đổi chưa lưu* hiện cạnh **Lưu** cho tới khi bạn lưu (`Ctrl+S`, `⌘S` trên macOS).
5. **Thêm một note.** Trong cửa sổ Add của Anki, gõ `resilient` vào **Word** rồi bấm **✨** (hoặc
   `Ctrl+Shift+G`).

   ![Cửa sổ Add: đã gõ resilient vào Word, nút ✨ ở cuối thanh công cụ](images/03-add-button.vi.png)

6. **Đọc note.** Vài giây sau đã có định nghĩa, câu ví dụ, audio của nó và một bức ảnh.

   ![Cửa sổ Add sau khi bấm ✨: đã điền Definition, Example, Example audio và Picture](images/04-filled.vi.png)

### Điền nhiều note

1. **Chọn các note** trong Browser, nhấp phải → **✨ Omnia · Tạo field thông minh…**. Trên một deck
   hay note type ở thanh bên của Browser, nó điền mọi note bên dưới có note type đã thiết lập trong
   Smart Notes. Note type chỉ giới hạn ở vài deck thì chỉ được điền trong các deck đó; note của nó
   ở nơi khác được tính là bỏ qua.
2. **Chọn field và cách ghi đè.** Mọi field đều được tick; bỏ tick những field cần để nguyên.
   *Không ghi đè* chỉ điền field còn trống, trừ field đi theo một field khác (audio của một từ):
   nó được tạo lại khi field nó đi theo thay đổi. Các lựa chọn còn lại tạo lại các field được tick, theo
   **Khi ghi đè, thay thế**. Hộp thoại mở sẵn theo tùy chọn của bạn.

   ![Tạo field thông minh trên 3 note: mọi field đều được tick, và lựa chọn ghi đè](images/05-batch.vi.png)

3. **Cứ học tiếp.** Nó chạy nền, mỗi lần một nhóm note. Một tooltip ngắn hiện khi bắt đầu, khoảng mỗi
   100 note (nhiều nhất 2 phút một lần) và lúc kết thúc, cho biết bao nhiêu note đã tạo, bị lỗi
   và bị bỏ qua. Trong lúc bạn ôn, nó vẫn tạo tiếp, cho đến khi khoảng 2.000 note chờ được ghi; phần đã tạo được ghi vào note khi bạn rời màn
   ôn. Dừng nó trên thẻ Smart Notes trong *Tools → Omnia*. Nếu bạn thoát Anki, nó chạy tiếp ở lần
   mở sau.
4. **Tìm phần còn sót.** Tìm `tag:omnia::gen::failed` hoặc `tag:omnia::gen::blocked` trong Browser.

### Đọc chữ trong ảnh

Ảnh chụp một thực đơn nằm trong `Picture`; bạn muốn có chữ của nó trong `Text`.

1. **Chọn model một lần.** Thiết lập **Model đọc chữ trong ảnh** như trong
   [Đọc chữ trong ảnh](../ai-settings/omnia-infer.vi.md#đọc-chữ-trong-ảnh).
2. **Đặt dòng.** Trong **Field**, ở dòng `Text`: bật **Tạo**, đặt **Kiểu** là văn bản, rồi bấm ô
   **Tools** của nó. Bỏ tick **AI** và tick **Chữ trong ảnh**.
3. **Chọn thứ cần đọc.** **Field chứa ảnh**: `Picture`. **Ngôn ngữ của chữ**: *Tiếng Anh*, hoặc
   *Tiếng Việt* khi omnia-infer của bạn chạy trên máy Mac. Bấm **Xong**, rồi **Lưu**.
4. **Điền.** Dán ảnh vào `Picture` rồi bấm **✨**, hoặc chọn nhiều note và dùng
   **✨ Omnia · Tạo field thông minh…**. `Text` giờ chứa thực đơn, theo từng dòng.

Nếu field có nhiều ảnh, chúng được đọc lần lượt, giữa hai phần chữ có một dòng trống. Dòng này không
cần prompt.

## Lưu ý

- **Mỗi yêu cầu đều tốn tiền.** Mỗi [field](../glossary/README.vi.md#field) gửi tới AI là một yêu cầu tới [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) của bạn.
- **Tạo lại sẽ thay chữ bạn đã gõ** khi **Khi ghi đè, thay thế** để ở *Mọi thứ* (mặc định). Chọn
  *Chỉ thứ Omnia đã tạo (và bạn chưa sửa)* để giữ phần bạn viết.
- **Chỗ đã sửa được tính là của bạn.** Field do bạn hoặc Note Maintenance sửa không còn là của Omnia,
  nên *Chỉ thứ Omnia đã tạo* bảo vệ nó.
- **Làm mới sau khi sửa lúc ôn** tạo lại các field làm từ field bạn đã sửa, sau khi bạn trả lời. Thay
  đổi đó là một bước undo riêng.
- **Ghi trạng thái tạo vào một field** thêm một field vào [note type](../glossary/README.vi.md#note-type): lần đồng bộ sau là đồng bộ toàn bộ.
- **Giọng `google_cloud` cần bật thanh toán** trên project Google Cloud của bạn.
- **Field bạn bỏ tick sẽ không được tạo**, kể cả khi đang trống, trừ khi nó đi theo một field được
  tick, như từ được chọn và audio của nó: field đó luôn được cập nhật theo.
- **Mỗi lần một lượt.** Lượt **Tạo field thông minh…** thứ hai bị từ chối khi đang có một lượt
  chạy: hãy chạy lại sau khi lượt đầu kết thúc.
- **Một field chờ đầu vào của nó.** Nó *bị chặn*, và không tốn gì, cho tới khi các field mà prompt của
  nó đọc đã có nội dung.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Bấm ✨ mà không có gì xảy ra | Thiết lập [note type](../glossary/README.vi.md#note-type) trong Smart Notes, với ít nhất một dòng bật **Tạo**. |
| Mọi [field](../glossary/README.vi.md#field) của một lần chạy hàng loạt đều lỗi | Kiểm tra [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) bằng **Chạy thử** trong *Cài đặt: AI*. |
| Một field bị chặn | Thông báo nêu field mà prompt của nó đọc. Điền field đó trước. |
| Lưu bị từ chối: "Có chỗ {{ }} bị hỏng" | Một `{{` chưa được đóng, hoặc không có tên field. Sửa lại dấu ngoặc. |
| "không có ảnh nào trong …" | Dán một ảnh vào field đã chọn ở **Field chứa ảnh**. |
| "… là một liên kết trên mạng" | Sao chép chính ảnh đó, không phải địa chỉ của nó, rồi dán vào field. |
| "… không phải ảnh PNG hoặc JPEG" | Lưu ảnh ở dạng PNG hoặc JPEG rồi thêm lại. |
| "… không có trong thư mục media của Anki" | Thêm lại ảnh, hoặc đồng bộ thiết bị đang có ảnh đó. |
| "Model viết ra phần nó tự suy nghĩ" | Model trả lời bằng phần suy luận của nó cả hai lần nên không có gì được lưu. Thử lại, hoặc chọn model khác cho dòng đó. |
| Audio đọc mọi ngôn ngữ bằng một giọng | Đặt **Giọng** của dòng đó là **Tự nhận diện (theo ngôn ngữ)**, hoặc **Đổi** → **Âm thanh** → một model → **Tự nhận diện**. |
| **Giọng ngẫu nhiên** ghi *25 giọng đã lưu* | Các giọng trên server đã khác so với lúc bạn chọn, hoặc máy này chưa có danh sách giọng. Nó vẫn chạy bình thường. Nếu vài note lỗi vì giọng của chúng không còn, chọn **Giọng ngẫu nhiên** không có mấy chữ đó rồi **Lưu**: khi tạo lại, chỉ note của các giọng đã mất, và note được một giọng mới nhận, là đổi giọng. |
| Audio lỗi với `403 … billing` | Bật thanh toán cho `google_cloud`, hoặc đổi dòng đó sang `edge_tts`. |
| Field ảnh lỗi nhưng văn bản vẫn chạy | Nhà cung cấp không có model ảnh. Đặt **Model ảnh** trên thẻ của nó ở **🔑 Key**. |
| Tạo lại mà vẫn giữ giá trị cũ | Tick **Ghi đè**, hoặc bật **Tạo lại khi chạy hàng loạt**; kiểm tra **Khi ghi đè, thay thế**. |
| Field bạn tự viết bị thay mất | Đặt **Khi ghi đè, thay thế** là *Chỉ thứ Omnia đã tạo (và bạn chưa sửa)*. |
| Undo sau khi trả lời lại trả về các field cũ | Lần làm mới sau khi bạn sửa là một bước riêng: undo thêm lần nữa để rút lại câu trả lời. |
| Thông báo quá ngắn, không rõ lỗi gì | *Tools → Add-ons* → Omnia → **View Files** → `user_files/omnia.log`. |

## Ở đâu

- *Tools → Omnia* → **Smart Notes**: các [note type](../glossary/README.vi.md#note-type) và [field](../glossary/README.vi.md#field) của chúng.
- Tùy chọn cho mọi note type: **⚙ Tùy chọn** → **Chung**.
- Các clipper (cài chúng, clipper nào được Smart Notes điền note): **⚙ Tùy chọn** → **Nâng cao** →
  **Mở Clipper ↗**, hoặc Tools → Omnia → **AI** → **Tính năng** → **Clipper**.
- Một note: **✨** trong trình sửa của Add hoặc Browse, hoặc `Ctrl+Shift+G`.
- Một field: nhấp phải trong field → **✨ Omnia · Tạo field này**.
- Nhiều note: Browser → nhấp phải → **✨ Omnia · Tạo field thông minh…**.
