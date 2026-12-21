# Wordweb by voice

## Cách dùng

Thẻ wordweb của mẫu **AnkiVocabulary** hiện một từ cùng tối đa ba chỗ trống: từ đồng nghĩa gần
nhất (≈), từ trái nghĩa (≠) và một dạng word family trong một câu (⟲), mỗi chỗ có chữ cái đầu.
Wordweb by voice hỏi các chỗ trống đó thành tiếng, lần lượt, và bạn nói từng từ: không bàn phím,
không chuột. Nó nghe bạn bằng [Voice Answer](../voice-answer/README.vi.md), nên cần bật Voice
Answer.

1. **Tạo audio câu word family.** Trong Smart Notes, chạy Generate cho field **Relation (family
   cloze audio)** của các note AnkiVocabulary một lần: đó là câu word family được đọc với tiếng
   bíp ở chỗ trống. Note chưa có field này sẽ nghe “Word family: fill the gap” thay vào đó.
2. **Bật tính năng.** Trong *Tools → Omnia* → **Samples** → **AnkiVocabulary**, bật **Trả lời
   wordweb bằng giọng nói** cho [note type](../glossary/README.vi.md#note-type) AnkiVocabulary.
   Các cài đặt khác hiện ra bên dưới: **Đọc câu hỏi của từng chỗ trống** (bật), **Audio câu word
   family** (field ở trên) và **Chấm thẻ theo các chỗ trống** (bật).

   ![Ô AnkiVocabulary: Trả lời wordweb bằng giọng nói bật, ba cài đặt thụt vào bên dưới](images/03-settings.vi.png)
3. **Ôn một thẻ wordweb.** Mặt trước phát định nghĩa. Rồi một giọng đọc nói “Synonym, starts with
   S”: chỗ trống ≈ sáng lên và Voice Answer lắng nghe. Hãy nói từ đó.
4. **Lần lượt từng chỗ trống.** Đúng, chỗ trống chuyển xanh cùng từ đó; sai, nó chuyển đỏ cùng từ
   đúng và những gì đã nghe, rồi chỗ trống tiếp theo được hỏi ngay. Tiếp theo là “Opposite, starts
   with F”, rồi câu word family với tiếng bíp. Chỗ trống mà note không có thì được bỏ qua.

   ![Mặt trước wordweb: ≈ tough nói đúng, ≠ đang được hỏi](images/01-asking.vi.png)
5. **Điểm.** Khi đã nói hết các chỗ trống, thẻ hiện điểm của từng chỗ trống và điểm của thẻ, rồi
   lật sang mặt sau. Điểm là trung bình điểm nói của các chỗ trống, đọc theo **Các dải điểm cho câu
   trả lời nói** của Voice Answer. [Grading Status](../grading-status/README.vi.md) hiện cùng dòng
   đó.

   ![Đã nghe hết các chỗ trống: ≈ đúng, ≠ sai kèm những gì đã nghe, ⟲ đúng, và dòng điểm](images/02-heard.vi.png)

Ví dụ: từ là *robust*. Bạn nghe định nghĩa của nó, rồi “Synonym, starts with S”: bạn nói *sturdy*
✓ (100%). “Opposite, starts with F”: bạn nói *weak* ✗ (0%), và nó chuyển tiếp ngay. Câu word family
phát lên, “The bridge was built to last, its ___ was tested”, với tiếng bíp: bạn nói *robustness*
✓ (90%). Thẻ hiện `≈ 100% · ≠ 0% · ⟲ 90% → 63% · Hard`.

## Lưu ý

- **Phải bật Voice Answer.** Không có nó, thẻ giữ nguyên như mẫu vẽ (chữ cái đầu, các nút), và một
  dòng ngắn cho biết cần Voice Answer.
- **Chỉ đúng từ có chữ cái đầu đang hiện mới được tính.** Một từ đồng nghĩa khác, hay một dạng khác
  của từ, là sai: chỗ trống hỏi đúng một từ đó.
- **Cách bạn được nghe là của Voice Answer.** Micro, [Nghiêng nhận dạng](../voice-answer/README.vi.md#nghiêng-nhận-dạng),
  câu đọc kết quả (“Not quite”, kèm khoảng nghỉ) và các dải điểm theo cài đặt của Voice Answer cho
  note type AnkiVocabulary.
- **Mỗi thẻ một người nghe.** Không bật được mục này, kèm lý do, khi chính Voice Answer đang trả
  lời thẻ wordweb bằng giọng nói (Voice Answer đang bật cho thẻ đó ở **Note type / thẻ** của nó).
  Cài AnkiVocabulary sẽ tắt Voice Answer ở đó. Khi mục này bật, **Note type / thẻ** của Voice
  Answer không mở thẻ wordweb: nó báo AnkiVocabulary đang trả lời thẻ đó bằng giọng nói.
- **Lật thẻ sớm** (Space, **Show answer**) kết thúc các chỗ trống: chỗ nào chưa nói được tính 0.

## Khi có gì đó không đúng

| Bạn thấy | Cần làm |
|---|---|
| “cần bật Voice Answer” | Bật Voice Answer trong *Tools → Omnia* → **Ôn tập** |
| Công tắc tự tắt kèm lý do | Trong Voice Answer › **Note type / thẻ**, tắt AnkiVocabulary › wordweb bằng biểu tượng **Bật/Tắt** của nó, rồi bật mục này |
| Word family được hỏi bằng “Word family: fill the gap” | Tạo **Relation (family cloze audio)** bằng Smart Notes |
| Không nghe thấy gì | Kiểm tra **Micro** của Voice Answer, và nói từ sau khi câu hỏi đọc xong |
| Thẻ không được chấm | **Chấm thẻ theo các chỗ trống** đang tắt, hoặc một chỗ trống không nghe được (lý do đã hiện) |

## Ở đâu

- Tools → Omnia → **Samples** → **AnkiVocabulary** → **Trả lời wordweb bằng giọng nói**.
- Cùng các cài đặt đó: Tools → Omnia → **Features** (bên phải **Mẫu & cách học**) → **Wordweb by
  voice**.
