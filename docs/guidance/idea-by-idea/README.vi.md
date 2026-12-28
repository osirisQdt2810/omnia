# Idea by Idea

## Cách dùng

Một thẻ bài học chứa cả một bài: chẳng hạn năm chỗ trống của một đoạn hội thoại, hay bảy đoạn của một bài
đọc. Bạn trả lời lần lượt từng ý. Idea by Idea làm cho các tính năng ôn tập của Omnia chạy cho từng ý
đúng như chúng chạy cho cả một thẻ. Tính năng này đi kèm các mẫu **IELTS
(Academic)**, **Interview Prep**, **Movie Listening** và **Dictation Notebook**; trong Learning Quiz mỗi ý là
một câu hỏi, trên một cảnh phim hay một cuốn băng là một câu.

1. **Ôn một thẻ bài học.** Ý đầu tiên được hỏi và audio của nó phát. Gõ hoặc chọn đáp án rồi nhấn
   Enter. Bạn thấy mình đúng hay sai, và Enter đi tiếp sang ý sau.
2. **Bật thứ bạn muốn, ngay trên thẻ:**
   - **Voice** là [Voice Answer](../voice-answer/README.vi.md) cho thẻ này: khi audio của một ý phát xong,
     micro tự mở (rảnh tay), hoặc chờ bạn bấm. Người dẫn mở đầu bài là một phần audio của ý đầu tiên,
     nên không có gì nghe hay đếm giờ cho đến khi ý đó phát xong.
   - **Auto** là [Auto Flip](../auto-flip/README.vi.md) cho thẻ này: hết giờ câu hỏi thì những gì có
     trong ô được chấm và đáp án hiện ra; hết giờ đáp án thì ý kế tiếp được hỏi. Số giây còn lại hiện
     trong công tắc.
3. **Đi tới hết bài.** Sau ý cuối, thẻ lật và hiện cả bài, với điểm của từng ý ở trên cùng.
4. **Thẻ nhận điểm của ý thấp nhất,** trừ khi bạn chọn cách khác ([Cài đặt](#cài-đặt)). Mỗi ý được chấm như một thẻ: câu gõ hoặc chọn do [Answer
   Grading](../answer-grading/README.vi.md) chấm, câu nói do Voice Answer chấm khi **Chấm câu trả lời
   nói** đang bật.

Với cảnh phim, bạn tự chấm thẻ: có hàng chục câu thoại, câu thấp nhất gần như lúc nào cũng là Again. Mặt
sau của thẻ gợi ý một nút thay cho điểm đó.

Ví dụ: một phiếu đặt chỗ có *Name*, *Day* và *Time*. Bạn gõ *Harlow* ✓, nói *Saturday* ✓, và hết giờ ở ý
cuối ✗. Đầu mặt sau ghi `Name Good · Day Good · Time Again → Again`, và bài sớm quay lại.

Hai công tắc này chính là cài đặt trong **Note type / thẻ** của Voice Answer và Auto Flip, nên đổi ở một
nơi thì nơi kia đổi theo. Mỗi ý chờ bao lâu, câu sai có được nói lại không và khi nào tự đi tiếp cũng đặt
ở đó.

### Cài đặt

*Tools → Omnia* → **Tính năng** (bên phải **Mẫu & cách học**) → **Idea by Idea**. Chọn một
[note type](../glossary/README.vi.md#note-type) ở bên trái; mỗi note type có cài đặt riêng:

- **Thẻ được chấm theo.** Ví dụ: năm chỗ trống, bốn đúng (Good) và một sai (Again).
  - **Ý thấp nhất** (ban đầu): Again. Sai một ý là cả bài quay lại.
  - **Trung bình**: Good. Một lỗi giữa nhiều ý tốt thì bỏ qua.
  - **Tỉ lệ đúng**: đúng 80%, chấm theo mốc cho câu chọn của [Answer Grading](../answer-grading/README.vi.md):
    Good từ 80%, nên là Good; đúng ba trên năm thì không.
  - **Tỉ lệ từ**: cho những câu bạn chép lại. Mọi từ của thẻ tính chung, nên sai một từ trong bốn câu ngắn là
    đúng 15 trên 16, tức 94%, chứ không phải hỏng cả một câu. [Dictation
    Notebook](../sample-library/README.vi.md) dùng cách này ngay từ đầu.
- **Phát lời mở đầu**: khi nào lời của giáo viên, giám khảo hay người dẫn tự phát: **Mọi lần**, **Chỉ lần
  đầu**, hoặc **Khi tôi nhấn phát**. Khi không tự phát, lời đó vẫn hiện trên thẻ một lúc để đọc, và `R`
  phát nó.
- **Tinh chỉnh**, ở note type mà chính thẻ có đếm:
  - **Quá ngắn khi dưới** (Speaking Part 2, Writing): ngắn hơn tỉ lệ này so với độ dài thường có thì cao nhất
    là Hard. Hạ xuống nếu bạn bị nhắc quá thường xuyên.
  - **Tính là chép đề từ** (Writing): từ tỉ lệ này số từ của bạn lấy từ đề bài thì cao nhất là Hard.
  - **Gợi ý Good từ** và **Gợi ý Hard từ** (Movie Listening): mặt sau gợi ý nút nào.

![Cài đặt của Idea by Idea cho một note type: thẻ được chấm theo gì, và khi nào lời mở đầu phát](images/01-settings.vi.png)

**Đặt ở tính năng khác**, gập lại dưới các cài đặt, liệt kê những gì quyết định phần còn lại: câu hỏi chờ bao lâu,
micro mở ra sao, câu trả lời phải khớp đến đâu. Mỗi dòng cho biết giá trị hiện tại với note type này; **Mở**
đưa bạn tới đúng cài đặt đó.

![Các cài đặt của tính năng khác có tác dụng trên note type này, giá trị hiện tại và nút Mở](images/02-elsewhere.vi.png)

## Lưu ý

- **Ý đã trả lời thì khóa lại** cho tới khi thẻ hiện lần sau. Bạn vẫn xem và nghe lại được.
- **Lần nào cũng bắt đầu từ ý đầu tiên,** kể cả khi thẻ quay lại sau Again.
  Riêng bài đang làm dở mà bạn rời đi (ra danh sách bộ thẻ, sang thẻ khác) thì tiếp từ chỗ đang dở.
- **Khi câu hỏi đang được hỏi, bàn phím là của thẻ:** số để chọn, chữ thì vào ô trả lời. Phím của Anki, như
  E để sửa, dùng lại được khi đã trả lời; các nút của Anki thì lúc nào cũng dùng được.
- **Khi bật cả Voice và Auto, bên nào xong trước thì đi tiếp trước.** Hãy cho mặt trước của Auto Flip đủ
  thời gian để nói, hoặc tắt Auto.
- **Trên thẻ cần lời của chính bạn** (bài học IELTS Speaking, câu hỏi mở của Learning Quiz) không
  đáp án nào chấm được:
  [Teacher's Note](../teacher-note/README.vi.md) đánh dấu từng câu, hoặc bạn tự làm. Các dấu cho ra điểm.
- **Nói thì không kiểm tra được chính tả.** Bài thi IELTS thì có: hãy gõ khi bạn muốn luyện chính tả.
- **Lật thẻ sớm** thì các ý chưa trả lời tính là Again, khi đã có ít nhất một ý được chấm.
- **Khi không có gì chấm câu trả lời** (Answer Grading tắt, hoặc câu nói không được chấm), nút bạn nhấn
  chấm thẻ.
- **Kiểm tra cả nghĩa, nhận xét của AI và việc tắt *Hiện đáp án sau khi chép lời* của Voice Answer** không
  có tác dụng cho từng ý: những gì bạn nói được chấm ngay.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Trên thẻ không có công tắc **Voice** | Bật **Chạy theo từng ý** cho note type đó, hoặc cập nhật mẫu |
| “Voice Answer đang tắt” hoặc “Auto Flip đang tắt” khi bạn nhấn công tắc | Bật tính năng đó trong *Tools → Omnia* → **Ôn tập** |
| **Auto** lại tắt sau khi mở lại Anki | Auto Flip luôn bắt đầu ở trạng thái tạm dừng: nhấn **Auto**, hoặc `Ctrl+J` |
| Hết giờ trước khi bạn kịp nói | Tăng khoảng chờ câu hỏi của Auto Flip cho thẻ này trong **Note type / thẻ** |
| Thẻ cứ quay lại | [Grading Status](../grading-status/README.vi.md) ghi ý nào đã quyết định điểm |

## Ở đâu

- Công tắc **Voice** và **Auto** ở đầu thẻ bài học hoặc cảnh phim.
- *Tools → Omnia* → **Tính năng** (bên phải **Mẫu & cách học**) → **Idea by Idea**: **Chạy
  theo từng ý**, bật hoặc tắt cho từng [note type](../glossary/README.vi.md#note-type).
  Trang của mỗi mẫu dùng nó liệt kê nó, kèm nút **Mở**.
