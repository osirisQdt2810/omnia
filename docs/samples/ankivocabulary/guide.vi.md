# Hướng dẫn học AnkiVocabulary

## Cách dùng

Học nghĩa, cách viết và các từ liên quan của một từ tiếng Anh. Bạn gõ từ; **Smart Notes** điền
mọi [field](../../guidance/glossary/README.vi.md#field) còn lại của
[note](../../guidance/glossary/README.vi.md#note). Muốn luyện nói, hãy dùng mẫu
**Interview Speaking**.

Một note tạo tối đa ba [thẻ](../../guidance/glossary/README.vi.md#thẻ):

| Thẻ | Hỏi gì | Bạn làm gì | Cần field |
|---|---|---|---|
| **word2mean** | từ, được đọc to: nghĩa là gì? | nhớ lại nghĩa, để thẻ lật | **Word** (mọi note); mặt sau hiện **Definition**, **Example 1**, **Example 2**, **Synonyms** và **Antonyms** (mỗi danh sách 3 đến 5 từ, gần nghĩa nhất trước), và **Etymology** khi có nội dung |
| **mean2word** | nghĩa: là từ nào? | bấm một trong bốn từ, hoặc gõ từ | **Word** (mọi note); mặt trước hiện **Definition (cloze)** và **Meaning (vi)** ngay dưới nó; bốn từ lấy từ **Word (quiz)** |
| **wordweb** | từ đồng nghĩa ≈, trái nghĩa ≠ và word family của nó | điền từng ô trống | chỉ được tạo khi **Synonyms** có nội dung; ≠ cần **Antonyms**, dòng word family cần **Relation (family)** |

Ở mặt sau word2mean và mean2word, **Synonyms** (trên trái) đối diện **Antonyms** (trên phải); **Word
(family)** là bảng dưới Example 1 (từ loại, từ và phát âm, nghĩa tiếng Việt); **Phrasal Verb** là bảng
góc dưới bên phải, ô **Note** ngay dưới (trống: 📝 Note).
Từ ≈ / ≠ (ở mặt sau word2mean và trên wordweb) thay đổi qua mỗi lần ôn; từ càng gần nghĩa càng hay
xuất hiện, từ đã hiện nhiều lần thì ít hơn một chút, và thẻ mới hiện từ gần nhất.
🔊 cạnh một từ đọc từ đó; âm thanh nào chưa có, Omnia tạo một lần bằng giọng mặc định rồi giữ lại.

Bạn học từ *resilient*:

1. **Thiết lập một lần.** Trong *Tools → Omnia* → **Samples**, chọn **AnkiVocabulary** rồi bấm
   **Cài**. Sau đó đặt các tính năng chấm điểm của Omnia:
   - **Answer Grading:** bật. Nó chấm mean2word theo phần từ bạn gõ đúng được bao nhiêu, hoặc theo
     cú bấm vào một lựa chọn, và chấm quiz của wordweb.
   - **Memory Stages:** bật. Khi cài, AnkiVocabulary được thiết lập sẵn trong nó: mean2word hỏi
     **Word**, mặt sau word2mean thỉnh thoảng phát một câu ví dụ khi bạn đã nhớ từ, và mỗi thẻ mở
     sau thẻ trước nó.
   - **Auto Flip:** *Tự động* cho word2mean, *Bán tự động: chỉ tự qua thẻ* cho mean2word và wordweb, **Đáp án hiện
     trong** từ 1 giây trở lên.
   - **Overdue Guard:** bật. **Grading Status:** **Hiện nhãn**, để biết ai chấm thẻ.
   - **Voice Answer:** tùy chọn. Khi cài, mean2word được thiết lập cho nó, với **Field cụm từ khóa**
     Word và **Đưa về từ gốc** tắt: hãy nói từ đó, và chỉ đúng từ đó mới được tính. word2mean
     cũng được thiết lập, với **Nói một từ để qua thẻ**: mặt sau qua thẻ khi bạn nói “done” hoặc
     bất kỳ từ nào của **Synonyms** hay **Antonyms**, còn mặt trước chỉ ghi âm khi bạn nhấn 🎤.
     Khi bật **Chấm câu trả lời nói** của nó, Grading Status › **Thứ tự chấm** quyết định Answer Grading (chính tả)
     hay Voice Answer (từ bạn đã nói) chấm thẻ.

   ![Trang AnkiVocabulary trong Samples, có nút Cài](images/01-install.vi.png)
2. **Thêm từ.** Trong cửa sổ Add của Anki, chọn **AnkiVocabulary**, chỉ điền **Word** rồi bấm
   **✨** (Ctrl+Shift+G). Hãy kiểm tra **Word (pattern)**: Example 1 được viết từ nó.

   ![Cửa sổ Add của Anki: một note AnkiVocabulary chỉ điền Word, và ✨](images/02-add-word.png)
3. **word2mean: nghe từ, nhớ lại nghĩa.** Mặt trước hiện *resilient* và đọc to. Nhớ lại nghĩa;
   Auto Flip lật thẻ. Mặt sau phát **Definition**. Khi bạn nhớ từ đủ để gõ ra (từ 7 ngày
   stability và 85% khả năng nhớ), [Memory Stages](../../guidance/memory-stages/README.vi.md) cho
   nó phát **Example 1** hoặc **Example 2** thay vào, chọn ngẫu nhiên, khoảng 7/10 lần (**Tỉ lệ
   đổi**). Không gì đo thẻ này: Good của Auto Flip, hoặc nút bạn bấm, là điểm của nó.

   ![Mặt sau word2mean: định nghĩa, các nút audio và các câu ví dụ](images/03-word2mean.vi.png)
4. **mean2word, khi còn yếu: chọn từ.** Nó mở khi word2mean đã vững (21 ngày và 85%), mỗi ngày
   tối đa **Số note mở mỗi ngày** (mặc định 10). Mặt trước hiện định nghĩa và nghĩa tiếng Việt ngay dưới nó, rồi đọc định nghĩa, sau đó đến nghĩa; khi thẻ còn mới hoặc
   chưa chắc, bốn từ lấy từ **Word (quiz)** hiện bên dưới và ô gõ bị ẩn. Bấm một từ: đúng là Good,
   sai là Again (Answer Grading chấm; đúng mà chậm hơn 10 giây là Hard), và thẻ được lật.

   ![mean2word dạng choice: định nghĩa với nghĩa tiếng Việt bên dưới, bốn từ, ô gõ bị ẩn](images/04-mean2word-choice.vi.png)
5. **mean2word, vài lượt sau: điền theo gợi ý.** Từ hiện ra với vài chữ bị che theo một kiểu
   Memory Stages chọn mỗi lần, như `r e _ i _ _ e _ t`. Gõ cả từ. **Answer Grading** chấm theo
   phần chữ đúng, trừ **Trừ điểm trợ giúp** của gợi ý (5% với điền chỗ trống).

   ![mean2word dạng cue: định nghĩa với nghĩa tiếng Việt bên dưới, gợi ý phía dưới ô gõ](images/05-mean2word-cue.vi.png)
6. **mean2word, khi đã nhớ: tự gõ.** Từ stability 7 ngày và khả năng nhớ 85%, không có gợi ý. Gõ từ rồi Enter: Good từ
   **Mốc đạt** (mặc định 70%)<!-- setting: answer_grading.threshold -->, Hard nếu thấp hơn. *resilent* đúng 8 trên 9 chữ: 89%, Good.

   ![Mặt sau mean2word: resil-ent so với resilient, Good do Answer Grading](images/06-mean2word.vi.png)
7. **mean2word, từ câu ví dụ.** Khoảng 7/10 lần, dạng gõ hỏi từ **Example 1** với từ bị che:
   *Children are often more r_ _ _ _ _ _ _t to change than adults.* Nút **Definition** lúc đó phát
   Example 1.

   ![mean2word từ Example 1, từ bị che, nghĩa tiếng Việt bên dưới, và ô gõ](images/07-mean2word-swap.vi.png)
8. **wordweb: nhớ lại theo gợi ý.** Nó [tạm hoãn](../../guidance/glossary/README.vi.md#tạm-hoãn)
   tới khi mean2word đã vững. Mặt trước phát định nghĩa; mỗi ô trống hiện chữ cái đầu và nghĩa
   tiếng Việt. Nhớ thầm từ đó (bấm vào ô để xem), rồi tự chấm.

   ![wordweb dạng gợi ý: t____, f______ và r__________](images/08-wordweb-cued.vi.png)
9. **Thẻ bị khóa thì chờ.** Trong Browser, mean2word và wordweb của một note vẫn tạm hoãn tới khi
   thẻ trước chúng đã vững.

   ![Browser: mean2word và wordweb tạm hoãn với một từ mới](images/09-wordweb-locked.png)

### Một từ qua các tuần

| Khi nào (lần nào cũng Good) | word2mean | mean2word | wordweb |
|---|---|---|---|
| Ngày 1, thẻ mới | Definition | bị khóa | bị khóa |
| Khoảng ngày 30 (word2mean đã vững) | thường Example 1 hoặc 2 | mở: bốn từ | bị khóa |
| Vài lượt sau | thường Example 1 hoặc 2 | gợi ý, rồi tự gõ | bị khóa |
| Khoảng hai tháng sau (mean2word đã vững) | thường Example 1 hoặc 2 | tự gõ, thường từ Example 1 | mở: gợi ý |
| Sau một kỳ nghỉ dài (khả năng nhớ thấp) | Definition | bốn từ | bị giữ lại mỗi ngày mean2word dưới **Tạm giữ dưới** (mặc định 0.80)<!-- setting: memory_stage.hold_below --> |

Ngày cụ thể đi theo câu trả lời của bạn. Một lần Again đưa thẻ đó về hàng đầu tiên tới khi học lại xong.

## Lưu ý

- **Âm thanh:** thẻ tự phát âm thanh trên mọi ứng dụng Anki, có hay không có Omnia; **R** phát lại
  mặt thẻ. Ứng dụng chặn âm thanh cho tới khi bạn chạm (thường là AnkiMobile và AnkiWeb ở thẻ đầu)
  sẽ viền nút ▶ đầu tiên: chạm vào bất kỳ đâu. Trong editor field audio trông trống; âm thanh vẫn
  nằm trong đó. Sau 5 giây yên lặng, một đoạn im lặng ngắn phát trước để tai nghe Bluetooth kịp thức.
- **Bật hoặc tắt một âm thanh:** ở mặt sau word2mean, **Definition**, **E.g1**, **E.g2**,
  **Pattern**, **≈**, **≠** và **VI** là công tắc: tô đầy = tự phát đọc nó, chỉ viền = bỏ qua (kể
  cả khi Memory Stages chọn ví dụ đó). Bật một công tắc sẽ phát nó một lần.
- **Khoảng nghỉ và cách rút chip:** nút ⓘ sau từ ≈ / ≠ cho thấy khả năng của từng từ. Muốn đổi, sửa
  khối Settings ở đầu script của thẻ (**Manage Note Types → Cards**); một lần Update của Sample
  Library sẽ thay mất phần bạn sửa.
- **mean2word mà không có Answer Grading:** cả từ gõ lẫn cú bấm đều không được đo, nên nút bạn bấm
  quyết định.
- **Auto Flip:** **Cách lật thẻ** của nó là một cài đặt chung cho mọi deck. Đổi chế độ khi đổi deck,
  hoặc giữ *Tự động* và đặt khoảng chờ dài hơn cho deck mean2word và wordweb (bánh răng của deck →
  **Omnia: Auto-Flip…**). Ở *Tự động* với khoảng chờ ngắn, wordweb lật trước khi bạn làm xong.
- **Đáp án hiện trong bằng 0 ở mean2word:** Auto Flip chấm trước khi Answer Grading kịp đo.
- **Điểm của wordweb:** nó hỏi dạng gợi ý, nên nút bạn bấm (hoặc Good của Auto Flip) chấm nó. Bài
  kiểm tra riêng đã làm xong của template do phần **Chọn** của Answer Grading chấm: tỉ lệ đúng, từ
  80 % là Good, từ 50 % là Hard, ít hơn là Again; chậm hơn **Chậm hơn** (mặc định 10 giây mỗi
  câu)<!-- setting: answer_grading.choice_slow_seconds --> thì bị **Trừ điểm khi trả lời chậm**.
- **Ai quyết định:** nút bạn bấm, hoặc Good của Auto Flip, là điểm khởi đầu.
  [Điểm đã đo](../../guidance/glossary/README.vi.md#điểm-đã-đo) của Answer Grading thay cho nó, từ
  cú bấm vào một lựa chọn hoặc từ bạn gõ ở mean2word. Overdue Guard đứng cuối.
- **Overdue Guard:** thẻ trễ theo **Và trễ ít nhất** (mặc định 2 ngày)<!-- setting: overdue_guard.min_days --> và
  **Trễ ít nhất** (mặc định 0.8 interval của nó)<!-- setting: overdue_guard.ratio --> bị hạ Hard, Good hoặc Easy không được
  đo, hoặc điểm đã đo từ câu trả lời không được tick trong **Câu trả lời đáng tin** (mặc định là cú
  bấm vào lựa chọn hoặc bài kiểm tra)<!-- setting: overdue_guard.trust_choice -->, xuống Hard.
  Hard khi đó chờ tối đa **Hard khi trễ chờ tối đa** (mặc định 1.2×)<!-- setting: overdue_guard.hard_cap_factor --> interval
  cũ. Chỉ thành Again khi bật **Again khi Hard vẫn chờ quá**.
- **Tùy chọn deck:** bật FSRS, desired retention khoảng 0.90; 10 đến 20 từ mới mỗi ngày (mỗi từ ba thẻ).

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Một từ sai được chấm Good ở mean2word | Answer Grading đang tắt, hoặc **Đáp án hiện trong** bằng 0. |
| Điểm không phải nút bạn bấm | Điểm đã đo thay cho nó. Muốn tự chấm thẻ gõ, đặt các dải của Answer Grading (**Dải Good**…) là *Không*. |
| wordweb chỉ được Good, dù bạn làm sai | Gợi ý của nó không được chấm điểm: nút bạn bấm chấm thẻ, và Good của Auto Flip được ghi nếu bạn không bấm. Dùng *Bán tự động: chỉ tự lật* (mặt đáp án khi đó chờ bạn bấm), tự bấm Hard hay Again, hoặc trả lời bằng giọng nói với [Wordweb by voice](../../guidance/wordweb-by-voice/README.vi.md): nó cần Voice Answer đang bật, thẻ wordweb đang tắt trong Voice Answer › **Note type / thẻ** (biểu tượng **Bật/Tắt** của nó; khi cài, thẻ này đã tắt), và **Relation (family cloze audio)** đã được tạo bằng Smart Notes cho câu word family. |
| Sau kỳ nghỉ, thẻ word2mean bị ghi Again | Đó là Overdue Guard với interval dài. Với FSRS, đặt **Again khi Hard vẫn chờ quá** là *Không bao giờ*. |
| Một thẻ cứ hỏi dạng lựa chọn | Khả năng nhớ của nó dưới **Choice khi khả năng nhớ dưới** (mặc định 0.70), hoặc hôm nay bạn đã trả lời nó Again. |
| mean2word hay wordweb không bao giờ xuất hiện | Memory Stages đang tắt hoặc AnkiVocabulary không có trong note type của nó; thẻ trước nó chưa vững (mặc định stability 21 ngày và khả năng nhớ 0.85); đã hết **Số note mở mỗi ngày** của hôm nay; hoặc, với wordweb, **Synonyms** trống. |
| Một từ không có từ trái nghĩa ≠, hoặc danh sách chỉ có 1 hay 2 từ | Chỉ những từ đó hợp với nghĩa này: danh sách có 3 đến 5 từ khi có đủ từ thật sự hợp, và để trống khi không có từ nào (đa số danh từ cụ thể không có từ trái nghĩa). |
| Thẻ, hoặc từ đồng nghĩa xoay vòng, không có tiếng | Smart Notes chưa tạo field audio đó (**Synonyms (audio)** cho từ đồng nghĩa xoay vòng); hoặc tùy chọn deck *Don't play audio automatically* đang bật: bấm ▶ hoặc **R**. Với 🔊 cạnh một từ: kiểm tra giọng mặc định trong *Tools → Omnia* → nút ⚙ cạnh **AI** và kết nối mạng; trên điện thoại, hãy bấm nó một lần trong Anki trên máy tính rồi đồng bộ. |
| Phím số ở mặt hỏi không có tác dụng | Phím 1 đến 4 không chấm gì trước khi thẻ lật. |
| Samples ghi **Máy tính này thiếu công cụ của mẫu** | Note type đến qua đồng bộ, mà công cụ không đồng bộ. Bấm **Cài công cụ**. |

## Ở đâu

- *Tools → Omnia* → **Samples** → **AnkiVocabulary**: cài, cập nhật, **Cài công cụ**.
- *Tools → Omnia* → **Memory Stages**: các ngưỡng của note type này và thiết lập của từng thẻ.
- *Tools → Omnia* → **Smart Notes**: các quy tắc điền từng field.
- Danh sách deck → bánh răng của một deck → **Omnia: Auto-Flip…**: khoảng chờ riêng của một deck.
- **💬** ở thanh dưới của Anki khi đang ôn: **So sánh từ đồng nghĩa**, **So sánh từ trái nghĩa**,
  **Người bản xứ dùng khi nào** hoặc **Đố tôi**, hỏi về từ trên thẻ. Cần một model văn bản; sửa các
  câu này trong [Trợ lý](../../guidance/assistant/README.vi.md), mục **Câu hỏi nhanh**.
