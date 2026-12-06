# Voice Answer

Nói câu trả lời thay vì gõ. Nói là một kỹ năng khác với nhận ra, và mặc định giọng nói của bạn được
nhận dạng **ngay trên máy tính của bạn**: không gì được gửi đi đâu và không cần thiết lập key nào.

![Sau khi nói: "Bạn đã nói:", 3 trên 4 cụm từ khóa, và cụm bị bỏ sót](images/speaking-card.png)

## Tác dụng

Nhấn phím ghi âm (hoặc nút 🎤 sau nút **Edit**, ở thanh dưới cùng của Anki), nói, rồi nhấn lần nữa.
Hoặc bật **Tự động (rảnh tay)** và không cần nhấn gì: nó tự nghe khi câu hỏi hiện ra và dừng khi bạn
ngừng nói, như trò chuyện bằng giọng nói (xem *Trả lời rảnh tay*). Omnia chuyển giọng nói của bạn
thành chữ, rồi:

- **Với thẻ có ô gõ**, nó gõ lời bạn vào ô và trả lời thẻ, y như bạn đã gõ rồi nhấn Enter. Nếu
  Typing Accuracy đang bật, thẻ được chấm điểm từ câu trả lời đó đúng như với câu gõ tay.
- **Với mọi thẻ khác** (thẻ luyện nói, như một câu hỏi phỏng vấn), nó mở mặt sau của thẻ, hiện những
  gì bạn đã nói bên dưới đáp án mẫu, và cho biết bạn đã nói tới ✓ hay bỏ sót ✗ cụm từ khóa nào của
  thẻ.
- **Tùy chọn, nó chấm thẻ luyện nói** theo các cụm từ khóa bạn đã nói tới (xem *Chấm điểm* bên
  dưới). Bạn cũng có thể chọn một dịch vụ nhận dạng trên đám mây hoặc máy chủ riêng thay cho bản chạy
  trên máy.

**Nên dùng cho**

- Thẻ có ô gõ, như một cách gõ khác: khi đó Typing Accuracy chấm lời bạn nói.
- Thẻ luyện nói của mọi note type, trả lời bằng một ngôn ngữ viết có khoảng trắng giữa các từ. Note
  nào liệt kê cụm từ khóa thì được kiểm tra từng cụm, và khi bật *Chấm thẻ nói theo độ bao phủ*, điểm
  số đó chấm thẻ.

**Tránh dùng cho** (khi chấm điểm)

- Thẻ có ô gõ: Voice Answer không bao giờ chấm chúng; chúng luôn để cho Typing Accuracy.
- Note không có cụm từ khóa: những gì bạn nói được hiện ra, và không có gì được chấm.
- Câu trả lời tiếng Nhật, tiếng Trung hay tiếng Thái: được hiện ra nhưng không có điểm số và không
  chấm điểm.
- Thẻ mà bạn tự đánh dấu câu nói ở dạng cued của Memory Stages (*Cách trả lời: Say*, khi Auto Flip ở
  Bán tự động hoặc đang tạm dừng): Memory Stages đến sau, nên đánh dấu của bạn thay cho điểm của
  Voice Answer. Ở chế độ Tự động của Auto Flip, thẻ cued không được đo, và điểm của Voice Answer giữ
  nguyên.

## Ở đâu

- *Tools → Omnia* → **Voice Answer** ở thanh bên, trong mục **Ôn tập**. Công tắc ở góc trên bên phải trang của nó, các cài đặt nằm bên dưới.
- Runtime nhận dạng giọng nói: *Tools → Omnia* → ⚙ **Cài đặt: AI** → *Runtime cục bộ*.
- Trong màn hình ôn: **Ctrl+Shift+R**, hoặc nút 🎤 trong thanh dưới cùng của Anki, ngay sau nút
  **Edit**. Rê chuột lên nút để xem phím tắt, trong một gợi ý phía trên thanh. **Vị trí** có thể
  dời nút sang một góc của vùng thẻ.
- Kiểm tra phát âm, ở mặt sau của thẻ bạn đã trả lời bằng giọng nói: nút **🗣 Kiểm tra phát âm**
  trong thẻ, nút **🗣** ở thanh dưới cùng ngay sau nút 🎤, hoặc **Ctrl+Shift+K**.

## Cách dùng

### Thiết lập, một lần

1. **Bật runtime nhận dạng giọng nói.** Mở *Tools → Omnia*, nhấn nút ⚙ bên trái mục **AI** ở thanh bên
   (**Cài đặt: AI**), và bật **Nhận dạng giọng nói (faster-whisper, chạy trên máy)** trong
   *Runtime cục bộ*.
   - Omnia dựng một môi trường riêng nhỏ cho nó (khoảng 250 MB).
   - Nếu máy tính chưa có Python 3.10 trở lên, Omnia tự tải một bản Python riêng trong bước này
     (25–70 MB, chỉ một lần).
2. **Bật Voice Answer** trong *Tools → Omnia* → **Ôn tập**.
3. **Chọn cỡ model** nếu bạn muốn cỡ khác (ở một trong hai chỗ bên dưới):

   | Model | Hợp với |
   |---|---|
   | `small.en` (mặc định của mỗi máy tính) | cân bằng tốt cho tiếng Anh |
   | `tiny`, `base` | nhanh hơn, kém chính xác hơn |
   | `medium`, `large-v3` | chính xác hơn, chậm hơn |
   | model không có `.en` | ngôn ngữ khác: đặt thêm *Ngôn ngữ mặc định* |

   Model có đuôi `.en` chỉ hiểu tiếng Anh và giỏi tiếng Anh hơn so với cỡ của nó.
   - **Cỡ của máy tính này:** *Cài đặt → Nhận dạng giọng nói*.
   - **Một cỡ cho Voice Answer trên mọi máy tính bạn đồng bộ:** trên trang của Voice Answer, trong
     phần *Ghi âm*, chọn `builtin::faster_whisper · <cỡ>` ở **Model nhận dạng giọng nói**.
   - Để dòng đó ở *Mặc định của Omnia* thì mỗi máy tự giữ cỡ của riêng nó, hợp khi bạn có một laptop
     chậm bên cạnh một máy bàn mạnh.
4. **Nói câu trả lời đầu tiên.** Lần đầu, model được tải về thư mục riêng của runtime nhận dạng giọng
   nói (từ khoảng 80 MB cho `tiny` tới khoảng 3.1 GB cho `large-v3`) và một cửa sổ tiến trình báo cho
   bạn biết. Mỗi file đều được kiểm tra với một checksum cố định trước khi dùng. Sau đó mọi thứ chạy
   được khi không có mạng.
5. Lần đầu bạn ghi âm, hệ thống có thể hỏi bạn có cho Anki dùng micro không: hãy cho phép.

### Trả lời một thẻ

| Bạn làm gì | Chuyện gì xảy ra |
|---|---|
| Nhấn **Ctrl+Shift+R** (hoặc nhấn 🎤) | Nút chuyển sang màu đỏ: **Đang ghi âm…** |
| Nhấn lần nữa | **Đang chép lời…**, rồi kết quả hiện ra |
| Thẻ có ô gõ | Lời bạn điền vào ô và thẻ được trả lời |
| Thẻ luyện nói | Mặt sau mở ra với **Bạn đã nói:**, các cụm từ khóa, và một điểm số như *2/3 cụm từ khóa (67%)* |

- Bản ghi âm để chạy quá lâu sẽ tự dừng sau hai phút.
- Chuyển sang thẻ khác khi đang ghi âm hoặc đang chép lời sẽ bỏ lượt đó: một kết quả đến muộn không
  bao giờ rơi vào thẻ tiếp theo.
- Muốn xem lại phần chép lời trước khi trả lời, tắt **Hiện đáp án sau khi chép lời**: lời bạn chờ sẵn
  trong ô gõ (hoặc trên nút) cho tới khi bạn tự nhấn Enter hoặc Show Answer.
- Với thẻ luyện nói, thêm một field `KeyPhrases` vào note và liệt kê các ý cần nói tới, ngăn cách
  bằng `||`.

### Trả lời rảnh tay (chế độ Tự động)

Đặt **Chế độ** là **Tự động (rảnh tay)**, trong nhóm *Ghi âm* ở cài đặt của Voice Answer. Khi đó mỗi
thẻ được trả lời như trò chuyện bằng giọng nói, không cần nhấn gì:

| Chuyện gì xảy ra | Nút 🎤 hiện |
|---|---|
| Câu hỏi hiện ra. Nếu nó phát audio, Voice Answer chờ audio phát xong, để micro không nghe thấy tiếng của thẻ. | **Đang chờ…** |
| Micro mở. Hãy nói câu trả lời khi bạn sẵn sàng. | **Đang nghe…**, viền đỏ nét đứt |
| Bạn đã bắt đầu nói. Ngừng lại để nghĩ cũng không sao. | **Đang ghi âm…**, màu đỏ |
| Bạn ngừng nói lâu hơn *Kết thúc sau khi ngừng nói* (mặc định 1.2 giây). | **Đang chép lời…**, rồi kết quả, như khi bạn nhấn nút |
| Bạn không nói gì trong *Chờ bạn bắt đầu nói* (mặc định 6 giây). | **Không có câu trả lời** |

Rê chuột lên nút để xem, phía trên thanh, nó đang làm gì và phím nào dừng nó.

- **Không có câu trả lời** là một câu trả lời trống, và lượt ôn vẫn tiếp tục: thẻ luyện nói mở mặt
  sau với *Không có câu trả lời* dưới **Bạn đã nói:**; thẻ có ô gõ được trả lời với ô để trống. Không
  có gì được gửi đi nhận dạng giọng nói.
- **Muốn dừng sớm**, nhấn phím tắt hoặc 🎤: những gì bạn đã nói được chép lời.
- **Muốn bỏ câu trả lời**, nhấn **Esc**. Nhấn phím tắt để trả lời bằng giọng nói lại.
- **Trả lời thẻ theo cách khác** sẽ dừng việc nghe trên thẻ đó: nhấn một nút hay một ô trên thẻ (ví
  dụ một lựa chọn trong bảng trả lời của Memory Stages) hoặc gõ vào một ô. Mở đáp án trước khi bạn
  nói cũng dừng nó. Nhấn phím tắt nếu bạn vẫn muốn trả lời bằng giọng nói.
- **Muốn nghe lại câu hỏi**, nhấn **R**: việc nghe chờ trong lúc audio phát, rồi bắt đầu lại khi nó
  kết thúc.
- **Auto Flip** không lật câu hỏi trong lúc bạn trả lời rảnh tay. Khi thẻ đã được trả lời, mặt đáp
  án của nó được tính giờ như thường lệ.
- **Chỉ một vài note type:** trong **Field theo từng note type**, cho một note type **Chế độ** riêng:
  *Thủ công*, *Tự động (rảnh tay)*, hoặc *Như ở trên* (theo **Chế độ** trong nhóm *Ghi âm*). Khi
  **Chế độ** là *Thủ công*, chỉ những note type bạn đặt *Tự động* mới tự nghe.

**Mẹo**

- Hãy dùng tai nghe: qua loa ngoài, micro có thể nghe thấy audio của thẻ, hoặc của một ứng dụng
  khác.
- Phòng yên tĩnh là tốt nhất. Ở phòng ồn, đặt **Độ nhạy** là *Thấp*.
- Nếu nó ngắt lời bạn khi bạn vẫn đang nghĩ, tăng **Kết thúc sau khi ngừng nói** (tối đa 3 giây).
  Nếu nó chờ quá lâu sau khi bạn nói xong, giảm nó xuống.
- Nếu nó không nhận ra bạn đang nói, đặt **Độ nhạy** là *Cao*, hoặc nói gần micro hơn. Nếu bạn cần
  thêm thời gian trước khi bắt đầu, tăng **Chờ bạn bắt đầu nói**.

### Ôn rảnh tay

Khi cả Voice Answer và Auto Flip đều ở chế độ Tự động, bạn có thể ôn chỉ bằng giọng nói:

1. Trong cài đặt của Voice Answer, đặt **Chế độ** là **Tự động (rảnh tay)**.
2. Bật **Auto Flip** ở chế độ **Auto**, rồi nhấn **Ctrl+J** trong màn hình ôn để nó chạy.
3. Tùy chọn: bật **Chấm thẻ nói theo độ bao phủ**, để điều bạn nói chấm thẻ nói.

Khi đó mỗi thẻ đi như sau: câu hỏi (và audio của nó), bạn trả lời thành tiếng, câu trả lời được
kiểm tra và thẻ lật, Auto Flip chấm thẻ sau khoảng chờ của đáp án, rồi thẻ tiếp theo hiện ra.

| Thẻ hỏi | Hãy nói | Chuyện gì xảy ra |
|---|---|---|
| Một lựa chọn: bảng trả lời của Memory Stages, câu chọn của Learning Quiz, câu chọn của Interview Speaking | số ("hai"), chữ cái ("B") hoặc nội dung của lựa chọn | nó được chọn như một cú bấm, và được đo y như vậy |
| Một giá trị: số của Learning Quiz | giá trị ("không phẩy hai lăm", "một phần tư", "1/4") | nó được gõ vào ô của thẻ và được kiểm tra |
| Một thứ tự: thẻ sắp xếp của Learning Quiz, thẻ Order của Interview Speaking | các số hoặc chữ cái theo thứ tự ("ba, một, hai", "B, A, C") | các dòng được bấm theo đúng thứ tự đó |
| Một ô gõ | câu trả lời | nó được gõ vào ô và thẻ được trả lời; một con số được viết theo cách thẻ viết |
| Một câu trả lời nói | câu trả lời | mặt sau hiện những gì bạn đã nói và các cụm từ khóa bạn đã nói tới |

- Số, chữ cái và "tôi không biết" được hiểu cả bằng tiếng Anh lẫn tiếng Việt ("two", "option B",
  "I don't know").
- "Tôi không biết", "bỏ qua" hoặc "không" (số 0) là không biết: thẻ tính là sai.
- Khi không xếp được điều bạn nói (không có lựa chọn đó, thiếu một dòng), nó cho biết cách trả lời
  và nghe lại, tối đa hai lần.
- Không nói gì kịp lúc là *Không có câu trả lời*: sai ở bài kiểm tra, và Again ở thẻ nói khi đang bật
  chấm theo độ bao phủ.
- Auto Flip chờ trong lúc bạn trả lời và chỉ chấm mặt đáp án. Thẻ được đo từ điều bạn nói giữ mức
  chấm đó; Good của Auto Flip chỉ được tính khi không có gì được đo.
- **Ctrl+J** tạm dừng Auto Flip; **Esc** bỏ câu trả lời đang làm.

### Dùng dịch vụ đám mây hoặc máy chủ riêng

- Điền địa chỉ và key của dịch vụ vào file cài đặt nhà cung cấp của Omnia (`providers.toml`, mục
  `[stt]`, có sẵn ví dụ được chú thích cho OpenAI, Groq và một máy chủ của riêng bạn).
- Rồi chọn nó trong *AI → Cài đặt*:
  - ở **Nhận dạng giọng nói**, làm mặc định của máy tính này;
  - hoặc ở **Model nhận dạng giọng nói** trên trang của Voice Answer (trong nhóm **Remote (một
    endpoint)**), để dùng nó trên mọi máy tính bạn đồng bộ. Chọn model của dịch vụ trong nhóm của nó
    (ví dụ `whisper-1`).
- Với những lựa chọn này, bản ghi âm của bạn được gửi tới dịch vụ đó.

### Dùng một model trên omnia-infer (server của bạn, hoặc máy tính này)

omnia-infer (cài từ *Cài đặt AI → Runtime cục bộ*, hoặc chạy trên một server của bạn) nhận dạng giọng
nói được bằng các model lớn hơn engine builtin, giúp ích với những câu trả lời chỉ một chữ cái hay một
con số.

1. Trong *Cài đặt AI → 🔑 Key*, trên thẻ của nó, mở **Model & chế độ** và chọn một **Model giọng nói**
   (chẳng hạn `whisper-small.en` trên CPU, `whisper-large-v3-turbo` trên GPU NVIDIA). Model được tải
   về server, tiến trình hiện trên thẻ. Server ở máy khác cần admin key của nó để làm việc này.
2. Chọn nó như mọi engine khác: **Remote** → **remote::omnia-infer (local)** (hoặc tên server của bạn)
   → model:
   - ở *Cài đặt AI → Nhận dạng giọng nói*, làm mặc định của máy tính này;
   - trong **Kiểm tra lại bằng**, để nghe lại một bản ghi âm bằng nó.
3. Bản ghi âm được gửi tới server đó; omnia-infer trên máy này thì giữ nó trên máy này. Các từ kèm
   thời điểm và độ tin cậy, giống như với engine builtin.

### Ví dụ

Một thẻ luyện nói hỏi *Describe your morning routine.* Field `KeyPhrases` của nó chứa
`wake up || have breakfast || take the bus || listen to a podcast`. Bạn nhấn **Ctrl+Shift+R** rồi
nói "I wake up around seven, eat breakfast quickly and then I take the bus to work". Mặt sau hiện
**3/4 cụm từ khóa (75%)**, với *listen to a podcast* được đánh dấu là bỏ sót.

## Kiểm tra phát âm: do bạn hay do model?

Khi một từ bạn nói bị chép sai, hoặc bạn phát âm chưa đúng, hoặc model nhận dạng giọng nói đã nghe
nhầm (`small.en` mặc định chạy nhanh nhưng không phải chính xác nhất). Phần **Kiểm tra phát âm**
giúp bạn biết là trường hợp nào.

**Mở bảng kiểm tra**

1. Trả lời một thẻ bằng giọng nói. Bản ghi không nghe thấy gì, hoặc chép lời thất bại, sẽ không
   được giữ, nên không có phần kiểm tra.
2. Hiện đáp án. Nút **🗣 Kiểm tra phát âm** nằm trong thẻ, ngay dưới những gì bạn đã nói. Ở thẻ có
   ô gõ đáp án, nút nằm dưới phần so sánh; ở thẻ trắc nghiệm bạn trả lời bằng giọng nói, nút nằm
   dưới dòng *Đã nghe:* ở đầu mặt sau.
3. Nhấn nút. Hoặc nhấn **🗣** ở thanh dưới cùng của Anki (ngay sau nút 🎤), hoặc **Ctrl+Shift+K**
   (**Phím kiểm tra phát âm**). Hai cách này dùng được ở mọi mặt sau, kể cả mặt sau dài hay mặt
   sau mà template tự hiện câu trả lời của bạn, và cuộn bảng vào tầm nhìn. Chúng bị làm mờ cho tới
   khi mặt sau của một thẻ bạn đã trả lời bằng giọng nói hiện trên màn hình.
4. Nhấn lại **🗣** hoặc phím tắt để đóng bảng.

- Bảng làm việc trên chính bản ghi bạn vừa nói.
- Khi bảng đang mở, Auto Flip chờ: thẻ không bị đồng hồ chấm điểm cho tới khi bạn đóng bảng.
- Sau khi **Undo**, phần kiểm tra trở lại cho thẻ bạn vừa undo, cho tới thẻ tiếp theo.

| Phần của bảng | Cho bạn biết gì |
|---|---|
| **▶ Nghe lại câu tôi nói** | Chính bản ghi của bạn, để bạn nghe điều model đã nghe. |
| **Những gì small.en nghe được** | Câu trả lời của bạn từng từ một, như model chấm bài đã nghe. Từ có gạch chân chấm chấm là từ model chưa chắc; gạch chân lượn sóng kèm dấu **?** nghĩa là model gần như đoán. Rê chuột lên một từ để xem phần trăm. |
| **Đáp án, bên trên những gì nghe được** | Đáp án của thẻ (field của ô gõ đáp án, hoặc đáp án mẫu mà Voice Answer dùng để so), từng từ một, với điều nghe được ở dưới mỗi từ. Từ bị nghe thành từ khác được đánh dấu **≠**, từ không nghe thấy hiện **—**, từ thừa hiện **+**. Dòng phía trên đếm số từ được nghe đúng. |
| **🔊** cạnh một từ, **🔊 Nghe đáp án** | Từ đó, hoặc cả đáp án, bằng giọng mặc định của bạn (đặt trong *Cài đặt: AI → Âm thanh*). |
| **Ý nghĩa** | Mỗi từ không được nghe đúng một dòng: nó bị nghe thành gì, và sau khi bạn chạy các bước kiểm tra bên dưới, vì sao. |
| **Kiểm tra lại bằng** | Cùng bản ghi của bạn, được một model mạnh hơn nghe lại. **Builtin** chạy một cỡ lớn hơn trên máy này; **Remote** gửi bản ghi tới một endpoint (dịch vụ trên mạng, hoặc endpoint của riêng bạn trong *Cài đặt: AI → 🔑 Key*) với model bạn chọn trong danh sách của nó. Bảng bắt đầu ở model đã chọn trong cài đặt của Voice Answer. Nếu model mạnh hơn nghe đúng một từ, thì model đầu tiên mới là chỗ yếu. |
| **Do tôi hay do model?** | Một giọng đọc tổng hợp đọc đáp án, rồi chính model đã chấm bài của bạn chép lời lại. |

**"Do tôi hay do model?" quyết định thế nào, với mỗi từ bị nghe sai:**

| Với giọng đọc tổng hợp, model… | Kết luận |
|---|---|
| cũng nghe sai từ đó | Từ này khó với model này, chưa chắc do bạn. Hãy thử model lớn hơn. |
| nghe đúng từ đó | Model nghe được từ này, nhưng không phải theo cách bạn nói: hãy luyện nó. Nhấn 🔊 để nghe, rồi so với **▶ Nghe lại câu tôi nói**. |

Nếu một model lớn hơn cũng nghe đúng bạn, kết luận sẽ thêm rằng bạn đã gần đúng.

**Chọn một model lớn hơn**

- Muốn thử một lần, chọn nó ở **Kiểm tra lại bằng** rồi nhấn **Kiểm tra lại**. Cỡ builtin nào dùng
  lần đầu sẽ được tải về một lần (`medium.en` khoảng 1,5 GB, `large-v3` khoảng 3,1 GB); danh sách
  cho biết dung lượng. Endpoint remote thì không tải gì ở đây; các từ của nó không có độ tin cậy trừ
  khi nó gửi kèm.
- Muốn bảng đề xuất sẵn một model nhất định, đặt **Kiểm tra lại bằng** trong cài đặt của Voice
  Answer, ở phần *Kiểm tra* (xem *Chọn model kiểm tra lại* bên dưới).
- Nếu model lớn hơn luôn nghe bạn tốt hơn, hãy để nó chấm câu trả lời của bạn: trong *Cài đặt: AI →
  Nhận dạng giọng nói* (cho máy này) hoặc **Model nhận dạng giọng nói** trên trang của Voice Answer
  (cho mọi máy bạn đồng bộ). Model lớn hơn chép lời chậm hơn.

**Chọn model kiểm tra lại**

Trong cài đặt của Voice Answer, ở phần *Kiểm tra*, **Kiểm tra lại bằng** luôn là một model cụ thể,
chọn trong menu mà nút của nó mở ra:

- **Builtin (trên máy này)** → một engine → một cỡ của nó (`medium.en`, `large-v3`, mỗi cỡ ghi rõ
  **CPU** hay **GPU**).
- **Remote (một endpoint)** → một dịch vụ trên mạng (`remote::…`) hoặc một endpoint của riêng bạn
  (thêm trong *Cài đặt: AI → 🔑 Key*) → một model giọng nói nó cung cấp. Model của một endpoint được
  hỏi trực tiếp endpoint khi bạn mở nó: **Đang tải danh sách model…** trong lúc chờ, omnia-infer ghi
  rõ **CPU** hay **GPU**. Nếu không kết nối được hoặc không có model nào, menu đó cho biết lý do, kèm
  một mục **Thử lại**.

Nếu bạn chưa từng chọn, mục này hiện cỡ builtin lớn hơn kế tiếp so với cỡ máy này đang dùng để chấm
bạn (`small.en` → `medium.en`), và được giữ lại khi bạn lưu cài đặt. Cỡ bạn đã chọn trước đây vẫn
giữ nguyên. Lựa chọn này theo bạn tới mọi máy bạn đồng bộ.

**Nên biết**

- Phần kiểm tra không bao giờ đổi điểm của thẻ, và không bao giờ giúp model khi chấm: câu trả lời
  của bạn luôn được chép lời mà không cho model biết đáp án, nên một từ phát âm sai không bị che đi.
- Bản ghi của bạn chỉ được giữ trong một tệp tạm trên máy này, cho tới thẻ tiếp theo, lúc kết thúc
  phiên ôn, hoặc khi Anki đóng. Nó không bao giờ được lưu vào bộ sưu tập và không bao giờ được đồng
  bộ.
- Với dịch vụ nhận dạng giọng nói trên mạng hoặc máy chủ riêng, phần kiểm tra gửi lại bản ghi (và
  giọng đọc tổng hợp) tới dịch vụ đó, và các từ không có độ tin cậy.

## Thẻ luyện nói: kiểm tra những gì

Voice Answer dùng được với mọi note type. Nó đọc hai thứ từ note của thẻ:

- **đáp án mẫu**, thứ mà lời bạn nói được đem ra so;
- **các cụm từ khóa**, những ý mà một câu trả lời tốt sẽ nói tới, ngăn cách bằng `||` hoặc mỗi cụm
  một dòng.

**Đáp án mẫu** lấy từ mục đầu tiên dưới đây chỉ ra được một field mà note có:

1. Các field riêng của note type, đặt trong **Field theo từng note type** (bên dưới).
2. *Field đáp án mẫu* bạn đã đặt ở một phiên bản Omnia trước, với note type chưa có field riêng. Cài
   đặt đó không còn hiện ra nữa, nhưng vẫn được dùng ở chỗ bạn đã đặt.
3. Những gì thẻ hiện ra:
   - ở thẻ cloze, phần chữ mà thẻ này che: các chỗ `c1` ở thẻ thứ nhất, các chỗ `c2` ở thẻ thứ hai;
   - ở các thẻ khác, field đầu tiên mà mặt sau hiện còn mặt trước thì không, có chữ và không phải
     ảnh: **Back** ở thẻ Basic, **Front** ở thẻ đảo của *Basic (and reversed card)*.
4. Nếu không thì là `Back` và `Say`.

**Các cụm từ khóa** lấy từ *Field cụm từ khóa* riêng của note type (*(không có)* nghĩa là không có),
nếu không thì từ field bạn đã đặt ở phiên bản trước, nếu không thì từ field tên `KeyPhrases` (*Key
Phrases* và *key_phrases* cũng được tính), nếu không nữa thì không có cụm nào.

### Cho một note type field riêng

1. Trong cài đặt của Voice Answer, ở mục **Note type**, gõ vào *Thêm note type…* rồi chọn note type
   đó.
2. **Field đáp án mẫu**: *Tự nhận ra từ thẻ* sẽ tìm như trên. Muốn tự chọn, nhấn *Thêm field* rồi
   chọn một hoặc vài field; bỏ một field bằng dấu ✕ của nó. Nội dung của chúng được nối lại theo thứ
   tự này.
3. **Field cụm từ khóa**: chọn field, hoặc *(không có)* để chỉ so với các từ trong đáp án mẫu.
4. **Ngôn ngữ**: ngôn ngữ dùng để trả lời các thẻ của note type này. *Ngôn ngữ mặc định* dùng ngôn ngữ
   đặt bên dưới danh sách.
5. Vậy là xong: mỗi thay đổi được lưu ngay khi bạn chỉnh, và **Hoàn tác** trong thông báo hiện ra
   sẽ lấy lại thay đổi gần nhất.

Field nào note type không còn nữa vẫn được giữ trong mục của nó, kèm dòng *không có trong note type
này*, và được bỏ qua cho tới khi bạn đổi. Note type không có trong bộ sưu tập này được đánh dấu ⚠ và
giữ nguyên. **Gỡ** bỏ một note type khỏi danh sách.

Một mẫu trong Sample Library có thể điền sẵn phần này cho note type của chính nó khi bạn cài hoặc
cập nhật mẫu: Interview Speaking có trong danh sách với **Back** và **Say** làm đáp án mẫu và
**KeyPhrases** làm cụm từ khóa. Những gì bạn đã chọn cho note type đó vẫn được giữ.

Nó hoạt động với mọi ngôn ngữ viết có khoảng trắng giữa các từ (tiếng Anh, tiếng Việt, tiếng Pháp …);
đặt *Ngôn ngữ mặc định*, hoặc *Ngôn ngữ* riêng của một note type, là ngôn ngữ bạn dùng để trả lời. Với tiếng Nhật, tiếng Trung hay tiếng Thái, vốn viết
không có khoảng trắng, phần kiểm tra cụm từ khóa không tách được các từ: những gì bạn nói được hiện
ra, nhưng không có điểm số và không chấm điểm.

Việc kiểm tra có ba tầng. Mặc định chỉ tầng đầu tiên được bật.

| Tầng | Cài đặt | Cần gì | Thêm được gì |
|---|---|---|---|
| Cụm từ khóa | luôn bật | không cần gì | Mỗi cụm từ khóa được ✓ khi bạn nói đủ số từ của nó (*Khớp cụm từ*, mặc định 60%). Trong tiếng Anh, các dạng của từ đều được tính: *invest*, *invested*, *investing*. Khi không có cụm từ khóa, bảng hiện tỉ lệ số từ của đáp án mẫu mà bạn đã dùng. |
| Nghĩa | *Kiểm tra cả nghĩa (model trên máy)* | runtime nhận dạng giọng nói; một model khoảng 90 MB tải về một lần; câu trả lời tiếng Anh | Tính cả cách nói khác: “over time” có thể thay cho “in the long run” (được đánh dấu *(nói cách khác)*), và cho biết nghĩa câu trả lời của bạn gần đáp án mẫu tới đâu. Chạy không cần mạng. |
| Nhận xét của AI | *Nhờ AI nhận xét* | model văn bản của Voice Answer: mặc định của Omnia, trừ khi bạn chọn model khác ở **Model văn bản**, ngay dưới công tắc trên trang của nó | Liệt kê những ý bạn đã nói và đã bỏ sót, kèm một mẹo cho lần sau. Gửi phần chép lời và đáp án mẫu tới dịch vụ AI đó; mỗi câu trả lời một lượt gọi. |

## Chấm điểm

Mặc định Voice Answer không bao giờ đổi điểm của thẻ luyện nói: những gì bạn nói được hiện ra, và nút
bạn nhấn quyết định điểm của thẻ.

Bật **Chấm thẻ nói theo độ bao phủ** để điểm số cụm từ khóa quyết định điểm:

| Điểm số | Điểm ôn |
|---|---|
| từ *Good từ* trở lên (mặc định 0.8) | Good |
| từ *Hard từ* trở lên (mặc định 0.5) | Hard |
| dưới *Hard từ* | Again |

- Chỉ thẻ có note liệt kê cụm từ khóa mới được chấm; với mọi thẻ khác, những gì bạn nói được hiện ra
  và nút bạn nhấn được tính.
- Nó không bao giờ chấm Easy.
- Những cụm từ được phần kiểm tra nghĩa chấp nhận sẽ được tính là đã nói tới nếu phần kiểm tra đó xong
  trước khi bạn trả lời; nhận xét của AI không bao giờ ảnh hưởng tới điểm.
- Thẻ có ô gõ luôn để cho Typing Accuracy.
- Khi **Grading Status** đang bật, nhãn của nó cho biết khi nào Voice Answer sẽ chấm một thẻ, và vì
  sao.

Một câu trả lời trống (**Không có câu trả lời**, ở chế độ Tự động) được chấm **Again** khi đang bật
*Chấm thẻ nói theo độ bao phủ*, dù note có liệt kê cụm từ khóa hay không: bạn đã không nói gì. Khi
tắt, bạn tự chấm thẻ, như với mọi câu trả lời khác.

## Card template

- Ở mặt sau của thẻ luyện nói, kết quả cũng được đưa cho card template của thẻ, nên một template được
  viết cho việc này có thể hiện những gì bạn nói theo cách riêng của nó; khi đó bảng của Omnia không
  hiện.
- Mọi template khác đơn giản là có bảng của Omnia bên dưới đáp án.

## Lưu ý

> **⚠ Ai quyết định mức chấm**
>
> Các tính năng chấm điểm của Omnia chạy theo một thứ tự cố định. Mỗi tính năng bắt đầu từ mức
> chấm mà tính năng trước để lại, nên **tính năng sau thắng**:
>
> - **0 · Nút bạn bấm**, hoặc **Good** của Auto Flip: mức chấm ban đầu.
> - **1 · Typing Accuracy**: thẻ có ô gõ.
> - **2 · Voice Answer**: chỉ khi bật *Chấm thẻ nói theo độ bao phủ*, và không bao giờ trên thẻ
>   có ô gõ.
> - **3 · Memory Stages**: điểm bài kiểm tra: bài kiểm tra riêng của template (như thẻ Order của
>   mẫu Interview Speaking), hoặc lựa chọn, ô gõ hay phần tự đánh dấu câu nói (cued) của bảng
>   trả lời.
> - **4 · Overdue Guard**: cuối cùng. Nó chỉ hạ mức chấm mà không gì đo được (bước 1 đến 3).
>
> *Tính năng sau thắng:* bạn gõ đáp án của một thẻ đúng 89% (Typing Accuracy: **Good**), và bài
> kiểm tra trong template của thẻ được 1 trên 2 (Memory Stages: **Hard**). Memory Stages đến
> sau, nên **Hard** được ghi lại, dù bạn bấm nút nào. Overdue Guard không đụng tới, kể cả khi
> thẻ trễ hạn.
>
> **Grading Status** hiện quyết định này ngay trong thanh dưới cùng của Anki, sau nút Edit.

> **⚠ Trước khi nói**
>
> - Runtime nhận dạng giọng nói là riêng cho từng máy tính: bật nó trong *Cài đặt → Runtime cục
>   bộ* trên mỗi máy bạn ôn. Tắt runtime ở đó cũng xóa luôn các model.
> - Dịch vụ đám mây hoặc máy chủ riêng nhận bản ghi âm của bạn; engine trên máy thì không gửi gì cả.
> - Ở chế độ Thủ công, đồng hồ của Auto Flip vẫn chạy khi bạn ghi âm: tạm dừng nó (Ctrl+J) hoặc đặt
>   khoảng chờ dài hơn cho những thẻ này. Ở chế độ Tự động nó chờ bạn trả lời.

## Cài đặt

Các cài đặt được xếp theo nhóm **Ghi âm**, **Note type**, **Kiểm tra** và **Chấm điểm**. Mỗi model
nằm cạnh cài đặt dùng tới nó. Cài đặt nào
chỉ có tác dụng khi một công tắc đang bật (**Vị trí**, **Khớp nghĩa**, **Good từ**, **Hard từ**) sẽ
mờ đi cho tới khi bạn bật công tắc đó, và các cài đặt rảnh tay mờ đi cho tới khi **Chế độ** là
*Tự động (rảnh tay)*; giá trị của chúng vẫn được giữ. **Model văn bản** ẩn cho tới khi bạn bật
**Nhờ AI nhận xét**.

| Cài đặt | Tác dụng |
|---|---|
| **Phím ghi âm** | Phím bắt đầu và dừng một lần ghi âm (mặc định Ctrl+Shift+R). Muốn đổi, nhấn **Đổi…**, rồi nhấn tổ hợp phím; **Esc** để hủy, **Backspace** để bỏ gán. Phím tắt mới có hiệu lực từ phiên ôn tiếp theo. |
| **Model nhận dạng giọng nói** | Bộ nhận dạng giọng nói chép lời câu trả lời của bạn, trên mọi máy tính bạn đồng bộ: **Mặc định của Omnia** (theo *AI → Cài đặt* của từng máy), một cỡ của engine builtin, hoặc một dịch vụ hay endpoint remote cùng model của nó. Được lưu ngay khi bạn chọn. |
| **Chế độ** | *Thủ công* (mặc định): nhấn để bắt đầu và nhấn lần nữa để dừng. *Tự động (rảnh tay)*: tự nghe khi câu hỏi hiện ra và dừng khi bạn ngừng nói (xem *Trả lời rảnh tay*). |
| **Chờ bạn bắt đầu nói** | Chỉ ở chế độ Tự động: nghe bao lâu để chờ bạn bắt đầu, trước khi câu trả lời là *Không có câu trả lời* (mặc định 6 giây, từ 2 tới 30 giây). |
| **Kết thúc sau khi ngừng nói** | Chỉ ở chế độ Tự động: phải ngừng nói bao lâu thì câu trả lời kết thúc (mặc định 1.2 giây, từ 0.5 tới 3 giây). Ngừng ngắn hơn là đang ngập ngừng, và câu trả lời vẫn tiếp tục. |
| **Câu trả lời dài nhất** | Chỉ ở chế độ Tự động: câu trả lời được dừng và chép lời sau khoảng này kể từ lúc bạn bắt đầu nói, dù bạn ngừng hay chưa (mặc định 60 giây, tối đa 90 giây). |
| **Độ nhạy** | Chỉ ở chế độ Tự động: bạn phải nói to tới mức nào thì câu trả lời mới bắt đầu. *Thấp* cho phòng ồn, *Vừa* (mặc định), *Cao* cho giọng nhỏ trong phòng yên tĩnh. |
| **Hiện đáp án sau khi chép lời** | Bật: thẻ được trả lời (hoặc mở mặt sau) ngay khi lời bạn đã vào. Tắt: lời bạn chờ tới khi bạn nhấn Enter hoặc Show Answer. |
| **Hiện nút 🎤** / **Vị trí** | Nút micro, và chỗ của nó: **Thanh dưới cùng, sau nút Edit** (mặc định) hoặc một góc của vùng thẻ. Tắt: chỉ phím tắt ghi âm. Nút 🗣 đi theo nút 🎤: chỉ nằm ở thanh dưới cùng khi nút 🎤 ở đó; nếu không, hãy dùng nút trong thẻ hoặc **Ctrl+Shift+K**. |
| **Field theo từng note type** | Field đáp án mẫu, field cụm từ khóa, ngôn ngữ và chế độ của từng note type trong danh sách (xem *Cho một note type field riêng* và *Trả lời rảnh tay*). Note type không có trong danh sách được tự nhận ra từ thẻ. |
| **Ngôn ngữ mặc định** | Ngôn ngữ bạn dùng để trả lời, ở mọi note type không đặt ngôn ngữ riêng, chọn trong danh sách. **Tự nhận ra** để model tự đoán ngôn ngữ, chậm hơn và dễ đoán sai với câu trả lời ngắn. Engine và cỡ model của nó được chọn trong *AI → Cài đặt* (xem *Thiết lập, một lần*). |
| **Khớp cụm từ** | Phải nói được bao nhiêu phần của một cụm từ khóa thì được ✓ (mặc định 60%). |
| **Kiểm tra cả nghĩa (model trên máy)** / **Nhờ AI nhận xét** | Hai tầng kiểm tra tùy chọn. |
| **Model văn bản** | Nằm dưới **Nhờ AI nhận xét**, hiện khi mục đó đang bật: model văn bản viết nhận xét, trên mọi máy tính bạn đồng bộ: **Mặc định của Omnia** hoặc một dịch vụ hay endpoint remote cùng model của nó. Được lưu ngay khi bạn chọn. |
| **Khớp nghĩa** | Một cụm bị sót phải gần nghĩa tới mức nào thì được tính là đã nói theo cách khác (mặc định 0.6). |
| **Kiểm tra lại bằng** | Model mà phần Kiểm tra phát âm đề xuất trước để nghe lại bản ghi của bạn: một cỡ **Builtin** hoặc một endpoint **Remote** cùng model của nó (xem *Chọn model kiểm tra lại*). |
| **Phím kiểm tra phát âm** | Phím mở và đóng phần Kiểm tra phát âm ở mặt sau của thẻ bạn đã trả lời bằng giọng nói, như nút 🗣 ở thanh dưới cùng (mặc định Ctrl+Shift+K). Đổi phím như phím ghi âm. |
| **Chấm thẻ nói theo độ bao phủ** / **Good từ** / **Hard từ** | Để điểm số cụm từ khóa chấm thẻ luyện nói (mặc định 0.8 và 0.5). |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *“… chưa được cài — hãy bật nó trong Tools → Omnia → AI → Cài đặt → Runtime cục bộ”* | Runtime nhận dạng giọng nói đang tắt (bước 1 ở trên), hoặc Voice Answer được đặt dùng engine trên máy ở một máy tính chưa từng thiết lập nó. Runtime là riêng cho từng máy tính. |
| *“Không mở được micro”* | Kiểm tra quyền dùng micro của Anki trong hệ thống, và có thiết bị thu âm đang được kết nối. |
| *“Chưa ghi được gì”* | Bản ghi âm ngắn hơn khoảng một giây. Nói lâu hơn một chút rồi mới nhấn lại phím tắt. |
| *“Không nghe thấy gì”* | Bản ghi âm im lặng hoặc quá nhỏ; hãy nói gần micro hơn. |
| Không thấy 🎤 sau nút **Edit** | Khi cửa sổ rất hẹp, nút 🎤 nhường chỗ cho các nút trả lời của Anki, và dưới khoảng 580 pixel thì Anki ẩn luôn nút Edit. Tùy chọn **Hide bottom bar during review** của Anki ẩn cả thanh cho tới khi bạn đưa chuột xuống đó. Hãy kéo rộng cửa sổ, hoặc chọn một góc ở **Vị trí**. Phím tắt vẫn dùng được trong mọi trường hợp. |
| Phím tắt không có tác dụng | Một phím khác (của Anki hoặc của một add-on) đang dùng nó, và Omnia đã hiện một thông báo nêu tên khi bạn bắt đầu ôn. Chọn phím khác ở *Phím ghi âm*. Nút 🎤 vẫn dùng được trong mọi trường hợp. Phím tắt mới có hiệu lực từ phiên ôn tiếp theo. |
| Lần chép lời đầu tiên rất lâu | Model đang được tải về (cửa sổ tiến trình cho biết). Những lần sau chỉ mất vài giây; model nhỏ hơn thì nhanh hơn. |
| Thẻ tự lật trong lúc bạn đang nói | Ở chế độ Thủ công, đồng hồ của Auto Flip vẫn chạy khi bạn ghi âm. Tạm dừng nó (Ctrl+J), đặt khoảng chờ dài hơn cho những thẻ này, hoặc đặt **Chế độ** là *Tự động (rảnh tay)*, khi đó nó chờ bạn trả lời. |
| Chế độ Tự động ngắt lời bạn khi bạn vẫn đang nghĩ | Tăng **Kết thúc sau khi ngừng nói** (tối đa 3 giây). |
| *Không có câu trả lời* dù bạn đã nói | Nó không nghe thấy bạn bắt đầu. Đặt **Độ nhạy** là *Cao*, nói to hơn một chút hoặc gần micro hơn, hoặc tăng **Chờ bạn bắt đầu nói**. |
| Chế độ Tự động ghi lại audio của thẻ, hoặc tự bắt đầu | Micro nghe thấy loa hoặc tiếng ồn trong phòng. Hãy dùng tai nghe; ở phòng ồn, đặt **Độ nhạy** là *Thấp*. |
| Chế độ Tự động vẫn nghe sau khi bạn nói xong | Tiếng ồn xung quanh nghe giống giọng nói với nó. Đặt **Độ nhạy** là *Thấp* hoặc chuyển tới chỗ yên tĩnh hơn; nhấn phím tắt để dừng ngay. Dù sao nó cũng dừng ở **Câu trả lời dài nhất**. |
| *“Omnia không nhận được âm thanh nào từ micro”* | Micro không gửi gì cả. Kiểm tra micro đã được cắm, được chọn làm đầu vào của hệ thống, và Anki được phép dùng nó. |
| *“Không nghe được câu trả lời của bạn”* | Không mở được micro để nghe; thông báo cho biết lý do. Nhấn phím tắt để thử lại, hoặc đặt **Chế độ** về *Thủ công*. |
| Việc nghe dừng khi bạn nhấn vào thẻ | Nhấn một nút hay một ô trên thẻ là trả lời nó theo cách khác. Nhấn phím tắt để trả lời bằng giọng nói. |
| *“Chưa nghe ra lựa chọn nào”* hoặc *“Hãy nói số của mọi dòng”* | Điều bạn nói không chỉ ra lựa chọn nào, hoặc thiếu một dòng. Hãy nói số hoặc chữ cái của lựa chọn, hoặc mọi số theo thứ tự; ở chế độ Tự động nó tự nghe lại. |
| Lời bạn nói được so với nhầm nội dung | Voice Answer đã chọn một field khác với field bạn muốn, hoặc đang theo *Field đáp án mẫu* bạn đặt ở phiên bản trước. Thêm note type đó vào **Field theo từng note type**: để *Field đáp án mẫu* ở *Tự nhận ra từ thẻ* để mỗi thẻ tự cho biết (thẻ đảo khi đó dùng đúng mặt của nó), hoặc tự chọn field (xem *Thẻ luyện nói: kiểm tra những gì*). |
| Một cụm từ khóa bạn đã nói lại bị đánh ✗ | Bộ nhận dạng có thể đã nghe ra một từ khác (xem *Bạn đã nói:*, hoặc mở **Kiểm tra phát âm**), hoặc *Khớp cụm từ* quá chặt. Hạ nó xuống một chút, hoặc bật phần kiểm tra nghĩa. |
| Không có nút **Kiểm tra phát âm** | Nút chỉ hiện ở mặt sau của thẻ bạn đã trả lời bằng giọng nói, cho tới thẻ tiếp theo (và lại hiện sau khi **Undo**). Bản ghi không nghe thấy gì sẽ không được giữ. Nếu mặt sau dài hoặc template tự hiện câu trả lời của bạn, hãy nhấn **🗣** ở thanh dưới cùng hoặc **Ctrl+Shift+K**. |
| Nút **🗣** ở thanh dưới cùng bị làm mờ | Thẻ này chưa có gì để kiểm tra: hãy trả lời bằng giọng nói, rồi hiện đáp án. |
| *"Không còn bản ghi của thẻ này"* | Bản ghi đã bị bỏ khi thẻ đổi hoặc phiên ôn kết thúc. Hãy trả lời lại thẻ bằng giọng nói. |
| **🔊** hoặc *Do tôi hay do model?* báo lỗi về giọng đọc | Đặt một giọng mặc định trong *Cài đặt: AI → Âm thanh*, rồi nhấn **Chạy thử** ở đó để kiểm tra. |
| **Kiểm tra lại** hoặc bảng kiểm tra lâu ở lần đầu | Cỡ model đó đang được tải về (cửa sổ tiến trình cho biết). Những lần sau chỉ mất vài giây. |
