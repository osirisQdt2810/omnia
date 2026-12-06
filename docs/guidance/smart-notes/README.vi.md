# Smart Notes

Làm thẻ tốt tốn thời gian hơn học thẻ. Với Smart Notes, bạn gõ từ vựng, và Omnia viết phần còn lại
của note: chữ, ảnh và âm thanh.

![Trang Smart Notes: các model mà field dùng, một câu cho biết điền gì, rồi mỗi field một dòng có prompt, nhà cung cấp và giọng](images/window.png)

## Tác dụng

- **Điền cả note từ một field.** Smart Notes điền các field của một note (chữ, ảnh và âm thanh) từ
  một field gốc, thường là từ vựng: định nghĩa, phát âm, câu ví dụ, bản dịch, một câu cloze, âm thanh
  của từng phần, và một hình minh họa.
- **Bạn mô tả mỗi field một lần.** Cho từng note type, bạn cho biết mỗi field được tạo ra thế nào. Sau
  đó Omnia điền note mới ngay khi bạn thêm, hoặc điền cả một deck một lượt.
- **Các field dựa vào nhau.** Câu ví dụ cần từ vựng, cloze cần câu ví dụ, âm thanh đọc câu ví dụ:
  Omnia tự tính thứ tự và tạo mỗi field từ những field nó cần.

Nên biết:

- **Có field không tốn gì.** Cloze được làm từ chính câu ví dụ của bạn mà không cần hỏi AI, và các
  giọng miễn phí (`edge_tts`, `google_translate`) không cần key.
- **Giọng tự nhiên ngay trên máy tính của bạn.** Kokoro (tiếng Anh, giọng Mỹ và Anh), Piper và VietTTS
  (tiếng Việt) chạy không cần mạng sau khi được cài từ **AI → Cài đặt**.
- **Chỗ bạn sửa được giữ an toàn.** Một field bạn tự viết không bị ghi đè trừ khi bạn yêu cầu.

## Ở đâu

| Để… | Vào |
|---|---|
| Thiết lập | *Tools → Omnia* → **Smart Notes** ở thanh bên: trang của nó, bên dưới công tắc |
| Chọn nhà cung cấp, nhập key, xem mức dùng, thử một prompt | [Cài đặt: AI](../ai-settings/README.md): *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên (**Cài đặt: AI**), hoặc từ trang Smart Notes → **⚙ Tùy chọn** → **Cài đặt ↗** |
| Đổi cách tạo nội dung | Trang Smart Notes → **⚙ Tùy chọn** → **Chung** |
| Điền một note | Trong trình soạn thảo Add hoặc Browse: nút **✨**, hoặc `Ctrl+Shift+G` |
| Điền một field | Chuột phải trong field → **✨ Omnia · Tạo field này** |
| Điền nhiều note | Browser → chọn các note → chuột phải → **✨ Omnia · Tạo field thông minh**. Lệnh này cũng có trên một deck hoặc note type ở thanh bên của Browser |
| Xem thứ tự các field được tạo | Chế độ xem **Phụ thuộc** của trang → **▶ Xem thứ tự tạo** |

Trang hiện mỗi lần một note type:

- trên cùng là **model mà các field này dùng** cho chữ, giọng nói và hình ảnh: lựa chọn riêng của
  Smart Notes, hoặc mặc định của Omnia. **Đổi** mở mục **Model** của Smart Notes ngay bên dưới, nơi
  bạn chọn model văn bản và hình ảnh của nó (**Mặc định của Omnia**, hoặc một engine hay endpoint
  cùng model của nó; được lưu ngay khi bạn chọn). Với giọng nói đó là **Giọng tự nhận diện** của
  bạn (**Cài đặt → Âm thanh**), vì giọng để ở **Tự nhận diện** sẽ đọc bằng giọng gán cho ngôn ngữ
  của note; *(chưa đặt)* nghĩa là chưa gán giọng nào. **Giọng trong Cài đặt** mở Cài đặt: AI ở đúng
  tab đó, ngay trong cửa sổ này;
- tiếp theo là một câu cho biết điền gì: *Điền các note [note type] từ field [field gốc] của chúng,
  trong [deck]*, mỗi chỗ trong ngoặc là một ô để chọn;
- tiếp theo là bảng **Field** (hoặc chế độ xem **Phụ thuộc**);
- dọc phía dưới là **+ Tạo field**, **✨ Auto-prompt**, **✦ Improve mọi prompt**, **⚙ Tùy chọn**,
  **⤓ Xuất** và **⤒ Nhập**.

Bảng, các deck và tùy chọn của nó được lưu cùng nhau: khi có gì đó chờ lưu, *Có thay đổi chưa lưu*
hiện bên cạnh **Lưu**. Nhấn **Lưu** (`Ctrl+S`, `⌘S` trên macOS) để giữ lại.

## Cách dùng

### Thiết lập

1. **Một nhà cung cấp.** Trong [Cài đặt: AI](../ai-settings/README.md), nhập key ở **🔑 Key**, chọn
   một mặc định cho từng loại ở các thẻ **Văn bản**, **Hình ảnh** và **Âm thanh**, và kiểm tra từng
   cái bằng **Chạy thử**:
   - *Chữ và ảnh:* một nhà cung cấp trực tuyến với API key của nó, hoặc máy chủ của riêng bạn (xem
     [Model tự host](../local-server/README.md)).
   - *Âm thanh:* `google_translate` và `edge_tts` không cần key. `google_cloud` (các giọng Neural2 và
     WaveNet) cần một project Google Cloud **đã bật thanh toán**. `kokoro` cho giọng tiếng Anh tự
     nhiên ngay trên máy tính của bạn (xem [Giọng Kokoro](../kokoro/README.md)).
   - *Model riêng:* để Smart Notes dùng model văn bản hoặc hình ảnh khác với phần còn lại của Omnia,
     nhấn **Đổi** ở đầu trang của nó rồi đặt ở mục **Model**.
2. **Một note type.** Trong *Tools → Omnia*, mở **Smart Notes** ở thanh bên rồi bật nó.
   Trong câu ở đầu trang của nó, chọn note type và field gốc của nó, ví dụ `Word`. Nút deck (*Mọi deck*)
   giới hạn việc tạo trong một số deck; khi không chọn deck nào, mọi deck đều được tính.
3. **Mỗi field một dòng.** Trong bảng Field, với mỗi field bạn muốn được điền, đặt một **Kiểu** (chữ,
   ảnh hoặc âm thanh) và một prompt, rồi đánh dấu **Tạo**. Không biết viết gì? **✨ Auto-prompt** soạn
   sẵn prompt giúp bạn. Ví dụ:

   | Field | Kiểu | Prompt | Nhà cung cấp |
   |---|---|---|---|
   | Definition | text | `Write a one-sentence definition of {{Word}}.` | nhà cung cấp của bạn |
   | Example | text | `One natural example sentence using {{Word}}.` | nhà cung cấp của bạn |
   | Picture | image | `A simple flat illustration of {{Word}}.` | nhà cung cấp của bạn |
   | Example audio | sound | đọc field Example | `edge_tts` |

   - `{{Word}}` được thay bằng field đó của note. Một dòng không có prompt sẽ gửi chính field gốc.
   - **Tools** có thể điền một field mà không cần AI: một cloze làm từ field khác, hoặc một công cụ
     của riêng bạn từ **⚙ Tùy chọn → Tools**. Mặc định chỉ dùng AI.
     Khi không công cụ nào của một dòng đọc prompt, ô Prompt của dòng đó bị làm mờ: nội dung vẫn
     được giữ, nhưng không có gì dùng đến nó.
   - Ở dòng văn bản hoặc hình ảnh, **Nhà cung cấp** và **Model** để ở *(kế thừa)* thì dùng model
     riêng của Smart Notes (**Đổi** ở trên cùng), hoặc mặc định của Omnia khi chưa có.
   - **Xem trước** thử prompt của một dòng trên một note ngẫu nhiên.
4. **Lưu.**

### Tạo nội dung

- **Một note:** thêm một note chỉ điền `Word` rồi nhấn **✨** (hoặc `Ctrl+Shift+G`). Các field chữ
  được điền, ảnh tới dưới dạng một hình (tên file bắt đầu bằng `omnia-`), và field âm thanh nhận câu
  ví dụ được đọc to.

  ![Nút ✨ trong cửa sổ Add của Anki](images/editor-button.png)

- **Nhiều note:** chọn chúng trong Browser rồi chạy **✨ Omnia · Tạo field thông minh**. Khi xong, một
  bản tóm tắt đếm số field đã được tạo, bị bỏ qua, bị chặn và bị lỗi.
- **Một field:** chuột phải vào nó → **✨ Omnia · Tạo field này**.
- Bảng mức dùng trong **AI → Cài đặt** (ở các thẻ **Văn bản**, **Hình ảnh** và **Âm thanh**) tính mỗi
  lượt gọi cho đúng nhà cung cấp đã thực hiện nó.
- Khi bạn gửi một từ từ clipper, một thông báo nhỏ cho biết việc tạo đã bắt đầu. Bản tóm tắt ở cuối
  được giữ lâu hơn khi có gì đó bị lỗi hoặc bị chặn.

### Ví dụ

Với nhiều field hơn bảng ở bước 3 một chút, bạn thêm một note chỉ có `resilient` rồi nhấn ✨.
Vài giây sau note có:

| Field | Được điền |
|---|---|
| Phát âm | `/rɪˈzɪliənt/` |
| Định nghĩa | *able to recover quickly from difficult situations* |
| Câu ví dụ | *Children are often more resilient than adults think* |
| Cloze | *Children are often more r_______ than adults think* |
| Bản dịch, âm thanh, hình | bản dịch, âm thanh của từ và của câu ví dụ, và một hình nhỏ |

## Khi một field phải chờ

- Một field chỉ chờ những field mà công cụ của nó thực sự đọc. Một prompt dùng `{{Definition}}` sẽ
  chờ tới khi Definition có nội dung; một dòng không có prompt thì chờ field gốc.
- Một field đang chờ được báo là **bị chặn**, thông báo nêu tên field còn thiếu, và không có lượt gọi
  nào được gửi cho nó, nên nó không tốn gì.

**Xem các field dựa vào nhau thế nào.** Chế độ xem **Phụ thuộc** vẽ mỗi field thành một nút, và một
mũi tên cho biết field nào được tạo trước: từ vựng dẫn tới định nghĩa, câu ví dụ dẫn tới âm thanh,
cloze và bản dịch của nó.

![Chế độ xem Phụ thuộc: mỗi field là một nút, mũi tên cho biết field được tạo từ những field nào](images/dependencies.png)

- **Vẽ một mũi tên:** kéo từ viền của một field sang field khác.
- Mũi tên đặt **thứ tự** các field được tạo; nó chỉ khiến một field phải chờ nếu công cụ của field đó
  đọc field kia.
- **▶ Xem thứ tự tạo** chạy hoạt ảnh thứ tự các field sẽ được điền, và chỉ đánh dấu một field bị chặn
  khi một đầu vào nó đọc bị thiếu.

## Một lần tạo lại được phép thay những gì

Một field đã có nội dung được để nguyên trừ khi bạn yêu cầu tạo lại nó:

- đánh dấu **Ghi đè** ở dòng của nó (cho field đó, mọi lần), hoặc
- bật **Tạo lại khi chạy hàng loạt** (cho mọi field, trong một đợt chạy hàng loạt).

Khi đó **Khi ghi đè, thay thế** quyết định công sức của ai được phép bị bỏ đi:

| Lựa chọn | Giữ lại gì |
|---|---|
| *Mọi thứ* | không gì cả: mọi field đã có nội dung đều được tạo lại |
| *Chỉ thứ Omnia đã tạo (và bạn chưa sửa)* | mọi thứ bạn tự gõ hoặc tự sửa |
| *Chỉ thứ Omnia KHÔNG tạo* | âm thanh và ảnh Omnia đã làm, để bạn không phải trả tiền hai lần |

- Omnia nhận ra sản phẩm của chính nó vì nó gắn một dấu vân tay vô hình vào mọi đoạn chữ nó viết và
  đặt tên file media của nó là `omnia-…`.
- Một field Omnia đã viết rồi bạn sửa lại được tính là của bạn.
- Các field được điền trước khi có tùy chọn này không mang dấu, nên được tính là không phải của Omnia.
- Khi một field ảnh hay âm thanh được tạo lại, file cũ chỉ được chuyển vào thùng rác media của Anki
  nếu Omnia đã làm ra nó. Ảnh bạn dán vào, hay âm thanh của add-on khác, không bao giờ bị xóa.

## Khi bạn sửa một field trong lúc ôn

Bật **Làm mới sau khi sửa lúc ôn** để các field được tạo của một note luôn theo kịp những chỗ bạn sửa:

1. Sửa một field khi một thẻ đang hiện (bằng Edit Field During Review, cửa sổ Edit hoặc Browser).
2. Trả lời thẻ như bình thường.
3. Ở chế độ nền, Omnia tạo lại mọi field được tạo từ thứ bạn đã sửa, và mọi field được tạo từ những
   field đó.

*Ví dụ:* sửa một lỗi chính tả trong *Example 1*, thì *Example 1 (vi)*, *Example 1 (audio)* và
*Example 1 (cloze)* được làm lại từ câu đã sửa.

- Field bạn đã sửa không bao giờ bị ghi đè, field bạn sửa trong lúc việc làm mới còn đang chạy cũng
  vậy.
- **Khi ghi đè, thay thế** vẫn quyết định nội dung của ai được phép bị thay, và field có **Tạo** chưa
  đánh dấu thì được để nguyên.
- Không gì xảy ra cho tới khi bạn trả lời. Rời màn hình ôn mà không trả lời thì chỗ sửa của bạn được
  giữ và không gì được làm lại.

## Tìm những note chưa được tạo trọn vẹn

| Tag | Nghĩa là |
|---|---|
| `omnia::gen::failed` | một field của note bị lỗi |
| `omnia::gen::blocked` | một field của note bị chặn |

- Một field mà công cụ của nó không tìm thấy gì để tạo (một cloze mà từ không có trong câu) không bị
  tính là lỗi và không thêm tag nào.
- Tạo hoặc tạo lại note sẽ gỡ tag khi không còn gì lỗi hay phải chờ.
- Chỉ tạo một vài field (ví dụ **Tạo field này**) có thể thêm tag nhưng chỉ gỡ tag khi mọi field
  trống khác đều nằm trong lượt chạy đó, vì Omnia không biết một field nó chưa thử có còn lỗi hay
  không.
- Trong lúc ôn, một lượt làm mới hay tạo trước mà không ghi gì cũng không đổi tag nào, nên thẻ đang
  hiện không bị vẽ lại chỉ vì một tag.

**Muốn xem kết quả ngay trên note**, đánh dấu **Ghi trạng thái tạo vào một field** rồi lưu:

- Omnia sẽ hỏi trước khi thêm một field tên `Omnia (gen status)` vào các note type Smart Notes của
  bạn.
- Sau đó, mỗi lượt chạy ghi một dòng như `failed: Image; blocked: Definition · 2026-12-02 16:40`
  hoặc `ok · 2026-12-02 16:40` vào đó; một lượt chỉ chạy một số field thì bắt đầu bằng `partial:`.
- Nếu bạn từ chối, tùy chọn vẫn bật và chỉ tag được ghi. Omnia hỏi lại mỗi khi bạn lưu cài đặt của
  một note type vẫn chưa có field đó, và đó cũng là cách một note type bạn thiết lập sau này nhận
  được field.
- Bỏ đánh dấu không bao giờ xóa field. Omnia không bao giờ tạo nội dung vào field này và không bao
  giờ dùng nó làm đầu vào.

## Giọng đọc

### Tốc độ của âm thanh được tạo

Trong ô **Giọng** của một dòng âm thanh, bộ chọn tốc độ làm giọng chậm lại (0.7× tới 0.9×) hoặc
nhanh lên (1.1× tới 1.5×). **Tốc độ: kế thừa** dùng tốc độ mặc định của add-on.

### Trộn nhiều giọng

Muốn nghe nhiều người đọc khác nhau trên các thẻ:

1. Chọn một nhà cung cấp ở ô **Nhà cung cấp** của một dòng âm thanh.
2. Chọn **Giọng ngẫu nhiên (<Ngôn ngữ>)** ở ô **Giọng** của nó. Mỗi note khi đó được đọc bằng một
   trong các giọng của nhà cung cấp đó cho ngôn ngữ ấy: rê chuột lên lựa chọn để xem là những giọng
   nào.

- Giọng đi theo từ vựng của note, nên một note giữ cùng một giọng mỗi lần được tạo lại, dù từ một
  đợt chạy hàng loạt, trình soạn thảo, lúc ôn hay từ clipper. Đổi từ vựng có thể đổi giọng.
- Hai field âm thanh ngẫu nhiên trên cùng một thẻ chọn độc lập với nhau, nên có thể khác nhau.
- Lựa chọn này chỉ có khi đã chọn một nhà cung cấp (không phải **(kế thừa)**) và chỉ cho những ngôn
  ngữ mà nhà cung cấp đó có ít nhất hai giọng.

## Lưu ý

> **⚠ Điều gì tốn tiền, và điều gì có thể bị thay**
>
> - Mỗi field được tạo mà phải tới AI là một lượt gọi tới nhà cung cấp của bạn. Sửa field gốc khi đang
>   bật **Làm mới sau khi sửa lúc ôn** sẽ làm lại gần như cả note; vì vậy tùy chọn này mặc định tắt.
> - Với **Khi ghi đè, thay thế** ở *Mọi thứ* (mặc định), một field được làm lại sẽ thay mọi thứ nó
>   đang có, kể cả chữ bạn tự gõ vào. Chọn *Chỉ thứ Omnia đã tạo* để giữ những gì bạn tự viết trong
>   các field được làm lại.
> - Thêm field `Omnia (gen status)` làm thay đổi note type, nên lần đồng bộ tiếp theo sẽ là đồng bộ
>   toàn bộ một chiều (Anki hỏi giữ bên nào).

## Cài đặt

**⚙ Tùy chọn → Chung** áp dụng cho mọi note type. Dấu **ⓘ** sau tên một tùy chọn cho xem giải thích đầy đủ: rê chuột lên, dùng Tab để tới, hoặc bấm vào nó.

| Tùy chọn | Khi bật |
|---|---|
| Tạo trước khi ôn | Khi một thẻ hiện ra, các field thông minh còn trống của nó được điền ở chế độ nền |
| Làm mới sau khi sửa lúc ôn | Khi bạn sửa một field trong lúc ôn, các field được tạo từ nó sẽ được tạo lại sau khi bạn trả lời (xem ở trên) |
| Tạo ở chế độ nền | Một đợt chạy hàng loạt không hiện cửa sổ tiến trình của Anki, nên bạn vẫn học tiếp được. Tiến trình hiện ở dòng của Smart Notes trong trang tổng quan của cài đặt Omnia, nơi bạn cũng có thể dừng nó |
| Tạo lại khi chạy hàng loạt | Một đợt chạy hàng loạt tạo lại cả những field đã có nội dung |
| Khi ghi đè, thay thế | Công sức của ai được phép bị thay khi tạo lại (xem ở trên) |
| Tạo lại từ clipper | Web Clipper và Desktop Clipper được phép tạo lại các field của một note |
| Cho phép nguồn trống | Một field vẫn được tạo kể cả khi mọi field mà prompt của nó dùng đều trống |
| Ghi trạng thái tạo vào một field | Kết quả gần nhất của mỗi note cũng được ghi vào một field tên `Omnia (gen status)` (xem ở trên) |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Nhấn ✨ mà không có gì xảy ra | Note type chưa được thiết lập trong Smart Notes, hoặc chưa dòng nào được đánh dấu **Tạo** |
| Mọi field của một đợt chạy hàng loạt đều lỗi | Do nhà cung cấp: kiểm tra bằng **Chạy thử** trong **AI → Cài đặt** |
| Một field bị chặn | Thông báo nêu tên field còn thiếu mà công cụ của nó đọc. Điền field đó, hoặc đổi công cụ |
| Lưu từ chối một prompt: "Có chỗ {{ }} bị hỏng" | Một `{{` chưa được đóng (`{{Word` hoặc `{{Word}`) hoặc không ghi tên field. Sửa lại dấu ngoặc. JSON viết sẵn trong prompt, với các object kết thúc bằng `}}`, thì không sao |
| Âm thanh lỗi với `403 … billing` | Các giọng `google_cloud` cần bật thanh toán; hãy bật, hoặc chuyển dòng đó sang `edge_tts` |
| Field ảnh lỗi nhưng chữ vẫn chạy | Nhà cung cấp không có model ảnh. Đặt **Model ảnh** trên thẻ của nó trong **Cài đặt → 🔑 Key** |
| Một lần tạo lại vẫn giữ giá trị cũ | Cả **Ghi đè** lẫn **Tạo lại khi chạy hàng loạt** đều chưa bật, hoặc **Khi ghi đè, thay thế** đang bảo vệ field đó |
| Mọi note đều dùng cùng một giọng với **Giọng ngẫu nhiên** | Field từ vựng của các note đang trống: giọng đi theo từ vựng, nên từ trống luôn nhận cùng một giọng |
| Một dòng **Giọng ngẫu nhiên** lại đọc bằng giọng **Tự nhận diện** | Nhà cung cấp của dòng đó không còn giọng cho ngôn ngữ ấy, nên nó quay về cài đặt **Giọng tự nhận diện** của bạn cho ngôn ngữ đó |
| Một field bạn sửa lúc ôn không cập nhật các field được tạo từ nó | **Làm mới sau khi sửa lúc ôn** đang tắt, thẻ chưa được trả lời, field phụ thuộc chưa đánh dấu **Tạo**, hoặc **Khi ghi đè, thay thế** đang bảo vệ nó |
| "Omnia: không làm mới được … field sau khi bạn sửa" | Nhà cung cấp bị lỗi với những field đó. Log nêu tên chúng; hãy tự tạo lại khi nhà cung cấp chạy bình thường |
| Undo ngay sau khi trả lời lại khôi phục các field phụ thuộc cũ, không phải thẻ | Việc làm mới sau khi sửa lúc ôn là một bước hoàn tác riêng ("Update Note"), được ghi sau "Answer Card". Lần undo đầu hoàn tác việc làm mới; undo thêm lần nữa để rút lại câu trả lời |
| Một field bạn tự viết bị thay sau khi sửa lúc ôn | **Khi ghi đè, thay thế** đang đặt là *Mọi thứ*. Đặt thành *Chỉ thứ Omnia đã tạo* để bảo vệ những gì bạn tự viết |
| Bạn cần tìm những note chưa được tạo trọn vẹn | Trong Browser, tìm `tag:omnia::gen::*` (hoặc `tag:omnia::gen::failed`, `tag:omnia::gen::blocked`). Tạo lại một note sẽ gỡ tag khi nó được tạo trọn vẹn |
| **Ghi trạng thái tạo vào một field** đang bật mà không có gì được ghi | Note type không có field `Omnia (gen status)`: bạn đã từ chối khi được hỏi. Lưu lại cài đặt của note type đó để được hỏi lần nữa |
| Một note vẫn giữ tag `omnia::gen::failed` sau khi bạn tạo lại một field | Một field khác của note vẫn trống và không nằm trong lượt chạy đó. Tạo lại cả note, hoặc tạo lại cả field đó |
| Thông báo quá ngắn để biết lỗi gì | Anki → *Tools → Add-ons* → Omnia → **View Files** → `user_files/omnia.log` có đầy đủ chi tiết |
