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
[audio mặt sau](#audio-mặt-sau) có thể thay đổi nó.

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

`r e _ i _ _ e _ t` phía dưới ô gõ.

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

Khi thẻ tới dạng gõ, hỏi từ một field khác field của template, trong một phần số lượt ôn (**Tỉ lệ
đổi**, mặc định 70 %), có che đáp án. Bạn liệt kê các cặp field cho từng card template ở **Mặt
trước: hỏi từ**; lượt ôn có đổi chọn ngẫu nhiên một cặp trong các cặp mà note có điền field thứ
hai. Các field đi kèm đổi theo. Card template của bạn không bao giờ bị sửa.

**Ví dụ**

Definition → Example 1 và Definition → Example 2 ở 70 %: *She was ______ after the loss*, hoặc câu
ví dụ thứ hai, thay cho định nghĩa.

### Audio mặt sau

**Là gì**

Audio khác mà mặt sau phát thay cho audio của nó, khi thẻ đã tới [dạng gõ](#dạng-gõ), trong một
phần số lượt ôn: các cặp field audio bạn liệt kê cho từng card template ở **Mặt sau: phát audio**,
chọn ngẫu nhiên một cặp. Card template nào cũng có thể có.

**Ví dụ**

Definition (audio) → Example 1 (audio) và → Example 2 (audio): một từ bạn gõ được phát một trong
các ví dụ của nó khoảng 7/10 lần, còn lại phát định nghĩa.

## Chuỗi mở khóa

### Vững

**Là gì**

Thẻ đã nhớ đủ chắc để mở các thẻ đang chờ nó: mặc định stability 21 ngày và 85 % khả năng nhớ.

**Ví dụ**

Một từ ôn tốt khoảng một tháng là vững.

### Chuỗi mở khóa

**Là gì**

Card template nào của note chờ template nào: template mở sau một template khác bị khóa (tạm ngưng
và đánh dấu) trong mỗi note tới khi thẻ của template kia trong note đó [vững](#vững). Mỗi ngày mở
tối đa 10 note, mạnh nhất trước. Note không có thẻ kia thì thẻ đang chờ luôn mở.

**Ví dụ**

*mean2word* mở sau *word2mean*, *wordweb* sau *mean2word*.

### Tạm giữ lại

**Là gì**

Vào ngày thẻ mà một thẻ đã mở đang chờ bị lung lay, thẻ đã mở đó, nếu đến hạn hôm nay, bị
[ẩn tới ngày mai](../glossary/README.vi.md#ẩn-tới-ngày-mai); không có gì bị xếp lịch lại. Lung lay nghĩa là khả năng
nhớ của nó dưới **Tạm giữ dưới** (mặc định 80%)<!-- setting: word_mastery.hold_below -->, nó đang learning hay relearning, hoặc bạn vừa
quên nó hôm nay (một [lapse](../glossary/README.vi.md#lapse)).

**Ví dụ**

Sau bốn tháng nghỉ, Card 1 của *resilient* (S = 30 ngày) có R = 78.4%: Card 2 đến hạn hôm nay của
nó chờ tới ngày mai, ngày đến hạn giữ nguyên.

## Template

### Điểm bài kiểm tra

**Là gì**

Thứ một bài kiểm tra của Memory Stages báo lại khi bạn trả lời: bạn đúng bao nhiêu phần, trên tổng
bao nhiêu, và mất bao lâu. Nó đến từ một [cue](#cue) nói mà bạn tự đánh dấu, hoặc từ một card
template tự chạy bài kiểm tra và gửi điểm bằng
`pycmd("omnia:word_mastery:score:<đúng>:<tổng>:<ms>:<card id>")`. Thẻ được chấm theo điểm
này thay vì theo nút bạn bấm, và không bao giờ là Easy: bài kiểm tra cùng lắm là bài nhận diện. Chỉ
điểm từ chính thẻ trong màn hình ôn mới được tính (không phải từ previewer hay trình sửa thẻ), và nó
bị quên khi thẻ tiếp theo hiện ra.

![Một bài kiểm tra của Memory Stages: nghĩa của từ, và bốn lựa chọn bên dưới](../glossary/images/03-quiz.vi.png)

**Ví dụ**

Đúng hết → Good (Hard khi chậm hơn **Trả lời bài kiểm tra chậm**, mặc định 60 giây)<!-- setting: word_mastery.slow_answer_ms -->, đúng một phần → Hard, sai
hết → Again. Một bài kiểm tra từ đồng nghĩa đúng cả 3 trong 75 giây: Hard.

### window.omniaCard

**Là gì**

Thứ Omnia đưa cho card template ở cả hai mặt thẻ trong màn hình ôn: id của thẻ và số lần thẻ đã được
trả lời (`card_id`, `reps`). Template gửi lại id cùng điểm bài kiểm tra, và có thể xoay vòng điều nó
hỏi theo số lần đó. Nó không nói gì về Memory Stages: dạng hỏi của thẻ do chính Memory Stages vẽ. Nó
không có trong trình sửa thẻ và previewer, nên template cần cách dự phòng ở đó.

**Ví dụ**

*wordweb* của AnkiVocabulary chọn từ đồng nghĩa để hỏi theo `reps`, nên lượt ôn sau hỏi từ khác.
