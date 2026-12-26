# Thuật ngữ của Memory Stages

Các từ mà trang và hướng dẫn của Memory Stages dùng, mỗi từ giải thích một lần: **Là gì**, có hình
khi hình giúp hiểu rõ hơn, và một **Ví dụ**. Những từ Anki và các tính năng khác dùng chung
(stability, interval, note type…) nằm trong [bảng thuật ngữ](../glossary/README.vi.md) chung.

## Dạng hỏi

### Field câu trả lời

**Là gì**

Field mà một card template hỏi bạn nhớ ra, chọn cho từng card template trên trang của Memory
Stages. Template có field đáp án được hỏi dạng [choice](#choice), [cue](#cue) hoặc
[dạng gõ](#dạng-gõ); template không có thì tự nó không hỏi gì, chỉ [đổi field](#đổi-field) và
[audio mặt sau](#audio-mặt-sau) có thể thay đổi nó. Field liệt kê nhiều mục (*a || b*, hoặc một
danh sách gạch đầu dòng) là một đáp án: hiện các mục tách nhau (*a · b*), và gợi ý từng mục một.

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
[kiểu gợi ý](#kiểu-gợi-ý) của card template, kèm ô để trả lời ngay trên dòng gợi ý. Bạn gõ (hoặc
nói) cả đáp án vào đó.

**Ví dụ**

`r e _ i _ _ e _ t` và ô ngay bên cạnh.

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
gõ hoặc nói đáp án từ trí nhớ. Thỉnh thoảng câu hỏi lấy từ một field khác ([đổi field](#đổi-field))
và mặt sau phát audio khác ([audio mặt sau](#audio-mặt-sau)). Thẻ tự nó không hỏi gì cũng tới mức
này theo cùng phép thử, cho các cặp đổi của nó.

**Ví dụ**

Hai tuần sau khi học *resilient* bạn gõ nó từ định nghĩa.

### Đổi field

**Là gì**

Khi thẻ tới dạng gõ, hiện một field khác thay cho field template đang hiện, trong một phần số lượt
ôn (**Tỉ lệ đổi**, mặc định 70 %), có che đáp án khi field đó chứa chữ và **che đáp án** đang bật.
Bạn liệt kê các nhóm cho từng card template ở **Đổi ở mặt trước**: một cặp (→ một chiều, ↔ hai
chiều, mỗi field vào chỗ field kia) và các cặp liên kết với nó bằng **+**, đổi cùng nó (một câu và
audio của nó). Lượt ôn có đổi chọn ngẫu nhiên một nhóm trong các nhóm mà note có điền field thứ
hai. Field nào cũng thay được cho field nào. Card template của bạn không bao giờ bị sửa.

**Ví dụ**

Definition → Example 1 và Definition → Example 2 ở 70 %: *She was ______ after the loss*, hoặc câu
ví dụ thứ hai, thay cho định nghĩa.

### Audio mặt sau

**Là gì**

Audio khác mà mặt sau phát thay cho audio của nó, khi thẻ đã tới [dạng gõ](#dạng-gõ), trong một
phần số lượt ôn: các nhóm bạn liệt kê cho từng card template ở **Đổi ở mặt sau**, chọn ngẫu nhiên
một nhóm; đổi ở mặt sau cũng có thể hiện bất kỳ field nào khác, nhưng field câu trả lời chỉ được
đổi chỗ với một field khác (↔). Card template nào cũng có thể có.

**Ví dụ**

Definition (audio) → Example 1 (audio) và → Example 2 (audio): một từ bạn gõ được phát một trong
các ví dụ của nó khoảng 7/10 lần, còn lại phát định nghĩa.

### Dạng được chọn

**Là gì**

Các dạng một card template có thể được hỏi, đánh dấu ở **Dạng hỏi**: choice, cue, gõ. Khi một
lượt ôn cần dạng không được chọn, dạng khó hơn kế tiếp đang được chọn sẽ được dùng, nếu không có
thì dạng dễ hơn gần nhất; không chọn dạng nào thì Memory Stages không hỏi gì trên thẻ.

**Ví dụ**

Bỏ chọn Choice: thẻ mới hiện cue thay vì bốn lựa chọn.

## Mức trả lời

### Level 1

**Là gì**

Mức mọi thẻ bắt đầu: hỏi field câu trả lời của chính card template, theo dạng mà trí nhớ của thẻ
cần (choice, cue hoặc gõ).

**Ví dụ**

*mean2word* hiện định nghĩa và hỏi *resilient*.

### Level 2

**Là gì**

Mức mà thẻ đã vững đạt tới (mặc định stability 30 ngày và khả năng nhớ 90 %): nó hỏi một đáp án
khác của note, một [đáp án Level 2](#đáp-án-level-2), mỗi đáp án có [nấc thang](#nấc-thang) riêng.
Một lần quên đưa thẻ về Level 1.

**Ví dụ**

*mean2word* hiện định nghĩa kèm nhãn **Synonym** và hỏi *tough* hoặc *hardy*.

### Đáp án Level 2

**Là gì**

Một đáp án có nhãn mà Level 2 có thể hỏi: một nhãn hiện trên thẻ, một field chứa các
[mục](#mục), cách đọc chúng, và một Field âm thanh cho audio của chúng. Mỗi card template có tối
đa năm.

**Ví dụ**

Synonym (field *Synonyms*), Antonym (field *Antonyms*).

### Mục

**Là gì**

Một đáp án mà field của đáp án Level 2 liệt kê: *tough, hardy; strong* có ba mục. Dạng gõ chấp
nhận bất kỳ mục nào; choice hoặc cue hỏi một mục, cố định cho lượt ôn đó.

**Ví dụ**

Được hỏi từ đồng nghĩa của *resilient* bằng cách gõ, *hardy* đúng và *tough* cũng đúng.

### Phần đáp án

**Là gì**

Phần của một mục là đáp án; phần còn lại là chi tiết, hiện ở mặt sau cùng với nó.

**Ví dụ**

“bounce back (informal): to recover quickly” → *bounce back*.

### Nấc thang

**Là gì**

Vị trí của một đáp án Level 2 của thẻ: choice, cue hoặc gõ (hoặc về Level 1 sau khi sai ở
choice). Đúng liên tiếp thì lên nấc, sai liên tiếp thì xuống nấc; nó được lưu trong dữ liệu của
chính thẻ, nên mỗi đáp án của mỗi thẻ leo riêng và một lần quên không làm mất nó.

**Ví dụ**

Từ đồng nghĩa chọn đúng một lần thì lên cue, trong khi từ trái nghĩa của cùng thẻ vẫn là choice.

## Chuỗi mở khóa

### Vững

**Là gì**

Thẻ đã nhớ đủ chắc để mở các thẻ đang chờ nó: mặc định stability 21 ngày và 85 % khả năng nhớ.

**Ví dụ**

Một từ ôn tốt khoảng một tháng là vững.

### Chuỗi mở khóa

**Là gì**

Card template nào của note chờ template nào: template mở sau một template khác bị khóa (tạm ngưng
và đánh dấu) trong mỗi note tới khi thẻ của template kia trong note đó [vững](#vững). Nó có thể chờ nhiều thẻ
cùng lúc, khi tên chúng chỉ khác nhau ở con số (*mọi thẻ Question*): nó mở cùng thẻ cuối cùng, và thẻ
bạn tự tạm ngưng thì không cần chờ. Mỗi ngày mở tối đa 10 note, mạnh nhất trước. Note không có thẻ kia thì thẻ đang chờ luôn mở.

**Ví dụ**

*mean2word* mở sau *word2mean*, *wordweb* sau *mean2word*.

### Tạm giữ lại

**Là gì**

Vào ngày thẻ mà một thẻ đã mở đang chờ bị lung lay, thẻ đã mở đó, nếu đến hạn hôm nay, bị
[ẩn tới ngày mai](../glossary/README.vi.md#ẩn-tới-ngày-mai); không có gì bị xếp lịch lại. Lung lay nghĩa là khả năng
nhớ của nó dưới **Tạm giữ dưới** (mặc định 80%)<!-- setting: memory_stage.hold_below -->, nó đang learning hay relearning, hoặc bạn vừa
quên nó hôm nay (một [lapse](../glossary/README.vi.md#lapse)).

**Ví dụ**

Sau bốn tháng nghỉ, Card 1 của *resilient* (S = 30 ngày) có R = 78.4%: Card 2 đến hạn hôm nay của
nó chờ tới ngày mai, ngày đến hạn giữ nguyên.

## Template

### window.omniaCard

**Là gì**

Thứ Omnia đưa cho card template ở cả hai mặt thẻ trong màn hình ôn: id của thẻ và số lần thẻ đã được
trả lời (`card_id`, `reps`). Template gửi lại id cùng điểm bài kiểm tra, và có thể xoay vòng điều nó
hỏi theo số lần đó. Nó không nói gì về Memory Stages: dạng hỏi của thẻ do chính Memory Stages vẽ. Nó
không có trong trình sửa thẻ và previewer, nên template cần cách dự phòng ở đó.

**Ví dụ**

*wordweb* của AnkiVocabulary chọn từ đồng nghĩa để hỏi theo `reps`, nên lượt ôn sau hỏi từ khác.
