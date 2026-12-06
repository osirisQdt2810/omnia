# Kokoro voices

## Cách dùng

Giọng tiếng Anh tự nhiên cho audio của Smart Notes, tạo ngay trên máy tính của bạn.

- Không cần tài khoản hay key. Thiết lập xong là chạy không cần mạng.
- Có giọng Mỹ và giọng Anh.

Bạn cho field audio của một note type từ vựng một giọng Kokoro.

1. **Cài runtime.** *Cài đặt: AI* → **Runtime cục bộ** → bật
   **Kokoro (giọng Anh neural, chạy trên máy)**.
   - Khoảng 1,5 GB trên macOS và Windows; khoảng 6 GB trên Linux.
   - Máy chưa có Python 3.10–3.12 sẽ nhận thêm bản Python 3.12 riêng của Omnia (25–70 MB, một lần).

   ![Runtime cục bộ: công tắc Kokoro (giọng Anh neural, chạy trên máy)](images/01-runtime.vi.png)

2. **Chọn nó cho một field âm thanh.** Trong **Field** của Smart Notes, đặt **Nhà cung cấp** của dòng
   âm thanh là `kokoro` và chọn **Giọng**.
   - `af_heart` là mặc định. Chữ đầu là giọng vùng (`a` Mỹ, `b` Anh), chữ thứ hai là người đọc
     (`f` nữ, `m` nam).
   - **Giọng ngẫu nhiên (Tiếng Anh)** cho mỗi note một giọng; note giữ nguyên giọng của nó.
   - Ô tốc độ bên dưới chỉnh từ 0.5× tới 2×.

   ![Smart Notes: một dòng âm thanh với Nhà cung cấp kokoro và Giọng của nó](images/02-row.vi.png)

3. **Tạo một lần.** Audio đầu tiên tải model giọng, khoảng 330 MB, có hiện tiến độ.
   - **Hủy** chỉ thôi chờ; việc tải vẫn tiếp tục, và lần sau dùng luôn bản đã tải.
   - Các lần sau chỉ mất vài giây, không cần mạng.
4. **Dùng cho mọi field tiếng Anh (không bắt buộc).** *Cài đặt: AI* → **Âm thanh** → **Chọn giọng…** →
   chọn một giọng Kokoro ở dòng **Tiếng Anh**. Field âm thanh để ở **Tự nhận diện** sẽ đọc tiếng Anh bằng
   giọng đó.

## Lưu ý

- **Chỉ tiếng Anh.** Ngôn ngữ khác hãy dùng `edge_tts`, `google_translate`, `piper` hoặc `viettts`.
- **Trên Windows chỉ chạy bằng CPU,** kể cả khi có card đồ họa.
- **Mỗi lần một note.** Chạy hàng loạt nhiều field âm thanh sẽ xong lần lượt từng field.
- **Tắt runtime là gỡ nó,** cùng model giọng.
- **Server Kokoro trên máy khác:** đặt địa chỉ của nó, kết thúc bằng `/v1`, làm `base_url` trong mục
  `[tts.kokoro]` của `providers.toml`. Khi đó máy này không cài gì.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *Kokoro (giọng Anh neural, chạy trên máy) chưa được cài — hãy bật nó trong … Runtime cục bộ* | Làm bước 1. |
| *kokoro: needs Python >= 3.10 and < 3.13, but no suitable interpreter was found* | Cài Python 3.12 từ python.org, khởi động lại Anki, rồi bật lại runtime. |
| Cài lỗi với một thông báo của pip | Kiểm tra mạng và giải phóng vài GB ổ đĩa, rồi tắt và bật lại runtime. |
| *Kokoro could not prepare its voice model: could not download …* | Lần tải đầu bị lỗi. Kiểm tra mạng rồi tạo lại. |
| *… did not match its pinned size and checksum and was removed* | Tệp tải về bị hỏng. Tạo lại. |
| *Kokoro voice … is not an English voice* | Chọn một giọng trong danh sách **Giọng**. |
| *… Is the Kokoro server reachable at …?* | Đang đặt `base_url`: hãy chạy server đó, hoặc xóa `base_url` để dùng runtime trên máy này. |
| Audio đầu tiên của một phiên bị chậm | Bình thường: model được nạp một lần mỗi phiên Anki. |

## Ở đâu

- Cài: *Cài đặt: AI* → **Runtime cục bộ** → **Kokoro (giọng Anh neural, chạy trên máy)**.
- Dùng: Smart Notes → **Field** → **Nhà cung cấp** và **Giọng** của một dòng âm thanh.
- Tiếng Anh cho Tự nhận diện: *Cài đặt: AI* → **Âm thanh** → **Chọn giọng…**.
