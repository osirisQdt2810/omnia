# omnia-infer (chạy trên máy)

## Cách dùng

Chạy model AI ngay trên máy tính này — văn bản, nhận dạng giọng nói, giọng đọc, nhúng câu (sentence
embedding), đọc chữ trong ảnh — không cần tài khoản trên mạng hay key trả phí.

Bạn cài nó, thêm nó làm [endpoint](../glossary/README.vi.md#endpoint) trong **🔑 Key**, tải các model sẽ dùng về trên thẻ đó, rồi dùng
như mọi [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) khác. **Model trên máy** là danh mục những gì máy này chạy được;
**🔑 Key** là nơi duy nhất tải về và gỡ model.

1. **Cài.** *Cài đặt: AI* → **[Model trên máy](../glossary/README.vi.md#model-trên-máy)**. Khi chưa cài, trang chỉ có một thẻ, **Chạy model AI
   ngay trên máy tính này**: bấm **Cài omnia-infer**.
   - Khoảng 200 MB. Chưa tải model nào.
   - Dòng hiện ra cho thấy từng bước; **Hủy** dừng việc cài và xóa những gì đã tải.

   ![Model trên máy: thẻ Chạy model AI ngay trên máy tính này, có nút Cài omnia-infer](images/o01-install.vi.png)

2. **Đọc danh mục.** Khi nó chạy, **Model** liệt kê mọi model máy này chạy được, từng loại
   một: chọn một tab, **Văn bản**, **Hình ảnh**, **Giọng nói**, **Giọng đọc**, **Nhúng
   câu (sentence embedding)**, **Chữ trong ảnh** hoặc **Nhận biết giọng nói** (chỉ loại máy này chạy được mới có tab). Trang mở ở **Văn bản**.
   - Các dòng đầu cho biết máy này là gì (số nhân, bộ nhớ, GPU) và dung lượng đĩa runtime và [trọng số](../glossary/README.vi.md#trọng-số)
     model đang dùng.
   - Mỗi model ghi dung lượng, giấy phép và ngôn ngữ, một nhãn cho mỗi chế độ (**CPU ✓**,
     **GPU ✓**, viền xanh ở chế độ đã cài) và trạng thái: **Đã cài (CPU, GPU)**, hoặc **Chưa cài**
     kèm nơi tải nó về.
   - Các cỡ của cùng một model nằm chung một thẻ: **Qwen3 Instruct** có **1.7B** và **4B**,
     **Whisper** có từ **tiny** đến **large-v3-turbo**. Bấm một cỡ (hoặc dùng phím mũi tên) để xem
     dung lượng, giấy phép, nhãn chế độ và trạng thái của cỡ đó. Thẻ mở ở cỡ đã nạp (nếu không thì
     ở cỡ đã cài, rồi cỡ khuyên dùng, rồi cỡ nhỏ nhất).
   - Danh mục không có nút nào: model được tải về và gỡ trên thẻ của endpoint trong **🔑 Key**
     (bước 5).
   - Nhãn bị mờ là chế độ máy này không chạy được model đó: trỏ vào ⓘ của nó để xem lý do (quá chậm,
     không đủ bộ nhớ…). Model mờ ở mọi chế độ thì không chạy được trên máy này.

   ![Model: danh mục, các cỡ của một model, nhãn chế độ và trạng thái của nó](images/o03-models.vi.png)

3. **Sao chép địa chỉ và key.** Dòng [omnia-infer](../glossary/README.vi.md#omnia-infer) phía trên danh sách ghi **Đang chạy**, kèm
   **Địa chỉ** và **[API key](../glossary/README.vi.md#api-key)** (bấm **Hiện** để xem key). Mỗi mục có nút **Sao chép**.
   - Dòng ghi **Thêm nó làm endpoint trong 🔑 Key để dùng**: không có gì được thêm sẵn cho bạn.

   ![omnia-infer (chạy trên máy) đang chạy: Địa chỉ, API key, dòng nhắc về 🔑 Key và các nút của nó](images/o02-running.vi.png)

4. **Thêm nó trong 🔑 Key.** Gõ một tên dưới các thẻ, ví dụ `omnia-infer (local)`, rồi bấm
   **Thêm endpoint**. Trên thẻ của nó, dán **Địa chỉ** vào **Base URL** và **API key** vào
   **API key**, rồi bấm **Lưu**.
   - Thẻ khi đó ghi **Đây là omnia-infer trên máy tính này**.
   - Thêm endpoint thì như nhau với mọi server: xem [Model tự host](../local-server/README.md).
5. **Tải các model về.** Trên thẻ đó, mỗi dòng model (**Model văn bản**, **Model ảnh**,
   **Model giọng nói**, **Model âm thanh**, **Model nhúng câu (sentence embedding)**, **Model đọc chữ trong
   ảnh**, **Model nhận biết giọng nói**) là một danh sách model, có **CPU | GPU** bên cạnh. Mở một danh sách: trong đó có mọi model endpoint chạy
   được ở chế độ đó, các cỡ của một model nằm chung dưới tên họ của nó, nhỏ trước. Mỗi model có
   MỘT nút.
   - Model đã cài ghi **Đã cài · 2.5 GB** (và **Đã nạp** khi nó đang ở trong bộ nhớ), kèm
     **🗑 Gỡ**. Chọn nó, rồi **Lưu**: dòng đó dùng model này.
   - Model chưa cài ghi **⬇ Tải về · 1.6 GB**, kèm **⬇ Tải về**. Dung lượng đó là toàn bộ: runtime
     (khi chế độ này chưa có) và trọng số; **ⓘ** bên cạnh cho biết từng phần, ví dụ **Runtime
     faster_whisper 120 MB + trọng số 1.5 GB**, hoặc **Runtime faster_whisper đã cài · trọng số
     1.5 GB**.
   - Bấm **⬇ Tải về**: một thanh dưới dòng đó chạy trong lúc runtime được dựng rồi trọng số được tải
     về, kèm **Hủy**. Khi cài xong, dòng đó dùng nó. Với omnia-infer trên máy khác, Omnia hỏi bạn
     trước khi phải cài runtime ở đó, nêu server, chế độ và dung lượng.
   - Danh sách **Model giọng nói** còn có **wav2vec2 sound recogniser** (ghi **Model nghe âm · cho
     phần Kiểm tra phát âm**). Nó nghe âm, không nghe từ: tải về hoặc gỡ nó ở đây, nhưng nó không
     bao giờ là model giọng nói của dòng. Khi đã cài, chế độ **Âm** của phần Kiểm tra phát âm liệt
     kê nó.
   - Model văn bản ghi tốc độ trả lời trên server đó: **khoảng 31 token/giây trên máy này**, hoặc
     **đã đo 31 token/giây trên máy này** khi server đã tự đo. Model quá chậm ở đó ghi **quá chậm
     trên máy này** kèm tốc độ.
   - Khi một model đang tải, chỉ dòng của nó phải đợi; các dòng khác vẫn dùng được, và **Hủy**
     trả lại dòng đó ngay.
   - Bấm chế độ kia thì dòng giữ model của nó nếu model đã cài ở đó; nếu không, dòng hiện một model
     đã cài ở chế độ đó, ưu tiên cùng họ.
   - Dòng phía trên dòng GPU ghi các model **Đã cài** (kèm chế độ của từng model) và model nào
     **đã nạp**. Model đã cài được nạp khi có yêu cầu đầu tiên cần nó, và dừng sau một thời gian
     không dùng.
6. **Dùng nó.** Ở **Văn bản** (hoặc **Giọng nói**, **Âm thanh**), chọn endpoint của bạn
   làm **Nhà cung cấp**, rồi model của nó, và **Lưu**. Hoặc chọn nó cho một tính năng ở dòng
   **Model** của tính năng đó. Mọi ô chọn model chỉ liệt kê các model đã cài trên endpoint.
7. **Chạy thử.** Bấm **Chạy thử**. Câu trả lời đầu tiên sau một lúc không dùng sẽ lâu hơn: model
   được nạp trước.

### Đọc chữ trong ảnh

Một model có thể đọc chữ trong ảnh chụp, ảnh màn hình hoặc trang scan. [Smart Notes](../smart-notes/README.vi.md#đọc-chữ-trong-ảnh)
dùng nó để điền chữ trên ảnh vào một field.

1. **Tải về.** Trên thẻ trong **🔑 Key**, mở **Model đọc chữ trong ảnh** và bấm **⬇ Tải về** ở
   **PP-OCRv6**.
2. **Chạy thử.** Bên dưới dòng đó, chọn ngôn ngữ của chữ, bấm **Thử với một ảnh…** rồi chọn một ảnh
   PNG, JPEG hoặc một tệp PDF (trang đầu được đọc). Chữ đọc được hiện bên dưới.

| omnia-infer chạy trên | Cái gì đọc | Ngôn ngữ |
|---|---|---|
| Máy Mac | Phần nhận dạng chữ có sẵn của macOS. Bạn vẫn cài model một lần; tệp của nó để dự phòng | Tiếng Anh, tiếng Việt |
| Windows hoặc Linux | Chính model đó, trên CPU | Tiếng Anh |

### Phân biệt lời nói với tiếng ồn

**Silero VAD** (2 MB, chạy trên CPU) phân biệt lời nói với mọi âm thanh khác. Voice Answer nghe bằng nó
khi **Cách xử lý tiếng ồn** đặt ở **AI**.

1. **Tải về.** Trên thẻ trong **🔑 Key**, mở **Model nhận biết giọng nói**, bấm **⬇ Tải về** ở
   **Silero VAD**, chọn nó rồi **Lưu**. Cần omnia-infer 1.7 trở lên.
2. **Bật** trong Voice Answer: xem
   [Phân biệt lời nói với tiếng ồn bằng AI](../voice-answer/README.vi.md#phân-biệt-lời-nói-với-tiếng-ồn-bằng-ai).

### Chạy một model trên GPU

1. **Bấm GPU** trên dòng của model trong thẻ ở **🔑 Key**. **GPU** bị tắt thì cho biết vì sao máy này
   không chạy được (trỏ vào nó).
2. **Tải model về ở đó** nếu nó ghi **⬇ Tải về** (lần đầu, dung lượng đã gồm runtime GPU; với GPU
   NVIDIA còn có thư viện GPU, một lần), rồi chọn nó và **Lưu**.
   - Các dòng khác giữ chế độ của chúng: văn bản trên GPU và giọng nói trên CPU chạy song song.
   - Một model có thể được cài cho cả hai chế độ: tính năng chọn nó trên CPU và tính năng khác
     chọn nó trên GPU đều có bản của mình.
   - Trên dòng **GPU**, **■ Dừng GPU ngay** chỉ dùng được khi có model đang được nạp trên GPU, và dòng
     ghi đó là model nào (**Đang trên GPU: …**); nếu không, nút bị làm mờ và dòng ghi **GPU rảnh —
     không có gì được nạp**. Nút chỉ dừng các model trên GPU. **Tự dừng sau** đổi được bất cứ lúc nào
     với key tải về và gỡ được model, hoặc trên omnia-infer của chính máy này.

### Giải phóng dung lượng

Trong **🔑 Key**, bấm **CPU** hoặc **GPU** trên dòng của model, mở danh sách, rồi bấm **🗑 Gỡ** ở bên
phải model đã cài (không phải tên model). Nó chỉ gỡ model khỏi chế độ đó, và câu hỏi cho biết phần
được giải phóng:

- **Giải phóng 2.6 GB: model 2.5 GB + runtime của nó 120 MB (không model nào khác đã cài dùng nó).**
- **Giải phóng 2.5 GB. Runtime GPU vẫn giữ: Whisper base · GPU vẫn dùng nó.** Runtime được dùng
  chung bởi mọi model chạy trên nó.
- **Tệp của nó vẫn giữ: CPU vẫn dùng chúng. Không giải phóng gì trên ổ đĩa.** Model vẫn được cài
  cho chế độ kia; gỡ nó ở đó thì tệp cũng được giải phóng.

Khi model rời chế độ cuối cùng, câu hỏi còn liệt kê mọi chỗ đang dùng nó, kèm chỗ đó sẽ chuyển về
đâu (**Mặc định của Omnia**, hoặc **(chưa đặt)**). Đồng ý thì nó được gỡ; các chỗ đó chuyển về như
đã nói, và thẻ báo lại. Chế độ mà cả tệp lẫn runtime vẫn được nơi khác dùng thì không gỡ riêng
được: thẻ nêu các model đang dùng chúng.

## Lưu ý

- **Một lần Tải về là đủ.** Model được [cài](../glossary/README.vi.md#đã-cài-model) cho một chế độ khi có runtime (thứ nó cần để chạy,
  [chuẩn bị](../glossary/README.vi.md#chuẩn-bị) một lần và dùng chung) và [trọng số](../glossary/README.vi.md#trọng-số) của nó: **⬇ Tải về** dựng phần nào còn thiếu.
  **Model trên máy** chỉ hiện kết quả.
- **Model được cài theo từng chế độ.** Tải về cho GPU không cài nó cho CPU, và gỡ khỏi một chế độ
  vẫn giữ chế độ kia.
- **Lần dùng đầu sẽ chậm.** Model đã cài được nạp khi có yêu cầu đầu tiên cần nó, và dừng sau một
  thời gian không dùng: yêu cầu kế tiếp phải đợi trong lúc nó được nạp lại.
- **Mỗi thẻ một key; server quyết định key đó được làm gì.** Thẻ ghi điều đó dưới các dòng:
  **Key này tải về và gỡ được model**, hoặc **Key này chỉ dùng được các model đã cài**. Key thứ hai
  liệt kê các model đã cài trên đó, không có **⬇ Tải về** và không có **🗑 Gỡ**: người quản trị của
  nó cài và gỡ model.
- **Nó chạy cùng Anki.** Nó tự khởi động ở chế độ nền khi Anki mở và dừng khi Anki đóng. **Dừng** giữ
  nó dừng cho tới khi bạn bấm **Khởi động lại** (hoặc **Chạy omnia-infer** trong danh mục).
- **Chỉ máy này kết nối được tới nó,** và mỗi yêu cầu cần key của nó.
- **Chương trình khác cũng dùng được** với **Địa chỉ** và **[API key](../glossary/README.vi.md#api-key)** đang hiện.
- **Key mới thay key cũ.** Các [endpoint](../glossary/README.vi.md#endpoint) của bạn trong **🔑 Key** đang dùng key cũ được đổi sang key
  mới; chương trình khác thì cần dán lại key mới.
- **Trọng số model đã tải được giữ trong thư mục `user_files/models` của add-on,** nên các bản cập
  nhật Omnia và **Cập nhật** đều giữ nguyên chúng.
- **Gỡ cài đặt là xóa nó,** cùng runtime. Trọng số đã tải vẫn còn trong `user_files/models`: xóa thư
  mục đó để lấy lại dung lượng. Key của nó được giữ cho lần cài sau, và endpoint của bạn vẫn ở
  **🔑 Key**. Khi cài lại, endpoint dùng key đó tự được trỏ tới **Địa chỉ** mới.
- **Nâng cấp từ bản trước?** Các model bạn đã chọn trước đây đều đã được cài: chúng ghi **Đã cài**,
  và không phải tải lại.
- **omnia-infer trên máy khác** là một endpoint bạn tự thêm. Với key tải về và gỡ được model, thẻ của
  nó cũng tải được model về đó (kể cả runtime, sau khi bạn xác nhận); nếu không, người quản trị máy
  đó cài model ở phía họ. Xem [Model tự host](../local-server/README.md).
- **Tốc độ là của chính server đó,** cho máy của nó: cùng một model có thể nhanh trên server này và
  chậm trên server khác. Nó ghi **đã đo** khi server đã tự chạy thử một model loại đó.
- **Trên Mac, Qwen3 4B chạy GPU có thể chuyển sang một engine nhanh hơn** sau khi **Cập nhật**: nó
  trả lời nhiều câu cùng lúc, nhưng câu trả lời đầu tiên sau mỗi lần khởi động mất khoảng 25 giây
  thay vì 5, và dòng của nó lại có **⬇ Tải về** cho GPU (khoảng 520 MB, thêm 2,3 GB cho model).
  Tải về một lần là dùng tiếp được model trên GPU.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Việc cài dừng giữa chừng với một lỗi | Dòng của nó nêu bước và lý do. Kiểm tra có mạng và còn khoảng 1 GB trống, rồi **Cài** lại. |
| Dòng ghi **Lỗi** | **Xem log** cho biết lý do. Trên Windows, phần mềm diệt virus có thể chặn nó: cho phép nó, rồi **Khởi động lại**. |
| **Model** ghi "Hãy chạy [omnia-infer](../glossary/README.vi.md#omnia-infer) để xem máy tính này chạy được gì" | Bấm **Chạy omnia-infer**. Danh mục đang hiện là danh mục lần trước, bị làm mờ. |
| **Model** ghi "omnia-infer không đọc được máy tính này" | Bấm **Thử lại**; **Xem log** cho biết lý do. Chỉ có nhãn CPU cho tới khi đọc được. |
| Tải về bị lỗi | Dòng dưới dòng model nêu lý do (ổ đầy thì ghi cần bao nhiêu). Giải phóng dung lượng, rồi bấm **⬇ Tải về** lại. |
| Dòng ghi **Đang hủy…** | Bạn đã bấm Hủy: có thể mất nửa phút. |
| Dòng ghi "omnia-infer này cũ hơn bản Omnia cần: hãy bấm Cập nhật" | Bấm **Cập nhật**. Các model đã tải vẫn được giữ. |
| Danh sách trên thẻ trống, hoặc thiếu một model | Key này chỉ được dùng server: nhờ người quản trị cài nó. Model không có bản cho chế độ đó thì chỉ hiện ở chế độ kia (Moonshine chỉ chạy trên CPU). |
| **⬇ Tải về** hỏi "Tải … về …?" | Server đó chưa có runtime của model. **OK** cài nó ở đó, rồi tải model về; **Hủy** thì không gửi gì. |
| Một model không ghi tốc độ | Server cũ hơn, hoặc không biết GPU của nó: nó sẽ ghi khi đã tự đo. |
| "Runtime của … chưa có trên máy tính này" | Bấm **⬇ Tải về** của nó lần nữa: nó dựng runtime trước. |
| **🗑 Gỡ** báo không gỡ riêng được | Cả tệp lẫn runtime của nó vẫn được các model nó nêu dùng: gỡ nó khỏi chế độ kia trước, hoặc giữ nó. |
| Tính năng báo chưa thiết lập model văn bản (hay giọng nói) | Thêm nó trong **🔑 Key** nếu chưa thêm, rồi tải một model về ở dòng model trên thẻ của nó, chọn nó và **Lưu**. |
| "Endpoint này chưa cài …" | Model đó đã bị gỡ, hoặc chưa từng được cài: cài nó trên thẻ của endpoint, hoặc chọn model khác. |
| "Server này không đọc được ngôn ngữ này trong ảnh" | Chỉ omnia-infer trên máy Mac đọc được tiếng Việt: chọn **Tiếng Anh**, hoặc dùng một omnia-infer trên máy Mac. |
| "Server này không đọc được chữ trong ảnh" | Server cũ hơn 1.6: bấm **Cập nhật** ở **Model trên máy**, hoặc nhờ người quản trị server đó. |
| Chữ đọc từ ảnh bị sai | Dùng ảnh rõ và thẳng hơn (scan ở 300 dpi); trang nhiều cột thì cắt lấy một cột. |
| "Model vẫn đang nạp" | Lần dùng đầu sau một lúc không dùng: nó vẫn đang được nạp. Hãy thử lại sau giây lát. |
| Thẻ báo omnia-infer chưa chạy | Bấm **Thử lại**. Nếu bạn đã bấm **Dừng**, bấm **Khởi động lại** trước. |
| Tải về lỗi hoặc dừng | Dòng dưới dòng của nó nêu lý do. Chưa có gì thay đổi: bấm **⬇ Tải về** lại. |
| Dòng **GPU** bị làm mờ | Không model nào của thẻ chạy trên GPU: không có gì để dừng. |
| Một chương trình khác hỏng sau khi bấm **Key mới** | Đưa cho nó key mới. |

## Ở đâu

- *Cài đặt: AI* → **[Model trên máy](../glossary/README.vi.md#model-trên-máy)** → **omnia-infer (chạy trên máy)**: **Cài**, **Địa chỉ** và
  **[API key](../glossary/README.vi.md#api-key)** kèm **Sao chép**, **Khởi động lại**, **Dừng**, **Key mới**, **Xem log**, **Gỡ cài đặt**.
- *Cài đặt: AI* → **Model trên máy** → **Model**: danh mục (chỉ để xem), các tab loại và các cỡ trên
  mỗi thẻ.
- *Cài đặt: AI* → **🔑 Key** → [endpoint](../glossary/README.vi.md#endpoint) bạn thêm cho nó → các dòng model, mỗi dòng có **CPU | GPU**:
  **⬇ Tải về** một model, **🗑 Gỡ** một model đã cài, chọn một model rồi **Lưu**.
