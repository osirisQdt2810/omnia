# Sync

Sync chép những deck bạn chọn thẳng từ máy này sang máy kia của bạn, kèm media và cài đặt Omnia,
không cần AnkiWeb hay file export.

## Tác dụng

- **Chép đúng thứ bạn chọn:** deck cùng thẻ và media, note type, và cài đặt của các tính năng
  Omnia, từ collection của máy này sang máy kia.
- **Trực tiếp giữa hai máy.** Không phải AnkiWeb, không đi qua server nào.
- **Chỉ một bên thay đổi.** Máy **chia sẻ** chỉ trả lời; máy **kéo về** là máy duy nhất thay đổi.

## Ở đâu

*Tools → Omnia* → nút **Sync** (↻) cạnh chữ **Omnia** ở đầu thanh bên. Sync mở ngay trong cửa
sổ, gồm hai nửa:

- **This computer** (máy này): công tắc chia sẻ, **ID** của máy (mười một số) và **Access code**
  (chín số), mỗi cái có nút **Copy**, và nút **New code**.
- **The other computer** (máy kia): gõ hai số mà máy kia hiện, rồi bấm **Check**.

## Trước khi bắt đầu

- Cài Omnia trên cả hai máy. Sync không cần cài thêm gì khác. Một lần kéo về sẽ nhập vào
  collection của máy kéo, nên hãy thử trước trên một profile phụ.
- Chưa bật chia sẻ thì máy không nhận kết nối nào.
- **Mạng quyết định Sync có chạy được hay không.** Đọc mục tiếp theo trước lần kéo đầu tiên.

## Mạng: điều duy nhất phải đúng

Sync đi **thẳng từ máy này sang máy kia**. Không có server ở giữa, nên chỉ riêng việc hai máy
**có internet là chưa đủ**. ID chứa địa chỉ của máy chia sẻ trong mạng của nó, vì vậy nó mới dài.

**Chọn trường hợp đúng với hai máy của bạn:**

| Hai máy ở đâu | Có chạy không? | Cần làm gì |
|---|---|---|
| **Cùng một mạng** (cùng Wi-Fi hoặc router ở nhà) | Có | Không cần gì thêm: bật chia sẻ, gõ ID và code, kéo về |
| **Khác mạng** (hai nhà khác nhau, công ty và nhà, một máy dùng 4G) | **Không**, nếu chỉ có vậy | Cài **Tailscale** trên cả hai máy (bên dưới) |
| **Wi-Fi công cộng, Wi-Fi khách hoặc Wi-Fi công ty** | Thường là không, dù chung Wi-Fi | Các mạng này thường chặn các máy nói chuyện với nhau: dùng Tailscale |

**Khác mạng: dùng Tailscale**

1. Cài **Tailscale** (miễn phí, tại tailscale.com) trên **cả hai** máy.
2. Đăng nhập Tailscale bằng **cùng một tài khoản** trên cả hai máy, và để nó luôn kết nối.
3. Trên máy chia sẻ, mở lại **Sync** (nếu đang bật chia sẻ thì tắt rồi bật lại) để máy đọc địa
   chỉ mới. Omnia tự chọn địa chỉ Tailscale, bạn không phải chọn gì.
4. Dùng ID và code **mới đó** ở máy kia. Từ đó hai máy kết nối được với nhau dù ở bất cứ đâu.

**Windows: cho Anki qua tường lửa**

Lần đầu bật chia sẻ, Windows có thể hỏi có cho Anki nhận kết nối không. Chọn **Allow** (ít nhất
cho mạng riêng / Private). Nếu lỡ tắt câu hỏi đó, máy kia sẽ không kết nối được: cho phép **Anki**
trong *Windows Security → Firewall & network protection → Allow an app through firewall*.

**Kiểm tra nhanh trước lần kéo đầu tiên:** cả hai máy đang thức, Anki đang mở trên máy chia sẻ và
đã vào profile, chia sẻ đang **bật**, và (nếu khác mạng) Tailscale đang kết nối trên cả hai máy.

## Chép từ máy khác

1. **Trên máy chia sẻ:** mở Sync, bật chia sẻ, đọc ID và access code của nó.
2. **Trên máy kéo về:** gõ cả hai vào **The other computer** và bấm **Check**. Nó báo
   *Connected to …*, và phần chọn thay chỗ cho hai nửa: những gì máy kia có. **← Sync** để quay
   lại.
3. **Chọn** thứ cần chép: deck, note type, và cài đặt của tính năng Omnia nào. Trước khi chép,
   phần chọn cho biết mỗi thứ sẽ vào đâu, ví dụ một deck cùng tên đã có sẵn và sẽ nhận thêm thẻ.
4. **Copy.** Bạn có thể rời Sync, hoặc đóng cửa sổ, và học tiếp. Nút **Sync** đầy dần khi đang
   chép, rê chuột lên để xem đã được bao nhiêu. Lúc đầu nó báo *Packing it up on the other
   computer…* trong khi máy chia sẻ đóng gói, rồi mới hiện phần trăm.

Khi xong, một câu đếm những gì đã về: deck, note, media và cài đặt. Khi đó:

- Các deck đã có, kèm thẻ, âm thanh và hình.
- **Một bản sao lưu được tạo trước**, trong thư mục sao lưu của chính Anki. Muốn hoàn tác một lần
  kéo, mở lại bản sao lưu đó bằng *Open Backup…* trong trình quản lý profile của Anki.
- Các cài đặt đã chọn được áp dụng. Note và note type **chỉ được nhập nếu mới hơn**, nên hai máy
  đồng thời sync qua AnkiWeb sẽ không bị trùng.

### Chỉ một note type

Trong phần chọn, bấm vào một note type mà không deck nào đã chọn cần tới: nó về một mình, không
kèm note, sẵn sàng để bạn thêm thẻ kiểu đó trên máy thứ hai. Ô của một note type có ba trạng
thái: được một deck đã chọn cần (bấm để bỏ lại), bị bỏ lại (bấm để lấy lại), và không ai cần
(bấm để chỉ mang note type về).

## Giữ riêng tư

- **Sai code năm lần** liên tiếp thì máy chia sẻ ngừng trả lời trong một phút. Chính khóa tạm này
  giữ cho code chín số an toàn.
- **New code** vô hiệu code cũ ngay lập tức: ai đang có code cũ sẽ không kết nối được nữa.
- **Tắt chia sẻ** là đóng cửa. Gói đã đóng mà chưa ai lấy sẽ bị xoá.

## Khi có gì đó không đúng

| Bạn thấy | Nguyên nhân thường gặp |
|---|---|
| *Nothing is sharing on that machine right now…* | Máy kia chưa bật chia sẻ, hoặc chưa mở profile |
| *The other machine did not answer in time. It may be asleep…* | Kiểm tra theo thứ tự: hai máy **khác mạng** mà chưa có Tailscale; đã cài Tailscale nhưng ID được chép **trước** khi Tailscale kết nối (mở lại Sync trên máy chia sẻ để lấy ID mới); **tường lửa Windows** chặn Anki; máy kia đang ngủ |
| *Something answered at that ID, but it was not Omnia…* | Gõ nhầm ID, trùng vào một thứ khác |
| Thông báo bị khoá | Sai code năm lần; đợi một phút rồi gõ cẩn thận |
| *The copy stopped part way through. Nothing was added to this collection — try again.* | Mất kết nối giữa chừng. Chưa có gì được thêm, nên thử lại là an toàn |
| Deck lớn mất vài phút mới hiện phần trăm | Máy chia sẻ đóng gói mọi thứ, kể cả media, trước khi gửi; nó cho phép tới 15 phút |
