# Sync

## Cách dùng

Sync chép deck, [note type](../glossary/README.vi.md#note-type) và cài đặt Omnia từ máy tính này sang máy tính kia của bạn.
Nó đi thẳng giữa hai máy: không qua AnkiWeb, không cần file export.

Bạn đồng bộ bộ thẻ từ máy bàn sang laptop. Hai máy dùng chung Wi-Fi ở nhà.

1. **Chia sẻ từ máy bàn.** Mở **Đồng bộ** và bật chia sẻ. Phần **Máy tính này** hiện **ID**
   và **Mã truy cập**.

   ![Máy tính này đang chia sẻ: ID và Mã truy cập của nó](images/01-share.vi.png)

2. **Kết nối từ laptop.** Mở **Đồng bộ** ở đó. Trong **Máy tính kia**, gõ ID và mã, rồi bấm
   **Kiểm tra**.

   ![Máy tính kia: đã gõ ID và mã truy cập, cạnh nút Kiểm tra](images/02-connect.vi.png)

3. **Chọn thứ cần chép.** Khung Đồng bộ giờ liệt kê những gì máy bàn có. Bấm vào một deck để lấy nó
   cùng các deck con. Note type mà deck cần sẽ sáng lên; bấm vào để bỏ lại. Trong **Cài đặt**,
   bấm vào các tính năng Omnia mà bạn muốn lấy cài đặt.

   ![Bộ chọn: các deck của Desktop, note type chúng cần và phần cài đặt](images/03-picker.vi.png)

4. **Bấm Chép về máy này.** Một bước kiểm tra cuối cho biết mỗi thứ sẽ vào đâu. Chọn cách xử lý
   note có ở cả hai máy, rồi bấm **Sao chép**.

   ![Trước khi chép: mỗi thứ sẽ vào đâu, và cách xử lý note có ở cả hai máy](images/04-check.vi.png)

5. **Cứ học tiếp.** Nút **Đồng bộ** đầy dần trong lúc chép. Sau đó một câu đếm số deck, note,
   media và cài đặt đã về.

### Hai máy ở hai mạng khác nhau

Ở hai mạng khác nhau (nhà và công ty, hoặc một máy dùng 4G), Sync cần Tailscale trên cả hai máy.
Chỉ riêng việc hai máy có internet là chưa đủ.

1. **Đọc dòng Tailscale.** Nó nằm cuối phần **Máy tính này** và cho biết máy đang ở bước nào.

   ![Dòng Tailscale: Cài Tailscale và Kiểm tra lại](images/06-tailscale-install.vi.png)

2. **Bấm Cài Tailscale.** Omnia tải bộ cài chính thức của Tailscale rồi mở nó.
   Windows hỏi bộ cài có được thay đổi máy không: chọn **Yes**. macOS hỏi bạn duyệt bộ cài,
   system extension và cấu hình VPN của nó.
   Trên Linux nút này là **Mở trang cài đặt**.
3. **Đăng nhập cùng một tài khoản trên cả hai máy.** Bấm **Mở Tailscale** nếu dòng này báo đã
   cài nhưng chưa kết nối.

   ![Dòng Tailscale: đã cài nhưng chưa kết nối, có nút Mở Tailscale](images/07-tailscale-sign-in.vi.png)

4. **Bấm Kiểm tra lại.** Khi Sync đang mở, dòng này không tự cập nhật.
   Nó chuyển sang màu xanh khi máy này đã kết nối.

   ![Máy tính này đã kết nối qua Tailscale: dòng màu xanh và ID dùng được từ mạng bất kỳ](images/08-tailscale-connected.vi.png)

5. **Làm tương tự trên máy kia.** Sau đó chia sẻ và kết nối như trên.
   Dùng ID mà máy chia sẻ hiện sau khi Tailscale kết nối: ID đổi một lần.

## Lưu ý

- **Hai máy đang ở mạng nào:**

| Hai máy | Sync chạy không? | Cần làm gì |
|---|---|---|
| Cùng Wi-Fi hoặc router | Có | Không cần gì thêm |
| Khác mạng | Không, nếu chỉ có vậy | Tailscale trên cả hai máy |
| Wi-Fi công cộng, Wi-Fi khách hoặc Wi-Fi công ty | Thường là không | Tailscale trên cả hai máy |

- **Tường lửa Windows:** lần đầu chia sẻ, Windows có thể hỏi có cho Anki nhận kết nối không.
  Chọn **Allow**. Nếu lỡ tắt câu hỏi, cho phép Anki trong Windows Security → Firewall & network
  protection → Allow an app through firewall.
- **Chỉ laptop thay đổi.** Máy chia sẻ chỉ trả lời.
- **Sao lưu trước.** Thư mục sao lưu của Anki nhận một bản sao trước khi có gì được thêm.
  Muốn hoàn tác, mở lại bản đó bằng Open Backup… trong trình quản lý profile của Anki.
- **Note có ở cả hai máy** giữ bản của máy này, trừ khi bạn chọn **Thay bằng note vừa tới**.
  [Note type](../glossary/README.vi.md#note-type) chỉ bị thay bởi bản mới hơn.
- **API key không bao giờ được chép đi.** Thiết lập lại chúng trên laptop.
- **Sai mã năm lần** liên tiếp thì máy chia sẻ khóa trong một phút.
- **Mã mới** vô hiệu mã cũ ngay lập tức. Tắt chia sẻ là đóng cửa.
- **Thử trên một profile phụ trước:** lần chép sẽ thêm vào bộ sưu tập đang mở.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *Lúc này máy đó không chia sẻ gì…* | Bật chia sẻ ở máy kia, và mở profile của nó |
| *Máy kia không trả lời kịp…* | Hai máy khác mạng mà chưa có Tailscale; ID được chép trước khi Tailscale kết nối (bấm **Kiểm tra lại** ở máy đó, dùng ID mới); tường lửa Windows; hoặc máy kia đang ngủ |
| *Mã truy cập này không mở được máy kia…* | Mã đã đổi ở máy kia. Đọc lại mã trên màn hình máy đó |
| *Có gì đó trả lời tại ID này nhưng không phải Omnia…* | Gõ nhầm ID. Kiểm tra lại |
| *…too many wrong codes — wait a minute…* | Chờ một phút, rồi gõ mã cẩn thận |
| *Việc chép dừng giữa chừng…* | Mất kết nối. Chưa có gì được thêm, nên thử lại là an toàn |
| *Không tìm được bộ cài Tailscale…* dưới dòng Tailscale | Kiểm tra internet, thử lại, hoặc cài Tailscale từ trang web của nó |
| Dòng Tailscale vẫn báo chưa kết nối sau khi đăng nhập | Bấm **Kiểm tra lại**. Kiểm tra Tailscale đã bật trong menu của chính nó |
| Deck lớn mất vài phút mới hiện phần trăm | Bình thường: máy kia đóng gói mọi thứ, cả media, trước |
| *Không bật chia sẻ được — cổng 8767 đang bị dùng…* | Đóng bản Anki còn lại. Hoặc mở **Cổng 8767** ở cuối phần **Máy tính này**, gõ cổng khác (1024–65535) rồi bấm **Dùng cổng này**. Sau đó đưa ID mới cho máy tính kia |

## Ở đâu

- Tools → Omnia → nút **Đồng bộ** (↻) cạnh chữ **Omnia** ở đầu thanh bên.
- Dòng Tailscale: cuối phần **Máy tính này**, trong Đồng bộ.
- **Cổng**: dòng thu gọn ngay dưới nó. Chỉ đổi khi một chương trình khác đang giữ cổng.
