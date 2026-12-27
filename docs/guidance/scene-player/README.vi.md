# Scene Player

## Cách dùng

Một cảnh của mẫu **Movie Listening** mở ra và phát thế nào, và bấm vào một từ thì có gì. Tính năng bật sẵn cho
[note type](../glossary/README.md#note-type) của mẫu khi bạn cài nó.

1. **Mở cài đặt.** *Tools → Omnia* → **Samples** → **Movie Listening** → **Scene Player**.
2. **Chọn cách một cảnh mở ra**: chế độ ở **Cảnh mở ra ở**, và **Tốc độ khi mở cảnh**.
3. **Ôn một cảnh.** Thẻ kế tiếp sẽ mở như vậy. Các nút trên thẻ chỉ đổi cho riêng thẻ đó.

### Gặp từ chưa biết

Trong **Subtitles**, bấm vào từ đó. Một ô nhỏ hiện cách đọc và nghĩa của từ *trong câu đó*. Kéo qua vài từ để xem
cả cụm. Phim dừng lại chờ; bấm ra ngoài ô, hoặc nhấn Esc, để đóng.

- **Từ mà một thẻ của bạn đang dạy** thì hiện ngay nghĩa ghi trên thẻ đó.
- **Từ khác, hoặc cả cụm**, thì hỏi model văn bản của bạn, kèm câu đó và các câu bên cạnh.
- 🔊 đọc từ đó, nếu **Word Sound** đang bật.

![Bấm vào từ “filled” trong một câu: cách đọc, và nghĩa trong câu đó](images/01-word.png)

Ví dụ: trong *the boat takes two bags*, **takes** là *chở được*, không phải *lấy*.

### Cài đặt

- **Cảnh mở ra ở** (*Theo tiến độ*): cảnh mới thì ở Listen first, cảnh đã gặp thì ở chế độ bạn dùng lần cuối.
- **Tốc độ khi mở cảnh** (*1×*), từ 0.5× đến 1.25×. Giọng nói vẫn giữ cao độ.
- **Nút lặp phát một câu** (*3×*), hoặc *Đến khi tôi dừng*.
- **Số từ bỏ trống mỗi câu** (*Theo độ dài*): câu ngắn một từ, câu dài nhiều nhất ba từ; hoặc luôn *Một từ*.
- **Bấm một từ để xem nghĩa** (bật), đi kèm **Tìm trong thẻ của tôi trước** (bật), **Ngôn ngữ của nghĩa**
  (*Tiếng Việt*) và **Model cho phần còn lại** (model văn bản mặc định của bạn).

## Lưu ý

- **AnkiDroid và AnkiMobile không có phần này.** Thẻ ở đó dùng mặc định của nó, và bấm vào một từ thì hiện cách đọc cùng cả
  câu bằng tiếng Việt.
- **Audio Speed không liên quan.** Phim có tốc độ riêng.
- **Model trên mạng sẽ nhận câu đó** và các câu bên cạnh.

## Khi có gì đó không ổn

| Bạn thấy | Cách xử lý |
|---|---|
| *Choose a text model in Omnia…* | Chọn một model trong [Cài đặt AI](../ai-settings/README.md), hoặc ở **Model cho phần còn lại** |
| Bạn có thẻ mà nó không hiện | Tiêu đề, hoặc một field riêng của thẻ, phải đúng là từ đó |
| Một từ không có IPA | Từ điển không có từ đó, hoặc cảnh này chưa có IPA |

## Ở đâu

- *Tools → Omnia* → **Samples** → **Movie Listening** → **Scene Player**.
- Trên thẻ: tốc độ, nút lặp, và các từ trong **Subtitles**.
