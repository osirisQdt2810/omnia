# Thuật ngữ

Các từ mà hướng dẫn của Omnia dùng, mỗi từ giải thích một lần. Các tab bắt đầu bằng **Anki** là
thuật ngữ của chính Anki; các tab bắt đầu bằng **Omnia** là những từ nhiều tính năng của Omnia dùng
chung. Một từ có liên kết trong bất kỳ hướng dẫn nào sẽ mở mục của nó ở đây. Từ chỉ một tính năng
dùng thì nằm ở trang thuật ngữ riêng của tính năng đó: [Memory Stages](../memory-stages/terms.vi.md),
[Overdue Guard](../overdue-guard/terms.vi.md), [Voice Answer](../voice-answer/terms.vi.md).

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

![Cửa sổ Add: nút Type hiện note type của note, Speaking (demo), và các field của nó bên dưới](images/11-key-phrases-field.png)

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
Mỗi template của một note type tạo một thẻ cho mỗi note. Trên trang Memory Stages mỗi template có
tab riêng: [field câu trả lời](../memory-stages/terms.vi.md#field-câu-trả-lời) và thẻ mà nó mở sau.

![Cửa sổ Cards của Anki: template mặt trước {{Front}}, và bản xem trước, reluctant](images/12-card-template.png)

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
nhập chữ ở mặt trước; ở mặt sau, Anki so từng chữ bạn gõ với field đó. Answer Grading chỉ chấm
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

![Bốn nút chấm điểm dưới mặt sau của thẻ, mỗi nút kèm thời gian nó sẽ xếp lịch](images/06-new-interval.png)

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

Mở đúng ngày đến hạn 11/11, thẻ hiện Hard *19d* và Good *24d*, như trong ảnh. Mở ngày 31/12,
trễ 50 ngày, nó hiện Hard *1mo* trên nút của nó.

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

![Đường cong quên trong Card info: khả năng nhớ giảm từ 100% qua vạch 90%, mỗi tuần một chậm hơn](images/13-forgetting-curve.png)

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

![Deck options, FSRS: Desired retention ở 90%](images/14-desired-retention.png)

**Ví dụ**

Với 90%, thẻ ôn đúng ngày đến hạn có R ≈ 90%, cao hơn **Gõ từ khả năng nhớ** (85%) của Memory
Stages: khi đã nhớ được một tuần, thẻ được hỏi không gợi ý.

### Trạng thái thẻ

**Là gì**

Vị trí của thẻ trong lịch của Anki. **New**: chưa học lần nào. **Learning**: đang ở các bước ngắn
đầu tiên. **Review**: đã tốt nghiệp, xếp lịch theo ngày. **Relearning**: bị quên khi review (một
[lapse](#lapse)), quay lại các bước ngắn. Memory Stages coi thẻ new, learning, relearning và thẻ
quên hôm nay là chưa thuộc: chúng được hỏi dạng [choice](../memory-stages/terms.vi.md#choice), bất kể
các con số.

![Browser: mục Card State ở thanh bên liệt kê New, Learning, Review, Suspended và Buried](images/16-suspended.png)

**Ví dụ**

*resilient* là new ngày 1/11, learning qua các bước đầu trong ngày đó, rồi thành review. Again ngày
20/11 đưa nó về relearning cho tới khi bạn nhớ ra lại.

### Lapse

**Là gì**

Bấm **Again** ở một thẻ đang review: bạn đã quên nó. FSRS hạ
[stability](#fsrs-stability-và-retrievability) của thẻ, và thẻ quay về relearning
([trạng thái thẻ](#trạng-thái-thẻ)). Memory Stages coi thẻ quên hôm nay là lung lay, bất kể các con
số, cho tới khi bạn nhớ ra nó trong một lượt review hoặc hết ngày: thẻ được hỏi dạng
[choice](../memory-stages/terms.vi.md#choice), và các thẻ đang chờ nó bị
[tạm giữ lại](../memory-stages/terms.vi.md#tạm-giữ-lại) trong ngày.

**Ví dụ**

Ngày 31/12 bạn bấm Again ở *reluctant*: một lapse. Thẻ đồng nghĩa đến hạn hôm nay của nó chờ tới
ngày mai.

### Filtered deck

**Là gì**

Một deck mượn thẻ từ các deck khác của bạn trong một thời gian, theo một phép tìm kiếm: *Custom
Study* tạo ra một deck như vậy. Mỗi thẻ về lại deck gốc khi bạn trả lời xong hẳn, hoặc khi bạn làm
trống deck đó.

![Custom Study: Review forgotten cards, Review ahead, Preview new cards, Study by card state or tag](images/15-custom-study.png)

**Ví dụ**

*Custom Study* → *Review forgotten cards* gom các thẻ bạn đã nhấn Again hôm nay.

### Tạm hoãn

**Là gì**

Thẻ bị tạm hoãn (suspend) vẫn được giữ, lịch ôn giữ nguyên, nhưng không bao giờ hiện khi ôn, cho tới
khi bạn bỏ tạm hoãn (**Browse** → thẻ → **Toggle Suspend**). Browser hiện nó màu vàng.

![Browser: hai thẻ bị tạm hoãn màu vàng, ngày đến hạn trong ngoặc](images/16-suspended.png)

**Ví dụ**

Memory Stages giữ một thẻ ở trạng thái tạm hoãn cho tới khi thẻ cùng note mà nó chờ đã vững
([chuỗi mở khóa](../memory-stages/terms.vi.md#chuỗi-mở-khóa)).

### Ẩn tới ngày mai

**Là gì**

Thẻ bị ẩn (bury) được cất đi tới ngày mai: Anki đưa nó trở lại vào ngày hôm sau, lịch ôn không đổi.
Tìm *is:buried* trong Browser để xem các thẻ này.

**Ví dụ**

Vào ngày lung lay, Memory Stages ẩn các thẻ đã mở đến hạn hôm nay
([tạm giữ lại](../memory-stages/terms.vi.md#tạm-giữ-lại)): ngày mai chúng quay lại, ngày đến hạn giữ nguyên.

## Omnia · Cài đặt

### Cài đặt theo note type

**Là gì**

Cài đặt riêng của một [note type](#note-type), hoặc một thẻ của nó (*Vocab › Synonym*), trong Auto
Flip, Audio Speed, Answer Grading, Overdue Guard hay Voice Answer: nút **Note type / thẻ** cạnh
**Hướng dẫn**. Cài đặt
của thẻ được ưu tiên hơn của note type. Mục đã lưu giữ **toàn bộ** giá trị: mặc định đổi sau này
không đụng tới nó; gỡ nó (×) để theo mặc định trở lại. ● đánh dấu giá trị khác mặc định, và danh
sách ghi số lượng ("2 giá trị khác mặc định"). **Lưu** dùng được ngay sau khi thêm, để giữ mặc
định hôm nay. Cài đặt "Giống nhau cho mọi note type" được đổi ở trang mặc định. Tới khi có cài đặt
riêng, một thẻ dùng cài đặt của note type của nó, còn note type dùng cài đặt của trang mặc định:
trang nói rõ điều đó, kèm nút **Tùy chỉnh**.

![Auto Flip đang chỉnh cho Vocab (demo) › Synonym; Note type đếm 1](images/17-note-type-settings.vi.png)

**Ví dụ**

Auto Flip hiện đáp án trong 3 giây. Trong **Note type / thẻ**, thêm *Vocab*, đặt **Đáp án hiện trong** là
6 giây; thêm *Vocab › Synonym*, đặt 2 giây. Mỗi giá trị được lưu ngay khi bạn đặt. Khoảng
chờ riêng của deck vẫn được ưu tiên.

### Cài đặt có tên

**Là gì**

Một note type được học theo nhiều cách. Biểu tượng **Danh sách** trên mỗi dòng của **Note type / thẻ** hiện mọi
[cài đặt](#cài-đặt-theo-note-type) nó đang giữ, mỗi cái một tên riêng, cái đang dùng có dấu chấm.

- **Nhấn cái khác** để dùng nó từ thẻ kế tiếp.
- **Thêm** một tên: nó là bản sao của cái đang dùng, và được dùng ngay. Sau đó nhấn **Sửa**.
- **Đổi tên** hoặc **Gỡ**; cái đang dùng không gỡ được.

Trỏ chuột vào tên dài để đọc hết. Mỗi tính năng có danh sách riêng: hãy đặt cùng tên cho những cài đặt đi cùng nhau (của
Auto Flip và của Voice Answer). Công tắc **Bật / Tắt** của dòng giữ nguyên dù đang dùng cái nào.

![Speaking (demo) giữ ba cài đặt; đang dùng Say it on the back](images/50-named-settings.vi.png)

**Ví dụ**

*Vocab* giữ *Trả lời ở mặt trước* và *Nói ở mặt sau* trong cả Voice Answer và Auto Flip: chọn cái cho hôm nay ở mỗi bên.

### Tắt cài đặt theo note type

**Là gì**

Mỗi dòng trong danh sách **Note type / thẻ** có năm biểu tượng, hiện tên khi bạn trỏ chuột vào:
**Sửa**, **Danh sách** ([cài đặt có tên](#cài-đặt-có-tên)), công tắc (**Đang bật ở đây: tắt** hoặc **Đang tắt ở đây: bật**), **Sao chép sang…** và
**Gỡ** (×). Khi **Tắt**, note type hoặc thẻ vẫn giữ
[cài đặt theo note type](#cài-đặt-theo-note-type), nhưng tính năng không chạy trên các thẻ của nó:
dòng của nó xám hơn, và trang của nó ghi "Đang tắt ở đây". Bạn vẫn sửa được nó. Tắt **Chạy trên
các note type khác** ở cuối danh sách thì tính năng dừng trên mọi note type không có trong danh sách.
Một thẻ theo công tắc riêng của nó nếu có, nếu không thì theo công tắc của note type: thẻ được liệt
kê riêng mặc định vẫn chạy, dù note type của nó không có trong danh sách (các thẻ khác của note type
đó thì không).

![Speaking (demo) đang bật; Vocab (demo) › Synonym đã tắt, xám hơn, công tắc ghi "Đang tắt ở đây: bật"](images/18-note-type-rows.vi.png)

**Ví dụ**

Auto Flip có 2 giây riêng cho *Vocab › Synonym*. Muốn tạm dừng nó ở đó, nhấn biểu tượng **Đang bật
ở đây: tắt** trên dòng: dòng chuyển xám, và 2 giây vẫn được giữ cho lúc bạn bật lại.

### Sao chép cài đặt theo note type

**Là gì**

Cho note type hoặc thẻ khác cùng [cài đặt theo note type](#cài-đặt-theo-note-type): trong danh
sách **Note type / thẻ**, nhấn biểu tượng **Sao chép sang…** của một dòng và chọn nơi nhận. Công tắc
**Bật / Tắt** của nó không được sao chép. Nơi đã có cài đặt riêng sẽ được hỏi trước (**Thay
thế** hoặc **Hủy**); **Hoàn tác** trong thông báo lấy lại bản sao. Thứ tự của Grading Status có
nút riêng trên trang của nó (**Sao chép thứ tự này sang**). Memory Stages giữ các note type của nó
trong một danh sách trên trang riêng, mỗi dòng có cùng **Sao chép sang…**, công tắc và ×; thiết lập
Memory Stages mà note type đích không dùng được sẽ không được sao chép, và trang nói rõ lý do.

**Ví dụ**

*Vocab* có cài đặt Voice Answer riêng. Nhấn **Sao chép sang…** trên dòng của nó, chọn *Words*: *Words* giờ
dùng cùng cài đặt. Chọn *Phrases*, vốn có cài đặt riêng: nó hỏi trước khi thay thế.

## Omnia · Chấm điểm

### Điểm đã đo

**Là gì**

Điểm Omnia tính từ chính câu trả lời của bạn trên thẻ này, không phải từ cảm giác của bạn và không
phải từ một phỏng đoán. Nó thay cho nút bạn nhấn. Answer Grading (những gì bạn gõ, hoặc lựa chọn
bạn bấm) và Voice Answer (những gì bạn nói) đo điểm.

![Một câu trả lời gõ thiếu một chữ, và bảng chi tiết: đã đo Good, gõ đúng 89%](images/10-measured.vi.png)

**Ví dụ**

Bạn gõ *fasinate* thay cho *fascinate*: đúng 89% số chữ, một điểm Good đã đo. Trên thẻ quá hạn,
Overdue Guard giữ nó khi nó đến từ một [câu trả lời đáng tin](#câu-trả-lời-đáng-tin), và không bao
giờ đổi nó thành Again.

### Điểm bài kiểm tra

**Là gì**

Thứ một lựa chọn bạn bấm, hoặc bài kiểm tra riêng của card template, báo lại: bạn đúng bao nhiêu
phần, trên tổng bao nhiêu, và mất bao lâu. Template gửi nó bằng
`pycmd("omnia:answer:quiz:<đúng>:<tổng>:<ms>:<card id>")`; choice của Memory Stages gửi giúp
bạn. Phần **Chọn** của Answer Grading chấm thẻ theo điểm này thay vì theo nút bạn bấm, và không bao
giờ là Easy: bài kiểm tra cùng lắm là bài nhận diện. Chỉ điểm từ chính thẻ trong màn hình ôn mới
được tính (không phải từ previewer hay trình sửa thẻ), và nó bị quên khi thẻ tiếp theo hiện ra.

![Một bài kiểm tra của Memory Stages: nghĩa của từ, và bốn lựa chọn bên dưới](images/03-quiz.vi.png)

**Ví dụ**

Đúng từ 80% là Good, từ 50% là Hard, ít hơn là Again; chậm hơn 10 giây mỗi câu thì bị trừ 25%. Một
bài kiểm tra từ đồng nghĩa đúng cả 3 trong 20 giây: Good; trong 40 giây: Hard.

### Câu trả lời đáng tin

**Là gì**

Các loại câu trả lời mà Overdue Guard giữ [điểm đã đo](#điểm-đã-đo) của chúng trên thẻ
[quá hạn](#đến-hạn-và-quá-hạn), được tick trong **Câu trả lời đáng tin** ở trang của nó: mặc định là
câu gõ và câu nói, không gồm lựa chọn và bài kiểm tra. Good hay Easy đã đo từ loại không được tick
thành Hard (Again đã đo vẫn là Again).

**Ví dụ**

Ngày 31/12 bạn gõ đúng đáp án: Good được giữ. Bạn bấm đúng một trong bốn lựa chọn: Hard, cho tới
khi bạn tick **Lựa chọn và bài kiểm tra giữ điểm**.

### Trừ điểm trợ giúp

**Là gì**

Một khoản phạt: phần câu trả lời có trợ giúp bị trừ trước khi chấm. Một cue của Memory Stages
trừ theo [kiểu gợi ý](../memory-stages/terms.vi.md#kiểu-gợi-ý) của nó trên câu gõ hoặc câu nói, và
câu nói ở một choice của Memory Stages bị trừ **Nói đáp án ở choice: phạt** (mặc định 0%), chỉ
trên câu nói. Một cú bấm không bao giờ bị trừ. Hai khoản phạt cùng lúc trừ ít hơn tổng của chúng:
hai khoản 10% trừ 19%.

**Ví dụ**

Gõ đúng hoàn toàn với điền chỗ trống (5%): 0.95, Grading Status ghi *phạt (gợi ý cue −5%) →
Answer Grading: 95% · Good*.

### Thưởng Level 2

**Là gì**

Một khoản thưởng: điểm cộng cho câu trả lời ở một lượt [Level 2](../memory-stages/terms.vi.md#level-2)
của Memory Stages, vì nó hỏi một đáp án khác của note, một câu hỏi khó hơn. Câu gõ, câu chọn và
câu nói đều được thưởng (**Thưởng Level 2**, mặc định 50%). Với khoản phạt P và khoản thưởng R,
điểm s của mỗi bộ chấm thành **R + (1 − R) × (1 − P) × s**, rồi đi qua các dải của chính bộ chấm
đó:

- phạt được trừ trước, rồi thưởng lấp một phần chỗ điểm còn thiếu;
- điểm thấp nhất là R: với 50%, câu sai được 0.50, Hard với các dải mặc định;
- chỉ câu đúng hoàn toàn và không bị phạt mới đạt 100%, và điểm càng cao thì được cộng càng ít.

**Ví dụ**

Với 50%: 1.00 vẫn là 1.00, 0.95 thành 0.975, 0.75 thành 0.875, 0.40 thành 0.70 và 0 thành 0.50.
Nói một từ đồng nghĩa được 0.79 với cue điền chỗ trống (5%): 0.50 + 0.50 × 0.95 × 0.79 = 0.875,
Good; không có thưởng thì 0.75, Hard.

### Giới hạn Hard

**Là gì**

Thẻ [quá hạn](#đến-hạn-và-quá-hạn) được trả lời Hard chờ được bao lâu: [interval cũ](#interval-cũ)
× **Hard khi trễ chờ tối đa** (mặc định 1.2×), tối đa **…và tối đa** ngày khi bạn đặt mục đó, và
luôn ít nhất thêm một ngày so với interval cũ (kể cả khi vượt giới hạn ngày đó). Nó chỉ rút ngắn
[interval mới](#interval-mới) của Anki, và điểm vẫn là Hard.

![Các nút của một thẻ quá hạn khi bật Display Interval: Hard 1mo → 12d, Good và Easy giữ thời gian của Anki](images/08-hard-cap.png)

**Ví dụ**

Interval cũ 10 ngày × 1.2 = 12 ngày. Ngày 31/12 Hard sẽ chờ *1mo*; nút ghi *1mo → 12d*, và thẻ quay
lại sau 12 ngày.

### Thứ tự chấm điểm

**Là gì**

Thứ tự các tính năng chấm điểm chạy: nút của bạn, rồi Answer Grading, Voice Answer và Overdue
Guard. Các bộ chấm chạy từ trên xuống: mỗi bộ đo được câu trả lời của bạn sẽ thay điểm đã có, nên
bộ đo sau cùng quyết định, rồi Overdue Guard xét lại nó. Bạn có thể đổi thứ tự này trong **Thứ tự
chấm** của Grading Status, cả cho riêng một note type hay một loại thẻ. Bảng
đầy đủ ở mục *Lưu ý* của [Grading Status](../grading-status/README.vi.md#lưu-ý).

![Bảng chi tiết: Auto Flip sẽ chấm Good, Answer Grading đã đo Good với 89%, và trạng thái của Overdue Guard](../grading-status/images/04-panel.vi.png)

**Ví dụ**

Một câu nói được gõ vào ô được cả Answer Grading lẫn Voice Answer đo: Voice Answer, mặc định đứng
thấp hơn, thay điểm của Answer Grading và quyết định; Overdue Guard chạy cuối cùng.

### Cụm từ khóa

**Là gì**

Các cụm từ mà một câu trả lời nói tốt nên có, liệt kê trong một field của note (mặc định là
**KeyPhrases**), cách nhau bằng `||` hoặc mỗi dòng một cụm. Voice Answer đánh dấu những cụm bạn đã
nói.

![Field KeyPhrases của một note nói: wake up || have breakfast || take the bus || listen to a podcast](images/11-key-phrases-field.png)

**Ví dụ**

*wake up || have breakfast || take the bus || listen to a podcast*: bốn cụm.

### Các dải điểm

**Là gì**

Thanh đổi một điểm số đã đo thành điểm chấm: mỗi dải, từ Again tới Easy, phủ một khoảng điểm số, và
bạn kéo mốc giữa hai dải để dời nó. Answer Grading và Voice Answer mỗi tính năng có một thanh trong
trang của nó.

![Thanh Các dải điểm của Answer Grading: Hard dưới 0.7, Good từ 0.7, Easy từ 0.95](../answer-grading/images/04-easy-band.vi.png)

**Ví dụ**

Các dải mặc định của Voice Answer: dưới 50% là Again, từ 50% là Hard, từ 80% là Good, từ 95% là
Easy. 75% rơi vào Hard.

## Omnia · Model AI

### Nhà cung cấp

**Là gì**

Bên chạy model cho Omnia: một dịch vụ đám mây như OpenAI hay OpenRouter, hoặc một
[endpoint](#endpoint) của riêng bạn. Nhà cung cấp trả phí tính tiền mỗi yêu cầu.

![🔑 Key: thẻ OpenRouter, một nhà cung cấp đang chờ API key của nó](../ai-settings/images/02-keys.vi.png)

**Ví dụ**

OpenRouter, với key của bạn, chạy model mà Phrase Check gọi.

### Endpoint

**Là gì**

Một máy chủ của riêng bạn mà Omnia gửi yêu cầu AI tới: một địa chỉ (**Base URL** của nó), một key,
và các model nó có. Nó hiện như một nhà cung cấp, với tên riêng của nó. Xem
[Model tự chạy](../local-server/README.vi.md).

![Thẻ của endpoint: Base URL, API key và các danh sách model](../local-server/images/02-card.vi.png)

**Ví dụ**

*Cài đặt: AI* → **🔑 Key** → một cái tên như `my-server` → **Thêm endpoint**, rồi Base URL
`http://<server>:8000/v1` của nó.

### API key

**Là gì**

Mã bí mật nhà cung cấp đưa cho bạn, để họ biết ai đang hỏi và tính tiền ai. Nó chỉ nằm trên máy
tính này và không bao giờ được đồng bộ.

![🔑 Key: thẻ OpenRouter và ô API key của nó](../ai-settings/images/02-keys.vi.png)

**Ví dụ**

Dán key OpenRouter của bạn vào thẻ **OpenRouter** trong **🔑 Key**, rồi **Lưu**.

### Loại model

**Là gì**

Việc mà một model làm, mỗi loại một tab trong *Cài đặt: AI*: **Văn bản** viết và kiểm tra chữ,
**Hình ảnh** vẽ ảnh cho note, **Âm thanh** đọc chữ thành giọng, **Giọng nói** đổi lời bạn nói thành
chữ. Mỗi loại có model mặc định riêng.

![Cài đặt: AI, mỗi loại một tab: Văn bản, Hình ảnh, Âm thanh và Nhận dạng giọng nói](../ai-settings/images/01-open.vi.png)

**Ví dụ**

Field Definition của Smart Notes dùng một model Văn bản; field Example audio dùng một model Âm thanh.

### Mặc định của Omnia

**Là gì**

Model mà *Cài đặt: AI* đặt cho mỗi loại. Mọi tính năng dùng nó, trừ khi bạn cho tính năng đó model
riêng ở dòng **Model** trong trang của nó.

![Tab Văn bản: Mặc định của Omnia, một Nhà cung cấp, một Model và Chế độ của nó](../ai-settings/images/03-default.vi.png)

**Ví dụ**

Phrase Check để ở **Mặc định của Omnia** sẽ dùng model của tab Văn bản.

### Kế thừa

**Là gì**

*(kế thừa)* ở một field của Smart Notes nghĩa là "không có lựa chọn riêng": field dùng model của
Smart Notes.

![Bảng Field của Smart Notes: Nhà cung cấp và Model của mỗi field ở (kế thừa)](../smart-notes/images/02-fields.vi.png)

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

## Omnia · Model trên máy

### Model trên máy

**Là gì**

Tab của *Cài đặt: AI* chạy model AI ngay trên máy tính này: không cần mạng, miễn phí, dữ liệu không
rời khỏi máy. Nó cài những gì Omnia không mang theo được bên trong Anki: omnia-infer, để chạy các
model, và **Runtime khác** như bộ mã hóa âm thanh dùng để cắt âm thanh cloze.

![Model trên máy: omnia-infer đang chạy, với địa chỉ và key của nó, rồi danh sách Model](../ai-settings/images/06-native.vi.png)

**Ví dụ**

*Cài đặt: AI* → **Model trên máy** → **Cài omnia-infer**.

### omnia-infer

**Là gì**

Máy chủ model của chính Omnia. Cài từ **Model trên máy**, nó chạy model văn bản, nhận dạng giọng
nói, giọng đọc và nhúng câu trên máy tính này, hoặc trên một máy khác bạn tự chạy, và Omnia kết nối
với nó như một [endpoint](#endpoint). Xem [omnia-infer](../ai-settings/omnia-infer.vi.md).

![omnia-infer (chạy trên máy) đang chạy: Địa chỉ, API key và các nút của nó](../ai-settings/images/o02-running.vi.png)

**Ví dụ**

Khi nó chạy, thêm nó vào **🔑 Key** với **Địa chỉ** và **API key** mà dòng của nó hiện.

### Chuẩn bị

**Là gì**

Cài runtime mà một model cần trên omnia-infer, cho CPU hoặc GPU. Nút **⬇ Tải về** của một model trên
thẻ omnia-infer trong **🔑 Key** làm việc này trước khi runtime còn thiếu. Một runtime được mọi model
chạy trên nó dùng chung, nên chỉ chuẩn bị một lần.

![Model: danh mục, các cỡ của một model, nhãn chế độ và trạng thái của nó](../ai-settings/images/o03-models.vi.png)

**Ví dụ**

**⬇ Tải về · 1.6 GB** của Whisper small trên GPU: ⓘ của nó ghi **Runtime mlx_whisper 120 MB + trọng
số 1.5 GB**. Tải Whisper base ngay sau đó thì chỉ tải trọng số: runtime đã được chuẩn bị.

### Đã cài (model)

**Là gì**

Model có [trọng số](#trọng-số) nằm trên máy chủ cho một chế độ: mọi yêu cầu gọi tới nó ở chế độ đó
đều dùng được, và nó được nạp khi có yêu cầu đầu tiên. Mọi ô chọn model chỉ liệt kê model đã cài.

![Thẻ của endpoint: mỗi dòng model có CPU hay GPU, các model đã cài, và một lượt tải đang chạy](../local-server/images/05-model-rows.vi.png)

**Ví dụ**

Trên thẻ của endpoint trong **🔑 Key**, nó ghi **Đã cài · 2.5 GB**; model chưa cài ghi **⬇ Tải về ·
2.5 GB** kèm nút **⬇ Tải về**. **🗑 Gỡ** trên dòng của nó gỡ model đó khỏi chế độ đó.

### Trọng số

**Là gì**

Chính bản thân model: những tệp lớn chứa các con số nó đã học, thường vài trăm megabyte.

**Ví dụ**

omnia-infer tải chúng xuống khi bạn bấm **⬇ Tải về** của một model trên thẻ của nó, và xóa chúng khi
bạn gỡ model khỏi chế độ cuối cùng (**🗑 Gỡ**).
