# Grading Status

## Cách dùng

Grading Status cho bạn biết tính năng nào sẽ chấm thẻ này, và vì sao. Đó là một nhãn nhỏ ở thanh
dưới cùng của Anki, sau nút **Edit**.

Bạn ôn một thẻ gõ trong lúc Auto Flip đang chạy và Overdue Guard đang bật:

1. **Tìm cài đặt của nó.** Nhãn bật sẵn. Cài đặt nằm ở *Tools → Omnia* → nút ⚙ bên trái mục
   **Chấm điểm** (**Cài đặt: Chấm điểm**) → tab **Grading Status**.
   - Tắt **Hiện nhãn** để bỏ nhãn. **Chỉ biểu tượng** chỉ giữ lại ⚖.
   - **Vị trí** dời nhãn từ **Thanh dưới cùng, sau nút Edit** sang một góc của thẻ.

   ![Tab Grading Status: bản xem trước của nhãn, rồi Hiện nhãn, Vị trí và Chỉ biểu tượng](images/01-tab.vi.png)
2. **Đọc mặt câu hỏi.** Nhãn liệt kê các tính năng sẽ tác động lên thẻ này:
   *⚖ Tự lật Good · Gõ · Quá hạn*.
   - Tính năng nào không đụng tới thẻ này thì không có trong nhãn. Khi không có tính năng nào, nhãn
     ghi *nút bạn nhấn được giữ nguyên*.

   ![Thanh dưới cùng: "⚖ Tự lật Good · Gõ · Quá hạn"](images/02-question.vi.png)
3. **Đọc mặt đáp án.** Bạn gõ từ, thiếu một chữ cái. Giờ nhãn cho biết điểm sắp được chấm:
   *→ Good do Typing Accuracy*.
   - Khi cửa sổ hẹp, thanh dưới cùng cắt bớt nhãn. **Vị trí** có thể đặt nó ở một góc, như trong
     hình.

   | Nhãn ghi | Nghĩa là |
   |---|---|
   | *→ Good do Typing Accuracy* | Câu bạn gõ đã được đo; điểm đó thay cho nút bạn nhấn. |
   | *→ Hard do Overdue Guard* | Thẻ [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn), nên Good bị hạ xuống Hard (hoặc Again khi bật [Force Again](../overdue-guard/terms.vi.md#force-again)). |
   | *→ Good do Auto Flip* | Auto Flip sẽ nhấn Good khi hết giờ. |
   | *→ nút bạn nhấn được giữ nguyên* | Không gì đổi nút bạn nhấn. |

   ![Mặt đáp án: "→ Good do Typing Accuracy" ở góc trên bên phải](images/03-answer.vi.png)
4. **Mở bảng chi tiết.** Đưa chuột lên nhãn, hoặc nhấn vào để giữ bảng mở. Mỗi tính năng hiện
   trạng thái và một dòng lý do. Trên một thẻ gõ bị trễ, Overdue Guard ghi *giữ điểm đo Good* khi
   [điểm đã đo](../glossary/README.vi.md#điểm-đã-đo) đạt [mức tin cậy](../glossary/README.vi.md#mức-tin-cậy) của nó, hoặc *Hard: 31 ngày → 12 ngày* khi điểm số dưới
   mức đó (*đo được 85% < 100%*). Một tính năng bị làm mờ là không tác động lên thẻ này: rê chuột
   lên nó để xem.
   - Nhấn lần nữa, nhấn `Esc` hoặc nhấn vào thẻ để đóng.

   ![Bảng chi tiết: Auto Flip sẽ chấm Good, Typing Accuracy đã đo Good với 89%, và trạng thái của Overdue Guard](images/04-panel.vi.png)

## Lưu ý

- **Tính năng nào thắng.** Nhiều tính năng có thể đổi điểm của cùng một thẻ. Mỗi tính năng **chỉ tác
  động lên những thẻ nó áp dụng**, và chúng chạy **theo một thứ tự cố định**, mỗi tính năng bắt đầu
  từ điểm mà tính năng trước để lại, nên **tính năng cuối cùng có tác động sẽ quyết định**.

  | Thứ tự | Tính năng | Áp dụng cho | Loại điểm |
  |---|---|---|---|
  | 0 | **Nút bạn bấm** | Mọi thẻ: nút bạn nhấn, hoặc Good của Auto Flip | Điểm ban đầu |
  | 1 | **Typing Accuracy** | Thẻ có [ô gõ](../glossary/README.vi.md#ô-gõ) | [Đo được](../glossary/README.vi.md#điểm-đã-đo) |
  | 2 | **Voice Answer** | [Thẻ nói](../voice-answer/terms.vi.md#thẻ-nói) có liệt kê [cụm từ khóa](../glossary/README.vi.md#cụm-từ-khóa), khi bật **Chấm thẻ nói theo độ bao phủ** | [Đo được](../glossary/README.vi.md#điểm-đã-đo) |
  | 3 | **Memory Stages** | Thẻ báo [điểm bài kiểm tra](../memory-stages/terms.vi.md#điểm-bài-kiểm-tra) | [Đo được](../glossary/README.vi.md#điểm-đã-đo) |
  | 4 | **Overdue Guard** | Thẻ [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn), trừ khi [điểm đã đo](../glossary/README.vi.md#điểm-đã-đo) đạt [mức tin cậy](../glossary/README.vi.md#mức-tin-cậy) của nó | Quy tắc ước lượng |

  Hai quy tắc giải quyết mọi trường hợp:

  - **Tính năng sau thắng tính năng trước.** Bài kiểm tra của Memory Stages trên thẻ gõ có tiếng nói
    cuối cùng so với Typing Accuracy.
  - **[Điểm đã đo](../glossary/README.vi.md#điểm-đã-đo) đạt [mức tin cậy](../glossary/README.vi.md#mức-tin-cậy) của Overdue Guard được giữ.** Dưới mức đó,
    Overdue Guard hạ Good hay Easy xuống Hard, không bao giờ xuống Again.

  | Bạn ôn | Điểm cuối cùng |
  |---|---|
  | Thẻ gõ, đúng 89%, trễ ba tháng, bạn nhấn Good | **Hard**: [đã đo](../glossary/README.vi.md#điểm-đã-đo) nhưng dưới [mức tin cậy](../glossary/README.vi.md#mức-tin-cậy) (100%), và thời gian chờ bị giới hạn ([giới hạn Hard](../glossary/README.vi.md#giới-hạn-hard)) |
  | Thẻ không có ô gõ, trễ ba tháng, bạn nhấn Good | **Hard**: bị hạ vì quá hạn, và thời gian chờ bị giới hạn |
  | Thẻ gõ mà [template](../glossary/README.vi.md#card-template) còn báo điểm bài kiểm tra | **Điểm của bài kiểm tra**: bài kiểm tra chạy sau cùng |
  | Thẻ không tính năng nào áp dụng | **Nút bạn nhấn** |

  Nhãn hiển thị kết quả của thứ tự này trên mọi thẻ: *→ Good by Typing Accuracy*.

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
| Nhãn che một phần thẻ | Đặt **Vị trí** về **Thanh dưới cùng, sau nút Edit** hoặc một góc khác, hoặc bật **Chỉ biểu tượng**. |
| Sau nút **Edit** chỉ có ⚖, hoặc không có gì | Cửa sổ quá hẹp. Mở rộng nó, hoặc chọn một góc. |
| Memory Stages không có trong nhãn ở một thẻ kiểm tra | Nó hiện khi [template](../glossary/README.vi.md#card-template) báo điểm: xem [Memory Stages cho người viết template](../memory-stages/templates.md). |

## Ở đâu

- *Tools → Omnia* → nút ⚙ bên trái mục **Chấm điểm** → tab **Grading Status**.
- Trong màn hình ôn: thanh dưới cùng của Anki, sau nút **Edit**, hoặc góc mà **Vị trí** chọn.
