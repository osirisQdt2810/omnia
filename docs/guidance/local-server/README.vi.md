# Model tự host

## Cách dùng

Dùng model trên một máy bạn tự chạy, thay cho dịch vụ trả phí.

- Với Omnia, server như vậy là một endpoint: một địa chỉ, một key và các model nó phục vụ.
- Dễ nhất là omnia-infer ngay trên máy này: xem [omnia-infer](../ai-settings/omnia-infer.md).
- Server nào nói chuẩn API của OpenAI cũng dùng được: Ollama, LM Studio, server của llama.cpp, vLLM.

Bạn kết nối tới một server mà ai đó đã đưa bạn địa chỉ và key.

1. **Thêm endpoint.** *Cài đặt: AI* → **🔑 Key** → gõ một cái tên bên dưới các thẻ → **Thêm endpoint**.

   ![🔑 Key: một cái tên gõ cạnh nút Thêm endpoint](images/01-add.vi.png)

2. **Điền thẻ của nó.** **Base URL** là địa chỉ, kết thúc bằng `/v1` (chẳng hạn
   `http://<server>:8000/v1`). **API key** là key. Bấm **Lưu**.
   - **Model văn bản**, **Model ảnh** và **Model giọng nói** sẽ liệt kê những gì server phục vụ.
   - Để danh sách ở **(chưa đặt)** khi server không có model loại đó.
   - Server không dùng key thì gõ gì vào **API key** cũng được.

   ![Thẻ của endpoint: Base URL, API key và các danh sách model](images/02-card.vi.png)

3. **Dùng nó.** Ở **Văn bản**, chọn **Nhà cung cấp** `remote::<endpoint của bạn>`, rồi **Model**, và
   **Lưu**. Hoặc chỉ cho một tính năng dùng: dòng **Model** của nó → **Remote (một endpoint)** → endpoint
   của bạn.
4. **Chạy thử.** Bấm **Chạy thử**. Câu trả lời đầu có thể mất một hai phút trong lúc model khởi động.

### Đổi model của một server omnia-infer

1. **Xin một admin key** từ người chạy server.
2. **Dán nó** vào **Admin key (không bắt buộc)** trên thẻ, rồi bấm **Lưu**.
3. **Chọn ở Model & chế độ.** Chọn **CPU** hay **GPU**, một **Model văn bản** và một **Model giọng nói**.
   Thẻ hiện tiến độ tải, kèm **Hủy**.
   - Không có admin key thì dòng này chỉ để xem: "Key này không đổi được server".
   - Dòng **GPU** giải phóng GPU (**■ Dừng GPU ngay**) hoặc đặt **Tự dừng sau** N phút.

   ![Model & chế độ trên thẻ endpoint: CPU hay GPU, các model, và một lượt tải đang chạy](images/05-models-mode.vi.png)

## Lưu ý

- **Key chính là quyền truy cập.** Giữ nó cho riêng bạn; mỗi người nên có key riêng.
- **Admin key đổi server cho mọi người.** Chỉ kết nối tới server như vậy qua Tailscale hoặc đường hầm
  SSH, không bao giờ qua địa chỉ công khai.
- **Endpoint thuộc từng máy; lựa chọn thì được đồng bộ.** Thêm endpoint trên mỗi máy dùng nó.
- **Thẻ Self-hosted cũ giờ là một endpoint** tên **Self-hosted**, cùng địa chỉ, key và model.
- **Server chạy theo tệp cấu hình viết tay thì model chỉ để xem.** Chúng được đổi trong tệp đó.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *invalid or missing API key* (401) | Key sai hoặc đã bị thu hồi. Xin key mới. |
| *too many wrong tokens* (429) | Có quá nhiều key sai từ địa chỉ của bạn. Đợi 15 phút. |
| *no device has … free* (503) | Mọi GPU trên server đang bận. Thử lại sau. |
| Câu trả lời đầu mất một hai phút | Model đang khởi động. Các câu sau sẽ nhanh. |
| Danh sách model báo không tải được | Kiểm tra **Base URL** và **API key**, bấm **Lưu**, hoặc chọn **Thử lại** trong danh sách. |
| Field ảnh lỗi nhưng văn bản vẫn chạy | Server không có model ảnh. Chọn một model ở **Model ảnh**, hoặc dùng nhà cung cấp khác. |
| *no text model is set up on this server yet* (501) | Với omnia-infer, chọn model ở **Model & chế độ** (cần admin key), hoặc hỏi người chạy server. |
| **Model & chế độ** đòi admin key | Key của bạn dùng được server nhưng không đổi được nó. Xem *Đổi model của một server omnia-infer*. |

## Ở đâu

- *Cài đặt: AI* → **🔑 Key** → **Thêm endpoint**.
- Chạy omnia-infer trên server: [Mac](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/apple.md),
  [Windows](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/windows.md),
  [NVIDIA](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/nvidia.md),
  [AMD](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/rocm.md),
  [CPU](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/cpu.md).
- Đổi hoặc thêm model cho server: [hướng dẫn model của omnia-infer](https://github.com/osirisQdt2810/omnia-infer/blob/main/docs/guidance/models.md).
- Tự viết server: [the server contract](server-contract.md) (tiếng Anh).
