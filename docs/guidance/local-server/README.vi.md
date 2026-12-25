# Model tự host

## Cách dùng

Dùng model trên một máy bạn tự chạy, thay cho dịch vụ trả phí.

- Với Omnia, server như vậy là một [endpoint](../glossary/README.vi.md#endpoint): một địa chỉ, một key và các model nó có.
- Dễ nhất là [omnia-infer](../glossary/README.vi.md#omnia-infer) ngay trên máy này: xem [omnia-infer](../ai-settings/omnia-infer.md).
  [Trọng số](../glossary/README.vi.md#trọng-số) model nó đã tải được giữ trong thư mục `user_files/models` của add-on.
- Server nào nói chuẩn API của OpenAI cũng dùng được: Ollama, LM Studio, server của llama.cpp, vLLM.

Bạn kết nối tới một server mà ai đó đã đưa bạn địa chỉ và key.

1. **Thêm endpoint.** *Cài đặt: AI* → **🔑 Key** → gõ một cái tên bên dưới các thẻ → **Thêm endpoint**.

   ![🔑 Key: một cái tên gõ cạnh nút Thêm endpoint](images/01-add.vi.png)

2. **Điền thẻ của nó.** **Base URL** là địa chỉ, kết thúc bằng `/v1` (chẳng hạn
   `http://<server>:8000/v1`). **[API key](../glossary/README.vi.md#api-key)** là key. Bấm **Lưu**.
   - **Model văn bản**, **Model ảnh**, **Model giọng nói**, **Model âm thanh**, **Model nhúng
     câu (sentence embedding)**, **Model đọc chữ trong ảnh** và **Model nhận biết giọng nói** sẽ liệt kê các model server có.
   - Với omnia-infer, mỗi danh sách có các model [đã cài](../glossary/README.vi.md#đã-cài-model) trên đó cho một chế độ, có
     **CPU | GPU** bên cạnh và dung lượng từng model. Nếu server cho key của bạn tải model về thì
     danh sách còn có các model bạn cài được ở đó, mỗi cái có nút **⬇ Tải về** và dung lượng.
   - Để danh sách ở **(chưa đặt)** khi server không có model loại đó.
   - Server không dùng key thì gõ gì vào **API key** cũng được.
   - Nếu đó là omnia-infer của máy này (địa chỉ lấy từ **[Model trên máy](../glossary/README.vi.md#model-trên-máy)**), thẻ ghi
     **Đây là omnia-infer trên máy tính này**.

   ![Thẻ của endpoint: Base URL, API key và các danh sách model](images/02-card.vi.png)

3. **Dùng nó.** Ở **Văn bản**, chọn endpoint của bạn làm **[Nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp)** (bằng tên riêng của nó —
   endpoint của bạn đứng đầu danh sách), rồi **Model**, và **Lưu**. Hoặc chỉ cho một tính năng dùng:
   dòng **Model** của nó → endpoint của bạn.
4. **Chạy thử.** Bấm **Chạy thử**. Câu trả lời đầu có thể mất một hai phút trong lúc model khởi động.

### Cài hoặc gỡ model của một server omnia-infer

1. **Xem key của bạn làm được gì.** Mỗi thẻ có một key, là **API key** của nó, và server quyết
   định key đó được làm gì. Thẻ ghi điều đó dưới các dòng: **Key này tải về và gỡ được model**, hoặc
   **Key này chỉ dùng được các model đã cài**. Với trường hợp sau, xin người chạy server một key
   được phép, dán nó vào **API key**, rồi bấm **Lưu**.
2. **Cài: bấm ⬇ Tải về trên model.** Bấm **CPU** hay **GPU** trên dòng, mở danh sách, rồi bấm
   **⬇ Tải về** ở bên phải model (dung lượng ghi là toàn bộ; **ⓘ** cho biết runtime và trọng số). Khi
   server phải cài runtime của model trước, Omnia hỏi bạn một lần, nêu server, chế độ và dung lượng.
   Thanh dưới dòng hiện tiến độ, kèm **Hủy**. Cài xong, dòng đó dùng model này, và model có trong
   mọi danh sách dùng nó.
   - Mỗi dòng giữ chế độ riêng: ví dụ văn bản trên GPU, giọng nói trên CPU.
   - Model được cài theo từng chế độ: nó được tải về cho chế độ dòng đang hiện.
   - Model được nạp khi một yêu cầu cần nó lần đầu, nên câu trả lời đầu chậm; server gỡ nạp nó sau
     một lúc không dùng.
   - Dòng **GPU** giải phóng GPU (**■ Dừng GPU ngay**) hoặc đặt **Tự dừng sau** N phút. Nó bị làm mờ
     khi không có gì được nạp trên GPU.
3. **Gỡ: bấm 🗑 Gỡ trên dòng của model trong danh sách đang mở.** Nó gỡ model khỏi chế độ của dòng.
   Omnia hỏi trước, nêu phần được giải phóng (model, runtime của nó khi không model nào khác đã cài
   dùng nó, hoặc không gì khi chế độ kia vẫn dùng tệp của nó) và, khi model rời chế độ cuối cùng,
   từng chỗ đang dùng model và chỗ đó sẽ thành gì (mặc định của Omnia, hoặc không có). Sau đó thẻ
   ghi dung lượng đã giải phóng.

   Với key chỉ dùng được các model đã cài, danh sách chỉ có các model đã cài trên server, không có
   **⬇ Tải về** và không có **🗑 Gỡ**.

   ![Thẻ của endpoint: mỗi dòng model có CPU hay GPU, các model đã cài, và một lượt tải đang chạy](images/05-model-rows.vi.png)

### Nên cài model giọng nói nào

Trên omnia-infer 1.2 trở lên, máy Mac chip Apple Silicon chạy được thêm nhiều model giọng nói.
Lựa chọn tốt nhất, đo trên một máy Mac 16 GB:

| Dùng cho | Cài | Vì sao |
|---|---|---|
| Voice Answer (câu trả lời ngắn) | `whisper-small.en` trên **GPU** | nghe một từ đơn lẻ tốt nhất khi Omnia cho nó biết đáp án, trong chưa tới nửa giây |
| Trả lời bằng cả câu, hoặc bằng một ngôn ngữ châu Âu | `parakeet-tdt-0.6b-v3` trên **CPU** | đúng mọi câu, rất nhanh; nó không dùng đáp án |
| Chế độ **Âm** của Kiểm tra phát âm, và **Cách chấm điểm** Theo âm của Voice Answer | `wav2vec2-phonemes-large` trên **CPU** | nghe âm thay vì nghe từ: tải nó về từ danh sách **Model giọng nói** trên thẻ (nó không bao giờ là model giọng nói), rồi chọn nó làm **Model nghe âm** trong phần kiểm tra, hoặc làm **Model chấm điểm** của Voice Answer với **Cách chấm điểm** Theo âm (omnia-infer 1.4 trở lên) |
| Máy Mac 8 GB | `distil-whisper-small.en` trên **CPU** | chưa tới 1 GB |

Tất cả đều chạy cùng lúc được trên máy Mac 16 GB. Chỉ các model Whisper (và
`distil-whisper-small.en`) dùng đáp án: Omnia chỉ gửi đáp án cho những model đó.

## Lưu ý

- **Key chính là quyền truy cập.** Giữ nó cho riêng bạn; mỗi người nên có key riêng.
- **Key tải về và gỡ được model sẽ đổi server cho mọi người.** Chỉ kết nối tới server như vậy qua
  Tailscale hoặc đường hầm SSH, không bao giờ qua địa chỉ công khai.
- **Endpoint thuộc từng máy; lựa chọn thì được đồng bộ.** Thêm [endpoint](../glossary/README.vi.md#endpoint) trên mỗi máy dùng nó.
- **Thẻ Self-hosted cũ giờ là một endpoint** tên **Self-hosted**, cùng địa chỉ, key và model.
- **Server chạy theo tệp cấu hình viết tay thì model chỉ để xem.** Chúng được đổi trong tệp đó.
- **Omnia cần omnia-infer 0.8 trở lên.** Server cũ hơn báo điều đó trên thẻ và không được dùng.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *invalid or missing API key* (401) | Key sai hoặc đã bị thu hồi. Xin key mới. |
| *too many wrong tokens* (429) | Có quá nhiều key sai từ địa chỉ của bạn. Đợi 15 phút. |
| *no device has … free* (503) | Mọi GPU trên server đang bận. Thử lại sau. |
| Câu trả lời đầu mất một hai phút | Model đang khởi động. Các câu sau sẽ nhanh. |
| Danh sách model báo không tải được | Kiểm tra **Base URL** và **[API key](../glossary/README.vi.md#api-key)**, bấm **Lưu**, hoặc mở lại danh sách (mỗi lần mở, danh sách hỏi lại). |
| [Field](../glossary/README.vi.md#field) ảnh lỗi nhưng văn bản vẫn chạy | Server không có model ảnh. Chọn một model ở **Model ảnh**, hoặc dùng [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) khác. |
| *no text model is set up on this server yet* (501) | Với [omnia-infer](../glossary/README.vi.md#omnia-infer), tải một model về ở dòng **Model văn bản** trên thẻ (cần key tải được model), hoặc hỏi người chạy server. |
| "Endpoint này chưa cài …" | Model đã bị gỡ khỏi server. Chọn model khác, hoặc cài lại nó trên thẻ. |
| "… chưa được [chuẩn bị](../glossary/README.vi.md#chuẩn-bị) trên server này: người quản trị server sẽ chuẩn bị model ở phía server" | Nhờ người chạy server cài model đó, hoặc chọn một model danh sách có sẵn. |
| "Server này chưa liệt kê model nào bạn dùng được" | Người quản trị chưa cài model nào bạn dùng được. Hãy nhờ họ. |
| "omnia-infer trên server này đã cũ: Omnia cần omnia-infer 0.8 trở lên" | Nhờ người chạy server cập nhật omnia-infer. |
| Thẻ ghi **Key này chỉ dùng được các model đã cài** | Server cho key của bạn dùng model nhưng không đổi được chúng. Xem *Cài hoặc gỡ model của một server omnia-infer*. |
| Thẻ ghi **Chưa cài model nào** | Server chưa cài model nào. Cài ở từng dòng (cần key tải được model), hoặc nhờ người quản trị của nó. |

## Ở đâu

- *Cài đặt: AI* → **🔑 Key** → **Thêm endpoint**.
- Chạy [omnia-infer](../glossary/README.vi.md#omnia-infer) trên server: [Mac](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/apple.md),
  [Windows](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/windows.md),
  [NVIDIA](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/nvidia.md),
  [AMD](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/rocm.md),
  [CPU](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/cpu.md).
- Đổi hoặc thêm model cho server: [hướng dẫn model của omnia-infer](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/models.md).
- Tự viết server: [the server contract](server-contract.md) (tiếng Anh).
