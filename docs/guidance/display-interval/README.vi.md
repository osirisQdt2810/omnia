# Display Interval

## Cách dùng

Display Interval hiện [interval](../glossary/README.vi.md#interval) thật của lần ôn tới ở mặt đáp án: khi nào thẻ quay lại.

Bạn ôn như thường và muốn biết khi nào một thẻ quay lại:

1. **Bật nó.** *Tools → Omnia* → nút ⚙ bên trái mục **Chấm điểm** (**Cài đặt: Chấm điểm**) → tab
   **Display Interval** → **Hiện interval**.
   - Bản xem trước hiện nhãn trên thanh trả lời sáng và tối của Anki, và cho biết nhãn có dễ đọc
     không. Chọn **Màu chữ của nhãn** khác nếu nó ghi *khó đọc*.

   ![Tab Display Interval: bản xem trước trên thanh sáng và tối của Anki, rồi Hiện interval và Màu chữ](images/01-tab.vi.png)
2. **Hiện đáp án.** Ở góc dưới bên phải của thanh, nhãn ghi *interval: 11d*: thẻ quay lại sau 11
   ngày nếu bạn nhấn Good.

   | Nhãn | Nghĩa là |
   |---|---|
   | `<5m` / `25m` | phút |
   | `3h` | giờ |
   | `11d` | ngày |
   | `2mo` | tháng |
   | `1.3y` | năm |

   ![Thanh trả lời: "interval: 11d" ở góc dưới bên phải](images/02-label.png)
3. **Gặp một thẻ quá hạn.** Khi Overdue Guard đang bật, một thẻ trễ sẽ bị chấm Hard. Nhãn ghi
   *interval: 12d*. Good và Easy giữ thời gian của Anki: nhãn sau nút **Edit** (*→ Hard do
   Overdue Guard*) đã cho biết nhấn chúng sẽ thành Hard.
   [Giới hạn Hard](../glossary/README.vi.md#giới-hạn-hard) của Overdue Guard rút ngắn thời gian chờ của Hard, nên nút Hard ghi
   [interval mới](../glossary/README.vi.md#interval-mới) của Anki, rồi interval đã giới hạn: *1mo → 12d*.

   ![Thanh trả lời của một thẻ quá hạn: Hard ghi "1mo → 12d", Good và Easy giữ thời gian của Anki, nhãn ghi "interval: 12d"](images/03-overdue.vi.png)

## Lưu ý

- **Nó hiện điểm; nó không bao giờ đổi điểm.** Ai quyết định điểm: xem
  [Grading Status](../grading-status/README.md).
- **Đưa vào card template** đưa [interval](../glossary/README.vi.md#interval) cho [template](../glossary/README.vi.md#card-template), nhưng chỉ khi một tính năng đổi điểm
  (Overdue Guard, Answer Grading) đang bật.
- **Câu trả lời gõ hoặc nói:** nhãn được vẽ lại một lát sau khi đáp án hiện ra, khi câu trả lời đã
  được chấm.
- **Bị ẩn** ở mặt câu hỏi, và khi bật **Hide bottom bar during review** của Anki cho tới khi bạn đưa
  chuột xuống.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không thấy nhãn | Nhãn chỉ hiện ở mặt đáp án. Kiểm tra **Hiện interval** (⚙ Cài đặt: Chấm điểm → Display Interval), rồi mở thẻ tiếp theo. |
| Nhãn khác thời gian trên nút Good | Bình thường khi một tính năng của Omnia sẽ đổi điểm. Nhãn sau nút **Edit** cho biết tính năng nào. |
| Thời gian trên nút Hard ghi *1mo → 12d* | Overdue Guard giới hạn thời gian chờ của Hard trên thẻ trễ này. |
| Good và Easy hiện thời gian của Anki, nhưng nhãn sau nút **Edit** ghi *→ Hard do Overdue Guard* | Bình thường: nhấn chúng sẽ thành Hard trên thẻ trễ này, và thẻ quay lại sau thời gian ghi trên nút Hard. |
| Thời gian trên nút Hard trở về như Anki ghi một lát sau khi đáp án hiện ra | Answer Grading, Voice Answer hay bài kiểm tra đã đo câu trả lời: mọi nút giờ cho điểm đó, và nhãn sau nút **Edit** cho biết Overdue Guard làm gì với nó. |
| Nhãn đổi một lát sau khi đáp án hiện ra | Answer Grading hoặc Voice Answer đã chấm xong, và nhãn giờ hiện [interval](../glossary/README.vi.md#interval) của điểm đó. |
| Khó đọc trên giao diện của bạn | Chọn **Màu chữ của nhãn** khác: bản xem trước ghi *dễ đọc* cho giao diện nào đọc rõ. |

## Ở đâu

- *Tools → Omnia* → nút ⚙ bên trái mục **Chấm điểm** → tab **Display Interval**.
- Trong màn hình ôn: góc dưới bên phải của thanh trả lời.
