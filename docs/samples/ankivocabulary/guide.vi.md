# Hướng dẫn học AnkiVocabulary

## Cách dùng

Học nghĩa, cách viết và các từ liên quan của một từ tiếng Anh, mỗi từ một note.
Bạn gõ từ; **Smart Notes** viết phần còn lại: định nghĩa, ví dụ, nghĩa tiếng Việt, âm thanh.
Mỗi từ tạo ba thẻ: **word2mean** (hiểu từ), **mean2word** (gõ từ) và **wordweb** (từ đồng
nghĩa, trái nghĩa và word family của nó). Muốn luyện nói, hãy dùng mẫu
**Interview Speaking**.

Bạn học từ *resilient*:

1. **Thiết lập một lần.** Trong *Tools → Omnia* → **Samples**, chọn **AnkiVocabulary** rồi bấm
   **Cài**. Sau đó đặt các tính năng chấm điểm của Omnia:
   - **Typing Accuracy:** bật. Nó chấm mean2word theo phần từ bạn gõ đúng được bao nhiêu.
   - **Memory Stages:** bật, có AnkiVocabulary trong note type của nó và **Field đáp án** là
     **(không chọn)**. Nó chọn dạng hỏi của từng thẻ và mở wordweb; các thẻ tự vẽ câu hỏi.
   - **Auto Flip:** *Tự động* cho word2mean, *Bán tự động* cho mean2word và wordweb, và
     **Đáp án hiện trong** từ 1 giây trở lên.
   - **Overdue Guard:** bật. Nó hạ điểm của thẻ trễ hạn, và chỉ giữ điểm đã đo từ mức tin cậy của
     nó.
   - **Voice Answer:** không dùng để chấm. Ở mean2word, nó có thể gõ lời bạn nói vào ô.
   - **Grading Status:** bật **Hiện nhãn**. Nhãn cho biết ai chấm thẻ.

   ![Trang AnkiVocabulary trong Samples, có nút Cài](images/01-install.vi.png)
2. **Thêm từ.** Trong cửa sổ Add của Anki, chọn **AnkiVocabulary**, chỉ điền **Word** rồi bấm
   **✨** (Ctrl+Shift+G). **Smart Notes** điền mọi field còn lại. Hãy kiểm tra **Word (pattern)**:
   Example 1 được viết từ nó.

   ![Cửa sổ Add của Anki: một note AnkiVocabulary chỉ điền Word, và ✨](images/02-add-word.png)
3. **Hiểu từ ở word2mean.** Từ được đọc to. Tự nói thầm nghĩa của nó, rồi để thẻ lật. Đọc khối
   viền vàng: Memory Stages chuyển nó từ định nghĩa sang Example 1, rồi Example 2, khi bạn học
   dần.

   ![Mặt sau word2mean: định nghĩa trong khối viền vàng](images/03-word2mean.vi.png)
4. **Chọn từ ở mean2word.** Cùng ngày hoặc hôm sau, mean2word hiện nghĩa. Khi từ còn yếu (khả
   năng nhớ dưới 0.75), bấm một trong bốn lựa chọn: cú bấm gõ từ giúp bạn.

   ![mean2word của một từ còn yếu: bốn lựa chọn dưới ô gõ](images/04-mean2word-choice.vi.png)
5. **Gõ từ khi đã biết.** Gõ từ rồi bấm Enter. **Typing Accuracy** chấm theo tỉ lệ chữ cái bạn gõ
   đúng: từ 70% trở lên là Good, thấp hơn là Hard. *resilent* đúng 8 trên 9 chữ cái: 89%, Good.

   ![Mặt sau mean2word: resil-ent so với resilient, Good do Typing Accuracy](images/05-mean2word.vi.png)
6. **Nối từ ở wordweb.** Thẻ tự mở khi mean2word có stability 21 ngày và khả năng nhớ 0.85, tối
   đa 10 từ mỗi ngày. Điền ≈, ≠ và dạng word family: bằng cách bấm chọn, nhớ từ gợi ý, hoặc gõ.
   Bài kiểm tra làm xong sẽ lật thẻ và chấm điểm.

   ![wordweb dạng lựa chọn: từ đồng nghĩa, từ trái nghĩa và word family](images/06-wordweb.vi.png)

## Lưu ý

- **mean2word mà không có Typing Accuracy:** từ sai vẫn được chấm Good, và wordweb có thể mở
  trước khi bạn thật sự biết từ.
- **Auto Flip:** **Chế độ** của nó là một cài đặt chung cho mọi deck. Đổi chế độ khi đổi deck,
  hoặc giữ *Tự động* và đặt khoảng chờ dài hơn cho deck mean2word và wordweb (bánh răng của deck →
  **Omnia: Auto-Flip…**). Ở *Tự động* với khoảng chờ ngắn, wordweb lật trước khi bạn làm xong.
- **Đáp án hiện trong bằng 0 ở mean2word:** Auto Flip chấm trước khi Typing Accuracy kịp đo.
- **Điểm của wordweb:** một lượt chọn hoặc gõ đã làm xong mà đúng hết là Good, hoặc Hard nếu mất
  quá 60 giây. Đúng một phần là Hard, sai hết là Again. Lượt gợi ý, hoặc bài kiểm tra chưa xong,
  được chấm bằng nút bạn bấm.
- **Ai quyết định:** nút bạn bấm, hoặc Good của Auto Flip, là điểm khởi đầu. Điểm đã đo thay cho
  nó: của Typing Accuracy ở mean2word, của bài kiểm tra ở wordweb. Overdue Guard đứng cuối.
- **Overdue Guard:** thẻ trễ ít nhất **2 ngày**, và trễ ít nhất **0.8** interval của nó,
  bị hạ Hard, Good hoặc Easy không được đo, hoặc điểm đã đo dưới **100%**, xuống Hard. Hard khi đó
  chờ tối đa **1.2×** interval cũ. Chỉ thành Again khi bật **Again khi Hard vẫn chờ quá**.
- **Sau một thời gian nghỉ dài:** thẻ lùi về dạng lựa chọn, rồi leo dần lên khi bạn ôn.
- **Tùy chọn deck:** bật FSRS, desired retention khoảng 0.90. 10 đến 20 từ mới mỗi ngày: mỗi từ
  thành ba thẻ.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Một từ sai được chấm Good ở mean2word | Typing Accuracy đang tắt, hoặc **Đáp án hiện trong** bằng 0. |
| Điểm không phải nút bạn bấm | Điểm đã đo thay cho nó. Muốn tự chấm thẻ gõ, đặt các dải của Typing Accuracy (**Dải Good**…) là *Không*. |
| wordweb chỉ được Good, dù bạn làm sai | Thẻ lật trước khi bài kiểm tra xong. Dùng *Bán tự động*, hoặc bấm Enter một lần để dừng đếm ngược. |
| Sau kỳ nghỉ, thẻ word2mean bị ghi Again | Đó là Overdue Guard với interval dài. Với FSRS, đặt **Again khi Hard vẫn chờ quá** là *Không bao giờ*. |
| Một thẻ cứ hỏi dạng lựa chọn | Khả năng nhớ của nó dưới 0.75, hoặc hôm nay bạn đã trả lời nó Again. |
| wordweb không bao giờ xuất hiện | Memory Stages đang tắt hoặc AnkiVocabulary không có trong note type của nó, hoặc mean2word chưa đạt 21 ngày và 0.85. |
| Từ đồng nghĩa xoay vòng không có tiếng | Smart Notes chưa tạo **Synonyms (audio)** cho note này. |
| Phím số ở mặt hỏi không có tác dụng | Phím 1 đến 4 không chấm gì trước khi thẻ lật. |
| Samples ghi **Máy tính này thiếu công cụ của mẫu** | Note type đến qua đồng bộ, mà công cụ không đồng bộ. Bấm **Cài công cụ**. |

## Ở đâu

- *Tools → Omnia* → **Samples** → **AnkiVocabulary**: cài, cập nhật, **Cài công cụ**.
- *Tools → Omnia* → **Memory Stages**: vai trò thẻ và các ngưỡng của note type này.
- *Tools → Omnia* → **Smart Notes**: các quy tắc điền từng field.
- Danh sách deck → bánh răng của một deck → **Omnia: Auto-Flip…**: khoảng chờ riêng của một deck.
