# Memory Stages

## Cách dùng

Memory Stages hỏi mỗi thẻ theo mức bạn nhớ nó, mỗi lần thẻ hiện ra: **choice** (bốn lựa chọn) khi
thẻ còn mới hoặc chưa chắc, **cue** (đáp án bị che bớt chữ) ở giữa, và **gõ** (không trợ giúp) khi
bạn đã nhớ lâu. Nó đọc [stability và retrievability](../glossary/README.vi.md#fsrs-stability-và-retrievability)
của chính thẻ, nên sau một thời gian nghỉ câu hỏi dễ hơn tự quay lại. Một thẻ cũng có thể chờ, bị
khóa, cho tới khi một thẻ khác cùng [note](../glossary/README.vi.md#note) đã vững. Dùng được với mọi
[note type](../glossary/README.vi.md#note-type), và không bao giờ sửa
[card template](../glossary/README.vi.md#card-template) của bạn.

Bạn đi theo một note type nhỏ, *Basic+Example*, với các field *Front*, *Back* và *Example*. **Card
1** hiện từ, mặt sau là nghĩa; **Card 2** hiện nghĩa và hỏi từ. Bạn muốn Card 2 hỏi *Front*, đôi
khi từ câu ví dụ, và chỉ mở khi Card 1 đã nhớ chắc.

1. **Thêm note type.** *Tools → Omnia* → **Memory Stages**. Gõ một phần tên vào **Tìm note type…**
   rồi bấm **Thêm**. Mỗi thay đổi được lưu ngay, kèm **Undo** trong thông báo. Bấm tên một cài đặt
   để xem giải thích.

   ![Trang Memory Stages: ô tìm note type và nút Thêm](images/01-add.vi.png)
2. **Đọc các ngưỡng.** Mỗi loại một dòng (S: stability, R: khả năng nhớ): **Choice** khi khả
   năng nhớ dưới mốc (mặc định 70%); **Gõ** từ S ≥ 7 ngày · R ≥ 85%; **cue** ở giữa. **Phạt
   cue** gấp gọn bên dưới. Trong **Mở khóa**: **Vững** từ S ≥ 21 ngày · R ≥ 85%, **Số note mở
   mỗi ngày**, cùng **Tạm giữ dưới** và **Thẻ vừa mở lên trước** (mọi note type). **Nói đáp án
   ở choice: phạt** (mọi note type, mặc định 0%) là phần bị trừ khi bạn nói đáp án ở choice thay
   vì bấm.

   ![Các ngưỡng, mỗi loại một dòng, và nhóm Mở khóa](images/02-thresholds.vi.png)
3. **Thiết lập Card 2.** Dưới các ngưỡng, mỗi card template có một thẻ chọn; bấm **Card 2**. Các
   cài đặt của nó chia thành nhóm. Ở **Cách hỏi**, đặt **Field câu trả lời** là *Front*; giữ
   **Lựa chọn lấy từ** và **Gợi ý** như mặc định. Ở **Đổi ở mức gõ**, bấm **+ Thêm** cạnh **Mặt
   trước: hỏi từ**, chọn *Back* → *Example*; giữ **Tỉ lệ đổi** 70% và **che đáp án**. **Nâng
   cao** (đang thu gọn) chứa cách chọn các phương án sai của choice. Card 1 tự nó không hỏi gì:
   để **Field câu trả lời** là *(không)*. Ảnh chụp Card 2 khi đã làm xong cả bước sau (**Mở
   sau** *Card 1*).

   ![Thẻ chọn Card 2 đã thiết lập: Cách hỏi, Đổi ở mức gõ, Mở khóa (Mở sau Card 1), Nâng cao](images/03-template-tabs.vi.png)
4. **Mở Card 2 sau Card 1.** Trong thẻ chọn Card 2, ở **Mở khóa**, đặt **Mở sau** là *Card 1*.
   Thẻ chọn của nó giờ hiện 🔒, và dòng dưới các thẻ chọn ghi *🔒 Mở khi Card 1 vững*, kèm chuỗi
   *Card 1 → Card 2*; thẻ chọn Card 1 hiện ● (luôn mở). Khi một số note đã mở Card 2, thẻ chọn
   của nó hiện 🔓 và số note đã mở (*3/40*); để con trỏ trên một thẻ chọn để xem đủ trạng thái.
   Thẻ chọn có chấm đỏ đang có lỗi khiến thay đổi không được lưu.

   ![Các thẻ chọn: Card 1 luôn mở, Card 2 mở khi Card 1 vững](images/04-unlock-chain.vi.png)
5. **Đọc phần kiểm tra.** Dòng dưới tên note type ghi *✓ không có lỗi*. Lỗi của một cặp hiện bằng
   chữ nhỏ ngay dưới cặp đó, trong thẻ chọn của nó; các lỗi khác vẫn ở dưới tên. Thiết lập không
   dùng được hiện màu đỏ và không được lưu: cho Card 2 hỏi từ *Front*, chính đáp án của nó, là một
   ví dụ.

   ![Kiểm tra màu đỏ: dạng gõ không thể hỏi từ Front, chính là field đáp án](images/05-check-blocking.vi.png)
6. **Thẻ mới: chọn trong bốn.** Khi Card 2 mở, các lượt ôn đầu hiện bốn từ dưới thẻ và ẩn ô gõ.
   Một cú bấm lật thẻ, và phần **Chọn** của Answer Grading chấm nó: đúng là **Good** (Hard khi chậm
   hơn giới hạn chậm), sai là **Again**.

   ![Card 2 dạng choice: bốn từ, ô gõ bị ẩn](images/06-choice.vi.png)
7. **Vài lượt sau: cue.** Từ hiện ra với vài chữ bị che, chẳng hạn `r e _ i _ _ e _ t` (điền chỗ
   trống), kèm ô để trả lời ngay trên dòng gợi ý. Gõ cả từ vào đó rồi bấm Enter; Answer Grading
   chấm, trừ [phạt cue](terms.vi.md#phạt-cue) (phần trừ điểm trợ giúp của nó).

   ![Card 2 dạng cue: ô nằm trên dòng gợi ý](images/07-cue.vi.png)
8. **Khi đã nhớ: tự gõ.** Không gợi ý; gõ từ ra.

   ![Card 2 ở dạng gõ: chỉ có ô gõ](images/08-type.vi.png)
9. **Thỉnh thoảng từ câu ví dụ.** Khoảng 7/10 lượt, dạng gõ hỏi từ *Example* với từ bị che:
   *She was _________ after the loss.*

   ![Card 2 hỏi từ Example, từ bị che](images/09-type-swap.vi.png)
10. **Bị khóa tới lúc đó.** Tới khi Card 1 của một note vững, Card 2 của note đó vẫn
    [tạm hoãn](../glossary/README.vi.md#tạm-hoãn) trong Browser. Mỗi ngày mở tối đa **Số note mở
    mỗi ngày** (mặc định 10), mạnh nhất trước.

    ![Browser: Card 2 của năm note đang tạm hoãn](images/10-locked-browser.png)
11. **Xem thẻ được chấm thế nào.** Ở mặt đáp án, bảng chi tiết của Grading Status ghi bộ chấm và
    phần cue làm mất: *Chấm bởi Answer Grading (câu trả lời gõ)* và *Trừ điểm trợ giúp: 5%*.

    ![Grading Status ở một cue: chấm bởi Answer Grading, trừ điểm trợ giúp 5%](images/11-grading-status.vi.png)
12. **Xem trước lộ trình.** Trong thẻ chọn Card 2, bấm **Xem trước**. Một trang phủ lên phần cài
    đặt và hiện một thẻ ngẫu nhiên của bạn đúng như khi ôn, bắt đầu như thẻ mới. Đáp án của nó ở
    trên cùng; thanh bên dưới ghi lượt ôn, ngày, S và R (*thẻ mới* ở lượt ôn đầu, khi chưa có cả
    hai), dạng hỏi và mỗi mặt hiện gì, và dòng dưới nữa ghi vì sao (*Thẻ mới → choice*).

    ![Lượt ôn đầu của lộ trình: thẻ mới, hỏi dạng choice](images/12-journey-choice.vi.png)
13. **Trả lời thẻ.** Bấm **Lật thẻ** (lựa chọn hay chữ bạn gõ hiện đúng hay sai; không có gì
    được chấm hay ôn), rồi một trong **Again**, **Hard**, **Good**, **Easy** dưới thẻ, hoặc phím 1–4,
    như trong Anki. Mỗi nút ghi câu trả lời đó bắt thẻ chờ bao lâu, theo cài đặt FSRS của deck.
    Lượt ôn kế là lượt mà câu trả lời của bạn dẫn tới, và một dòng ghi nó đã làm gì: *Good → S =
    2.3 ngày → lên cue*. Trả lời Good: các bước học, một lượt ôn vài ngày sau (*S < 7 ngày →
    cue*), rồi dạng gõ, đôi khi có đổi field.

    ![Lượt ôn 3, sau hai ngày: cue, vì S dưới 7 ngày](images/13-journey-cue.vi.png)
14. **Thử quên, rồi note khác.** **Again** ở một lượt ôn đưa thẻ về choice trong lúc học lại
    (*Again → S = 1.5 ngày → lùi về choice*); chỉ Again mới hạ dạng hỏi. Thanh ghi *vững* khi thẻ đủ
    vững để mở thẻ kế trong chuỗi. **↶ Hoàn tác** (hoặc Ctrl+Z) rút lại câu trả lời vừa rồi.
    **Note khác** bắt đầu lộ trình của một note ngẫu nhiên khác (**Bắt đầu lại** xem lại note này
    khi nó là thẻ duy nhất của template). **← Quay lại** (hoặc Esc) đưa phần cài đặt về như lúc
    bạn rời đi.

    ![Lượt ôn 4: dạng gõ, hỏi từ câu ví dụ; mặt sau có bốn nút chấm](images/14-journey-swap.vi.png)

Câu trả lời được chấm thế nào:

| Bạn trả lời bằng | Được chấm |
|---|---|
| Bấm một lựa chọn (choice) | Theo phần **Chọn** của Answer Grading: đúng **Good** (Hard khi chậm), sai **Again**. Không bao giờ Easy. |
| Gõ (cue hoặc gõ) | Theo phần **Gõ** của Answer Grading; ở cue, điểm bị trừ phần phạt trước, nên cue chỉ được **Easy** khi **Easy từ** dưới 100% và bạn gõ gần như hoàn hảo. |
| Nói ([Voice Answer](../voice-answer/README.vi.md)) | Được gõ vào ô và chấm như câu gõ; ở choice, trừ **Nói đáp án ở choice: phạt**. Voice Answer cũng kiểm tra nó theo cụm từ khóa của thẻ: bộ chấm đứng thấp hơn trong Grading Status › **Thứ tự chấm** quyết định. |
| Bấm nút, hoặc Answer Grading đang tắt | Nút bạn bấm, như thường lệ. |

## Lưu ý

- **Memory Stages không chấm gì.** Nó hỏi; Answer Grading chấm những gì bạn bấm hay gõ, và Overdue
  Guard chạy cuối cùng: xem [thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm).
- **Lộ trình là mô phỏng.** Câu trả lời trong đó không đổi gì trong bộ sưu tập của bạn, và thời
  gian chờ là số chính xác, không có độ lệch ngẫu nhiên nhỏ của Anki. Các lượt ôn thật theo câu
  trả lời thật của bạn.
- **Template của bạn không bao giờ bị sửa.** Chỉ trình ôn của Omnia (và bản xem trước bạn mở từ
  Memory Stages) hiện bản Memory Stages vẽ ra.
  AnkiMobile, AnkiDroid, AnkiWeb, phần xem trước trong Browser, Card Layout và Previewer hiện
  template đúng như bạn viết.
- **Nhãn nút không đổi.** Khi mặt sau phát audio của Example 1, nút có nhãn *Definition* sẽ phát
  nó.
- **Đổi field bắt đầu từ mức gõ.** Trước khi thẻ tới mức **Gõ**, mặt trước và mặt sau giữ nguyên
  như template, dù có cặp nào; thẻ tự nó không hỏi gì tới mức đó theo cùng phép thử.
- **Enter ở dạng choice** mà chưa chọn gì là so một ô trống: Answer Grading chấm như "tôi không
  biết".
- **Auto Flip** chờ khi đang có choice trên màn hình.
- **Overdue Guard** giữ điểm gõ hoặc nói trên thẻ quá hạn; mặc định một cú bấm không thuộc
  [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin) của nó, nên bấm đúng trên thẻ quá hạn có thể thành **Hard**.
- **Template có bài kiểm tra riêng** giữ bài của nó: Memory Stages không hỏi trên thẻ đó, và phần
  **Chọn** của Answer Grading chấm bài kiểm tra.
- **Study Path** có thể giữ cả một note lại trước (Interview Prep): chuỗi mở khóa chạy khi note đó
  mở, và thẻ Study Path đang giữ vẫn tạm hoãn tới khi cả hai cùng thả ra.

## Khi có gì đó không đúng

| Bạn thấy | Vì sao, và nên làm gì |
|---|---|
| Thẻ không có lựa chọn, gợi ý hay ô gõ | Card template của nó chưa có **Field câu trả lời**, hoặc note type chưa có trong danh sách hay đang tắt. |
| Cue không có gợi ý | Đáp án dưới 3 chữ: chỉ ô gõ hỏi. |
| Ít hơn bốn lựa chọn | Chưa đủ ba đáp án khác để chọn: thẻ được hỏi dạng cue. Điền **Lựa chọn lấy từ**, hoặc thêm note. |
| Câu ví dụ lộ từ | **che đáp án** đang tắt, hoặc từ được viết khác ở đó; phần kiểm tra đếm các note không tìm thấy từ. |
| Một thẻ mãi không mở | Note của nó không có thẻ của template mà nó chờ, nên nó luôn mở; hoặc hôm nay đã hết lượt mở: nó mở vào ngày sau. |
| Phần kiểm tra màu đỏ | Thay đổi chưa được lưu. Đọc dòng đó, sửa lại, là lưu. Thẻ chọn có lỗi có chấm đỏ. |
| Xem trước báo chưa có thẻ | Chưa note nào của note type có thẻ của template đó. Hãy thêm một note trước. |
| Phần kiểm tra báo câu trả lời không được chấm | Answer Grading đang tắt: bật nó lên, nếu không nút bạn bấm sẽ chấm thẻ. |

## Ở đâu

*Tools → Omnia → Ôn tập → Memory Stages*. Các từ dùng ở đây: [Thuật ngữ của Memory Stages](terms.vi.md).
Thiết lập note type của riêng bạn: [Thiết lập một note type](setup.vi.md).
