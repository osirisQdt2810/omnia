# Hướng dẫn học Learning Quiz

## Mẫu này để làm gì

Mẫu này dùng để học một môn kỹ thuật theo từng bước nhỏ: một ngôn ngữ lập trình, một thư viện, một
hệ thống bạn cần hiểu. Mỗi thẻ hỏi một điều, và gần như thẻ nào cũng tự chấm điểm, nên lịch ôn đi
theo điều bạn thật sự biết chứ không theo nút bạn thích bấm. Note type đi kèm Omnia; thẻ là của
bạn.

## Cách mẫu hoạt động

| Thẻ | Bạn trả lời bằng cách | Điểm đến từ |
|---|---|---|
| **Quiz** | chọn một phương án, gõ một giá trị, hoặc chạm các dòng theo thứ tự | chính thẻ: nó biết bạn đúng hay sai |
| **Self** | trả lời thành tiếng, rồi bỏ tick những ý chính bạn thiếu | các dấu tick của bạn |

- **Một note tạo một thẻ**, theo một trong 13 dạng: đoán kết quả in ra, tìm lỗi, sắp thứ tự, giải
  thích vì sao, v.v. Một ô **What to do** (việc cần làm) dưới câu hỏi liệt kê các bước cho dạng đó.
- **Thẻ được nhóm theo module.** Các deck module được đánh số sao cho thứ tự A→Z cũng là thứ tự học,
  và thẻ mới đến theo thứ tự đã được thêm, nên một thẻ không bao giờ đến trước những thẻ mà nó dựa
  vào.
- **Memory Stages** biến kết quả của mỗi thẻ thành điểm của thẻ đó.

## Cách học

1. **Một lần:** cài mẫu (Tra cứu → Cài và cập nhật), thiết lập chấm điểm như liệt kê ở Chấm điểm,
   và đặt cho các deck những tùy chọn ở Tra cứu → Tùy chọn deck.
2. **Trước một module mới:** bấm vào deck của nó và đọc phần mô tả, gồm mục tiêu và bài học mà các
   thẻ lấy từ đó. Tốt nhất là học bài đó trước, khoảng 10 đến 20 phút: các thẻ kiểm tra bài học,
   chúng không thay cho nó.
3. **Mỗi ngày:** bấm vào deck gốc của môn, không phải một module, rồi bấm **Study Now**. Lượt ôn đến
   trước, rồi tới thẻ mới theo đúng thứ tự.
4. **Giữ số thẻ mới nhỏ và đều:** năm thẻ mỗi ngày tốt hơn ba mươi thẻ vào Chủ nhật.
5. **Khi một module học không tốt,** sai hơn khoảng một phần ba số thẻ, hãy dừng thẻ mới trong ngày,
   làm xong lượt ôn, và học lại bài của module trước khi học tiếp.

**Ở từng thẻ:** nghĩ trước, trả lời, rồi đọc mặt sau.

- **Có các phương án:** trả lời trong đầu trước, rồi bấm vào phương án khớp hoặc bấm phím số của nó.
- **Gõ một giá trị:** tự tính ra (dùng giấy cũng được), gõ vào, bấm Enter.
- **Các dòng cần sắp thứ tự:** hình dung cả quy trình, rồi chạm các dòng theo thứ tự chúng chạy.
- **Self:** trả lời thành tiếng, lật thẻ, bỏ tick từng ý chính bạn thiếu.
- **Không biết?** Bấm **0**, *I don't know* (không biết), hoặc Enter khi ô trống, thay vì đoán.
- **Trả lời sai?** Đọc lý do dưới lựa chọn của bạn, xem hình và phần giải thích, rồi nói lại đáp án
  đúng một lần bằng lời của bạn.

## Chấm điểm

Phần lớn thẻ tự chấm điểm: điều bạn chọn, gõ, chạm hay tick đều được đo, và điểm đó thay cho nút
bạn bấm. Hãy thiết lập các tính năng chấm điểm của Omnia một lần cho các deck chứa những thẻ này:

| Tính năng | Cho các deck này | Vì sao |
|---|---|---|
| **Memory Stages** | bật; *Expose to card templates* bật (mặc định); không cần thiết lập gì thêm | nó nhận điểm của mỗi thẻ và biến điểm đó thành mức chấm |
| **Auto Flip** | tắt cho các deck này | nó lật thẻ khi bạn còn đang nghĩ, và chấm Good cho thẻ Self trước khi bạn tick |
| **Overdue Guard** | bật | sau một thời gian nghỉ, nó chỉ hạ những điểm không được đo |
| **Grading Status** | hiện nhãn | nó cho biết tính năng nào sẽ chấm thẻ, và tính năng nào đã chấm |
| **Typing Accuracy** | không có tác dụng: cứ để nguyên | nó chỉ chấm ô gõ của Anki, còn các thẻ này có ô riêng |
| **Voice Answer** | không bắt buộc, để trả lời thẻ Quiz bằng giọng nói | điều bạn nói được chọn, gõ hoặc bấm như khi làm bằng tay, và được đo y như vậy; tự nó không chấm gì |

- **Tắt Auto Flip:** trong danh sách deck, bánh răng của deck → **Omnia: Auto-Flip…**, bỏ chọn *Tự
  lật trong deck này*. Làm vậy cho mọi deck chứa những thẻ này (cài đặt của deck cha không áp dụng
  cho deck con), hoặc để Auto Flip tạm dừng bằng Ctrl+J trong lúc học chúng.
- **Memory Stages:** đừng thêm **Learning Quiz** vào danh sách note type của nó (hoặc đặt *Field đáp
  án* là **(không chọn)**), để khung hỏi đáp của nó không hỏi thêm một câu dưới câu của thẻ.
- **Voice Answer, để trả lời thành tiếng:** nói số, chữ cái hoặc nội dung của lựa chọn, một giá trị,
  hoặc số của các dòng theo thứ tự; "không" hoặc "tôi không biết" là 0, và mỗi câu được đo như một cú
  bấm. Thẻ Self bị lật trước khi bạn đánh dấu: hãy trả lời thành tiếng mà không ghi âm.

**Ai quyết định.** Điểm bắt đầu là nút bạn bấm. Memory Stages thay nó bằng điểm đã đo, kể cả Again
và Easy; điểm đã đo không bao giờ là Easy. Overdue Guard đứng cuối và chỉ hạ những điểm không được
đo.

**Chấm điểm thật thà:**

- **Bấm 0 thay vì đoán.** Một lần đoán trúng được chấm Good và khiến thẻ quay lại quá muộn.
- **Trả lời trước khi nhìn các phương án.** Nhận ra một đáp án dễ hơn nhớ lại nó.
- **Bỏ tick nghiêm khắc** ở thẻ Self: một ý bạn chỉ nói được một nửa là ý thiếu.

**Tránh:**

- **Lật thẻ Quiz trước khi trả lời** (Show Answer hoặc Space): không có gì được đo, và nút bạn bấm
  chấm thẻ.
- **Để nguyên danh sách của thẻ Self khi bạn thiếu một ý:** khi không chạm vào danh sách, nút bạn
  bấm chấm thẻ.

## Tra cứu

### Thuật ngữ

- **Thẻ Quiz / thẻ Self:** hai card template. Thẻ Quiz tự kiểm tra câu trả lời của bạn; thẻ Self
  hiện câu trả lời mẫu và một danh sách để bạn tự đánh giá.
- **Dạng:** điều thẻ yêu cầu bạn làm, ghi bằng một mã hai chữ cái như PM (Predict the output).
- **Module:** một deck của môn học, được học theo thứ tự.
- **Ý chính (key points):** hai đến bốn ý mà câu trả lời của thẻ Self phải có.
- **Điểm đã đo:** điểm đặt theo điều bạn làm (một lựa chọn, một giá trị gõ, các lần chạm, dấu tick),
  không theo một nút.
- **Ô What to do:** các bước dưới mỗi câu hỏi cho dạng của nó; khi bạn đã trả lời một thẻ hai lần,
  ô thu lại thành một dòng với bước chính (bấm vào để mở).
- **Expose to card templates:** một cài đặt của Memory Stages đưa ID của mỗi thẻ cho template: nó
  giữ cho điểm báo muộn không rơi vào thẻ sau, và xáo các phương án.

### Hai card template

**Quiz.** Mặt trước hiện các nhãn (môn, module, vị trí của thẻ trong module, dạng), câu hỏi, đoạn
code nếu có, ô **What to do**, các bước của ví dụ bỏ dần, một hình khi hình là một phần của câu hỏi,
rồi tới khung trả lời; chân thẻ ghi những phím dùng được. Khi bạn trả lời, thẻ tô màu kết quả, hiện
lý do, báo điểm cho Omnia rồi tự lật: sau khoảng một giây nếu đúng, hai giây nếu sai. Mặt sau ghi
bạn đã trả lời gì ("You picked 2 · the answer is 3": bạn chọn 2, đáp án là 3; "You typed 0.3 · the
answer is 0.25": bạn gõ 0.3, đáp án là 0.25), liệt kê mọi phương án với ✓ hoặc ✗ cùng lý do, rồi tới
hình, phần giải thích, những thẻ nó dựa vào, nguồn và ID. Một dòng dưới phần giải thích cho biết
Omnia đã chấm thẻ hay bạn cần tự chấm ("grade yourself").

**Self.** Cho những gì chương trình không kiểm tra được: một ví dụ có lời giải, một câu "vì sao" cần
giải thích, một phép so sánh mở. Trả lời trong đầu hoặc nói to, lật thẻ, rồi bỏ tick từng ý chính bạn
thiếu. Lần chạm đầu tiên vào danh sách khiến thẻ bắt đầu báo "số ý được tick trên tổng số ý" cho
Omnia, và báo lại sau mỗi thay đổi; không đụng tới danh sách thì nút bạn bấm chấm thẻ.

### 13 dạng thẻ

Field **Format** chứa mã; thẻ hiện tên của dạng.

| ID | Dạng | Yêu cầu bạn | Thẻ · trả lời bằng |
|---|---|---|---|
| CQ | Concept check (kiểm tra khái niệm) | nhớ một thuật ngữ hoặc dữ kiện mà các thẻ sau dựa vào | Quiz · choice, hoặc Self |
| PM | Predict the output (đoán kết quả in ra) | nói chính xác một đoạn code in ra gì, khi đó không phải một con số | Quiz · choice |
| PT | Predict the value (đoán giá trị) | cho con số duy nhất (hoặc True/False) mà một đoạn code trả về | Quiz · typed |
| KC | Code cloze (điền code) | chọn token hoặc dòng còn thiếu của một mẫu code quen thuộc | Quiz · choice |
| PO | Put in order (sắp thứ tự) | sắp các bước của một quy trình theo đúng thứ tự | Quiz · order |
| SB | Spot the bug (tìm lỗi) | tìm dòng sai trong một đoạn code bị lỗi | Quiz · choice |
| WE | Worked example (ví dụ có lời giải) | nghiên cứu một bài đã giải với các bước có nhãn, rồi giải thích một bước | Self |
| FE | Faded example (ví dụ bỏ dần) | hoàn thành một ví dụ có lời giải mà các bước cuối bị để trống | Quiz · choice, hoặc Self |
| EW | Explain why (giải thích vì sao) | giải thích một cơ chế, hoặc điều gì xảy ra khi thay đổi một thứ | Self |
| CC | Compare (so sánh) | phân biệt hai thứ giống nhau ở một điểm | Quiz · choice |
| DL | Label the diagram (gọi tên trên hình) | gọi tên phần được đánh dấu "?" trên một hình | Quiz · choice |
| SC | Scenario (tình huống) | chọn cách làm tốt nhất cho một tình huống cụ thể | Quiz · choice |
| NE | Estimate (ước lượng) | ước lượng gần đúng một kích thước hay một số lượng | Quiz · typed |

**Choice.** Các phương án được đánh số trên màn hình; bấm vào một phương án hoặc bấm phím số của nó.
Phím **0**, hoặc nút *I don't know*, tính là sai và cho bạn xem đáp án. Các phương án được xáo lại ở
mỗi lần ôn, nên bạn nhớ đáp án chứ không nhớ vị trí. Ví dụ: với `print(7 // 2)` và các phương án 3,
3.5, 4 và 3.0, chọn 3.5 thì hiện lý do "đó là 7 / 2, phép chia thường" và 3 được đánh dấu là đáp án.

**Typed.** Gõ một giá trị rồi bấm Enter (hoặc *Check*); Enter khi ô trống nghĩa là "không biết". Giá
trị được đọc theo cách một lập trình viên viết nó:

| Bạn gõ | Được đọc là |
|---|---|
| 0.25, .25, 2.5e-1 | 0.25 |
| 1/4 | 0.25 |
| tensor(0.2500) | 0.25: phần bọc bên ngoài bị bỏ |
| True, false | đúng hoặc sai (true / false) |
| dấu cách ở bất kỳ đâu | bị bỏ qua |

Field **Accept** của thẻ cho biết lệch bao nhiêu vẫn tính là đúng: trong một khoảng (0.25 lệch không
quá 0.000001), trong một tỉ lệ của đáp án (10% cho một ước lượng), hoặc một vài cách viết khác. Không
có Accept thì chỉ đúng giá trị **Answer** mới được tính. Ví dụ: một cuốn sách 300 trang, mỗi trang
khoảng 400 chữ, tính bằng nghìn chữ: 120 lệch 10%, nên 110 và 130 là đúng, 100 thì không.

**Order.** Các dòng được xáo, không bao giờ ở đúng thứ tự. Chạm chúng theo thứ tự, bấm phím số
cạnh mỗi dòng, hoặc nói các số theo thứ tự (Voice Answer); *Reset* (làm lại) để bắt đầu lại. Chỉ khi mọi dòng đúng chỗ mới là đúng: một quy trình
sai thứ tự là quy trình sai. Khi đó mỗi dòng đặt sai chỗ hiện chỗ bạn đã đặt và chỗ đúng của nó
("2 → 4").

### Câu trả lời được chấm điểm thế nào

| Câu trả lời của bạn | Điểm |
|---|---|
| đúng, trong vòng 60 giây | Good |
| đúng, sau hơn 60 giây | Hard |
| sai, hoặc không biết | Again |
| một thẻ Quiz bị lật khi chưa trả lời | nút bạn bấm |

| Ở thẻ Self, bạn để lại | Điểm |
|---|---|
| mọi ý đều được tick | Good (Hard nếu bạn mất hơn 60 giây để trả lời) |
| một số ý được tick | Hard |
| không ý nào được tick | Again |
| danh sách không bị đụng tới | nút bạn bấm |

Ví dụ (Self): *Vì sao trung bình của 2, 4 và 9 bằng 5?* Bạn nói "cộng tất cả lại, rồi chia cho số
lượng"; mặt sau liệt kê ba ý chính và bạn nói được hai, nên bỏ tick ý thứ ba: Hard.

| Bước | Ai | Áp dụng cho | Làm gì |
|---|---|---|---|
| 0 | **Nút của bạn** | mọi thẻ | điểm khởi đầu |
| 1 | **Memory Stages** | thẻ Quiz đã trả lời, danh sách của thẻ Self đã được chạm | thay bằng điểm đã đo |
| 2 | **Overdue Guard** | thẻ trễ hạn mà điểm của nó không được đo | hạ Hard, Good hoặc Easy; không bao giờ nâng điểm |

- 60 giây là cài đặt *Trả lời chậm khi quá* của Memory Stages; ở thẻ Self nó được tính tới lúc bạn
  lật thẻ. Một thẻ bạn hay trả lời chậm thường hỏi quá nhiều thứ cùng lúc: hãy tách nó ra.
- **Grading Status** cho thấy điều này ngay khi nó diễn ra. Ở mặt trước của thẻ Quiz, nhãn có
  **Đố** và bảng chi tiết ghi Memory Stages "đang chờ trả lời bài kiểm tra"; ở mặt sau, nhãn nêu điểm
  và ai đặt điểm đó, ví dụ "→ Good do Memory Stages". Thẻ Self chỉ được liệt kê khi bạn đã chạm vào
  danh sách của nó.
- **Khi không có Omnia** (AnkiMobile, AnkiDroid, chế độ xem trước), khung trả lời vẫn hiện đúng sai,
  các phương án giữ thứ tự đã viết (các dòng của thẻ order vẫn được xáo), không có gì được báo về, và
  thẻ ghi "grade yourself" (tự chấm điểm): hãy dùng các nút.

### Các field

Tên field và thứ tự của chúng là cố định: trình nhập (importer) dựa vào chúng.

| Field | Chứa gì |
|---|---|
| **ID** | một khóa duy nhất như `PY-01-008` (môn, module, số thứ tự); là field đầu tiên, và là field Browse dùng để sắp xếp |
| **Track**, **Module**, **Seq** | môn học, module và vị trí của thẻ trong module (`8/12`), hiện thành nhãn |
| **Format** | mã hai chữ cái của dạng thẻ, như `PM` |
| **Grading** | `choice`, `typed`, `order` hoặc `self` |
| **Prompt** | câu hỏi |
| **Code** | đoạn code mà câu hỏi nói tới, ở dạng chữ thường hoặc đã tô màu |
| **Steps** | các bước của ví dụ có lời giải hoặc ví dụ bỏ dần, mỗi bước có một nhãn ngắn; bước để trống hiện "?" |
| **Options** | các phương án theo thứ tự lưu (A, B, C…); với thẻ order, các dòng theo đúng thứ tự |
| **AnswerKey** | chữ cái của phương án đúng: A cho phương án đầu tiên, B cho phương án thứ hai… |
| **OptionWhy** | mỗi phương án một dòng: vì sao nó đúng hay sai |
| **Answer** | typed: đáp án; Self: câu trả lời mẫu; choice: một ghi chú tùy chọn ở mặt sau |
| **Accept** | typed: giá trị, và những gì khác cũng được tính |
| **KeyPoints** | Self: danh sách ý chính, hai đến bốn ý |
| **Explanation** | một đến ba câu, ở mặt sau, dưới hình |
| **FigureFront** | hình hiện cùng câu hỏi: chỉ dùng hình không làm lộ đáp án |
| **FigureBack** | hình giải thích đáp án (không có nó thì FigureFront được hiện lại) |
| **Prereq** | ID của những thẻ trước mà thẻ này dựa vào |
| **Source** | bài học hoặc tài liệu mà thẻ lấy từ đó |
| **Verified** | đáp án đã được kiểm tra bằng cách nào; để trống, cùng với tag `verify`, khi chưa kiểm tra |
| **QuizCard**, **SelfCard** | note tạo thẻ nào: điền chữ (một chữ *x* là đủ) vào đúng một trong hai |

Trong trình soạn thảo, ngăn các mục của danh sách (Steps, Options, OptionWhy, KeyPoints) bằng `||`,
ví dụ `3 || 3.5 || 4 || 3.0`. Importer có thể viết chúng thành danh sách JSON, và Accept thành một
đối tượng như `{"value": 0.25, "abs_tol": 0.000001, "also": ["1/4"]}` (hoặc `"rel_tol": 0.1` cho
10%). Note có tag `verify` hiện một nhãn **verify** màu đỏ: hãy kiểm tra thẻ đó trước khi tin vào nó.

### Tùy chọn deck

Cho mỗi module một deck riêng, đánh số sao cho thứ tự chữ cái cũng là thứ tự học (*Môn::01 Cơ bản*,
*Môn::02 Hàm*…), và thêm thẻ của mỗi module theo thứ tự cần học. Sau đó gán cho các deck này một
preset như sau:

| Tùy chọn | Giá trị | Vì sao |
|---|---|---|
| New cards/day (của preset) | cao, ví dụ 999 | deck của một module không bao giờ được dừng trước, nếu không module sau sẽ bắt đầu khi module này chưa xong |
| New cards/day (*This deck*, trên deck gốc của môn) | số thẻ mới mỗi ngày của bạn, ví dụ 5 | giới hạn thật cho môn đó |
| Insertion order | Sequential | thẻ mới giữ thứ tự bạn đã thêm |
| New card gather order | Deck | các module lần lượt, mỗi module theo thứ tự bạn đã thêm thẻ |
| New card sort order | Order gathered | không xáo lại: đúng thứ tự học |
| New/review order | Show after reviews | ôn trước, rồi các thẻ mới trong ngày thành một khối có thứ tự |
| FSRS | bật, desired retention 0.90 | lịch ôn học từ những điểm đã đo |

Các lượt ôn vẫn trộn mọi module và mọi môn; chỉ thẻ mới đi theo thứ tự.

### Khi có gì đó trông không đúng

- **Thẻ tự lật trước khi tôi trả lời.** Auto Flip đang bật cho deck đó: tắt nó (Chấm điểm), hoặc tạm
  dừng bằng Ctrl+J.
- **Các phương án giữ nguyên thứ tự ở mọi lần ôn.** Memory Stages hoặc *Expose to card templates*
  của nó đang tắt, hoặc bạn đang ở một ứng dụng khác hay trong chế độ xem trước.
- **Ô What to do chỉ còn một dòng.** Bạn đã trả lời thẻ này ít nhất hai lần; bấm vào dòng đó.
- **Phím số không làm gì cả.** Bấm một lần vào thẻ để thẻ nhận bàn phím.
- **Điểm không phải nút tôi bấm.** Điểm đã đo đã thay nút; Grading Status cho biết ai đặt điểm.
- **Một câu trả lời gõ bị chấm sai nhưng thật ra đúng.** Nới mức lệch trong field Accept của thẻ,
  hoặc thêm cách viết vào `also`. Với đáp án bằng 0, hãy cho một mức lệch tuyệt đối.
- **Thẻ ghi "This card needs Options and an AnswerKey".** Điền cả hai: các phương án, và chữ cái của
  phương án đúng.

### Cài và cập nhật

*Tools → Omnia* → **Mẫu**, chọn **Learning Quiz** rồi bấm **Cài**. Việc cài tạo note type **Learning
Quiz**: các field, hai card template và giao diện của chúng. Bật **Memory Stages** nếu nó đang tắt;
không cần thiết lập gì trong đó cho note type này.

- **Có trong bộ sưu tập của bạn:** một note type trùng tên đã có đủ mọi field và card template. Bấm
  **Cập nhật** để đưa template và giao diện lên phiên bản này, hoặc **Đánh dấu đã cài** để chỉ ghi
  nhận, không đổi gì.
- **Có bản cập nhật:** bấm **Cập nhật**; field và note của bạn được giữ.
