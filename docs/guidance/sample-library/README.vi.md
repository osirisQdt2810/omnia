# Sample Library

Thiết kế một note type tốt mất nhiều ngày. Sample Library cài một note type làm sẵn chỉ bằng một cú
nhấn, kèm một hướng dẫn học giải thích từng thẻ dùng để làm gì.

![Trang của Interview Speaking trong cài đặt của Omnia: trạng thái, các nút và tính năng của note type](images/sample-pane.png)

## Tác dụng

- **Note type làm sẵn.** Mỗi mẫu là một bộ hoàn chỉnh dùng được ngay: các field, các card template
  cùng phần định dạng của chúng, các quy tắc Smart Notes tự điền field cho bạn, và mọi công cụ phụ trợ
  mà các quy tắc đó dùng.
- **Mỗi mẫu một hướng dẫn học:** từng thẻ dùng để làm gì, và nên ôn theo thứ tự nào. Hướng dẫn đọc
  được bằng tiếng Anh hoặc tiếng Việt.
- **Cài an toàn.** Việc cài không bao giờ xóa một field, một loại thẻ hay một note.
- **Tính năng cho note type của nó.** Một mẫu có thể kèm một tính năng làm riêng cho note type của
  nó, như Conversation View đi với Interview Speaking. Tính năng bật cho note type đó ngay khi mẫu
  được cài, và bạn có thể bật nó cho các note type khác (xem *Tính năng của note type* bên dưới).

Dùng nó để đưa một note type bạn đã dựng trên máy tính này sang máy khác, hoặc để trao cho người mới
một bộ chạy được ngay mà không cần giải thích nó được làm ra thế nào.

**AnkiVocabulary** là mẫu đầu tiên: một note type từ vựng tiếng Anh với ba thẻ cho mỗi từ.

| Thẻ | Luyện gì |
|---|---|
| *word2mean* | nghe từ, nhớ ra nghĩa của nó |
| *mean2word* | gõ ra từ từ nghĩa của nó |
| *wordweb* | đồng nghĩa, trái nghĩa và word family, được mở khi bạn đã biết từ |

## Ở đâu

- *Tools → Omnia*: mỗi mẫu là một mục ở thanh bên, trong mục **Mẫu & cách học** (**AnkiVocabulary**,
  **Interview Speaking**, **Learning Quiz**). Chọn một mẫu để mở trang của nó.
- Trang tổng quan cũng liệt kê chúng, mỗi mẫu kèm trạng thái.
- Mẫu đang được chuẩn bị thì không được liệt kê. Ô tìm kiếm tìm ra nó theo tên, kèm chữ *đang được
  chuẩn bị*; tìm *đang được chuẩn bị* sẽ liệt kê mọi mẫu như vậy. Đọc được hướng dẫn của nó, nhưng có
  thể nó chưa cài được.
- Thư viện luôn có sẵn: nó không có công tắc và không phải một trong các tính năng bạn bật. Nó không
  thêm gì vào menu của Anki.
- Không gì trong bộ sưu tập của bạn thay đổi cho tới khi bạn nhấn **Cài**, **Cập nhật** hoặc **Đánh
  dấu đã cài**.

## Cách dùng

1. Chọn mẫu ở thanh bên rồi nhấn **Cài** trong trang của nó.
2. Nếu bạn đã có một note type trùng tên, hãy chọn:
   - **Cập nhật template & CSS (giữ field; thêm field còn thiếu)**: note type của bạn nhận thiết kế
     thẻ và phần định dạng của mẫu, cùng những field nó còn thiếu. Các note, các field và mọi loại
     thẻ thêm mà bạn đã tạo vẫn được giữ.
   - **Cài thành bản sao**: một note type thứ hai được thêm cạnh note type của bạn, với *(Omnia
     sample)* sau tên. Note type của bạn không bị động tới.
3. Đọc phần tóm tắt những gì sẽ thay đổi rồi xác nhận.
4. Nếu mẫu mang theo công cụ mới, **khởi động lại Anki** để Smart Notes nhận chúng.

Thay đổi note type là một bước: *Edit → Undo* ngay sau khi cài sẽ hoàn tác nó.

### Ví dụ

Cài **AnkiVocabulary**, từ trang Mẫu tới note đầu tiên được tạo:

1. Trong *Tools → Omnia*, chọn **AnkiVocabulary** ở thanh bên, trong mục **Mẫu & cách học**.
2. Nhấn **Cài**. Đọc phần tóm tắt rồi xác nhận.
3. Khởi động lại Anki, để Smart Notes nhận các công cụ phụ trợ của mẫu.
4. Bật **Smart Notes** và **Memory Stages**, và thiết lập một nhà cung cấp trong
   [Cài đặt: AI](../ai-settings/README.md).
5. Thêm một note chỉ điền field **Word**, ví dụ `thrive`, rồi nhấn ✨.

## Trang của một mẫu

| Phần | Chứa gì |
|---|---|
| **Trên cùng** | tên và phần tóm tắt của mẫu, cùng nút **Hướng dẫn** mở hướng dẫn học của nó (bên dưới) |
| **Trạng thái** | mẫu đang ở đâu (bên dưới), phiên bản của nó, và nên làm gì khi điều đó chưa rõ |
| **Các nút** | **Cài** và **Cập nhật**; **Cài công cụ** hoặc **Đánh dấu đã cài** khi trạng thái cần tới. Trỏ vào một nút để đọc nó làm gì. |
| **Tính năng của note type** | các tính năng mẫu mang theo cho note type của nó (bên dưới) |

| Trạng thái | Nghĩa là | Nên làm gì |
|---|---|---|
| **Chưa cài** | Bạn chưa có mẫu này. | **Cài** |
| **Đã cài** | Bạn đang có phiên bản hiện tại. | không cần gì |
| **Có bản cập nhật** | Một phiên bản mới hơn đã đi kèm Omnia. | **Cập nhật** |
| **Máy tính này thiếu công cụ của mẫu** | Note type đã tới máy tính này qua đồng bộ AnkiWeb, nhưng công cụ phụ trợ của nó thì chưa (chúng không bao giờ được đồng bộ). | **Cài công cụ** |
| **Có trong bộ sưu tập của bạn** | Bạn đã có một note type trùng tên với mẫu, có đủ mọi field và loại thẻ của mẫu (ví dụ chính note type mà mẫu được làm ra từ đó). | **Cập nhật** để đưa card template, phần định dạng và quy tắc Smart Notes của nó lên phiên bản này, hoặc **Đánh dấu đã cài** để chỉ ghi nhận mà không thay đổi gì (xem bên dưới). |
| **Một note type khác đang dùng tên này** | Bạn có một note type trùng tên, nhưng field hoặc loại thẻ của nó khác với mẫu (ví dụ một note type bạn tự dựng). Trang của mẫu giải thích ngay dưới trạng thái. | **Cài**, rồi chọn giữa cập nhật nó và cài một bản sao. |
| **Sắp có** | Đang được chuẩn bị; bạn đọc được hướng dẫn của nó, nhưng chưa có gì để cài. | chưa có gì |

**Hướng dẫn** hiện hướng dẫn học ngay trong trang, mỗi phần một tab: *Mẫu này để làm gì*, *Cách mẫu
hoạt động*, *Cách học*, *Chấm điểm* (cách thiết lập các tính năng chấm điểm của Omnia cho note type
này) và *Tra cứu*. **← Cài đặt** phía trên các tab, hoặc nhấn **Hướng dẫn** lần nữa, để quay lại.

Hướng dẫn học hiện theo ngôn ngữ của Omnia: đổi bằng công tắc **EN | VI** ở cuối thanh bên trong cài
đặt của Omnia; công tắc này đổi cả phần còn lại của Omnia và đi theo bộ sưu tập sang các máy tính khác
của bạn. Mẫu không có hướng dẫn tiếng Việt sẽ hiện bản tiếng Anh, kèm một dòng ghi chú phía trên.

## Mẫu đã có sẵn trong bộ sưu tập của bạn

Nếu trang của mẫu hiện **Có trong bộ sưu tập của bạn**, note type đã có ở đó; chỉ là thư viện không phải
nơi đã cài nó, nên chưa thể báo cho bạn về các bản cập nhật. Bạn có thể:

- nhấn **Cập nhật** để làm mới card template, phần định dạng và quy tắc Smart Notes của nó (giống như
  cập nhật một mẫu đã cài, xem bên dưới); sau đó thư viện ghi nhận nó là đã cài; hoặc
- nhấn **Đánh dấu đã cài** để ghi nhận nó là đã cài mà không thay đổi gì trong bộ sưu tập. Từ đó thư
  viện sẽ báo cho bạn khi có phiên bản mới hơn. Nếu công cụ phụ trợ của mẫu chưa có trên máy tính
  này, nó sẽ hiện **Máy tính này thiếu công cụ của mẫu**; nhấn **Cài công cụ**.

## Cập nhật một mẫu đã cài

Khi một mẫu hiện **Có bản cập nhật**, mở trang của nó và nhấn **Cập nhật**. Card template, phần định dạng và
các quy tắc Smart Notes của mẫu được đưa lên phiên bản mới. Đọc phần tóm tắt trước khi xác nhận (nút
xác nhận mặc định là **Không**):

- không field, loại thẻ hay note nào bị xóa; field còn thiếu được thêm vào;
- **phần định dạng (CSS) của note type bị thay** bằng của mẫu; phần định dạng riêng của bạn không
  được giữ;
- một loại thẻ mới sẽ tạo thẻ mới cho những note bạn đã có, và một field mới sẽ trống trên các note
  đó cho tới khi Smart Notes điền nó, nên lúc đầu những thẻ đó hiện một chỗ trống;
- với mỗi field mà mẫu thiết lập, quy tắc Smart Notes của nó được thay bằng của mẫu, nhưng **lựa chọn
  nhà cung cấp, model và giọng của bạn được giữ**;
- quy tắc Smart Notes cho các field thêm của riêng bạn được giữ;
- sort field, giới hạn deck và bố cục đồ thị của bạn được giữ.

## Công cụ bạn đã sửa

Một số mẫu có kèm công cụ phụ trợ mà Smart Notes chạy. Chúng nằm trong thư mục công cụ của Omnia, cùng
chỗ với các công cụ bạn tạo ở thẻ *Tools* của Smart Notes.

- Công cụ bạn chưa từng sửa được cập nhật mà không hỏi.
- Nếu bạn đã sửa một công cụ, hoặc có công cụ riêng trùng tên, bạn sẽ được hỏi trước: **Thay (giữ
  bản sao lưu)** (bản của bạn được giữ bên cạnh dưới dạng file `.bak`) hoặc **Giữ bản của tôi**.
- Công cụ là file trên từng máy tính; AnkiWeb không đồng bộ chúng.

## Trên các máy tính khác của bạn

1. Chỉ cài một mẫu **một lần**, trên một máy tính. Đồng bộ AnkiWeb sẽ tự mang note type, các note của
   bạn và phần thiết lập Smart Notes sang các máy tính khác.
2. Trên máy tính khác, mở trang của mẫu: nó hiện **Máy tính này thiếu công cụ của mẫu**.
3. Nhấn **Cài công cụ**. Việc này chỉ chép công cụ và không thay đổi gì trong bộ sưu tập.
4. Khởi động lại Anki.

Đừng nhấn **Cài** ở đó: note type đã có trong bộ sưu tập của bạn rồi.

## Tính năng của note type

Có những tính năng làm riêng cho note type của một mẫu chứ không cho mọi thẻ. **Conversation View**
là tính năng đầu tiên: nó hiện toàn bộ cuộc hội thoại phỏng vấn của một thẻ Interview Speaking. Một
tính năng như vậy không có công tắc trong danh sách tính năng của Omnia; nó bật hay tắt theo từng
note type, ngay tại đây.

1. Chọn mẫu ở thanh bên: các tính năng của nó nằm trong mục **Tính năng của note type** ở trang của
   mẫu. Mẫu không có tính năng nào sẽ ghi rõ như vậy.
2. Mỗi tính năng có phần mô tả và **Chi tiết**, hiện hướng dẫn của nó ngay trong trang.
3. Danh sách bên trái chứa các note type mà tính năng có thể chạy. Note type của chính mẫu có trong
   danh sách khi mẫu đã được cài, và tính năng bật ở đó trừ khi bạn tắt.
4. Muốn dùng tính năng cho một note type khác, gõ tên nó vào ô **Thêm note type…** dưới danh sách
   rồi chọn nó.
5. Chọn một note type để xem cài đặt của nó ở bên phải: tính năng có bật ở đó không, và tính năng
   đọc những field nào, chọn từ chính các field của note type đó.
6. Bên dưới, trong mục **Cho mọi note type**, là các cài đặt giống nhau cho mọi note type.
7. Thay đổi được lưu ngay khi bạn chỉnh, và áp dụng từ thẻ tiếp theo. Thông báo ở cuối cửa sổ có
   nút **Hoàn tác**.

**Gỡ** trong phần cài đặt của một note type sẽ bỏ cài đặt của nó; note type của chính mẫu khi đó trở về mặc định. Cài
hoặc cập nhật một mẫu cũng áp dụng ngay: tính năng đang bật cho note type mà mẫu mang tới sẽ chạy
luôn.

## Vai trò thẻ cho Memory Stages

- Một mẫu có thể cho biết từng loại thẻ của nó dùng để làm gì. Với AnkiVocabulary: word2mean và
  mean2word là các thẻ chính, mean2word là bài kiểm tra trung thực nhất, wordweb được mở sau.
- Nó cũng có thể cho biết khung hỏi đáp của Memory Stages hỏi các thẻ của nó thế nào. Với Interview
  Speaking: field đáp án, đáp án được nói to, các cụm từ chính cần che, lựa chọn sai lấy từ đâu.
- Thư viện chuyển thông tin đó cho tính năng Memory Stages khi bạn cài hoặc cập nhật.
- Những cài đặt bạn đã tự chọn vẫn được giữ.

## Các field của Voice Answer

- Một mẫu cũng có thể cho biết field nào chứa đáp án mà Voice Answer so với câu trả lời bạn nói, và
  field nào liệt kê các cụm từ chính. Với Interview Speaking: **Back** và **Say** cho đáp án,
  **KeyPhrases** cho các cụm từ chính.
- Thư viện chuyển thông tin đó cho Voice Answer khi bạn cài hoặc cập nhật mẫu; phần tóm tắt sau khi
  cài có ghi điều này.
- Field bạn đã tự chọn cho note type đó trong cài đặt của Voice Answer vẫn được giữ, kể cả
  **(không có)**. Bạn có thể đổi chúng ở đó bất cứ lúc nào.

## Lưu ý

> **⚠ Trước khi cài hoặc cập nhật**
>
> - **Cập nhật thay phần định dạng (CSS) của note type** bằng của mẫu; phần định dạng riêng của bạn
>   không được giữ.
> - Một field hoặc loại thẻ trùng tên với của mẫu nhưng khác chữ hoa (*word* và *Word*) khiến việc cập
>   nhật bị từ chối: Smart Notes so tên chính xác từng ký tự. Đổi tên nó trong *Tools → Manage Note
>   Types*, hoặc cài một bản sao thay vào.
> - Thêm field hoặc loại thẻ vào một note type có sẵn làm thay đổi cấu trúc của nó, nên lần sau Anki
>   sẽ yêu cầu đồng bộ một chiều (toàn bộ) với AnkiWeb. Hộp xác nhận cho bạn biết khi nào điều đó xảy
>   ra.
> - *Edit → Undo* hoàn tác thay đổi note type, nhưng không hoàn tác công cụ hay vai trò thẻ.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có mẫu nào trong **Mẫu & cách học** | Các mẫu không đi kèm bản Omnia của bạn. Cài lại Omnia. |
| Bản riêng của bạn của một mẫu hiện "Một note type khác đang dùng tên này" | Có ít nhất một field hoặc loại thẻ bị thiếu hoặc đặt tên khác, kể cả chỉ khác chữ hoa (*Word Web* không phải *wordweb*). So các tên trong *Tools → Manage Note Types* với hướng dẫn của mẫu, hoặc nhấn **Cài** và chọn cập nhật (field của bạn được giữ, field còn thiếu được thêm) hoặc bản sao. |
| Các field của mẫu vẫn trống sau khi thêm note | Kiểm tra Smart Notes đang bật và đã thiết lập một nhà cung cấp (*Tools → Omnia → Smart Notes*). Nếu trang của mẫu hiện **Máy tính này thiếu công cụ của mẫu**, nhấn **Cài công cụ**, rồi khởi động lại Anki. |
| Bạn lỡ chọn Cập nhật | Dùng *Edit → Undo* ngay. Công cụ và vai trò thẻ không nằm trong bước hoàn tác; các phiên bản công cụ trước của bạn nằm trong các file `.bak`. |
| Bạn muốn bắt đầu lại từ đầu | Cài thành bản sao, thử nó trên một profile phụ, hoặc xóa note type bản sao sau đó trong *Tools → Manage Note Types*. |
