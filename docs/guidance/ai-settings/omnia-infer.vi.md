# omnia-infer (chạy trên máy)

## Cách dùng

Chạy model ngôn ngữ và nhận dạng giọng nói ngay trên máy tính này, không cần tài khoản trên mạng hay key trả phí.

Bạn cài nó, chọn một model văn bản, rồi dùng nó làm Mặc định của Omnia.

1. **Cài.** *Cài đặt: AI* → **Runtime cục bộ** → **omnia-infer (chạy trên máy)** → **Cài**.
   - Khoảng 200 MB. Chưa tải model nào.
   - Nó được cài, tạo key và chạy ở chế độ CPU; dòng của nó hiện từng bước.
   - **Hủy** dừng việc cài và xóa những gì đã tải.

   ![Runtime cục bộ: omnia-infer (chạy trên máy), chưa cài, có nút Cài](images/o01-install.vi.png)

2. **Xem nó chạy.** Dòng ghi **Đang chạy**, kèm **Địa chỉ** và **API key** (bấm **Hiện**, rồi
   **Sao chép**). **🔑 Key** giờ có một endpoint tên **omnia-infer (local)**.

   ![omnia-infer (chạy trên máy) đang chạy: Địa chỉ, API key và các nút của nó](images/o02-running.vi.png)

3. **Chọn model.** **🔑 Key** → **omnia-infer (local)**. Mỗi dòng model (**Model văn bản**,
   **Model giọng nói**) là một danh sách, có **CPU | GPU** bên cạnh.
   - Bấm **CPU** hay **GPU** trên dòng trước: danh sách hiện model của chế độ đó.
   - **Khuyên dùng** đứng trước, rồi **Cũng chạy được (chậm, hoặc có thể không đủ bộ nhớ)**.
   - Mỗi model ghi dung lượng và **đã tải** hay **chưa tải**.
   - Chọn một model rồi xác nhận: dòng dưới các dòng model ghi bước, phần trăm và tệp, kèm **Hủy**.
   - Khi chưa chọn gì, thẻ ghi **Chưa chọn model nào — hãy chọn ở từng dòng.**

   ![Thẻ omnia-infer (local): mỗi dòng model có CPU hay GPU, model đang phục vụ, và một lượt tải đang chạy](images/o03-models.vi.png)

4. **Dùng nó.** Ở **Văn bản** (hoặc **Nhận dạng giọng nói**), chọn **omnia-infer (local)** làm
   **Nhà cung cấp**, rồi model của nó, và **Lưu**. Hoặc chọn nó cho một tính năng ở dòng **Model** của
   tính năng đó.
5. **Chạy thử.** Bấm **Chạy thử**. Câu trả lời đầu mất vài giây trong lúc model được nạp.

### Chạy một model trên GPU

1. **Bấm GPU** trên dòng của model đó.
   - Nút bị mờ, kèm "GPU: không hỗ trợ —" và lý do, khi máy này không dùng được GPU.
   - Chế độ không hỗ trợ thì không cài gì cho nó, và không thử cách nào khác.
2. **Xác nhận.** Chính model đó chuyển sang GPU; nếu danh sách GPU không có nó, câu hỏi nêu model mặc
   định của chế độ đó để thay.
3. **Chờ tải xong.** Với GPU NVIDIA, lần thiết lập GPU đầu tiên tải thêm khoảng 1,3 GB thư viện CUDA,
   một lần. Trên Mac, nhận dạng giọng nói vẫn chạy trên CPU.
4. **Các dòng khác giữ chế độ của chúng.** Văn bản trên GPU và giọng nói trên CPU chạy song song.
   - Dòng **GPU** (**■ Dừng GPU ngay**, **Tự dừng sau**) chỉ dùng được khi có model của thẻ chạy trên
     GPU; nếu không, nó bị làm mờ. **■ Dừng GPU ngay** chỉ dừng các model trên GPU.

## Lưu ý

- **Nó chạy cùng Anki.** Nó tự khởi động ở chế độ nền khi Anki mở và dừng khi Anki đóng. **Dừng** giữ
  nó dừng cho tới khi bạn bấm **Khởi động lại**.
- **Chỉ máy này kết nối được tới nó,** và mỗi yêu cầu cần key của nó.
- **Chương trình khác cũng dùng được** với **Địa chỉ** và **API key** đang hiện.
- **Key mới thay key cũ.** Chương trình đang dùng key cũ cần key mới.
- **Gỡ cài đặt là xóa nó,** cùng engine và model. Endpoint vẫn ở **🔑 Key**, ghi "chưa cài".
- **Bản cài omnia-llm được tự chuyển sang,** giữ model và key.
- **omnia-infer trên máy khác** là một endpoint bạn tự thêm: xem
  [Model tự host](../local-server/README.md).

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Việc cài dừng giữa chừng với một lỗi | Dòng của nó nêu bước và lý do. Kiểm tra có mạng và còn khoảng 1 GB trống, rồi **Cài** lại. |
| Dòng ghi **Lỗi** | **Xem log** cho biết lý do. Trên Windows, phần mềm diệt virus có thể chặn engine: cho phép nó, rồi **Khởi động lại**. |
| Tính năng báo chưa thiết lập model văn bản (hay giọng nói) | Chọn một model: **🔑 Key** → thẻ của nó → dòng của model đó. |
| Thẻ báo omnia-infer chưa chạy | Bấm **Thử lại**. Nếu bạn đã bấm **Dừng**, bấm **Khởi động lại** trước. |
| "omnia-infer đang dừng — hãy bấm Khởi động lại" | Bấm **Khởi động lại** trên dòng của nó ở **Runtime cục bộ**. |
| Tải model lỗi hoặc dừng | Dòng tiến độ nêu lý do (ổ đầy thì ghi cần bao nhiêu). Chưa có gì thay đổi: chọn lại, hoặc chọn model nhỏ hơn. |
| Chế độ GPU không còn chạy | Thẻ của nó ở **🔑 Key** báo điều đó. Bấm **CPU** trên dòng của model. |
| Dòng **GPU** bị làm mờ | Không model nào của thẻ chạy trên GPU: không có gì để dừng. |
| Một chương trình khác hỏng sau khi bấm **Key mới** | Đưa cho nó key mới. |

## Ở đâu

- *Cài đặt: AI* → **Runtime cục bộ** → **omnia-infer (chạy trên máy)**: **Cài**, **Khởi động lại**,
  **Dừng**, **Key mới**, **Xem log**, **Gỡ cài đặt**.
- *Cài đặt: AI* → **🔑 Key** → **omnia-infer (local)** → các dòng model, mỗi dòng có **CPU | GPU**.
