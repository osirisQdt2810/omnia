# Voice Answer

Nói câu trả lời thay vì gõ. Nhấn phím ghi âm (hoặc nút 🎤 ở góc dưới bên trái của thẻ), nói, rồi
nhấn lần nữa. Omnia chuyển giọng nói của bạn thành chữ, rồi:

- **với thẻ có ô gõ**, nó gõ lời bạn vào ô và trả lời thẻ, y như bạn đã gõ rồi nhấn Enter. Nếu Typing
  Accuracy đang bật, thẻ được chấm điểm từ câu trả lời đó đúng như với câu gõ tay;
- **với mọi thẻ khác** (thẻ luyện nói, như một câu hỏi phỏng vấn), nó mở mặt sau của thẻ, hiện những
  gì bạn đã nói bên dưới đáp án mẫu, và cho biết bạn đã nói tới ✓ hay bỏ sót ✗ cụm từ khóa nào của
  thẻ.

Mặc định giọng nói của bạn được nhận dạng **ngay trên máy tính của bạn**: không gì được gửi đi đâu và
không cần thiết lập key nào. Bạn cũng có thể chọn một dịch vụ đám mây hoặc máy chủ của riêng bạn.

## Ở đâu

*Tools → Omnia* → ô **Voice Answer** (trong mục *Ôn tập*) → bật công tắc → *Thiết lập…*.

## Thiết lập

1. **Bật runtime nhận dạng giọng nói, một lần.** Mở *Tools → Omnia*, nhấn **Cài đặt AI** trong mục
   AI, và bật **Nhận dạng giọng nói (faster-whisper, chạy trên máy)** trong *Runtime cục bộ*. Omnia
   dựng một môi trường riêng nhỏ cho nó (khoảng 250 MB). Việc này cần Python 3.10 trở lên được cài
   trên máy tính của bạn; nếu Omnia không tìm thấy, nó sẽ báo cho bạn.
2. **Chọn cỡ model** nếu bạn muốn cỡ khác. Mặc định mỗi máy tính dùng `small.en`, cân bằng tốt cho
   tiếng Anh. Model nhỏ hơn (`tiny`, `base`) nhanh hơn nhưng kém chính xác hơn; model lớn hơn
   (`medium`, `large-v3`) chính xác hơn nhưng chậm hơn. Model có đuôi `.en` chỉ hiểu tiếng Anh và giỏi
   tiếng Anh hơn so với cỡ của nó; với ngôn ngữ khác, chọn model không có `.en` và đặt *Ngôn ngữ*. Mục
   *Model trên máy* của Voice Answer chọn một cỡ cho mọi máy tính bạn đồng bộ; để ở *Mặc định của
   Omnia* thì mỗi máy tự giữ cỡ của riêng nó (đặt trong mục `[stt]` của file `providers.toml` trên máy
   đó), hợp khi bạn có một laptop chậm bên cạnh một máy bàn mạnh.
3. **Nói câu trả lời đầu tiên.** Lần đầu, model được tải về thư mục riêng của runtime nhận dạng giọng
   nói (từ khoảng 80 MB cho `tiny` tới khoảng 3.1 GB cho `large-v3`) và một cửa sổ tiến trình báo cho
   bạn biết. Mỗi file đều được kiểm tra với một checksum cố định trước khi dùng. Sau đó mọi thứ chạy
   được khi không có mạng. Tắt runtime trong *Runtime cục bộ* cũng xóa luôn các model.

Lần đầu bạn ghi âm, hệ thống có thể hỏi bạn có cho Anki dùng micro không: hãy cho phép.

### Dùng dịch vụ đám mây hoặc máy chủ riêng

Điền địa chỉ và key của dịch vụ vào file cài đặt nhà cung cấp của Omnia (`providers.toml`, mục
`[stt]`, có sẵn ví dụ được chú thích cho OpenAI, Groq và một máy chủ của riêng bạn), và chọn nó ở đó
làm nhà cung cấp của máy tính này — hoặc đặt *Nhận dạng giọng nói* trong cài đặt của Voice Answer
thành `openai` hay `openai_compatible` để dùng nó trên mọi máy tính bạn đồng bộ. Với những lựa chọn
này, bản ghi âm của bạn được gửi tới dịch vụ đó.

## Cách dùng

| Bạn làm gì | Chuyện gì xảy ra |
|---|---|
| Nhấn **Ctrl+Shift+R** (hoặc nhấn 🎤) | Nút chuyển sang màu đỏ: **Đang ghi âm…** |
| Nhấn lần nữa | **Đang chép lời…**, rồi kết quả hiện ra |
| Thẻ có ô gõ | Lời bạn điền vào ô và thẻ được trả lời |
| Thẻ luyện nói | Mặt sau mở ra với **Bạn đã nói:**, các cụm từ khóa, và một điểm số như *2/3 cụm từ khóa (67%)* |

Bản ghi âm để chạy quá lâu sẽ tự dừng sau hai phút. Chuyển sang thẻ khác khi đang ghi âm hoặc đang
chép lời sẽ bỏ lượt đó: một kết quả đến muộn không bao giờ rơi vào thẻ tiếp theo.

Nếu bạn muốn xem lại phần chép lời trước khi trả lời, tắt **Hiện đáp án sau khi chép lời**: lời bạn
chờ sẵn trong ô gõ (hoặc trên nút) cho tới khi bạn tự nhấn Enter hoặc Show Answer.

## Thẻ luyện nói: kiểm tra những gì

Voice Answer đọc hai thứ từ note:

- **đáp án mẫu**, từ các field ghi trong *Field đáp án mẫu* (mặc định `Back, Say`; field nào note không
  có thì bỏ qua);
- **các cụm từ khóa**, từ *Field cụm từ khóa* (mặc định `KeyPhrases`), ngăn cách bằng `||` hoặc mỗi
  cụm một dòng.

Note type đặt tên field khác có thể được cho tên field riêng trong cấu hình của Voice Answer; hai cài
đặt trên áp dụng cho mọi note type còn lại.

Việc kiểm tra có ba tầng. Mặc định chỉ tầng đầu tiên được bật.

Nó hoạt động với mọi ngôn ngữ viết có khoảng trắng giữa các từ (tiếng Anh, tiếng Việt, tiếng Pháp …);
đặt *Ngôn ngữ* là ngôn ngữ bạn dùng để trả lời. Với tiếng Nhật, tiếng Trung hay tiếng Thái, vốn viết
không có khoảng trắng, phần kiểm tra cụm từ khóa không tách được các từ: những gì bạn nói được hiện
ra, nhưng không có điểm số và không chấm điểm.

| Tầng | Cài đặt | Cần gì | Thêm được gì |
|---|---|---|---|
| Cụm từ khóa | luôn bật | không cần gì | Mỗi cụm từ khóa được ✓ khi bạn nói đủ số từ của nó (*Khớp cụm từ*, mặc định 60%). Trong tiếng Anh, các dạng của từ đều được tính: *invest*, *invested*, *investing*. Khi không có cụm từ khóa, bảng hiện tỉ lệ số từ của đáp án mẫu mà bạn đã dùng. |
| Nghĩa | *Kiểm tra cả nghĩa (model trên máy)* | runtime nhận dạng giọng nói; một model khoảng 90 MB tải về một lần; câu trả lời tiếng Anh | Tính cả cách nói khác: “over time” có thể thay cho “in the long run” (được đánh dấu *(nói cách khác)*), và cho biết nghĩa câu trả lời của bạn gần đáp án mẫu tới đâu. Chạy không cần mạng. |
| Nhận xét của AI | *Nhờ AI nhận xét* | model văn bản mặc định của Omnia (Cài đặt AI → Văn bản) | Liệt kê những ý bạn đã nói và đã bỏ sót, kèm một mẹo cho lần sau. Gửi phần chép lời và đáp án mẫu tới dịch vụ AI đó; mỗi câu trả lời một lượt gọi. |

## Chấm điểm

Mặc định Voice Answer không bao giờ đổi điểm của thẻ luyện nói: những gì bạn nói được hiện ra, và nút
bạn nhấn quyết định điểm của thẻ.

Bật **Chấm thẻ nói theo độ bao phủ** để điểm số cụm từ khóa quyết định điểm:

| Điểm số | Điểm ôn |
|---|---|
| từ *Good từ* trở lên (mặc định 0.8) | Good |
| từ *Hard từ* trở lên (mặc định 0.5) | Hard |
| dưới *Hard từ* | Again |

Chỉ thẻ có note liệt kê cụm từ khóa mới được chấm; với mọi thẻ khác, những gì bạn nói được hiện ra và
nút bạn nhấn được tính. Nó không bao giờ chấm Easy. Những cụm từ được phần kiểm tra nghĩa chấp nhận sẽ
được tính là đã nói tới nếu phần kiểm tra đó xong trước khi bạn trả lời; nhận xét của AI không bao giờ
ảnh hưởng tới điểm. Thẻ có ô gõ luôn để cho Typing Accuracy. Khi **Grading Status** đang bật, nhãn
của nó cho biết khi nào Voice Answer sẽ chấm một thẻ, và vì sao.

## Card template

Ở mặt sau của thẻ luyện nói, kết quả cũng được đưa cho card template của thẻ, nên một template được
viết cho việc này có thể hiện những gì bạn nói theo cách riêng của nó; khi đó bảng của Omnia không
hiện. Mọi template khác đơn giản là có bảng của Omnia bên dưới đáp án.

## Khi có gì đó không đúng

- **“… chưa được cài — hãy bật nó trong Tools → Omnia → AI → Cài đặt AI → Runtime cục bộ”**: runtime
  nhận dạng giọng nói đang tắt (bước 1 ở trên), hoặc Voice Answer được đặt dùng engine trên máy ở một
  máy tính chưa từng thiết lập nó. Runtime là riêng cho từng máy tính.
- **“Không mở được micro”**: kiểm tra quyền dùng micro của Anki trong hệ thống, và có thiết bị thu âm
  đang được kết nối.
- **“Chưa ghi được gì”**: bản ghi âm ngắn hơn khoảng một giây. Nói lâu hơn một chút rồi mới nhấn lại
  phím tắt.
- **“Không nghe thấy gì”**: bản ghi âm im lặng hoặc quá nhỏ; hãy nói gần micro hơn.
- **Phím tắt không có tác dụng**: một phím khác (của Anki hoặc của một add-on) đang dùng nó, và Omnia
  đã hiện một thông báo nêu tên khi bạn bắt đầu ôn. Chọn phím khác ở *Phím ghi âm*. Nút 🎤 vẫn dùng
  được trong mọi trường hợp. Phím tắt mới có hiệu lực từ phiên ôn tiếp theo.
- **Lần chép lời đầu tiên rất lâu**: model đang được tải về (cửa sổ tiến trình cho biết). Những lần
  sau chỉ mất vài giây; model nhỏ hơn thì nhanh hơn.
- **Thẻ tự lật trong lúc tôi đang nói**: đồng hồ của Auto Flip vẫn chạy khi bạn ghi âm. Tạm dừng nó
  (Ctrl+J) hoặc đặt khoảng chờ dài hơn cho những thẻ này.
- **Một cụm từ khóa tôi đã nói lại bị đánh ✗**: bộ nhận dạng có thể đã nghe ra một từ khác (xem
  *Bạn đã nói:*), hoặc *Khớp cụm từ* quá chặt. Hạ nó xuống một chút, hoặc bật phần kiểm tra nghĩa.
