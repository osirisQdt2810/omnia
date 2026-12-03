# Smart Notes

Smart Notes điền các field của một note (chữ, ảnh và âm thanh) từ một field gốc, thường là từ vựng.
Bạn mô tả một lần, cho từng note type, mỗi field được tạo ra thế nào; sau đó Omnia điền note mới ngay
khi bạn thêm, hoặc điền cả một deck một lượt.

## Mọi thứ nằm ở đâu

| Để… | Vào |
|---|---|
| Thiết lập | *Tools → Omnia* → **Smart Notes** → *Thiết lập…* (cửa sổ "Smart Notes ✨") |
| Chọn nhà cung cấp, nhập key, xem mức dùng, thử một prompt | [Cài đặt AI](../ai-settings/README.md): *Tools → Omnia* → **AI** → **Cài đặt AI**, hoặc từ cửa sổ đó → **⚙ Tùy chọn** → **Cài đặt AI ↗** |
| Đổi cách tạo nội dung | Cửa sổ đó → **⚙ Tùy chọn** → **Chung** |
| Điền một note | Trong trình soạn thảo Add hoặc Browse: nút **✨**, hoặc `Ctrl+Shift+G` |
| Điền một field | Chuột phải trong field → **✨ Omnia · Tạo field này** |
| Điền nhiều note | Browser → chọn các note → chuột phải → **✨ Omnia · Tạo field thông minh**. Lệnh này cũng có trên một deck hoặc note type ở thanh bên của Browser |
| Xem thứ tự các field được tạo | Chế độ xem **Phụ thuộc** của cửa sổ → **▶ Xem thứ tự tạo** |

Cửa sổ hiện mỗi lần một note type: phía trên là **Note type**, **Field gốc** và **Deck** của nó, tiếp
theo là bảng **Field** (hoặc chế độ xem **Phụ thuộc**), và dọc phía dưới là **+ Tạo field**,
**✨ Auto-prompt**, **✦ Improve mọi prompt**, **⚙ Tùy chọn**, **⤓ Xuất** và **⤒ Nhập**. Nhấn **Lưu**
để giữ các thay đổi.

## Thiết lập

1. **Một nhà cung cấp.** Trong [Cài đặt AI](../ai-settings/README.md), nhập key ở **🔑 Key**, chọn
   một mặc định cho từng loại ở các thẻ **Văn bản**, **Hình ảnh** và **Âm thanh**, và kiểm tra từng
   cái bằng **Chạy thử**:
   - *Chữ và ảnh:* một nhà cung cấp trực tuyến với API key của nó, hoặc máy chủ của riêng bạn (xem
     [Model tự host](../local-server/README.md)).
   - *Âm thanh:* `google_translate` và `edge_tts` không cần key. `google_cloud` (các giọng Neural2 và
     WaveNet) cần một project Google Cloud **đã bật thanh toán**. `kokoro` cho giọng tiếng Anh tự
     nhiên ngay trên máy tính của bạn (xem [Giọng Kokoro](../kokoro/README.md)).
2. **Một note type.** Chọn note type và field gốc của nó, ví dụ `Word`. **Deck** giới hạn việc tạo
   trong một số deck; khi không chọn deck nào, mọi deck đều được tính.
3. **Mỗi field một dòng.** Trong bảng Field, với mỗi field bạn muốn được điền, đặt một **Kiểu** (chữ,
   ảnh hoặc âm thanh) và một prompt, rồi đánh dấu **Tạo**. **✨ Auto-prompt** soạn sẵn prompt giúp bạn.
   Ví dụ:

   | Field | Kiểu | Prompt | Nhà cung cấp |
   |---|---|---|---|
   | Definition | text | `Write a one-sentence definition of {{Word}}.` | nhà cung cấp của bạn |
   | Example | text | `One natural example sentence using {{Word}}.` | nhà cung cấp của bạn |
   | Picture | image | `A simple flat illustration of {{Word}}.` | nhà cung cấp của bạn |
   | Example audio | sound | đọc field Example | `edge_tts` |

   **Tools** có thể điền một field mà không cần AI: một cloze làm từ field khác, hoặc một công cụ của
   riêng bạn từ **⚙ Tùy chọn → Tools**. Mặc định chỉ dùng AI.

   `{{Word}}` được thay bằng field đó của note. Một dòng không có prompt sẽ gửi chính field gốc.
   **Nhà cung cấp** và **Model** để ở *(kế thừa)* thì dùng mặc định từ **Cài đặt AI**. **Xem trước**
   thử prompt của một dòng trên một note ngẫu nhiên.

## Cách dùng

- **Một note:** thêm một note chỉ điền `Word` rồi nhấn **✨**. Các field chữ được điền, ảnh tới dưới
  dạng một hình (tên file bắt đầu bằng `omnia-`), và field âm thanh nhận câu ví dụ được đọc to. Bảng
  mức dùng trong **Cài đặt AI** (ở các thẻ **Văn bản**, **Hình ảnh** và **Âm thanh**) tính mỗi lượt
  gọi cho đúng nhà cung cấp đã thực hiện nó.
- **Nhiều note:** chọn chúng trong Browser rồi chạy **✨ Omnia · Tạo field thông minh**. Khi xong, một
  bản tóm tắt đếm số field đã được tạo, bị bỏ qua, bị chặn và bị lỗi.
- **Một field:** chuột phải vào nó → **✨ Omnia · Tạo field này**.

### Các tùy chọn

**⚙ Tùy chọn → Chung** áp dụng cho mọi note type. Rê chuột lên một tùy chọn để xem giải thích đầy đủ.

| Tùy chọn | Khi bật |
|---|---|
| Tạo trước khi ôn | Khi một thẻ hiện ra, các field thông minh còn trống của nó được điền ở chế độ nền |
| Làm mới sau khi sửa lúc ôn | Khi bạn sửa một field trong lúc ôn, các field được tạo từ nó sẽ được tạo lại sau khi bạn trả lời (xem bên dưới) |
| Tạo ở chế độ nền | Một đợt chạy hàng loạt không hiện cửa sổ tiến trình của Anki, nên bạn vẫn học tiếp được. Tiến trình hiện trên ô Smart Notes trong cài đặt của Omnia, nơi bạn cũng có thể dừng nó |
| Tạo lại khi chạy hàng loạt | Một đợt chạy hàng loạt tạo lại cả những field đã có nội dung |
| Khi ghi đè, thay thế | Công sức của ai được phép bị thay khi tạo lại (xem bên dưới) |
| Tạo lại từ clipper | Web Clipper và Desktop Clipper được phép tạo lại các field của một note |
| Cho phép nguồn trống | Một field vẫn được tạo kể cả khi mọi field mà prompt của nó dùng đều trống |
| Ghi trạng thái tạo vào một field | Kết quả gần nhất của mỗi note cũng được ghi vào một field tên `Omnia (gen status)` (xem bên dưới) |

### Tìm những note chưa được tạo trọn vẹn

Note có một field bị lỗi được gắn tag `omnia::gen::failed`; note có một field bị chặn được gắn tag
`omnia::gen::blocked`. Một field mà công cụ của nó không tìm thấy gì để tạo (một cloze mà từ không có
trong câu) không bị tính là lỗi và không thêm tag nào. Tạo hoặc tạo lại note sẽ gỡ tag khi không còn
gì lỗi hay phải chờ. Chỉ tạo một vài field (ví dụ **Tạo field này**) có thể thêm tag nhưng chỉ gỡ tag
khi mọi field trống khác đều nằm trong lượt chạy đó, vì Omnia không biết một field nó chưa thử có còn
lỗi hay không. Trong lúc ôn, một lượt làm mới hay tạo trước mà không ghi gì cũng không đổi tag nào,
nên thẻ đang hiện không bị vẽ lại chỉ vì một tag.

Muốn xem kết quả ngay trên note, đánh dấu **Ghi trạng thái tạo vào một field** rồi lưu. Omnia sẽ hỏi
trước khi thêm một field tên `Omnia (gen status)` vào các note type Smart Notes của bạn. Thêm field làm
thay đổi note type, nên lần đồng bộ tiếp theo sẽ là đồng bộ toàn bộ một chiều (Anki hỏi giữ bên nào).
Sau đó, mỗi lượt chạy ghi một dòng như `failed: Image; blocked: Definition · 2026-12-02 16:40` hoặc
`ok · 2026-12-02 16:40` vào đó; một lượt chỉ chạy một số field thì bắt đầu bằng `partial:`. Nếu bạn
từ chối, tùy chọn vẫn bật và chỉ tag được ghi. Omnia hỏi lại mỗi khi bạn lưu cài đặt của một note type
vẫn chưa có field đó, và đó cũng là cách một note type bạn thiết lập sau này nhận được field. Bỏ đánh
dấu không bao giờ xóa field. Omnia không bao giờ tạo nội dung vào field này và không bao giờ dùng nó
làm đầu vào.

Khi bạn gửi một từ từ clipper, một thông báo nhỏ cho biết việc tạo đã bắt đầu. Bản tóm tắt ở cuối
được giữ lâu hơn khi có gì đó bị lỗi hoặc bị chặn.

### Khi một field phải chờ

Một field chỉ chờ những field mà công cụ của nó thực sự đọc. Một prompt dùng `{{Definition}}` sẽ chờ
tới khi Definition có nội dung; một dòng không có prompt thì chờ field gốc. Một field đang chờ được
báo là **bị chặn**, thông báo nêu tên field còn thiếu, và không có lượt gọi nào được gửi cho nó, nên
nó không tốn gì.

Trong chế độ xem **Phụ thuộc**, bạn có thể vẽ mũi tên giữa các field: kéo từ viền của một field sang
field khác. Mũi tên đặt **thứ tự** các field được tạo; nó chỉ khiến một field phải chờ nếu công cụ của
field đó đọc field kia. **▶ Xem thứ tự tạo** chạy hoạt ảnh thứ tự tạo và chỉ đánh dấu một field bị
chặn khi một đầu vào nó đọc bị thiếu.

### Một lần tạo lại được phép thay những gì

Một field đã có nội dung được để nguyên trừ khi bạn yêu cầu tạo lại nó: đánh dấu **Ghi đè** ở dòng của
nó (cho field đó, mọi lần), hoặc bật **Tạo lại khi chạy hàng loạt** (cho mọi field, trong một đợt chạy
hàng loạt). Khi đó **Khi ghi đè, thay thế** quyết định công sức của ai được phép bị bỏ đi:

- *Mọi thứ*: mọi field đã có nội dung đều được tạo lại.
- *Chỉ thứ Omnia đã tạo (và bạn chưa sửa)*: giữ mọi thứ bạn tự gõ hoặc tự sửa.
- *Chỉ thứ Omnia KHÔNG tạo*: giữ âm thanh và ảnh Omnia đã làm, để bạn không phải trả tiền hai lần.

Omnia nhận ra sản phẩm của chính nó vì nó gắn một dấu vân tay vô hình vào mọi đoạn chữ nó viết và đặt
tên file media của nó là `omnia-…`. Một field Omnia đã viết rồi bạn sửa lại được tính là của bạn. Các
field được điền trước khi có tùy chọn này không mang dấu, nên được tính là không phải của Omnia.

Khi một field ảnh hay âm thanh được tạo lại, file cũ chỉ được chuyển vào thùng rác media của Anki nếu
Omnia đã làm ra nó. Ảnh bạn dán vào, hay âm thanh của add-on khác, không bao giờ bị xóa.

### Khi bạn sửa một field trong lúc ôn

Bật **Làm mới sau khi sửa lúc ôn** để các field được tạo của một note luôn theo kịp những chỗ bạn sửa.
Sửa một field khi một thẻ đang hiện (bằng Edit Field During Review, cửa sổ Edit hoặc Browser), rồi trả
lời thẻ như bình thường. Ở chế độ nền, Omnia tạo lại mọi field được tạo từ thứ bạn đã sửa, và mọi field
được tạo từ những field đó: sửa một lỗi chính tả trong *Example 1*, thì *Example 1 (vi)*, *Example 1
(audio)* và *Example 1 (cloze)* được làm lại từ câu đã sửa.

- Field bạn đã sửa không bao giờ bị ghi đè, field bạn sửa trong lúc việc làm mới còn đang chạy cũng
  vậy.
- **Khi ghi đè, thay thế** vẫn quyết định nội dung của ai được phép bị thay, và field có **Tạo** chưa
  đánh dấu thì được để nguyên. Với *Mọi thứ* (mặc định), một field được làm lại sẽ thay mọi thứ nó
  đang có, kể cả chữ bạn tự gõ vào. Chọn *Chỉ thứ Omnia đã tạo* để giữ những gì bạn tự viết trong các
  field được làm lại.
- Không gì xảy ra cho tới khi bạn trả lời. Rời màn hình ôn mà không trả lời thì chỗ sửa của bạn được
  giữ và không gì được làm lại.
- Sửa field gốc sẽ làm lại gần như cả note, và mỗi field được làm lại là một lượt gọi tới nhà cung cấp
  của bạn. Vì vậy tùy chọn này mặc định tắt.

### Tốc độ của âm thanh được tạo

Trong ô **Giọng** của một dòng âm thanh, bộ chọn tốc độ làm giọng chậm lại (0.7× tới 0.9×) hoặc nhanh
lên (1.1× tới 1.5×). **Tốc độ: kế thừa** dùng tốc độ mặc định của add-on.

### Trộn nhiều giọng

Muốn nghe nhiều người đọc khác nhau trên các thẻ, chọn một nhà cung cấp ở ô **Nhà cung cấp** của một
dòng âm thanh, rồi chọn **Giọng ngẫu nhiên (<Ngôn ngữ>)** ở ô **Giọng** của nó. Mỗi note khi đó được
đọc bằng một trong các giọng của nhà cung cấp đó cho ngôn ngữ ấy: rê chuột lên lựa chọn để xem là
những giọng nào.

Giọng đi theo từ vựng của note, nên một note giữ cùng một giọng mỗi lần được tạo lại, dù từ một đợt
chạy hàng loạt, trình soạn thảo, lúc ôn hay từ clipper. Đổi từ vựng có thể đổi giọng. Hai field âm
thanh ngẫu nhiên trên cùng một thẻ chọn độc lập với nhau, nên có thể khác nhau.

Lựa chọn này chỉ có khi đã chọn một nhà cung cấp (không phải **(kế thừa)**) và chỉ cho những ngôn ngữ
mà nhà cung cấp đó có ít nhất hai giọng.

## Khi có gì đó không đúng

| Bạn thấy | Nguyên nhân thường gặp |
|---|---|
| Nhấn ✨ mà không có gì xảy ra | Note type chưa được thiết lập trong Smart Notes, hoặc chưa dòng nào được đánh dấu **Tạo** |
| Mọi field của một đợt chạy hàng loạt đều lỗi | Do nhà cung cấp: kiểm tra bằng **Chạy thử** trong **Cài đặt AI** |
| Một field bị chặn | Thông báo nêu tên field còn thiếu mà công cụ của nó đọc. Điền field đó, hoặc đổi công cụ |
| Âm thanh lỗi với `403 … billing` | Các giọng `google_cloud` cần bật thanh toán; hãy bật, hoặc chuyển dòng đó sang `edge_tts` |
| Field ảnh lỗi nhưng chữ vẫn chạy | Nhà cung cấp không có model ảnh. Đặt **Model ảnh** trên thẻ của nó trong **Cài đặt AI → 🔑 Key** |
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
