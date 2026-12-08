# Memory Stages

## Cách dùng

Memory Stages hỏi mỗi thẻ bằng trắc nghiệm, gợi ý hay tự nhớ, theo mức bạn nhớ nó ngay lúc này:
bốn lựa chọn khi khả năng nhớ dưới 75%, một gợi ý tới 90%, một ô gõ từ 90%. Thẻ bắt đầu lung lay sẽ
tự quay về câu hỏi dễ hơn. Nó dùng được với mọi [note type](../glossary/README.vi.md#note-type) bạn thêm vào.

Với mỗi note type, bạn đặt hai thứ riêng biệt:

| Bạn đặt gì | Nó là gì | Ví dụ |
|---|---|---|
| **Một vai trò cho mỗi card template** | [card template](../glossary/README.vi.md#card-template) đó dùng để làm gì. Vai trò không phải là field: note type của bạn không cần field nào tên Core hay Truth. | *Meaning → Word* là **Truth** |
| **Các field của khung hỏi đáp** (không bắt buộc) | [field](../glossary/README.vi.md#field) nào **của bạn** chứa đáp án, và gợi ý hay đáp án sai nếu bạn có. Khi đó Memory Stages tự hỏi trong một khung dưới thẻ. | **Field đáp án**: *Word* |

Bạn thiết lập một note type từ vựng đơn giản, *Vocab*, có các field *Word*, *Meaning* và *Synonym*,
và hai card template: *Meaning → Word* (mặt trước `{{Meaning}}`) và *Synonym*. Bạn theo dõi từ
*resilient*:

1. **Thêm note type.** *Tools → Omnia* → **Memory Stages**. Gõ một phần tên của nó vào **Tìm note
   type…** rồi nhấn **Thêm**. Bấm vào tên của bất kỳ cài đặt nào trên trang để mở phần trợ giúp.

   ![Trang của Memory Stages: ô tìm note type và nút Thêm](images/01-add.vi.png)
2. **Gán vai trò cho từng card template.** *Meaning → Word* hỏi chính từ đó: đặt nó là **Truth
   (thẻ gõ)**, thẻ mà mức bạn nhớ note được đọc từ đó. *Synonym* hỏi về các từ liên quan: đặt nó là
   **Relation**. Mỗi vai trò cần gì: [Thiết lập một note type](setup.vi.md).

   ![Card template và vai trò: Meaning → Word là Truth, Synonym là Relation](images/02-roles.vi.png)
3. **Chọn field đáp án.** Trong **Khung hỏi đáp**, đặt **Field đáp án** là *Word*. Tạm để các ô
   khác ở *(không chọn…)*: mỗi ô ghi trong ngoặc nó làm gì khi không có field.

   ![Khung hỏi đáp với Field đáp án là Word, các ô khác ở (không chọn…)](images/03-overlay.vi.png)
4. **Đọc phần kiểm tra.** Mỗi thay đổi được lưu ngay khi bạn làm, kèm **Hoàn tác** trong thông báo
   cho biết đã lưu. **Kiểm tra note type này** cho biết những gì trông chưa đúng; ở đây nó ghi
   *Không thấy vấn đề nào.*
   - Thiết lập không chạy được thì không được lưu: ghi chú dưới phần đầu trang nói vì sao
     (*Chưa lưu — …*). Sửa lại, nó sẽ được lưu.
   - Thiết lập chỉ trông chưa ổn thì vẫn được lưu, và ghi chú nói cần xem gì.

   ![Kiểm tra note type này: Không thấy vấn đề nào](images/04-check.vi.png)
5. **Ngày đầu: chọn một trong bốn.** Thẻ mới hỏi bằng trắc nghiệm: *Word* và từ của ba note khác.
   Chọn sai thì nút chuyển đỏ, đáp án đúng chuyển xanh; khoảng một giây sau thẻ lật. Đúng là Good
   (Hard nếu quá **Trả lời chậm khi quá**, 60 giây), sai là Again.

   ![Câu hỏi với bốn nút: lựa chọn sai màu đỏ, "resilient" màu xanh](images/05-choice.vi.png)
6. **Vài lần ôn sau: có gợi ý.** Khả năng nhớ của bạn từ 75% tới 90% (**Hỏi có gợi ý từ khả năng
   nhớ**): khung hiện các chữ cái đầu, *r________*. Nhớ lại, nhấn **Xem đáp án**, rồi tự chấm.

   ![Câu hỏi với gợi ý "r________" và nút Xem đáp án](images/06-cued.vi.png)
7. **Khi đã thuộc: tự gõ.** Từ 90% (**Tự nhớ ra từ khả năng nhớ**), khung chỉ còn một ô trống. Gõ
   từ rồi nhấn `Enter`. Chữ hoa và dấu câu không quan trọng; chính tả thì có. `Enter` ở ô trống
   nghĩa là "tôi không biết": Again.

   ![Câu hỏi với một ô gõ trống và nút Kiểm tra](images/07-produce.vi.png)

### Một thẻ qua các tuần

| Khi nào (lần nào cũng Good) | Khả năng nhớ | Khung hỏi | Bạn |
|---|---|---|---|
| Ngày 1, và khi đang học | thẻ mới | bốn lựa chọn | bấm một |
| Các lần ôn đầu | 75% tới 90% | một gợi ý | nhớ lại, **Xem đáp án**, tự chấm |
| Các lần ôn sau | từ 90% | một ô gõ | gõ từ, `Enter` |
| Sau kỳ nghỉ | dưới 75% | lại bốn lựa chọn | bấm một |

Vào ngày đến hạn, thẻ ở quanh 90%. Một lần Again đưa các lựa chọn trở lại tới khi học lại xong.
Memory Stages còn báo cho card template một [giai đoạn](terms.vi.md#giai-đoạn): *meaning* lúc đầu, *usage* từ khi
[stability](../glossary/README.vi.md#fsrs-stability-và-retrievability) đạt 4 ngày và 80%, *transfer*
từ 21 ngày và 85%. Template của riêng bạn có thể đi theo nó ([Cho người viết template](templates.vi.md)).

Thẻ **Relation** của note bị [tạm hoãn](../glossary/README.vi.md#tạm-hoãn) tới khi thẻ Truth đạt 21
ngày và 85%. Sau đó mỗi ngày vài note được mở khóa (**Số từ mở khóa mỗi ngày**, 10), và **Card vừa
mở được học trước** trong thẻ mới. Vào ngày note lung lay (dưới 80%, hoặc vừa sai hôm nay), các thẻ
quan hệ của nó chờ tới ngày mai.

## Lưu ý

- **Dùng cùng Auto Flip:** lựa chọn hoặc [ô gõ](../glossary/README.vi.md#ô-gõ) giữ câu hỏi lại cho
  tới khi bạn trả lời. Gợi ý thì không chờ: đồng hồ của Auto Flip lật nó đi, và không có gì được
  [đo](../glossary/README.vi.md#điểm-đã-đo). Câu nói cued bạn tự đánh dấu cần chế độ *Bán tự động*
  của Auto Flip.
- **Các tính năng chấm điểm khác:** Memory Stages chấm sau Typing Accuracy và Voice Answer, còn
  trên thẻ quá hạn Overdue Guard chỉ giữ điểm của nó từ [mức tin cậy](../glossary/README.vi.md#mức-tin-cậy).
  [Thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm): xem [Grading Status](../grading-status/README.md).
- **Note type có bài kiểm tra riêng** (AnkiVocabulary, Learning Quiz): để **Field đáp án** ở
  *(không chọn)*, nếu không thẻ bị hỏi hai lần.
- [Note type](../glossary/README.vi.md#note-type) **cloze** không có khung hỏi đáp: mỗi thẻ cloze
  ẩn một phần khác nhau.
- **Relation** gán cho thẻ hỏi đáp án giống thẻ Truth hay Core sẽ làm ẩn thẻ đó: hãy gán **Core**.
- **Trước khi gỡ Omnia, hãy tắt Memory Stages** và chờ vài giây. Nếu không, các thẻ nó đã khóa vẫn
  bị [tạm hoãn](../glossary/README.vi.md#tạm-hoãn).
- **Thẻ bạn tự tạm hoãn** không bao giờ bị đụng tới.
- **[FSRS](../glossary/README.vi.md#fsrs-stability-và-retrievability)** làm nó chính xác (*Deck
  options → Advanced → FSRS*). Không có FSRS, [interval](../glossary/README.vi.md#interval) được dùng thay.
- **Card template của riêng bạn** cũng có thể đi theo giai đoạn: xem [Cho người viết template](templates.vi.md).

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Trang không lưu: *Chưa lưu — …* | Phần kiểm tra thấy một lỗi làm thiết lập không chạy được. Cách sửa ở [Thiết lập một note type](setup.vi.md#khi-có-gì-đó-không-đúng). |
| Không có thẻ nào bị khóa | Kiểm tra [note type](../glossary/README.vi.md#note-type) có trong danh sách, các [template](../glossary/README.vi.md#card-template) quan hệ là **Relation**, và Memory Stages đang bật. Thẻ bạn đã học hoặc đã [tạm hoãn](../glossary/README.vi.md#tạm-hoãn) không bao giờ bị khóa. |
| Quá nhiều hoặc quá ít thẻ quan hệ được mở | Đổi **Số từ mở khóa mỗi ngày**, hoặc hai ngưỡng **Mở khóa thẻ quan hệ: …** (bấm vào tên để xem trợ giúp). |
| Một note cứ ở "meaning" dù bạn đã biết | Thẻ Truth của nó vừa bị sai gần đây, hoặc [stability](../glossary/README.vi.md#fsrs-stability-và-retrievability) của nó còn thấp. Xem nó trong Browser. |
| Thẻ bạn mong đợi hôm nay bị thiếu | Hôm nay note đang lung lay, nên các thẻ quan hệ của nó chờ tới ngày mai. Tìm *is:buried* trong Browser. |
| Thẻ quan hệ đã mở mà không bao giờ xuất hiện | Kiểm tra **Card vừa mở được học trước**. Giới hạn thẻ mới mỗi ngày vẫn áp dụng. |
| Một thẻ bị khóa mà bạn muốn học ngay | Bỏ tạm hoãn nó trong Browser. Memory Stages không tạm hoãn nó lại. |
| Khung hỏi đáp không hiện | Kiểm tra **Field đáp án**, **Hiện khung hỏi đáp** và công tắc **Khung** của loại thẻ, và [field](../glossary/README.vi.md#field) đáp án của note không trống. |
| Khung đưa gợi ý thay vì lựa chọn | Không đủ ba đáp án sai: điền **Field lựa chọn**, hoặc thêm note. |
| Đáp án gõ bị chấm sai dù đúng | Chỉ chữ trong field đáp án được tính. Thêm cách viết khác vào field, sau dấu `;`. |

## Ở đâu

- *Tools → Omnia* → **Memory Stages**, trong mục **Reviewing**: công tắc, [note type](../glossary/README.vi.md#note-type), vai trò và
  các ngưỡng.
- [Thiết lập một note type](setup.vi.md): mỗi vai trò và field cần gì, và phần kiểm tra nói gì.
- [Thuật ngữ của Memory Stages](terms.vi.md): mọi từ nó dùng (vai trò, giai đoạn, dạng câu hỏi,
  khung hỏi đáp, việc khóa thẻ). Nút **Thuật ngữ**, ở góc trên bên phải trang của nó, mở chúng với
  nút quay lại trang. Những từ nó dùng chung với Anki và các tính năng khác nằm trong
  [bảng thuật ngữ](../glossary/README.vi.md) chung.
