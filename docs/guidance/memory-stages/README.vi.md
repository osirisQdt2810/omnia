# Memory Stages

## Cách dùng

Memory Stages hỏi thẻ bằng trắc nghiệm, gợi ý hay tự nhớ, theo mức bạn nhớ nó lúc này. Nó dùng được
với mọi [note type](../glossary/README.vi.md#note-type).

Bạn thêm một note type Phrasal Verbs và theo dõi *give up*:

1. **Thêm note type.** *Tools → Omnia* → **Memory Stages**. Gõ một phần tên của nó vào **Tìm note
   type…** rồi nhấn **Thêm**.
   - Bấm vào tên của bất kỳ cài đặt nào trên trang để mở phần trợ giúp của nó.

   ![Trang của Memory Stages: ô tìm note type và nút Thêm](images/01-add.vi.png)
2. **Gán vai trò cho từng card template.** Thẻ bạn gõ *give up* là **Truth (thẻ gõ)**: mức bạn nhớ
   note được đọc từ thẻ này. *Other particles* là **Relation**.
   - **Core**: kiểm tra chính note đó. **Không dùng**: không được tính.
   - Trong **Khung hỏi đáp**, chọn **Field đáp án**: *Phrasal*. Khi đó Memory Stages tự hỏi trong một
     khung dưới thẻ, không cần sửa [template](../glossary/README.vi.md#card-template).
   - Tùy chọn: **Field gợi ý** (gợi ý của riêng bạn) và **Field lựa chọn** (các đáp án sai bạn tự
     viết; nếu không, lấy đáp án của các note khác).

   ![Các vai trò (Truth, Relation), Dạng câu hỏi thẻ hiển thị được, và Khung hỏi đáp với Field đáp án là Phrasal](images/02-roles-overlay.vi.png)
3. **Kiểm tra.** Mỗi thay đổi được lưu ngay khi bạn làm: một thông báo ở cuối cửa sổ cho biết đã
   lưu, kèm **Hoàn tác**. **Kiểm tra note type này** liệt kê những gì trông chưa đúng.
   - Cài đặt không thể chạy (không loại thẻ nào là Truth hay Core, một field mà note type không có)
     sẽ không được lưu: một ghi chú ở đầu trang cho biết lý do. Sửa lại là nó được lưu.
   - Cài đặt chỉ trông chưa ổn vẫn được lưu, và ghi chú đó cho biết cần xem lại gì.

   ![Kiểm tra note type này: Không thấy vấn đề nào](images/03-check.vi.png)
4. **Ngày đầu: chọn một trong bốn.** Thẻ mới được hỏi bằng trắc nghiệm. Chọn sai thì nút chuyển
   đỏ, đáp án đúng chuyển xanh; khoảng một giây sau thẻ lật.
   - Chấm theo lựa chọn của bạn: đúng là Good (Hard nếu quá **Trả lời chậm khi quá**), sai là Again.

   ![Câu hỏi với bốn nút: "take up" đỏ, "give up" xanh](images/04-choice.vi.png)
5. **Sau một thời gian nghỉ: có gợi ý.** Khả năng nhớ của bạn đã xuống dưới 90%: khung hiện
   *Gợi ý g___ u_*. Nhớ lại, nhấn **Xem đáp án**, rồi tự chấm.
   - Dưới **Hỏi có gợi ý từ khả năng nhớ** (75%), thẻ lại được hỏi bằng trắc nghiệm.

   ![Câu hỏi với gợi ý "g___ u_" và nút Xem đáp án](images/05-cued.vi.png)
6. **Khi đã thuộc: tự gõ.** Từ **Tự nhớ ra từ khả năng nhớ** (90%), khung chỉ còn một ô trống. Gõ
   đáp án rồi nhấn `Enter`.
   - Chữ hoa và dấu câu không quan trọng; chính tả thì có. `Enter` ở ô trống nghĩa là "tôi không
     biết": Again.

   ![Câu hỏi với một ô gõ trống và nút Kiểm tra](images/06-produce.vi.png)

Trong lúc đó, *Other particles* vẫn bị khóa ([tạm hoãn](../glossary/README.vi.md#tạm-hoãn)) cho tới khi *give up* đã vững. Mỗi ngày chỉ
mở khóa vài note (**Số từ mở khóa mỗi ngày**), và **Card vừa mở được học trước** trong thẻ mới.

## Lưu ý

- **Dùng cùng Auto Flip:** lựa chọn hoặc [ô gõ](../glossary/README.vi.md#ô-gõ) giữ câu hỏi lại cho tới khi bạn trả lời. Gợi ý thì
  không chờ: đồng hồ của Auto Flip lật nó đi, và không có gì được đo. Câu nói cued bạn tự đánh dấu cần chế độ *Bán tự động*
  của Auto Flip.
- **Các tính năng chấm điểm khác:** Memory Stages chấm sau Typing Accuracy và Voice Answer, còn
  trên thẻ quá hạn Overdue Guard chỉ giữ điểm của nó từ [mức tin cậy](../glossary/README.vi.md#mức-tin-cậy). [Thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm): xem [Grading Status](../grading-status/README.md).
- **Note type có bài kiểm tra riêng** (AnkiVocabulary, Learning Quiz): để **Field đáp án** ở
  *(không chọn)*, nếu không thẻ bị hỏi hai lần.
- [Note type](../glossary/README.vi.md#note-type) **cloze** không có khung hỏi đáp: mỗi thẻ cloze ẩn một phần khác nhau.
- **Relation** gán cho thẻ hỏi đáp án giống thẻ Truth hay Core sẽ làm ẩn thẻ đó: hãy gán **Core**.
- **Trước khi gỡ Omnia, hãy tắt Memory Stages** và chờ vài giây. Nếu không, các thẻ nó đã khóa vẫn
  bị [tạm hoãn](../glossary/README.vi.md#tạm-hoãn).
- **Thẻ bạn tự tạm hoãn** không bao giờ bị đụng tới.
- **Mỗi lần kiểm tra là một bước undo**, tên "Omnia: Memory Stages".
- **[FSRS](../glossary/README.vi.md#fsrs-stability-và-retrievability)** giúp nó chính xác (*Deck options → Advanced → FSRS*). Không có FSRS, [interval](../glossary/README.vi.md#interval) được dùng
  thay.
- **Card template của riêng bạn** cũng có thể đi theo giai đoạn: xem
  [Cho người viết template](templates.md).

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không thẻ nào bị khóa | Kiểm tra [note type](../glossary/README.vi.md#note-type) có trong danh sách, [template](../glossary/README.vi.md#card-template) quan hệ là **Relation**, và Memory Stages đang bật. Thẻ bạn đã học hoặc tự [tạm hoãn](../glossary/README.vi.md#tạm-hoãn) không bao giờ bị khóa. |
| Quá nhiều hoặc quá ít thẻ quan hệ được mở khóa | Đổi **Số từ mở khóa mỗi ngày**, hoặc hai ngưỡng **Mở khóa thẻ quan hệ: …** (bấm vào tên để xem trợ giúp). |
| Một note cứ ở "meaning" dù bạn đã thuộc | Thẻ Truth của nó vừa bị sai, hoặc [stability](../glossary/README.vi.md#fsrs-stability-và-retrievability) còn thấp. Xem nó trong Browser. |
| Thẻ bạn chờ hôm nay không thấy | Hôm nay note đang yếu, nên thẻ quan hệ của nó chờ tới mai. Tìm *is:buried* trong Browser. |
| Thẻ quan hệ đã mở khóa mà không bao giờ hiện | Kiểm tra **Card vừa mở được học trước**. Giới hạn thẻ mới mỗi ngày vẫn áp dụng. |
| Muốn học ngay một thẻ đang bị khóa | Bỏ tạm hoãn nó trong Browser. Memory Stages không khóa lại nó. |
| Khung hỏi đáp không hiện | Kiểm tra **Field đáp án**, **Hiện khung hỏi đáp** và công tắc **Khung** của loại thẻ, và [field](../glossary/README.vi.md#field) đáp án của note không trống. |
| Khung hiện gợi ý thay vì trắc nghiệm | Không đủ ba đáp án sai: điền một **Field lựa chọn**, hoặc thêm note. |
| Câu gõ đúng mà vẫn bị chấm sai | Chỉ chữ trong field đáp án được tính. Thêm cách viết khác vào field, sau dấu `;`. |
| Thẻ cued nói to không có phần nào để đánh dấu | Auto Flip ở chế độ *Tự động* đang tự lật nó. Chuyển Auto Flip sang *Bán tự động*, hoặc tạm dừng nó (`Ctrl+J`). |

## Ở đâu

- *Tools → Omnia* → **Memory Stages**, trong mục **Ôn tập**: công tắc, [note type](../glossary/README.vi.md#note-type), vai trò và các
  ngưỡng.
- **Thuật ngữ**, ở góc trên bên phải trang của nó: mọi thuật ngữ trang dùng.
