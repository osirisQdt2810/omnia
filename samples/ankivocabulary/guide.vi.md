# Học với AnkiVocabulary như thế nào

Mỗi từ bạn thêm vào sẽ thành **ba thẻ**. Mỗi thẻ luyện một kỹ năng riêng, và nên gặp chúng
theo thứ tự: trước hết hiểu từ, sau đó tự nói ra (viết ra) được từ, cuối cùng nối từ đó với
những từ khác.

> **Cần Memory Stages.** Mọi thứ bên dưới có thay đổi theo trí nhớ của bạn (khối được tô viền
> di chuyển, các dạng hỏi choice / cued / typed, wordweb tự mở khóa) đều cần tính năng
> **Memory Stages**: bật nó trong *Tools → Omnia* và đánh dấu **AnkiVocabulary** trong phần cài
> đặt của nó. Không có Memory Stages, word2mean dời khối trọng tâm theo interval của thẻ, các thẻ
> còn lại giữ dạng hỏi cố định, và thẻ wordweb đến như thẻ mới bình thường.

| Thẻ | Kỹ năng | Bạn… | Nên ôn với |
|---|---|---|---|
| **word2mean** | Tiếp nhận | nghe và đọc từ, rồi kiểm tra nghĩa của nó | Auto Flip (rảnh tay) |
| **mean2word** | Sản sinh (bài kiểm tra thật) | gõ từ dựa vào nghĩa của nó | Typing, Auto Flip semi-auto |
| **wordweb** | Liên kết | nhớ ra một từ đồng nghĩa, một từ trái nghĩa và một dạng trong word family | Auto Flip |

## Nên chấm điểm thế nào

Hãy thiết lập các tính năng chấm điểm của Omnia một lần cho note type này. Bản ngắn gọn nằm ở đây;
*Nên bật tính năng chấm điểm nào cho note type này* có chi tiết theo từng thẻ.

- **Typing Accuracy: bật.** Nó chấm mean2word theo phần từ bạn gõ đúng được bao nhiêu, và mean2word
  là thẻ thước đo cho cả từ. Không có nó, nút bạn bấm hoặc Good của Auto Flip chấm mean2word, dù bạn
  gõ gì.
- **Memory Stages: bật, và đánh dấu AnkiVocabulary trong phần cài đặt của nó.** Nó chọn dạng câu
  hỏi của từng thẻ, mở wordweb khi mean2word cho thấy từ đã vững, và chấm lượt chọn đáp án và lượt gõ
  từ của wordweb theo điểm của chúng. Để **khung hỏi đáp** của nó tắt với note type này (*Field đáp
  án* ở **(không chọn)**): các thẻ đã tự vẽ câu hỏi của mình.
- **Auto Flip: *Tự động* cho word2mean, *Bán tự động* cho mean2word và wordweb.** Chế độ là một cài
  đặt chung cho mọi deck: chuyển sang *Bán tự động* khi học mean2word và wordweb, hoặc giữ *Tự động*
  và đặt khoảng chờ dài hơn cho các deck đó (menu bánh răng của deck → **Omnia: Auto-Flip…**). Giữ
  khoảng chờ đáp án từ 1 giây trở lên.
- **Overdue Guard: bật.** Nó chỉ hạ mức chấm của thẻ trễ hạn khi không gì đo câu trả lời: word2mean,
  và các lượt cued hay bài kiểm tra chưa xong của wordweb.
- **Voice Answer: không dùng để chấm điểm.** Note của mẫu này không liệt kê cụm từ khóa nào, nên ở
  đây nó không chấm gì. Với mean2word nó có thể gõ lời bạn nói vào ô, và Typing Accuracy chấm phần
  đó.
- **Grading Status: hiện nhãn.** Mặc định nhãn nằm trong thanh dưới cùng của Anki, sau nút Edit. Nó
  cho biết tính năng nào sẽ chấm thẻ và, ở mặt sau, tính năng nào đã chấm.

### Ai quyết định điểm

Mức chấm bắt đầu là nút bạn bấm, hoặc Good của Auto Flip. Mức chấm có đo sẽ thay nó, kể cả Again và
Easy: mức chấm của Typing Accuracy ở mean2word, điểm bài kiểm tra ở wordweb. Overdue Guard đứng cuối
và chỉ hạ mức chấm không do đo đạc. Thứ tự đầy đủ ở *Ai quyết định, theo thứ tự*.

### Những bẫy cần tránh

- **mean2word mà không có Typing Accuracy.** Khi dùng Auto Flip, một từ sai khi đó vẫn được chấm
  Good, từ trông chắc hơn thực tế, và thẻ wordweb của nó có thể mở trước khi bạn thật sự biết từ.
- **wordweb ở chế độ *Tự động* với thời gian chờ mặt hỏi ngắn.** Thẻ lật trước khi bạn làm xong bài
  kiểm tra; bài kiểm tra chưa xong thì không báo điểm, và thẻ chỉ nhận Good bình thường.
- **Khoảng chờ đáp án bằng 0 ở mean2word.** Auto Flip chấm trước khi Typing Accuracy kịp đo câu trả
  lời, và thẻ chỉ nhận Good bình thường.

## Một note được tổ chức thế nào

**Một note là một từ.** Anki tạo ba thẻ từ note đó, mỗi card template một thẻ: word2mean,
mean2word và wordweb. Ba thẻ đọc chung các field, nên sửa một field một lần là cả ba thẻ đều được
sửa.

| Thẻ | Mặt trước dùng | Mặt sau dùng |
|---|---|---|
| **word2mean** | Word, kèm IPA, từ loại, âm thanh và hình của nó | toàn bộ từ: Definition, Example 1 và Example 2 kèm tiếng Việt, Meaning (vi), Word (pattern), Word (family), các từ đồng nghĩa và trái nghĩa, Note |
| **mean2word** | Meaning (vi), định nghĩa có chỗ trống thay cho từ (hoặc Example 1 có giấu từ, khi từ đã chắc), hình, và Word (quiz) cho các lựa chọn | cùng mặt sau đầy đủ như word2mean |
| **wordweb** | Word, các field relation, danh sách Synonyms và Antonyms, và Word (quiz) | mặt sau đầy đủ, với bảng từ đồng nghĩa ở trên cùng |

- **Quan hệ giữa các từ là field của chính note đó, không phải note riêng.** *Synonyms* và
  *Antonyms* chứa danh sách; *Relation (synonym)*, *Relation (antonym)* và *Relation (family)* chứa
  cặp từ đã lưu cho từ này, mỗi từ kèm nghĩa tiếng Việt và âm thanh. Các từ ≈ và ≠ bạn thấy được
  chọn từ danh sách và xoay vòng theo ngày (xem *Từ đồng nghĩa và trái nghĩa xoay vòng*).
- **Âm thanh nằm cạnh phần chữ mà nó đọc:** *Word (audio)*, *Definition (audio)*, *Example 1
  (audio)* và các field tương tự, do Smart Notes tạo. Từ đồng nghĩa và trái nghĩa xoay vòng dùng
  một file chung cho mỗi từ, được mọi note có từ đó dùng lại.

**Ví dụ: note của từ "resilient".**

- **word2mean** phát âm *resilient*; bạn nghĩ "kiên cường, mau hồi phục", và mặt sau hiện định
  nghĩa, rồi (khi bạn nhớ chắc dần) Example 1, rồi Example 2.
- **mean2word** hiện "kiên cường, mau hồi phục" và định nghĩa có chỗ trống thay cho từ; bạn gõ
  *resilient*.
- **wordweb** hỏi một từ đồng nghĩa (*tough*), một từ trái nghĩa (*fragile*) và một dạng trong
  word family dùng trong câu (*resilience*).

## Ba thẻ

### word2mean: hiểu từ

- Mặt trước phát âm từ. Tự nói thầm nghĩa của nó, rồi để thẻ lật.
- Mặt sau hiện mọi thông tin về từ. **Khối có viền vàng là trọng tâm của lần hiện này** và là
  khối được đọc to. Nó tiến dần lên khi bạn nhớ từ chắc hơn: đầu tiên là **Definition**, sau đó
  **Example 1** (câu dùng đúng mẫu câu của từ), rồi **Example 2** (một ngữ cảnh mới).
- Làm ra để ôn rảnh tay: khi bật Auto Flip, thẻ tự phát âm, tự lật và tự chấm điểm.
- Ngay dưới từ, **dòng ≈ / ≠** hiện một từ đồng nghĩa và một từ trái nghĩa kèm nghĩa tiếng Việt
  (xem *Từ đồng nghĩa và trái nghĩa xoay vòng* bên dưới). Nút **≈≠** đọc to cả hai từ này.

### mean2word: tự viết ra từ

Đây là thẻ nói thật về một từ, vì bạn không thể chỉ nhận ra mặt chữ mà qua được.

- Mặt trước hiện **nghĩa tiếng Việt** và **định nghĩa có chỗ trống thay cho từ**, và đọc to cả
  hai. Gõ từ vào.
- **Khi từ còn yếu** (mới học, hoặc sau một thời gian nghỉ) bạn được **bốn lựa chọn**; một cú
  bấm sẽ gõ đáp án và lật thẻ, nên điểm vẫn tính theo lựa chọn của bạn.
- **Khi đã nhớ chắc**, định nghĩa được thay bằng **Example 1 có giấu từ**: bạn phải tự đưa từ
  vào đúng mẫu câu mà bạn sẽ thật sự dùng.
- Mặt sau phát âm từ và mẫu câu của nó, và có cùng dòng ≈ / ≠ như word2mean.

### wordweb: nối từ

Khi bật Memory Stages, thẻ wordweb lúc đầu bị ẩn. Nó **tự mở khóa khi mean2word đã vững**:
stability trí nhớ ít nhất **21 ngày** và khả năng nhớ ra ngay lúc này ít nhất **0.85**. Mỗi
ngày mở khóa tối đa **10 từ mới**, từ nào chắc nhất mở trước, nên hàng thẻ mới của bạn không bao
giờ bị dồn ứ.

Một thẻ hỏi ba thứ:

- **≈** từ đồng nghĩa gần nhất,
- **≠** từ trái nghĩa rõ nhất,
- một **dạng trong word family**, dùng trong một câu.

Cách bạn trả lời đi theo trí nhớ của bạn: **choice** (bấm chọn đáp án đúng) → **cued** (chữ cái
đầu và gợi ý tiếng Việt; nhớ thầm) → **typed** (gõ từng từ vào ô riêng của nó).

- **Nhiều đáp án đúng.** Khi một chỗ trống có hơn một từ phù hợp, thẻ ghi *select all that fit*:
  hãy tích hết các từ đó, rồi bấm **✓ check**. Chỗ trống chỉ được tính đúng khi bạn tích đủ mọi
  từ đúng và không tích từ nào sai.
- **Khi bạn làm xong**, thẻ hiện số câu đúng, báo kết quả cho Omnia và tự lật (xem *Câu trả lời
  của bạn được chấm điểm thế nào*).
- **Mặt sau** đặt bảng từ đồng nghĩa ở góc trên bên trái, đối diện với các từ trái nghĩa, và ghi
  chú của bạn nằm dưới Example 1.

### Từ đồng nghĩa và trái nghĩa xoay vòng

Từ ≈ và ≠ không phải lúc nào cũng là hai từ cũ. Mỗi ngày chúng được chọn từ danh sách đồng nghĩa
và trái nghĩa của note theo một đường đi ngẫu nhiên có gối lên lần trước: **một từ của lần
trước**, tùy may rủi **thêm tối đa hai từ** bạn đã gặp trước đó, và **55 % khả năng có một từ
mới**, tổng cộng tối đa bốn từ. Từ càng gần nghĩa thì càng hay được chọn hơn một chút. Trên thẻ
wordweb đây chính là các từ được tính là đúng, nên một chỗ trống có thể có nhiều đáp án đúng.

Từ xoay vòng được phát từ một file âm thanh dùng chung, mỗi từ một file, do quy tắc Smart Notes
của field **Synonyms (audio)** tạo ra (công cụ *relation-audio-pack* của nó). Quy tắc này đọc
mọi từ đồng nghĩa và trái nghĩa của note đúng một lần, và dùng lại file mà một note khác đã tạo.
Khi quy tắc chưa chạy cho một note, từ xoay vòng sẽ không có tiếng; từ đồng nghĩa và trái nghĩa
lưu trong các field relation của chính note vẫn có âm thanh riêng của chúng.

## Omnia đo trí nhớ của bạn như thế nào

Khi bật Memory Stages, Omnia đọc hai con số mà bộ lập lịch FSRS của Anki lưu cho **từng thẻ**, và
dùng chúng để quyết định mỗi thẻ hỏi theo cách nào và hiện gì.

### S, stability (độ ổn định, tính bằng ngày)

Hiểu đơn giản: **còn bao nhiêu ngày nữa thì khả năng bạn nhớ ra từ giảm xuống 90%**.

- S **tăng** mỗi lần bạn nhớ đúng thẻ, và **giảm** khi bạn quên.
- FSRS giữ S riêng cho từng thẻ: thẻ word2mean và thẻ mean2word của cùng một từ có S riêng.
- S chỉ thay đổi khi bạn ôn. Thời gian nghỉ không làm S giảm.

### R, retrievability (khả năng nhớ lại, từ 0 đến 1)

**Khả năng bạn nhớ ra từ ngay lúc này.**

- Ngay sau khi ôn, R gần bằng 1.
- Sau đó R giảm dần theo từng ngày, theo **đường cong quên của chính bạn** (FSRS học hình dạng
  của nó từ các lần ôn của bạn). S càng cao thì R giảm càng chậm.
- Một đợt nghỉ dài **làm R giảm mà không đổi S**. Đó là cách Omnia nhận ra bạn đã nghỉ: một từ
  bạn từng nhớ chắc nhưng mấy tháng không gặp sẽ có S cao và R thấp, và các thẻ lùi về dạng hỏi
  dễ hơn cho đến khi bạn ôn lại.

### Thẻ nào là thước đo

**mean2word là thước đo cho cả từ.** Đây là thẻ bạn phải gõ, nên điểm của nó trung thực.
word2mean và wordweb thường được ôn bằng Auto Flip, tức là Good được bấm thay bạn; con số của
chúng chỉ cho biết thẻ đã hiện bao nhiêu lần, chứ không cho biết bạn có nhớ hay không, và sẽ
khiến từ trông chắc hơn thực tế.

- Thẻ **wordweb** của một từ có được mở hay không, và có bị tạm hoãn sau một đợt nghỉ hay không,
  là do **mean2word** quyết định. Trước khi mean2word được ôn lần đầu, word2mean tạm đứng thay.
- Dạng hỏi và khối trọng tâm (bên dưới) của **mỗi thẻ** đi theo S và R của **chính thẻ đó**.

### Yếu, trung bình, chắc: dạng câu hỏi

Dạng hỏi đi theo R của thẻ đang hiện trên màn hình:

| R lúc này | Trí nhớ | Dạng hỏi | Bạn làm gì |
|---|---|---|---|
| dưới 0.75 | yếu | **choice** | bấm chọn một trong bốn; biết ngay mình đúng hay sai |
| từ 0.75 đến 0.90 | trung bình | **cued** | có gợi ý, rồi nhớ thầm |
| từ 0.90 trở lên | chắc | **produce** | tự viết ra (gõ từ) |

Thẻ mới và thẻ đang trong giai đoạn học luôn là **choice**: chưa có gì để nhớ lại cả.

Trên từng thẻ, điều đó trông như sau:

- **mean2word:** choice hiện bốn từ, một cú bấm sẽ gõ đáp án và lật thẻ, nên điểm vẫn tính theo
  lựa chọn của bạn. Cued và produce đều yêu cầu bạn gõ từ; nghĩa tiếng Việt ở mặt trước chính là
  gợi ý.
- **wordweb:** choice hiện các lựa chọn cho mỗi quan hệ (tích mọi từ phù hợp khi có nhiều từ
  đúng); cued hiện chữ cái đầu và gợi ý tiếng Việt, bạn nhớ thầm; produce yêu cầu bạn gõ từng từ.

### Giai đoạn: khối viền vàng hiện gì

Giai đoạn đạt được nhờ **cả** S **và** R:

| Giai đoạn | Cần | Trọng tâm của word2mean | Mặt trước của mean2word |
|---|---|---|---|
| **meaning** | (bắt đầu) | định nghĩa | định nghĩa, từ bị để trống |
| **usage** | S từ 4 ngày trở lên **và** R từ 0.80 trở lên | Example 1, câu dùng mẫu câu của từ | định nghĩa, từ bị để trống |
| **transfer** | S từ 21 ngày trở lên **và** R từ 0.85 trở lên | Example 2, một ngữ cảnh mới | Example 1 có giấu từ |

- **Không nhảy qua nhảy lại.** R giảm một chút mỗi ngày và bật lên lại sau mỗi lần ôn, nên một
  thẻ nằm ngay ngưỡng sẽ đổi qua đổi lại liên tục. Để **lên** một giai đoạn, R phải vượt ngưỡng
  thêm **0.03**; để **xuống**, R phải thấp hơn ngưỡng 0.03.
- **Thẻ bạn trả lời Again hôm nay được tính là meaning** cho đến ngày mai (hoặc đến khi bạn nhớ
  đúng nó trong một lần ôn), bất kể con số của nó là bao nhiêu.

### Khi nào wordweb mở

- Thẻ wordweb của một từ **mở khóa** khi thẻ mean2word của từ đó có **S từ 21 ngày trở lên và R
  từ 0.85 trở lên**.
- Mỗi ngày mở khóa tối đa **10 từ mới**, từ nào chắc nhất mở trước, nên hàng thẻ mới không bị
  dồn ứ.
- Sau khi đã mở, nó bị **tạm hoãn trong ngày** khi R của mean2word **xuống dưới 0.80** (thường
  là sau một đợt nghỉ) hoặc bạn vừa trả lời sai mean2word. Ngày mai nó quay lại; không có lịch
  ôn nào bị thay đổi.

### Ví dụ cụ thể: một từ, ba thời điểm

Lấy một từ có thẻ mean2word với **S = 30 ngày**:

| Thời điểm | R | Trí nhớ | Dạng hỏi | Giai đoạn | wordweb |
|---|---|---|---|---|---|
| vừa ôn hôm qua | khoảng 0.99 | chắc | produce: gõ từ | transfer | mở |
| nghỉ 2 tháng | khoảng 0.85 | trung bình | cued | ngay ngưỡng transfer: giữ transfer nếu lần trước đang ở transfer, nếu không thì usage | vẫn mở |
| nghỉ 6 tháng | khoảng 0.74 | yếu | choice | meaning | tạm hoãn trong ngày |

Cả ba dòng đều có S = 30 ngày: đợt nghỉ chỉ làm thay đổi R. Ôn lại từ đó thì R bật lên gần 1,
và S tăng.

Các giá trị R này giả định đường cong quên của bạn khá thoải (hệ số decay của FSRS khoảng
0.15). Với đường cong dốc hơn (decay 0.5, mặc định của FSRS phiên bản cũ, cũng là giá trị Omnia
dùng cho thẻ không có decay) R giảm nhanh hơn: khoảng 0.82 sau hai tháng và 0.64 sau sáu
tháng.

**Nghỉ lâu cũng không sao**: khi R giảm, các thẻ tự lùi về dạng hỏi và giai đoạn dễ hơn, rồi
leo lên lại khi bạn ôn.

### Mọi con số đều chỉnh được

Tất cả các con số ở trên là mặc định của Memory Stages: chỉ là **giá trị khởi đầu**, không phải
luật cứng. Chỉnh chúng trong phần cài đặt của Omnia (*Tools → Omnia*) → **Memory Stages** →
**Thiết lập…**, nơi cũng chứa vai trò của từng thẻ cho mỗi note type (với AnkiVocabulary:
word2mean và mean2word là thẻ core, mean2word là thước đo, wordweb là thẻ relation).

Hãy học với mặc định vài tuần, rồi mới tinh chỉnh. Ví dụ, nếu thẻ transfer thấy quá khó, hãy
tăng stability cho transfer (chẳng hạn từ 21 lên 30 ngày) để từ ở lâu hơn trong giai đoạn
usage; nếu những từ bạn đã thuộc vẫn cứ bị hỏi dạng chọn đáp án, hãy hạ ngưỡng cued xuống.

## Câu trả lời của bạn được chấm điểm thế nào

### Tóm tắt

- **word2mean**: nút bạn bấm, hoặc Good của Auto Flip.
- **mean2word**: Typing Accuracy, khi nó bật; nếu không thì nút bạn bấm.
- **wordweb**: điểm bài kiểm tra, khi bạn làm xong lượt chọn đáp án hoặc lượt gõ từ; nếu không thì
  nút bạn bấm.
- **Mức chấm có đo** (từ phần bạn gõ hoặc từ bài kiểm tra) thay cho bất kỳ nút nào đã được bấm.
- **Overdue Guard** hạ mức chấm của thẻ trễ hạn, nhưng chỉ khi không có gì đo câu trả lời.

### Ai quyết định, theo thứ tự

Một vài tính năng của Omnia có thể quyết định mức chấm (Again, Hard, Good hoặc Easy). Chúng chạy theo
một thứ tự cố định, và **tính năng sau thay mức chấm của tính năng trước**, trừ một ngoại lệ: Overdue
Guard chỉ hạ mức chấm không do đo đạc.

| Bước | Ai | Trên AnkiVocabulary | Làm gì |
|---|---|---|---|
| 0 | **Nút bạn bấm**, hoặc **Auto Flip** | mọi thẻ | mức chấm ban đầu: nút bạn bấm, hoặc Good khi Auto Flip đếm ngược xong ở mặt đáp án |
| 1 | **Typing Accuracy** | mean2word, thẻ có ô gõ của Anki | thay bằng mức chấm tính theo phần từ bạn gõ đúng được bao nhiêu |
| 2 | **Voice Answer** | không thẻ nào: trên mean2word nó gõ lời bạn nói vào ô, và Typing Accuracy chấm phần đó | với note type khác, thay bằng mức chấm từ các cụm từ khóa bạn đã nói, khi bật chấm theo độ bao phủ |
| 3 | **Memory Stages** | lượt chọn đáp án và lượt gõ từ của wordweb | thay bằng điểm bài kiểm tra |
| 4 | **Overdue Guard** | mọi thẻ trễ hạn mà không có gì đo mức chấm | hạ Hard, Good hoặc Easy xuống Hard, hoặc xuống Again; không bao giờ nâng mức chấm |

- **Mức chấm có đo** (bước 1 đến 3) thay cho bất kỳ nút nào được bấm: nút của chính bạn, kể cả
  Again, hay Good của Auto Flip. Nếu hai tính năng cùng đo một câu trả lời thì tính năng sau thắng;
  không thẻ nào của AnkiVocabulary bị đo hai lần.
- **Ví dụ:** trên bài kiểm tra của wordweb bạn bấm Easy, nhưng bài kiểm tra được 1 trên 2: **Hard**
  được ghi lại. Overdue Guard không đụng vào, kể cả khi thẻ trễ hạn.
- **Display Interval** chỉ hiện interval mà mức chấm sắp tới sẽ cho; nó không bao giờ đổi mức chấm.

**Grading Status** hiện quyết định này ngay trong thanh dưới cùng của Anki, sau nút Edit: ở mặt câu
hỏi, những tính năng sẽ tác động; ở mặt đáp án, mức chấm thẻ sắp nhận và ai quyết định, như *→ Good
do Typing Accuracy*, *→ Hard do Overdue Guard* hoặc *→ nút bạn nhấn được giữ nguyên*.

### word2mean

**Điều gì quyết định mức chấm:** nút bạn bấm, hoặc Good của Auto Flip. Không có gì đo thẻ này, nên
Overdue Guard có thể hạ mức chấm khi thẻ trễ hạn.

**Ví dụ:** bạn ôn rảnh tay và để thẻ tự lật, tự chấm: lần nào cũng là Good. Bạn không nhớ nghĩa và
bấm Again trước khi vòng tròn chạy hết: Again.

**Trường hợp đặc biệt:**

- **Sau một đợt nghỉ,** Good của Auto Flip trên thẻ word2mean trễ hạn thường bị ghi thành Again: thẻ
  có interval dài là thẻ quá hạn, và ngay cả Hard cũng xếp lịch xa hơn 7 ngày (xem *Overdue Guard*
  bên dưới).
- **Muốn tự chấm,** nhấn Enter một lần khi vòng tròn đang đếm, rồi bấm nút của bạn.

### mean2word

**Điều gì quyết định mức chấm:** khi Typing Accuracy bật, là phần từ bạn gõ đúng được bao nhiêu
(xem các dải mặc định ở *Typing Accuracy* bên dưới). Lượt chọn đáp án gõ từ bạn bấm vào ô gõ của
Anki rồi lật thẻ, nên Typing Accuracy chấm cú bấm y như khi bạn gõ. Khi Typing Accuracy tắt, nút bạn
bấm hoặc Good của Auto Flip quyết định, dù bạn gõ hay chọn gì.

**Ví dụ** (Typing Accuracy bật, theo mặc định):

| Bạn gõ hoặc chọn | Số chữ cái đúng | Mức chấm |
|---|---|---|
| *resilient* | đủ 9 | Good |
| *resilent* | 8 trên 9 (89 %) | Good |
| *resil* | 5 trên 9 (56 %) | Hard |
| không gõ gì | không có | Hard |
| một từ sai ở lượt chọn đáp án | thường dưới 70 % | thường là Hard |

**Trường hợp đặc biệt:**

- **Một từ sai nhưng viết gần giống từ đúng** vẫn có thể đạt mốc đạt.
- **Nút bạn bấm không đổi được mức chấm đã đo:** bấm Easy sau một câu trả lời đúng hoàn toàn vẫn được
  ghi là Good. Muốn tự chấm thẻ gõ từ, hãy đặt dải tương ứng của Typing Accuracy thành No.
- **Typing Accuracy tắt:** với Auto Flip, mọi câu trả lời mean2word đều là Good, kể cả khi sai từ, và
  Overdue Guard có thể hạ nó.
- **Thời gian chờ mặt đáp bằng 0:** Auto Flip chấm trước khi Typing Accuracy kịp đo câu trả lời, nên
  thẻ chỉ nhận một nút Good bình thường. Hãy để thời gian chờ mặt đáp từ 1 giây trở lên.
- **Thẻ trễ hạn mà bạn trả lời đúng** được ghi là đúng: Overdue Guard không bao giờ đụng vào mức chấm
  từ việc gõ.

### wordweb

**Điều gì quyết định mức chấm:** khi bạn làm xong lượt **chọn đáp án** hoặc lượt **gõ từ**, là điểm
bài kiểm tra của Memory Stages: đúng hết là Good, hoặc Hard nếu mất hơn 60 giây; đúng một phần là
Hard; sai hết là Again. Lượt **cued**, hoặc thẻ bị lật khi chưa làm xong bài, được chấm theo nút bạn
bấm hoặc Good của Auto Flip, và Overdue Guard có thể hạ nó.

**Ví dụ** (note của *resilient*, ba chỗ trống: ≈, ≠ và dạng trong word family):

| Chuyện gì xảy ra | Điểm | Mức chấm |
|---|---|---|
| Chỗ trống ≈ có hai từ đúng, *tough* và *hardy*; bạn tích *tough* và *fragile*. ≠ và dạng word family đúng. | 2 trên 3 | Hard |
| Không đúng chỗ nào | 0 trên 3 | Again |
| Đúng cả ba, trong 70 giây | 3 trên 3, chậm | Hard |
| Đúng cả ba, trong 25 giây | 3 trên 3 | Good |

Ở dòng đầu, chỗ trống ≈ bị tính là sai: một chỗ trống có nhiều từ đúng chỉ được tính đúng khi bạn
tích đủ mọi từ đúng và không tích từ nào khác.

**Trường hợp đặc biệt:**

- **Bài kiểm tra tự lật thẻ.** Sau câu trả lời cuối, nó báo điểm rồi lật: khoảng 1 giây nếu đúng hết,
  2 giây nếu không. Từ đó điểm này quyết định mức chấm, dù nút nào được bấm tiếp theo.
- **Auto Flip lật thẻ trước khi bạn làm xong.** Ở chế độ auto, mặt hỏi tự lật khi hết thời gian chờ
  (tính sau khi phát xong âm thanh). Bài làm dở không báo gì cả, và thẻ được chấm như lượt cued.
- **Trả lời chậm.** 60 giây được tính từ lúc thẻ hiện ra, kể cả thời gian phát âm thanh. Chỉnh nó ở
  Memory Stages → **Trả lời chậm khi quá**; giá trị bạn đã lưu trước đó được giữ nguyên.
- **Lượt gõ từ** tự kiểm tra từng ô, đúng từng từ (chữ hoa và khoảng trắng thừa không tính); nó không
  dùng ô gõ của Anki, nên Typing Accuracy không bao giờ thấy nó.
- **Điểm đến trễ cho thẻ khác bị từ chối.** Bài kiểm tra ghi rõ nó thuộc thẻ nào; điểm đến sau khi bạn
  đã sang thẻ khác không được tính cho thẻ kế tiếp, và điểm chưa dùng sẽ bị bỏ khi thẻ kế tiếp hiện ra.
- **Card Layout và Previewer** chạy cùng bài kiểm tra, nhưng điểm gửi từ đó bị bỏ qua: chỉ thẻ đang
  hiện trong màn hình ôn mới được chấm.

### Overdue Guard

Nó hạ mức chấm của thẻ bạn trả lời quá trễ, vì để lâu nghĩa là trí nhớ có thể đã phai. Theo mặc định:

- Một thẻ là **quá hạn** khi nó trễ ít nhất **2 ngày** **và** độ trễ bằng ít nhất **0.8** lần
  interval của nó.
- Khi đó Hard, Good hay Easy của nó thành **Hard**, hoặc **Again** nếu ngay cả Hard cũng xếp lịch xa
  hơn **7 ngày**. Again do bạn tự bấm thì vẫn là Again.
- Nó không bao giờ đụng vào mức chấm có đo: mức chấm từ việc gõ hay điểm bài kiểm tra được giữ
  nguyên.

| Interval | Số ngày trễ | Độ trễ ÷ interval | Good thành |
|---|---|---|---|
| 10 ngày | 7 | 0.7 | Good: chưa quá hạn |
| 2 ngày | 2 | 1.0 | Hard: Hard xếp lịch thẻ vài ngày sau |
| 30 ngày | 30 | 1.0 | Again: Hard vẫn chờ tới vài tuần |

Các con số (*Trễ ít nhất*, *Và trễ ít nhất*, *Again khi Hard vẫn chờ quá*) đổi được trên trang
của Overdue Guard trong cài đặt của Omnia.

### Typing Accuracy

Nó chấm thẻ có ô gõ của Anki theo phần từ bạn gõ đúng được bao nhiêu: số chữ cái đúng chia cho tổng
số chữ cái (đúng, sai và thiếu). Theo mặc định:

- Đúng **từ 70 %** số chữ cái trở lên (mốc đạt, 0.70): **Good**.
- **Ít hơn, hoặc không gõ gì:** **Hard**.
- Không có dải Again và không có dải Easy. Mở một dải trong phần cài đặt của nó thì các mức chấm đó
  cũng xuất hiện; đặt một dải thành No thì nút bạn tự bấm được giữ cho dải đó.

**Ví dụ:** gõ *resilent* cho *resilient* là đúng 8 trên 9 chữ cái, 89 %: Good. *resil* là 5 trên 9,
56 %: Hard.

Các con số (mốc đạt và các dải) đổi được trong **Thiết lập…** của Typing Accuracy.

### Các trường hợp đặc biệt

- **Enter dừng đếm ngược của Auto Flip, không dừng được mức chấm có đo.** Lần nhấn Enter đầu tiên khi
  vòng tròn đang đếm sẽ hủy nó; sau đó bạn bấm một nút, hoặc nhấn Enter lần nữa để chọn Good. Nếu thẻ
  đã được đo, mức chấm có đo vẫn thay cho nút bạn bấm.
- **Phím số ở mặt hỏi** (1 đến 4 trước khi thẻ lật) không chấm gì cả, và giữ nguyên điểm đã báo cho
  lần trả lời thật.
- **Undo** đưa thẻ về như trước khi bạn trả lời; lần trả lời tiếp theo được đo lại từ đầu (bạn làm
  lại bài kiểm tra hoặc gõ lại từ). Memory Stages vẫn tính lần Again bạn đã undo là một lần quên cho
  đến hết ngày, nên thẻ vẫn được hỏi bằng lượt chọn đáp án.
- **Thẻ bạn trả lời Again trước đó trong ngày** được hỏi bằng lượt chọn đáp án cho đến ngày mai, hoặc
  đến khi bạn nhớ đúng nó trong một lần ôn. Overdue Guard để yên nó, vì nó vừa được ôn.
- **Memory Stages tắt.** wordweb chỉ còn lượt cued và mean2word luôn yêu cầu bạn gõ từ; không bài
  kiểm tra nào báo điểm.

### Nên làm gì

- **Bật Typing Accuracy cho mean2word.** mean2word là thẻ thước đo: wordweb có mở hay không và cả
  từ được đánh giá ra sao đều dựa vào mức chấm của nó. Không có Typing Accuracy, một câu trả lời
  sai vẫn được ghi là Good, và từ trông chắc hơn thực tế.
- **Cho bài kiểm tra của wordweb đủ thời gian.** Dùng chế độ semi-auto của Auto Flip, hoặc thời
  gian chờ mặt hỏi dài hơn, cho deck wordweb, để lượt chọn đáp án hay lượt gõ từ xong trước khi
  thẻ lật.

## Nên bật tính năng chấm điểm nào cho note type này

Từng tính năng chấm điểm của Omnia, theo từng thẻ. **Dùng**: bật nó cho thẻ này. **Tránh**: để tắt
ở đây, vì nó sẽ không quyết định được gì có ích. Dấu gạch nghĩa là tính năng không bao giờ tác động
lên thẻ đó.

| Tính năng | word2mean | mean2word | wordweb |
|---|---|---|---|
| **Typing Accuracy** | – không có ô gõ | **Dùng**: thẻ thước đo | – lượt gõ từ có ô riêng |
| **Memory Stages** | **Dùng** | **Dùng** | **Dùng**: bài kiểm tra chấm nó |
| **Auto Flip** | **Dùng**, chế độ *Tự động* | **Dùng**, *Bán tự động* | **Dùng**, *Bán tự động* (tránh *Tự động* với thời gian chờ mặt hỏi ngắn) |
| **Overdue Guard** | **Dùng** | – mức chấm gõ không bao giờ bị đụng tới | **Dùng**: chỉ lượt cued và bài kiểm tra chưa xong |
| **Voice Answer** | **Tránh** khi chấm điểm | chỉ để nói từ vào ô gõ | **Tránh** khi chấm điểm |

**Typing Accuracy**

- **Dùng cho mean2word.** Đó là thẻ thước đo: wordweb có mở hay không và cả từ được đánh giá ra sao
  đều dựa vào mức chấm của nó. Không có Typing Accuracy, một câu trả lời sai vẫn được ghi là Good, và
  từ trông chắc hơn thực tế.
- Với mặc định, đúng từ 70 % số chữ cái trở lên (mốc đạt, 0.70) là **Good**; ít hơn, hoặc không gõ
  gì, là **Hard**.
- Lượt chọn đáp án gõ từ bạn nhấn vào ô gõ của Anki, nên cú nhấn được chấm y như khi gõ: một từ sai
  thường dưới 70 % và là Hard.
- Nó không bao giờ thấy word2mean (không có ô gõ) hay lượt gõ từ của wordweb (các ô đó không phải ô
  của Anki).

**Memory Stages**

- **Dùng cho cả ba thẻ.** Nó chọn dạng câu hỏi của từng thẻ (chọn đáp án, cued, gõ), mở wordweb khi
  mean2word cho thấy từ đã vững, và chấm lượt chọn đáp án và lượt gõ từ của wordweb theo điểm của
  chúng.
- Để **khung hỏi đáp** của nó tắt với note type này (field đáp án ở (không chọn)): template đã tự vẽ
  các lựa chọn, và một câu hỏi thứ hai sẽ hỏi hai lần.
- Không có nó, wordweb chỉ hiện lượt cued, mean2word luôn bắt bạn gõ, và không bài kiểm tra nào báo
  điểm.

**Auto Flip** (*Chế độ* là một cài đặt chung cho mọi deck)

- **word2mean: Tự động.** Rảnh tay, khoảng 3 giây mỗi mặt, bật **Chờ audio của thẻ**.
- **mean2word: Bán tự động.** Bạn tự lật thẻ khi đã gõ xong; sau đó khoảng chờ đáp án chạy, và mức
  chấm của Typing Accuracy thay cho Good của Auto Flip. Giữ khoảng chờ đáp án từ 1 giây trở lên: ở
  0, Auto Flip chấm trước khi Typing Accuracy kịp đo câu trả lời, và thẻ chỉ nhận Good bình thường.
- **wordweb: Bán tự động, hoặc thời gian chờ mặt hỏi dài hơn.** Ở chế độ *Tự động* với thời gian chờ
  mặt hỏi 3 giây, thẻ lật trước khi lượt chọn đáp án hay lượt gõ từ xong; bài kiểm tra chưa xong thì
  không báo điểm, và thẻ chỉ nhận Good bình thường của Auto Flip (Overdue Guard có thể hạ nó). Nhấn
  Enter một lần cũng dừng đếm ngược.
- Vì chế độ là chung, hãy chuyển sang *Bán tự động* khi học mean2word và wordweb, hoặc giữ *Tự động*
  và đặt khoảng chờ dài hơn cho các deck đó (menu bánh răng của deck → **Omnia: Auto-Flip…**).

**Overdue Guard**

- **Dùng nó.** Nó chỉ hạ mức chấm của thẻ trễ hạn khi không gì đo câu trả lời: word2mean, và các lượt
  cued hay bài kiểm tra chưa xong của wordweb.
- Mức chấm gõ của mean2word và điểm bài kiểm tra của wordweb không bao giờ bị đụng tới, dù thẻ trễ bao
  lâu.
- Sau một kỳ nghỉ, Good của Auto Flip trên một thẻ word2mean trễ hạn thường được ghi là Again. Với
  FSRS, hãy cân nhắc tắt **Again khi Hard vẫn chờ quá** (*Không bao giờ*).

**Voice Answer**

- **Tránh dùng nó để chấm điểm ở đây.** Note AnkiVocabulary không liệt kê cụm từ khóa nào, nên chấm
  theo độ bao phủ không bao giờ áp dụng, và nó không bao giờ chấm thẻ có ô gõ.
- Với mean2word nó vẫn là một cách để trả lời: nó gõ lời bạn nói vào ô, và Typing Accuracy chấm phần
  đó.
- Muốn luyện nói, hãy dùng mẫu **Interview Speaking** (xem *Speaking (luyện nói)* bên dưới).

## Lịch học mỗi ngày

1. **Từ mới: word2mean trước.** Ôn rảnh tay với Auto Flip. Nghe, đọc khối có viền, để nó tự
   chuyển tiếp.
2. **Cùng ngày hoặc hôm sau: mean2word.** Gõ từ. Auto Flip ở chế độ **semi-auto** để bạn tự
   lật thẻ, rồi nó chấm điểm giúp bạn.
3. **Sau đó: wordweb.** Không cần sắp lịch gì. Khi bật Memory Stages, nó tự mở khi mean2word cho
   thấy bạn đã nhớ chắc từ đó.
4. Ôn thẻ đến hạn trước khi học thẻ mới. Khi thẻ ôn dồn nhiều, hãy giảm số thẻ mới mỗi ngày thay
   vì bỏ ngày.

### Các nút ở mặt sau

- **Audio, Pattern, Definition, E.g1, E.g2**: phát lại đoạn âm thanh tương ứng.
- **VI**: nút bật/tắt. Khi bật, mặt sau đọc thêm nghĩa tiếng Việt sau các đoạn âm thanh của nó.
  Được nhớ cho đến khi đóng Anki.
- **Pattern**: nút bật/tắt tương tự, cho mẫu câu của từ; bật lên sẽ phát nó một lần.
- **≈≠** (word2mean): cũng là nút bật/tắt; khi bật, mặt sau đọc thêm từ đồng nghĩa ≈ và từ trái
  nghĩa ≠ trước nghĩa tiếng Việt.
- **📝 Note**: ghi chú riêng của bạn về từ. Khi trống, nó thu lại thành một nút; muốn sửa trong
  lúc ôn thì cần add-on "Edit Field During Review".

## Tùy chọn deck nên dùng

- **FSRS: bật.** Các dạng hỏi ở trên dựa vào stability và khả năng nhớ lại của FSRS.
- **Desired retention: khoảng 0.90.**
- **New cards per day: 10 đến 20.** Mỗi từ mới thành ba thẻ trong vài tuần sau đó.
- **Auto Flip** (Tools → Omnia → Auto Flip): bật cho các deck chứa **word2mean** và
  **wordweb**, với thời gian chờ mặt hỏi và mặt đáp khoảng 3 giây và bật "wait for audio".
  Với **mean2word** hãy dùng **semi-auto**, kèm **Typing Accuracy** để mức độ gõ đúng trở thành
  điểm. Với **wordweb**, 3 giây ở mặt hỏi là quá ngắn cho lượt chọn đáp án hay lượt gõ từ: hãy
  dùng semi-auto ở đó luôn, hoặc nhấn Enter một lần để dừng đếm ngược.

Đặt mỗi loại thẻ vào một subdeck riêng, đặt tên theo loại thẻ, sẽ giúp chỉnh các cài đặt
theo từng deck này dễ hơn: ví dụ *English::word2mean*, *English::mean2word* và *English::wordweb*.

## Thêm từ mới

1. Lưu một từ bằng Omnia web clipper hoặc desktop clipper, hoặc thêm một note chỉ điền field
   **Word**.
2. Smart Notes tạo phần còn lại. Hãy kiểm tra **mẫu câu (usage pattern) trước tiên**: Example 1
   được viết theo mẫu câu đó, và hình minh họa được vẽ từ Example 1, nên mẫu câu tốt thì mọi thứ
   phía sau đều tốt hơn.
3. Sửa chỗ nào đọc thấy sai, rồi tạo lại các field phụ thuộc vào nó.

## Speaking (luyện nói)

Phần luyện nói cho phỏng vấn (trả lời to các câu hỏi phỏng vấn thường gặp, rồi so với câu trả
lời mẫu) là một sample riêng: chọn **Interview Speaking** trong danh sách này để cài nó và đọc
hướng dẫn học của nó. Nó cũng chạy trên Memory Stages: câu trả lời bạn còn nhớ kém là một câu chọn đáp án, câu nhớ
khá hơn được nói dựa vào gợi ý với các cụm từ chính bị che, và câu đã vững thì nói trọn.
