# Voice Answer

## Cách dùng

Voice Answer cho bạn nói câu trả lời thay vì gõ. Mặc định, giọng nói được nhận dạng ngay trên máy
tính của bạn.

Bạn học một thẻ luyện nói:

1. **Cài engine nhận dạng giọng nói, mỗi máy một lần.** *Tools → Omnia* → nút ⚙ bên trái mục
   **AI** (**Cài đặt: AI**) → **Runtime cục bộ** → bật **Nhận dạng giọng nói (faster-whisper, chạy
   trên máy)**.
   - Nó tải về khoảng 250 MB. Nếu máy chưa có Python 3.10 trở lên, Omnia tải thêm Python riêng
     (25–70 MB).

   ![Cài đặt AI, Runtime cục bộ: dòng Nhận dạng giọng nói (faster-whisper, chạy trên máy)](images/01-runtime.vi.png)
2. **Bật Voice Answer.** **Model nhận dạng giọng nói** để ở **Mặc định của Omnia**: kích cỡ riêng
   của từng máy, mặc định là `small.en`.
   - Dịch vụ đám mây hoặc omnia-infer cũng được chọn ở đây: xem [Cài đặt AI](../ai-settings/README.md).

   ![Trang của Voice Answer: Phím ghi âm, Model nhận dạng giọng nói và Chế độ](images/02-pane.vi.png)
3. **Gặp thẻ.** Thẻ hỏi *Describe your morning routine.* Field **KeyPhrases** của nó liệt kê các ý
   cần nói, ngăn cách bằng `||`: *wake up || have breakfast || take the bus || listen to a podcast*.
   - Field tên khác? Thêm note type vào **Field theo từng note type** rồi chọn **Field cụm từ
     khóa**, **Field đáp án mẫu** và **Ngôn ngữ** của nó.

   ![Mặt câu hỏi: thanh dưới cùng có Edit, 🎤, 🗣 và nhãn của Grading Status](images/03-question.vi.png)
4. **Nói.** Nhấn `Ctrl+Shift+R` (`Cmd+Shift+R` trên macOS), hoặc nút 🎤 sau **Edit**. Nút chuyển
   đỏ: **Đang ghi âm…**. Nói câu trả lời của bạn.
   - Lần đầu, hệ điều hành có thể hỏi Anki có được dùng micro không: hãy cho phép.
   - Câu trả lời đầu tiên tải model về: khoảng 80 MB (`tiny`) tới 3.1 GB (`large-v3`).

   ![Nút 🎤 ghi "Đang ghi âm…" màu đỏ](images/04-recording.vi.png)
5. **Dừng và xem kết quả.** Nhấn phím tắt lần nữa. Thẻ lật sang: **Bạn đã nói:**,
   *3/4 cụm từ khóa (75%)*, và cụm bị thiếu có dấu ✗.
   - Khi bật **Chấm thẻ nói theo độ bao phủ**, 75% dưới **Good từ** (`0.8`) nhưng trên **Hard từ**
     (`0.5`): nhãn ghi *→ Hard do Voice Answer*.
   - Tắt **Hiện đáp án sau khi chép lời** để xem lại lời của bạn trước khi thẻ lật.

   ![Mặt sau: Bạn đã nói, 3/4 cụm từ khóa (75%), "listen to a podcast" bị thiếu](images/05-result.vi.png)
6. **Kiểm tra một từ bị nghe sai.** Nhấn **🗣 Kiểm tra phát âm** dưới những gì bạn đã nói. Nó cho
   biết từ sai là do bạn hay do model nhận dạng: xem [Pronunciation check](pronunciation-check.md).

   ![Nút 🗣 Kiểm tra phát âm](images/06-pronunciation-button.vi.png)

### Trả lời rảnh tay

1. **Đặt Chế độ thành Tự động (rảnh tay).** Nó nghe khi câu hỏi hiện ra, và dừng khi bạn ngừng nói
   lâu hơn **Kết thúc sau khi ngừng nói** (1.2 giây).

   ![Trang của Voice Answer với Chế độ là Tự động (rảnh tay)](images/07-mode-auto.vi.png)
2. **Cứ nói.** Nút 🎤 ghi **Đang nghe…** với viền nét đứt. Ở phòng ồn, đặt **Độ nhạy** thành
   *Thấp*.
   - Ở thẻ trắc nghiệm, nói số thứ tự, chữ cái hoặc nội dung của lựa chọn.

   ![Nút 🎤 ghi "Đang nghe…" với viền đỏ nét đứt](images/08-listening.vi.png)

## Lưu ý

- **Auto Flip:** ở chế độ *Thủ công*, đồng hồ của nó vẫn chạy khi bạn ghi âm. Tạm dừng bằng
  `Ctrl+J`, hoặc dùng *Tự động (rảnh tay)*, chế độ này giữ Auto Flip lại tới khi bạn trả lời xong.
- **Thẻ gõ** không bao giờ được Voice Answer chấm: lời bạn nói được điền vào ô, và Typing Accuracy
  chấm nó.
- **Memory Stages** đến sau: câu nói cued bạn tự đánh dấu sẽ thay điểm này. Overdue Guard giữ
  nguyên điểm theo độ bao phủ. Thứ tự chấm điểm: xem [Grading Status](../grading-status/README.md).
- **Không có cụm từ khóa** thì không chấm gì. Câu trả lời tiếng Nhật, tiếng Trung hay tiếng Thái
  không có điểm.
- **Engine trên đám mây** nhận bản ghi âm của bạn. Engine trên máy không gửi gì đi.
- **Engine cài theo từng máy.** Bật nó trên mỗi máy; tắt nó đi cũng xóa luôn các model.
- **Cửa sổ hẹp** hoặc **Hide bottom bar during review** của Anki làm ẩn nút 🎤. Chọn một góc ở
  **Vị trí**. Nút 🗣 chỉ nằm trên thanh khi nút 🎤 cũng ở đó.
- **Ở chế độ Tự động, hãy dùng tai nghe:** qua loa ngoài, micro nghe cả audio của thẻ.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *"… chưa được cài — hãy bật nó trong …Runtime cục bộ"* | Bật engine nhận dạng giọng nói (bước 1) trên máy này. |
| *"Không mở được micro"* | Kiểm tra quyền dùng micro của Anki trong hệ điều hành, và micro đã được cắm. |
| *"Không nghe thấy gì"* | Bản ghi âm im lặng hoặc quá nhỏ. Nói gần micro hơn. |
| Không có 🎤 sau **Edit** | Cửa sổ quá hẹp, hoặc thanh đang bị ẩn. Mở rộng cửa sổ, hoặc chọn một góc ở **Vị trí**. Phím tắt vẫn dùng được. |
| Phím tắt không có tác dụng | Một phím khác đang dùng nó; Omnia đã báo tên khi bạn bắt đầu ôn. Chọn **Phím ghi âm** khác. |
| Thẻ tự lật khi bạn đang nói | Auto Flip đang tính giờ ở chế độ *Thủ công*. Tạm dừng nó (`Ctrl+J`) hoặc chuyển **Chế độ** sang *Tự động (rảnh tay)*. |
| *Không có câu trả lời* dù bạn đã nói | Nó không nghe thấy bạn bắt đầu. Đặt **Độ nhạy** thành *Cao*, hoặc tăng **Chờ bạn bắt đầu nói**. |
| Lời bạn nói bị so với sai đoạn chữ | Thêm note type vào **Field theo từng note type** và chọn **Field đáp án mẫu** của nó. |
| Một cụm từ khóa bạn đã nói bị đánh ✗ | Model có thể đã nghe nhầm: mở **Kiểm tra phát âm**. Hoặc hạ **Khớp cụm từ** xuống một chút. |
| Lần chép lời đầu tiên lâu | Model đang được tải về; một cửa sổ tiến trình báo điều đó. Các lần sau chỉ mất vài giây. |

## Ở đâu

- *Tools → Omnia* → **Voice Answer**, trong mục **Ôn tập**: công tắc và các cài đặt.
- *Tools → Omnia* → ⚙ **Cài đặt: AI** → **Runtime cục bộ**: engine nhận dạng giọng nói.
- Trong màn hình ôn: `Ctrl+Shift+R`, hoặc nút 🎤 sau **Edit**.
