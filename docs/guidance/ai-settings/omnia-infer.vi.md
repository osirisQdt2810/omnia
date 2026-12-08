# omnia-infer (chạy trên máy)

## Cách dùng

Chạy model AI ngay trên máy tính này — văn bản, nhận dạng giọng nói, giọng đọc, nhúng câu (sentence
embedding) — không
cần tài khoản trên mạng hay key trả phí.

Bạn cài nó, [chuẩn bị](../glossary/README.vi.md#chuẩn-bị) các model sẽ dùng, thêm nó làm [endpoint](../glossary/README.vi.md#endpoint) trong **🔑 Key**, chọn model ở đó, rồi
dùng như mọi [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) khác.

1. **Cài.** *Cài đặt: AI* → **[Runtime cục bộ](../glossary/README.vi.md#runtime-cục-bộ)**. Khi chưa cài, trang chỉ có một thẻ, **Chạy model AI
   ngay trên máy tính này**: bấm **Cài omnia-infer**.
   - Khoảng 200 MB. Chưa tải model nào.
   - Dòng hiện ra cho thấy từng bước; **Hủy** dừng việc cài và xóa những gì đã tải.

   ![Runtime cục bộ: thẻ Chạy model AI ngay trên máy tính này, có nút Cài omnia-infer](images/o01-install.vi.png)

2. **Đọc danh sách model.** Khi nó chạy, **Model** liệt kê mọi model máy này chạy được, từng loại
   một: chọn một tab, **Văn bản**, **Hình ảnh**, **Nhận dạng giọng nói**, **Giọng đọc** hoặc **Nhúng
   câu (sentence embedding)** (chỉ loại máy này chạy được mới có tab). Trang mở ở **Văn bản**.
   - Các dòng đầu cho biết máy này là gì (số nhân, bộ nhớ, GPU) và dung lượng đĩa runtime và [trọng số](../glossary/README.vi.md#trọng-số)
     model đang dùng.
   - Mỗi model ghi dung lượng, giấy phép và ngôn ngữ, cùng một nhãn cho mỗi chế độ: **CPU ✓**,
     **GPU ✓**.
   - Các cỡ của cùng một model nằm chung một thẻ: **Qwen3 Instruct** có **1.7B** và **4B**,
     **Whisper** có từ **tiny** đến **large-v3-turbo**. Bấm một cỡ (hoặc dùng phím mũi tên) để xem
     dung lượng, nhãn chế độ, và trọng số của cỡ đó đã tải hay sẽ tải bao nhiêu khi chọn nó. Thẻ mở
     ở cỡ đang dùng (nếu không thì ở cỡ đã tải, rồi cỡ khuyên dùng, rồi cỡ nhỏ nhất).
   - Nhãn bị mờ là chế độ máy này không chạy được model đó: trỏ vào ⓘ của nó để xem lý do (quá chậm,
     không đủ bộ nhớ…). Model mờ ở mọi chế độ thì không chạy được trên máy này.
3. **Chuẩn bị một model.** Trên thẻ của nó, bấm **Chuẩn bị cho GPU · 870 MB** (hoặc CPU). Nút ghi
   phần sẽ tải ngay: runtime mà model cần, không phải chính model.
   - Runtime được dùng chung: chuẩn bị một lần là mọi cỡ trên thẻ đều được chuẩn bị cho chế độ đó,
     cùng mọi model khác chạy trên cùng runtime. Sau đó chọn cỡ nào cũng được trong **🔑 Key**.
   - **▾** bên cạnh có chế độ còn lại, hoặc cả hai.
   - Thẻ hiện **Đang chuẩn bị runtime · 42%** kèm **Hủy**. Xong thì ghi
     **Sẵn sàng · GPU (runtime 45 MB)**, dù đang xem cỡ nào.
   - Nếu lỗi, thẻ nêu lý do, kèm **Thử lại** và **Xem log**.

   ![Model: một model đã chuẩn bị, một model đang chuẩn bị có nút Hủy, và nút Chuẩn bị ở model thứ ba](images/o03-models.vi.png)

4. **Sao chép địa chỉ và key.** Dòng [omnia-infer](../glossary/README.vi.md#omnia-infer) phía trên danh sách ghi **Đang chạy**, kèm
   **Địa chỉ** và **[API key](../glossary/README.vi.md#api-key)** (bấm **Hiện** để xem key). Mỗi mục có nút **Sao chép**.
   - Dòng ghi **Thêm nó làm endpoint trong 🔑 Key để dùng**: không có gì được thêm sẵn cho bạn.

   ![omnia-infer (chạy trên máy) đang chạy: Địa chỉ, API key, dòng nhắc về 🔑 Key và các nút của nó](images/o02-running.vi.png)

5. **Thêm nó trong 🔑 Key.** Gõ một tên dưới các thẻ, ví dụ `omnia-infer (local)`, rồi bấm
   **Thêm endpoint**. Trên thẻ của nó, dán **Địa chỉ** vào **Base URL** và **API key** vào
   **API key**, rồi bấm **Lưu**.
   - Thẻ khi đó ghi **Đây là omnia-infer trên máy tính này**.
   - Thêm endpoint thì như nhau với mọi server: xem [Model tự host](../local-server/README.md).
6. **Chọn model, rồi Lưu.** Trên thẻ đó, mỗi dòng model (**Model văn bản**, **Model ảnh**,
   **Model giọng nói**, **Model âm thanh**, **Model nhúng câu (sentence embedding)**) là một danh
   sách, có **CPU | GPU**
   bên cạnh.
   - Danh sách có mọi model đã được chuẩn bị runtime cho chế độ đó, kể cả mọi cỡ của một thẻ; các
     cỡ của một model nằm chung dưới tên của nó, nhỏ trước. Mỗi model ghi **Sẵn sàng** (trọng số đã
     có trên máy; nạp khi dùng lần đầu) hoặc **Tải 1.1 GB** (phần sẽ tải khi chọn nó). Model đã
     chọn ghi **đã chọn**, hoặc **đã nạp** khi nó đang ở trong bộ nhớ.
   - Mở danh sách là đọc lại server, nên model bạn vừa chuẩn bị ở **Model** có ngay trong đó.
   - Dòng phía trên dòng GPU ghi **Đã chọn: …** và model nào **đang nạp**: model đã chọn được nạp
     khi dùng lần đầu và dừng sau một thời gian không dùng.
   - Chọn thì chưa làm gì: thẻ ghi **Chưa lưu** và phần **Lưu** sẽ tải.
   - Bấm **Lưu**. Trọng số được tải, có phần trăm và **Hủy**, rồi model được nạp.
   - Trong lúc đó, danh sách **Model** ghi **Đang tải trọng số 37% (đã chọn trong 🔑 Key)**.
7. **Dùng nó.** Ở **Văn bản** (hoặc **Giọng nói**, **Âm thanh**), chọn endpoint của bạn
   làm **Nhà cung cấp**, rồi model của nó, và **Lưu**. Hoặc chọn nó cho một tính năng ở dòng
   **Model** của tính năng đó.
8. **Chạy thử.** Bấm **Chạy thử**. Câu trả lời đầu mất vài giây trong lúc model được nạp.

### Chạy một model trên GPU

1. **Chuẩn bị nó cho GPU** ở **Runtime cục bộ** (nút **▾** có GPU khi CPU là lựa chọn chính). Nhãn
   **GPU** bị mờ cho biết vì sao máy này không chạy được. Với GPU NVIDIA, runtime GPU đầu tiên tải
   thêm thư viện GPU, một lần.
2. **Bấm GPU** trên dòng của model trong thẻ ở **🔑 Key**, chọn nó, rồi **Lưu**.
   - Các dòng khác giữ chế độ của chúng: văn bản trên GPU và giọng nói trên CPU chạy song song.
   - Trên dòng **GPU**, **■ Dừng GPU ngay** chỉ dùng được khi có model đang được nạp trên GPU, và dòng
     ghi đó là model nào (**Đang trên GPU: …**); nếu không, nút bị làm mờ và dòng ghi **GPU rảnh —
     không có gì được nạp**. Nút chỉ dừng các model trên GPU. **Tự dừng sau** đổi được bất cứ lúc nào
     với admin key, hoặc trên omnia-infer của chính máy này.

### Giải phóng dung lượng

Trên thẻ của một model, **⋯** có:
- **Gỡ trọng số (vẫn giữ phần đã chuẩn bị)**, của cỡ đang xem: lần sau bạn chọn nó, trọng số được
  tải lại.
- **Gỡ runtime GPU** (hoặc CPU): mọi cỡ trên thẻ, và mọi model khác dùng cùng runtime, sẽ cần được
  chuẩn bị lại.

Model đang được dùng sẽ hỏi trước: những gì đang dùng nó sẽ ngừng chạy cho đến khi bạn chọn lại.

## Lưu ý

- **Chuẩn bị ở đây, chọn trong 🔑 Key.** [Chuẩn bị](../glossary/README.vi.md#chuẩn-bị) là cài những gì model cần để chạy; [trọng số](../glossary/README.vi.md#trọng-số) của
  nó chỉ được tải khi bạn chọn nó trên thẻ và bấm **Lưu**. Model chưa chuẩn bị thì không có trong
  danh sách của thẻ.
- **Nó chạy cùng Anki.** Nó tự khởi động ở chế độ nền khi Anki mở và dừng khi Anki đóng. **Dừng** giữ
  nó dừng cho tới khi bạn bấm **Khởi động lại** (hoặc **Chạy omnia-infer** trong danh sách).
- **Chỉ máy này kết nối được tới nó,** và mỗi yêu cầu cần key của nó.
- **Chương trình khác cũng dùng được** với **Địa chỉ** và **[API key](../glossary/README.vi.md#api-key)** đang hiện.
- **Key mới thay key cũ.** Các [endpoint](../glossary/README.vi.md#endpoint) của bạn trong **🔑 Key** đang dùng key cũ được đổi sang key
  mới; chương trình khác thì cần dán lại key mới.
- **Trọng số model đã tải được giữ trong thư mục `user_files/models` của add-on,** nên các bản cập
  nhật Omnia và **Cập nhật** đều giữ nguyên chúng.
- **Gỡ cài đặt là xóa nó,** cùng runtime. Trọng số đã tải vẫn còn trong `user_files/models`: xóa thư
  mục đó để lấy lại dung lượng. Key của nó được giữ cho lần cài sau, và endpoint của bạn vẫn ở
  **🔑 Key**. Khi cài lại, endpoint dùng key đó tự được trỏ tới **Địa chỉ** mới.
- **Nâng cấp từ bản trước?** Hãy chọn lại từng model trên thẻ của nó: trọng số vẫn còn, nên không
  phải tải lại.
- **omnia-infer trên máy khác** là một endpoint bạn tự thêm: người quản trị máy đó chuẩn bị model ở
  phía họ. Xem [Model tự host](../local-server/README.md).

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Việc cài dừng giữa chừng với một lỗi | Dòng của nó nêu bước và lý do. Kiểm tra có mạng và còn khoảng 1 GB trống, rồi **Cài** lại. |
| Dòng ghi **Lỗi** | **Xem log** cho biết lý do. Trên Windows, phần mềm diệt virus có thể chặn nó: cho phép nó, rồi **Khởi động lại**. |
| **Model** ghi "Hãy chạy [omnia-infer](../glossary/README.vi.md#omnia-infer) để [chuẩn bị](../glossary/README.vi.md#chuẩn-bị) hoặc gỡ model" | Bấm **Chạy omnia-infer**. Danh sách đang hiện là danh sách lần trước, bị làm mờ. |
| **Model** ghi "omnia-infer không đọc được máy tính này" | Bấm **Thử lại**; **Xem log** cho biết lý do. Chỉ có nhãn CPU cho tới khi đọc được. |
| Chuẩn bị bị lỗi | Dòng nêu lý do (ổ đầy thì ghi cần bao nhiêu). Giải phóng dung lượng, rồi **Thử lại**. |
| Dòng của một model ghi **Đang hủy…** | Bạn đã bấm Hủy: có thể mất nửa phút. Sau đó dòng ghi **Đã hủy** cho tới khi bạn chuẩn bị lại. |
| Dòng ghi "omnia-infer này cũ hơn bản Omnia cần: hãy bấm Cập nhật" | Bấm **Cập nhật**. Các model đã chuẩn bị và dữ liệu đã tải vẫn được giữ. |
| Danh sách trên thẻ trống, hoặc thiếu một model | Runtime của nó chưa được chuẩn bị cho chế độ đó: chuẩn bị nó ở **Model**, rồi mở lại danh sách. |
| "… chưa được chuẩn bị trên máy tính này" sau khi **Lưu** | Chuẩn bị nó ở **Model** cho chế độ đó, rồi chọn lại. |
| Tính năng báo chưa thiết lập model văn bản (hay giọng nói) | Thêm nó trong **🔑 Key** nếu chưa thêm, rồi chọn một model ở dòng model trên thẻ của nó và **Lưu**. |
| Thẻ báo omnia-infer chưa chạy | Bấm **Thử lại**. Nếu bạn đã bấm **Dừng**, bấm **Khởi động lại** trước. |
| Tải [trọng số](../glossary/README.vi.md#trọng-số) lỗi hoặc dừng | Dòng dưới các dòng model nêu lý do. Chưa có gì thay đổi: chọn lại và **Lưu**. |
| Dòng **GPU** bị làm mờ | Không model nào của thẻ chạy trên GPU: không có gì để dừng. |
| Một chương trình khác hỏng sau khi bấm **Key mới** | Đưa cho nó key mới. |

## Ở đâu

- *Cài đặt: AI* → **[Runtime cục bộ](../glossary/README.vi.md#runtime-cục-bộ)** → **omnia-infer (chạy trên máy)**: **Cài**, **Địa chỉ** và
  **[API key](../glossary/README.vi.md#api-key)** kèm **Sao chép**, **Khởi động lại**, **Dừng**, **Key mới**, **Xem log**, **Gỡ cài đặt**.
- *Cài đặt: AI* → **Runtime cục bộ** → **Model**: **[Chuẩn bị](../glossary/README.vi.md#chuẩn-bị)**, **Hủy**, **Thử lại**, **Cập nhật**,
  **⋯** (Gỡ), các tab loại và các cỡ trên mỗi thẻ.
- *Cài đặt: AI* → **🔑 Key** → [endpoint](../glossary/README.vi.md#endpoint) bạn thêm cho nó → các dòng model, mỗi dòng có **CPU | GPU**,
  rồi **Lưu**.
