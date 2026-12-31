# Cài đặt: AI

## Cách dùng

Một chỗ cho model, giọng và key mà mọi tính năng AI dùng.

- Mọi tính năng dùng **[Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia)**, trừ khi bạn cho nó model riêng trong trang của nó.
- Model chạy ngay trên máy tính của bạn cũng được liệt kê ở đây (**Model trên máy**) và tải về trên thẻ của chúng trong **🔑 Key**.

Bạn thêm key đầu tiên, chạy thử, rồi cho một tính năng model riêng.

1. **Mở Cài đặt: AI.** *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên. Các tab: **Văn bản**,
   **Hình ảnh**, **Âm thanh**, **Giọng nói**, **🔑 Key** và **[Model trên máy](../glossary/README.vi.md#model-trên-máy)**.

   ![Cài đặt: AI, tab Văn bản](images/01-open.vi.png)

2. **Nhập key.** Ở **🔑 Key**, điền thẻ của [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp), ví dụ **OpenRouter** → **[API key](../glossary/README.vi.md#api-key)**. Bấm
   **Lưu** trên thẻ. Key chỉ nằm trên máy tính này.

   ![🔑 Key: thẻ OpenRouter](images/02-keys.vi.png)

3. **Chọn Mặc định của Omnia.** Ở **Văn bản**, chọn **Nhà cung cấp**, **Model**, và **Chế độ** của nó
   nếu có.
   - **Nhà cung cấp** liệt kê [endpoint](../glossary/README.vi.md#endpoint) của bạn trước, rồi mọi dịch vụ trên mạng, mỗi cái bằng tên
     riêng của nó; endpoint của bạn có ghi chú nhỏ bên tên cho biết nó là gì (*máy này*, hay
     *[omnia-infer](../glossary/README.vi.md#omnia-infer)*).
   - **Chế độ** (**CPU** hay **GPU**) dành cho endpoint omnia-infer: mỗi chế độ liệt kê các model
     [đã cài](../glossary/README.vi.md#đã-cài-model) trên đó cho chế độ ấy. Chế độ server không chạy được thì bị mờ, kèm lý do. Dịch vụ
     trên mạng không có **Chế độ**.
   - Ở **Âm thanh** luôn là **Nhà cung cấp**, rồi **Model**, rồi **Giọng**, với mọi nhà cung cấp:
     dịch vụ trên mạng chỉ có một model giọng đọc thì hiện đúng model đó. **Giọng** có thể là **Tự
     nhận diện**: mỗi đoạn được đọc bằng giọng bạn đặt cho ngôn ngữ của nó ở **Giọng tự nhận diện** →
     **Chọn giọng…** (có khi đã có ngôn ngữ được đặt giọng).
   - Chúng được lưu cùng nhau: bấm **Lưu** trên thanh bên dưới (hoặc **Hoàn lại**).

   ![Tab Văn bản: Mặc định của Omnia, một Nhà cung cấp, một Model và Chế độ của nó](images/03-default.vi.png)

4. **Chạy thử.** Gõ một prompt ở **Khu chạy thử** rồi bấm **Chạy thử**. Bảng phía trên đếm mức dùng
   của bạn, dùng nhiều nhất đứng đầu:
   - Mỗi dòng là một **Nhà cung cấp** và một **Model**. Ở **Âm thanh** còn là một **Giọng**. Dấu gạch
     ngang nghĩa là nhà cung cấp không có tên model.
   - **Lượt gọi** là số lần đã dùng, **Gần nhất** là ngày dùng gần nhất. Trỏ vào ngày để xem giờ.
   - **Vào** là những gì Omnia gửi đi, **Ra** là những gì nhận về: tính bằng token hoặc ký tự. Ảnh hay
     âm thanh nhận về được ghi bằng dung lượng (KB, MB, GB).
   - *(trước phiên bản này)* là mức dùng từ bản Omnia cũ, khi chưa ghi đó là server hay dịch vụ nào.

   ![Tab Văn bản: Khu chạy thử, một prompt và câu trả lời của model](images/04-test.vi.png)

5. **Cho một tính năng model riêng.** Trong trang của tính năng đó, bấm nút ở dòng **Model**. Trỏ vào
   một nhà cung cấp — endpoint của bạn cũng đứng đầu trong menu — rồi một model. Lựa chọn được lưu
   ngay.
   - Endpoint omnia-infer hỏi **CPU** hay **GPU** trước, rồi liệt kê các model đã cài cho chế độ đó.
   - Mỗi model ghi **CPU** hay **GPU** và dung lượng, và cảnh báo khi nó sẽ chạy chậm.
   - Với âm thanh, model mở ra danh sách giọng của nó: chọn một giọng, giọng riêng của model, hoặc
     **Tự nhận diện**.
   - Nút khi đó ghi dạng `<endpoint của bạn> · <model> · GPU`.

   ![Phrase Check: menu Model, một endpoint, rồi GPU và các model của nó](images/05-cascade.vi.png)

6. **Chạy model trên máy này (không bắt buộc).** Ở **Model trên máy**, bấm **Cài omnia-infer**.
   - Danh mục **Model** của nó khi đó hiện mọi model máy này chạy được, mỗi loại một tab (**Văn
     bản**, **Hình ảnh**, **Giọng nói**, **Giọng đọc**, **Nhúng câu (sentence embedding)**, **Chữ trong ảnh**, **Nhận biết giọng nói**),
     mỗi model có các cỡ, giấy phép, ngôn ngữ, một nhãn **CPU** / **GPU** cho mỗi chế độ (nhãn bị mờ
     cho biết vì sao chế độ đó không chạy được ở đây) và đã cài hay chưa. Danh mục không có nút nào.
   - Rồi thêm omnia-infer trong **🔑 Key** bằng địa chỉ và key của nó, và tải model về trên thẻ đó:
     **⬇ Tải về** trên một model trong danh sách của một dòng (nó cũng dựng runtime của model khi còn
     thiếu). **🗑 Gỡ** trên một model đã cài gỡ nó khỏi chế độ đó. Xem [omnia-infer](omnia-infer.md).
   - **Runtime khác** bên dưới có bộ mã hóa âm thanh Omnia dùng để cắt âm thanh cloze.

   ![Model trên máy: omnia-infer, đã cài, với địa chỉ và key](images/06-native.vi.png)

### Thử nhận dạng giọng nói

Giọng nói bắt đầu chưa có nhà cung cấp nào: lần đầu bạn phải chọn một, như mọi loại việc
khác.

1. **Chọn engine.** Ở **Giọng nói**, chọn **Nhà cung cấp** và **Model** như bước 3 — một
   key trên mạng (OpenAI, Groq) hoặc một endpoint của riêng bạn.
2. **Gõ câu bạn định nói** vào **Câu bạn định nói (không bắt buộc)**, ở **Khu chạy thử**.

3. **Ghi âm.** Bấm **🎤 Ghi âm**, nói, rồi **■ Dừng**. Hoặc bấm **📂 Chọn tệp…**.
4. **Bấm Chép lời.** Mỗi từ được tô theo mức model chắc chắn; trỏ vào một từ để xem phần trăm.
5. **Đọc phần Kiểm tra phát âm** dưới kết quả.
   - **≠**: nghe thành từ khác. **—**: không nghe thấy. **+**: một từ thừa.
   - **Do tôi hay do model?** (chỉ hiện khi có từ bị nghe sai) cho một giọng đọc tổng hợp đọc câu của bạn cho chính model đó nghe.

   ![Giọng nói: kết quả ở khu chạy thử, mỗi từ được tô màu, và phần Kiểm tra phát âm bên dưới](images/07-playground.vi.png)

6. **So sánh (không bắt buộc).** Chọn model khác ở **So sánh với** rồi bấm **So sánh**.

## Lưu ý

- **Key nằm trên máy này; lựa chọn thì được đồng bộ.** Model chọn trong một trang sẽ theo tới mọi máy
  bạn đồng bộ. Máy nào cũng cần key của [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) đó.
- **Mỗi tính năng chọn model trong trang của nó.** Cài đặt: AI chỉ đặt [Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia).
- **Field Smart Notes có Nhà cung cấp riêng thì giữ nguyên.** Chỉ [field](../glossary/README.vi.md#field) để *[(kế thừa)](../glossary/README.vi.md#kế-thừa)* theo mặc định.
- **Nhà cung cấp trả phí tính tiền mỗi yêu cầu.** Bảng mức dùng đếm chúng.
- **Mọi engine nhận dạng giọng nói đều ở trên mạng.** Bản ghi âm được gửi tới dịch vụ trên mạng hay
  server của riêng bạn, kể cả khi server đó chạy ngay trên máy này.
- **Ô chọn model chỉ liệt kê model đã cài.** Model omnia-infer bạn chưa cài thì chỉ có trên thẻ
  endpoint của nó trong **🔑 Key**, không ở đâu khác.
- **omnia-infer chạy mỗi model ở nơi lựa chọn ghi.** Mỗi yêu cầu nêu chế độ của nó: một tính năng
  có thể dùng một model trên **CPU** trong khi tính năng khác dùng nó trên **GPU**, khi nó được cài
  cho cả hai.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Tính năng báo [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) chưa có key, hoặc "HTTP 401" | Ở **🔑 Key**, nhập key trên thẻ của nó rồi bấm **Lưu**. |
| "Nhà cung cấp này chưa có Base URL" | Điền **Base URL** trên thẻ [endpoint](../glossary/README.vi.md#endpoint) ở **🔑 Key**, rồi **Lưu**. |
| Endpoint mới không có trong danh sách chọn của Smart Notes | Đóng cửa sổ cài đặt: Smart Notes làm mới danh sách lúc đó. |
| "… chưa được cài — hãy bật nó trong … [Model trên máy](../glossary/README.vi.md#model-trên-máy)" | Bật runtime đó ở **Model trên máy** → **Runtime khác**. |
| Một model không có trong danh sách của [omnia-infer](../glossary/README.vi.md#omnia-infer) | Nó chưa được cài: tải nó về trên thẻ của endpoint trong **🔑 Key** (**⬇ Tải về** trong danh sách của dòng). Trên thẻ ở chế độ đó cũng không có: nó không có bản cho chế độ đó; thử chế độ kia. |
| Cài xong báo lỗi | Kiểm tra máy có mạng, rồi bật lại công tắc. |
| Danh sách model báo không kết nối được endpoint | Kiểm tra **Base URL** và **[API key](../glossary/README.vi.md#api-key)** ở **🔑 Key**, rồi mở lại danh sách: mỗi lần mở, danh sách hỏi lại endpoint. |
| "omnia-infer đang dừng — hãy bấm Khởi động lại" | Bấm **Khởi động lại** trên dòng của nó ở **Model trên máy**. |
| **Model** của một tính năng ghi **[Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia)** dù bạn đã chọn cái khác | Cái bạn chọn không còn được thiết lập trên máy này (một endpoint đã xoá, một engine Omnia không còn). Chọn cái khác, hoặc thêm nó ở **🔑 Key**. |
| Một tính năng chỉ lỗi trên một máy | Máy đó chưa có key cho nhà cung cấp đã chọn. Thêm key ở máy đó, hoặc chọn **Mặc định của Omnia**. |
| Danh sách model ghi "Hãy nhờ người quản trị server này cài một model" | Server chỉ cho key của bạn dùng các model đã cài: người quản trị của nó cài model ở đó. |
| "Endpoint này chưa cài …" | Model đã bị gỡ khỏi endpoint đó: chọn model khác, hoặc cài lại nó trên thẻ của endpoint. |
| **GPU** bị mờ trong danh sách model | Server đó không dùng được GPU; trỏ vào để xem lý do. Chọn **CPU**. |
| Trong khu chạy thử giọng nói, mọi từ đều không tô | Engine đó không báo độ tin cậy cho từng từ; endpoint omnia-infer thì có. |
| "Server này trả lời bằng … thay vì …" | Server trả lời bằng một model giọng nói khác với model bạn chọn. Chọn một model nó đã cài, hoặc cài model của bạn trên thẻ của nó ở **🔑 Key**. |
| "omnia-infer trên server này đã cũ: Omnia cần omnia-infer 0.8 trở lên" | Server đó quá cũ với bản Omnia này: hãy nhờ người quản trị nó cập nhật. |

## Ở đâu

- *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên.
- Từ Smart Notes: **⚙ Tùy chọn** → **Cài đặt ↗**.
- Model riêng của một tính năng: trang của nó, dòng **Model**.
- Server của riêng bạn: [Model tự host](../local-server/README.md).
