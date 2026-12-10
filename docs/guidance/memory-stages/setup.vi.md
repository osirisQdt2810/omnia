# Thiết lập một note type cho Memory Stages

## Cách dùng

Mỗi cài đặt trong khối của một [note type](../glossary/README.vi.md#note-type) làm gì. Bạn đặt
một lần cho mỗi note type, và một lần cho mỗi [card template](../glossary/README.vi.md#card-template);
không cài đặt nào là field mà note của bạn cần có.

### Các ngưỡng

Mỗi loại một dòng; S là stability của thẻ, R là [khả năng nhớ](../glossary/README.vi.md#fsrs-stability-và-retrievability) của nó.

| Cài đặt | Quyết định điều gì | Mặc định |
|---|---|---|
| **Choice** khi R < … | thẻ dưới mức này được hỏi dạng **choice**; thẻ mới, đang học, học lại và thẻ quên hôm nay luôn như vậy | 70% |
| **Gõ** từ S ≥ … · R ≥ … | đạt cả hai, thẻ ở mức gõ: được **gõ** không gợi ý, và các cặp đổi field có thể áp dụng; dưới chúng (và trên mốc choice) thẻ có **cue** | 7 ngày, 85% |
| **Phạt cue** | câu trả lời có đo điểm mà kèm từng kiểu gợi ý bị trừ bao nhiêu | chữ đầu và cuối 3%, điền chỗ trống 5%, nửa đầu 8%, xáo chữ 10% |

Trong **Mở khóa**:

| Cài đặt | Quyết định điều gì | Mặc định |
|---|---|---|
| **Vững** từ S ≥ … · R ≥ … | thẻ **vững**: các thẻ đang chờ nó được mở | 21 ngày, 85% |
| **Số note mở mỗi ngày** | mỗi ngày bao nhiêu note của note type này mở một thẻ đang chờ, mạnh nhất trước | 10 |
| **Tạm giữ dưới** (mọi note type) | thẻ đã mở mà thẻ đi trước nó dưới mức này, hoặc bạn vừa quên nó, chờ một ngày | 80% |
| **Thẻ vừa mở lên trước** (mọi note type) | thẻ vừa mở lên đầu hàng thẻ mới | bật |

### Mỗi card template

Mỗi card template có một thẻ chọn dưới các ngưỡng: tên và trạng thái của nó (● luôn mở, 🔒 chờ
template mà nó mở sau, 🔓 đã mở ở một số note, kèm số note). Cài đặt của một thẻ chọn chia thành
bốn nhóm: **Cách hỏi**, **Đổi ở mức gõ**, **Mở khóa**, và **Nâng cao** (đang thu gọn). Nút **Xem
trước** của nó hiện lộ trình của một thẻ ngẫu nhiên (xem phần hướng dẫn).

| Cài đặt | Làm gì | Để mặc định |
|---|---|---|
| **Field câu trả lời** | [field](../glossary/README.vi.md#field) mà thẻ hỏi bạn nhớ ra, trong một ô: ô gõ riêng của template, nếu không có thì ô Memory Stages thêm vào. Gõ đáp án, hoặc nói và Voice Answer gõ giúp | *(không)*: thẻ tự nó không hỏi gì; chỉ các cặp đổi field có tác dụng |
| **Lựa chọn lấy từ** | field chứa các phương án sai: a \|\| b \|\| c, mỗi dòng một phương án, hoặc một danh sách | đáp án của các note khác |
| **Gợi ý** | cue che đáp án thế nào: điền chỗ trống, chữ đầu và cuối, nửa đầu, xáo chữ, hoặc **Ngẫu nhiên** (mỗi lượt một kiểu, trong các kiểu hợp với đáp án) | *Ngẫu nhiên* |
| **Nâng cao: Nhóm lựa chọn theo** | phương án sai của choice lấy trước từ các note có cùng giá trị field này với thẻ, nên khó phân biệt hơn. *Topic*: một từ "Health" nhận các từ "Health" khác trước. Chỉ các lựa chọn thêm từ note khác mới được nhóm: lựa chọn ghi sẵn trong **Lựa chọn lấy từ** giữ nguyên | không |
| **Nâng cao: Tách lựa chọn theo** | phương án sai không bao giờ có cùng giá trị field này với thẻ, nên đáp án gần đúng không bị đưa ra như phương án sai. *Word (family)*: "resilience" không bao giờ là lựa chọn cho "resilient". Chỉ các lựa chọn thêm từ note khác mới được tách: lựa chọn ghi sẵn trong **Lựa chọn lấy từ** giữ nguyên | không |
| **Đổi ở mức gõ: Tỉ lệ đổi** | tỉ lệ lượt ôn ở **Gõ** có đổi: 70% dùng field thứ hai của một cặp, 30% giữ field thứ nhất; dưới **Gõ** luôn dùng field thứ nhất. Mặt trước và mặt sau quyết định riêng | 70% |
| **Mặt trước: hỏi từ** | các cặp *field hiện ở mặt trước* → *field khác cùng loại nội dung* (chữ, audio, ảnh); lượt ôn có đổi hỏi từ một cặp, chọn ngẫu nhiên với cơ hội như nhau trong các cặp mà note có điền, có che đáp án (**che đáp án**). Bạn vẫn trả lời **Field câu trả lời**: đổi field chỉ thay manh mối. **+ Thêm** một cặp, ✕ để gỡ | không |
| **Mặt sau: phát audio** | các cặp *audio phát ở mặt sau* → *field audio khác*; lượt ôn có đổi phát một trong số đó thay vào | không |
| **Mở khóa: Mở sau** | thẻ bị khóa trong mỗi note tới khi thẻ của template được chọn trong note đó vững | *(luôn mở)* |

### Phần kiểm tra chặn những gì

Lỗi của một cặp hiện bằng chữ nhỏ dưới cặp đó, trong thẻ chọn của template; các lỗi khác ở dưới
tên note type. Thẻ chọn có lỗi chặn lưu có chấm đỏ. Thay đổi dẫn tới
một trong những điều sau hiện màu đỏ và không được lưu:

- một field hay card template mà note type không có;
- một cặp có field thứ hai là **Field câu trả lời**;
- field được đổi sang chứa loại nội dung khác (chữ thay audio, audio thay ảnh), hoặc một cặp ở mặt
  sau không phải audio;
- field được đổi sang trống ở mọi note;
- một cặp làm hỏng thẻ, hoặc làm mặt trước trống, khi được thử trên tối đa 20 note của bạn (lỗi
  trong script riêng của template không phát hiện được theo cách này);
- các thẻ chờ nhau thành vòng.

Hiện màu vàng, và vẫn được lưu: field trống ở một số note (các note đó giữ field cũ), câu ví dụ
không tìm thấy đáp án hoặc đáp án vẫn hiện trên thẻ đã thử, field thứ nhất của một cặp mà mặt của nó
không hiện, lựa chọn không đọc được, template có bài kiểm tra riêng, và note type cloze.

### Note type nhỏ nhất dùng được

Tạo note type *Basic+Example* với các field *Front*, *Back* và *Example*, và hai card template
(*Tools → Manage Note Types* → **Cards…**):

- **Card 1:** mặt trước `{{Front}}`, mặt sau `{{FrontSide}}<hr id=answer>{{Back}}<br>{{Example}}`.
- **Card 2:** mặt trước `{{Back}}`, mặt sau `{{FrontSide}}<hr id=answer>{{Front}}`.

Trong Memory Stages, thêm nó, đặt **Field câu trả lời** của Card 2 là *Front*, thêm cặp *Back* →
*Example* ở **Mặt trước: hỏi từ**, và đặt **Mở sau** là *Card 1*. Phần kiểm tra ghi *✓ không có
lỗi*.

## Khi có gì đó không đúng

| Bạn thấy | Vì sao, và nên làm gì |
|---|---|
| Thẻ không hỏi gì | Card template của nó chưa có **Field câu trả lời**. |
| Hai ô gõ | Ô gõ riêng của template hỏi một field khác; đặt **Field câu trả lời** là field mà ô đó hỏi. |
| Note type bạn thiết lập từ trước vẫn theo vai trò cũ | Nó được đọc như trước: template quan hệ mở sau template truth. Đổi một cài đặt bất kỳ của note type để lưu theo dạng mới. |
