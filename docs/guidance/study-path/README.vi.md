# Study Path

## Cách dùng

Study Path mở phần luyện phỏng vấn của bạn từng bước một: bài học trước, phần luyện tập khi các
bài học của một chủ đề đã [vững](../memory-stages/terms.vi.md#vững), và thẻ Mock khi phần luyện
tập của chủ đề đã vững. Nó đi kèm mẫu **Interview Prep**, cho hai
[note type](../glossary/README.vi.md#note-type) của mẫu.

1. **Cài Interview Prep.** Trong *Tools → Omnia* → **Mẫu**, chọn **Interview Prep** rồi bấm
   **Cài**. Đã có Learning Quiz hoặc Interview Speaking? Bấm **Cập nhật**: note của bạn và lịch
   sử của chúng được giữ. Khi đó Study Path được bật cho cả hai note type: thẻ **Learning Quiz**
   là bài học (**Học**), thẻ **Interview Speaking** là phần luyện tập (**Luyện tập**), và thẻ
   **Mock** của nó là buổi phỏng vấn thử (**Mock**).
2. **Gắn tag chủ đề cho từng note.** Cho một bài học và phần luyện tập dùng bài đó cùng một tag
   dưới `topic::`, sâu bao nhiêu cấp tùy bạn: nhánh, rồi phần, rồi kỹ thuật, ví dụ
   `topic::networking::naming::dns` cho cả hai. Một tag gồm mọi tag bên dưới nó:
   `topic::networking::naming` gồm `topic::networking::naming::dns`.
3. **Học các bài.** Một note luyện tập phải chờ, ở trạng thái
   [tạm hoãn](../glossary/README.vi.md#tạm-hoãn), cho tới khi 90 % bài học của chủ đề đã vững
   (**Một chủ đề đã học xong khi đạt**): một bài học vững khi nó đã bền 3 ngày (**Bài học vững
   sau**) và bạn vẫn nhớ được ở mức 85 % (**…và vẫn nhớ được ở mức**). Mỗi ngày mở tối đa 3 note
   luyện tập (**Số note luyện tập mở mỗi ngày**), theo thứ tự deck dạy, và một thông báo ngắn ở
   cuối cửa sổ cho biết phần nào vừa mở.
4. **Luyện tập, rồi phỏng vấn thử.** Một thẻ Mock mở khi 90 % thẻ luyện tập của chủ đề đã vững
   (**Một chủ đề đã luyện xong khi đạt**), sau 7 ngày (**Thẻ luyện tập vững sau**), mỗi ngày 1 thẻ
   (**Số thẻ Mock mở mỗi ngày**). Gắn tag của một phần cho thẻ Mock
   (`topic::networking::naming`) thì nó chờ mọi kỹ thuật của phần đó; gắn tag của một nhánh
   (`topic::networking`) thì nó chờ mọi phần của nhánh.
5. **Xem bản đồ của bạn.** Bản đồ nằm trong khung **Interview Prep**, dưới phần trạng thái: chuỗi
   ngày học và những gì mở hôm nay, **Sắp mở khóa** (còn bao nhiêu thẻ phải vững, và **Học các thẻ
   này** mở chúng trong Browse), rồi hai chế độ xem. **Deck** là nơi học: mỗi nhánh một thẻ, các
   phần của nó nằm bên trong, mỗi deck giai đoạn (Học → Phỏng vấn → Mock) kèm số thẻ **đến hạn**
   hôm nay, thẻ **mới** đã mở cho bạn và thẻ **đang khóa** còn bị giữ. **Chủ đề** là những gì bạn
   đã biết: cây chủ đề (nhánh → phần → kỹ thuật), trạng thái từng chủ đề, các deck chứa thẻ của nó
   và phần nó mở tiếp theo. Chọn một chủ đề: luồng của nó chạy từ bài học tới các note phỏng vấn
   mà chúng mở, rồi Mock của phần và của nhánh, xanh lá chỗ đã vững và nét đứt chỗ còn chờ, và
   **Học phần này → mở khóa phần kia** nói điều đó bằng con số. **Các bước và note đang chờ…** liệt
   kê các bước theo thứ tự, **Bạn đang ở đây**, và vì sao các note của nó đang chờ.
6. **Sắp xếp deck, nếu bạn muốn.** Giữ mỗi nhánh một deck, mỗi phần một deck bên trong nhánh, và
   một deck giai đoạn trong mỗi phần (`1 Learn`, `2 Interview`, `3 Mock`), thêm `9 Track Mock`
   trong nhánh cho các thẻ Mock về cả nhánh: ví dụ
   `Interview::01 Networking::02 Naming::1 Learn`. Các tên này nằm ở **Tag chủ đề và deck**, mỗi
   tên chọn từ các deck của bạn; **Thêm deck…** thêm một tên bạn chưa có. Bấm
   **Sắp xếp deck…**: nó liệt kê mọi thay đổi trước, và **Chuyển** đưa từng thẻ vào deck giai đoạn
   của phần mà tag chủ đề của thẻ chỉ tới. Một tag tìm deck của nó theo tên deck, kể cả dạng viết
   tắt (`topic::web-dev::http-apis` tìm thấy `01 Web Development::02 HTTP and APIs`), hoặc theo deck
   đang chứa phần lớn thẻ của nó, nên deck bạn đổi tên vẫn giữ chủ đề của nó. Thẻ được chuyển,
   không bao giờ tạo lại: lịch sử của thẻ được giữ.
   Giữ mỗi chủ đề một deck con trong `1 Learn` (`1 Learn::03 Replication`) thì phần luyện phỏng
   vấn của chủ đề đó được đặt cạnh nó, cùng tên: `2 Interview::03 Replication`. Câu hỏi về nhiều
   chủ đề vào `2 Interview::99 Cross-topic` của phần chứa nó; `3 Mock` vẫn là một deck cho mỗi
   phần, và các câu hỏi tiếp theo của một buổi phỏng vấn thử nằm cạnh buổi đó.

### Ví dụ

Bạn thêm ba note Learning Quiz có tag `topic::networking::naming::dns`, và một note Interview Speaking
*Walk me through what happens when you open a website* với cùng tag đó. Note luyện tập phải chờ.
Vài ngày sau, ba bài học đã vững: thông báo ở cuối cửa sổ ghi *Đã mở luyện tập: dns (+1)*, và thẻ
câu hỏi của nó tới cùng các thẻ mới của bạn.

## Lưu ý

- **Note bạn đã bắt đầu không bao giờ bị giữ lại**, trừ khi bạn bật **Giữ lại cả note tôi đã bắt
  đầu**.
- **Note đã mở không bao giờ bị khóa lại**, kể cả khi sau đó một bài học bị quên bớt.
- **Thẻ bạn tự tạm hoãn được để nguyên**: Study Path chỉ bỏ tạm hoãn những thẻ nó đã giữ.
- **Memory Stages vẫn chạy bên trong một note đã mở**: Full conversation mở sau các thẻ Question của nó.
- **Tắt Study Path** cho mọi note type sẽ bỏ tạm hoãn mọi thẻ nó đã giữ. Đóng Anki hay lưu một cài
  đặt thì các thẻ vẫn bị giữ.
- **Một tag chủ đề không bài học nào mang thì không giữ gì lại**: bản đồ liệt kê nó để bạn sửa
  cách viết.
- **Không dùng FSRS** thì interval của thẻ được dùng thay cho stability.
- **Hai máy tính** có thể mỗi máy mở đủ số note của ngày trước khi đồng bộ.
- **Conversation View** hiện cùng các khóa đó trên các lượt của một cuộc hội thoại phỏng vấn:
  lượt còn bị giữ thì mờ đi kèm lý do, và một chip chủ đề ở đó mở khung này ở chủ đề đó.
- **Một khóa học có lộ trình riêng**: một gói mẫu kèm cài đặt Study Path riêng sẽ giữ các cài đặt
  đó, cùng bản đồ của nó, trong khung của chính nó; cài đặt nào bạn chưa từng đổi ở đó sẽ theo các
  bản cập nhật của mẫu. Ở chủ đề không có thẻ luyện tập nào của gói, thẻ Mock của nó chờ thẳng các
  bài học.

## Khi có gì đó không đúng

| Bạn thấy | Cách xử lý |
|---|---|
| Note luyện tập không bao giờ mở | Các bài học của chủ đề chưa vững. Chọn chủ đề ở **Chủ đề**: nó cho biết còn cần bao nhiêu thẻ |
| Một note luyện tập mở ngay | Chủ đề của nó không có bài học (kiểm tra cách viết tag), hoặc bạn đã bắt đầu note đó |
| Bản đồ ghi lộ trình bắt đầu ở đây | Cài hoặc cập nhật **Interview Prep**, và bật hai note type của nó ở **Study Path** (**Học: Learning Quiz**, **Luyện phỏng vấn: Interview Speaking**) |
| *Chưa có gì trên lộ trình* | Bật Study Path cho các note type của khóa học, ở trang của nó, và gắn tag `topic::…` cho note |
| Thẻ bị tạm hoãn mà bạn không biết vì sao | Trong Browse, tìm `has-cd:omsp is:suspended`: đó là các thẻ chờ Study Path. Bỏ tạm hoãn một thẻ sẽ mở nó |
| **Sắp xếp deck** để lại một số thẻ | Thẻ trong [filtered deck](../glossary/README.vi.md#filtered-deck) chờ tới khi bạn học deck đó; thẻ không có nhánh cần một deck nhánh, hoặc một chủ đề có các từ mà tên deck đó viết ra; chủ đề khớp với hai deck cùng tên thì bị bỏ qua |
| *Các deck của bạn đã đổi từ lúc xem trước* | Bấm **Sắp xếp deck…** lần nữa và xem danh sách mới |

## Ở đâu

- *Tools → Omnia* → **Mẫu** → **Interview Prep** hoặc **IELTS (Academic)**: bản đồ của khóa học, và các
  cài đặt Study Path của nó ở **Tính năng của note type**.
- Tìm *Study Path* trong *Tools → Omnia* sẽ thấy nó ở trang của từng khóa học.
- **Các note type có cài đặt riêng**, ở cuối các cài đặt Study Path của **Interview Prep**: những
  [note type](../glossary/README.vi.md#note-type) bạn đã thêm vào Study Path hoặc đã đặt vai trò trước
  đây. Tắt nó hoặc đổi vai trò ở đó.
