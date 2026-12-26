# Teacher's Note

## Cách dùng

Có những thẻ bài học yêu cầu bạn trả lời bằng lời của mình: nhà bạn ở đâu, nơi đó ra sao? Không đáp án nào
chấm được câu đó. Với Teacher's Note, một model AI đọc từng câu trả lời và nhận xét sau vài giây. Tính
năng này đi kèm mẫu **IELTS (Academic)** và bật sẵn cho các bài học Speaking và Writing.

1. **Thiết lập một model văn bản** nếu bạn chưa có: [Cài đặt AI](../ai-settings/README.vi.md).
2. **Trả lời một câu hỏi trên thẻ bài học,** nói với [Voice Answer](../voice-answer/README.vi.md) hoặc gõ.
3. **Đọc nhận xét** dưới câu trả lời:
   - **các dấu**: một câu trả lời tốt cho câu hỏi này cần làm gì, và câu của bạn đã làm được chưa;
   - **Good**: điểm tốt;
   - **Fix**: điều nên sửa đầu tiên;
   - **Better**: chính câu của bạn nói lại hay hơn, phần mới có màu riêng.

   ![Một câu trả lời đã gõ với các dấu và nhận xét](images/01-note.png)
4. **Đổi dấu nào bạn không đồng ý.** Bấm vào dấu đó. Dấu của bạn được tính, không phải của model.
5. **Đi tiếp.** Câu trả lời mẫu có ngay: bạn không bao giờ phải chờ nhận xét.

Các dấu chấm câu trả lời theo ngưỡng của thẻ trong [Answer Grading](../answer-grading/README.vi.md): ở các
bài học này, đủ ba dấu là Good, hai dấu là Hard, ít hơn là Again. Cả bài nhận điểm của câu thấp nhất
([Idea by Idea](../idea-by-idea/README.vi.md)).

Ví dụ: với *Do you live in a flat or a house?* bạn nói *I live in flat*. Nhận xét đánh dấu *Answers the
question first*, nhưng không đánh dấu *Adds a reason or a detail*. **Fix**: hãy nói thêm một điều về nó.
**Better**: *I live in **a** flat, **right above a bakery**.*

Trong bài học Writing, nó đọc từng phần dàn ý, từng câu và từng đoạn của bạn theo cùng cách đó. Ví dụ: cho phần
overview của một biểu đồ đường bạn viết *Overall, the science museum grew to 190,000*. *No figures* không được đánh
dấu. **Fix**: để số liệu cho phần chi tiết. **Better**: *Overall, the science museum **became the most popular***.

### Khi chưa có model

Bạn tự đánh dấu câu trả lời, bên cạnh câu mẫu, ngay lúc đó hoặc ở mặt sau. Mọi phần khác của thẻ vẫn như
vậy. Khi còn một câu chưa được đánh dấu mà không câu nào là Again, thẻ chưa có điểm: nút bạn nhấn được giữ
nguyên, và Auto Flip chờ bạn.

### Cài đặt

Nằm ở trang của mẫu: *Tools → Omnia* → **Mẫu** → **IELTS (Academic)** → **Teacher's Note**,
rồi **IELTS Speaking** hoặc **IELTS Writing**. Mỗi [note type](../glossary/README.vi.md#note-type) có cài đặt riêng:

- **Nhận xét của giáo viên cho câu trả lời tự do**: bật hoặc tắt.
- **Model viết nhận xét** (model văn bản mặc định của Omnia): model nhanh dùng dễ chịu hơn; model trên máy
  bạn thì giữ lời của bạn ở lại máy.
- **Thẻ có model riêng**: thẻ cần model mạnh hơn, hoặc không cần nhận xét. Ví dụ: model nhỏ cho Ask 1,
  model lớn hơn cho bài nói hai phút Talk 2, hoặc cho các đoạn văn của Draft 2.

![Cài đặt của Teacher's Note: công tắc, model, và các thẻ có model riêng](images/02-models.vi.png)

## Lưu ý

- **Câu trả lời của bạn được gửi tới model bạn chọn,** mỗi câu một lần gọi.
- **Nó đọc chữ, không nghe âm thanh.** Khi bạn nói, câu trả lời được xét từ những gì Voice Answer
  chép lại: không có nhận xét về phát âm. Nó cũng không nhìn thấy biểu đồ: ở Writing Task 1 nó biết các số liệu
  từ bản của giáo viên.
- **Nó không bao giờ cho band.** Muốn ước lượng cả một bài thi, dùng
  [Band Estimate](../band-estimate/README.vi.md).
- **Model có thể sai.** Mỗi dấu phải dựa trên lời bạn đã nói; khi không phải vậy, mọi dấu để lại cho bạn.
- **Rời thẻ trước khi nhận xét đến** thì mất nhận xét đó. Sau câu cuối, thẻ chờ nó, nhiều nhất năm giây.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *Tick each thing your answer does. A teacher's note does it for you once Omnia has an AI model* | Chưa có model, hoặc nhận xét đang tắt cho thẻ này: xem **Cài đặt** ở trên |
| *Nobody heard it, so tick it yourself* | Bật **Voice**, hoặc gõ câu trả lời |
| *The ticks are yours this time* | Model đã đánh dấu điều câu trả lời của bạn không nói. Bạn tự đánh dấu; nếu hay gặp, hãy chọn model mạnh hơn |
| *No note this time. Tick it yourself.* | Kiểm tra kết nối và model trong [Cài đặt AI](../ai-settings/README.vi.md) |
| Nhận xét đến chậm | Chọn model nhanh hơn cho note type hoặc cho thẻ này |

## Ở đâu

- Dưới mỗi câu trả lời trên thẻ bài học cần lời của bạn, và ở mặt sau của thẻ.
- *Tools → Omnia* → **Mẫu** → **IELTS (Academic)** → **Teacher's Note**. Trang của **IELTS Speaking**
  và **IELTS Writing** có nút mở nó.
