# Note Maintenance

Note Maintenance dọn dẹp phần chữ có sẵn trong note của bạn, có xem trước. Không dùng AI, không cần
mạng, không cần API key.

![Trang của Note Maintenance trong cài đặt của Omnia: các note type, tác vụ của một note type, và tùy chọn của tác vụ đang chọn](images/settings-pane.png)

## Tác dụng

- **Dọn phần chữ đã có.** Nó bỏ phiên âm IPA, chép tên file ra khỏi thẻ `[sound:…]`, ghép lại từ
  đồng nghĩa với phiên âm của chúng, điền lại câu ví dụ từ bản cloze của nó, và tìm rồi thay một đoạn
  chữ trong mọi field.
- **Cho xem mọi thay đổi trước.** Không gì được ghi cho tới khi bạn đã xem mọi thay đổi.
- **Một lần hoàn tác.** Cả đợt chỉ là một bước hoàn tác.

## Ở đâu

- *Tools → Omnia* → **Note Maintenance** ở thanh bên, trong mục **Chỉnh sửa**. Bật công tắc ở góc trên
  bên phải trang của nó. Cài đặt của nó nằm ngay trên trang đó, bên dưới: các note type, tác vụ của
  chúng và tùy chọn của từng tác vụ. Bạn có thể thiết lập cả khi nó đang tắt.
- Bạn chạy nó từ cửa sổ **Browse** của Anki: chọn các note, chuột phải → **🧹 Omnia · Dọn dẹp
  note…**.

## Cách dùng

1. Trên trang của nó, gõ tên một note type vào ô tìm kiếm bên trái (*Tìm note type…*) rồi nhấn
   **Thêm**. Thêm mọi note type bạn muốn dọn dẹp.
2. Chọn một note type trong danh sách. Ở bên phải, đánh dấu các tác vụ cần chạy cho note type đó.
   - Chọn một tác vụ để xem tùy chọn của nó; các ô field liệt kê field của note type đó.
   - Dùng **▲** / **▼** để đổi thứ tự chạy của các tác vụ.
3. Nhấn **Lưu** ở dưới cùng trang (chưa có gì được giữ cho tới khi bạn nhấn; **Hoàn lại** bỏ các
   thay đổi của bạn). Khi còn thay đổi chưa lưu, công tắc **EN | VI** đưa bạn quay lại đây thay
   vì đổi ngôn ngữ: hãy lưu hoặc hoàn lại trước.
4. Trong **Browse**, chọn các note cần dọn (lẫn nhiều note type cũng được), chuột phải →
   **🧹 Omnia · Dọn dẹp note…**.
5. Cửa sổ **Omnia — dọn dẹp note** liệt kê từng note sẽ thay đổi, và bên dưới là từng field, với
   phần chữ trước (−) và sau (+). Bỏ chọn những gì bạn muốn giữ nguyên.
6. Nhấn **Apply** (Áp dụng). Một thông báo nhỏ cho biết bao nhiêu note đã được cập nhật. `Ctrl+Z`
   (*Edit → Undo*) hoàn tác cả đợt.

### Ví dụ

Giả sử một note type từ vựng có field **Synonyms** và một field **SynonymsNoIPA** đang trống. Bạn
thêm note type đó và đánh dấu **Định dạng lại từ đồng nghĩa** rồi **Bỏ IPA**, theo đúng thứ tự đó:

| Bước | Synonyms | SynonymsNoIPA |
|---|---|---|
| Trước | modest, meek (ˈmɒdɪst, miːk) | |
| Sau Định dạng lại từ đồng nghĩa | modest (ˈmɒdɪst), meek (miːk) | |
| Sau Bỏ IPA | modest (ˈmɒdɪst), meek (miːk) | modest, meek |

Ở bước 5, phần xem trước hiện cả hai thay đổi trên note đó; **Apply** ghi chúng vào.

## Lưu ý

> **⚠ Trước khi chạy cho cả một deck**
>
> - Hãy thử trên vài note trước khi chạy cho cả một deck.
> - Các ô field bắt đầu với tên mẫu (như **Synonyms**): hãy chọn field của note type bạn trong từng
>   ô.
> - Các tác vụ chạy theo thứ tự trong danh sách, nên đặt tác vụ chuẩn bị chữ (như **Định dạng lại từ
>   đồng nghĩa**) trước tác vụ đọc chữ đó.
> - Một thay đổi bạn không muốn: nhấn `Ctrl+Z` ngay, cả đợt được hoàn tác.

## Cài đặt

Mỗi note type giữ danh sách tác vụ và tùy chọn riêng. Các tác vụ:

| Tác vụ | Tác dụng | Tùy chọn |
|---|---|---|
| **Định dạng lại từ đồng nghĩa** | Biến `a, b (ipa-a, ipa-b)` thành `a (ipa-a), b (ipa-b)`. | **Field**; **Chỉ ghép khi số lượng khớp** (bật: danh sách có ít hoặc nhiều phiên âm hơn số từ thì được để nguyên). |
| **Bỏ IPA** | Bỏ phiên âm khỏi danh sách từ ngăn cách bằng dấu phẩy. | **Field cần bỏ IPA**: một field để đọc, và một field để ghi vào (để trống = sửa ngay field đó). |
| **Lấy tên file âm thanh** | Chép `meek.mp3` ra khỏi `[sound:meek.mp3]`. | **Field âm thanh cần đọc**: một field âm thanh, và một field để ghi tên file vào (để trống = thay thẻ ngay trong field âm thanh). |
| **Điền câu ví dụ đầu** | Điền lại câu ví dụ thường từ bản cloze của nó khi hai bản đã khác nhau. | **Field nguồn**, **Field đích**, **Ngưỡng giống nhau** (`0.75`: hai câu phải giống nhau tới mức nào thì được để nguyên). |
| **Thay chữ trong mọi field** | Thay một đoạn chữ ở mọi chỗ trong note. Không được đánh dấu cho tới khi bạn tự đánh dấu. | **Tìm** (đúng nguyên văn, phân biệt hoa thường), **Thay bằng** (để trống = xóa đoạn đó). |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *Omnia: hãy chọn các note cần dọn dẹp trước.* | Chưa chọn note nào trong Browse. |
| *Omnia: chưa note type nào bật tác vụ dọn dẹp* | Thêm một note type trên trang của Note Maintenance, đánh dấu ít nhất một tác vụ, rồi nhấn **Lưu**. |
| *Omnia: không có gì để dọn dẹp.* kèm một danh sách note type | Note type của các note đang chọn chưa có trong danh sách của bạn. Thêm chúng trên trang của Note Maintenance. |
| *Omnia: các note đang chọn không cần dọn dẹp.* | Các tác vụ đã đánh dấu không tìm thấy gì để đổi. |
| Không có **🧹 Omnia · Dọn dẹp note…** trong menu chuột phải | Note Maintenance đang tắt, hoặc bạn chuột phải vào thanh bên thay vì danh sách note. |
| *… note đã thay đổi từ lúc xem trước — để nguyên* | Bạn đã sửa những note đó khi cửa sổ xem trước đang mở. Chạy lại lần nữa. |
| **Thay chữ trong mọi field** không làm gì | Tác vụ chưa được đánh dấu, ô **Tìm** đang trống, hoặc chữ khác nhau ở hoa/thường. |
| Một thay đổi bạn không muốn | Nhấn `Ctrl+Z` ngay: cả đợt được hoàn tác. |
