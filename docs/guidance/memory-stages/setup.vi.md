# Thiết lập một note type cho Memory Stages

## Cách dùng

Một [note type](../glossary/README.vi.md#note-type) cần gì để Memory Stages chạy với nó: một vai
trò cho mỗi [card template](../glossary/README.vi.md#card-template), và, cho khung hỏi đáp,
[field](../glossary/README.vi.md#field) nào của bạn đóng vai nào. Vai trò không phải là field: bạn
không bao giờ cần thêm field tên Core hay Truth.

### Mỗi vai trò cần gì

| Vai trò | Dùng cho | Card template của nó phải có | Khi khung hỏi đáp tắt trên nó |
|---|---|---|---|
| **Core** | thẻ kiểm tra chính note đó: nghĩa → từ, từ → nghĩa | không cần gì đặc biệt. Khi khung hỏi đáp bật, mặt trước chỉ cần phần hỏi, ví dụ `{{Meaning}}`: khung tự hỏi | template tự hỏi; nút bạn bấm chấm nó, hoặc Typing Accuracy khi nó có ô gõ |
| **Truth (thẻ gõ)** | thẻ bạn thật sự nhớ ra đáp án. Độ vững của note được đọc từ nó, và các thẻ Relation mở khóa theo nó | một ô gõ ở mặt trước, ví dụ `{{type:Word}}`, hoặc khung hỏi đáp bật trên nó: cái nào cũng đo câu trả lời của bạn | không có ô gõ, ở deck mà Auto Flip chấm, phần kiểm tra cảnh báo: Good theo hẹn giờ không nói gì về việc bạn nhớ |
| **Relation** | thẻ về các từ liên quan của note: từ đồng nghĩa, các tiểu từ khác, word family | một câu hỏi riêng: không hỏi field đáp án đúng như thẻ Core hay Truth hỏi | template của nó tự hỏi như thường: khung hỏi đáp tắt trên thẻ Relation trừ khi bạn bật |
| **Không dùng** | mọi thứ khác | không cần gì | không tính vào độ vững của note, không bao giờ bị khóa |

- **Ít nhất một Core hoặc Truth.** Không có, không gì cho biết bạn nhớ note tới đâu, và trang không
  lưu.
- **Khi bạn thêm một note type**, template có ô gõ được đề xuất là Truth, mọi template khác là Core,
  không cái nào là Relation.
- **Không có template Truth**, hoặc chưa ôn thẻ Truth nào: thẻ Core yếu nhất đại diện cho note.

### Mỗi cài đặt của khung hỏi đáp làm gì

| Cài đặt | Nghĩa là gì | Bắt buộc? | Để ở *(không chọn…)* |
|---|---|---|---|
| **Field đáp án** | field bạn phải nhớ ra; lựa chọn hay chữ bạn gõ được so với nó | có, để có khung | *(không chọn)*: không có khung. Vai trò, giai đoạn và thẻ Relation vẫn chạy |
| **Cách trả lời** | *Gõ (Type)*: dạng cuối là một ô gõ. *Nói (Say)*: bạn nói đáp án, và đánh dấu các phần của gợi ý bạn đã nói | không | *Gõ (Type)* |
| **Field gợi ý** | một field chứa gợi ý, ví dụ câu ví dụ; đáp án được che bên trong nó | không | *(không chọn: chữ cái đầu, g___ u_)* |
| **Field cụm từ gợi ý** | các cụm từ khóa của đáp án, ngăn bằng \|\| hoặc mỗi dòng một cụm; gợi ý là đáp án với các cụm đó bị che | không | *(không chọn: field gợi ý)* |
| **Field lựa chọn** | các đáp án sai bạn tự viết: a \|\| b \|\| c, mỗi dòng một cái, hoặc một danh sách | không | *(không chọn: đáp án của note khác)* |
| **Field nhóm** | một field như *Section*: đáp án sai lấy trước từ các note cùng giá trị | không | *(không chọn: mọi note như nhau)* |
| **Field phân biệt** | một field như *Topic*: không đáp án sai nào lấy từ note cùng giá trị, vì đáp án của nó có thể cũng đúng | không | *(không chọn: không loại gì)* |
| **Hiện khung hỏi đáp** | khung cho note type này, bật hay tắt | không | bật, khi đã chọn field đáp án |
| **Khung** (một cột, theo từng card template) | khung trên các thẻ của template này | không | bật cho Core và Truth, tắt cho Relation và Không dùng |
| **Dạng câu hỏi thẻ hiển thị được** | bỏ chọn dạng mà thẻ của bạn không hỏi được; dạng gần nhất còn chọn sẽ được dùng | không | cả ba |

Một câu trắc nghiệm cần ba đáp án sai: khi field lựa chọn và các note khác không đủ, thẻ hỏi bằng
gợi ý thay vào đó.

### Note type nhỏ nhất chạy được

Tạo note type *Vocab* có hai field, *Word* và *Meaning*, và một card template, *Meaning → Word*
(*Tools → Manage Note Types* → **Cards…**):

- **Front template:** `{{Meaning}}`
- **Back template:** `{{FrontSide}}<hr id=answer>{{Word}}`

Trong Memory Stages, thêm *Vocab*, gán *Meaning → Word* vai trò **Core**, và đặt **Field đáp án** là
*Word*. **Kiểm tra note type này** ghi *Không thấy vấn đề nào.* Thêm vài note: mỗi thẻ mới hỏi bằng
bốn lựa chọn.

- **Để nó là Truth:** đổi vai trò thành **Truth (thẻ gõ)**. Muốn Typing Accuracy đo nó, thêm một ô
  gõ vào mặt trước: `{{Meaning}} {{type:Word}}`. Khi đó khung đưa các lựa chọn và gợi ý, còn ô gõ
  của bạn lo phần gõ.
- **Để thêm một thẻ Relation:** thêm field *Synonym* và card template thứ hai, *Synonym*: mặt trước
  `{{Word}}: a word that means the same?`, mặt sau `{{FrontSide}}<hr id=answer>{{Synonym}}`. Gán nó
  vai trò **Relation**. Nó bị khóa tới khi *Meaning → Word* đã vững.

## Khi có gì đó không đúng

**Kiểm tra note type này** liệt kê những gì trông chưa đúng ngay khi bạn thay đổi. Lỗi ghi *Chặn* sẽ
không được lưu (*Chưa lưu — …*) tới khi bạn sửa; các lỗi khác vẫn được lưu, kèm *Đã lưu, nhưng có
vẻ chưa ổn — …*.

| Phần kiểm tra ghi | Chặn? | Nghĩa là gì, và cách sửa |
|---|---|---|
| *Không loại thẻ nào là Truth hay Core, nên độ vững của note không đọc được từ đâu.* | Chặn | Gán ít nhất một card template vai trò Core hoặc Truth. |
| *Field đáp án "…" không phải là field của note type này.* | Chặn | Field đã bị đổi tên hoặc xóa. Chọn một field của nó, hoặc *(không chọn)*. |
| *Field gợi ý "…" không phải là field của note type này.* | Chặn | Tương tự: chọn field khác, hoặc *(không chọn…)*. |
| *Field cụm từ gợi ý "…" không phải là field của note type này.* | Chặn | Tương tự. |
| *Field lựa chọn "…" không phải là field của note type này.* | Chặn | Tương tự. |
| *Field nhóm "…" không phải là field của note type này.* | Chặn | Tương tự. |
| *Field phân biệt "…" không phải là field của note type này.* | Chặn | Tương tự. |
| *"…" vừa là field nhóm vừa là field phân biệt, nên nhóm không bao giờ được dùng.* | Chặn | Chọn field khác cho một trong hai. |
| *Loại thẻ Truth "…" không có ô gõ, mà Auto Flip lại chấm deck của nó.* | Cảnh báo | Thêm `{{type:Field}}` vào mặt trước, bật **Khung** của nó, hoặc tắt Auto Flip cho deck đó. |
| *Loại thẻ Relation "…" hỏi đáp án giống hệt "…".* | Cảnh báo | Nó là một thẻ chính: gán Core hoặc Truth, hoặc cho nó hỏi điều khác. |
| *Field đáp án "…" trống ở …% số note đã kiểm tra …* | Cảnh báo | Các note đó không có khung. Điền field, hoặc chọn field đang chứa đáp án. |
| *Field gợi ý chính là field đáp án "…", nên gợi ý sẽ lộ đáp án.* | Cảnh báo | Chữ cái đầu được hiện thay. Chọn field gợi ý khác, hoặc *(không chọn…)*. |
| *Không cụm nào trong "…" có trong đáp án ở …% số note …* | Cảnh báo | Viết mỗi cụm từ khóa như nó có trong đáp án. |
| *Field lựa chọn "…" không đọc được ở …% số note có ghi nó …* | Cảnh báo | Ghi các lựa chọn dạng a \|\| b \|\| c, mỗi dòng một cái, hoặc một danh sách. |
| *Đây là note type cloze …* | Cảnh báo | Một field đáp án không chứa được chỗ trống khác nhau cho từng thẻ: tắt **Hiện khung hỏi đáp**. |
| *Loại thẻ "…" tự chạy bài kiểm tra và tự báo điểm …* | Cảnh báo | Khung không được vẽ trên nó. Không cần sửa; tắt **Khung** của nó để hết cảnh báo. |
| *Đáp án được nói to và Auto Flip, ở chế độ Auto, tự lật mặt câu hỏi của "…".* | Cảnh báo | Để đánh dấu những phần bạn đã nói, chuyển Auto Flip sang *Semi-auto*, hoặc tạm dừng nó (Ctrl+J). |
