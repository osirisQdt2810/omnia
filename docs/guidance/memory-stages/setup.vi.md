# Thiết lập một note type cho Memory Stages

## Cách dùng

Mỗi cài đặt trong khối của một [note type](../glossary/README.vi.md#note-type) làm gì. Bạn đặt
một lần cho mỗi note type, và một lần cho mỗi [card template](../glossary/README.vi.md#card-template);
không cài đặt nào là field mà note của bạn cần có.

### Các ngưỡng

| Cài đặt | Quyết định điều gì | Mặc định |
|---|---|---|
| **Choice khi khả năng nhớ dưới** | thẻ có [khả năng nhớ](../glossary/README.vi.md#fsrs-stability-và-retrievability) dưới mức này được hỏi dạng **choice**; thẻ mới, đang học, học lại và thẻ quên hôm nay luôn như vậy | 70% |
| **Gõ từ stability** và **Gõ từ khả năng nhớ** | đạt cả hai, thẻ được **gõ** không gợi ý; dưới chúng (và trên mốc choice) thẻ có **cue** | 7 ngày, 85% |
| **Vững từ stability** và **Vững từ khả năng nhớ** | thẻ **vững**: các thẻ đang chờ nó được mở, và mặt sau phát audio mức chắc | 21 ngày, 85% |
| **Số note mở mỗi ngày** | mỗi ngày bao nhiêu note của note type này mở một thẻ đang chờ, mạnh nhất trước | 10 |
| **Audio vừa từ stability** và **Audio vừa từ khả năng nhớ** | đạt cả hai, mặt sau phát audio mức vừa | 4 ngày, 80% |
| **Phạt cue** | câu trả lời có đo điểm mà kèm từng kiểu gợi ý bị trừ bao nhiêu | chữ đầu và cuối 3%, điền chỗ trống 5%, nửa đầu 8%, xáo chữ 10% |

### Mỗi card template

| Cài đặt | Làm gì | Để mặc định |
|---|---|---|
| **Field câu trả lời** | [field](../glossary/README.vi.md#field) mà thẻ hỏi bạn nhớ ra | *(không)*: thẻ tự nó không hỏi gì; chỉ **Audio mặt sau** có tác dụng |
| **Trả lời bằng** | *Gõ*: ô gõ hỏi (được thêm nếu template chưa có). *Nói*: không có ô; cue che các cụm từ khóa và bạn tự đánh dấu phần đã nói | *Gõ* |
| **Lựa chọn lấy từ** | field chứa các phương án sai: a \|\| b \|\| c, mỗi dòng một phương án, hoặc một danh sách | đáp án của các note khác |
| **Gợi ý** | cue che đáp án thế nào: điền chỗ trống, chữ đầu và cuối, nửa đầu, xáo chữ, hoặc **Ngẫu nhiên** (mỗi lượt một kiểu, trong các kiểu hợp với đáp án) | *Ngẫu nhiên* |
| **Cụm từ khóa** | với câu trả lời nói: các cụm mà cue che | không |
| **Ở dạng gõ, hỏi từ** | ở dạng gõ, thỉnh thoảng hỏi từ một field khác, có che đáp án: *Back* → *Example*, một phần số lượt ôn, **che đáp án** | không |
| **Nâng cao: Nhóm lựa chọn theo / Tách lựa chọn theo** | phương án sai lấy trước từ các note cùng nhóm, không bao giờ từ note có cùng giá trị "tách" | không |
| **Audio mặt sau** (không có field câu trả lời) | các field mà mặt sau phát audio: chưa chắc, vừa, chắc | không |
| **Mở sau** | thẻ bị khóa trong mỗi note tới khi thẻ của template được chọn trong note đó vững | *(luôn mở)* |

### Phần kiểm tra chặn những gì

Thay đổi dẫn tới một trong những điều sau hiện màu đỏ và không được lưu:

- một field hay card template mà note type không có;
- hỏi từ chính field câu trả lời (**Ở dạng gõ, hỏi từ** → **Field câu trả lời**);
- field được đổi sang chứa loại nội dung khác (chữ thay audio, audio thay ảnh);
- field được đổi sang trống ở mọi note;
- câu trả lời nói mà mặt sau không hiện field câu trả lời;
- các thẻ chờ nhau thành vòng.

Hiện màu vàng, và vẫn được lưu: field trống ở một số note (các note đó giữ field cũ), câu ví dụ
không tìm thấy đáp án, field chỉ dùng trong ô gõ hoặc điều kiện, lựa chọn không đọc được, cụm từ
khóa không có trong đáp án, template có bài kiểm tra riêng, note type cloze, và câu trả lời nói khi
Auto Flip ở chế độ Auto.

### Note type nhỏ nhất dùng được

Tạo note type *Basic+Example* với các field *Front*, *Back* và *Example*, và hai card template
(*Tools → Manage Note Types* → **Cards…**):

- **Card 1:** mặt trước `{{Front}}`, mặt sau `{{FrontSide}}<hr id=answer>{{Back}}<br>{{Example}}`.
- **Card 2:** mặt trước `{{Back}}`, mặt sau `{{FrontSide}}<hr id=answer>{{Front}}`.

Trong Memory Stages, thêm nó, đặt **Field câu trả lời** của Card 2 là *Front*, **Ở dạng gõ, hỏi
từ** *Back* → *Example*, và **Mở sau** *Card 1*. Phần kiểm tra ghi *✓ không có lỗi*.

## Khi có gì đó không đúng

| Bạn thấy | Vì sao, và nên làm gì |
|---|---|
| Thẻ không hỏi gì | Card template của nó chưa có **Field câu trả lời**. |
| Hai ô gõ | Ô gõ riêng của template hỏi một field khác; đặt **Field câu trả lời** là field mà ô đó hỏi. |
| Note type bạn thiết lập từ trước vẫn theo vai trò cũ | Nó được đọc như trước: template quan hệ mở sau template truth. Đổi một cài đặt bất kỳ của note type để lưu theo dạng mới. |
