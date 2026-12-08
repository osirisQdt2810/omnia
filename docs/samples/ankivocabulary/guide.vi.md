# Hướng dẫn học AnkiVocabulary

## Cách dùng

Học nghĩa, cách viết và các từ liên quan của một từ tiếng Anh. Bạn gõ từ; **Smart Notes** điền
mọi [field](../../guidance/glossary/README.vi.md#field) còn lại của
[note](../../guidance/glossary/README.vi.md#note). Muốn luyện nói, hãy dùng mẫu
**Interview Speaking**.

Một note tạo tối đa ba [thẻ](../../guidance/glossary/README.vi.md#thẻ):

| Thẻ | Hỏi gì | Bạn làm gì | Cần field |
|---|---|---|---|
| **word2mean** | từ, được đọc to: nghĩa là gì? | nhớ lại nghĩa, để thẻ lật | **Word** (mọi note); mặt sau hiện **Definition**, **Example 1**, **Example 2** |
| **mean2word** | nghĩa: là từ nào? | bấm một trong bốn từ, hoặc gõ từ | **Word** (mọi note); mặt trước hiện **Meaning (vi)**, **Definition (cloze)**; bốn từ lấy từ **Word (quiz)** |
| **wordweb** | từ đồng nghĩa ≈, trái nghĩa ≠ và word family của nó | điền từng ô trống | chỉ được tạo khi **Relation (synonym)** có nội dung; ≠ cần **Relation (antonym)**, dòng word family cần **Relation (family)** |

Bạn học từ *resilient*:

1. **Thiết lập một lần.** Trong *Tools → Omnia* → **Samples**, chọn **AnkiVocabulary** rồi bấm
   **Cài**. Sau đó đặt các tính năng chấm điểm của Omnia:
   - **Typing Accuracy:** bật. Nó chấm mean2word theo phần từ bạn gõ đúng được bao nhiêu.
   - **Memory Stages:** bật. Khi cài, AnkiVocabulary được thêm vào nó, với **Field đáp án** là
     **(không chọn)**: các thẻ tự đặt câu hỏi; Memory Stages cho chúng biết hỏi thế nào.
   - **Auto Flip:** *Tự động* cho word2mean, *Bán tự động* cho mean2word và wordweb, **Đáp án hiện
     trong** từ 1 giây trở lên.
   - **Overdue Guard:** bật. **Grading Status:** **Hiện nhãn**, để biết ai chấm thẻ.
   - **Voice Answer:** không dùng để chấm. Ở mean2word, nó có thể gõ lời bạn nói vào ô.

   ![Trang AnkiVocabulary trong Samples, có nút Cài](images/01-install.vi.png)
2. **Thêm từ.** Trong cửa sổ Add của Anki, chọn **AnkiVocabulary**, chỉ điền **Word** rồi bấm
   **✨** (Ctrl+Shift+G). Hãy kiểm tra **Word (pattern)**: Example 1 được viết từ nó.

   ![Cửa sổ Add của Anki: một note AnkiVocabulary chỉ điền Word, và ✨](images/02-add-word.png)
3. **word2mean: nghe từ, nhớ lại nghĩa.** Mặt trước hiện *resilient* và đọc to. Nhớ lại nghĩa của
   nó; Auto Flip lật thẻ. Đọc khối viền vàng ở mặt sau.
   [Memory Stages](../../guidance/memory-stages/README.vi.md) dời khối đó khi bạn học: **Definition**
   lúc đầu; **Example 1** từ **Giai đoạn usage: stability tối thiểu** (mặc định 4 ngày)<!-- setting: word_mastery.usage_stability_days -->
   và **Giai đoạn usage: khả năng nhớ tối thiểu** (mặc định 0.80)<!-- setting: word_mastery.usage_retrievability -->; **Example 2** từ
   **Giai đoạn transfer: stability tối thiểu** (mặc định 21 ngày)<!-- setting: word_mastery.transfer_stability_days --> và
   **Giai đoạn transfer: khả năng nhớ tối thiểu** (mặc định 0.85)<!-- setting: word_mastery.transfer_retrievability -->. Không gì
   đo thẻ này: Good của Auto Flip, hoặc nút bạn bấm, là điểm của nó.

   ![Mặt sau word2mean: định nghĩa trong khối viền vàng](images/03-word2mean.vi.png)
4. **mean2word, khi còn yếu: chọn từ.** Mặt trước hiện định nghĩa, rồi nghĩa tiếng Việt. Thẻ mới,
   hoặc dưới **Hỏi có gợi ý từ khả năng nhớ** (mặc định 0.75)<!-- setting: word_mastery.cued_from -->,
   có thêm bốn từ: bấm một từ, nó được gõ vào ô giúp bạn, và thẻ lật.

   ![mean2word của một từ còn yếu: bốn lựa chọn dưới ô gõ](images/04-mean2word-choice.vi.png)
5. **mean2word, khi đã nhớ: gõ từ.** Trên mức đó, các lựa chọn biến mất. Gõ từ rồi bấm Enter.
   **Typing Accuracy** chấm theo tỉ lệ chữ cái bạn gõ đúng: Good từ **Mốc đạt** (mặc định 70%)<!-- setting: typed_accuracy.threshold -->,
   thấp hơn là Hard. *resilent* đúng 8 trên 9 chữ cái: 89%, Good. Thẻ này cho biết bạn nhớ từ tới đâu.

   ![Mặt sau mean2word: resil-ent so với resilient, Good do Typing Accuracy](images/05-mean2word.vi.png)
6. **mean2word, khi đã thuộc: từ trong câu.** Ở giai đoạn transfer (bước 3), Example 1 thay cho
   định nghĩa, với từ bị ẩn: *more r_ _ _ _ _ _ _t to change*.

   ![mean2word khi đã thuộc: Example 1 với từ bị ẩn, và ô gõ](images/06-mean2word-transfer.vi.png)
7. **wordweb, khi còn yếu: chọn từng từ.** Thẻ bị [tạm hoãn](../../guidance/glossary/README.vi.md#tạm-hoãn)
   tới khi mean2word đạt **Mở khóa thẻ quan hệ: stability của từ tối thiểu** (mặc định 21 ngày)<!-- setting: word_mastery.unlock_stability_days -->
   và **Mở khóa thẻ quan hệ: khả năng nhớ của từ tối thiểu** (mặc định 0.85)<!-- setting: word_mastery.unlock_retrievability -->, rồi đến
   cùng các thẻ mới kế tiếp, **Số từ mở khóa mỗi ngày** (mặc định 10)<!-- setting: word_mastery.daily_unlock_cap -->. Mỗi ô trống có
   bốn lựa chọn: bấm hoặc nhấn 1 tới 4. Bài kiểm tra làm xong sẽ chấm điểm và lật thẻ.

   ![wordweb dạng lựa chọn: từ đồng nghĩa, từ trái nghĩa và word family](images/07-wordweb.vi.png)
8. **wordweb, khi đã nhớ: nhớ lại từ gợi ý.** Khi khả năng nhớ của chính nó vượt mức ở bước 4, mỗi
   ô trống hiện chữ cái đầu. Nhớ thầm từ đó; bấm vào ô để xem. Không gì được đo: lật thẻ rồi tự
   chấm.

   ![wordweb dạng gợi ý: t____, f______ và r__________](images/08-wordweb-cued.vi.png)
9. **wordweb, khi đã thuộc: gõ từng từ.** Từ **Tự nhớ ra từ khả năng nhớ** (mặc định 0.90)<!-- setting: word_mastery.produce_from -->,
   mỗi ô trống là một ô gõ. Gõ từ, bấm Enter, rồi tới ô sau. Bài làm xong sẽ chấm điểm thẻ.

   ![wordweb dạng ô gõ: t…, f… và một danh từ để gõ](images/09-wordweb-produce.vi.png)

### Một từ qua các tuần

| Khi nào (lần nào cũng Good) | word2mean | mean2word | wordweb |
|---|---|---|---|
| Ngày 1, thẻ mới | Definition | bốn từ | bị khóa |
| Các lần ôn đầu | Definition | gõ từ | bị khóa |
| Khoảng ngày 10 (giai đoạn usage) | Example 1 | gõ từ | mở ngay sau lần ôn mở khóa nó (bước 7) |
| Khoảng ngày 30 (giai đoạn transfer) | Example 2 | Example 1, từ bị ẩn | bốn lựa chọn khi còn mới, rồi gợi ý, rồi ô gõ |
| Sau một kỳ nghỉ dài (khả năng nhớ thấp) | Definition | bốn từ | bị giữ lại mỗi ngày mean2word dưới **Tạm giữ thẻ quan hệ khi khả năng nhớ dưới** (mặc định 0.80)<!-- setting: word_mastery.hold_below --> |

Ngày cụ thể đi theo câu trả lời của bạn. Một lần Again đưa thẻ đó về hàng đầu tiên tới khi học lại xong.

## Lưu ý

- **mean2word mà không có Typing Accuracy:** từ sai vẫn được chấm Good, và wordweb có thể mở
  trước khi bạn thật sự biết từ.
- **Auto Flip:** **Chế độ** của nó là một cài đặt chung cho mọi deck. Đổi chế độ khi đổi deck,
  hoặc giữ *Tự động* và đặt khoảng chờ dài hơn cho deck mean2word và wordweb (bánh răng của deck →
  **Omnia: Auto-Flip…**). Ở *Tự động* với khoảng chờ ngắn, wordweb lật trước khi bạn làm xong.
- **Đáp án hiện trong bằng 0 ở mean2word:** Auto Flip chấm trước khi Typing Accuracy kịp đo.
- **Điểm của wordweb** là một [điểm bài kiểm tra](../../guidance/memory-stages/terms.vi.md#điểm-bài-kiểm-tra):
  đúng hết là Good, hoặc Hard sau **Trả lời chậm khi quá** (mặc định 60 giây)<!-- setting: word_mastery.slow_answer_ms -->. Đúng một phần là Hard, sai hết là Again. Lượt
  gợi ý, hoặc bài kiểm tra chưa xong, được chấm bằng nút bạn bấm.
- **Ai quyết định:** nút bạn bấm, hoặc Good của Auto Flip, là điểm khởi đầu. Một
  [điểm đã đo](../../guidance/glossary/README.vi.md#điểm-đã-đo) thay cho nó: của Typing Accuracy ở
  mean2word, của bài kiểm tra ở wordweb. Overdue Guard đứng cuối.
- **Overdue Guard:** thẻ trễ theo **Và trễ ít nhất** (mặc định 2 ngày)<!-- setting: overdue_guard.min_days --> và
  **Trễ ít nhất** (mặc định 0.8 interval của nó)<!-- setting: overdue_guard.ratio --> bị hạ Hard, Good hoặc Easy không được
  đo, hoặc điểm đã đo dưới **Tin điểm đo được từ** (mặc định 100%)<!-- setting: overdue_guard.trust_measured_from -->, xuống Hard.
  Hard khi đó chờ tối đa **Hard khi trễ chờ tối đa** (mặc định 1.2×)<!-- setting: overdue_guard.hard_cap_factor --> interval
  cũ. Chỉ thành Again khi bật **Again khi Hard vẫn chờ quá**.
- **Tùy chọn deck:** bật FSRS, desired retention khoảng 0.90. 10 đến 20 từ mới mỗi ngày: mỗi từ
  thành ba thẻ.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Một từ sai được chấm Good ở mean2word | Typing Accuracy đang tắt, hoặc **Đáp án hiện trong** bằng 0. |
| Điểm không phải nút bạn bấm | Điểm đã đo thay cho nó. Muốn tự chấm thẻ gõ, đặt các dải của Typing Accuracy (**Dải Good**…) là *Không*. |
| wordweb chỉ được Good, dù bạn làm sai | Thẻ lật trước khi bài kiểm tra xong. Dùng *Bán tự động*, hoặc bấm Enter một lần để dừng đếm ngược. |
| Sau kỳ nghỉ, thẻ word2mean bị ghi Again | Đó là Overdue Guard với interval dài. Với FSRS, đặt **Again khi Hard vẫn chờ quá** là *Không bao giờ*. |
| Một thẻ cứ hỏi dạng lựa chọn | Khả năng nhớ của nó dưới **Hỏi có gợi ý từ khả năng nhớ** (mặc định 0.75)<!-- setting: word_mastery.cued_from -->, hoặc hôm nay bạn đã trả lời nó Again. |
| wordweb không bao giờ xuất hiện | Memory Stages đang tắt hoặc AnkiVocabulary không có trong note type của nó, mean2word chưa đạt **Mở khóa thẻ quan hệ: stability của từ tối thiểu** (mặc định 21 ngày)<!-- setting: word_mastery.unlock_stability_days --> và **Mở khóa thẻ quan hệ: khả năng nhớ của từ tối thiểu** (mặc định 0.85)<!-- setting: word_mastery.unlock_retrievability -->, hoặc **Relation (synonym)** trống. |
| Từ đồng nghĩa xoay vòng không có tiếng | Smart Notes chưa tạo **Synonyms (audio)** cho note này. |
| Phím số ở mặt hỏi không có tác dụng | Phím 1 đến 4 không chấm gì trước khi thẻ lật. |
| Samples ghi **Máy tính này thiếu công cụ của mẫu** | Note type đến qua đồng bộ, mà công cụ không đồng bộ. Bấm **Cài công cụ**. |

## Ở đâu

- *Tools → Omnia* → **Samples** → **AnkiVocabulary**: cài, cập nhật, **Cài công cụ**.
- *Tools → Omnia* → **Memory Stages**: vai trò thẻ và các ngưỡng của note type này.
- *Tools → Omnia* → **Smart Notes**: các quy tắc điền từng field.
- Danh sách deck → bánh răng của một deck → **Omnia: Auto-Flip…**: khoảng chờ riêng của một deck.
