# Cài đặt: AI

## Cách dùng

Một chỗ cho model, giọng và key mà mọi tính năng AI dùng.

- Mọi tính năng dùng **Mặc định của Omnia**, trừ khi bạn cho nó model riêng trong trang của nó.
- Engine chạy ngay trên máy tính của bạn cũng được cài ở đây.

Bạn thêm key đầu tiên, chạy thử, rồi cho một tính năng model riêng.

1. **Mở Cài đặt: AI.** *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên. Các tab: **Văn bản**,
   **Hình ảnh**, **Âm thanh**, **Nhận dạng giọng nói**, **🔑 Key** và **Runtime cục bộ**.

   ![Cài đặt: AI, tab Văn bản](images/01-open.vi.png)

2. **Nhập key.** Ở **🔑 Key**, điền thẻ của nhà cung cấp, ví dụ **OpenRouter** → **API key**. Bấm
   **Lưu** trên thẻ. Key chỉ nằm trên máy tính này.

   ![🔑 Key: thẻ OpenRouter](images/02-keys.vi.png)

3. **Chọn Mặc định của Omnia.** Ở **Văn bản**, chọn **Nhà cung cấp**, **Model**, và **Chế độ** của nó
   nếu có.
   - `builtin::…` là engine Omnia chạy trên máy này; **Chế độ** cho biết nó chạy ở đâu (**CPU**).
   - `remote::…` là dịch vụ trên mạng hoặc endpoint của riêng bạn; endpoint được hỏi danh sách model.
   - **Chế độ** (**CPU** hay **GPU**) dành cho endpoint omnia-infer: mỗi chế độ có danh sách model
     riêng. Chế độ server không chạy được thì bị mờ, kèm lý do. Dịch vụ trên mạng không có **Chế độ**.
   - Chúng được lưu cùng nhau: bấm **Lưu** trên thanh bên dưới (hoặc **Hoàn lại**).

   ![Tab Văn bản: Mặc định của Omnia, một Nhà cung cấp, một Model và Chế độ của nó](images/03-default.vi.png)

4. **Chạy thử.** Gõ một prompt ở **Khu chạy thử** rồi bấm **Chạy thử**. Bảng phía trên đếm mức dùng
   của từng model: **Lượt gọi**, **Vào**, **Ra** và **Gần nhất**.

   ![Tab Văn bản: Khu chạy thử, một prompt và câu trả lời của model](images/04-test.vi.png)

5. **Cho một tính năng model riêng.** Trong trang của tính năng đó, bấm nút ở dòng **Model**. Trỏ vào
   **Remote (một endpoint)**, rồi một nhà cung cấp, rồi một model. Lựa chọn được lưu ngay.
   - **Builtin (trên máy này)** liệt kê engine chạy trên máy, nếu loại việc đó có engine như vậy.
   - Endpoint omnia-infer hỏi **CPU** hay **GPU** trước, rồi liệt kê model của chế độ đó.
   - Mỗi model ghi **CPU** hay **GPU**, và cảnh báo khi nó sẽ chạy chậm.
   - Nút khi đó ghi dạng `remote::<endpoint của bạn> · <model> · GPU`.

   ![Phrase Check: menu Model, Remote, rồi một endpoint, rồi GPU và các model của nó](images/05-cascade.vi.png)

6. **Cài một engine chạy trên máy (không bắt buộc).** Ở **Runtime cục bộ**, bật một công tắc: engine
   được tải và cài, dung lượng ghi bên cạnh. Tắt công tắc để gỡ nó.
   - **omnia-infer (chạy trên máy)** chạy model ngôn ngữ và nhận dạng giọng nói trên máy này. Cài
     xong nó hiện địa chỉ và key, bạn thêm chúng làm endpoint trong **🔑 Key**: xem
     [omnia-infer](omnia-infer.md).
   - **Nhận dạng giọng nói (faster-whisper, chạy trên máy)** khoảng 250 MB, cộng mỗi cỡ model ở lần dùng
     đầu (80 MB tới 3,1 GB).

   ![Runtime cục bộ: omnia-infer (chạy trên máy), rồi mỗi engine một công tắc](images/06-native.vi.png)

### Thử nhận dạng giọng nói

1. **Chọn engine.** Ở **Nhận dạng giọng nói**, chọn **Nhà cung cấp** và **Model** như bước 3.
2. **Gõ câu bạn định nói** vào **Câu bạn định nói (không bắt buộc)**, ở **Khu chạy thử**.

3. **Ghi âm.** Bấm **🎤 Ghi âm**, nói, rồi **■ Dừng**. Hoặc bấm **📂 Chọn tệp…**.
4. **Bấm Chép lời.** Mỗi từ được tô theo mức model chắc chắn; trỏ vào một từ để xem phần trăm.
5. **Đọc phần Kiểm tra phát âm** dưới kết quả.
   - **≠**: nghe thành từ khác. **—**: không nghe thấy. **+**: một từ thừa.
   - **Do tôi hay do model?** (chỉ hiện khi có từ bị nghe sai) cho một giọng đọc tổng hợp đọc câu của bạn cho chính model đó nghe.

   ![Nhận dạng giọng nói: kết quả ở khu chạy thử, mỗi từ được tô màu, và phần Kiểm tra phát âm bên dưới](images/07-playground.vi.png)

6. **So sánh (không bắt buộc).** Chọn model khác ở **So sánh với** rồi bấm **So sánh**.

## Lưu ý

- **Key nằm trên máy này; lựa chọn thì được đồng bộ.** Model chọn trong một trang sẽ theo tới mọi máy
  bạn đồng bộ. Máy nào cũng cần key của nhà cung cấp đó.
- **Mỗi tính năng chọn model trong trang của nó.** Cài đặt: AI chỉ đặt Mặc định của Omnia.
- **Field Smart Notes có Nhà cung cấp riêng thì giữ nguyên.** Chỉ field để *(kế thừa)* theo mặc định.
- **Nhà cung cấp trả phí tính tiền mỗi yêu cầu.** Bảng mức dùng đếm chúng.
- **Engine nhận dạng trên mạng hoặc tự host nhận bản ghi âm.** Engine builtin giữ nó trên máy này.
- **omnia-infer chạy mỗi model ở nơi đã chọn cho nó.** Chọn **GPU** cho một model là nạp nó lên GPU
  cho mọi tính năng dùng nó; key trên thẻ phải được phép đổi server.
- **Tắt một runtime là gỡ nó,** cùng các model nó đã tải.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Tính năng báo nhà cung cấp chưa có key, hoặc "HTTP 401" | Ở **🔑 Key**, nhập key trên thẻ của nó rồi bấm **Lưu**. |
| "Nhà cung cấp này chưa có Base URL" | Điền **Base URL** trên thẻ endpoint ở **🔑 Key**, rồi **Lưu**. |
| Endpoint mới không có trong danh sách chọn của Smart Notes | Đóng cửa sổ cài đặt: Smart Notes làm mới danh sách lúc đó. |
| "… chưa được cài — hãy bật nó trong … Runtime cục bộ" | Bật runtime đó ở **Runtime cục bộ**. |
| Cài xong báo lỗi | Kiểm tra máy có mạng, rồi bật lại công tắc. |
| Danh sách model báo không kết nối được endpoint | Kiểm tra **Base URL** và **API key** ở **🔑 Key**, rồi chọn **Thử lại** trong danh sách. |
| "omnia-infer đang dừng — hãy bấm Khởi động lại" | Bấm **Khởi động lại** trên dòng của nó ở **Runtime cục bộ**. |
| Một tính năng chỉ lỗi trên một máy | Máy đó chưa có key cho nhà cung cấp đã chọn. Thêm key ở máy đó, hoặc chọn **Mặc định của Omnia**. |
| Một nhà cung cấp trong danh sách ghi "(đã lưu)" | Nó chưa được thiết lập trên máy này. Chọn cái khác, hoặc thêm nó ở **🔑 Key**. |
| Dưới một dòng **Model**: "Server này chạy … trên CPU; hãy nhờ admin của nó hoặc chọn CPU" | Key của bạn chỉ dùng được server đó. Chọn **CPU**, hoặc dán một admin key trên thẻ của nó ở **🔑 Key**. |
| **GPU** bị mờ trong danh sách model | Server đó không dùng được GPU; trỏ vào để xem lý do. Chọn **CPU**. |
| Trong khu chạy thử giọng nói, mọi từ đều không tô | Engine đó không báo độ tin cậy cho từng từ. Engine builtin thì có. |
| "Server này không chạy … (nó đang chạy …)" | Server chạy một model giọng nói khác với model bạn chọn. Chọn model server đang chạy, hoặc bấm **Lưu** để yêu cầu server tải model của bạn (thẻ của nó ở **🔑 Key** cần admin key). |

## Ở đâu

- *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên.
- Từ Smart Notes: **⚙ Tùy chọn** → **Cài đặt ↗**.
- Model riêng của một tính năng: trang của nó, dòng **Model**.
- Server của riêng bạn: [Model tự host](../local-server/README.md).
