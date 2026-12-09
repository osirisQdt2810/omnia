# Thuật ngữ của Memory Stages

Các từ mà trang và hướng dẫn của Memory Stages dùng, mỗi từ giải thích một lần: **Là gì**, có hình
khi hình giúp hiểu rõ hơn, và một **Ví dụ**. Những từ Anki và các tính năng khác dùng chung
(stability, interval, note type…) nằm trong [bảng thuật ngữ](../glossary/README.vi.md) chung.

## Các vai trò

### Vai trò

**Là gì**

Một card template dùng để làm gì, đặt cho từng template của note type trên trang Memory Stages:
**Core**, **Truth**, **Relation** hoặc **Không dùng** (không tính vào độ vững của từ). Vai trò không
phải là field: note type của bạn không cần field nào tên Core hay Truth. Note type chưa từng cài
đặt bắt đầu với các template gõ chữ là Truth và các template còn lại là Core.

![Card template và vai trò: Meaning → Word là Truth, Synonym là Relation](images/02-roles.vi.png)

**Ví dụ**

*Vocab* có hai template: *Meaning → Word* là **Truth (thẻ gõ)**, *Synonym* là **Relation**.

### Thẻ core

**Là gì**

Thẻ kiểm tra chính từ đó, ví dụ từ → nghĩa hoặc điền chỗ trống trong câu ví dụ. Cho tới khi một
[thẻ truth](#thẻ-truth) được ôn, thẻ core yếu nhất đại diện cho [độ vững của từ](#độ-vững-của-từ).

![Một thẻ core: word2mean của AnkiVocabulary, resilient và nghĩa của nó](images/08-meaning-stage.vi.png)

**Ví dụ**

*resilient* → *able to recover quickly after something difficult* là một thẻ core.

### Thẻ truth

**Là gì**

Thẻ đo khả năng nhớ thật sự, thường là thẻ bạn gõ lại đáp án (*mean2word* trong AnkiVocabulary).
[Độ vững của từ](#độ-vững-của-từ) được đọc từ thẻ này. Một thẻ quyết định vì thẻ học rảnh tay với
[Auto Flip](../auto-flip/README.vi.md) được chấm Good theo giờ: các con số của nó chỉ nói thẻ đã hiện bao nhiêu
lần, không nói bạn có nhớ ra hay không. Thẻ truth cũng được tính là [thẻ core](#thẻ-core).

![Thẻ truth được hỏi dạng produce: một ô gõ trống cho từ](images/07-produce.vi.png)

**Ví dụ**

*Meaning → Word* hiện *able to recover quickly after something difficult*, và bạn gõ *resilient*.

### Thẻ quan hệ

**Là gì**

Thẻ về các từ "hàng xóm": đồng nghĩa, trái nghĩa, word family, phrasal verb. Học quá sớm, nó là
nhiễu, tranh chỗ với nghĩa của từ, nên Memory Stages [khóa](#khóa-và-mở-khóa) nó tới khi từ đã
vững. Khi đã mở, nó là thẻ bình thường, chỉ bị [tạm giữ lại](#tạm-giữ-lại) vào những ngày từ lung
lay.

![Thẻ wordweb của AnkiVocabulary: chọn từ đồng nghĩa, từ trái nghĩa và một dạng word family](images/09-relation-card.vi.png)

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

## Giai đoạn và câu hỏi

### Giai đoạn

**Là gì**

Điều template của thẻ nên tập trung vào, từ trí nhớ yếu nhất tới mạnh nhất: **meaning** (định
nghĩa), **usage** (từ trong một câu ví dụ) và **transfer** (câu hỏi khó hơn: ngữ cảnh mới, từ liên
quan, tự dùng từ). Được tính lại mỗi lần thẻ hiện ra, từ
[stability và retrievability](../glossary/README.vi.md#fsrs-stability-và-retrievability) của nó: transfer từ
**Giai đoạn transfer: stability tối thiểu** (mặc định 21 ngày) và
**Giai đoạn transfer: khả năng nhớ tối thiểu** (mặc định 85%), usage từ
**Giai đoạn usage: stability tối thiểu** (mặc định 4 ngày) và
**Giai đoạn usage: khả năng nhớ tối thiểu** (mặc định 80%), còn lại là meaning. Vì R giảm khi bạn nghỉ, thẻ tự lùi giai
đoạn, khác với quy tắc dựa vào [interval](../glossary/README.vi.md#interval). Memory Stages báo giai đoạn cho template
([window.omniaMastery](#windowomniamastery)); template quyết định hiện gì.

![Một thẻ AnkiVocabulary ở giai đoạn meaning: định nghĩa trong khối được tô viền](images/08-meaning-stage.vi.png)

**Ví dụ**

Một từ mới hiện định nghĩa (meaning). Ôn đúng ngày đến hạn với S = 9 ngày và R ≈ 90%, nó hiện một
câu ví dụ (usage). Ba tháng sau R còn 69.6%: quay về định nghĩa.

### Biên độ đổi giai đoạn

**Là gì**

Một vùng đệm quanh các ngưỡng khả năng nhớ, để thẻ lơ lửng gần ngưỡng không đổi
[giai đoạn](#giai-đoạn) qua lại cách ngày. Nó tính từ giai đoạn thẻ đã hiện lần cuối bạn trả lời
nó: để lên, R phải đạt ngưỡng cộng biên độ; để giữ hoặc đi xuống lại, chỉ cần ngưỡng trừ biên độ
(**Biên độ đổi giai đoạn**, mặc định 3 điểm). Đơn vị là điểm phần trăm: 3 điểm quanh ngưỡng 85% nghĩa là 88% và 82%, không phải 3% của 85%. Máy
sưởi có bộ điều nhiệt cũng vậy: sưởi tới 21 °C, và chỉ bật lại khi phòng xuống 19 °C.

**Ví dụ**

Với mặc định (transfer 85%, biên độ 3 điểm), thẻ S = 30 ngày đang ở transfer giữ transfer tới khi R
xuống dưới 82%, 81 ngày sau lần ôn; không có biên độ, nó rơi xuống ở 85%, sau 58 ngày.

### Dạng câu hỏi

**Là gì**

Cách thẻ đang hiện được hỏi: **choice**, chọn đáp án trong vài phương án; **cued**, có gợi ý như chữ
cái đầu hay một chỗ trống (rảnh tay: câu hỏi, một khoảng dừng, đáp án); **produce**, tự gõ hoặc tự
nói ra, không gợi ý. Được chọn theo [retrievability](../glossary/README.vi.md#fsrs-stability-và-retrievability) của thẻ ngay
lúc này, để câu hỏi đủ khó cho đáng trả lời mà không khó hơn: choice dưới
**Hỏi có gợi ý từ khả năng nhớ** (mặc định 75%), cued tới
**Tự nhớ ra từ khả năng nhớ** (mặc định 90%), produce từ mức đó. Thẻ new, learning, relearning và thẻ quên hôm nay luôn được hỏi dạng
choice. [Khung hỏi đáp](#khung-hỏi-đáp), hoặc template của riêng bạn, vẽ câu hỏi.

![Câu hỏi với gợi ý "r________" và nút Xem đáp án](images/06-cued.vi.png)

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

![Dạng câu hỏi thẻ hiển thị được, dưới các card template: choice, cued và produce đều được đánh dấu](images/02-roles.vi.png)

**Ví dụ**

Note type Phrasal Verbs không có danh sách phương án chỉ đánh dấu cued và produce. Một phrasal verb
bạn gần như đã quên (R = 60%, lẽ ra là choice) được hỏi dạng cued: hiện chữ cái đầu.

### Khung hỏi đáp

**Là gì**

Một khung Memory Stages vẽ dưới thẻ ở mặt câu hỏi, hỏi theo [dạng câu hỏi](#dạng-câu-hỏi) của thẻ:
nút bấm cho choice, gợi ý cho cued, ô gõ (hoặc lời nhắc nói to) cho produce. Dùng được với mọi note
type: chọn field chứa đáp án, không sửa template. Một lựa chọn hay câu gõ được kiểm tra ngay, khoảng
một giây sau thẻ lật, và thẻ được chấm theo kết quả như một [điểm bài kiểm tra](#điểm-bài-kiểm-tra).
Trong lúc nút chọn hay ô gõ đang chờ, [Auto Flip](../auto-flip/README.vi.md) không lật thẻ. Loại thẻ có template tự
chạy bài kiểm tra thì không có khung, và previewer hay trình sửa thẻ không hiện khung.

![Câu hỏi với bốn nút: lựa chọn sai màu đỏ, "resilient" màu xanh](images/05-choice.vi.png)

**Ví dụ**

*Vocab* với **Field đáp án** là *Word*: một thẻ còn yếu hiện bốn từ bên dưới. Bạn bấm *resilient*,
nó chuyển xanh, và thẻ được chấm Good.

### Điểm bài kiểm tra

**Là gì**

Thứ một bài kiểm tra của Memory Stages báo lại khi bạn trả lời: bạn đúng bao nhiêu phần, trên tổng
bao nhiêu, và mất bao lâu. Nó đến từ [khung hỏi đáp](#khung-hỏi-đáp) của Memory Stages, hoặc từ một
card template tự chạy bài kiểm tra và gửi điểm
([Memory Stages cho người viết template](templates.vi.md)). Thẻ được chấm theo điểm
này thay vì theo nút bạn bấm, và không bao giờ là Easy: bài kiểm tra cùng lắm là bài nhận diện. Chỉ
điểm từ chính thẻ trong màn hình ôn mới được tính (không phải từ previewer hay trình sửa thẻ), và nó
bị quên khi thẻ tiếp theo hiện ra.

![Một bài kiểm tra của Memory Stages: nghĩa của từ, và bốn lựa chọn bên dưới](../glossary/images/03-quiz.vi.png)

**Ví dụ**

Đúng hết → Good (Hard khi chậm hơn **Trả lời chậm khi quá**, mặc định 60 giây)<!-- setting: word_mastery.slow_answer_ms -->, đúng một phần → Hard, sai
hết → Again. Một bài kiểm tra từ đồng nghĩa đúng cả 3 trong 75 giây: Hard.

### window.omniaMastery

**Là gì**

Thứ Memory Stages đưa cho card template ở cả hai mặt thẻ: [giai đoạn](#giai-đoạn),
[dạng câu hỏi](#dạng-câu-hỏi), khả năng nhớ và stability của thẻ, cùng giai đoạn và khả năng nhớ
của cả từ. Template đọc nó để quyết định hiện gì. Nó không có trong trình sửa thẻ, previewer, và khi
Memory Stages tắt, nên template cần cách dự phòng cho những lúc đó. Đủ mọi khóa:
[Memory Stages cho người viết template](templates.vi.md).

**Ví dụ**

*word2mean* của AnkiVocabulary dời khối được tô viền từ định nghĩa sang Example 1 rồi Example 2 khi
thẻ đi từ meaning lên usage rồi transfer.

## Khóa thẻ quan hệ

### Khóa và mở khóa

**Là gì**

Khóa: Omnia đã [tạm hoãn](../glossary/README.vi.md#tạm-hoãn) một [thẻ quan hệ](#thẻ-quan-hệ) và đánh dấu là của mình, nên
thẻ không hiện ra. Mở khóa: thẻ hoạt động lại, được đánh dấu đã mở, và đến như một thẻ mới bình
thường. Một từ được mở khi [độ vững của từ](#độ-vững-của-từ) đã chắc: đạt
**Mở khóa thẻ quan hệ: stability của từ tối thiểu** (mặc định 21 ngày) và
**Mở khóa thẻ quan hệ: khả năng nhớ của từ tối thiểu** (mặc định 85%), không
thẻ nào đang learning hay bị quên hôm nay. Từ vững nhất được mở trước, tối đa
**Số từ mở khóa mỗi ngày** (mặc định 10). Chỉ thẻ quan hệ còn mới mới bị khóa: thẻ bạn đã học không bị khóa lại, thẻ bạn tự tạm hoãn
không bị đụng tới. Tắt Memory Stages sẽ bỏ tạm hoãn mọi thẻ nó đã khóa.

![Browser: thẻ Synonym của mỗi từ bị tạm hoãn, màu vàng, tới khi từ đã vững](../glossary/images/16-suspended.png)

**Ví dụ**

Thẻ truth của *resilient* đạt S = 32 ngày: [lần kiểm tra](#lần-kiểm-tra-thẻ-quan-hệ) ngay sau câu
trả lời mở khóa thẻ đồng nghĩa của nó, thẻ này đến cùng các thẻ mới của bạn.

### Tạm giữ lại

**Là gì**

Vào ngày một từ đã mở bị lung lay, các thẻ quan hệ đến hạn hôm nay của nó bị
[ẩn tới ngày mai](../glossary/README.vi.md#ẩn-tới-ngày-mai); không có gì bị xếp lịch lại. Lung lay nghĩa là
[độ vững của từ](#độ-vững-của-từ) có khả năng nhớ dưới **Tạm giữ thẻ quan hệ khi khả năng nhớ
dưới** (mặc định 80%)<!-- setting: word_mastery.hold_below -->, một thẻ của nó đang learning hay relearning, hoặc bạn vừa quên một thẻ của nó
hôm nay (một [lapse](../glossary/README.vi.md#lapse)).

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

## Dạng hỏi và chuỗi mở khóa

### Field câu trả lời

**Là gì**

Field mà một card template hỏi bạn nhớ ra, chọn cho từng card template trên trang của Memory
Stages. Template có field đáp án được hỏi dạng [choice](#choice), [cue](#cue) hoặc
[dạng gõ](#dạng-gõ); template không có thì tự nó không hỏi gì, chỉ [audio mặt sau](#audio-mặt-sau)
có thể đổi.

**Ví dụ**

*mean2word* hỏi *Word*; *word2mean* hiện từ và không hỏi gì.

### Choice

**Là gì**

Dạng hỏi cho thẻ mới, đang học, vừa quên hôm nay, hoặc khả năng nhớ đã xuống thấp: bốn lựa chọn.
Bấm là được chấm ngay: đúng (Good) hoặc sai (Again).

**Ví dụ**

Một từ mới hiện *resilient*, *reside*, *resist* và *recover*; bạn bấm *resilient*: Good.

### Cue

**Là gì**

Dạng hỏi ở giữa choice và dạng gõ: đáp án hiện ra với một số chữ bị che, theo
[kiểu gợi ý](#kiểu-gợi-ý) của card template. Bạn gõ (hoặc nói) cả đáp án.

**Ví dụ**

`r e _ i _ _ e _ t` phía trên ô gõ.

### Kiểu gợi ý

**Là gì**

Cách cue che đáp án: điền chỗ trống, chữ đầu và cuối, nửa đầu, hoặc xáo chữ. Ngẫu nhiên, mặc định,
chọn một kiểu mỗi lượt ôn trong các kiểu hợp với đáp án (đáp án 3-4 chữ không bao giờ có nửa đầu
hay xáo chữ).

**Ví dụ**

*bounce back* với chữ đầu và cuối: `b _ _ _ _ e   b _ _ k`.

### Phạt cue

**Là gì**

Câu trả lời có đo điểm mà kèm cue bị trừ bao nhiêu, theo kiểu gợi ý: 3 % cho chữ đầu và cuối, 5 %
cho điền chỗ trống, 8 % cho nửa đầu, 10 % cho xáo chữ (bạn chỉnh được).

**Ví dụ**

Gõ đúng hoàn toàn với điền chỗ trống: 95 %. Nếu Easy bắt đầu từ 95 % thì là Easy; với xáo chữ,
90 %: Good.

### Dạng gõ

**Là gì**

Dạng hỏi cho thẻ đã nhớ lâu (stability 7 ngày) và vẫn còn nhớ (khả năng nhớ 85 %): không gợi ý,
gõ hoặc nói đáp án từ trí nhớ. Thỉnh thoảng câu hỏi lấy từ một field khác ([đổi field](#đổi-field)).

**Ví dụ**

Hai tuần sau khi học *resilient* bạn gõ nó từ định nghĩa.

### Đổi field

**Là gì**

Ở dạng gõ, hỏi từ một field khác field của template, trong một phần số lượt ôn, có che đáp án. Các
field đi kèm đổi theo, và note để trống field mới thì giữ field cũ. Card template của bạn không bao
giờ bị sửa.

**Ví dụ**

Definition → Example 1 ở 70 %: *She was ______ after the loss* thay cho định nghĩa.

### Vững

**Là gì**

Thẻ đã nhớ đủ chắc để mở các thẻ đang chờ nó: mặc định stability 21 ngày và 85 % khả năng nhớ.
Thẻ vững cũng phát [audio mặt sau](#audio-mặt-sau) mức chắc.

**Ví dụ**

Một từ ôn tốt khoảng một tháng là vững.

### Chuỗi mở khóa

**Là gì**

Card template nào của note chờ template nào: template mở sau một template khác bị khóa (tạm ngưng
và đánh dấu) trong mỗi note tới khi thẻ của template kia trong note đó [vững](#vững). Mỗi ngày mở
tối đa 10 note, mạnh nhất trước. Note không có thẻ kia thì thẻ đang chờ luôn mở.

**Ví dụ**

*mean2word* mở sau *word2mean*, *wordweb* sau *mean2word*.

### Audio mặt sau

**Là gì**

Với card template không có field câu trả lời: audio mặt sau phát khi thẻ ngày càng vững, từ ba field:
chưa chắc, vừa, chắc.

**Ví dụ**

Definition khi từ còn mới, Example 1 từ stability 4 ngày, Example 2 khi đã vững.
