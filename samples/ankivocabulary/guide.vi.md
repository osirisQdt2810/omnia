# Học với AnkiVocabulary như thế nào

Mỗi từ bạn thêm vào sẽ thành **ba thẻ**. Mỗi thẻ luyện một kỹ năng riêng, và nên gặp chúng
theo thứ tự: trước hết hiểu từ, sau đó tự nói ra (viết ra) được từ, cuối cùng nối từ đó với
những từ khác.

> **Cần Word Mastery.** Mọi thứ bên dưới có thay đổi theo trí nhớ của bạn (khối được tô viền
> di chuyển, các dạng hỏi choice / cued / typed, wordweb tự mở khóa) đều cần tính năng
> **Word Mastery**: bật nó trong *Tools → Omnia* và đánh dấu **AnkiVocabulary** trong phần cài
> đặt của nó. Không có Word Mastery, word2mean dời khối trọng tâm theo interval của thẻ, các thẻ
> còn lại giữ dạng hỏi cố định, và thẻ wordweb đến như thẻ mới bình thường.

| Thẻ | Kỹ năng | Bạn… | Nên ôn với |
|---|---|---|---|
| **word2mean** | Tiếp nhận | nghe và đọc từ, rồi kiểm tra nghĩa của nó | Auto Flip (rảnh tay) |
| **mean2word** | Sản sinh (bài kiểm tra thật) | gõ từ dựa vào nghĩa của nó | Typing, Auto Flip semi-auto |
| **wordweb** | Liên kết | nhớ ra một từ đồng nghĩa, một từ trái nghĩa và một dạng trong word family | Auto Flip |

## Ba thẻ

### word2mean: hiểu từ

- Mặt trước phát âm từ. Tự nói thầm nghĩa của nó, rồi để thẻ lật.
- Mặt sau hiện mọi thông tin về từ. **Khối có viền vàng là trọng tâm của lần hiện này** và là
  khối được đọc to. Nó tiến dần lên khi bạn nhớ từ chắc hơn: đầu tiên là **Definition**, sau đó
  **Example 1** (câu dùng đúng mẫu câu của từ), rồi **Example 2** (một ngữ cảnh mới).
- Làm ra để ôn rảnh tay: khi bật Auto Flip, thẻ tự phát âm, tự lật và tự chấm điểm.

### mean2word: tự viết ra từ

Đây là thẻ nói thật về một từ, vì bạn không thể chỉ nhận ra mặt chữ mà qua được.

- Mặt trước hiện **nghĩa tiếng Việt** và **định nghĩa có chỗ trống thay cho từ**, và đọc to cả
  hai. Gõ từ vào.
- **Khi từ còn yếu** (mới học, hoặc sau một thời gian nghỉ) bạn được **bốn lựa chọn**; một cú
  bấm sẽ gõ đáp án và lật thẻ, nên điểm vẫn tính theo lựa chọn của bạn.
- **Khi đã nhớ chắc**, định nghĩa được thay bằng **Example 1 có giấu từ**: bạn phải tự đưa từ
  vào đúng mẫu câu mà bạn sẽ thật sự dùng.
- Mặt sau phát âm từ và mẫu câu của nó.

### wordweb: nối từ

Khi bật Word Mastery, thẻ wordweb lúc đầu bị ẩn. Nó **tự mở khóa khi mean2word đã vững**:
độ ổn định trí nhớ ít nhất **21 ngày** và khả năng nhớ ra ngay lúc này ít nhất **0.85**. Mỗi
ngày mở khóa tối đa **10 từ mới**, từ nào chắc nhất mở trước, nên hàng thẻ mới của bạn không bao
giờ bị dồn ứ.

Một thẻ hỏi ba thứ:

- **≈** từ đồng nghĩa gần nhất,
- **≠** từ trái nghĩa rõ nhất,
- một **dạng trong word family**, dùng trong một câu.

Cách bạn trả lời đi theo trí nhớ của bạn: **choice** (bấm chọn một trong bốn) → **cued** (chữ
cái đầu và gợi ý tiếng Việt; nhớ thầm) → **typed** (gõ từng từ).

## Omnia đo trí nhớ của bạn như thế nào

Khi bật Word Mastery, Omnia đọc hai con số mà bộ lập lịch FSRS của Anki lưu cho **từng thẻ**, và
dùng chúng để quyết định mỗi thẻ hỏi theo cách nào và hiện gì.

### S, độ ổn định (tính bằng ngày)

Hiểu đơn giản: **còn bao nhiêu ngày nữa thì khả năng bạn nhớ ra từ giảm xuống 90%**.

- S **tăng** mỗi lần bạn nhớ đúng thẻ, và **giảm** khi bạn quên.
- FSRS giữ S riêng cho từng thẻ: thẻ word2mean và thẻ mean2word của cùng một từ có S riêng.
- S chỉ thay đổi khi bạn ôn. Thời gian nghỉ không làm S giảm.

### R, khả năng nhớ lại (từ 0 đến 1)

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
- **wordweb:** choice hiện bốn lựa chọn cho mỗi quan hệ; cued hiện chữ cái đầu và gợi ý tiếng
  Việt, bạn nhớ thầm; produce yêu cầu bạn gõ từng từ.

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

Tất cả các con số ở trên là mặc định của Word Mastery: chỉ là **giá trị khởi đầu**, không phải
luật cứng. Chỉnh chúng trong phần cài đặt của Omnia (*Tools → Omnia*) → **Word Mastery** →
**Configure…**, nơi cũng chứa vai trò của từng thẻ cho mỗi note type (với AnkiVocabulary:
word2mean và mean2word là thẻ core, mean2word là thước đo, wordweb là thẻ relation).

Hãy học với mặc định vài tuần, rồi mới tinh chỉnh. Ví dụ, nếu thẻ transfer thấy quá khó, hãy
tăng độ ổn định cho transfer (chẳng hạn từ 21 lên 30 ngày) để từ ở lâu hơn trong giai đoạn
usage; nếu những từ bạn đã thuộc vẫn cứ bị hỏi dạng chọn đáp án, hãy hạ ngưỡng cued xuống.

## Lịch học mỗi ngày

1. **Từ mới: word2mean trước.** Ôn rảnh tay với Auto Flip. Nghe, đọc khối có viền, để nó tự
   chuyển tiếp.
2. **Cùng ngày hoặc hôm sau: mean2word.** Gõ từ. Auto Flip ở chế độ **semi-auto** để bạn tự
   lật thẻ, rồi nó chấm điểm giúp bạn.
3. **Sau đó: wordweb.** Không cần sắp lịch gì. Khi bật Word Mastery, nó tự mở khi mean2word cho
   thấy bạn đã nhớ chắc từ đó.
4. Ôn thẻ đến hạn trước khi học thẻ mới. Khi thẻ ôn dồn nhiều, hãy giảm số thẻ mới mỗi ngày thay
   vì bỏ ngày.

### Các nút ở mặt sau

- **Audio, Pattern, Definition, E.g1, E.g2**: phát lại đoạn âm thanh tương ứng.
- **VI**: nút bật/tắt. Khi bật, mặt sau đọc thêm nghĩa tiếng Việt sau các đoạn âm thanh của nó.
  Được nhớ cho đến khi đóng Anki.
- **Pattern**: nút bật/tắt tương tự, cho mẫu câu của từ; bật lên sẽ phát nó một lần.
- **📝 Note**: ghi chú riêng của bạn về từ. Khi trống, nó thu lại thành một nút; muốn sửa trong
  lúc ôn thì cần add-on "Edit Field During Review".

## Tùy chọn bộ thẻ nên dùng

- **FSRS: bật.** Các dạng hỏi ở trên dựa vào độ ổn định và khả năng nhớ lại của FSRS.
- **Desired retention: khoảng 0.90.**
- **New cards per day: 10 đến 20.** Mỗi từ mới thành ba thẻ trong vài tuần sau đó.
- **Auto Flip** (Tools → Omnia → Auto Flip): bật cho các bộ thẻ chứa **word2mean** và
  **wordweb**, với thời gian chờ mặt hỏi và mặt đáp khoảng 3 giây và bật "wait for audio".
  Với **mean2word** hãy dùng **semi-auto**, kèm **Typing Accuracy** để mức độ gõ đúng trở thành
  điểm.

Đặt mỗi loại thẻ vào một bộ thẻ con riêng, đặt tên theo loại thẻ, sẽ giúp chỉnh các cài đặt
theo bộ thẻ này dễ hơn: ví dụ *English::word2mean*, *English::mean2word* và *English::wordweb*.

## Thêm từ mới

1. Lưu một từ bằng Omnia web clipper hoặc desktop clipper, hoặc thêm một note chỉ điền trường
   **Word**.
2. Smart Notes tạo phần còn lại. Hãy kiểm tra **mẫu câu (usage pattern) trước tiên**: Example 1
   được viết theo mẫu câu đó, và hình minh họa được vẽ từ Example 1, nên mẫu câu tốt thì mọi thứ
   phía sau đều tốt hơn.
3. Sửa chỗ nào đọc thấy sai, rồi tạo lại các trường phụ thuộc vào nó.

## Speaking (sắp có)

Phần luyện nói cho phỏng vấn (trả lời to các câu hỏi phỏng vấn thường gặp, rồi so với câu trả
lời mẫu) đang được chuẩn bị thành một sample riêng. Nó sẽ xuất hiện trong danh sách này khi sẵn
sàng.
