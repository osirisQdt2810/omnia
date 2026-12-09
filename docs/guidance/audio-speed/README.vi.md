# Audio Speed

## Cách dùng

Audio Speed phát audio của thẻ nhanh hơn hoặc chậm hơn bằng một phím. Mặt trước và mặt sau giữ tốc
độ riêng.

Bạn ôn một deck luyện nghe có câu ví dụ đọc quá nhanh:

1. **Bật tính năng.** Trang của nó hiện **Tốc độ (mặt trước)** và **Tốc độ (mặt sau)** hiện tại.
   Mỗi lần nhấn dời tốc độ một **Bước** (`0.1`), trong khoảng **Tốc độ tối thiểu** tới **Tốc độ tối
   đa**.

   ![Trang của Audio Speed: Tốc độ (mặt trước), Tốc độ (mặt sau), Bước, Tốc độ tối thiểu và Tốc độ tối đa](images/01-pane.vi.png)
2. **Làm chậm mặt sau.** Ở mặt sau của thẻ, nhấn `Shift+[` hai lần. Thông báo hiện
   *Tốc độ âm thanh 0.8× (mặt sau)*.

   | Nhấn | Để |
   |---|---|
   | `]` / `[` | cả hai mặt nhanh hơn / chậm hơn một bước |
   | `Alt+]` / `Alt+[` | chỉ đổi mặt trước |
   | `Shift+]` / `Shift+[` | chỉ đổi mặt sau |
   | `Ctrl+]` | đưa cả hai mặt về `1×` |

   - Trên macOS, `Ctrl` là **Cmd**, còn `Alt` là **Option**.
   - Tắt **Hiện thông báo** thì thông báo không hiện nữa.

   ![Mặt sau của thẻ, với thông báo "Audio speed 0.8× (back)"](images/02-tooltip-back.png)
3. **Tăng cả hai mặt.** Nhấn `]` một lần. Cả hai mặt dời một bước và giữ nguyên chênh lệch: thông
   báo hiện *Tốc độ âm thanh — mặt trước 1.1×, mặt sau 0.9×*.
   - `Ctrl+]` đưa cả hai về `1×`.
   - Khi **Nhớ tốc độ** đang bật, tốc độ vẫn còn nguyên ở lần mở Anki sau.

   ![Thông báo "Audio speed — front 1.1×, back 0.9×"](images/03-tooltip-both.png)

## Lưu ý

- **Một add-on khác dùng cùng phím** (thường là add-on chỉnh tốc độ âm thanh cũ): Omnia báo tên phím
  khi bật Audio Speed, và phím đó không có tác dụng. Gỡ add-on kia, hoặc nhấn **Đổi…** bên cạnh phím
  tắt trên trang của Audio Speed.
- **Đoạn `[sound:]`** chỉ đổi tốc độ khi Anki phát âm thanh qua mpv. Audio do [template](../glossary/README.vi.md#card-template) tự phát thì
  luôn đổi được.
- **Nhớ tốc độ** tắt: mỗi lần mở Anki đều bắt đầu ở tốc độ đặt trên trang Audio Speed (loại
  ghi chú có tốc độ riêng thì bắt đầu ở tốc độ đó); phím tắt chỉ đổi tốc độ trong phiên đó.
- **Video trên Windows** giữ ở `1×`: nó được phát bằng một chương trình riêng.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *"… đã được dùng cho …"* khi bật Audio Speed, và phím đó không có tác dụng | Một add-on khác đang giữ phím đó. Gỡ nó (*Tools → Add-ons*) hoặc chọn phím khác trên trang của Audio Speed. |
| `Alt+]` hoặc `Alt+[` không có tác dụng | Bố cục bàn phím của bạn không gửi được tổ hợp đó. Chọn phím khác cho hai phím tắt chỉ đổi mặt trước. |
| Thông báo có thêm *(chỉ âm thanh HTML — mpv không phải trình phát đang dùng)* | Ở máy này Anki không phát âm thanh qua mpv. Audio của [template](../glossary/README.vi.md#card-template) vẫn đổi tốc độ; đoạn `[sound:]` giữ ở `1×`. |
| Video vẫn ở `1×` trên Windows | Bình thường: tốc độ không với tới trình phát video. Audio không bị ảnh hưởng. |
| Nhấn phím tắt mà không nghe khác gì | Phím đó đổi mặt còn lại (thông báo ghi *(mặt trước)* hoặc *(mặt sau)*). Bạn nghe thấy sau khi thẻ lật. |
| Về lại tốc độ của trang sau khi khởi động lại Anki | **Nhớ tốc độ** đang tắt: bật nó lên để giữ tốc độ phím tắt đã đặt. |
| Một mặt về lại tốc độ của trang sau khi khởi động lại, dù **Nhớ tốc độ** đang bật | Loại ghi chú của thẻ đó chỉ có tốc độ riêng cho mặt kia, nên phím tắt ở mặt này chỉ giữ trong phiên đó. Muốn giữ lại, hãy đặt tốc độ riêng cho cả hai mặt của loại ghi chú đó (**Note types** trên trang Audio Speed). |

## Ở đâu

- *Tools → Omnia* → **Audio Speed**, trong mục **Ôn tập**: công tắc, tốc độ và phím tắt.
- **Note type** cạnh **Hướng dẫn** trên trang đó: tốc độ [riêng của một note type](../glossary/README.vi.md#cài-đặt-theo-note-type).
- Menu **Tools** của Anki, khi tính năng đang bật: bảy mục *Omnia · Âm thanh: …*, mỗi mục một phím tắt.
