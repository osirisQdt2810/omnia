# Typing Accuracy

## Cách dùng

Typing Accuracy chấm câu trả lời bạn gõ theo mức độ đúng. Một câu suýt đúng không bị chấm như câu
bỏ trống.

Bạn học một thẻ từ vựng bắt gõ từ:

1. **Bật tính năng.** Trang của nó có **Các dải điểm**: một thanh trượt với ba mốc, **Again khi
   dưới**, **Mốc đạt** và **Easy từ**. Mặc định, điểm dưới `0.70` là Hard, còn lại là Good.
   - Kéo một mốc, hoặc nhấn vào nó rồi dùng các phím mũi tên. Giá trị của mốc hiện phía trên nó.
   - Nhấn vào một dải để chuyển nó sang **Không**: khi đó nút bạn nhấn được tính trong dải ấy.

   ![Trang của Typing Accuracy: thanh Các dải điểm, Hard dưới 0.7 và Good phía trên](images/01-bands.vi.png)
2. **Gõ câu trả lời.** Thẻ hỏi *to make someone extremely interested*. Bạn gõ `fasinate` rồi nhấn
   `Enter`. Chỉ thẻ có [ô gõ](../glossary/README.vi.md#ô-gõ) của chính Anki mới được chấm.

   ![Mặt câu hỏi: "fasinate" được gõ vào ô gõ của Anki](images/02-typing.png)
3. **Xem điểm.** Mặt đáp án hiện phép so sánh của Anki. Nhãn sau nút **Edit** ghi
   *→ Good do Typing Accuracy*; bảng chi tiết của nó ghi *Gõ đúng 89%*.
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

## Lưu ý

- **Nút bạn bấm không được tính** trên thẻ [đã đo](../glossary/README.vi.md#điểm-đã-đo): điểm của dải thay cho nó, kể cả Good của Auto
  Flip. Easy sau một câu gõ đúng hoàn toàn vẫn là Good khi chưa có dải Easy.
- **Các tính năng chấm điểm khác:** bài kiểm tra của [template](../glossary/README.vi.md#card-template) do Memory Stages chấm đến sau và
  thắng. Trên thẻ quá hạn, Overdue Guard chỉ giữ điểm của bạn từ [mức tin cậy](../glossary/README.vi.md#mức-tin-cậy) (100%); dưới mức
  đó, Good hay Easy thành Hard. [Thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm): xem [Grading Status](../grading-status/README.md).
- **Chỉ ô gõ của chính Anki được tính.** [Ô gõ](../glossary/README.vi.md#ô-gõ) riêng của template không
  được thấy. Ô gõ mà Memory Stages thêm vào là ô của Anki.
- **Voice Answer:** những gì bạn nói vào một thẻ gõ được chấm ở đây, như khi gõ.
- **Auto Flip:** ở chế độ *Tự động*, nó lật thẻ trong lúc bạn đang gõ. **Đáp án hiện trong** bằng
  `0` có thể chấm trước khi điểm số kịp tới.
- **Câu trả lời trống** được 0 điểm: nó rơi vào dải thấp nhất (mặc định là Hard).
- **Điểm số không phải "số chữ đúng".** Khi bạn sai, Anki hiện hai dòng. Mọi ký tự được đánh dấu
  trên cả hai dòng đều được tính.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có điểm nào được chọn | Thẻ không có [ô gõ](../glossary/README.vi.md#ô-gõ) của Anki, hoặc dải đó đang ở **Không**. |
| Luôn là **Hard** | Câu trả lời để trống, hoặc **Mốc đạt** cao hơn bạn nghĩ: kiểm tra giá trị phía trên mốc của nó. |
| Không bao giờ ra **Again** | Không có dải Again: **Again khi dưới** đang là `0`. |
| Không bao giờ ra **Easy** | **Easy từ** đang ghi *tắt*, hoặc cao hơn mức bạn đạt được (`1.00` cần gõ đúng hoàn toàn). |
| Điểm thay đổi sau khi đồng bộ | Một thiết bị dùng Omnia cũ hơn đã lưu cài đặt riêng: cập nhật Omnia ở đó nữa. |
| Nhãn [interval](../glossary/README.vi.md#interval) hiện sai điểm | Omnia bản cũ vẽ nhãn trước khi chọn điểm: cập nhật Omnia. |

## Ở đâu

- *Tools → Omnia* → **Typing Accuracy**, trong mục **Chấm điểm**: công tắc và **Các dải điểm**.
- **Note type** cạnh **Hướng dẫn** trên trang đó: các dải điểm [riêng của một note type](../glossary/README.vi.md#cài-đặt-theo-note-type).
- **Hiện thống kê** trên cùng trang thêm bảng Typing Accuracy vào màn hình *Statistics* của Anki.
