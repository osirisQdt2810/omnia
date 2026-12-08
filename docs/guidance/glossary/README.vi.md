# Thuật ngữ

Các từ mà hướng dẫn của Omnia dùng, mỗi từ giải thích một lần. Các tab bắt đầu bằng **Anki** là
thuật ngữ của chính Anki; các tab bắt đầu bằng **Omnia** là những gì Omnia thêm vào. Một từ có liên
kết trong bất kỳ hướng dẫn nào sẽ mở mục của nó ở đây.

Mỗi thuật ngữ nói **Là gì**, có hình minh họa khi hình giúp hiểu rõ hơn, và kết thúc bằng một
**Ví dụ**. Phần lớn ví dụ theo cùng một thẻ: bạn nhấn Good ngày 1/11, FSRS xếp lịch 10 ngày (đến hạn
11/11), và bạn mở lại nó ngày 31/12, trễ 50 ngày.

## Anki · Note và thẻ

### Note

**Là gì**

Một điều bạn học, lưu thành một bộ [field](#field). Anki tạo một hay nhiều [thẻ](#thẻ) từ mỗi note.

**Ví dụ**

Từ *reluctant*, cùng nghĩa *unwilling and hesitant*, là một note.

### Note type

**Là gì**

Khuôn của một note: nó có những [field](#field) nào, và những [card template](#card-template) nào
biến nó thành thẻ. *Basic* và *Cloze* có sẵn trong Anki; Sample Library cài thêm các note type làm
sẵn. Nhiều cài đặt của Omnia được chọn theo note type: Memory Stages chẳng hạn chỉ làm việc với các
note type bạn thêm vào trang của nó.

**Ví dụ**

*Basic* có hai field **Front** và **Back**. Trong Anki: *Tools → Manage Note Types*.

### Field

**Là gì**

Một phần có tên của note, như **Front**, **Back** hay **KeyPhrases**. Thẻ hiện một field ở chỗ
template của nó gọi tên.

![Cửa sổ Add: các field của một note, Front, Back và KeyPhrases, mỗi field một ô](images/11-key-phrases-field.png)

**Ví dụ**

`{{Back}}` trong template hiện field Back: *unwilling and hesitant*.

### Card template

**Là gì**

Trang mà Anki vẽ cho một thẻ, cả mặt trước và mặt sau: HTML với tên field trong cặp ngoặc nhọn kép.
Mỗi template của một note type tạo một thẻ cho mỗi note. Trên trang Memory Stages mỗi template được
giao một [vai trò](#vai-trò).

**Ví dụ**

Template mặt trước `{{Front}}` hiện *reluctant*. Trong Anki: **Browse** → một thẻ → **Cards…**.

### Thẻ

**Là gì**

Một câu hỏi Anki hỏi bạn, tạo từ một note bằng một card template của nó. Đó là thứ bạn ôn và chấm
điểm.

**Ví dụ**

Một note có note type gồm hai template, từ → nghĩa và nghĩa → từ, sẽ cho hai thẻ.

### Ô gõ

**Là gì**

Phần `{{type:Back}}` trong card template (thay Back bằng tên field bất kỳ). Anki vẽ nó thành một ô
nhập chữ ở mặt trước; ở mặt sau, Anki so từng chữ bạn gõ với field đó. Typing Accuracy chỉ chấm
những thẻ có ô gõ ở template mặt trước.

![Mặt trước của thẻ: câu hỏi, và ô gõ bên dưới với vài chữ đã gõ](images/01-typing-box.png)

**Ví dụ**

Thẻ hỏi *to make someone extremely interested*; bạn gõ *fasci…* vào ô.

## Anki · Ôn tập

### Nút chấm điểm

**Là gì**

**Again**, **Hard**, **Good** và **Easy**: bốn nút dưới mặt sau của thẻ. Again nghĩa là bạn quên;
Hard là bạn nhớ ra nhưng rất vất vả; Good là bạn nhớ ra; Easy là nhớ ra không cần cố. Anki gọi nút
kết thúc một lượt ôn là *ease* của nó (1 là Again, đến 4 là Easy), và xếp lịch cho thẻ theo đó:
FSRS tăng [stability](#fsrs-stability-và-retrievability) của thẻ sau Good nhiều hơn sau Hard.

**Ví dụ**

Ngày 1/11 bạn nhớ thẻ khá dễ và nhấn **Good**.

### Interval

**Là gì**

Khoảng Anki chờ trước khi hiện lại một thẻ: thời gian từ lượt ôn này tới lượt sau. Good ở một thẻ
bạn đã thuộc cho interval dài; Again cho interval ngắn. Nó được chọn ở lượt ôn, và không có gì làm
nó giảm khi bạn nghỉ, nên nó không nói được hôm nay bạn nhớ thẻ tới đâu: Memory Stages đọc
[retrievability](#fsrs-stability-và-retrievability) của thẻ thay vào, và chỉ dùng interval khi không
có FSRS.

![Browser: ngày Due và Interval của từng thẻ, 10 ngày cho hai thẻ đã ôn](images/04-browser.png)

**Ví dụ**

Good ngày 1/11, và FSRS xếp lịch 10 ngày: interval là 10 ngày.

### Đến hạn và quá hạn

**Là gì**

Một thẻ đến hạn vào ngày interval của nó hết, và quá hạn khi bạn ôn nó muộn hơn ngày đó, chẳng hạn
sau một thời gian nghỉ. Overdue Guard chỉ coi thẻ là quá hạn khi nó trễ một phần lớn so với interval
và trễ ít nhất vài ngày (**Trễ ít nhất** và **Và trễ ít nhất** trong trang của nó). Thẻ bạn chưa
từng ôn, thẻ mới hay đang học, không bao giờ quá hạn.

![Cột Due của Browser: một thẻ đến hạn hôm nay, một thẻ đến hạn từ vài tuần trước (quá hạn), một thẻ mới](images/04-browser.png)

**Ví dụ**

Thẻ đến hạn ngày 11/11. Mở ngày 31/12, nó trễ 50 ngày: gấp 5 lần interval 10 ngày, nên Overdue
Guard coi nó là quá hạn.

### Interval cũ

**Là gì**

[Interval](#interval) mà thẻ nhận ở lượt ôn gần nhất: con số FSRS đã xếp lịch lúc đó. Bạn xem nó ở
*Card info* và ở cột **Interval** của **Browse**, không phải trên các nút chấm điểm.

![Card info: Latest Review, Due và Interval 10 ngày, rồi Stability và Retrievability](images/05-card-info.png)

**Ví dụ**

Good ngày 1/11 xếp lịch 10 ngày, nên interval cũ là 10 ngày, dù bạn mở thẻ trễ bao lâu.

### Interval mới

**Là gì**

Thời gian mỗi [nút chấm điểm](#nút-chấm-điểm) sẽ xếp lịch nếu bạn nhấn nó bây giờ: những con số nhỏ
trên **Again**, **Hard**, **Good** và **Easy**. FSRS tính chúng từ trí nhớ của thẻ, có tính cả số
ngày trễ.

![Một thẻ 10 ngày được mở đúng ngày đến hạn: Again <10m, Hard 19d, Good 24d, Easy 1.1mo](images/06-new-interval.png)

**Ví dụ**

Mở ngày 31/12, trễ 50 ngày, thẻ hiện Hard *1mo* trên nút của nó.

### Thưởng ôn trễ

**Là gì**

Vì sao một thẻ trễ mà bạn vẫn nhớ lại nhận [interval mới](#interval-mới) dài: nhớ được sau một
khoảng dài cho thấy trí nhớ bền hơn FSRS tưởng, và FSRS tăng stability nhiều nhất khi khả năng nhớ
thấp nhất.

![Một thẻ 10 ngày được mở khi trễ 50 ngày: Hard 1mo, Good 1.4mo, Easy 2.3mo](images/07-late-bonus.png)

**Ví dụ**

Vào ngày đến hạn, thẻ 10 ngày sẽ hiện Hard *19d*. Bạn vẫn nhớ nó vào 31/12, trễ 50 ngày: Hard hiện
*1mo*.

### FSRS, stability và retrievability

**Là gì**

FSRS (Free Spaced Repetition Scheduler) là bộ xếp lịch Anki có trong *Deck options → FSRS*. Nó giữ
hai con số cho mỗi thẻ và chọn ngày đến hạn tiếp theo từ đó:

- **Stability** (S): trí nhớ giữ được bao nhiêu ngày, tính tới khi khả năng bạn nhớ ra giảm xuống
  90%. Nó tăng mỗi lần bạn nhớ ra thẻ và giảm khi bạn quên; thời gian nghỉ không làm nó thay đổi.
- **Retrievability** (R): khả năng bạn nhớ ra thẻ ngay lúc này. Gần 100% ngay sau khi ôn, nó giảm
  dần mỗi ngày cho tới lần ôn sau, nên nó nhận ra bạn đã nghỉ. Giảm nhanh hay chậm là do
  [đường cong quên](#đường-cong-quên-và-decay).

Memory Stages và Cultivation đọc hai con số này; không tính năng nào thay đổi cách FSRS xếp lịch.
Không có FSRS, thẻ không có stability, và Memory Stages đọc [interval](#interval) của nó thay vào.

![Card info: Stability 10 ngày và Retrievability 64%](images/05-card-info.png)

**Ví dụ**

Ngày 31/12, stability của thẻ là 10 ngày, và retrievability đã giảm còn 64%.

### Đường cong quên và decay

**Là gì**

Hình dạng của việc khả năng nhớ giảm sau một lượt ôn. Độ dốc của nó là **decay**, FSRS học theo
từng preset và Anki lưu trên từng thẻ: decay nhỏ (khoảng 0.15, thường gặp ở preset đã được tối ưu)
là đường cong thoải, decay lớn (0.5) là đường cong dốc. Thẻ không có giá trị này (Anki đời cũ, hoặc
thẻ FSRS chưa xử lý) được đọc với 0.5.

Đường cong là R = (1 + f · t / S) ^ (−decay): t là số ngày từ lượt ôn, và f làm R bằng 90% khi t
bằng [stability](#fsrs-stability-và-retrievability) S.

**Ví dụ**

Cùng một thẻ, S = 30 ngày, trên hai đường cong:

| Số ngày từ lượt ôn | R, decay 0.15 | R, decay 0.5 |
|---|---|---|
| 30 | 90.0% | 90.0% |
| 60 | 84.7% | 82.5% |
| 180 | 74.5% | 64.5% |

### Desired retention

**Là gì**

Khả năng nhớ mà tại đó FSRS xếp lượt ôn tiếp theo (tỉ lệ nhớ mong muốn): *Deck options → FSRS*, mặc
định 90%. Thẻ ôn đúng ngày đến hạn hiện ra với [retrievability](#fsrs-stability-và-retrievability)
xấp xỉ con số này. Các ngưỡng khả năng nhớ của Memory Stages được so với nó: ngưỡng cao hơn chỉ đạt
được với thẻ ôn sớm, ngưỡng thấp hơn nhiều chỉ chạm tới sau một kỳ nghỉ.

**Ví dụ**

Với 90%, thẻ ôn đúng ngày đến hạn có R ≈ 90%, nên Memory Stages hỏi nó không gợi ý: mục **Tự nhớ ra
từ khả năng nhớ** của nó cũng là 90%.

### Trạng thái thẻ

**Là gì**

Vị trí của thẻ trong lịch của Anki. **New**: chưa học lần nào. **Learning**: đang ở các bước ngắn
đầu tiên. **Review**: đã tốt nghiệp, xếp lịch theo ngày. **Relearning**: bị quên khi review (một
[lapse](#lapse)), quay lại các bước ngắn. Memory Stages coi thẻ new, learning, relearning và thẻ
quên hôm nay là chưa thuộc: chúng ở [giai đoạn](#giai-đoạn) meaning và được hỏi dạng choice, bất kể
các con số.

**Ví dụ**

*resilient* là new ngày 1/11, learning qua các bước đầu trong ngày đó, rồi thành review. Again ngày
20/11 đưa nó về relearning cho tới khi bạn nhớ ra lại.

### Lapse

**Là gì**

Bấm **Again** ở một thẻ đang review: bạn đã quên nó. FSRS hạ
[stability](#fsrs-stability-và-retrievability) của thẻ, và thẻ quay về relearning
([trạng thái thẻ](#trạng-thái-thẻ)). Memory Stages coi thẻ quên hôm nay là lung lay, bất kể các con
số, cho tới khi bạn nhớ ra nó trong một lượt review hoặc hết ngày: thẻ ở [giai đoạn](#giai-đoạn)
meaning, được hỏi dạng choice, và các [thẻ quan hệ](#thẻ-quan-hệ) của từ đó bị
[tạm giữ lại](#tạm-giữ-lại) trong ngày.

**Ví dụ**

Ngày 31/12 bạn bấm Again ở *reluctant*: một lapse. Thẻ đồng nghĩa đến hạn hôm nay của nó chờ tới
ngày mai.

### Filtered deck

**Là gì**

Một deck mượn thẻ từ các deck khác của bạn trong một thời gian, theo một phép tìm kiếm: *Custom
Study* tạo ra một deck như vậy. Mỗi thẻ về lại deck gốc khi bạn trả lời xong hẳn, hoặc khi bạn làm
trống deck đó.

**Ví dụ**

*Custom Study* → *Review forgotten cards* gom các thẻ bạn đã nhấn Again hôm nay.

### Tạm hoãn

**Là gì**

Thẻ bị tạm hoãn (suspend) vẫn được giữ, lịch ôn giữ nguyên, nhưng không bao giờ hiện khi ôn, cho tới
khi bạn bỏ tạm hoãn (**Browse** → thẻ → **Toggle Suspend**). Browser hiện nó màu vàng.

**Ví dụ**

Memory Stages giữ các thẻ quan hệ của một từ ở trạng thái tạm hoãn cho tới khi từ đó đã vững
([khóa và mở khóa](#khóa-và-mở-khóa)).

### Ẩn tới ngày mai

**Là gì**

Thẻ bị ẩn (bury) được cất đi tới ngày mai: Anki đưa nó trở lại vào ngày hôm sau, lịch ôn không đổi.
Tìm *is:buried* trong Browser để xem các thẻ này.

**Ví dụ**

Vào ngày từ lung lay, Memory Stages ẩn các thẻ quan hệ đến hạn hôm nay của nó
([tạm giữ lại](#tạm-giữ-lại)): ngày mai chúng quay lại, ngày đến hạn giữ nguyên.

## Omnia · Chấm điểm

### Điểm đã đo

**Là gì**

Điểm Omnia tính từ chính câu trả lời của bạn trên thẻ này, không phải từ cảm giác của bạn và không
phải từ một phỏng đoán. Nó thay cho nút bạn nhấn. Typing Accuracy (những gì bạn gõ), Voice Answer
(những gì bạn nói) và Memory Stages (bài kiểm tra của thẻ) đo điểm.

![Một câu trả lời gõ thiếu một chữ, và bảng chi tiết: đã đo Good, gõ đúng 89%](images/10-measured.vi.png)

**Ví dụ**

Bạn gõ *fasinate* thay cho *fascinate*: đúng 89% số chữ, một điểm Good đã đo. Trên thẻ quá hạn,
Overdue Guard chỉ giữ nó từ [mức tin cậy](#mức-tin-cậy), và không bao giờ đổi nó thành Again.

### Mức tin cậy

**Là gì**

Điểm số từ đó Overdue Guard giữ một [điểm đã đo](#điểm-đã-đo) trên thẻ
[quá hạn](#đến-hạn-và-quá-hạn): **Tin điểm đo được từ** trong trang của nó, mặc định 100%. Từ mức
này trở lên, Good hay Easy được giữ; dưới mức này, Good hay Easy thành Hard (Again đã đo vẫn là
Again).

![Mục Tin điểm đo được từ của Overdue Guard, ở 100%](images/09-trust-mark.vi.png)

**Ví dụ**

Ngày 31/12 bạn gõ đáp án đúng 100%: Good được giữ. Đúng 85% là dưới mức đó: Hard.

### Giới hạn Hard

**Là gì**

Thẻ [quá hạn](#đến-hạn-và-quá-hạn) được trả lời Hard chờ được bao lâu: [interval cũ](#interval-cũ)
× **Hard khi trễ chờ tối đa** (mặc định 1.2×), tối đa **…và tối đa** ngày khi bạn đặt mục đó, và
luôn ít nhất thêm một ngày so với interval cũ (kể cả khi vượt giới hạn ngày đó). Nó chỉ rút ngắn
[interval mới](#interval-mới) của Anki, và điểm vẫn là Hard.

![Các nút của một thẻ quá hạn khi bật Display Interval: Hard 1mo → 12d, Good và Easy → Hard 12d](images/08-hard-cap.png)

**Ví dụ**

Interval cũ 10 ngày × 1.2 = 12 ngày. Ngày 31/12 Hard sẽ chờ *1mo*; nút ghi *1mo → 12d*, và thẻ quay
lại sau 12 ngày.

### Force Again

**Là gì**

Bước cuối tùy chọn của Overdue Guard (**Again khi Hard vẫn chờ quá**, mặc định *Không bao giờ*):
điểm không do đo đạc thành Again khi Hard vẫn chờ lâu hơn ngần ấy ngày. Nó không bao giờ áp dụng cho
[điểm đã đo](#điểm-đã-đo).

**Ví dụ**

Đặt 7 ngày: ngày 31/12 Hard sẽ chờ *1mo*, hơn 7, nên một lần nhấn Good thành Again. Mức này so
với Hard của Anki, trước [giới hạn Hard](#giới-hạn-hard).

### Thứ tự chấm điểm

**Là gì**

Thứ tự cố định mà các tính năng chấm điểm chạy: nút của bạn, rồi Typing Accuracy, Voice Answer,
Memory Stages và Overdue Guard. Mỗi tính năng chỉ tác động lên những thẻ nó áp dụng, bắt đầu từ điểm
mà tính năng trước để lại, nên tính năng cuối cùng tác động là tính năng quyết định. Bảng đầy đủ ở
mục *Lưu ý* của [Grading Status](../grading-status/README.vi.md#lưu-ý).

**Ví dụ**

Một câu trả lời gõ được đo là Good trên thẻ quá hạn sẽ đi tiếp tới Overdue Guard, tính năng chạy
cuối cùng.

### Thẻ nói

**Là gì**

Thẻ bạn trả lời bằng cách nói thay vì gõ: template mặt trước của nó không có [ô gõ](#ô-gõ). Voice
Answer ghi lại những gì bạn nói và so với đáp án mẫu ở mặt sau.

**Ví dụ**

*Describe your morning routine.* Khi bật **Chấm thẻ nói theo độ bao phủ**, thẻ chỉ được chấm khi
note của nó liệt kê [cụm từ khóa](#cụm-từ-khóa); không nói gì thì bị chấm Again.

### Cụm từ khóa

**Là gì**

Các cụm từ mà một câu trả lời nói tốt nên có, liệt kê trong một field của note (mặc định là
**KeyPhrases**), cách nhau bằng `||` hoặc mỗi dòng một cụm. Voice Answer đánh dấu những cụm bạn đã
nói.

![Field KeyPhrases của một note nói: wake up || have breakfast || take the bus || listen to a podcast](images/11-key-phrases-field.png)

**Ví dụ**

*wake up || have breakfast || take the bus || listen to a podcast*: bốn cụm.

### Độ bao phủ

**Là gì**

Tỉ lệ [cụm từ khóa](#cụm-từ-khóa) của thẻ nói mà bạn đã nói. Khi bật **Chấm thẻ nói theo độ bao
phủ**, Voice Answer đổi nó thành điểm trên [các dải điểm](#các-dải-điểm) của nó.

![Mặt sau của một thẻ nói: những gì bạn đã nói, rồi 3/4 cụm từ khóa, mỗi cụm được đánh dấu đúng hoặc sai](images/02-key-phrases.vi.png)

**Ví dụ**

Bạn nói ba trong bốn cụm: 3/4 là 75%, Hard theo các dải mặc định.

### Các dải điểm

**Là gì**

Thanh đổi một điểm số đã đo thành điểm chấm: mỗi dải, từ Again tới Easy, phủ một khoảng điểm số, và
bạn kéo mốc giữa hai dải để dời nó. Typing Accuracy và Voice Answer mỗi tính năng có một thanh trong
trang của nó.

![Thanh Các dải điểm của Typing Accuracy: Hard dưới 0.7, Good từ 0.7, Easy từ 0.95](../typed-accuracy/images/04-easy-band.vi.png)

**Ví dụ**

Các dải mặc định của Voice Answer: dưới 50% là Again, từ 50% là Hard, từ 80% là Good, từ 95% là
Easy. 75% rơi vào Hard.

### Điểm bài kiểm tra

**Là gì**

Thứ một bài kiểm tra của Memory Stages báo lại khi bạn trả lời: bạn đúng bao nhiêu phần, trên tổng
bao nhiêu, và mất bao lâu. Nó đến từ [khung hỏi đáp](#khung-hỏi-đáp) của Memory Stages, hoặc từ một
card template tự chạy bài kiểm tra và gửi điểm
([Memory Stages cho người viết template](../memory-stages/templates.vi.md)). Thẻ được chấm theo điểm
này thay vì theo nút bạn bấm, và không bao giờ là Easy: bài kiểm tra cùng lắm là bài nhận diện. Chỉ
điểm từ chính thẻ trong màn hình ôn mới được tính (không phải từ previewer hay trình sửa thẻ), và nó
bị quên khi thẻ tiếp theo hiện ra.

![Một bài kiểm tra của Memory Stages: nghĩa của từ, và bốn lựa chọn bên dưới](images/03-quiz.vi.png)

**Ví dụ**

Đúng hết → Good (Hard khi chậm hơn **Trả lời chậm khi quá**, 60 giây), đúng một phần → Hard, sai
hết → Again. Một bài kiểm tra từ đồng nghĩa đúng cả 3 trong 75 giây: Hard.

### Auto Flip

**Là gì**

Chế độ học rảnh tay của Omnia: thẻ tự phát âm, tự lật và tự chấm Good theo giờ. Nút Good đó chỉ nói
thẻ đã được hiện, không nói bạn đã nhớ ra. Vì vậy Memory Stages đọc độ vững của từ từ
[thẻ truth](#thẻ-truth), và lựa chọn hay ô gõ trong [khung hỏi đáp](#khung-hỏi-đáp) giữ thẻ lại tới
khi bạn trả lời. Xem [Auto Flip](../auto-flip/README.vi.md).

**Ví dụ**

Khi đi bộ, Auto Flip hiện *resilient*, dừng một chút, hiện đáp án và bấm Good: không có gì được
[đo](#điểm-đã-đo).

## Omnia · Memory Stages

### Vai trò

**Là gì**

Một card template dùng để làm gì, đặt cho từng template của note type trên trang Memory Stages:
**Core**, **Truth**, **Relation** hoặc **Không dùng** (không tính vào độ vững của từ). Vai trò không
phải là field: note type của bạn không cần field nào tên Core hay Truth. Note type chưa từng cài
đặt bắt đầu với các template gõ chữ là Truth và các template còn lại là Core.

![Card template và vai trò: Meaning → Word là Truth, Synonym là Relation](../memory-stages/images/02-roles.vi.png)

**Ví dụ**

*Vocab* có hai template: *Meaning → Word* là **Truth (thẻ gõ)**, *Synonym* là **Relation**.

### Thẻ core

**Là gì**

Thẻ kiểm tra chính từ đó, ví dụ từ → nghĩa hoặc điền chỗ trống trong câu ví dụ. Cho tới khi một
[thẻ truth](#thẻ-truth) được ôn, thẻ core yếu nhất đại diện cho [độ vững của từ](#độ-vững-của-từ).

**Ví dụ**

*resilient* → *able to recover quickly after something difficult* là một thẻ core.

### Thẻ truth

**Là gì**

Thẻ đo khả năng nhớ thật sự, thường là thẻ bạn gõ lại đáp án (*mean2word* trong AnkiVocabulary).
[Độ vững của từ](#độ-vững-của-từ) được đọc từ thẻ này. Một thẻ quyết định vì thẻ học rảnh tay với
[Auto Flip](#auto-flip) được chấm Good theo giờ: các con số của nó chỉ nói thẻ đã hiện bao nhiêu
lần, không nói bạn có nhớ ra hay không. Thẻ truth cũng được tính là [thẻ core](#thẻ-core).

**Ví dụ**

*Meaning → Word* hiện *able to recover quickly after something difficult*, và bạn gõ *resilient*.

### Thẻ quan hệ

**Là gì**

Thẻ về các từ "hàng xóm": đồng nghĩa, trái nghĩa, word family, phrasal verb. Học quá sớm, nó là
nhiễu, tranh chỗ với nghĩa của từ, nên Memory Stages [khóa](#khóa-và-mở-khóa) nó tới khi từ đã
vững. Khi đã mở, nó là thẻ bình thường, chỉ bị [tạm giữ lại](#tạm-giữ-lại) vào những ngày từ lung
lay.

**Ví dụ**

*Synonym* hỏi *resilient ≈ ?* để bạn trả lời *hardy*. Nó bị tạm hoãn tới khi thẻ truth đạt 21 ngày
và 85%.

### Độ vững của từ

**Là gì**

Mức bạn nắm cả từ: stability và khả năng nhớ thấp nhất trong các [thẻ truth](#thẻ-truth) của nó,
hoặc, khi chưa thẻ truth nào được ôn, trong các [thẻ core](#thẻ-core). Nó quyết định khi nào
[thẻ quan hệ](#thẻ-quan-hệ) được mở và khi nào bị tạm giữ. Thẻ mới bị bỏ qua khi từ đã có thẻ được
học, nên thêm một template về sau không kéo mọi từ về số 0. Giai đoạn và dạng câu hỏi của từng thẻ
vẫn theo số của chính thẻ đó.

**Ví dụ**

Thẻ truth của *resilient* có S = 32 ngày và R = 95%: cả từ cũng vậy.

### Giai đoạn

**Là gì**

Điều template của thẻ nên tập trung vào, từ trí nhớ yếu nhất tới mạnh nhất: **meaning** (định
nghĩa), **usage** (từ trong một câu ví dụ) và **transfer** (câu hỏi khó hơn: ngữ cảnh mới, từ liên
quan, tự dùng từ). Được tính lại mỗi lần thẻ hiện ra, từ
[stability và retrievability](#fsrs-stability-và-retrievability) của nó: transfer từ 21 ngày và 85%
theo mặc định, usage từ 4 ngày và 80%, còn lại là meaning. Vì R giảm khi bạn nghỉ, thẻ tự lùi giai
đoạn, khác với quy tắc dựa vào [interval](#interval). Memory Stages báo giai đoạn cho template
([window.omniaMastery](#windowomniamastery)); template quyết định hiện gì.

![Một thẻ AnkiVocabulary ở giai đoạn meaning: định nghĩa trong khối được tô viền](images/12-stage-meaning.vi.png)

**Ví dụ**

Một từ mới hiện định nghĩa (meaning). Ôn đúng ngày đến hạn với S = 9 ngày và R ≈ 90%, nó hiện một
câu ví dụ (usage). Ba tháng sau R còn 69.6%: quay về định nghĩa.

### Biên độ đổi giai đoạn

**Là gì**

Một vùng đệm quanh các ngưỡng khả năng nhớ, để thẻ lơ lửng gần ngưỡng không đổi
[giai đoạn](#giai-đoạn) qua lại cách ngày. Nó tính từ giai đoạn thẻ đã hiện lần cuối bạn trả lời
nó: để lên, R phải đạt ngưỡng cộng biên độ; để giữ hoặc đi xuống lại, chỉ cần ngưỡng trừ biên độ.
Đơn vị là điểm phần trăm: 3 điểm quanh ngưỡng 85% nghĩa là 88% và 82%, không phải 3% của 85%. Máy
sưởi có bộ điều nhiệt cũng vậy: sưởi tới 21 °C, và chỉ bật lại khi phòng xuống 19 °C.

**Ví dụ**

Với mặc định (transfer 85%, biên độ 3 điểm), thẻ S = 30 ngày đang ở transfer giữ transfer tới khi R
xuống dưới 82%, 81 ngày sau lần ôn; không có biên độ, nó rơi xuống ở 85%, sau 58 ngày.

### Dạng câu hỏi

**Là gì**

Cách thẻ đang hiện được hỏi: **choice**, chọn đáp án trong vài phương án; **cued**, có gợi ý như chữ
cái đầu hay một chỗ trống (rảnh tay: câu hỏi, một khoảng dừng, đáp án); **produce**, tự gõ hoặc tự
nói ra, không gợi ý. Được chọn theo [retrievability](#fsrs-stability-và-retrievability) của thẻ ngay
lúc này, để câu hỏi đủ khó cho đáng trả lời mà không khó hơn: choice dưới 75% theo mặc định, cued
tới 90%, produce từ 90%. Thẻ new, learning, relearning và thẻ quên hôm nay luôn được hỏi dạng
choice. [Khung hỏi đáp](#khung-hỏi-đáp), hoặc template của riêng bạn, vẽ câu hỏi.

![Câu hỏi với gợi ý "r________" và nút Xem đáp án](../memory-stages/images/06-cued.vi.png)

**Ví dụ**

Thẻ S = 30 ngày: đúng ngày đến hạn R ≈ 90%, produce; sau 45 ngày 87%, cued; sau 6 tháng 74.5%,
choice.

### Dạng câu hỏi thẻ hiển thị được

**Là gì**

Những [dạng câu hỏi](#dạng-câu-hỏi) mà template của một note type thật sự vẽ được, đánh dấu dưới các
card template của nó trên trang Memory Stages; mặc định cả ba. Thẻ luôn được hỏi bằng một dạng đã
đánh dấu: khi dạng mà khả năng nhớ yêu cầu chưa được đánh dấu, Omnia dùng dạng đã đánh dấu gần
nhất, từ choice thì lên dần (cued, rồi produce), từ produce thì xuống dần (cued, rồi choice). Thẻ
cued mà template chỉ vẽ được choice và produce thì nhận choice, dạng dễ hơn. Không bỏ được dấu của
dạng cuối cùng. Template được báo cả hai: **format**, dạng cần hiện, và **format_wanted**, dạng mà
riêng khả năng nhớ gợi ý.

**Ví dụ**

Note type Phrasal Verbs không có danh sách phương án chỉ đánh dấu cued và produce. Một phrasal verb
bạn gần như đã quên (R = 60%, lẽ ra là choice) được hỏi dạng cued: hiện chữ cái đầu.

### Khung hỏi đáp

**Là gì**

Một khung Memory Stages vẽ dưới thẻ ở mặt câu hỏi, hỏi theo [dạng câu hỏi](#dạng-câu-hỏi) của thẻ:
nút bấm cho choice, gợi ý cho cued, ô gõ (hoặc lời nhắc nói to) cho produce. Dùng được với mọi note
type: chọn field chứa đáp án, không sửa template. Một lựa chọn hay câu gõ được kiểm tra ngay, khoảng
một giây sau thẻ lật, và thẻ được chấm theo kết quả như một [điểm bài kiểm tra](#điểm-bài-kiểm-tra).
Trong lúc nút chọn hay ô gõ đang chờ, [Auto Flip](#auto-flip) không lật thẻ. Loại thẻ có template tự
chạy bài kiểm tra thì không có khung, và previewer hay trình sửa thẻ không hiện khung.

![Câu hỏi với bốn nút: lựa chọn sai màu đỏ, "resilient" màu xanh](../memory-stages/images/05-choice.vi.png)

**Ví dụ**

*Vocab* với **Field đáp án** là *Word*: một thẻ còn yếu hiện bốn từ bên dưới. Bạn bấm *resilient*,
nó chuyển xanh, và thẻ được chấm Good.

### Khóa và mở khóa

**Là gì**

Khóa: Omnia đã [tạm hoãn](#tạm-hoãn) một [thẻ quan hệ](#thẻ-quan-hệ) và đánh dấu là của mình, nên
thẻ không hiện ra. Mở khóa: thẻ hoạt động lại, được đánh dấu đã mở, và đến như một thẻ mới bình
thường. Một từ được mở khi [độ vững của từ](#độ-vững-của-từ) đã chắc (mặc định 21 ngày và 85%,
không thẻ nào đang learning hay bị quên hôm nay), từ vững nhất trước, tối đa **Số từ mở khóa mỗi
ngày**. Chỉ thẻ quan hệ còn mới mới bị khóa: thẻ bạn đã học không bị khóa lại, thẻ bạn tự tạm hoãn
không bị đụng tới. Tắt Memory Stages sẽ bỏ tạm hoãn mọi thẻ nó đã khóa.

**Ví dụ**

Thẻ truth của *resilient* đạt S = 32 ngày: [lần kiểm tra](#lần-kiểm-tra-thẻ-quan-hệ) ngay sau câu
trả lời mở khóa thẻ đồng nghĩa của nó, thẻ này đến cùng các thẻ mới của bạn.

### Tạm giữ lại

**Là gì**

Vào ngày một từ đã mở bị lung lay, các thẻ quan hệ đến hạn hôm nay của nó bị
[ẩn tới ngày mai](#ẩn-tới-ngày-mai); không có gì bị xếp lịch lại. Lung lay nghĩa là
[độ vững của từ](#độ-vững-của-từ) có khả năng nhớ dưới **Tạm giữ thẻ quan hệ khi khả năng nhớ
dưới** (mặc định 80%), một thẻ của nó đang learning hay relearning, hoặc bạn vừa quên một thẻ của nó
hôm nay (một [lapse](#lapse)).

**Ví dụ**

Sau bốn tháng nghỉ, *resilient* (S = 30 ngày) có R = 78.4%: thẻ đồng nghĩa đến hạn hôm nay của nó
chờ tới ngày mai, ngày đến hạn giữ nguyên.

### Lần kiểm tra thẻ quan hệ

**Là gì**

Lúc Memory Stages khóa, mở khóa và tạm giữ thẻ quan hệ: vài giây sau khi mở profile, sau mỗi lần
đồng bộ, và ngay sau khi bạn trả lời một thẻ core hoặc truth (chỉ từ đó). Mỗi lần kiểm tra là một
bước trong *Edit → Undo*, tên *Omnia: Memory Stages*; những gì một câu trả lời gây ra được gộp vào
bước undo của chính câu trả lời đó, nên một lần undo lấy lại cả hai.

**Ví dụ**

Bạn nhớ ra thẻ truth của *resilient*; lần kiểm tra ngay sau đó thấy từ đã vững và mở khóa thẻ đồng
nghĩa của nó. Một lần **Undo** lấy lại cả câu trả lời lẫn việc mở khóa.

### window.omniaMastery

**Là gì**

Thứ Memory Stages đưa cho card template ở cả hai mặt thẻ: [giai đoạn](#giai-đoạn),
[dạng câu hỏi](#dạng-câu-hỏi), khả năng nhớ và stability của thẻ, cùng giai đoạn và khả năng nhớ
của cả từ. Template đọc nó để quyết định hiện gì. Nó không có trong trình sửa thẻ, previewer, và khi
Memory Stages tắt, nên template cần cách dự phòng cho những lúc đó. Đủ mọi khóa:
[Memory Stages cho người viết template](../memory-stages/templates.vi.md).

**Ví dụ**

*word2mean* của AnkiVocabulary dời khối được tô viền từ định nghĩa sang Example 1 rồi Example 2 khi
thẻ đi từ meaning lên usage rồi transfer.

## Omnia · Model AI

### Nhà cung cấp

**Là gì**

Bên chạy model cho Omnia: một dịch vụ đám mây như OpenAI hay OpenRouter, hoặc một
[endpoint](#endpoint) của riêng bạn. Nhà cung cấp trả phí tính tiền mỗi yêu cầu.

**Ví dụ**

OpenRouter, với key của bạn, chạy model mà Phrase Check gọi.

### Endpoint

**Là gì**

Một máy chủ của riêng bạn mà Omnia gửi yêu cầu AI tới: một địa chỉ (**Base URL** của nó), một key,
và các model nó có. Nó hiện như một nhà cung cấp, với tên riêng của nó. Xem
[Model tự chạy](../local-server/README.vi.md).

**Ví dụ**

*Cài đặt: AI* → **🔑 Key** → một cái tên như `my-server` → **Thêm endpoint**, rồi Base URL
`http://<server>:8000/v1` của nó.

### API key

**Là gì**

Mã bí mật nhà cung cấp đưa cho bạn, để họ biết ai đang hỏi và tính tiền ai. Nó chỉ nằm trên máy
tính này và không bao giờ được đồng bộ.

**Ví dụ**

Dán key OpenRouter của bạn vào thẻ **OpenRouter** trong **🔑 Key**, rồi **Lưu**.

### Loại model

**Là gì**

Việc mà một model làm, mỗi loại một tab trong *Cài đặt: AI*: **Văn bản** viết và kiểm tra chữ,
**Hình ảnh** vẽ ảnh cho note, **Âm thanh** đọc chữ thành giọng, **Giọng nói** đổi lời bạn nói thành
chữ. Mỗi loại có model mặc định riêng.

**Ví dụ**

Field Definition của Smart Notes dùng một model Văn bản; field Example audio dùng một model Âm thanh.

### Mặc định của Omnia

**Là gì**

Model mà *Cài đặt: AI* đặt cho mỗi loại. Mọi tính năng dùng nó, trừ khi bạn cho tính năng đó model
riêng ở dòng **Model** trong trang của nó.

**Ví dụ**

Phrase Check để ở **Mặc định của Omnia** sẽ dùng model của tab Văn bản.

### Kế thừa

**Là gì**

*(kế thừa)* ở một field của Smart Notes nghĩa là "không có lựa chọn riêng": field dùng model của
Smart Notes.

**Ví dụ**

Chọn **Nhà cung cấp** và **Model** ở field để cho nó model riêng.

### Chế độ CPU và GPU

**Là gì**

Nơi một máy chủ omnia-infer chạy model: trên bộ xử lý (**CPU**: chạy được trên mọi máy, chậm hơn)
hoặc trên card đồ họa (**GPU**: nhanh hơn nhiều, cần một card chạy được nó). Mỗi chế độ có danh sách
model riêng, và một model có thể được [cài](#đã-cài-model) cho một chế độ hoặc cả hai; chế độ mà
máy chủ không chạy được sẽ bị làm mờ, kèm lý do.

![Một menu Model: một endpoint omnia-infer, rồi GPU và model đã cài cho nó](../ai-settings/images/05-cascade.vi.png)

**Ví dụ**

Văn bản trên GPU, giọng nói trên CPU: mỗi dòng trên thẻ của endpoint giữ chế độ riêng của nó.

## Omnia · Runtime cục bộ

### Runtime cục bộ

**Là gì**

Tab của *Cài đặt: AI* dùng để cài những gì Omnia không mang theo được bên trong Anki: omnia-infer,
để chạy model trên máy tính này, và **Runtime khác** như bộ mã hóa âm thanh dùng để cắt âm thanh cloze.

![Runtime cục bộ: omnia-infer đang chạy, với địa chỉ và key của nó, rồi danh sách Model](../ai-settings/images/06-native.vi.png)

**Ví dụ**

*Cài đặt: AI* → **Runtime cục bộ** → **Cài omnia-infer**.

### omnia-infer

**Là gì**

Máy chủ model của chính Omnia. Cài từ **Runtime cục bộ**, nó chạy model văn bản, nhận dạng giọng
nói, giọng đọc và nhúng câu trên máy tính này, hoặc trên một máy khác bạn tự chạy, và Omnia kết nối
với nó như một [endpoint](#endpoint). Xem [omnia-infer](../ai-settings/omnia-infer.vi.md).

**Ví dụ**

Khi nó chạy, thêm nó vào **🔑 Key** với **Địa chỉ** và **API key** mà dòng của nó hiện.

### Chuẩn bị

**Là gì**

Cài runtime mà một model cần trên omnia-infer, cho CPU hoặc GPU: *Runtime cục bộ* → **Model** →
**Chuẩn bị**. Mọi cỡ trên thẻ của model dùng chung runtime đó. Chỉ model đã chuẩn bị mới
[cài](#đã-cài-model) được trên thẻ omnia-infer trong **🔑 Key**.

![Model: một model đã chuẩn bị, một model đang chuẩn bị có nút Hủy, và nút Chuẩn bị ở model thứ ba](../ai-settings/images/o03-models.vi.png)

**Ví dụ**

**Chuẩn bị cho GPU** trên thẻ của một model tải runtime nó cần, không phải chính model đó.

### Đã cài (model)

**Là gì**

Model có [trọng số](#trọng-số) nằm trên máy chủ cho một chế độ: mọi yêu cầu gọi tới nó ở chế độ đó
đều dùng được, và nó được nạp khi có yêu cầu đầu tiên. Mọi ô chọn model chỉ liệt kê model đã cài.

**Ví dụ**

Trên thẻ của endpoint trong **🔑 Key**, nó ghi **Đã cài · 2.5 GB**; model chưa cài ghi **⬇ Tải về ·
2.5 GB** (chọn nó rồi **Lưu** để cài). **🗑 Gỡ** trên dòng của nó gỡ model đó, cho cả CPU và GPU.

### Trọng số

**Là gì**

Chính bản thân model: những tệp lớn chứa các con số nó đã học, thường vài trăm megabyte.

**Ví dụ**

omnia-infer tải chúng xuống khi bạn cài một model đã chuẩn bị trên thẻ của nó (**⬇ Tải về**, rồi
**Lưu**), và xóa chúng khi bạn gỡ model (**🗑**); runtime vẫn ở trạng thái đã chuẩn bị.
