# Conversation View

## Cách dùng

Người phỏng vấn hiếm khi dừng ở một câu hỏi: họ hỏi sâu dần, từng bước. Conversation View hiện
cả cuộc hội thoại quanh một thẻ, Q1 → A1 → Q2 → A2 …, và cho bạn luyện nói cả cuộc từ đầu đến
cuối. Nó phục vụ các thẻ câu hỏi được làm bằng **Interview Speaking** trước bản 2.0, mỗi câu hỏi một
[note](../glossary/README.vi.md#note), và các thẻ **Mock**. Một note của bản 2.0 tự chứa cả cuộc trò chuyện, trên
chính các thẻ của nó.

1. **Viết một cuộc hội thoại.** Câu hỏi chính và mỗi câu hỏi sâu hơn sau nó là một note riêng,
   có câu trả lời riêng, và gắn tag giống nhau:

   | Tag | Nghĩa là |
   |---|---|
   | `thread::caching-intro` | cuộc hội thoại mà chúng thuộc về |
   | `thread-step::2` | lượt: số thứ tự câu hỏi của người phỏng vấn |

   Các note có thể nằm ở các deck khác nhau: cuộc hội thoại được tìm theo tag. Một note không
   thuộc cuộc hội thoại nào nhưng có **FollowUps** liệt kê các câu hỏi tiếp theo
   (`Why? || What if it fails?`) cũng có một cuộc hội thoại của riêng nó.
2. **Ôn một thẻ của nó.** Nút 💬 nằm cuối hàng trên cùng của thẻ.

   ![Một thẻ Interview Speaking với nút 💬 ở cuối hàng trên cùng](images/02-button.vi.png)
3. **Bấm 💬.** Bảng liệt kê mọi lượt, câu hỏi và câu trả lời, đến hết. Lượt của thẻ này được tô
   sáng, và ở mặt câu hỏi, câu trả lời của chính nó nằm sau **Xem phần còn lại**. Mỗi lượt có một
   chấm (xám **mới**, vàng **đang học**, xanh **vững**) và **R**, mức bạn nhớ nó lúc này, cùng
   **Mức Hire** hoặc **Mức Strong hire** theo tag của note (`bar::hire`, `bar::strong-hire`). Câu
   hỏi chưa note nào trả lời ghi *Chưa có câu trả lời mẫu*.

   ![Cuộc hội thoại: ba lượt, lượt hai được tô sáng, câu trả lời của nó nằm sau Xem phần còn lại](images/03-panel.vi.png)
4. **Theo một chủ đề.** Khi Study Path của **Interview Prep** đang bật, mỗi lượt hiện các chip
   chủ đề; bấm một chip để mở khung Interview Prep ở chủ đề đó. Lượt mà Study Path còn giữ thì mờ
   đi, kèm 🔒 và lý do (*Mở khi các chủ đề của nó đã học xong: caching (thêm 3 thẻ vững)*), câu
   trả lời vẫn hiện; **Mở deck Learn** mở các bài học của chủ đề đó trong Browse.

   ![Một lượt đang khóa, mờ đi, kèm lý do và Mở deck Learn](images/04-locked.vi.png)
5. **Luyện cả cuộc hội thoại.** Bấm **▶ Luyện cả cuộc hội thoại**. Người phỏng vấn hỏi câu đầu
   tiên; bạn trả lời thành tiếng. [Voice Answer](../voice-answer/README.vi.md) nghe và dừng khi bạn
   ngừng nói (hoặc bấm **Tôi nói xong**), hiện những gì bạn nói và các cụm từ khóa bạn bỏ sót, rồi
   câu hỏi tiếp theo hiện ra. Cuối cùng, **Kết quả** liệt kê các cụm từ khóa bỏ sót và các lần bắt
   đầu chậm (hơn 5 giây mới nói) của từng lượt. Không chấm điểm, và lịch ôn của thẻ nào cũng
   không đổi.

   ![Đang luyện: câu hỏi, những gì bạn nói, các cụm từ khóa bỏ sót, câu hỏi tiếp theo](images/05-practise.vi.png)
6. **Một buổi phỏng vấn thử.** Ở thẻ Mock, 💬 hiện tình huống, rubric của nó với mỗi ý một ô để
   đánh dấu sau khi bạn trả lời (có đếm, không lưu), và các câu vặn lại: những câu hỏi sâu hơn
   trong cuộc hội thoại của nó, mỗi câu kèm câu trả lời mẫu.

   ![Một buổi phỏng vấn thử: tình huống, rubric để đánh dấu, các câu vặn lại](images/06-mock.vi.png)
7. **Đóng nó** bằng ✕, phím Esc, hoặc bấm ra ngoài bảng.

### Cài đặt

Chúng nằm ở **Tính năng → Conversation View**, mỗi cài đặt có một ⓘ:

- **Hiện những gì sau thẻ này** (bật): cả cuộc hội thoại hiện ngay. Tắt: các lượt sau thẻ này
  nằm sau **Xem phần còn lại**.
- **Ẩn câu trả lời của các lượt tôi chưa tới** (tắt): câu trả lời của các lượt bạn chưa học (còn
  mới, hoặc Study Path đang giữ) nằm sau **Xem phần còn lại**; câu hỏi vẫn hiện.
- **Nút 💬 nằm ở đâu**: trong thẻ (chỗ cuối hàng trên cùng), hoặc một góc.
- Theo từng note type: **Field chứa câu hỏi** (Prompt), **Field chứa câu trả lời của bạn**
  (Answer), **Field chứa câu hỏi tiếp theo** (FollowUps), **Field cụm từ khóa** (KeyPhrases),
  **Field đánh dấu buổi phỏng vấn thử** (MockCard) và **Field chứa rubric** (Back).

![Tính năng, Conversation View: Interview Speaking trong danh sách, cùng các field của nó](images/01-features.vi.png)

### Thêm nó cho note type của một mẫu khác

1. **Gõ note type vào Thêm note type…** dưới danh sách trong **Tính năng**, rồi chọn nó. Ở đó chỉ
   có note type của các mẫu đã cài.
2. **Chọn các field của nó** ở bên phải. Nút có tác dụng từ thẻ tiếp theo.

## Lưu ý

- **Xem phần còn lại để lộ câu trả lời của thẻ này** ở mặt câu hỏi. Hãy thử trả lời trước.
- **Một câu trả lời dài chia ra nhiều note** (`thread-part::1`, `thread-part::2` trên các note của
  một lượt) được liệt kê từng phần; note của lượt đó mà không có tag phần là một biến thể để
  luyện và không được liệt kê, nhưng thẻ của nó vẫn hiện nút.
- **Các lượt theo thứ tự số:** 2 đứng trước 10, và 02 cũng là 2.
- **Luyện nói cần Voice Answer** để nghe. Khi nó tắt, bạn tự xem câu trả lời mẫu và đánh dấu
  các cụm từ khóa bạn đã nói.
- **Field hiện dưới dạng chữ thường.** Định dạng, ảnh và âm thanh bị bỏ qua.
- **Các góc:** nếu Grading Status hoặc Voice Answer cũng nằm ở một góc, hãy cho mỗi cái một góc
  riêng.
- **Card template của riêng bạn** có thể chừa chỗ cho nút: thêm
  `<span class="omnia-slot" data-omnia="thread_view"></span>` ở chỗ nút nên nằm.

## Khi có gì đó không ổn

| Bạn thấy | Cách xử lý |
|---|---|
| Không có nút 💬 | Kiểm tra tính năng đang bật cho [note type](../glossary/README.vi.md#note-type), và note có tag `thread::` hoặc có **FollowUps**. Rồi chuyển sang thẻ tiếp theo |
| *Chưa có gì để hiện…* | Chưa note nào của cuộc hội thoại có tag lượt. Thêm `thread-step::1`, `thread-step::2`… |
| Một note không có trong bảng | Nó không có tag lượt, có lượt không phải là số, hoặc lượt của nó có tag phần mà nó thì không |
| Câu hỏi hoặc câu trả lời trống | Note type dùng tên [field](../glossary/README.vi.md#field) khác. Chọn chúng trong **Tính năng** |
| Chấm không có màu, không có chip, không có 🔒 | Study Path đang tắt: khi đó chấm chỉ cho biết mới hay đang học |
| **Luyện** bảo bạn đánh dấu | Voice Answer đang tắt. Bật nó để trả lời thành tiếng |
| Note của cuộc hội thoại khác xuất hiện | Chúng dùng chung tag cuộc hội thoại. Hãy đặt tên riêng cho mỗi cuộc hội thoại |
| *Note này không còn nữa.* | Note đã bị xóa. Chuyển sang thẻ tiếp theo |

## Ở đâu

- Tools → Omnia → **Tính năng** (bên phải **Mẫu & cách học**) → **Conversation View**.
  Trang của mỗi mẫu dùng nó có một nút mở thẳng tới đây.
