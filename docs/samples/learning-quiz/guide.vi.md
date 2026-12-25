# Hướng dẫn học Learning Quiz

## Cách dùng

Học một môn kỹ thuật theo từng bước nhỏ. Phần lớn thẻ tự chấm điểm. Mỗi [note](../../guidance/glossary/README.vi.md#note) tạo
một [thẻ](../../guidance/glossary/README.vi.md#thẻ): thẻ có [field](../../guidance/glossary/README.vi.md#field) đánh dấu (**QuizCard** hoặc **SelfCard**) chứa chữ
bất kỳ, ví dụ *x*. Thẻ Quiz hỏi theo cách field **Grading** của nó ghi.

| Thẻ | Hỏi gì | Bạn làm gì | Cần field |
|---|---|---|---|
| **Quiz**, *choice* | một câu hỏi và các phương án | bấm số của câu trả lời | **Prompt**, **Options** (ngăn bằng \|\|), **AnswerKey** (A, B…); **OptionWhy** ghi lý do của từng phương án |
| **Quiz**, *typed* | một câu hỏi có một giá trị | gõ nó, bấm Enter | **Prompt**, **Answer** (một con số) hoặc **Accept** |
| **Quiz**, *order* | các dòng, đã bị xáo | chạm theo thứ tự chúng chạy | **Prompt**, **Options** (các dòng theo đúng thứ tự) |
| **Self** | một câu hỏi mở | trả lời thành tiếng, bỏ tick các ý chính bạn thiếu | **Prompt**, **Answer**; **KeyPoints** tạo danh sách ý |

**Code**, **Steps**, **FigureFront** và **Explanation** thêm vào thẻ nào cũng được. Không có
**Grading**, thẻ Quiz có **Options** là choice, không có là typed; *self* không có gì để chạm: tự chấm.

Bạn học module đầu tiên của một môn Python:

1. **Thiết lập một lần.** Trong *Tools → Omnia* → **Samples**, chọn **Interview Prep** (nó gồm
   **Learning Quiz** và Interview Speaking) rồi bấm **Cài**. Sau đó đặt các tính năng chấm điểm:
   - **Answer Grading:** bật, không cần thiết lập gì: phần **Chọn** của nó biến kết quả của mỗi
     thẻ thành điểm.
   - **Auto Flip:** tắt cho các deck này. Trong danh sách deck, bánh răng của deck →
     **Omnia: Auto-Flip…**, bỏ chọn **Tự lật trong deck này**.
   - **Overdue Guard:** bật. Sau một thời gian nghỉ, nó hạ Good của bài kiểm tra xuống Hard, trừ
     khi bạn tick **Lựa chọn và bài kiểm tra** trong **Câu trả lời đáng tin** của nó.
   - **Grading Status:** bật **Hiện nhãn**. Nhãn cho biết ai sẽ chấm thẻ, và ai đã chấm.
   - **Memory Stages:** không cần. Nếu nó đang bật, đừng thêm **Learning Quiz** vào note type của nó.
   - **Voice Answer:** không bắt buộc, để trả lời thẻ Quiz bằng giọng nói.

   ![Trang Learning Quiz trong Samples, đã cài](images/01-install.vi.png)
2. **Mở module đầu tiên.** Cho mỗi module một deck riêng, đánh số sao cho A→Z là thứ tự học.
   Đặt cho các deck một preset của Anki như sau:

   | Tùy chọn | Giá trị |
   |---|---|
   | New cards/day | 999 trong preset; số thẻ mỗi ngày của bạn (ví dụ 5) ở *This deck* của deck gốc |
   | Insertion order | Sequential |
   | New card gather order | Deck |
   | New card sort order | Order gathered |
   | New/review order | Show after reviews |
   | FSRS | bật, desired retention 0.90 |

   Đọc phần mô tả của module: mục tiêu và bài học mà các thẻ kiểm tra. Rồi học từ deck gốc của
   môn.

   ![Màn hình học của module: phần mô tả và Study Now](images/02-module.png)
3. **Quiz, choice: chọn một phương án.** Trả lời trong đầu trước, rồi bấm vào phương án hoặc
   phím số của nó. **0** là *I don't know* (không biết): bấm nó thay vì đoán. Ô **What to do** liệt
   kê các bước. **Grading Status** hiện **Đố**: "đang chờ trả lời bài kiểm tra".

   ![Một thẻ Quiz: đoạn code, What to do, và các phương án đánh số](images/03-quiz-pick.vi.png)
4. **Đọc lý do.** Lựa chọn của bạn chuyển xanh hoặc đỏ. Thẻ tự lật, sau khoảng 1 giây nếu bạn
   đúng, 2 giây nếu sai. Mặt sau ghi "You picked 3 · the answer is 4" (bạn chọn 3 · đáp án là 4)
   và lý do của từng phương án. Nói lại đáp án đúng một lần bằng lời của bạn.

   ![Mặt sau: You picked 3 · the answer is 4, kèm lý do của từng phương án](images/04-feedback.vi.png)
5. **Quiz, typed: một giá trị.** Tự tính ra, gõ vào, bấm Enter hoặc **Check**. Enter khi ô trống
   nghĩa là *I don't know*. 0.25, .25 và 1/4 đều được tính là 0.25. Mặt sau ghi "You typed 5 ·
   right".

   ![Một giá trị đã gõ, được chấm đúng; Grading Status ghi ai đã chấm](images/05-typed.vi.png)
6. **Quiz, order: chạm các dòng.** Chạm theo thứ tự chúng chạy, hoặc bấm số bên cạnh mỗi dòng;
   **0** là *I don't know*. **Reset** làm lại từ đầu. Lần chạm cuối cùng lật thẻ.

   ![Một thẻ sắp thứ tự: bốn dòng bị xáo và Reset](images/06-order.png)
7. **Quiz, order: đọc thứ tự đúng.** Mặt sau ghi "Your order: 1 of 4 in place" (1 trên 4 dòng
   đúng chỗ) và liệt kê các dòng theo thứ tự đúng, mỗi dòng có ✓ hoặc vị trí bạn đã chọn. Chỉ khi
   mọi dòng đúng chỗ mới là đúng: Good. Mọi thứ tự khác là Again.

   ![Mặt sau thẻ sắp thứ tự: 1 trên 4 đúng chỗ, và thứ tự đúng](images/07-order-back.vi.png)
8. **Self: trả lời câu hỏi mở.** Mặt trước hỏi câu đó, không có gì để chạm. Trả lời thành tiếng,
   hoặc trong đầu, rồi bấm **Show Answer**.

   ![Mặt trước thẻ Self: câu hỏi, trả lời thành tiếng rồi lật](images/08-self.vi.png)
9. **Self: tự đánh giá câu trả lời.** Mặt sau hiện câu trả lời mẫu và các ý chính. Mọi ý ban đầu
   đều được tick: bỏ tick từng ý bạn thiếu. Tick hết là Good, một phần là Hard, không ý nào là
   Again; nếu bạn không chạm vào, nút bạn bấm sẽ chấm.

   ![Mặt sau thẻ Self: một ý chính bị bỏ tick, chấm Hard](images/09-self-back.vi.png)

### Mọi thẻ qua các tuần

| Thẻ | Khi nào đến | Cái gì thay đổi | Điểm |
|---|---|---|---|
| **Quiz**, *choice* | thẻ mới, theo thứ tự của module; rồi vào các ngày đến hạn | các phương án, mỗi lần một thứ tự mới | đúng kịp giờ: Good; chậm hơn: Hard; sai hoặc *0*: Again |
| **Quiz**, *typed* | như trên | không gì: cùng câu hỏi | cùng quy tắc |
| **Quiz**, *order* | như trên | các dòng, được xáo lại | mọi dòng đúng chỗ: Good, hoặc Hard nếu chậm; còn lại là Again |
| **Self** | như trên | không gì: cùng câu hỏi | tick từ 80 %: Good; từ 50 %: Hard; ít hơn: Again |

"Kịp giờ" là trong **Chậm hơn** (mặc định 10 giây mỗi câu)<!-- setting: answer_grading.choice_slow_seconds -->.
**What to do** thu lại một dòng từ lần thứ ba. Trễ vài ngày, sau kỳ nghỉ, Good thành Hard trừ khi
bạn tick **Lựa chọn và bài kiểm tra** trong **Câu trả lời đáng tin** của Overdue Guard; bài sai vẫn là
Again. Template tự xáo các phương án, và [Answer Grading](../../guidance/answer-grading/README.vi.md)
chấm theo câu trả lời của bạn.

## Lưu ý

- **Điểm thẻ Quiz** đến từ phần **Chọn** của Answer Grading: đúng trong **Chậm hơn** (mặc định
  10 giây mỗi câu)<!-- setting: answer_grading.choice_slow_seconds --> là Good; chậm hơn bị **Trừ điểm khi chậm** (25 %),
  thành Hard; sai hoặc *I don't know* là Again. Không bao giờ Easy.
- **Điểm thẻ Self:** tỉ lệ ý bạn giữ tick: từ 80 % là Good, từ 50 % là Hard, ít hơn là Again
  (**Các dải điểm khi chọn**). Chậm hơn 10 giây mỗi ý thì bị trừ điểm khi chậm. Hãy bỏ tick nghiêm
  khắc: ý chỉ nói được một nửa là ý thiếu.
- **Để nguyên danh sách, hoặc lật thẻ Quiz khi chưa trả lời** (Show Answer hoặc Space): không có
  gì được đo, và nút bạn bấm chấm thẻ.
- **Auto Flip:** nó lật thẻ khi bạn còn đang nghĩ, và chấm Good cho thẻ Self trước khi bạn tick.
  Hãy tắt nó cho mọi deck chứa các thẻ này: cài đặt của deck cha không áp dụng cho deck con.
  Hoặc tạm dừng nó bằng Ctrl+J.
- **Khung hỏi đáp của Memory Stages:** đừng thêm **Learning Quiz** vào note type của nó, hoặc đặt
  **Field câu trả lời** là **(không)**. Nếu không, một câu hỏi thứ hai hiện dưới câu của thẻ.
- **Voice Answer:** nói số, chữ cái hoặc nội dung của phương án, một giá trị, hoặc số của các dòng
  theo thứ tự. "Không" hoặc "tôi không biết" là 0. Mỗi câu được đo như một cú chạm. Hãy trả lời
  thẻ Self thành tiếng mà không ghi âm: thẻ bị lật trước khi bạn tick.
- **Ai quyết định:** nút bạn bấm là điểm khởi đầu, Answer Grading thay nó bằng
  [điểm đã đo](../../guidance/glossary/README.vi.md#điểm-đã-đo), và Overdue Guard đứng cuối. Trên
  thẻ trễ, nó chỉ giữ điểm bài kiểm tra khi **Lựa chọn và bài kiểm tra** được tick trong **Câu trả
  lời đáng tin**.
- **Không có Omnia** (AnkiMobile, AnkiDroid, xem trước): đúng sai vẫn hiện, không có gì được báo
  về, và thẻ ghi "grade yourself" (tự chấm). Hãy dùng các nút.
- **Chip Hire bar hoặc Strong-hire bar** (góc trên bên phải) đến từ tag `bar::hire` hoặc
  `bar::strong-hire` của note: mức phỏng vấn mà câu trả lời của nó đạt. Nó hiện cả khi không có Omnia.
- **Thẻ Quiz chờ bao lâu trước khi lật:** sửa khối Settings ở đầu script của thẻ (**Manage Note
  Types → Cards**); một lần Update của Sample Library sẽ thay mất phần bạn sửa.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Thẻ lật trước khi bạn trả lời | Auto Flip đang bật cho deck đó: bỏ chọn **Tự lật trong deck này**, hoặc tạm dừng bằng Ctrl+J. |
| Các phương án lần ôn nào cũng cùng thứ tự | Omnia đang tắt: template đọc số lần ôn của thẻ từ Omnia. Khi xem trước, phương án không bao giờ được xáo. |
| Ô **What to do** chỉ còn một dòng | Bạn đã trả lời thẻ hai lần. Bấm vào dòng đó để mở. |
| Phím số không có tác dụng | Bấm vào thẻ một lần để thẻ nhận bàn phím. |
| Điểm không phải nút bạn bấm | Điểm đã đo thay cho nó. **Grading Status** cho biết ai đã chấm. |
| Một giá trị gõ bị chấm sai, dù nó đúng | Nới field **Accept** của thẻ, hoặc thêm cách viết kia vào đó. |
| Thẻ ghi "This card needs Options and an AnswerKey" | Điền cả hai: các phương án, cách nhau bằng `||`, và chữ cái của phương án đúng. |
| Một câu hỏi thứ hai hiện dưới thẻ | Khung hỏi đáp của Memory Stages: đặt **Field câu trả lời** là **(không)** cho Learning Quiz. |

## Ở đâu

- *Tools → Omnia* → **Samples** → **Interview Prep**: cài hoặc cập nhật note type (cùng
  Interview Speaking).
- *Tools → Omnia* → **Answer Grading** → **Chọn**: **Các dải điểm khi chọn**, **Chậm hơn**, **Trừ
  điểm khi chậm**.
- *Tools → Omnia* → **Overdue Guard** → **Câu trả lời đáng tin**: **Lựa chọn và bài kiểm tra**.
- Danh sách deck → bánh răng của một deck → **Omnia: Auto-Flip…**: tắt Auto Flip cho deck đó.
- **💬** ở thanh dưới của Anki khi đang ôn: **Giải thích dễ hiểu**, **Vì sao không chọn đáp án
  khác**, **Dùng thật khi nào** hoặc **Đố tôi thêm**, hỏi về thẻ đó. Hãy dùng ở mặt sau, vì câu
  trả lời làm lộ đáp án. Cần một model văn bản; sửa các câu này trong [Trợ
  lý](../../guidance/assistant/README.vi.md), mục **Câu hỏi nhanh**.
