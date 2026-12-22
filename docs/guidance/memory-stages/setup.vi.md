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
| **Phạt điểm cue** | câu trả lời có đo điểm mà kèm từng kiểu gợi ý bị trừ bao nhiêu | chữ đầu và cuối 3%, điền chỗ trống 5%, nửa đầu 8%, xáo chữ 10% |

Trong **Mở khóa**:

| Cài đặt | Quyết định điều gì | Mặc định |
|---|---|---|
| **Vững** từ S ≥ … · R ≥ … | thẻ **vững**: các thẻ đang chờ nó được mở | 21 ngày, 85% |
| **Số note mở mỗi ngày** | mỗi ngày bao nhiêu note của note type này mở một thẻ đang chờ, mạnh nhất trước | 10 |
| **Tạm giữ dưới** (mọi note type) | thẻ đã mở mà thẻ đi trước nó dưới mức này, hoặc bạn vừa quên nó, chờ một ngày | 80% |
| **Thứ tự thẻ** | với mỗi card template, nó mở sau thẻ nào: nó bị khóa trong mỗi note tới khi thẻ của template được chọn trong note đó vững | *(luôn mở)* |
| **Thẻ vừa mở lên trước** (mọi note type) | thẻ vừa mở lên đầu hàng thẻ mới | bật |

### Mỗi card template

Mỗi card template có một thẻ chọn dưới các ngưỡng: tên và trạng thái của nó (● luôn mở, 🔒 chờ
template mà nó mở sau, 🔓 đã mở ở một số note, kèm số note). Phần của nó có ba mục: **Đáp án**
(field câu trả lời và, khi đã đặt field đó, hai tab **Level 1** và **Level 2**, mỗi tab có **Dạng
hỏi** riêng), **Đổi** và **Nâng cao** (đang thu gọn). Nút **Xem trước** của nó hiện lộ trình của một
thẻ ngẫu nhiên (xem phần hướng dẫn).

| Cài đặt | Làm gì | Để mặc định |
|---|---|---|
| **Field câu trả lời** | [field](../glossary/README.vi.md#field) mà thẻ hỏi bạn nhớ ra, trong một ô: ô gõ riêng của template, nếu không có thì ô Memory Stages thêm vào. Gõ đáp án, hoặc nói và Voice Answer gõ giúp | *(không)*: thẻ tự nó không hỏi gì, mục **Đáp án** không hiện gì thêm, chỉ các cặp đổi field có tác dụng |
| **Dạng hỏi: Choice, Cue, Gõ** (mỗi mức) | các dạng thẻ có thể được hỏi ở mức đó. Dạng cần mà không được chọn nhường cho dạng khó hơn kế tiếp đang được chọn, nếu không thì dạng dễ hơn gần nhất; không chọn dạng nào thì thẻ giữ nguyên như template | cả ba được chọn; Level 2 bắt đầu bằng dấu chọn của Level 1 |
| **Lựa chọn lấy từ** (cạnh Choice) | field chứa các phương án sai: a \|\| b \|\| c, mỗi dòng một phương án, hoặc một danh sách | đáp án của các note khác |
| **Gợi ý** (cạnh Cue) | cue che đáp án thế nào: điền chỗ trống, chữ đầu và cuối, nửa đầu, xáo chữ, hoặc **Ngẫu nhiên** (mỗi lượt một kiểu, trong các kiểu hợp với đáp án) | *Ngẫu nhiên* |
| **Nâng cao: Nhóm lựa chọn theo** | phương án sai của choice lấy trước từ các note có cùng giá trị field này với thẻ, nên khó phân biệt hơn. *Topic*: một từ "Health" nhận các từ "Health" khác trước. Chỉ các lựa chọn thêm từ note khác mới được nhóm: lựa chọn ghi sẵn trong **Lựa chọn lấy từ** giữ nguyên | không |
| **Nâng cao: Tách lựa chọn theo** | phương án sai không bao giờ có cùng giá trị field này với thẻ, nên đáp án gần đúng không bị đưa ra như phương án sai. *Word (family)*: "resilience" không bao giờ là lựa chọn cho "resilient". Chỉ các lựa chọn thêm từ note khác mới được tách: lựa chọn ghi sẵn trong **Lựa chọn lấy từ** giữ nguyên | không |
| **Đổi: Đổi khi** S ≥ … · R ≥ … | đạt cả hai thì các cặp đổi field của thẻ có thể áp dụng; thẻ mới, đang học hoặc học lại và lượt Level 2 không bao giờ đổi. **Giống mức Gõ** theo lại dòng **Gõ** của note type | dòng **Gõ** (7 ngày, 85%) |
| **Tỉ lệ đổi** | tỉ lệ lượt ôn sau mốc **Đổi khi** có đổi: 70% dùng field thứ hai của một cặp, 30% giữ field thứ nhất; trước mốc đó luôn dùng field thứ nhất. Mặt trước và mặt sau quyết định riêng | 70% |
| **Đổi ở mặt trước** | các nhóm: *field hiện ở mặt trước* → *bất kỳ field nào khác*, dù chứa gì; lượt ôn có đổi dùng một nhóm, chọn ngẫu nhiên với cơ hội như nhau trong các nhóm mà note có điền field thứ hai, có che đáp án trong chữ (**che đáp án**). Bạn vẫn trả lời **Field câu trả lời**: đổi field chỉ thay manh mối. Nhấn mũi tên để chuyển **→** (một chiều) thành **↔** (hai chiều: mỗi field vào chỗ field kia); **+** liên kết thêm một cặp đổi cùng nhóm (một câu và audio của nó); **+ Thêm** một nhóm; ✕ gỡ một cặp liên kết, hoặc ở dòng của chính nhóm thì gỡ cả nhóm cùng các cặp liên kết của nó. Hai loại nội dung khác nhau thì được cảnh báo, và bị từ chối khi nằm trong thẻ HTML hay script | không |
| **Đổi ở mặt sau** | các nhóm như vậy cho mặt sau: *field mặt sau hiện* → *bất kỳ field nào khác*, thường là audio; field câu trả lời chỉ được đổi chỗ (↔) | không |

### Level 2

Khi thẻ đã vững, Level 2 hỏi một đáp án khác của note. Cài đặt của nó chia thành năm nhóm: **Điều
kiện vào**, **Dạng hỏi**, **Các đáp án**, **Nấc thang** và **Xem trước**.

| Cài đặt | Làm gì | Để mặc định |
|---|---|---|
| **Level 2 từ** S ≥ … · R ≥ … | đạt cả hai thì thẻ được hỏi ở Level 2; một lần quên đưa nó về Level 1 | 30 ngày, 90% |
| **Các đáp án** (+ Thêm) | tối đa năm đáp án có nhãn, mỗi đáp án từ một field; mỗi lượt Level 2 chọn một đáp án mà note có, cùng khả năng | không: thẻ ở lại Level 1 |
| **Nhãn** | hiện thành nhãn nhỏ trên thẻ | — |
| **Field** | field chứa các mục của đáp án (*tough; hardy*) | — |
| **Các mục** | cách tách field: **Tự động** (các mục của danh sách, nếu không thì ở `;` `\|` `·`, xuống dòng, dấu phẩy ngoài ngoặc), hoặc **Tự viết**: một biểu thức chính quy hoặc lớp Python của bạn, được kiểm tra trên tối đa 20 note trước (**Kiểm tra** hiện từng note một: field là **Đầu vào**, các mục đọc được là **Đầu ra**; ↻ để xem note khác) | Tự động |
| **Phần đáp án** | phần nào của mỗi mục là đáp án: **Tự động** (bỏ từ loại ở đầu, cắt ở ` (` hoặc `:`), hoặc **Tự viết** như trên | Tự động |
| **Field âm thanh** | field chứa audio của các mục: mặt sau chỉ phát audio của mục được hỏi, khớp theo nguyên từ trong tên tệp | không |
| **Khi không có audio** | **Đọc bằng TTS** hoặc **Không có âm thanh** cho mục không có audio | Đọc bằng TTS |
| **Lên nấc sau** / **Xuống nấc sau** | bao nhiêu câu đúng (Good, Easy) hoặc sai (Again, Hard) liên tiếp đưa một đáp án lên hoặc xuống nấc thang: Level 1 → choice → cue → gõ; sai ở choice luôn đưa nó về Level 1 | 1 / 1 |
| **Thưởng Level 2** (mọi note type, cạnh **Nói đáp án ở choice: phạt**) | câu trả lời ở Level 2 được cộng bao nhiêu trước khi chấm: điểm s thành R + (1 − R) × s (sau phạt của cue), nên sai là Hard chứ không phải Again, và câu đúng hoàn toàn vẫn là 100%; 0% chấm Level 2 như Level 1 | 50% |

### Phần kiểm tra chặn những gì

Lỗi của một cặp hiện bằng chữ nhỏ dưới cặp đó, trong thẻ chọn của template; điều phần kiểm tra
nói về **Field câu trả lời** hiện bằng chữ nhỏ ngay dưới nó; các lỗi khác ở trên cùng phần cài đặt
của note type. Thẻ chọn có lỗi chặn lưu có chấm đỏ. Thay đổi dẫn tới một trong những điều sau hiện
màu đỏ và không được lưu:

- một field hay card template mà note type không có;
- ở mặt trước, một cặp làm di chuyển **Field câu trả lời**; ở mặt sau, một cặp một chiều (→) tới
  hoặc từ nó: ở đó đáp án chỉ được đổi chỗ (↔), để mặt sau vẫn hiện đáp án;
- field được đổi sang chứa loại nội dung khác (chữ thay audio, audio thay ảnh) ở chỗ mặt của nó
  dùng field bị thay bên trong thẻ HTML hay script;
- field được đổi sang, hoặc **Field câu trả lời**, trống ở mọi note;
- một cặp làm hỏng thẻ, hoặc làm mặt trước trống, khi được thử trên tối đa 20 note của bạn (lỗi
  trong script riêng của template không phát hiện được theo cách này);
- các thẻ chờ nhau thành vòng.

Hiện màu vàng, và vẫn được lưu: field được đổi sang chứa loại nội dung khác ở mọi chỗ khác, field
được đổi sang trống ở một số note (các note đó giữ field cũ), câu ví dụ
không tìm thấy đáp án hoặc đáp án vẫn hiện trên thẻ đã thử, field thứ nhất của một cặp mà mặt của nó
không hiện, lựa chọn không đọc được, field câu trả lời có giá trị trông như mã định danh, template có
bài kiểm tra riêng, và note type cloze. **Field câu trả lời** trống ở một số note được ghi bằng chữ
nhỏ màu xám dưới nó, và vẫn được lưu: thẻ của các note đó không được hỏi.

### Note type nhỏ nhất dùng được

Tạo note type *Basic+Example* với các field *Front*, *Back* và *Example*, và hai card template
(*Tools → Manage Note Types* → **Cards…**):

- **Card 1:** mặt trước `{{Front}}`, mặt sau `{{FrontSide}}<hr id=answer>{{Back}}<br>{{Example}}`.
- **Card 2:** mặt trước `{{Back}}`, mặt sau `{{FrontSide}}<hr id=answer>{{Front}}`.

Trong Memory Stages, thêm nó, đặt **Field câu trả lời** của Card 2 là *Front*, thêm cặp *Back* →
*Example* ở **Đổi ở mặt trước**, và đặt **Thứ tự thẻ** của nó là *mở sau Card 1*. Phần kiểm tra ghi *✓ không có
lỗi*.

## Khi có gì đó không đúng

| Bạn thấy | Vì sao, và nên làm gì |
|---|---|
| Thẻ không hỏi gì | Card template của nó chưa có **Field câu trả lời**, hoặc không dạng hỏi nào được chọn. |
| Hai ô gõ | Ô gõ riêng của template hỏi một field khác; đặt **Field câu trả lời** là field mà ô đó hỏi. |
| Note type bạn thiết lập từ trước vẫn theo vai trò cũ | Nó được đọc như trước: template quan hệ mở sau template truth. Đổi một cài đặt bất kỳ của note type để lưu theo dạng mới. |
