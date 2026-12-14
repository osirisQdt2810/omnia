# omnia-infer (chạy trên máy)

## Cách dùng

Chạy model AI ngay trên máy tính này — văn bản, nhận dạng giọng nói, giọng đọc, nhúng câu (sentence
embedding) — không
cần tài khoản trên mạng hay key trả phí.

Bạn cài nó, [chuẩn bị](../glossary/README.vi.md#chuẩn-bị) các model sẽ dùng, thêm nó làm [endpoint](../glossary/README.vi.md#endpoint) trong **🔑 Key**, cài các model trên thẻ
đó, rồi dùng như mọi [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) khác.

1. **Cài.** *Cài đặt: AI* → **[Model trên máy](../glossary/README.vi.md#model-trên-máy)**. Khi chưa cài, trang chỉ có một thẻ, **Chạy model AI
   ngay trên máy tính này**: bấm **Cài omnia-infer**.
   - Khoảng 200 MB. Chưa tải model nào.
   - Dòng hiện ra cho thấy từng bước; **Hủy** dừng việc cài và xóa những gì đã tải.

   ![Model trên máy: thẻ Chạy model AI ngay trên máy tính này, có nút Cài omnia-infer](images/o01-install.vi.png)

2. **Đọc danh sách model.** Khi nó chạy, **Model** liệt kê mọi model máy này chạy được, từng loại
   một: chọn một tab, **Văn bản**, **Hình ảnh**, **Giọng nói**, **Giọng đọc** hoặc **Nhúng
   câu (sentence embedding)** (chỉ loại máy này chạy được mới có tab). Trang mở ở **Văn bản**.
   - Các dòng đầu cho biết máy này là gì (số nhân, bộ nhớ, GPU) và dung lượng đĩa runtime và [trọng số](../glossary/README.vi.md#trọng-số)
     model đang dùng.
   - Mỗi model ghi dung lượng, giấy phép và ngôn ngữ, cùng một nhãn cho mỗi chế độ: **CPU ✓**,
     **GPU ✓**.
   - Các cỡ của cùng một model nằm chung một thẻ: **Qwen3 Instruct** có **1.7B** và **4B**,
     **Whisper** có từ **tiny** đến **large-v3-turbo**. Bấm một cỡ (hoặc dùng phím mũi tên) để xem
     dung lượng, giấy phép và nhãn chế độ của cỡ đó. Thẻ mở ở cỡ đã nạp (nếu không thì ở cỡ đã
     cài, rồi cỡ khuyên dùng, rồi cỡ nhỏ nhất).
   - Trang này chỉ quản lý runtime. Chính các model được cài và gỡ trên thẻ của endpoint trong
     **🔑 Key** (bước 6).
   - Nhãn bị mờ là chế độ máy này không chạy được model đó: trỏ vào ⓘ của nó để xem lý do (quá chậm,
     không đủ bộ nhớ…). Model mờ ở mọi chế độ thì không chạy được trên máy này.
3. **Chuẩn bị một model.** Trên thẻ của nó, bấm **Chuẩn bị cho GPU · 870 MB** (hoặc CPU). Nút ghi
   phần sẽ tải ngay: runtime mà model cần, không phải chính model.
   - Runtime được dùng chung: chuẩn bị một lần là mọi cỡ trên thẻ đều được chuẩn bị cho chế độ đó,
     cùng mọi model khác chạy trên cùng runtime. Sau đó cài cỡ nào cũng được trong **🔑 Key**.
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
6. **Cài các model.** Trên thẻ đó, mỗi dòng model (**Model văn bản**, **Model ảnh**,
   **Model giọng nói**, **Model âm thanh**, **Model nhúng câu (sentence embedding)**) là một danh
   sách model, có **CPU | GPU** bên cạnh. Mở một danh sách: trong đó có mọi model endpoint chạy
   được ở chế độ đó, các cỡ của một model nằm chung dưới tên của nó, nhỏ trước.
   - Model đã cài ghi **Đã cài · 2.5 GB** (và **Đã nạp** khi nó đang ở trong bộ nhớ). Chọn nó,
     rồi **Lưu**: dòng đó dùng model này.
   - Model chưa cài ghi **⬇ Tải về · 1.1 GB**. Chọn nó: thẻ ghi **Chưa lưu** và phần nó sẽ tải. Bấm
     **Lưu**: nó được tải về, có phần trăm và **Hủy**, và khi cài xong thì dòng đó dùng nó.
   - Model mà runtime chưa được chuẩn bị ghi **⬇ Chuẩn bị + Tải về · 150 MB + 1.1 GB** (chỉ với key
     tải về và gỡ được model). Chọn nó và bấm **Lưu**: server chuẩn bị runtime trước, rồi tải model
     về, có phần trăm và **Hủy**. Với omnia-infer trên máy khác, Omnia hỏi bạn trước, nêu server,
     chế độ và cả hai dung lượng; bấm **Hủy** ở đó thì lựa chọn của bạn vẫn chưa lưu.
   - Model văn bản ghi tốc độ trả lời trên server đó: **khoảng 31 token/giây trên máy này**, hoặc
     **đã đo 31 token/giây trên máy này** khi server đã tự đo (sau khi một chế độ được chuẩn bị và
     một model được tải về). Model quá chậm ở đó ghi **quá chậm trên máy này** kèm tốc độ.
   - Không có gì được tải trước khi bấm **Lưu**: tới lúc đó bạn cứ chọn model khác hoặc bấm chế độ
     kia. Khi một model đang tải, chỉ dòng của nó phải đợi; các dòng khác vẫn dùng được, và **Hủy**
     trả lại dòng đó ngay.
   - Bấm chế độ kia thì dòng giữ model của nó nếu model đã cài ở đó; nếu không, dòng hiện một model
     đã cài ở chế độ đó, ưu tiên cùng họ.
   - Mở danh sách là đọc lại server, nên model bạn vừa chuẩn bị ở **Model** có ngay trong đó.
   - Dòng phía trên dòng GPU ghi các model **Đã cài** (kèm chế độ của từng model) và model nào
     **đã nạp**. Model đã cài được nạp khi có yêu cầu đầu tiên cần nó, và dừng sau một thời gian
     không dùng.
7. **Dùng nó.** Ở **Văn bản** (hoặc **Giọng nói**, **Âm thanh**), chọn endpoint của bạn
   làm **Nhà cung cấp**, rồi model của nó, và **Lưu**. Hoặc chọn nó cho một tính năng ở dòng
   **Model** của tính năng đó. Mọi ô chọn model chỉ liệt kê các model đã cài trên endpoint.
8. **Chạy thử.** Bấm **Chạy thử**. Câu trả lời đầu tiên sau một lúc không dùng sẽ lâu hơn: model
   được nạp trước.

### Chạy một model trên GPU

1. **Chuẩn bị nó cho GPU** ở **Model trên máy** (nút **▾** có GPU khi CPU là lựa chọn chính). Nhãn
   **GPU** bị mờ cho biết vì sao máy này không chạy được. Với GPU NVIDIA, runtime GPU đầu tiên tải
   thêm thư viện GPU, một lần.
2. **Bấm GPU** trên dòng của model trong thẻ ở **🔑 Key**, chọn model (cài nó ở đó trước nếu nó ghi
   **⬇ Tải về**), rồi **Lưu**.
   - Các dòng khác giữ chế độ của chúng: văn bản trên GPU và giọng nói trên CPU chạy song song.
   - Một model có thể được cài cho cả hai chế độ: tính năng chọn nó trên CPU và tính năng khác
     chọn nó trên GPU đều có bản của mình.
   - Trên dòng **GPU**, **■ Dừng GPU ngay** chỉ dùng được khi có model đang được nạp trên GPU, và dòng
     ghi đó là model nào (**Đang trên GPU: …**); nếu không, nút bị làm mờ và dòng ghi **GPU rảnh —
     không có gì được nạp**. Nút chỉ dừng các model trên GPU. **Tự dừng sau** đổi được bất cứ lúc nào
     với key tải về và gỡ được model, hoặc trên omnia-infer của chính máy này.

### Giải phóng dung lượng

- **Gỡ một model:** trong **🔑 Key**, mở danh sách model ở dòng của nó trên thẻ endpoint. Model đã
  cài có **🗑 Gỡ** ở bên phải dòng của nó: bấm vào đó (không phải tên model). Câu hỏi cho biết nó
  giải phóng bao nhiêu và mọi chỗ đang dùng nó, kèm chỗ đó sẽ chuyển về đâu (**Mặc định của Omnia**,
  hoặc **(chưa đặt)**). Đồng ý thì nó được gỡ; các chỗ đó chuyển về như đã nói, và thẻ báo lại.
- **Gỡ một runtime:** trên thẻ của một model ở **Model**, **Gỡ runtime** có **Gỡ runtime GPU** (hoặc CPU):
  mọi cỡ trên thẻ, và mọi model khác dùng cùng runtime, sẽ cần được chuẩn bị lại.

## Lưu ý

- **Chuẩn bị ở đây, cài trong 🔑 Key.** [Chuẩn bị](../glossary/README.vi.md#chuẩn-bị) là dựng những gì model cần để chạy; chính model được
  [cài](../glossary/README.vi.md#đã-cài-model) ([trọng số](../glossary/README.vi.md#trọng-số) được tải về) khi bạn chọn nó với **⬇ Tải về** trên thẻ và bấm **Lưu**. Model
  chưa chuẩn bị thì hiện **⬇ Chuẩn bị + Tải về** trên thẻ: **Lưu** sẽ chuẩn bị rồi tải nó về.
- **Gỡ một model là gỡ nó cho cả CPU và GPU.** Trọng số của nó là cùng các tệp cho cả hai.
- **Lần dùng đầu sẽ chậm.** Model đã cài được nạp khi có yêu cầu đầu tiên cần nó, và dừng sau một
  thời gian không dùng: yêu cầu kế tiếp phải đợi trong lúc nó được nạp lại.
- **Mỗi thẻ một key; server quyết định key đó được làm gì.** Thẻ ghi điều đó dưới các dòng:
  **Key này tải về và gỡ được model**, hoặc **Key này chỉ dùng được các model đã cài**. Key thứ hai
  liệt kê các model đã cài trên đó, không có **⬇ Tải về** và không có **🗑**: người quản trị của nó
  cài và gỡ model.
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
- **Nâng cấp từ bản trước?** Các model bạn đã chọn trước đây đều đã được cài: chúng ghi **Đã cài**,
  và không phải tải lại.
- **omnia-infer trên máy khác** là một endpoint bạn tự thêm. Với key tải về và gỡ được model, thẻ của
  nó cũng chuẩn bị được model ở đó, sau khi bạn xác nhận; nếu không, người quản trị máy đó chuẩn bị
  model ở phía họ. Xem [Model tự host](../local-server/README.md).
- **Tốc độ là của chính server đó,** cho máy của nó: cùng một model có thể nhanh trên server này và
  chậm trên server khác. Nó ghi **đã đo** khi server đã tự chạy thử một model loại đó.
- **Trên Mac, Qwen3 4B chạy GPU có thể chuyển sang một engine nhanh hơn** sau khi **Cập nhật**: nó
  trả lời nhiều câu cùng lúc, nhưng câu trả lời đầu tiên sau mỗi lần khởi động mất khoảng 25 giây
  thay vì 5, và thẻ của nó yêu cầu **Chuẩn bị** lại cho GPU (khoảng 520 MB, thêm 2,3 GB cho model).
  Chuẩn bị một lần là dùng tiếp được model trên GPU.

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
| Danh sách trên thẻ trống, hoặc thiếu một model | Runtime của nó chưa được chuẩn bị cho chế độ đó, và key này không chuẩn bị được: chuẩn bị nó ở **Model** (hoặc nhờ người quản trị server), rồi mở lại danh sách. |
| **Lưu** hỏi "Chuẩn bị … cho các model này?" | Bạn đã chọn một model mà server chưa có runtime. **OK** chuẩn bị nó ở đó, rồi tải model về; **Hủy** thì không gửi gì. |
| Một model không ghi tốc độ | Server cũ hơn, hoặc không biết GPU của nó: nó sẽ ghi khi đã tự đo. |
| "… chưa được chuẩn bị trên máy tính này" sau khi **Lưu** | Chuẩn bị nó ở **Model** cho chế độ đó, rồi tải lại. |
| Tính năng báo chưa thiết lập model văn bản (hay giọng nói) | Thêm nó trong **🔑 Key** nếu chưa thêm, rồi cài một model ở dòng model trên thẻ của nó và **Lưu**. |
| "Endpoint này chưa cài …" | Model đó đã bị gỡ, hoặc chưa từng được cài: cài nó trên thẻ của endpoint, hoặc chọn model khác. |
| "Model vẫn đang nạp" | Lần dùng đầu sau một lúc không dùng: nó vẫn đang được nạp. Hãy thử lại sau giây lát. |
| Thẻ báo omnia-infer chưa chạy | Bấm **Thử lại**. Nếu bạn đã bấm **Dừng**, bấm **Khởi động lại** trước. |
| Tải về lỗi hoặc dừng | Dòng dưới các dòng model nêu lý do. Chưa có gì thay đổi: chọn lại và **Lưu**. |
| Dòng **GPU** bị làm mờ | Không model nào của thẻ chạy trên GPU: không có gì để dừng. |
| Một chương trình khác hỏng sau khi bấm **Key mới** | Đưa cho nó key mới. |

## Ở đâu

- *Cài đặt: AI* → **[Model trên máy](../glossary/README.vi.md#model-trên-máy)** → **omnia-infer (chạy trên máy)**: **Cài**, **Địa chỉ** và
  **[API key](../glossary/README.vi.md#api-key)** kèm **Sao chép**, **Khởi động lại**, **Dừng**, **Key mới**, **Xem log**, **Gỡ cài đặt**.
- *Cài đặt: AI* → **Model trên máy** → **Model**: **[Chuẩn bị](../glossary/README.vi.md#chuẩn-bị)**, **Hủy**, **Thử lại**, **Cập nhật**,
  **Gỡ runtime**, các tab loại và các cỡ trên mỗi thẻ.
- *Cài đặt: AI* → **🔑 Key** → [endpoint](../glossary/README.vi.md#endpoint) bạn thêm cho nó → các dòng model, mỗi dòng có **CPU | GPU**:
  **⬇ Tải về** một model, **🗑 Gỡ** một model đã cài, rồi **Lưu**.
