# Cài đặt: AI

Mọi tính năng AI trong Omnia (Smart Notes, Phrase Check và các tính năng giọng nói) dùng chung các
model ngôn ngữ, giọng đọc và bộ nhận dạng giọng nói. **Cài đặt: AI** là nơi duy nhất để bạn thiết
lập chúng, ngay trong cài đặt của Omnia.

![Cài đặt: AI, tab Key: mỗi nhà cung cấp một thẻ](images/keys.png)

## Tác dụng

- **Một chỗ cho mọi nhà cung cấp:** chọn model và giọng đọc, nhập key, xem mỗi model đã được dùng bao
  nhiêu, và chạy thử.
- **Model riêng cho từng tính năng:** cho một tính năng nhà cung cấp và model riêng; mọi tính năng
  khác vẫn theo mặc định của Omnia.
- **Engine chạy trên máy (không bắt buộc):** cài các engine chạy ngay trên máy tính của bạn, như giọng
  đọc không cần mạng và nhận dạng giọng nói.
- **Dùng được độc lập:** trang này dùng được dù đang bật hay tắt tính năng AI nào, nên bạn có thể thiết
  lập nhà cung cấp trước khi bật tính năng cần đến nó.

## Ở đâu

| Để… | Vào |
|---|---|
| Mở trang | *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên (**Cài đặt: AI**) |
| Mở từ Smart Notes | Trang Smart Notes → **⚙ Tùy chọn** → **Cài đặt ↗** (mở ngay tab **🔑 Key**) |
| Cài một engine chạy trên máy từ Smart Notes | **⚙ Tùy chọn → Nâng cao** → **Runtime cục bộ** → **Mở Cài đặt ↗** |

Trang có bảy tab ở trên cùng: **Văn bản**, **Hình ảnh**, **Âm thanh**, **Nhận dạng giọng nói**,
**Theo tính năng**, **🔑 Key** và **Runtime cục bộ**.

## Thiết lập một nhà cung cấp

1. Mở **🔑 Key** và điền thẻ của nhà cung cấp bạn dùng:
   - **Gemini · AI Studio** và **OpenRouter** cần một API key.
   - **Gemini · Vertex AI** cần một tệp JSON của service account (chọn bằng **Chọn tệp…**) và một
     vùng (location).
   - **Máy chủ của riêng bạn, hoặc dịch vụ nào khác tương thích OpenAI**: gõ một cái tên bên dưới
     các thẻ rồi nhấn **Thêm endpoint**, sau đó điền **Base URL** và **API key** rồi nhấn
     **↻ Tải danh sách model**. Xem [Model tự host](../local-server/README.md).

   Nhấn **Lưu** trên thẻ. Key chỉ được giữ trên máy tính này; chúng không bao giờ được đồng bộ.
2. Mở **Văn bản** và đặt **Mặc định của Omnia**: nhà cung cấp và model mà mọi tính năng AI dùng, trừ
   khi bạn cho tính năng đó một lựa chọn riêng ở **Theo tính năng**. Model thuộc về nhà cung cấp của
   nó, nên hai thứ được lưu cùng nhau: chọn cả hai, rồi nhấn **Lưu** trên thanh hiện ra bên dưới
   (`Ctrl+S`, `⌘S` trên macOS), hoặc **Hoàn lại** để giữ như đã lưu. Làm tương tự ở **Hình ảnh** nếu
   bạn tạo ảnh, ở **Nhận dạng giọng nói** nếu bạn trả lời thẻ bằng giọng nói, và ở **Âm thanh** cho
   phần đọc thành tiếng. Ở **Âm thanh**, **↻ Làm mới giọng** tải về toàn bộ danh sách giọng, còn
   **Chọn giọng…** đặt giọng nào đọc mỗi ngôn ngữ khi một field âm thanh để ở *Tự nhận diện*.
3. Kiểm tra: gõ gì đó trong **Khu chạy thử** rồi nhấn **Chạy thử**. Văn bản hiện trong khung, ảnh mở
   bằng **🔍 Xem ảnh**, còn âm thanh được phát (kèm **🔊 Phát lại**).

## Cho một tính năng model riêng (Theo tính năng)

Mặc định của Omnia hợp với hầu hết các tính năng. Dùng **Theo tính năng** khi một tính năng nên dùng
thứ khác:

- một model rẻ hơn cho việc ngắn mà thường xuyên;
- một model mạnh hơn ở chỗ câu trả lời quan trọng hơn;
- một dịch vụ nhận dạng giọng nói trên mạng chỉ cho Voice Answer.

1. Mở **Theo tính năng**. Mỗi tính năng dùng AI có một thẻ, với một dòng cho mỗi loại việc nó làm
   (**Văn bản**, **Hình ảnh**, **Nhận dạng giọng nói**) và một câu nói nó dùng loại đó để làm gì.
   Tính năng đang tắt hiện **Tắt**; lựa chọn của nó có tác dụng khi bạn bật nó lên.
2. Ở một dòng, chọn **Nhà cung cấp**. Lựa chọn đầu tiên, **Mặc định của Omnia (…)**, cho biết mặc
   định hiện là gì. Dòng để ở đó sẽ theo tab mặc định.
3. Chọn **Model** cho nhà cung cấp đó, hoặc để ở **(mặc định)** để dùng model đặt trên thẻ của nhà
   cung cấp. Với dịch vụ nhận dạng giọng nói không phải engine chạy trên máy, hãy gõ tên model của nó.

**Ví dụ.** Phrase Check được dùng thường xuyên với câu ngắn, nên bạn cho nó một model rẻ: trên thẻ của
nó, đặt **Văn bản** là `openrouter` và `openai/gpt-4o-mini`. Smart Notes vẫn viết thẻ bằng mặc định
của Omnia, còn Voice Answer vẫn nhận dạng giọng nói ngay trên máy tính của bạn.

> **⚠ Lưu ý**
>
> - **Lựa chọn được đồng bộ; key thì không.** Lựa chọn được lưu ngay và đi cùng bộ sưu tập tới mọi
>   máy tính bạn đồng bộ. Nhà cung cấp bạn chọn ở đây cần có key trên mọi máy tính dùng tới nó.
> - **Field của Smart Notes đã có Nhà cung cấp riêng thì giữ nguyên.** Chỉ các field để ở
>   *(kế thừa)* mới theo lựa chọn của Smart Notes ở đây.
> - **Cài đặt cũ thành lựa chọn ban đầu.** Model đã đặt trong cài đặt riêng của Phrase Check hoặc
>   Voice Answer trước khi có tab này sẽ hiện ở đây làm lựa chọn của chúng. Chọn **Mặc định của
>   Omnia** ở dòng đó sẽ thay nó.

## Mỗi tab có gì

| Tab | Bạn thấy gì ở đó |
|---|---|
| **Văn bản**, **Hình ảnh**, **Âm thanh** | Nhà cung cấp và model mặc định cho loại đó, một bảng mức dùng (số lượt gọi, số ký tự hoặc token vào và ra, lần dùng gần nhất) cho mọi model đang dùng, số dư OpenRouter khi đó là nhà cung cấp của bạn, và khu chạy thử |
| **Nhận dạng giọng nói** | Engine nhận dạng giọng nói và model mặc định của máy tính này: engine chạy trên máy với một cỡ model, hoặc một dịch vụ trên mạng hay máy chủ riêng được thiết lập trong mục `[stt]` của `providers.toml` |
| **Theo tính năng** | Mỗi tính năng AI một thẻ, với nhà cung cấp và model riêng cho từng loại việc nó làm |
| **🔑 Key** | Mỗi nhà cung cấp một thẻ, với các ô cần điền, đường dẫn tới trang quản lý của nó, và với OpenRouter là thanh credit trực tiếp. Endpoint bạn thêm còn có **↻ Tải danh sách model** và, khi máy chủ hỗ trợ, một dòng **GPU** để dừng các model hoặc đặt thời gian chúng được giữ trong bộ nhớ |
| **Runtime cục bộ** | Các engine chạy trên máy tính này (không bắt buộc): giọng đọc không cần mạng như Piper và VietTTS, và bộ mã hóa âm thanh giúp cloze audio cắt được giọng MP3. Bật một runtime để cài; tắt để gỡ |

Bảng mức dùng liệt kê các mặc định, mọi model mà một field của Smart Notes được đặt để dùng, và bất
cứ thứ gì khác đã được gọi, nên một lần chạy thử cũng hiện ra.

## Runtime cục bộ

![Cài đặt: AI, tab Runtime cục bộ: bộ mã hóa âm thanh, nhận dạng giọng nói, Kokoro, Piper và VietTTS](images/native-runtimes.png)

- **Bật một runtime để cài, tắt để gỡ.** Không có gì được cài cho tới khi bạn bật nó.
- Runtime cục bộ được cài vào thư mục riêng trong dữ liệu của Omnia, tách khỏi Anki.
- Lần cài đầu sẽ tải nó về, có thể mất vài phút (VietTTS là lớn nhất); công tắc hiện tiến trình và
  bật lên khi xong.
- Nếu máy tính chưa có Python phù hợp với runtime, lần cài đầu cũng tải một bản Python riêng của
  Omnia (25–70 MB, chỉ một lần); mọi runtime sau đó đều dùng bản này.
- Khi một tính năng cần một runtime bạn chưa cài, thông báo của nó sẽ nhắc tới tab này.

## Khi có gì đó không ổn

| Bạn thấy | Kiểm tra |
|---|---|
| Một tính năng báo nhà cung cấp chưa có key, hoặc trả về "HTTP 401" | Thẻ trên **🔑 Key**: key, rồi **Lưu** |
| "Nhà cung cấp này chưa có Base URL" | Thẻ của endpoint trên **🔑 Key**: điền **Base URL**, rồi **Lưu** |
| Endpoint vừa thêm không có trong các ô chọn của Smart Notes | Đóng Cài đặt: Smart Notes làm mới các ô chọn khi cửa sổ đóng lại |
| Giọng tải bằng **↻ Làm mới giọng** không có trong các ô chọn của Smart Notes | Cửa sổ đã đóng trước khi việc làm mới xong. Đóng rồi mở lại Smart Notes; các giọng vẫn được giữ nên lúc đó sẽ hiện ra |
| "… chưa được cài — hãy bật nó trong … Runtime cục bộ" | Bật runtime đó trong **Runtime cục bộ** |
| Việc cài kết thúc bằng một lỗi | Bảo đảm máy tính có mạng, rồi bật lại. Nếu lỗi yêu cầu một phiên bản Python, hãy cài đúng bản đó từ python.org trước |
| Bảng mức dùng chỉ có các mặc định | Chưa có gì khác được dùng. Các dòng hiện ra sau lần gọi đầu tiên |
| Một tính năng chỉ lỗi trên một máy tính, nhắc tới một nhà cung cấp hoặc đòi key | Lựa chọn của nó ở **Theo tính năng** đã đi theo khi đồng bộ, nhưng máy đó chưa có key cho nhà cung cấp. Thêm key trong **🔑 Key** của máy đó, hoặc đặt dòng đó về **Mặc định của Omnia** |
| Một nhà cung cấp ở dòng **Theo tính năng** có chữ "(đã lưu)" | Nhà cung cấp đó chưa được thiết lập trên máy tính này (một endpoint đã bị gỡ, hoặc được thêm trên máy khác). Chọn nhà cung cấp khác, hoặc thêm nó trong **🔑 Key** |
