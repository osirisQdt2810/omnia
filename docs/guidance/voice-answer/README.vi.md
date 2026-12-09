# Voice Answer

## Cách dùng

Voice Answer cho bạn nói câu trả lời thay vì gõ. Nhận dạng giọng nói luôn qua mạng — một key trên
mạng hoặc một [endpoint](../glossary/README.vi.md#endpoint) của riêng bạn — và chưa có lựa chọn nào cho tới khi bạn chọn.

Bạn học một thẻ luyện nói:

1. **Thiết lập nhận dạng giọng nói, một lần.** *Tools → Omnia* → nút ⚙ bên trái mục **AI** (**Cài
   đặt: AI**) → **Giọng nói** → chọn một **[Nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp)** (OpenAI, Groq, hoặc [omnia-infer](../glossary/README.vi.md#omnia-infer)
   của riêng bạn) và nhập key của nó ở **🔑 Key**: xem [Cài đặt AI](../ai-settings/README.md).
2. **Bật Voice Answer.** **Model giọng nói** để ở **[Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia)**, trừ khi bạn cho
   nó model riêng ở **Model**.

   ![Trang của Voice Answer: Phím ghi âm, Model giọng nói và Chế độ](images/02-pane.vi.png)
3. **Gặp thẻ.** Thẻ hỏi *Describe your morning routine.* [Field](../glossary/README.vi.md#field) **KeyPhrases** của nó liệt kê các ý
   cần nói, ngăn cách bằng `||`: *wake up || have breakfast || take the bus || listen to a podcast*.
   - Field tên khác? Thêm [note type](../glossary/README.vi.md#note-type) vào **Field theo từng note type** rồi chọn **Field cụm từ
     khóa**, **Field đáp án mẫu** và **Ngôn ngữ** của nó.

   ![Mặt câu hỏi: thanh dưới cùng có Edit, 🎤, 🗣 và nhãn của Grading Status](images/03-question.vi.png)
4. **Nói.** Nhấn `Ctrl+Shift+R` (`Cmd+Shift+R` trên macOS), hoặc nút 🎤 sau **Edit**. Nút chuyển
   đỏ: **Đang ghi âm…**. Nói câu trả lời của bạn.
   - Lần đầu, hệ điều hành có thể hỏi Anki có được dùng micro không: hãy cho phép.
   - Với omnia-infer của riêng bạn, hãy cài model giọng nói trên thẻ của nó trong **🔑 Key** trước
     (lúc đó [trọng số](../glossary/README.vi.md#trọng-số) được tải), để câu trả lời đầu không phải chờ tải.

   ![Nút 🎤 ghi "Đang ghi âm…" màu đỏ](images/04-recording.vi.png)
5. **Dừng và xem kết quả.** Nhấn phím tắt lần nữa. Thẻ lật sang: **Bạn đã nói:**,
   *3/4 cụm từ khóa (75%)*, và cụm bị thiếu có dấu ✗.
   - Khi bật **Chấm thẻ nói theo độ bao phủ**, thanh **Các dải điểm** chấm điểm theo tỷ lệ cụm từ
     khóa bạn đã nói, không phải một model AI: Again dưới **Hard từ** (50%), Hard từ mốc đó, Good
     từ **Good từ** (80%), Easy từ **Easy từ** (95%). Dải nào cũng luôn chấm điểm; kéo một mốc để
     dời nó. 75% nằm trong dải Hard: nhãn ghi *→ Hard do Voice Answer*.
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
- **Memory Stages** đến sau: câu nói cue bạn tự đánh dấu nhường cho điểm này. Trên thẻ quá
  hạn, Overdue Guard chỉ giữ điểm theo [độ bao phủ](terms.vi.md#độ-bao-phủ) từ [mức tin cậy](../glossary/README.vi.md#mức-tin-cậy) của nó. [Thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm): xem [Grading Status](../grading-status/README.md).
- **Không có cụm từ khóa** thì không chấm gì. Câu trả lời tiếng Nhật, tiếng Trung hay tiếng Thái
  không có điểm.
- **Bản ghi âm được gửi tới nhà cung cấp nhận dạng giọng nói bạn chọn:** dịch vụ trên mạng, hoặc
  [endpoint](../glossary/README.vi.md#endpoint) của riêng bạn (trên máy này, [omnia-infer](../glossary/README.vi.md#omnia-infer) giữ nó ở đây).
- **Kiểm tra nghĩa cần một model nhúng câu (sentence embedding):** bật **Kiểm tra cả nghĩa**, rồi chọn
  model ở **Model nhúng câu (sentence embedding)** ngay bên dưới ([mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia) cho tới khi bạn chọn). Danh
  sách gồm các model đã cài trên [endpoint](../glossary/README.vi.md#endpoint) của bạn: hãy cài một model trên thẻ của endpoint trong **🔑 Key** trước.
- **Endpoint và key thuộc từng máy.** Thêm chúng trên mỗi máy bạn ôn bài.
- **Cửa sổ hẹp** hoặc **Hide bottom bar during review** của Anki làm ẩn nút 🎤. Chọn một góc ở
  **Vị trí**. Nút 🗣 chỉ nằm trên thanh khi nút 🎤 cũng ở đó.
- **Ở chế độ Tự động, hãy dùng tai nghe:** qua loa ngoài, micro nghe cả audio của thẻ.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *"… giờ chạy trong omnia-infer: hãy cài nó …"* | Một lựa chọn từ bản cũ trỏ tới engine cục bộ đã bị xóa. Hãy chọn một model nhận dạng giọng nói (bước 1). |
| *"Chưa chọn model nhúng câu (sentence embedding)"* | Chọn một model ở **Model nhúng câu (sentence embedding)**, ngay bên dưới **Kiểm tra cả nghĩa** trong trang Voice Answer. Danh sách trống? Hãy cài một model trên thẻ [endpoint](../glossary/README.vi.md#endpoint) [omnia-infer](../glossary/README.vi.md#omnia-infer) của bạn trong **🔑 Key**. Hoặc tắt kiểm tra nghĩa. |
| *"Không mở được micro"* | Kiểm tra quyền dùng micro của Anki trong hệ điều hành, và micro đã được cắm. |
| *"Không nghe thấy gì"* | Bản ghi âm im lặng hoặc quá nhỏ. Nói gần micro hơn. |
| Không có 🎤 sau **Edit** | Cửa sổ quá hẹp, hoặc thanh đang bị ẩn. Mở rộng cửa sổ, hoặc chọn một góc ở **Vị trí**. Phím tắt vẫn dùng được. |
| Phím tắt không có tác dụng | Một phím khác đang dùng nó; Omnia đã báo tên khi bạn bắt đầu ôn. Chọn **Phím ghi âm** khác. |
| Thẻ tự lật khi bạn đang nói | Auto Flip đang tính giờ ở chế độ *Thủ công*. Tạm dừng nó (`Ctrl+J`) hoặc chuyển **Chế độ** sang *Tự động (rảnh tay)*. |
| *Không có câu trả lời* dù bạn đã nói | Nó không nghe thấy bạn bắt đầu. Đặt **Độ nhạy** thành *Cao*, hoặc tăng **Chờ bạn bắt đầu nói**. |
| Lời bạn nói bị so với sai đoạn chữ | Thêm [note type](../glossary/README.vi.md#note-type) vào **Field theo từng note type** và chọn **Field đáp án mẫu** của nó. |
| Một [cụm từ khóa](../glossary/README.vi.md#cụm-từ-khóa) bạn đã nói bị đánh ✗ | Model có thể đã nghe nhầm: mở **Kiểm tra phát âm**. Hoặc hạ **Khớp cụm từ** xuống một chút. |
| Lần chép lời đầu tiên lâu | Server của bạn đang nạp model. Các lần sau chỉ mất vài giây. |

## Ở đâu

- *Tools → Omnia* → **Voice Answer**, trong mục **Ôn tập**: công tắc và các cài đặt.
- **Note type** cạnh **Hướng dẫn**: việc chấm [riêng của một note type](../glossary/README.vi.md#cài-đặt-theo-note-type);
  field đáp án vẫn ở **Field theo từng note type**.
- *Tools → Omnia* → ⚙ **Cài đặt: AI** → **Giọng nói**: model giọng nói [mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia); **🔑 Key**: các [endpoint](../glossary/README.vi.md#endpoint) và model của chúng.
- Trong màn hình ôn: `Ctrl+Shift+R`, hoặc nút 🎤 sau **Edit**.
- [Thuật ngữ của Voice Answer](terms.vi.md): các từ chỉ nó dùng; các từ dùng chung nằm trong
  [bảng thuật ngữ](../glossary/README.vi.md).
