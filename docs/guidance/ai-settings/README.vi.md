# Cài đặt: AI

Mọi tính năng AI trong Omnia (Smart Notes, Phrase Check và các tính năng giọng nói) dùng chung các
model ngôn ngữ, giọng đọc và bộ nhận dạng giọng nói. **Cài đặt: AI** là nơi duy nhất để bạn thiết
lập chúng, ngay trong cài đặt của Omnia.

![Cài đặt: AI, tab Key: mỗi nhà cung cấp một thẻ](images/keys.png)

## Tác dụng

- **Một chỗ cho mọi nhà cung cấp:** chọn model và giọng đọc, nhập key, xem mỗi model đã được dùng bao
  nhiêu, và chạy thử.
- **Mặc định của Omnia:** model mà mọi tính năng AI dùng, trừ khi bạn chọn model khác ngay trong
  trang của tính năng đó, cạnh cài đặt dùng tới nó.
- **Engine chạy trên máy (không bắt buộc):** cài các engine chạy ngay trên máy tính của bạn, như giọng
  đọc không cần mạng, nhận dạng giọng nói và **omnia-infer**, một model ngôn ngữ không cần tài khoản
  trên mạng.
- **Dùng được độc lập:** trang này dùng được dù đang bật hay tắt tính năng AI nào, nên bạn có thể thiết
  lập nhà cung cấp trước khi bật tính năng cần đến nó.

## Ở đâu

| Để… | Vào |
|---|---|
| Mở trang | *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên (**Cài đặt: AI**) |
| Mở từ Smart Notes | Trang Smart Notes → **⚙ Tùy chọn** → **Cài đặt ↗** (mở ngay tab **🔑 Key**) |
| Cài một engine chạy trên máy từ Smart Notes | **⚙ Tùy chọn → Nâng cao** → **Runtime cục bộ** → **Mở Cài đặt ↗** |
| Chọn model cho một tính năng | Trang của chính tính năng đó, cạnh cài đặt dùng tới nó (xem *Cho một tính năng model riêng* bên dưới) |

Trang có sáu tab ở trên cùng: **Văn bản**, **Hình ảnh**, **Âm thanh**, **Nhận dạng giọng nói**,
**🔑 Key** và **Runtime cục bộ**.

## Thiết lập một nhà cung cấp

1. Mở **🔑 Key** và điền thẻ của nhà cung cấp bạn dùng:
   - **Gemini · AI Studio** và **OpenRouter** cần một API key.
   - **Gemini · Vertex AI** cần một tệp JSON của service account (chọn bằng **Chọn tệp…**) và một
     vùng (location).
   - **Máy chủ của riêng bạn, hoặc dịch vụ nào khác tương thích OpenAI**: gõ một cái tên bên dưới
     các thẻ rồi nhấn **Thêm endpoint**, sau đó điền **Base URL** và **API key**: các danh sách
     **Model văn bản**, **Model ảnh** và **Model giọng nói** tự hiện những model nó phục vụ. Xem
     [Model tự host](../local-server/README.md).

   Nhấn **Lưu** trên thẻ. Key chỉ được giữ trên máy tính này; chúng không bao giờ được đồng bộ.
2. Mở **Văn bản** và đặt **Mặc định của Omnia**: nhà cung cấp và model mà mọi tính năng AI dùng, trừ
   khi bạn chọn model khác trong trang của tính năng đó. Chọn trong hai danh sách: **Nhà cung cấp**,
   trong đó các engine Omnia tự chạy đứng đầu dạng `builtin::…`, rồi tới các dịch vụ trên mạng và
   endpoint của riêng bạn dạng `remote::…` (endpoint của bạn, chẳng hạn omnia-infer, nằm cuối); rồi
   **Model** (ở **Âm thanh** là **Giọng**): engine builtin liệt kê các cỡ kèm nơi chạy
   (`small.en · CPU`), dịch vụ trên mạng liệt kê các model Omnia biết, và endpoint của bạn liệt kê các
   model nó phục vụ, hỏi trực tiếp endpoint khi bạn chọn nó (**Đang tải danh sách model…** trong lúc
   chờ; omnia-infer ghi rõ `· CPU` hay `· GPU` và model nào đang phục vụ). Nếu không kết nối được
   endpoint hoặc nó không có model loại đó, danh sách cho biết lý do, kèm một mục **Thử lại**. Model bạn đã lưu trước đây
   mà danh sách không còn vẫn được giữ, ghi "(đã lưu)". Model thuộc về nhà cung cấp của
   nó, nên hai thứ được lưu cùng nhau: chọn cả hai, rồi nhấn **Lưu** trên thanh hiện ra bên dưới
   (`Ctrl+S`, `⌘S` trên macOS), hoặc **Hoàn lại** để giữ như đã lưu. Làm tương tự ở **Hình ảnh** nếu
   bạn tạo ảnh, ở **Nhận dạng giọng nói** nếu bạn trả lời thẻ bằng giọng nói, và ở **Âm thanh** cho
   phần đọc thành tiếng. **Âm thanh** tải toàn bộ danh sách giọng ở lần đầu bạn mở nó (trong lúc chờ,
   danh sách giọng hiện **Đang tải danh sách giọng…**, kèm một mục **Thử lại** nếu không tải được),
   còn **Chọn giọng…** đặt giọng nào đọc mỗi ngôn ngữ khi một field âm thanh để ở *Tự nhận diện*.
3. Kiểm tra: gõ gì đó trong **Khu chạy thử** rồi nhấn **Chạy thử**. Văn bản hiện trong khung, ảnh mở
   bằng **🔍 Xem ảnh**, còn âm thanh được phát (kèm **🔊 Phát lại**).

## Thử nhận dạng giọng nói (khu chạy thử của Nhận dạng giọng nói)

**Nhận dạng giọng nói** có **Khu chạy thử** riêng, bên dưới ô chọn mặc định. Dùng nó để xem một
model hiểu bạn tới đâu trước khi trả lời thẻ bằng model đó, hoặc để so sánh hai cỡ model trên cùng
một bản ghi. Khu này dùng nhà cung cấp và model đang chọn ở ô phía trên, đã lưu hay chưa: đổi ô đó
để thử model khác.

1. Nhấn **🎤 Ghi âm**, nói gì đó, rồi nhấn **■ Dừng**. Hoặc nhấn **📂 Chọn tệp…** và chọn một bản
   ghi (WAV, MP3, M4A, OGG, FLAC hoặc WebM, tối đa 100 MB). **▶ Nghe lại** phát bản ghi đó.
2. Nhấn **Chép lời**. Bản ghi được chép lời bằng nhà cung cấp và model ở ô phía trên.
3. Đọc kết quả. Mỗi từ được đánh dấu theo mức model chắc chắn về nó:

   | Từ trông như | Nghĩa là |
   |---|---|
   | bình thường | model chắc chắn |
   | gạch chân chấm chấm, nền cam nhạt | model chưa chắc |
   | gạch chân lượn sóng, nền đỏ nhạt, có dấu **?** | model gần như đoán |

   Rê chuột lên một từ để xem phần trăm và thời điểm nó được nói. Dòng bên dưới cho biết model,
   ngôn ngữ, độ dài bản ghi, độ tin cậy chung và thời gian chép lời. Dịch vụ trên mạng hoặc endpoint
   nào không báo độ tin cậy cho từng từ thì các từ đều trông bình thường.
4. Để so sánh, chọn một model khác ở **So sánh với**, ô chọn duy nhất của khu chạy thử: **Builtin**
   (một cỡ của engine chạy trên máy; cỡ lớn hơn kế tiếp đã được chọn sẵn) hoặc **Remote** (một dịch
   vụ trên mạng, hoặc một endpoint của riêng bạn trong **🔑 Key**, cùng tên model mà nó phục vụ). Rồi
   nhấn **So sánh**. Hai kết quả hiện cạnh nhau; từ nào hai model nghe
   khác nhau được đóng khung và đánh dấu **≠**.

**Kiểm tra phát âm của bạn với một câu**

Khu chạy thử có phần **Kiểm tra phát âm** của Voice Answer, cho bất kỳ câu nào bạn chọn.

1. Gõ hoặc dán câu bạn định nói vào **Câu bạn định nói**, phía trên **🎤 Ghi âm**.
2. Ghi âm khi bạn nói câu đó (hoặc chọn một tệp), rồi nhấn **Chép lời**.
3. Bên dưới kết quả, phần **Kiểm tra phát âm** so câu của bạn với những gì model nghe được: từ bị
   nghe thành từ khác được đánh dấu **≠**, từ không nghe thấy hiện **—**, từ thừa hiện **+**, và
   dòng phía trên đếm số từ được nghe đúng.
4. Nhấn **🔊** cạnh một từ, hoặc **🔊 Nghe đáp án**, để nghe nó bằng giọng mặc định của bạn (đặt
   trong **Âm thanh**).
5. Nhấn **Do tôi hay do model?**: một giọng đọc tổng hợp đọc câu của bạn cho chính model đó nghe.
   *Ý nghĩa* khi đó cho biết, với từng từ, bạn nên luyện từ đó hay model mới là chỗ yếu.
6. **So sánh với** một model lớn hơn: kết quả của nó được tính là lần kiểm tra lại, và *Ý nghĩa*
   cho biết khi nó nghe đúng bạn nói.

- Bạn có thể sửa câu bất cứ lúc nào: phần kiểm tra cập nhật theo mà không cần chép lời lại.
- Để trống **Câu bạn định nói** nếu chỉ muốn chép lời.

- Lần đầu dùng một cỡ model, nó được tải về (từ khoảng 80 MB với `tiny` tới khoảng 3,1 GB với
  `large-v3`), và một cửa sổ tiến trình báo điều đó.
- Bản ghi ở lại trên máy tính này, trong một tệp tạm, bị xóa khi bạn ghi âm lại hoặc đóng Cài
  đặt. Engine trên mạng hay máy chủ riêng sẽ nhận bản ghi, giống như khi dùng Voice Answer.

## Cho một tính năng model riêng

Mặc định của Omnia hợp với hầu hết các tính năng. Cho một tính năng model riêng khi nó nên dùng thứ
khác:

- một model rẻ hơn cho việc ngắn mà thường xuyên;
- một model mạnh hơn ở chỗ câu trả lời quan trọng hơn;
- một dịch vụ nhận dạng giọng nói trên mạng chỉ cho Voice Answer.

Lựa chọn này nằm trong trang của chính tính năng đó, không nằm trong Cài đặt: AI:

| Tính năng | Chọn model ở đâu |
|---|---|
| Voice Answer | Trang của nó trong cài đặt của Omnia: **Model nhận dạng giọng nói** trong phần *Ghi âm*, và **Model văn bản** ngay dưới **Nhờ AI nhận xét** (hiện ra khi mục đó được bật) |
| Phrase Check | Trang của nó trong cài đặt của Omnia: **Model**, sau *Giải thích bằng (ngôn ngữ)* |
| Smart Notes | Trang của nó → **Đổi**, cạnh *Model mà các field này dùng* ở trên cùng |
| Trợ lý Omnia | Trang của nó → **Model**, ở trên cùng |

1. Trên trang của một tính năng trong cài đặt của Omnia, mỗi model là một dòng riêng, nằm cạnh cài
   đặt dùng tới nó, kèm một câu nói tính năng dùng nó để làm gì. Model chỉ được dùng khi một công
   tắc đang bật (**Model văn bản** của Voice Answer, cho **Nhờ AI nhận xét**) hiện ra dưới công tắc
   đó khi bạn bật, và ẩn đi khi bạn tắt.
2. Nhấn nút trên dòng đó: nút cho biết model đang dùng (`builtin::faster_whisper · small.en`,
   `remote::<endpoint> · <model>`, hoặc **Mặc định của Omnia — …**) và mở một menu. Mục đầu tiên,
   **Mặc định của Omnia — …**, theo tab cùng loại ở đây và cho biết mặc định hiện là gì. Trỏ vào
   **Builtin (trên máy này)** để thấy từng engine và các model của nó, hoặc vào **Remote (một
   endpoint)** để thấy từng dịch vụ trên mạng (`remote::…`) và từng endpoint của riêng bạn (kèm chế
   độ server của nó đang chạy, khi đã biết), rồi chọn model. Mỗi model ghi rõ nơi chạy (**CPU** hay
   **GPU**), kèm cảnh báo như "không khuyên dùng trên CPU (chậm)" khi server của nó nói vậy. Model
   của một endpoint được hỏi trực tiếp endpoint khi bạn mở nó: **Đang tải danh sách model…** trong
   lúc chờ, và lý do kèm một mục **Thử lại** khi không hỏi được. Bàn phím cũng dùng được: phím mũi
   tên để di chuyển và mở, **Enter** để chọn, **Esc** để đóng, gõ một chữ cái để nhảy tới mục bắt
   đầu bằng chữ đó. Loại việc nào chưa có engine builtin (hiện là văn bản) thì chỉ có **Remote**.
3. Lựa chọn được lưu ngay khi bạn chọn: chữ **Đã lưu** hiện ở cuối cửa sổ.

**Ví dụ.** Phrase Check được dùng thường xuyên với câu ngắn, nên bạn cho nó một model rẻ: trong
trang của Phrase Check, mở danh sách ở dòng **Model** và chọn `openai/gpt-4o-mini` trong nhóm
`remote::openrouter`. Smart Notes vẫn viết thẻ bằng mặc định của Omnia, còn Voice Answer vẫn nhận
dạng giọng nói ngay trên máy tính của bạn.

> **⚠ Lưu ý**
>
> - **Lựa chọn được đồng bộ; key thì không.** Lựa chọn được lưu ngay và đi cùng bộ sưu tập tới mọi
>   máy tính bạn đồng bộ. Nhà cung cấp bạn chọn cần có key trên mọi máy tính dùng tới nó.
> - **Field của Smart Notes đã có Nhà cung cấp riêng thì giữ nguyên.** Chỉ các field để ở
>   *(kế thừa)* mới theo model chọn ở mục **Model** của Smart Notes.
> - **Cài đặt cũ thành lựa chọn ban đầu.** Model đã đặt trong cài đặt riêng của Phrase Check hoặc
>   Voice Answer từ trước khi tính năng có dòng model riêng sẽ hiện ở đó làm lựa chọn của nó. Chọn
>   **Mặc định của Omnia** ở dòng đó sẽ thay nó.

## Mỗi tab có gì

| Tab | Bạn thấy gì ở đó |
|---|---|
| **Văn bản**, **Hình ảnh**, **Âm thanh** | Nhà cung cấp và model mặc định cho loại đó, một bảng mức dùng (số lượt gọi, số ký tự hoặc token vào và ra, lần dùng gần nhất) cho mọi model đang dùng, số dư OpenRouter khi đó là nhà cung cấp của bạn, và khu chạy thử |
| **Nhận dạng giọng nói** | Engine nhận dạng giọng nói và model mặc định của máy tính này: engine chạy trên máy với một cỡ model, một dịch vụ trên mạng được thiết lập trong mục `[stt]` của `providers.toml`, hoặc một endpoint của riêng bạn trong **🔑 Key** có phục vụ nhận dạng giọng nói (các model giọng nói của nó được liệt kê, hỏi trực tiếp endpoint); và một khu chạy thử cho thấy model nghe được gì, từng từ một |
| **🔑 Key** | Mỗi nhà cung cấp một thẻ, với các ô cần điền, đường dẫn tới trang quản lý của nó, và với OpenRouter là thanh credit trực tiếp. Endpoint bạn thêm còn có các danh sách **Model văn bản**, **Model ảnh** và **Model giọng nói** gồm những model nó phục vụ và, khi máy chủ hỗ trợ, một dòng **GPU** để dừng các model hoặc đặt thời gian chúng được giữ trong bộ nhớ, và **Model & chế độ** để chọn model của nó (omnia-infer) |
| **Runtime cục bộ** | Các engine chạy trên máy tính này (không bắt buộc): **omnia-infer (chạy trên máy)**, một model ngôn ngữ, ở trên cùng; giọng đọc không cần mạng như Piper và VietTTS; và bộ mã hóa âm thanh giúp cloze audio cắt được giọng MP3. Bật một runtime để cài; tắt để gỡ (omnia-infer thì có các nút, xem bên dưới) |

Bảng mức dùng liệt kê các mặc định, mọi model mà một field của Smart Notes được đặt để dùng, và bất
cứ thứ gì khác đã được gọi, nên một lần chạy thử cũng hiện ra.

## Runtime cục bộ

![Cài đặt: AI, tab Runtime cục bộ: bộ mã hóa âm thanh, nhận dạng giọng nói, Kokoro, Piper và VietTTS](images/native-runtimes.png)

- **Bật một runtime để cài, tắt để gỡ.** Không có gì được cài cho tới khi bạn bật nó.
- Runtime cục bộ được cài vào thư mục riêng trong dữ liệu của Omnia, tách khỏi Anki.
- Lần cài đầu sẽ tải nó về, có thể mất vài phút (VietTTS là lớn nhất); công tắc hiện tiến trình và
  bật lên khi xong.
- Khi tắt, dòng đó hiện **Đang gỡ…** cho tới khi gỡ xong; trên Windows việc này có thể mất vài giây
  trong lúc engine của nó dừng. Nếu có gì không xóa được, dòng đó sẽ nói là gì và ở đâu.
- Nếu máy tính chưa có Python phù hợp với runtime, lần cài đầu cũng tải một bản Python riêng của
  Omnia (25–70 MB, chỉ một lần); mọi runtime sau đó đều dùng bản này.
- Khi một tính năng cần một runtime bạn chưa cài, thông báo của nó sẽ nhắc tới tab này.
- **omnia-infer (chạy trên máy)** có các nút thay cho công tắc: xem mục tiếp theo.

## omnia-infer (chạy trên máy): các model trên máy tính này

**omnia-infer (chạy trên máy)** là dòng đầu tiên trong **Runtime cục bộ**. Nó chạy model ngôn ngữ và
nhận dạng giọng nói ngay trên máy tính này, nên các tính năng AI dùng được mà không cần tài khoản trên
mạng hay key. Trước đây nó tên là omnia-llm: bản đã cài trước đó được tự chuyển sang, giữ nguyên model
và key (xem cuối mục này).

1. Nhấn **Cài**. Không có câu hỏi nào và không tải model nào: Omnia cài omnia-infer (khoảng 200 MB),
   tạo một key, rồi khởi động nó trên bộ xử lý (CPU). Dòng này hiện từng bước kèm tiến trình. **Hủy**
   dừng việc cài và xóa những gì đã tải.
2. Khi dòng này báo **Đang chạy**, nó hiện **Địa chỉ** và **API key**, mỗi thứ có nút **Sao chép**;
   key được che cho tới khi bạn nhấn **Hiện**. **🔑 Key** giờ có một endpoint tên
   **omnia-infer (local)**, chưa có model nào.
3. Chọn model cho nó trên thẻ đó: **🔑 Key** → **omnia-infer (local)** → **Model & chế độ** (mục
   tiếp theo). Chỉ những gì bạn chọn mới được tải.
4. Để dùng, chọn **omnia-infer (local)** làm **Mặc định của Omnia** ở **Văn bản** hoặc **Nhận dạng
   giọng nói**, hoặc cho một tính năng ở dòng model của tính năng đó trong trang của nó. Nhấn
   **Chạy thử** để thử: câu trả lời đầu tiên mất vài giây trong lúc model được nạp.

Các chương trình khác trên máy tính này cũng dùng được nó: sao chép địa chỉ và key vào chúng.

| Nút | Tác dụng |
|---|---|
| **Khởi động lại** | Khởi động lại nó, hoặc khởi động nó sau khi đã Dừng |
| **Dừng** | Dừng nó và giữ ở trạng thái dừng, kể cả khi Anki mở lại, cho tới khi bạn nhấn **Khởi động lại**. Trong lúc đó, tính năng nào dùng nó sẽ báo "omnia-infer đang dừng — hãy bấm Khởi động lại" |
| **Key mới** | Tạo một key mới. Chương trình nào đang dùng key cũ sẽ cần key mới |
| **Xem log** | Những dòng cuối trong log của nó và của hai model được dùng gần nhất, với key được che đi |
| **Gỡ cài đặt** | Xóa omnia-infer, các engine và model của nó khỏi máy tính này. Endpoint vẫn còn trong **🔑 Key** và báo "chưa được cài" cho tới khi bạn cài lại |

- Mở Cài đặt không bao giờ khởi động hay dừng nó. Trừ khi bạn đã nhấn **Dừng**, nó tự khởi động ngầm
  khi Anki mở, và dừng khi Anki đóng.
- Nó chỉ lắng nghe trên máy tính này, và mọi yêu cầu đều cần key của nó.

### Model & chế độ: chọn model, CPU hay GPU

Thẻ endpoint của một omnia-infer (của máy này, hoặc trên một server) có dòng **Model & chế độ**:

- **Chế độ**: **CPU** | **GPU**, chế độ server đang chạy được tô sáng. Bấm chế độ kia để chuyển. Khi máy
  đó không dùng được GPU, GPU bị làm mờ và dòng này ghi "GPU: không hỗ trợ —" kèm lý do (không có GPU,
  thiếu driver hoặc driver quá cũ, Mac chip Intel, v.v.); Omnia không cài gì thêm và không thử cách
  khác. Khi không đổi được chế độ từ thẻ này, dòng này cho biết lý do: key không phải
  admin key, hoặc server chạy theo tệp cấu hình viết tay (chế độ cố định trong tệp đó).
- **Model văn bản** và **Model giọng nói**: những gì máy đó chạy được ở chế độ này, **Khuyên dùng**
  trước, rồi **Cũng chạy được (chậm, hoặc có thể không đủ bộ nhớ)**. Mỗi model ghi nó chạy ở đâu (**CPU**
  hay **GPU**: trên Mac, nhận dạng giọng nói vẫn chạy trên CPU ở chế độ GPU), dung lượng, đã tải về
  chưa, và lời cảnh báo như "không khuyên dùng trên CPU (chậm)" hoặc "có thể không đủ bộ nhớ".
  **(không có)** nghĩa là không phục vụ model loại đó.

Chọn một model, hoặc chế độ kia, rồi xác nhận. Server tải những gì còn thiếu và nạp nó; dòng này hiện
bước đang làm, phần trăm và tệp đang tải, kèm **Hủy** trong lúc tải (khi đó chưa có gì thay đổi). Xong
rồi, danh sách **Model văn bản** hoặc **Model giọng nói** của thẻ hiện model đã chọn, và mọi tính năng
dùng endpoint này đều dùng nó.

Khi đổi chế độ, server giữ nguyên các model đang phục vụ, nên model nào mà catalog của nó đánh dấu là
không đáng chạy ở chế độ mới (chẳng hạn một model văn bản lớn khi bạn quay về **CPU**) sẽ được thay bằng
model mặc định của chế độ đó: câu hỏi trước khi đổi nêu rõ từng model và model thay thế.

- Model giọng nói chọn ở đây xuất hiện dưới endpoint trong mọi lựa chọn nhận dạng giọng nói: mặc định
  của **Nhận dạng giọng nói**, khu chạy thử của nó, và việc nghe lại của Voice Answer
  (**Remote** → **omnia-infer (local)** → model).
- Nếu server báo đầy ổ đĩa, nó cho biết cần bao nhiêu và còn trống bao nhiêu.

### Một omnia-infer trên máy khác

Thêm nó làm một endpoint trong **🔑 Key** với địa chỉ và một key. Key chỉ được dùng server sẽ thấy
**Model & chế độ** ở dạng chỉ xem: "Key này không đổi được server; hãy dán một admin key". Để đổi model
và chế độ của nó từ đây, xin người chạy server một **admin key** rồi dán vào **Admin key (không bắt
buộc)**, sau đó **Lưu**. Giữ kín admin key: kết nối tới server qua Tailscale hoặc một SSH tunnel, đừng
qua địa chỉ công khai. Server chạy theo tệp cấu hình viết tay thì model của nó chỉ xem được: đổi trong
tệp đó.

### Chuyển từ omnia-llm

Khi Omnia mở sau bản cập nhật, bản omnia-llm bạn đang chạy (hoặc đã dừng) được tự chuyển sang
omnia-infer: dòng này báo **Đang cài…** với bước "Chuyển các tệp của omnia-llm sang omnia-infer".
Model đã tải, key và địa chỉ của nó được giữ nguyên, và mọi lựa chọn từng dùng nó cũng vậy: endpoint
giờ tên là **omnia-infer (local)**, và lựa chọn nào còn ghi **omnia-llm (local)** vẫn tới được nó. Bản
omnia-llm chưa cài xong sẽ đợi bạn: nhấn **Cài**, những gì nó đã tải sẽ được dùng lại.

## Khi có gì đó không ổn

| Bạn thấy | Kiểm tra |
|---|---|
| Một tính năng báo nhà cung cấp chưa có key, hoặc trả về "HTTP 401" | Thẻ trên **🔑 Key**: key, rồi **Lưu** |
| "Nhà cung cấp này chưa có Base URL" | Thẻ của endpoint trên **🔑 Key**: điền **Base URL**, rồi **Lưu** |
| Endpoint vừa thêm không có trong các ô chọn của Smart Notes | Đóng Cài đặt: Smart Notes làm mới các ô chọn khi cửa sổ đóng lại |
| Giọng tải ở **Âm thanh** không có trong các ô chọn của Smart Notes | Cửa sổ đã đóng trước khi danh sách giọng tải xong. Đóng rồi mở lại Smart Notes; các giọng vẫn được giữ nên lúc đó sẽ hiện ra |
| "… chưa được cài — hãy bật nó trong … Runtime cục bộ" | Bật runtime đó trong **Runtime cục bộ** |
| "omnia-infer đang dừng — hãy bấm Khởi động lại …" | Bạn đã nhấn **Dừng**. Nhấn **Khởi động lại** ở dòng của nó trong **Runtime cục bộ** |
| "omnia-infer chưa được cài — hãy cài …" | Nó đã bị gỡ. **Cài** lại, hoặc chọn nhà cung cấp khác |
| "Đã gỡ, nhưng không xóa được … trong … vì vẫn đang được dùng" | Lúc xóa vẫn có chương trình đang mở chúng (trên Windows thường là engine của runtime, ngay sau khi nó dừng). Đóng Anki rồi xóa thư mục được nêu trong thông báo, hoặc cài lại runtime đó (**Cài** ở dòng omnia-infer, công tắc ở các dòng khác), lần cài này bắt đầu từ một thư mục sạch |
| Dòng omnia-infer báo **Lỗi** | **Xem log** để biết lý do. Trên Windows, phần mềm diệt virus có thể đã chặn engine: cho phép nó, rồi nhấn **Khởi động lại**. Nếu chế độ GPU không còn chạy được, thẻ của nó trong **🔑 Key** sẽ báo: chọn **CPU** ở đó |
| Việc cài omnia-infer dừng lại với một lỗi | Dòng này cho biết bước nào và lý do do chính omnia-infer đưa ra. Bảo đảm máy tính có mạng và còn trống khoảng 1 GB, rồi nhấn **Cài** lại |
| Một tính năng dùng omnia-infer báo chưa có model văn bản (hoặc giọng nói) | Chưa chọn model nào: **🔑 Key** → thẻ của nó → **Model & chế độ** |
| **Model & chế độ** báo "omnia-infer chưa chạy" | Nó sẽ chạy khi có yêu cầu đầu tiên; bấm **Thử lại** để chạy ngay. Nếu bạn đã nhấn **Dừng**, hãy nhấn **Khởi động lại** trước |
| **Model & chế độ** bị làm mờ với "hãy dán một admin key" | Key đó được dùng server nhưng không đổi được nó. Dán một admin key vào **Admin key (không bắt buộc)** rồi **Lưu** |
| Việc tải model bị lỗi hoặc dừng lại | Dòng này cho biết lý do (đầy ổ đĩa thì báo cần bao nhiêu). Chưa có gì thay đổi: chọn lại model đó, hoặc một model nhỏ hơn |
| Một chương trình khác ngừng chạy sau khi nhấn **Key mới** | Đưa key mới cho chương trình đó |
| Việc cài kết thúc bằng một lỗi | Bảo đảm máy tính có mạng, rồi bật lại. Nếu lỗi yêu cầu một phiên bản Python, hãy cài đúng bản đó từ python.org trước |
| Bảng mức dùng chỉ có các mặc định | Chưa có gì khác được dùng. Các dòng hiện ra sau lần gọi đầu tiên |
| Ở khu chạy thử giọng nói, từ nào cũng trông bình thường | Engine không báo độ tin cậy cho từng từ (dịch vụ trên mạng, hoặc endpoint không gửi dữ liệu từng từ). Engine builtin thì có |
| Một endpoint remote ở khu chạy thử giọng nói trả về lỗi | Endpoint đó có thể không phục vụ nhận dạng giọng nói, hoặc không còn model đó: chọn lại endpoint đó ở **Nhà cung cấp** để liệt kê những gì nó đang phục vụ |
| Danh sách model của một endpoint báo không kết nối được, hoặc không có model nào | Kiểm tra **Base URL** và **API key** của nó trong **🔑 Key**, rồi bấm **Thử lại**. omnia-infer chưa có model loại đó: chọn một model trên thẻ của nó (**Model & chế độ**) |
| Khu chạy thử giọng nói báo "Không mở được micro" | Cho phép Anki dùng micro trong phần quyền riêng tư của hệ thống, hoặc chọn một tệp thay vào đó |
| Một tính năng chỉ lỗi trên một máy tính, nhắc tới một nhà cung cấp hoặc đòi key | Model chọn trong trang của nó đã đi theo khi đồng bộ, nhưng máy đó chưa có key cho nhà cung cấp. Thêm key trong **🔑 Key** của máy đó, hoặc đặt dòng model đó về **Mặc định của Omnia** |
| Một nhà cung cấp trong danh sách model của một tính năng có chữ "(đã lưu)" | Nhà cung cấp đó chưa được thiết lập trên máy tính này (một endpoint đã bị gỡ, hoặc được thêm trên máy khác). Chọn nhà cung cấp khác, hoặc thêm nó trong **🔑 Key** |
