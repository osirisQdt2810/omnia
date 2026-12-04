# Audio Speed

Audio Speed giúp bạn phát âm thanh của thẻ nhanh hơn hoặc chậm hơn bằng phím tắt, với tốc độ riêng
cho mặt trước và mặt sau.

![Trang của Audio Speed trong cài đặt của Omnia: tốc độ, cách hoạt động và bảy phím tắt](images/settings-pane.png)

## Tác dụng

- **Nhanh hơn hay chậm hơn, ngay từ bàn phím.** Mỗi lần nhấn dời tốc độ một bước, và một thông báo
  nhỏ hiện tốc độ mới.
- **Mỗi mặt một tốc độ.** Một từ gợi ý ngắn và một câu ví dụ dài hiếm khi cần cùng một tốc độ, nên mặt
  trước và mặt sau giữ tốc độ riêng.
- **Dùng được cho mọi âm thanh của thẻ.** Tính năng này dùng được cho đoạn `[sound:]` và cả âm thanh
  do card template tự phát, và tốc độ bạn chọn vẫn còn nguyên ở lần mở Anki sau.

## Ở đâu

- *Tools → Omnia* → **Audio Speed** ở thanh bên, trong mục **Ôn tập**. Công tắc ở góc trên bên phải trang của nó, các cài đặt nằm bên dưới.
- Khi tính năng đang bật, menu **Tools** của Anki có bảy mục tên *Omnia · Âm thanh: …*, mỗi mục ứng
  với một phím tắt. Bạn dùng các phím tắt này trong lúc ôn.

## Cách dùng

1. Bắt đầu ôn một deck có thẻ chứa âm thanh.
2. Nhấn một phím tắt:

   | Nhấn | Để |
   |---|---|
   | `]` / `[` | cả hai mặt nhanh hơn / chậm hơn một bước (`0.1×`) |
   | `Alt+]` / `Alt+[` | chỉ đổi mặt trước |
   | `Shift+]` / `Shift+[` | chỉ đổi mặt sau |
   | `Ctrl+]` | đưa cả hai mặt về `1×` |

3. Một thông báo nhỏ hiện tốc độ mới, ví dụ *Tốc độ âm thanh 1.2×*; khi chỉ đổi một mặt, thông báo
   ghi rõ mặt nào: *Tốc độ âm thanh 0.8× (mặt sau)*.

- Trên macOS, `Ctrl` trong các phím tắt này là phím **Cmd**, còn `Alt` là **Option**.
- Bạn có thể đổi tốc độ mặt sau ngay khi mặt trước đang hiện: tốc độ mới được giữ lại và bạn sẽ nghe
  thấy khi thẻ lật sang.
- `]` và `[` dời cả hai mặt cùng một bước, nên chênh lệch bạn đã đặt giữa hai mặt vẫn được giữ.

### Ví dụ

Giả sử mặt trước của thẻ phát một từ, còn mặt sau phát một câu ví dụ dài, khó nghe kịp. Làm
chậm mặt sau, tăng cả hai mặt thêm một bước, rồi đưa chúng về bình thường:

| Bạn nhấn | Mặt trước | Mặt sau | Thông báo |
|---|---|---|---|
| `Shift+[` hai lần | 1× | 0.8× | *Tốc độ âm thanh 0.8× (mặt sau)* |
| `]` một lần | 1.1× | 0.9× | *Tốc độ âm thanh — mặt trước 1.1×, mặt sau 0.9×* |
| `Ctrl+]` | 1× | 1× | *Tốc độ âm thanh 1×* |

## Lưu ý

> **⚠ Trước khi dựa vào một phím tắt**
>
> - Nếu một add-on khác đang giữ một phím (thường là một add-on chỉnh tốc độ âm thanh cũ), Omnia báo
>   cho bạn khi bật Audio Speed, và phím đó không có tác dụng: gỡ add-on kia hoặc chọn phím khác.
> - Đoạn `[sound:]` chỉ đổi tốc độ khi Anki phát âm thanh qua mpv; âm thanh do template tự phát thì
>   luôn đổi được.
> - Khi **Nhớ tốc độ** tắt, mỗi lần mở Anki đều bắt đầu ở `1×`.

## Cài đặt

Các cài đặt được xếp theo nhóm **Tốc độ**, **Cách hoạt động** và **Phím tắt**.

| Cài đặt | Tác dụng |
|---|---|
| **Tốc độ (mặt trước)** / **Tốc độ (mặt sau)** | Tốc độ hiện tại của mặt trước và mặt sau. Các phím tắt ghi giá trị vào đây. |
| **Bước** | Mỗi lần nhấn đổi tốc độ bao nhiêu, từ `0.05` tới `1` (mặc định `0.1`). |
| **Tốc độ tối thiểu** / **Tốc độ tối đa** | Chậm nhất và nhanh nhất mà phím tắt có thể đưa tới (mặc định `0.5` và `3.0`). |
| **Nhớ tốc độ** | Bật: tốc độ được giữ qua các phiên học và đồng bộ cùng bộ sưu tập của bạn. Tắt: mỗi lần mở Anki đều bắt đầu ở `1×`. |
| **Hiện thông báo** | Hiện tốc độ mới mỗi khi phím tắt đổi nó. |
| Bảy phím tắt | Một phím hoặc tổ hợp phím bất kỳ, như `]` hay `Ctrl+Up`. Muốn đổi, nhấn **Đổi…** bên cạnh, rồi nhấn tổ hợp phím; **Esc** để hủy, **Backspace** để bỏ gán. **✕** để thao tác đó không có phím tắt. Nếu một mục menu khác đã dùng tổ hợp đó, bạn sẽ được báo tên, và vẫn có thể giữ nó. Hãy đổi nếu bố cục bàn phím của bạn không gõ được phím đó. |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Thông báo *"… đã được dùng cho …"* khi bật Audio Speed, và phím đó không có tác dụng | Một add-on khác đang giữ cùng phím, thường là một add-on chỉnh tốc độ âm thanh cũ. Gỡ add-on đó (*Tools → Add-ons*) hoặc chọn phím khác trên trang của Audio Speed. |
| `Alt+]` hoặc `Alt+[` không có tác dụng | Bố cục bàn phím của bạn không gửi được tổ hợp đó. Chọn phím khác cho hai phím tắt chỉ đổi mặt trước. |
| Thông báo có thêm *(chỉ âm thanh HTML — mpv không phải trình phát đang dùng)* | Trên máy tính này Anki không phát âm thanh qua mpv. Âm thanh do template tự phát vẫn đổi tốc độ; đoạn `[sound:]` giữ ở `1×`. |
| Một đoạn video vẫn ở `1×` trên Windows | Video được phát bằng một chương trình riêng mà tốc độ không với tới được. File âm thanh thì không bị ảnh hưởng. |
| Nhấn phím tắt mà không nghe khác gì | Phím đó đổi tốc độ của mặt còn lại (thông báo ghi *(mặt trước)* hoặc *(mặt sau)*). Bạn sẽ nghe thấy sau khi thẻ lật sang. |
| Về lại `1×` sau khi khởi động lại Anki | **Nhớ tốc độ** đang tắt. |
