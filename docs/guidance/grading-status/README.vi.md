# Grading Status

## Cách dùng

Grading Status cho bạn biết tính năng nào sẽ chấm thẻ này, và vì sao. Đó là một nhãn nhỏ ở thanh
dưới cùng của Anki, sau nút **Edit**.

Bạn ôn một thẻ gõ trong lúc Auto Flip đang chạy và Overdue Guard đang bật:

1. **Tìm cài đặt của nó.** Nhãn bật sẵn. Cài đặt nằm ở *Tools → Omnia* → nút ⚙ bên trái mục
   **Chấm điểm** (**Cài đặt: Chấm điểm**) → tab **Grading Status**.
   - Tắt **Hiện nhãn** để bỏ nhãn. **Chỉ hiện biểu tượng** chỉ giữ lại ⚖.
   - **Nhãn nằm ở đâu** dời nhãn từ **Thanh dưới cùng, sau nút Edit** sang một góc của thẻ.
   - **Note type / thẻ**, ở đầu tab, cho một note type hoặc một thẻ cài đặt riêng: ẩn nhãn trên những thẻ
     mà nó vướng mắt, còn chỗ khác vẫn giữ.

   ![Tab Grading Status: bản xem trước của nhãn, rồi Hiện nhãn, Nhãn nằm ở đâu và Chỉ hiện biểu tượng](images/01-tab.vi.png)
2. **Đọc mặt câu hỏi.** Nhãn liệt kê các tính năng sẽ tác động lên thẻ này:
   *⚖ Tự lật Good · Gõ · Quá hạn*.
   - Tính năng nào không đụng tới thẻ này thì không có trong nhãn. Khi không có tính năng nào, nhãn
     ghi *nút bạn nhấn được giữ nguyên*.

   ![Thanh dưới cùng: "⚖ Tự lật Good · Gõ · Quá hạn"](images/02-question.vi.png)
3. **Đọc mặt đáp án.** Bạn gõ từ, thiếu một chữ cái. Giờ nhãn cho biết điểm sắp được chấm:
   *→ Good do Answer Grading*.
   - Khi cửa sổ hẹp, thanh dưới cùng cắt bớt nhãn. **Nhãn nằm ở đâu** có thể đặt nó ở một góc, như trong
     hình.

   | Nhãn ghi | Nghĩa là |
   |---|---|
   | *→ Good do Answer Grading* | Câu bạn gõ đã được đo; điểm đó thay cho nút bạn nhấn. |
   | *→ Hard do Overdue Guard* | Thẻ [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn), nên Good bị hạ xuống Hard (hoặc Again khi bật [Force Again](../overdue-guard/terms.vi.md#force-again)). |
   | *→ Good do Auto Flip* | Auto Flip sẽ nhấn Good khi hết giờ. |
   | *→ nút bạn nhấn được giữ nguyên* | Không gì đổi nút bạn nhấn. |

   ![Mặt đáp án: "→ Good do Answer Grading" ở góc trên bên phải](images/03-answer.vi.png)
4. **Mở bảng chi tiết.** Đưa chuột lên nhãn, hoặc nhấn vào để giữ bảng mở. Mỗi tính năng hiện
   trạng thái và một dòng lý do. Trên một thẻ gõ bị trễ, Overdue Guard ghi *giữ điểm đo Good*: câu
   gõ là một [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin) của nó. Sau một cú bấm vào lựa chọn, nó ghi
   *Hard: 31 ngày → 12 ngày* (*một lựa chọn hoặc bài kiểm tra không thuộc loại câu trả lời đáng tin*). Một
   tính năng bị làm mờ là không tác động lên thẻ này: rê chuột lên nó để xem. Ở mặt đáp án, bảng
   giữ dòng riêng của từng bộ chấm, và kết thúc bằng một dòng sau hàng cuối: mức, ai quyết định và
   điểm, *→ Hard do Voice Answer: 75%* (quy tắc thì không có điểm: *→ Hard do Overdue Guard*). Khi câu
   hỏi làm đổi điểm (một
   [trừ điểm trợ giúp](../glossary/README.vi.md#trừ-điểm-trợ-giúp) của gợi ý, một
   [thưởng Level 2](../glossary/README.vi.md#thưởng-level-2)), chúng được ghi trước, gom theo loại:
   *phạt (gợi ý cue −5%) · thưởng (Memory Stages Level 2 +50%) → Good do Voice Answer: 90.6%*. Rê
   chuột lên một bộ chấm để xem các dải điểm của nó (*Again < 50% ≤
   Hard < 80% ≤ Good < 95% ≤ Easy*).
   - Nhấn lần nữa, nhấn `Esc` hoặc nhấn vào thẻ để đóng.

   ![Bảng chi tiết: Auto Flip sẽ chấm Good, Answer Grading đã đo Good với 89%, và trạng thái của Overdue Guard](images/04-panel.vi.png)
   ![Bảng chi tiết ở một cue Level 2: phạt và thưởng, rồi tới điểm](images/05-adjusted.vi.png)
5. **Đổi thứ tự chấm.** Dưới phần cài đặt của tab, **Thứ tự chấm** liệt kê các bộ chấm, rồi những
   gì chạy sau khi chấm. Các bộ chấm chạy từ trên xuống: bộ chấm đứng thấp hơn trong danh sách đã đo
   câu trả lời sẽ thay điểm của bộ phía trên. Kéo một hàng, hoặc dùng ↑ và ↓ của nó. **Đặt lại mặc
   định** đưa mọi tính năng về chỗ cũ.
   - **Thứ tự cho** chọn một note type, hoặc một loại thẻ của nó (thụt vào bên dưới, ví dụ
     *Vocabulary › mean2word*), để đặt thứ tự riêng. Loại thẻ dùng thứ tự của note type, còn note
     type dùng thứ tự của mọi note type, cho đến khi bạn nhấn **Tùy chỉnh cho loại thẻ này** (hoặc
     di chuyển một hàng); khi đó **Đặt lại mặc định** chỉ xóa thứ tự của riêng mục đó.
   - Có thể đưa Overdue Guard lên trên một bộ chấm, kèm cảnh báo: khi đó trên thẻ quá hạn, điểm đã
     đo thay cho điểm bị giới hạn, nên thẻ mất sự bảo vệ.

## Lưu ý

- **Tính năng nào thắng.** Nhiều tính năng có thể đổi điểm của cùng một thẻ. Chúng chạy theo
  [thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm) (trang thứ tự ở trên): các bộ chấm chạy từ trên xuống, và **mỗi
  bộ chấm đo được câu trả lời của bạn sẽ thay điểm đã có, nên bộ đứng thấp nhất đã đo quyết
  định**; rồi Overdue Guard xét lại nó. Memory Stages không chấm gì: nó đặt câu hỏi, một gợi ý
  nó đưa ra làm giảm điểm gõ hoặc điểm nói theo
  [trừ điểm trợ giúp](../glossary/README.vi.md#trừ-điểm-trợ-giúp), và một lượt Level 2 nâng mọi
  điểm theo [thưởng Level 2](../glossary/README.vi.md#thưởng-level-2). Rồi mỗi bộ chấm chấm điểm đã
  điều chỉnh theo các dải của chính nó.

  | Thứ tự | Tính năng | Áp dụng cho | Loại điểm |
  |---|---|---|---|
  | 0 | **Nút bạn bấm** | Mọi thẻ: nút bạn nhấn, hoặc Good của Auto Flip | Điểm ban đầu |
  | 1 | **Answer Grading** | Thẻ có [ô gõ](../glossary/README.vi.md#ô-gõ), một lựa chọn được bấm, hoặc [điểm bài kiểm tra](../glossary/README.vi.md#điểm-bài-kiểm-tra) của template | [Đo được](../glossary/README.vi.md#điểm-đã-đo) |
  | 2 | **Voice Answer** | Mọi thẻ mà nó nghe được câu trả lời và thẻ có [cụm từ khóa](../glossary/README.vi.md#cụm-từ-khóa), khi bật **Chấm câu trả lời nói** | [Đo được](../glossary/README.vi.md#điểm-đã-đo) |
  | 3 | **Overdue Guard** | Thẻ [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn), trừ khi điểm đến từ một [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin) của nó | Quy tắc ước lượng |

  Hai quy tắc giải quyết mọi trường hợp:

  - **Điểm đo sau cùng thắng.** Bộ chấm đứng thấp hơn trong thứ tự đã đo câu trả lời sẽ thay điểm
    của bộ phía trên; bộ không đo được gì giữ nguyên điểm. Dòng cuối của bảng chi tiết ghi ai đã
    quyết định. Mặc định, một câu trả lời nói được gõ vào ô do Voice Answer quyết định.
  - **[Điểm đã đo](../glossary/README.vi.md#điểm-đã-đo) từ một [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin) được giữ** trên thẻ quá hạn (mặc định là câu gõ
    và câu nói). Từ câu trả lời khác, Overdue Guard hạ Good hay Easy xuống Hard, không bao giờ xuống
    Again.

  | Bạn ôn | Điểm cuối cùng |
  |---|---|
  | Thẻ gõ, đúng 89%, trễ ba tháng, bạn nhấn Good | **Good**: câu gõ là câu trả lời đáng tin |
  | Bấm đúng một lựa chọn, trễ ba tháng | **Hard**: mặc định lựa chọn không đáng tin, và thời gian chờ bị giới hạn ([giới hạn Hard](../glossary/README.vi.md#giới-hạn-hard)) |
  | Thẻ không có ô gõ, trễ ba tháng, bạn nhấn Good | **Hard**: bị hạ vì quá hạn, và thời gian chờ bị giới hạn |
  | Thẻ không tính năng nào áp dụng | **Nút bạn nhấn** |

  Nhãn hiển thị kết quả của thứ tự này trên mọi thẻ: *→ Good by Answer Grading*.

- **Cửa sổ hẹp:** nhãn thu lại còn ⚖, rồi rời khỏi thanh. Dưới khoảng 580 pixel, Anki ẩn cả nút
  Edit. Mở rộng cửa sổ, hoặc chọn một góc.
- **Thứ tự trên thanh** sau nút Edit là 🎤 của Voice Answer, 🗣 của nó, rồi ⚖.
- **Các góc:** 🎤 của Voice Answer và nút của Conversation View cũng có thể nằm ở góc. Hai thứ cùng
  một góc sẽ chồng lên nhau: hãy để chúng ở góc khác nhau.
- **Hide bottom bar during review** (tùy chọn của Anki) ẩn nhãn cùng với thanh. Chọn một góc để nhãn
  luôn hiện.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không thấy nhãn | Kiểm tra **Hiện nhãn**, và có một tính năng chấm điểm đang bật. Rồi mở thẻ tiếp theo. |
| Một tính năng bạn đã bật không có trong nhãn | Nó không tác động lên thẻ này. Bảng chi tiết liệt kê nó mờ đi, kèm lý do. |
| Gõ ghi *không áp dụng* | Thẻ không có [ô gõ](../glossary/README.vi.md#ô-gõ) của Anki. |
| Auto Flip ghi *tạm dừng (Ctrl+J)* | Mỗi phiên Auto Flip bắt đầu ở trạng thái tạm dừng: nhấn `Ctrl+J`. |
| Nhãn che một phần thẻ | Đặt **Nhãn nằm ở đâu** về **Thanh dưới cùng, sau nút Edit** hoặc một góc khác, hoặc bật **Chỉ hiện biểu tượng**. |
| Sau nút **Edit** chỉ có ⚖, hoặc không có gì | Cửa sổ quá hẹp. Mở rộng nó, hoặc chọn một góc. |
| Cảnh báo dưới hàng của Overdue Guard | Nó chạy trước một bộ chấm trong **Thứ tự chấm**: kéo nó xuống lại, hoặc nhấn **Đặt lại mặc định**. |
| Memory Stages không có trong nhãn | Nó không chấm gì. Một cú bấm hay bài kiểm tra được liệt kê dưới Answer Grading. |

## Ở đâu

- *Tools → Omnia* → nút ⚙ bên trái mục **Chấm điểm** → tab **Grading Status**, với **Thứ tự chấm**
  dưới phần cài đặt của nó.
- Trong màn hình ôn: thanh dưới cùng của Anki, sau nút **Edit**, hoặc góc mà **Nhãn nằm ở đâu** chọn.
