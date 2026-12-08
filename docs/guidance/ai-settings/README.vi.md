# Cài đặt: AI

## Cách dùng

Một chỗ cho model, giọng và key mà mọi tính năng AI dùng.

- Mọi tính năng dùng **[Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia)**, trừ khi bạn cho nó model riêng trong trang của nó.
- Model chạy ngay trên máy tính của bạn cũng được cài và [chuẩn bị](../glossary/README.vi.md#chuẩn-bị) ở đây.

Bạn thêm key đầu tiên, chạy thử, rồi cho một tính năng model riêng.

1. **Mở Cài đặt: AI.** *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên. Các tab: **Văn bản**,
   **Hình ảnh**, **Âm thanh**, **Giọng nói**, **🔑 Key** và **[Runtime cục bộ](../glossary/README.vi.md#runtime-cục-bộ)**.

   ![Cài đặt: AI, tab Văn bản](images/01-open.vi.png)

2. **Nhập key.** Ở **🔑 Key**, điền thẻ của [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp), ví dụ **OpenRouter** → **[API key](../glossary/README.vi.md#api-key)**. Bấm
   **Lưu** trên thẻ. Key chỉ nằm trên máy tính này.

   ![🔑 Key: thẻ OpenRouter](images/02-keys.vi.png)

3. **Chọn Mặc định của Omnia.** Ở **Văn bản**, chọn **Nhà cung cấp**, **Model**, và **Chế độ** của nó
   nếu có.
   - **Nhà cung cấp** liệt kê [endpoint](../glossary/README.vi.md#endpoint) của bạn trước, rồi mọi dịch vụ trên mạng, mỗi cái bằng tên
     riêng của nó; endpoint của bạn có ghi chú nhỏ bên tên cho biết nó là gì (*máy này*, hay
     *[omnia-infer](../glossary/README.vi.md#omnia-infer)*).
   - **Chế độ** (**CPU** hay **GPU**) dành cho endpoint omnia-infer: mỗi chế độ có danh sách model
     riêng. Chế độ server không chạy được thì bị mờ, kèm lý do. Dịch vụ trên mạng không có **Chế độ**.
   - Chúng được lưu cùng nhau: bấm **Lưu** trên thanh bên dưới (hoặc **Hoàn lại**).

   ![Tab Văn bản: Mặc định của Omnia, một Nhà cung cấp, một Model và Chế độ của nó](images/03-default.vi.png)

4. **Chạy thử.** Gõ một prompt ở **Khu chạy thử** rồi bấm **Chạy thử**. Bảng phía trên đếm mức dùng
   của từng model: **Lượt gọi**, **Vào**, **Ra** và **Gần nhất**.

   ![Tab Văn bản: Khu chạy thử, một prompt và câu trả lời của model](images/04-test.vi.png)

5. **Cho một tính năng model riêng.** Trong trang của tính năng đó, bấm nút ở dòng **Model**. Trỏ vào
   một nhà cung cấp — endpoint của bạn cũng đứng đầu trong menu — rồi một model. Lựa chọn được lưu
   ngay.
   - Endpoint omnia-infer hỏi **CPU** hay **GPU** trước, rồi liệt kê model của chế độ đó.
   - Mỗi model ghi **CPU** hay **GPU**, và cảnh báo khi nó sẽ chạy chậm.
   - Nút khi đó ghi dạng `<endpoint của bạn> · <model> · GPU`.

   ![Phrase Check: menu Model, một endpoint, rồi GPU và các model của nó](images/05-cascade.vi.png)

6. **Chạy model trên máy này (không bắt buộc).** Ở **Runtime cục bộ**, bấm **Cài omnia-infer**.
   - Danh sách **Model** của nó khi đó hiện mọi model máy này chạy được, mỗi loại một tab (**Văn
     bản**, **Hình ảnh**, **Nhận dạng giọng nói**, **Giọng đọc**, **Nhúng câu (sentence embedding)**),
     mỗi model có một nhãn **CPU** / **GPU** cho mỗi chế độ; nhãn bị mờ cho biết vì sao chế độ đó
     không chạy được ở đây. Các cỡ của cùng một model (như của Whisper) nằm chung một thẻ và dùng
     chung một runtime.
   - **Chuẩn bị** các model bạn sẽ dùng (nút ghi phần sẽ tải): mỗi thẻ và chế độ một lần, cho mọi
     cỡ.
   - Rồi thêm omnia-infer trong **🔑 Key** bằng địa chỉ và key của nó, chọn model trên thẻ đó và
     **Lưu**: lúc đó [trọng số](../glossary/README.vi.md#trọng-số) mới được tải. Xem [omnia-infer](omnia-infer.md).
   - **Runtime khác** bên dưới có bộ mã hóa âm thanh Omnia dùng để cắt âm thanh cloze.

   ![Runtime cục bộ: omnia-infer, đã cài, với địa chỉ và key](images/06-native.vi.png)

### Thử nhận dạng giọng nói

Nhận dạng giọng nói bắt đầu chưa có nhà cung cấp nào: lần đầu bạn phải chọn một, như mọi loại việc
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
- **omnia-infer chạy mỗi model ở nơi đã chọn cho nó.** Chọn **GPU** cho một model là nạp nó lên GPU
  cho mọi tính năng dùng nó; key trên thẻ phải được phép đổi server.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Tính năng báo [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) chưa có key, hoặc "HTTP 401" | Ở **🔑 Key**, nhập key trên thẻ của nó rồi bấm **Lưu**. |
| "Nhà cung cấp này chưa có Base URL" | Điền **Base URL** trên thẻ [endpoint](../glossary/README.vi.md#endpoint) ở **🔑 Key**, rồi **Lưu**. |
| Endpoint mới không có trong danh sách chọn của Smart Notes | Đóng cửa sổ cài đặt: Smart Notes làm mới danh sách lúc đó. |
| "… chưa được cài — hãy bật nó trong … [Runtime cục bộ](../glossary/README.vi.md#runtime-cục-bộ)" | Bật runtime đó ở **Runtime cục bộ** → **Runtime khác**. |
| Một model không có trong danh sách của [omnia-infer](../glossary/README.vi.md#omnia-infer) | Nó chưa được [chuẩn bị](../glossary/README.vi.md#chuẩn-bị): **Runtime cục bộ** → **Model** → **Chuẩn bị** nó, rồi chọn nó trên thẻ. |
| Cài xong báo lỗi | Kiểm tra máy có mạng, rồi bật lại công tắc. |
| Danh sách model báo không kết nối được endpoint | Kiểm tra **Base URL** và **[API key](../glossary/README.vi.md#api-key)** ở **🔑 Key**, rồi mở lại danh sách: mỗi lần mở, danh sách hỏi lại endpoint. |
| "omnia-infer đang dừng — hãy bấm Khởi động lại" | Bấm **Khởi động lại** trên dòng của nó ở **Runtime cục bộ**. |
| **Model** của một tính năng ghi **[Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia)** dù bạn đã chọn cái khác | Cái bạn chọn không còn được thiết lập trên máy này (một endpoint đã xoá, một engine Omnia không còn). Chọn cái khác, hoặc thêm nó ở **🔑 Key**. |
| Một tính năng chỉ lỗi trên một máy | Máy đó chưa có key cho nhà cung cấp đã chọn. Thêm key ở máy đó, hoặc chọn **Mặc định của Omnia**. |
| Dưới một dòng **Model**: "Server này chạy … trên CPU; hãy nhờ admin của nó hoặc chọn CPU" | Key của bạn chỉ dùng được server đó. Chọn **CPU**, hoặc dán một admin key trên thẻ của nó ở **🔑 Key**. |
| **GPU** bị mờ trong danh sách model | Server đó không dùng được GPU; trỏ vào để xem lý do. Chọn **CPU**. |
| Trong khu chạy thử giọng nói, mọi từ đều không tô | Engine đó không báo độ tin cậy cho từng từ; endpoint omnia-infer thì có. |
| "Server này không chạy … (nó đang chạy …)" | Server chạy một model giọng nói khác với model bạn chọn. Chọn model server đang chạy, hoặc bấm **Lưu** để yêu cầu server tải model của bạn (thẻ của nó ở **🔑 Key** cần admin key). |
| "omnia-infer trên server này đã cũ: Omnia cần omnia-infer 0.7 trở lên" | Server đó quá cũ với bản Omnia này: hãy nhờ người quản trị nó cập nhật. |

## Ở đâu

- *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên.
- Từ Smart Notes: **⚙ Tùy chọn** → **Cài đặt ↗**.
- Model riêng của một tính năng: trang của nó, dòng **Model**.
- Server của riêng bạn: [Model tự host](../local-server/README.md).
