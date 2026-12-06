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

3. **Chọn Mặc định của Omnia.** Ở **Văn bản**, chọn **Nhà cung cấp**, rồi **Model**.
   - `builtin::…` là engine Omnia chạy trên máy này; model của nó ghi nơi chạy (`small.en · CPU`).
   - `remote::…` là dịch vụ trên mạng hoặc endpoint của riêng bạn; endpoint được hỏi danh sách model.
   - Hai thứ được lưu cùng nhau: bấm **Lưu** trên thanh bên dưới (hoặc **Hoàn lại**).

   ![Tab Văn bản: Mặc định của Omnia, một Nhà cung cấp và một Model](images/03-default.vi.png)

4. **Chạy thử.** Gõ một prompt ở **Khu chạy thử** rồi bấm **Chạy thử**. Bảng phía trên đếm mức dùng
   của từng model: **Lượt gọi**, **Vào**, **Ra** và **Gần nhất**.

   ![Tab Văn bản: Khu chạy thử, một prompt và câu trả lời của model](images/04-test.vi.png)

5. **Cho một tính năng model riêng.** Trong trang của tính năng đó, bấm nút ở dòng **Model**. Trỏ vào
   **Remote (một endpoint)**, rồi một nhà cung cấp, rồi một model. Lựa chọn được lưu ngay.
   - **Builtin (trên máy này)** liệt kê engine chạy trên máy, nếu loại việc đó có engine như vậy.
   - Mỗi model ghi **CPU** hay **GPU**, và cảnh báo khi nó sẽ chạy chậm.

   ![Phrase Check: menu Model, Remote, rồi remote::openrouter, rồi các model của nó](images/05-cascade.vi.png)

6. **Cài một engine chạy trên máy (không bắt buộc).** Ở **Runtime cục bộ**, bật một công tắc: engine
   được tải và cài, dung lượng ghi bên cạnh. Tắt công tắc để gỡ nó.
   - **omnia-infer (chạy trên máy)** chạy model ngôn ngữ và nhận dạng giọng nói trên máy này: xem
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
   - **Do tôi hay do model?** cho một giọng đọc tổng hợp đọc câu của bạn cho chính model đó nghe.

   ![Nhận dạng giọng nói: kết quả ở khu chạy thử, mỗi từ được tô màu, và phần Kiểm tra phát âm bên dưới](images/07-playground.vi.png)

6. **So sánh (không bắt buộc).** Chọn model khác ở **So sánh với** rồi bấm **So sánh**.

## Lưu ý

- **Key nằm trên máy này; lựa chọn thì được đồng bộ.** Model chọn trong một trang sẽ theo tới mọi máy
  bạn đồng bộ. Máy nào cũng cần key của nhà cung cấp đó.
- **Mỗi tính năng chọn model trong trang của nó.** Cài đặt: AI chỉ đặt Mặc định của Omnia.
- **Field Smart Notes có Nhà cung cấp riêng thì giữ nguyên.** Chỉ field để *(kế thừa)* theo mặc định.
- **Nhà cung cấp trả phí tính tiền mỗi yêu cầu.** Bảng mức dùng đếm chúng.
- **Engine nhận dạng trên mạng hoặc tự host nhận bản ghi âm.** Engine builtin giữ nó trên máy này.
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
| Trong khu chạy thử giọng nói, mọi từ đều không tô | Engine đó không báo độ tin cậy cho từng từ. Engine builtin thì có. |

## Ở đâu

- *Tools → Omnia* → nút ⚙ bên trái mục **AI** ở thanh bên.
- Từ Smart Notes: **⚙ Tùy chọn** → **Cài đặt ↗**.
- Model riêng của một tính năng: trang của nó, dòng **Model**.
- Server của riêng bạn: [Model tự host](../local-server/README.md).
