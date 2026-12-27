# Shadowing

## Cách dùng

Nói lại một câu trong phim theo diễn viên, và xem bạn nói giống đến đâu. Tính năng chạy trên [thẻ](../glossary/README.md#card) của mẫu **Movie
Listening**, ở chế độ **Shadowing**, trên máy tính có Omnia.

1. **Bật Voice Answer** một lần: *Tools → Omnia* → **Ôn tập** → **Voice Answer**. Micro và model giọng nói của nó
   sẽ nghe bạn.
2. **Mở một cảnh và chọn Shadowing.** Câu được phát; dưới mỗi từ là cách đọc của từ đó.

   ![Một câu của cảnh, IPA dưới mỗi từ, và micro](images/01-your-turn.png)
3. **Bấm micro rồi nói câu đó.** Nó tự dừng khi bạn ngừng nói, hoặc khi bạn bấm lần nữa.
4. **Đọc kết quả**, làm điều ghi ở **Improve this first**, rồi bấm **Record again**.

   ![Một kết quả: 82%, với số từ, âm và nhịp, điều cần sửa trước, và bản gốc bên cạnh bản của bạn](images/02-result.png)
5. **Bấm Next** khi bạn đã ưng ý. Bản thu cuối cùng là bản được tính.

### Kết quả nói gì

| Phần | Là gì |
|---|---|
| **Completeness** | Nghe được bao nhiêu từ của câu: *10 of 11 words* |
| **Sounds** | Trong các từ đó, bao nhiêu âm nghe đúng: *~32 of 34*. Chỉ có khi bạn chọn model nghe âm |
| **Pace** | Thời gian của bạn so với diễn viên, và những chỗ bạn dừng mà diễn viên không dừng |
| Con số lớn | Trung bình của các phần trên, không bao giờ cao hơn Completeness |

Trong câu, từ màu xanh là nghe được, màu đỏ là không nghe được, từ gạch chấm có một âm nghe thành âm khác: *θ → t*.
Trên dải dưới phim, câu nói tốt có màu xanh, câu gần đạt màu hổ phách, câu gần như chưa nói được màu đỏ.
Bên dưới câu, **Original** và **You** có một khối cho mỗi từ, trên cùng một thang thời gian. Ô nét đứt là chỗ bạn dừng. Bấm ▶ để
nghe từng bên.

Ví dụ: *You stopped 0.7 s before “takes”. Say “the boat takes two” in one go.* (Bạn dừng 0,7 giây trước “takes”. Hãy
nói liền “the boat takes two”.)

### Kiểm tra cả các âm

Ở **Model nghe âm**, chọn *wav2vec2-phonemes-large* trên một server omnia-infer của bạn
([cách có server](../local-server/README.md)). Chưa chọn thì thẻ không có mục **Sounds**.

### Cài đặt

- **Thu câu tôi nói trong Shadowing** (bật).
- **Hiện IPA dưới câu** (bật). Trên thẻ cũng có nút để hiện và ẩn.
- **Hiện kết quả của mỗi câu** (bật). Tắt đi thì bạn chỉ thu và nghe lại mình.
- **Câu được coi là nói tốt từ** (*85%*). Dưới mức này thẻ gợi ý **Record again**, từ mức này thì gợi ý **Next**.
- **Pace được tính bao nhiêu** (*Tính đủ*, như các phần khác), một nửa, hoặc chỉ hiện.
- **Kiểm tra cả các âm** (bật) và **Model nghe âm** (chưa có cho tới khi bạn chọn).

## Lưu ý

- **Đây không phải điểm phát âm.** Model nghe bạn nên có thể sai; vì vậy **Sounds** có dấu ~. Nó không bao giờ chấm
  thẻ.
- **IPA là giọng Mỹ, như trong từ điển.** Diễn viên có thể đọc một từ theo cách khác.
- **Bản thu không được giữ lại.** Nó bị xoá khi có bản thu mới, khi sang câu khác, hoặc khi hết thẻ. Nó chỉ được gửi tới các
  model bạn đã chọn.
- **Pace so thời gian và các chỗ dừng của bạn với diễn viên.** Các mức của nó được đặt bằng giọng máy. Nếu thấy quá gắt,
  hãy cho nó tính ít hơn.
- **Khi bật Voice**, bạn không cần bấm gì: đến lượt thì câu được nghe, rồi được đo, và thẻ chờ bạn đọc xong kết quả.
- **Trên AnkiDroid và AnkiMobile** không có nút thu: thẻ dừng lại một lúc để bạn nói câu đó.

## Khi có gì đó không ổn

| Bạn thấy | Cách xử lý |
|---|---|
| *To record your line, turn on Voice Answer in Omnia* | Bật nó lên, rồi mở lại thẻ |
| *Nothing was heard* | Nói gần micro hơn, hoặc chọn micro khác trong [Voice Answer](../voice-answer/README.md) |
| Không có **Pace** | Model giọng nói không cho thời điểm của từng từ, hoặc cảnh chưa có: model Whisper và Parakeet thì có |
| *Sounds: no answer* | Model nghe âm không trả lời: hãy thử nó trong [Cài đặt AI](../ai-settings/README.md) |
| Kết quả đầu tiên lâu | Model trên máy bạn vẫn đang khởi động: mở Shadowing là đánh thức nó, mất khoảng mười giây |

## Ở đâu

- Thẻ của mẫu **Movie Listening** → **Shadowing**.
- *Tools → Omnia* → **Samples** → **Movie Listening** → **Shadowing**.
