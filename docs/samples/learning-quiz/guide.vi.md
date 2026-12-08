# Hướng dẫn học Learning Quiz

## Cách dùng

Học một môn kỹ thuật theo từng bước nhỏ. Phần lớn thẻ tự chấm điểm.
Mỗi note tạo một thẻ: thẻ **Quiz** tự kiểm tra câu trả lời của bạn, thẻ **Self** đưa cho bạn một
danh sách ý để tự đánh giá.

Bạn học module đầu tiên của một môn Python:

1. **Thiết lập một lần.** Trong *Tools → Omnia* → **Samples**, chọn **Learning Quiz** rồi bấm
   **Cài**. Sau đó đặt các tính năng chấm điểm của Omnia cho các deck này:
   - **Memory Stages:** bật. Không cần thiết lập gì cho note type này: nó biến kết quả của mỗi
     thẻ thành điểm.
   - **Auto Flip:** tắt cho các deck này. Trong danh sách deck, bánh răng của deck →
     **Omnia: Auto-Flip…**, bỏ chọn **Tự lật trong deck này**.
   - **Overdue Guard:** bật. Sau một thời gian nghỉ, nó hạ điểm, trừ khi bài kiểm tra đo được đúng hết.
   - **Grading Status:** bật **Hiện nhãn**. Nhãn cho biết ai sẽ chấm thẻ, và ai đã chấm.
   - **Typing Accuracy:** không có tác dụng. Các thẻ này có ô trả lời riêng.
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
3. **Chọn một phương án.** Trả lời trong đầu trước, rồi bấm vào phương án hoặc phím số của nó.
   **0** là *I don't know* (không biết): bấm nó thay vì đoán. Ô **What to do** liệt kê các bước.
   **Grading Status** hiện **Đố**: "đang chờ trả lời bài kiểm tra".

   ![Một thẻ Quiz: đoạn code, What to do, và các phương án đánh số](images/03-quiz-pick.vi.png)
4. **Đọc lý do.** Lựa chọn của bạn chuyển xanh hoặc đỏ. Thẻ tự lật, sau khoảng 1 giây nếu bạn
   đúng, 2 giây nếu sai. Mặt sau ghi "You picked 3 · the answer is 4" (bạn chọn 3 · đáp án là 4)
   và lý do của từng phương án. Nói lại đáp án đúng một lần bằng lời của bạn.

   ![Mặt sau: You picked 3 · the answer is 4, kèm lý do của từng phương án](images/04-feedback.vi.png)
5. **Gõ một giá trị.** Tự tính ra, gõ vào, bấm Enter hoặc **Check**. Enter khi ô trống nghĩa là
   *I don't know*. 0.25, .25 và 1/4 đều được tính là 0.25. Mặt sau ghi "You typed 5 · right".

   ![Một giá trị đã gõ, được chấm đúng; Grading Status ghi Memory Stages](images/05-typed.vi.png)
6. **Chạm các dòng theo thứ tự.** Chạm theo thứ tự chúng chạy, hoặc bấm số bên cạnh mỗi dòng.
   **Reset** làm lại từ đầu. Chỉ khi mọi dòng đúng chỗ mới là đúng.

   ![Một thẻ sắp thứ tự: bốn dòng bị xáo và Reset](images/06-order.png)
7. **Tự đánh giá thẻ Self.** Trả lời thành tiếng, rồi xem đáp án. Bỏ tick từng ý chính bạn thiếu.

   ![Mặt sau thẻ Self: một ý chính bị bỏ tick, chấm Hard](images/07-self.vi.png)

## Lưu ý

- **Điểm thẻ Quiz:** đúng trong 60 giây là Good, chậm hơn là Hard, sai hoặc *I don't know* là
  Again. Không bao giờ Easy. 60 giây là **Trả lời chậm khi quá** của Memory Stages.
- **Điểm thẻ Self:** tick đủ mọi ý là Good (Hard nếu quá 60 giây), một phần là Hard, không ý nào
  là Again. Hãy bỏ tick nghiêm khắc: ý chỉ nói được một nửa là ý thiếu.
- **Để nguyên danh sách, hoặc lật thẻ Quiz khi chưa trả lời** (Show Answer hoặc Space): không có
  gì được đo, và nút bạn bấm chấm thẻ.
- **Auto Flip:** nó lật thẻ khi bạn còn đang nghĩ, và chấm Good cho thẻ Self trước khi bạn tick.
  Hãy tắt nó cho mọi deck chứa các thẻ này: cài đặt của deck cha không áp dụng cho deck con.
  Hoặc tạm dừng nó bằng Ctrl+J.
- **Khung hỏi đáp của Memory Stages:** đừng thêm **Learning Quiz** vào note type của nó, hoặc đặt
  **Field đáp án** là **(không chọn)**. Nếu không, một câu hỏi thứ hai hiện dưới câu của thẻ.
- **Voice Answer:** nói số, chữ cái hoặc nội dung của phương án, một giá trị, hoặc số của các dòng
  theo thứ tự. "Không" hoặc "tôi không biết" là 0. Mỗi câu được đo như một cú chạm. Hãy trả lời
  thẻ Self thành tiếng mà không ghi âm: thẻ bị lật trước khi bạn tick.
- **Ai quyết định:** nút bạn bấm là điểm khởi đầu, Memory Stages thay nó bằng điểm đã đo, và
  Overdue Guard đứng cuối. Trên thẻ trễ, nó chỉ giữ điểm đã đo khi bài kiểm tra đúng hết.
- **Không có Omnia** (AnkiMobile, AnkiDroid, xem trước): đúng sai vẫn hiện, không có gì được báo
  về, và thẻ ghi "grade yourself" (tự chấm). Hãy dùng các nút.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Thẻ lật trước khi bạn trả lời | Auto Flip đang bật cho deck đó: bỏ chọn **Tự lật trong deck này**, hoặc tạm dừng bằng Ctrl+J. |
| Các phương án lần ôn nào cũng cùng thứ tự | Memory Stages đang tắt, hoặc **Báo giai đoạn cho card template** của nó đang tắt. Khi xem trước, phương án không bao giờ được xáo. |
| Ô **What to do** chỉ còn một dòng | Bạn đã trả lời thẻ hai lần. Bấm vào dòng đó để mở. |
| Phím số không có tác dụng | Bấm vào thẻ một lần để thẻ nhận bàn phím. |
| Điểm không phải nút bạn bấm | Điểm đã đo thay cho nó. **Grading Status** cho biết ai đã chấm. |
| Một giá trị gõ bị chấm sai, dù nó đúng | Nới field **Accept** của thẻ, hoặc thêm cách viết kia vào đó. |
| Thẻ ghi "This card needs Options and an AnswerKey" | Điền cả hai: các phương án, cách nhau bằng `||`, và chữ cái của phương án đúng. |
| Một câu hỏi thứ hai hiện dưới thẻ | Khung hỏi đáp của Memory Stages: đặt **Field đáp án** là **(không chọn)** cho Learning Quiz. |

## Ở đâu

- *Tools → Omnia* → **Samples** → **Learning Quiz**: cài hoặc cập nhật note type.
- *Tools → Omnia* → **Memory Stages**: **Trả lời chậm khi quá**, **Báo giai đoạn cho card template**.
- Danh sách deck → bánh răng của một deck → **Omnia: Auto-Flip…**: tắt Auto Flip cho deck đó.
