# Conversation View

Conversation View đặt một nút 💬 nhỏ trên các thẻ thuộc một *cuộc hội thoại* phỏng vấn. Bấm vào là
mở toàn bộ cuộc hội thoại tới lúc này: từng câu hỏi của người phỏng vấn, rồi câu trả lời của bạn,
lần lượt từng lượt, với lượt của thẻ bạn đang ôn được tô sáng.

Tính năng này đi kèm mẫu **Interview Speaking**: nó bật cho note type của mẫu ngay khi mẫu được cài,
và bạn có thể thêm nó vào các note type khác bằng nút **Tính năng**, cạnh **Mẫu & cách học** trong
cài đặt của Omnia.

## Tác dụng

- **Cho thấy cuộc hội thoại quanh một thẻ.** Một bộ thẻ phỏng vấn thường hỏi một câu mỗi thẻ và
  chia một câu trả lời dài ra nhiều thẻ. Khi ôn một thẻ trong đó, bạn thấy nó nằm ở đâu: trước đó
  đã hỏi gì, bạn đã trả lời gì, và tiếp theo là gì.
- **Giữ kín đáp án của thẻ tới khi bạn muốn xem.** Ở mặt câu hỏi, câu trả lời của thẻ này và mọi
  lượt sau nằm sau nút **Xem phần còn lại**. Ở mặt đáp án, câu trả lời của thẻ này được hiện còn
  các lượt sau vẫn chờ.
- **Không làm vướng.** Nút chỉ hiện trên thẻ có note mang tag cuộc hội thoại, và cuộc hội thoại chỉ
  được đọc khi bạn bấm vào.

**Nên dùng cho**

- Bộ thẻ phỏng vấn hoặc hội thoại mà một cuộc hội thoại trải ra nhiều note. Note thuộc note type
  Interview Speaking (trong Sample Library) đã dùng sẵn các field mặc định, Prompt và Answer: chỉ
  cần thêm cho chúng các tag cuộc hội thoại mô tả bên dưới. Các tag `story::` của chúng không được
  đọc. Từ phiên bản 1.1.0, thẻ của nó dành sẵn chỗ cho nút ở cuối hàng trên cùng, bên phải; hãy
  cập nhật mẫu trong Sample Library để có chỗ này.
- Một note type của riêng bạn chứa kiểu hội thoại như vậy: bật Conversation View cho nó (xem *Bật
  cho một note type* bên dưới).

**Tránh dùng cho**

- Không có: nút chỉ hiện trên các note type đang bật tính năng, và ở đó chỉ trên thẻ có note mang
  tag cuộc hội thoại.

## Ở đâu

- *Tools → Omnia* → **Tính năng**, ở bên phải tiêu đề **Mẫu & cách học** trên thanh bên → tab
  **Conversation View**. Phần cài đặt của nó nằm ở đó, cùng mọi note type đã được thêm tính năng;
  **Hướng dẫn** hiện hướng dẫn này.
- Các cài đặt đó cũng có ở trang của một mẫu: *Tools → Omnia* → **Mẫu** → **Interview Speaking** →
  **Tính năng của note type** → **Conversation View**.
- Nó không có công tắc riêng trong danh sách tính năng: nó bật hay tắt theo từng note type.
- Trong màn hình ôn: một nút 💬 **trong thẻ**, ở chỗ mà card template của thẻ dành cho nó, ngang
  hàng với dòng đó (ở thẻ Interview Speaking: cuối hàng nhãn trên cùng, bên phải). Ở thẻ có
  template không dành chỗ, nút nằm ở góc trên bên trái. **Vị trí** có thể đặt nút ở một góc trên
  mọi thẻ.
- Muốn dành chỗ trong một card template của riêng bạn, thêm dòng này vào chỗ nút nên nằm:
  `<span class="omnia-slot" data-omnia="thread_view"></span>`.

## Bật cho một note type

Ở tab **Conversation View** của **Tính năng** (và trong mục **Tính năng của note type** ở trang của
một mẫu), Conversation View liệt kê các note type đã được thêm tính năng:

- Note type **Interview Speaking** có trong danh sách khi mẫu đó đã được cài, với **Hiện nút** được
  đánh dấu. Bỏ đánh dấu để ẩn nút ở đó.
- Muốn dùng cho một note type khác, gõ tên nó vào ô **Thêm note type…** dưới danh sách rồi chọn nó.
  Nó được thêm vào với **Hiện nút** đã đánh dấu. Ở **Tính năng**, chỉ note type của các mẫu bạn đã
  cài mới được gợi ý; trang của một mẫu gợi ý mọi note type.
- Chọn một note type trong danh sách để xem cài đặt của nó ở bên phải: **Hiện nút**, và field nào
  của note type đó chứa câu hỏi và câu trả lời (chọn từ chính các field của nó).
- **Gỡ** trong phần cài đặt của một note type sẽ bỏ cài đặt của nó. Note type Interview Speaking
  khi đó trở về mặc định: bật.

Thay đổi được lưu ngay khi bạn chỉnh; nút theo cài đặt mới từ thẻ tiếp theo.

## Cách dùng

1. Gắn tag cho các note của một cuộc hội thoại (xem *Các tag hoạt động thế nào* bên dưới).
2. Ôn như thường lệ. Trên một thẻ của cuộc hội thoại, bấm **💬**.
3. Đọc cuộc hội thoại. Lượt được tô sáng là lượt mà thẻ này nói tới, và bảng tự cuộn tới đó.
4. Bấm **Xem phần còn lại** để xem những gì thẻ đang giấu; bấm **Ẩn phần còn lại** để ẩn lại.
5. Đóng bảng bằng **✕**, phím **Esc**, hoặc bấm vào bất cứ đâu bên ngoài bảng.

Nếu bảng đang mở khi bạn lật đáp án, bảng vẫn mở và giờ hiện câu trả lời của thẻ này.

### Ví dụ

Một buổi phỏng vấn ba lượt, câu trả lời thứ hai chia làm hai phần, được gắn tag như *Các tag
hoạt động thế nào* giải thích:

| Note | Tag | Prompt | Answer |
|---|---|---|---|
| 1 | `thread::mock-01` `thread-step::1` `thread-part::1` | Why do you want to join us? | Because I like building for customers. |
| 2 | `thread::mock-01` `thread-step::2` `thread-part::1` | Tell me about a project you led. | Last year I led a migration… |
| 3 | `thread::mock-01` `thread-step::2` `thread-part::2` | Tell me about a project you led. | In the end we cut costs by a third. |
| 4 | `thread::mock-01` `thread-step::2` | Tell me about a project you led. | (cả câu trả lời, để nói một lèo) |
| 5 | `thread::mock-01` `thread-step::3` `thread-part::1` | Do you have questions for us? | What does a first week look like? |

Khi ôn note 3 ở mặt câu hỏi, bảng hiện:

> **Lượt 1** · Người phỏng vấn: Why do you want to join us? · Bạn: Because I like building for
> customers.
>
> **Lượt 2** (tô sáng) · Người phỏng vấn: Tell me about a project you led. · Bạn: Last year I led
> a migration…
>
> **Xem phần còn lại**

Phần 1 của lượt 2 được hiện, vì nó đứng trước phần của thẻ này. Phần 2 (câu trả lời của thẻ này)
và lượt 3 nằm sau **Xem phần còn lại**. Note 4 không bao giờ được liệt kê, nhưng trên thẻ của nó nút
hiện đúng cuộc hội thoại này, với toàn bộ câu trả lời của lượt 2 được ẩn tới khi bạn mở.

## Các tag hoạt động thế nào

Ba tag đặt một note vào một cuộc hội thoại:

| Tag | Nghĩa là | Ví dụ |
|---|---|---|
| `thread::<tên>` | cuộc hội thoại mà note thuộc về | `thread::mock-01` |
| `thread-step::<số>` | lượt: số thứ tự câu hỏi của người phỏng vấn | `thread-step::2` hoặc `thread-step::02` |
| `thread-part::<số>` | note giữ phần nào của câu trả lời | `thread-part::1` |

- Lượt và phần được xếp theo thứ tự số: `2` đứng trước `10`, và `02` cũng là `2`.
- Các note cùng một lượt thường có chung câu hỏi. Câu hỏi được hiện một lần, rồi tới các phần theo
  thứ tự.
- **Chỉ note có tag phần mới được liệt kê.** Một note trong cuộc hội thoại mà không có tag đó, như
  thẻ "nói cả câu trả lời" hay thẻ "chọn câu trả lời tốt hơn" cho cùng lượt, không bao giờ được
  liệt kê, nhưng thẻ của nó vẫn hiện nút và tô sáng lượt của nó.
- Note có hai tag cuộc hội thoại được liệt kê trong cả hai cuộc hội thoại. Nút 💬 của chính nó mở
  cuộc hội thoại có tag đứng trước theo thứ tự chữ cái, cũng là thứ tự Anki liệt kê tag của note.
- Note không có tag lượt cũng không được liệt kê; thẻ của nó hiện nút, và ở mặt câu hỏi mọi câu
  trả lời đều bị ẩn.
- Câu hỏi được đọc từ field **Prompt** và câu trả lời từ **Answer** (hoặc **Back** khi Answer
  trống), trừ khi bạn đã chọn field khác cho note type của note đó. Một cuộc hội thoại có thể gồm
  nhiều note type: mỗi note được đọc theo field của chính note type của nó. Các field được hiện dưới
  dạng chữ thuần: định dạng, ảnh và âm thanh được bỏ qua.

## Lưu ý

> **⚠ Đáp án của thẻ vẫn có thể chỉ cách một cú bấm**
>
> - **Xem phần còn lại** để lộ câu trả lời của thẻ này ở mặt câu hỏi. Hãy mở sau khi bạn đã thử trả
>   lời, đừng mở trước.
> - **Hiện những gì sau thẻ này** hiện các phần sau trong lượt của thẻ này và các lượt sau, nhưng
>   không bao giờ hiện câu trả lời của chính thẻ này: ở mặt câu hỏi, nó vẫn nằm sau **Xem phần
>   còn lại**.

> **⚠ Đừng để nó vướng**
>
> - Trong thẻ, nút là một phần của dòng trên thẻ, và bảng của nó mở ra bên dưới, nổi trên phần còn
>   lại của thẻ.
> - Ở một góc, nút nổi trên thẻ mà không đẩy thẻ đi. Nó không bao giờ che các nút trả lời của Anki,
>   và hai góc trên chừa chỗ cho cờ và ngôi sao đánh dấu của Anki.
> - Ở thẻ không dành chỗ cho nó, nút nằm ở góc trên bên trái, tránh góc trên bên phải nơi một
>   phiên bản cũ đặt nhãn của Grading Status. Nếu bạn dời Grading Status hoặc Voice Answer sang một
>   góc, hãy để chúng ở các góc khác nhau.

## Cài đặt

Cho từng note type trong danh sách:

| Cài đặt | Tác dụng |
|---|---|
| **Hiện nút** | Hiện nút 💬 trên các thẻ thuộc một cuộc hội thoại của note type này. |
| **Field câu hỏi** | Field chứa câu hỏi của người phỏng vấn (mặc định **Prompt**). |
| **Field câu trả lời** | Field chứa phần câu trả lời của bạn (mặc định **Answer**). |
| **Field câu trả lời dự phòng** | Được đọc khi field câu trả lời trống hoặc không có (mặc định **Back**). |

Một field mà note type không còn (đã đổi tên hoặc đã xóa) vẫn được chọn và được đánh dấu; hãy chọn
một field của nó thay thế.

Cho mọi note type, bên dưới danh sách:

| Cài đặt | Tác dụng |
|---|---|
| **Tiền tố tag cuộc hội thoại** | Phần đầu của tag cho biết tên cuộc hội thoại (mặc định `thread::`). |
| **Tiền tố tag lượt** | Phần đầu của tag cho biết số lượt (mặc định `thread-step::`). |
| **Tiền tố tag phần** | Phần đầu của tag cho biết số phần (mặc định `thread-part::`). |
| **Vị trí** | Nơi nút nằm: **Trong thẻ (nếu không có thì trên bên trái)** (mặc định): ở chỗ mà card template của thẻ dành cho nó, và ở góc trên bên trái trên các thẻ khác. Hoặc luôn ở một góc của vùng thẻ: trên bên phải, trên bên trái, dưới bên phải hoặc dưới bên trái. Góc đã chọn ở một phiên bản Omnia cũ được giữ nguyên. |
| **Hiện những gì sau thẻ này** | Tắt sẵn. Bật: các phần sau trong lượt của thẻ này và các lượt sau hiện ngay mà không cần bấm **Xem phần còn lại**; câu trả lời của chính thẻ này vẫn chờ ở mặt câu hỏi. |

Bấm **Lưu**; nút theo cài đặt mới từ thẻ tiếp theo. Một tiền tố hoặc tên field để trống được hiểu là
giá trị mặc định.

## Khi có gì đó trông không đúng

| Bạn thấy | Cần làm |
|---|---|
| Không có nút 💬 | Kiểm tra Conversation View đang bật cho note type của thẻ (**Interview Speaking** ở thanh bên → **Tính năng của note type**) và note của thẻ có một tag bắt đầu bằng tiền tố cuộc hội thoại (mặc định `thread::`), rồi chuyển sang thẻ tiếp theo: nút được vẽ khi một thẻ hiện ra. |
| Nút biến mất khỏi một note type của riêng bạn sau khi cập nhật Omnia | Conversation View giờ chạy theo từng note type. Thêm note type của bạn trong **Tính năng của note type**: nó được lưu ngay khi thêm. |
| Nút biến mất khỏi thẻ Interview Speaking | Conversation View đã bị tắt ở một phiên bản Omnia trước, và lựa chọn đó được giữ. Đánh dấu **Hiện nút** cho note type Interview Speaking. |
| Bảng ghi *Chưa có gì để hiện* | Chưa note nào của cuộc hội thoại có cả tag lượt lẫn tag phần. Thêm `thread-step::<số>` và `thread-part::<số>` cho các note chứa câu trả lời. |
| Một note không có trong bảng | Note đó không có tag phần, không có tag lượt, hoặc có lượt hay phần không phải số nguyên (`thread-step::intro`). Note không có tag phần được bỏ qua có chủ ý. |
| Câu hỏi hoặc câu trả lời trống | Note type dùng tên field khác. Chọn nó trong **Tính năng của note type** rồi chọn **Field câu hỏi**, **Field câu trả lời** và **Field câu trả lời dự phòng** của nó. |
| Hai lượt hiện sai thứ tự | Kiểm tra tag lượt của chúng: mỗi lượt cần một số riêng. |
| Note của một cuộc hội thoại khác xuất hiện | Chúng mang cùng tag cuộc hội thoại. Đặt cho mỗi cuộc hội thoại một tên riêng sau `thread::`. |
| Nút che mất một phần thẻ | Đặt **Vị trí** là **Trong thẻ (nếu không có thì trên bên trái)**, hoặc dời nó sang góc khác. |
| Nút nằm ở một góc của thẻ Interview Speaking | Note type vẫn dùng template của phiên bản 1.0.0. Hãy cập nhật mẫu trong Sample Library. Nếu nút vẫn ở góc, kiểm tra **Vị trí** đang là **Trong thẻ (nếu không có thì trên bên trái)**: góc đã chọn ở một phiên bản Omnia cũ được giữ nguyên. |
| Bảng ghi *Note này không còn nữa* | Note đã bị xóa khi thẻ của nó đang hiện. Chuyển sang thẻ tiếp theo. |
