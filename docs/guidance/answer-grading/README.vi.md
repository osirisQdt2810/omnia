# Answer Grading

## Cách dùng

Answer Grading (chấm câu trả lời) chấm câu trả lời bạn đưa ra trên thẻ, theo hai phần. **Gõ** chấm
câu trả lời gõ theo mức độ đúng: một câu suýt đúng không bị chấm như câu bỏ trống. **Chọn** chấm
một lựa chọn bạn bấm, hoặc bài kiểm tra riêng của thẻ, theo tỉ lệ bạn làm đúng và thời gian bạn
mất.

### Gõ

Bạn học một thẻ từ vựng bắt gõ từ:

1. **Bật tính năng.** Trang của nó có **Các dải điểm khi gõ** trong phần **Gõ**: một thanh trượt với ba
   mốc, **Again khi dưới**, **Mốc đạt** và **Easy từ**. Mặc định, điểm dưới `0.70` là Hard, còn lại
   là Good.
   - Kéo một mốc, hoặc nhấn vào nó rồi dùng các phím mũi tên. Giá trị của mốc hiện phía trên nó.
   - Nhấn vào một dải để chuyển nó sang **Không**: khi đó nút bạn nhấn được tính trong dải ấy.

   ![Trang của Answer Grading: thanh Các dải điểm, Hard dưới 0.7 và Good phía trên](images/01-bands.vi.png)
2. **Gõ câu trả lời.** Thẻ hỏi *to make someone extremely interested*. Bạn gõ `fasinate` rồi nhấn
   `Enter`. Chỉ thẻ có [ô gõ](../glossary/README.vi.md#ô-gõ) của chính Anki mới được chấm.

   ![Mặt câu hỏi: "fasinate" được gõ vào ô gõ của Anki](images/02-typing.png)
3. **Xem điểm.** Mặt đáp án hiện phép so sánh của Anki. Nhãn sau nút **Edit** ghi
   *→ Good do Answer Grading*; bảng chi tiết của nó ghi *Gõ đúng 89%* và kết thúc bằng *→ Good do
   Answer Grading: 89%*.
   - Nhấn nút trả lời nào cũng được: Good được ghi nhận.

   ![Mặt đáp án: phép so sánh của Anki, và bảng chi tiết "đã đo: Good, Gõ đúng 89%"](images/03-graded.vi.png)
4. **Tùy chọn: thêm dải Easy.** Kéo tay kéo rỗng ở đầu phải của thanh vào trong, tới `0.95`. Với
   từ `necessary`:

   | Bạn gõ | Điểm số | Điểm ôn |
   |---|---|---|
   | `necessary` | 1.00 | Easy |
   | `necesary` | 0.89 | Good |
   | `nesry` | 0.56 | Hard |

   ![Thanh Các dải điểm với dải Easy từ 0.95](images/04-easy-band.vi.png)

### Chọn

5. **Bấm một lựa chọn, hoặc làm bài kiểm tra của thẻ.** Một choice của
   [Memory Stages](../memory-stages/README.vi.md), hoặc card template tự chạy bài kiểm tra, cho
   Answer Grading biết bạn đúng bao nhiêu mục, trên tổng bao nhiêu, và mất bao lâu. **Các dải điểm
   khi chọn** đổi tỉ lệ đúng thành điểm: từ `0.80` là Good, từ `0.50` là Hard, thấp hơn là Again.
   Không bao giờ Easy: chọn đúng cho thấy bạn nhận ra đáp án, chưa phải tự nhớ ra nó.
6. **Để ý thời gian.** Câu trả lời chậm hơn **Chậm hơn** (mặc định 10 giây mỗi câu)<!-- setting: answer_grading.choice_slow_seconds -->
   bị **Trừ điểm khi trả lời chậm** (mặc định 25%)<!-- setting: answer_grading.choice_slow_penalty -->: tỉ lệ đúng × 0.75.

   | Bạn trả lời | Tỉ lệ | Điểm số | Điểm ôn |
   |---|---|---|---|
   | lựa chọn đúng trong 4 giây | 1/1 | 1.00 | Good |
   | lựa chọn đúng trong 14 giây | 1/1 | 0.75 | Hard |
   | một lựa chọn sai | 0/1 | 0.00 | Again |
   | bài 4 câu, đúng 3 trong 30 giây | 3/4 | 0.75 | Hard |
   | cùng bài đó trong 50 giây (quá 4 × 10 giây) | 3/4 | 0.56 | Hard |

### Ai chấm câu trả lời nói

- Ở thẻ có ô gõ, kể cả choice của Memory Stages, lời bạn nói được điền vào ô. Phần **Gõ** so từng
  chữ; Voice Answer cũng kiểm tra chúng, theo cụm từ khóa của thẻ.
- Bộ chấm đứng thấp hơn trong Grading Status › **Thứ tự chấm** quyết định. Mặc định Voice Answer
  đứng thấp hơn. Đưa Answer Grading xuống dưới để điểm gõ quyết định, ví dụ khi chính tả cần
  được tính.
- Một cú bấm vào lựa chọn, hoặc một cú chạm trong bài kiểm tra của template, do phần **Chọn** chấm.
- Thẻ không có ô gõ và không có lựa chọn chỉ do Voice Answer chấm, theo các cụm từ khóa bạn nói.

### Phạt và thưởng

Trước khi điểm đi qua các dải, Memory Stages có thể điều chỉnh nó theo câu hỏi nó đã hỏi:

- Một gợi ý (cue của Memory Stages) bị [trừ điểm trợ giúp](../glossary/README.vi.md#trừ-điểm-trợ-giúp)
  trên câu gõ: gõ đúng hoàn toàn với điền chỗ trống (5%), điểm số là 0.95. Một cú bấm không bao
  giờ bị trừ.
- Một lượt [Level 2](../memory-stages/terms.vi.md#level-2) được
  [thưởng Level 2](../glossary/README.vi.md#thưởng-level-2) (mặc định 50%) trên câu gõ và cú bấm:
  điểm s thành 0.50 + 0.50 × s. Bấm sai (0) được 0.50, Hard; bấm đúng nhưng chậm (0.75) được
  0.875, Good; câu đúng hoàn toàn vẫn là 1.00.
- Có cả hai thì phạt trước: gõ được 0.92 với gợi ý 5% ở Level 2, 0.50 + 0.50 × 0.95 × 0.92 =
  0.937, Good.

Grading Status ghi từng khoản trước mức chấm: *phạt (gợi ý cue −5%) · thưởng (Memory Stages
Level 2 +50%) → Answer Grading: 93.7% · Good*.

## Lưu ý

- **Nút bạn bấm không được tính** trên thẻ [đã đo](../glossary/README.vi.md#điểm-đã-đo): điểm của dải thay cho nó, kể cả Good của Auto
  Flip. Easy sau một câu gõ đúng hoàn toàn vẫn là Good khi chưa có dải Easy.
- **Các tính năng chấm điểm khác:** khi hai bộ chấm cùng đo một câu trả lời, bộ chấm đứng thấp hơn
  trong [thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm) của Grading Status thay điểm của bộ kia (mặc định là Voice Answer). Trên
  thẻ quá hạn, Overdue Guard giữ điểm gõ (một [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin)); Good hay Easy
  của một lựa chọn thành Hard trừ khi bạn tick **Lựa chọn và bài kiểm tra giữ điểm** ở đó.
- **Chỉ ô gõ của chính Anki được tính.** [Ô gõ](../glossary/README.vi.md#ô-gõ) riêng của template không
  được thấy. Ô gõ mà Memory Stages thêm vào là ô của Anki. Ô mà Memory Stages điền bằng cú bấm của
  bạn không được chấm như câu gõ.
- **Thẻ hỏi theo từng bước** (thẻ bài học, [Idea by Idea](../idea-by-idea/README.vi.md)) được chấm từng câu
  trả lời theo các dải này, kể cả ô gõ riêng của nó; thẻ nhận điểm thấp nhất.
- **Auto Flip:** ở chế độ *Tự động*, nó lật thẻ trong lúc bạn đang gõ. **Đáp án hiện trong** bằng
  `0` có thể chấm trước khi điểm số kịp tới.
- **Câu trả lời trống** được 0 điểm: nó rơi vào dải thấp nhất (mặc định là Hard).
- **Điểm gõ không phải "số chữ đúng".** Khi bạn sai, Anki hiện hai dòng. Mọi ký tự được đánh dấu
  trên cả hai dòng đều được tính, trừ dấu cách, dấu gạch nối và dấu nháy: gõ *lobsterpot* cho
  *lobster pot*, hay *pom pom* cho *pom-pom*, vẫn là đúng.
- **Tính chữ hoa, chữ thường** (mặc định bật): gõ *thursday* cho *Thursday* là có một chữ sai.
  Tắt nó cho một note type hay một thẻ mà chỉ chính tả là quan trọng; trên thẻ, Anki vẫn đánh dấu
  chữ sai kiểu hoa, thường.
- **Bài kiểm tra đúng dưới một nửa là Again**, và mỗi câu có 10 giây riêng: bài đúng 1/3 được
  0.33.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có điểm nào được chọn | Thẻ không có [ô gõ](../glossary/README.vi.md#ô-gõ) của Anki, hoặc dải đó đang ở **Không**. |
| Luôn là **Hard** | Câu trả lời để trống, hoặc **Mốc đạt** cao hơn bạn nghĩ: kiểm tra giá trị phía trên mốc của nó. |
| Không bao giờ ra **Again** | Không có dải Again: **Again khi dưới** đang là `0`. |
| Không bao giờ ra **Easy** | **Easy từ** đang ghi *tắt*, hoặc cao hơn mức bạn đạt được (`1.00` cần gõ đúng hoàn toàn). Một lựa chọn không bao giờ là Easy. |
| Bấm đúng mà bị **Hard** | Bạn mất lâu hơn **Chậm hơn** cho một câu: đặt cao hơn, hoặc *Không bao giờ*. |
| Một cú bấm hay bài kiểm tra không đổi gì | Answer Grading đang tắt, hoặc lần này bài kiểm tra không hỏi gì (lượt gợi ý): nút bạn bấm chấm thẻ. |
| Điểm thay đổi sau khi đồng bộ | Một thiết bị dùng Omnia cũ hơn đã lưu cài đặt riêng: cập nhật Omnia ở đó nữa. |

## Ở đâu

- *Tools → Omnia* → **Answer Grading**, trong mục **Chấm điểm**: công tắc, **Gõ** và **Chọn**.
- **Note type / thẻ** cạnh **Hướng dẫn** trên trang đó: các dải điểm và giới hạn chậm [riêng của một note type hay một thẻ](../glossary/README.vi.md#cài-đặt-theo-note-type).
- **Hiện bảng thống kê** thêm bảng Answer Grading vào màn hình *Statistics* của Anki: thẻ **Gõ** và thẻ
  **Chọn** (bạn chọn đúng thường tới đâu, thời gian trung vị, theo note type).
- *Tools → Omnia* → nút ⚙ bên trái mục **Chấm điểm** → tab **Grading Status** → **Thứ tự chấm**:
  bộ chấm nào quyết định.
