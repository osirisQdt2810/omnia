# Memory Stages

## Cách dùng

Memory Stages hỏi mỗi thẻ theo mức bạn nhớ nó, mỗi lần thẻ hiện ra: **choice** (bốn lựa chọn) khi
thẻ còn mới hoặc chưa chắc, **cue** (đáp án bị che bớt chữ) ở giữa, và **gõ** (không trợ giúp) khi
bạn đã nhớ lâu. Bạn chọn những dạng mà mỗi thẻ được dùng. Khi thẻ đã vững, **Level 2** hỏi một đáp
án khác của note (từ đồng nghĩa, trái nghĩa), mỗi đáp án leo nấc thang riêng. Nó đọc [stability và retrievability](../glossary/README.vi.md#fsrs-stability-và-retrievability)
của chính thẻ, nên sau một thời gian nghỉ câu hỏi dễ hơn tự quay lại. Một thẻ cũng có thể chờ, bị
khóa, cho tới khi một thẻ khác cùng [note](../glossary/README.vi.md#note) đã vững. Dùng được với mọi
[note type](../glossary/README.vi.md#note-type), và không bao giờ sửa
[card template](../glossary/README.vi.md#card-template) của bạn.

Bạn đi theo một note type nhỏ, *Basic+Example*, với các field *Front*, *Back* và *Example*. **Card
1** hiện từ, mặt sau là nghĩa; **Card 2** hiện nghĩa và hỏi từ. Bạn muốn Card 2 hỏi *Front*, đôi
khi từ câu ví dụ, và chỉ mở khi Card 1 đã nhớ chắc.

1. **Thêm note type.** *Tools → Omnia* → **Memory Stages**. Gõ một phần tên vào **Tìm note type…**
   rồi bấm **Thêm**. Mỗi thay đổi được lưu ngay, kèm **Undo** trong thông báo. Bấm tên một cài đặt
   để xem giải thích. Mỗi note type trong danh sách có ba nút (trỏ chuột vào để xem tên): **Bật/Tắt**
   tạm dừng Memory Stages trên nó (dòng của nó chuyển xám, thiết lập vẫn được giữ), **Sao chép
   sang…** chép thiết lập của nó sang note type khác (note type đã có thiết lập riêng chỉ bị thay
   sau khi bấm **Thay thế**), và **✕** gỡ nó khỏi danh sách, vẫn giữ thiết lập. Bấm tên để mở cài
   đặt của nó.

   ![Trang Memory Stages: ô tìm note type và nút Thêm](images/01-add.vi.png)

   ![Các note type: Vocab+Audio đang tắt, màu xám hơn, công tắc ghi "Đang tắt ở đây: bật"](images/19-note-type-rows.vi.png)
2. **Đọc các ngưỡng.** Mỗi loại một dòng (S: stability, R: khả năng nhớ): **Choice** khi khả
   năng nhớ dưới mốc (mặc định 70%); **Gõ** từ S ≥ 7 ngày · R ≥ 85%; **cue** ở giữa. **Phạt
   điểm cue** gấp gọn bên dưới. Trong **Mở khóa**: **Vững** từ S ≥ 21 ngày · R ≥ 85%, **Số note mở
   mỗi ngày**, **Thứ tự thẻ** (bước 4), cùng **Tạm giữ dưới** và **Thẻ vừa mở lên trước** (mọi note type). **Nói đáp án
   ở choice: phạt** (mọi note type, mặc định 0%) là phần bị trừ khi bạn nói đáp án ở choice thay
   vì bấm. **Thưởng Level 2** (mọi note type, mặc định 50%) là phần được cộng cho câu trả lời ở
   một lượt Level 2 (bước 16).

   ![Các ngưỡng, mỗi loại một dòng, và nhóm Mở khóa](images/02-thresholds.vi.png)
3. **Thiết lập Card 2.** Dưới các ngưỡng, mỗi card template có một thẻ chọn; bấm **Card 2**. Phần
   của nó có ba mục, **Đáp án**, **Đổi** và **Nâng cao**, và mỗi nhóm thu gọn được dưới tiêu đề
   của nó (**Tiêu đề ›**). Trong **Đáp án**, đặt **Field câu trả lời** là *Front*: hai tab
   **Level 1** và **Level 2** hiện ra, mỗi tab có **Dạng hỏi** riêng. Ở **Level 1** giữ cả ba dấu
   chọn: **Choice — chọn trong các lựa chọn** (kèm **Lựa chọn lấy từ** bên cạnh), **Cue — trả lời
   từ gợi ý** (kèm **Gợi ý**) và **Gõ — trả lời không trợ giúp**. Trong **Đổi**, **Đổi khi** hiện
   dòng Gõ (S ≥ 7 ngày · R ≥ 85%) cho tới khi bạn đặt mốc riêng; bấm **+ Thêm** cạnh **Đổi ở mặt
   trước**, chọn *Back* → *Example*; giữ **Tỉ lệ đổi** 70% và **che đáp án**. **Nâng cao** (đang
   thu gọn) chứa cách chọn các phương án sai của choice. Card 1 tự nó không hỏi gì: để **Field câu
   trả lời** là *(không)*, và mục **Đáp án** của nó không hiện gì thêm.

   ![Phần của Card 2: Đáp án với dạng hỏi Level 1, Đổi với Đổi khi, Nâng cao](images/03-template-tabs.vi.png)

   Một lần đổi có thể mang theo nhiều field: nhấn mũi tên để chuyển **→** thành **↔** (mỗi field
   vào chỗ field kia, nên không gì hiện hay phát hai lần), và nhấn **+** để liên kết thêm một cặp
   đổi cùng nó, ví dụ audio của câu. Field nào cũng thay được cho field nào.

   ![Đổi ở mặt trước: Definition ↔ Example 1, liên kết Definition (audio) ↔ Example 1 (audio) bên dưới](images/18-swap-groups.vi.png)
4. **Mở Card 2 sau Card 1.** Trong nhóm **Mở khóa** của note type, ở **Thứ tự thẻ**, đặt Card 2
   là *mở sau Card 1*. Thẻ chọn của nó giờ hiện 🔒, và dòng dưới các thẻ chọn ghi *Mở khi Card 1
   vững 🔒*, kèm chuỗi *Card 1 → Card 2*; thẻ chọn Card 1 hiện ● (luôn mở). Khi một số note đã mở
   Card 2, thẻ chọn của nó hiện 🔓 và số note đã mở (*3/40*); để con trỏ trên một thẻ chọn để xem
   đủ trạng thái. Thẻ chọn có chấm đỏ đang có lỗi khiến thay đổi không được lưu.

   ![Các thẻ chọn: Card 1 luôn mở, Card 2 mở khi Card 1 vững](images/04-unlock-chain.vi.png)
5. **Đọc phần kiểm tra.** Dòng trên cùng phần cài đặt của note type ghi *✓ không có lỗi*. Lỗi của
   một cặp hiện bằng chữ nhỏ ngay dưới cặp đó, trong thẻ chọn của nó; **Field câu trả lời** trống ở
   một số note được ghi bằng chữ nhỏ màu xám ngay dưới nó (các thẻ đó không được hỏi); các lỗi khác
   vẫn ở trên cùng. Thiết lập không dùng được hiện màu đỏ và không được lưu: cho Card 2 hỏi từ
   *Front*, chính đáp án của nó, là một ví dụ.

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
11. **Xem thẻ được chấm thế nào.** Ở mặt đáp án, bảng chi tiết của Grading Status kết thúc bằng bộ
    chấm và phần cue làm mất: *phạt (gợi ý cue −5%) → Good do Answer Grading: 95%*.

    ![Grading Status ở một cue: chấm bởi Answer Grading, phạt (gợi ý cue −5%) → 95% · Good](images/11-grading-status.vi.png)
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

15. **Hỏi từ đồng nghĩa khi thẻ đã vững.** Note của bạn có thêm field *Synonyms* (*tough;
    hardy*). Trong thẻ chọn Card 2, ở mục **Đáp án**, bấm **Level 2**. Ở **Điều kiện vào**, giữ
    **Level 2 từ** S ≥ 30 ngày · R ≥ 90%. **Dạng hỏi** của nó bắt đầu bằng các dấu chọn của Level 1
    và từ đó là của riêng nó. Ở **Các đáp án**, bấm **+ Thêm**, gõ nhãn *Synonym* rồi Enter, sau đó đặt
    **Field** là *Synonyms*. Để **Các mục** và **Phần đáp án** ở **Tự động**: *tough; hardy* cho ra
    hai mục (với **Tự viết**, **Kiểm tra** hiện từng note một: field của nó là **Đầu vào**, các mục
    đọc được là **Đầu ra**, và ↻ hiện note khác). **Field âm thanh** cho mặt sau phát đúng audio của từng mục; **Khi không có audio** cho
    biết phát gì khi không có (**Đọc bằng TTS** hoặc **Không có âm thanh**). **Xem trước** hiện các
    mục của một note như Level 2 đọc (🔊 phát một mục, ↻ hiện note khác); khi thu gọn, dòng đó ghi
    *Synonyms · 2 mục · không có âm thanh*. **Nấc thang** cho biết từ đồng nghĩa leo thế nào: **Lên
    nấc sau** 1 câu đúng liên tiếp và **Xuống nấc sau** 1 lần sai; sai ở choice của Level 2 luôn
    đưa đáp án đó về Level 1.

    ![Tab Level 2 của Card 2: điều kiện vào, dạng hỏi riêng của nó, đáp án Synonym đang mở](images/15-level-two.vi.png)
16. **Thẻ đã vững: một từ đồng nghĩa, trước hết là choice.** Thẻ đã qua điều kiện vào hiện câu hỏi
    kèm nhãn **Synonym** và bốn từ đồng nghĩa: một từ của note này, và ba từ của các note khác
    (không bao giờ là từ khác của note này). Trả lời đúng thì lên cue, rồi lên gõ, khi đó từ đồng
    nghĩa nào của note cũng đúng.

    ![Card 2 ở Level 2: nhãn Synonym và bốn từ đồng nghĩa](images/16-level-two-choice.vi.png)
17. **Mặt sau ghi rõ mục được hỏi.** Mặt sau hiện thẻ như thường lệ và, bên dưới, từ đồng nghĩa
    được hỏi kèm nhãn của nó, và chỉ phát audio của mục đó.

    ![Mặt sau của thẻ Level 2: từ đồng nghĩa được hỏi, dưới nhãn của nó](images/17-level-two-back.vi.png)

### Dạng hỏi được chọn thế nào

Trí nhớ của thẻ cần một dạng; các dấu chọn ở **Dạng hỏi** của mức đó quyết định hỏi gì (Level 1
và Level 2 mỗi mức có dấu chọn riêng). Khi dạng cần không
được chọn, dạng **khó hơn** kế tiếp đang được chọn sẽ được dùng, nếu không thì dạng dễ hơn gần
nhất. Với mặc định: **Choice** dưới R 70%, **Gõ** từ S ≥ 7 ngày · R ≥ 85%, **cue** ở giữa.

| # | Thẻ | Được chọn | Được hỏi | Vì sao |
|---|---|---|---|---|
| 1 | Mới | Choice, Cue, Gõ | Choice | Thẻ mới là choice. |
| 2 | Mới | Cue, Gõ | Cue | Choice không được chọn: dạng khó hơn kế tiếp. |
| 3 | Mới | Gõ | Gõ | Không dạng dễ nào được chọn: gõ, dạng khó hơn kế tiếp. |
| 4 | S = 3 ngày, R = 90% | Choice, Cue, Gõ | Cue | Ở giữa choice và gõ. |
| 5 | S = 3 ngày, R = 90% | Choice, Gõ | Gõ | Cue không được chọn: dạng khó hơn kế tiếp. |
| 6 | S = 3 ngày, R = 90% | Gõ | Gõ | Dạng duy nhất được chọn. |
| 7 | S = 20 ngày, R = 92% | Choice, Cue, Gõ | Gõ | Đã qua ngưỡng gõ. |
| 8 | S = 20 ngày, R = 92% | Choice | Choice | Không dạng khó hơn nào được chọn: dạng dễ hơn gần nhất. |
| 9 | Bất kỳ | không dạng nào | Template như bạn viết | Không chọn dạng nào: Memory Stages không hỏi gì trên thẻ. |
| 10 | S = 20 ngày, trễ hai tháng (R = 60%) | Choice, Cue, Gõ | Choice | Nghỉ lâu làm R dưới 70%: dễ trở lại. |
| 11 | Bấm Again | Choice, Cue, Gõ | Choice | Đang học lại: về choice. |
| 12 | Choice chỉ có hai đáp án khác | Choice, Cue, Gõ | Cue | Thiếu phương án sai: dạng khó hơn kế tiếp đang được chọn. |

Khi không dùng FSRS, khoảng cách ôn của thẻ thay cho stability, nên bảng trên vẫn đúng, kém chính
xác hơn một chút.

### Level 2 hỏi thế nào

| # | Điều xảy ra | Kết quả |
|---|---|---|
| 13 | Thẻ đang bị khóa (chờ Card 1) | Không gì cả: thẻ bị khóa không được ôn. |
| 14 | Thẻ đạt S ≥ 30 ngày và R ≥ 90% | Level 2: một đáp án của note, kèm nhãn của nó. |
| 15 | Note để trống *Antonyms*, có *Synonyms* | Chỉ hỏi từ đồng nghĩa; mọi đáp án đều trống thì Level 1. |
| 16 | Đúng ở choice của Level 2 (Lên nấc sau 1) | Lần sau là cue, rồi gõ. |
| 17 | Sai ở cue của Level 2 (Xuống nấc sau 1) | Về choice; **Hard** với **Thưởng Level 2** mặc định. |
| 18 | Sai ở choice của Level 2 | Đáp án đó về Level 1; đúng ở đó thì lên lại choice. |
| 19 | Synonyms ở cue, Antonyms ở choice | Mỗi đáp án leo nấc thang riêng. |
| 20 | Bấm Again, sau đó thẻ vững lại | Level 1 khi đang học lại; mỗi đáp án quay về đúng nấc cũ. Ở dạng gõ, mục nào cũng đúng. |

Câu trả lời được chấm thế nào:

| Bạn trả lời bằng | Được chấm |
|---|---|
| Bấm một lựa chọn (choice) | Theo phần **Chọn** của Answer Grading: đúng **Good** (Hard khi chậm), sai **Again**. Không bao giờ Easy. |
| Gõ (cue hoặc gõ) | Theo phần **Gõ** của Answer Grading; ở cue, điểm bị trừ phần phạt trước, nên cue chỉ được **Easy** khi **Easy từ** dưới 100% và bạn gõ gần như hoàn hảo. |
| Nói ([Voice Answer](../voice-answer/README.vi.md)) | Được gõ vào ô và chấm như câu gõ. Voice Answer cũng kiểm tra nó theo cụm từ khóa của thẻ (ở choice, trừ **Nói đáp án ở choice: phạt**): bộ chấm đứng thấp hơn trong Grading Status › **Thứ tự chấm** quyết định. |
| Bấm nút, hoặc Answer Grading đang tắt | Nút bạn bấm, như thường lệ. |
| Mọi câu trả lời ở Level 2 | Được nâng bởi **Thưởng Level 2** trước (xem dưới): quên một từ đồng nghĩa không nói lên nhiều về từ đó, nên sai ở đây là Hard, không phải Again. |

Ở Level 2, điểm s của mỗi bộ chấm thành **R + (1 − R) × (1 − P) × s**: P là phạt của cue (0 ở
choice hoặc khi gõ), R là **Thưởng Level 2** (mặc định 50%). Thưởng lấp một phần chỗ điểm còn
thiếu, nên điểm thấp nhất là R và câu đúng hoàn toàn vẫn là 100%:

| Điểm đo được | Ở Level 2 (50%) | Được cộng |
|---|---|---|
| 100% | 100% | 0 |
| 95% | 97.5% | +2.5 |
| 75% | 87.5% | +12.5 |
| 40% | 70% | +30 |
| 0% (bấm sai) | 50%: Hard | +50 |

Một từ đồng nghĩa gõ được 92% với cue điền chỗ trống (5%): 0.50 + 0.50 × 0.95 × 0.92 = 93.7%,
Good. Grading Status ghi *phạt (gợi ý cue −5%) · thưởng (Memory Stages Level 2 +50%) → Answer
Grading: 93.7% · Good*. Đặt thưởng 0% để chấm Level 2 như Level 1.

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
- **Đổi field bắt đầu từ Đổi khi**, tức dòng **Gõ** của note type nếu bạn chưa đặt mốc riêng.
  Trước mốc đó, mặt trước và mặt sau giữ nguyên như template, dù có cặp nào; thẻ tự nó không hỏi
  gì tới mốc đó theo cùng phép thử. Một lượt Level 2 không bao giờ đổi field.
- **Enter ở dạng choice** mà chưa chọn gì là so một ô trống: Answer Grading chấm như "tôi không
  biết".
- **Auto Flip** chờ khi đang có choice trên màn hình.
- **Overdue Guard** giữ điểm gõ hoặc nói trên thẻ quá hạn; mặc định một cú bấm không thuộc
  [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin) của nó, nên bấm đúng trên thẻ quá hạn có thể thành **Hard**.
- **Template có bài kiểm tra riêng** giữ bài của nó: Memory Stages không hỏi trên thẻ đó, và phần
  **Chọn** của Answer Grading chấm bài kiểm tra.
- **Quy tắc Python của Level 2 chỉ nằm trên máy tính này.** Máy tính khác đọc các field đó theo
  cách tự động tới khi bạn kiểm tra quy tắc ở đó. Quy tắc bị lỗi trên một thẻ thì thẻ đó được đọc
  theo cách tự động.
- **Nấc thang nằm trong từng thẻ.** Nó được lưu cùng câu trả lời, nên Undo cũng hoàn tác nó; mỗi
  thẻ giữ vị trí của tối đa năm đáp án.
- **Study Path** có thể giữ cả một note lại trước (IELTS, Interview Prep): chuỗi mở khóa chạy khi note đó
  mở, và thẻ Study Path đang giữ vẫn tạm hoãn tới khi cả hai cùng thả ra.

## Khi có gì đó không đúng

| Bạn thấy | Vì sao, và nên làm gì |
|---|---|
| Thẻ không có lựa chọn, gợi ý hay ô gõ | Card template của nó chưa có **Field câu trả lời** (xem trước ghi *Dạng: không có*), hoặc note type chưa có trong danh sách, hay đang tắt trong danh sách (dòng của nó màu xám). |
| Field câu trả lời báo trống ở một số note | Các note đó để trống field này, nên thẻ của chúng không được hỏi. Hãy điền vào các note đó, hoặc chọn field chứa câu trả lời. |
| Phần kiểm tra báo field câu trả lời chứa mã định danh | Giá trị của nó trông như mã note (*06-2883*): lựa chọn sẽ hiện chúng. Hãy chọn field chứa câu trả lời, hoặc *(không)*. |
| Cue không có gợi ý | Đáp án dưới 3 chữ: chỉ ô gõ hỏi. |
| Ít hơn bốn lựa chọn | Chưa đủ ba đáp án khác để chọn: thẻ được hỏi dạng cue. Điền **Lựa chọn lấy từ**, hoặc thêm note. |
| Câu ví dụ lộ từ | **che đáp án** đang tắt, hoặc từ được viết khác ở đó; phần kiểm tra đếm các note không tìm thấy từ. |
| Một thẻ mãi không mở | Note của nó không có thẻ của template mà nó chờ, nên nó luôn mở; hoặc hôm nay đã hết lượt mở: nó mở vào ngày sau. |
| Phần kiểm tra màu đỏ | Thay đổi chưa được lưu. Đọc dòng đó, sửa lại, là lưu. Thẻ chọn có lỗi có chấm đỏ. |
| Level 2 không bao giờ hỏi | Thẻ chưa đạt điều kiện vào (S và R), hoặc note để trống mọi đáp án; mục trùng với đáp án của chính thẻ không bao giờ được hỏi. |
| Choice của Level 2 có ít hơn bốn lựa chọn | Chưa đủ ba mục của các note khác: thẻ được hỏi dạng cue. |
| Quy tắc Python hiện cảnh báo | Code không có trên máy tính này, hoặc bị lỗi: field được đọc theo cách tự động. Bấm **Kiểm tra** để xem lý do. |
| Xem trước báo chưa có thẻ | Chưa note nào của note type có thẻ của template đó. Hãy thêm một note trước. |
| Phần kiểm tra báo câu trả lời không được chấm | Answer Grading đang tắt: bật nó lên, nếu không nút bạn bấm sẽ chấm thẻ. |

## Ở đâu

*Tools → Omnia → Ôn tập → Memory Stages*. Các từ dùng ở đây: [Thuật ngữ của Memory Stages](terms.vi.md).
Thiết lập note type của riêng bạn: [Thiết lập một note type](setup.vi.md).
