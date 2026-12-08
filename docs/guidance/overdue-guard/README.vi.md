# Overdue Guard

## Cách dùng

Overdue Guard hạ Good hoặc Easy xuống Hard ở thẻ bạn để [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn) lâu. Một điểm bạn chưa thật sự đạt
không đẩy thẻ đi xa thêm nữa.

Bạn quay lại một deck sau một thời gian nghỉ:

1. **Bật tính năng.** **Đường đi của điểm** ở đầu trang thử với một thẻ ví dụ: chọn [interval](../glossary/README.vi.md#interval), số
   ngày trễ và nút bạn nhấn, nó cho thấy Anki nhận điểm gì.
   - Thẻ tính là quá hạn khi *số ngày trễ ÷ interval* đạt **Trễ ít nhất** (`0.8×`) và số ngày trễ
     đạt **Và trễ ít nhất** (`2 ngày`).

   | Interval | Số ngày trễ | Quá hạn? |
   |---|---|---|
   | 10 ngày | 3 | Không: 0.3× |
   | 10 ngày | 8 | Có: 0.8× |
   | 1 ngày | 1 | Không: dưới **Và trễ ít nhất** |

   ![Trang của Overdue Guard: Đường đi của điểm đưa một thẻ ví dụ tới "Anki nhận", rồi các cài đặt](images/01-grade-path.vi.png)
2. **Gặp một thẻ trễ.** Một thẻ có interval 4 ngày hiện ra trễ 4 ngày. Nhãn sau nút **Edit** có
   *Quá hạn*: nó sẽ tác động lên thẻ này.

   ![Thanh dưới cùng ở mặt câu hỏi: nhãn ghi "Quá hạn"](images/02-question.vi.png)
3. **Hiện đáp án.** Nhãn ghi *→ Hard do Overdue Guard*. Bảng chi tiết của nó nêu lý do:
   *Trễ 4 ngày với interval 4 ngày*. Khi **Display Interval** đang bật, *interval: 6d* là interval
   thẻ thật sự nhận.
   - Nhấn Good: Hard được ghi lại. Again không bao giờ bị đổi.
   - Khi Hard vẫn chờ lâu hơn **Again khi Hard vẫn chờ quá** (`7 ngày`), điểm thành Again.
     *Không bao giờ* giữ nó ở Hard.

   ![Mặt đáp án: "→ Hard do Overdue Guard", lý do trong bảng chi tiết, và "interval: 6d"](images/03-answer.vi.png)

## Lưu ý

- **[Điểm đã đo](../glossary/README.vi.md#điểm-đã-đo) được giữ nguyên.** Điểm của Typing Accuracy, Voice Answer hay bài kiểm tra của
  Memory Stages được giữ, dù thẻ trễ bao lâu. [Thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm): xem
  [Grading Status](../grading-status/README.md).
- **Good của Auto Flip** là một lần bấm nút: nó bị hạ như một lần bấm.
- **Thẻ mới và thẻ đang học** không có [interval](../glossary/README.vi.md#interval) tính bằng ngày: chúng không bao giờ [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn).
- **Với FSRS:** [FSRS](../glossary/README.vi.md#fsrs-stability-và-retrievability) đã tính đến việc trễ hạn, và Again ghi thẻ là đã quên. Cân nhắc đặt **Again
  khi Hard vẫn chờ quá** thành *Không bao giờ*.
- **Thời gian Anki ghi trên nút Good** không biết tới Overdue Guard. **Display Interval** hiện
  interval thật.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Bạn nhấn Good mà thẻ bị chấm Hard hoặc Again | Overdue Guard coi thẻ là [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn). Bảng chi tiết của nhãn nêu lý do, ví dụ *Trễ 12 ngày với interval 10 ngày*. |
| Quá nhiều thẻ thành Again | Đặt **Again khi Hard vẫn chờ quá** thành *Không bao giờ*, hoặc tăng nó lên. |
| Thẻ chỉ trễ một hai ngày cũng bị bắt | Tăng **Và trễ ít nhất** hoặc **Trễ ít nhất**. |
| Đường đi của điểm ghi [interval](../glossary/README.vi.md#interval) "khoảng" | Đó là ước tính theo tùy chọn deck mặc định của Anki. Các điểm nó hiện là của quy tắc thật. |
| Một thẻ trễ rất lâu không bị hạ | Điểm của nó đã được đo (gõ, nói hoặc kiểm tra), hoặc đó là thẻ mới hay thẻ đang học. |
| Display Interval và thời gian trên nút Good của Anki khác nhau | Bình thường với thẻ quá hạn: Display Interval hiện interval sau khi Overdue Guard tác động. |

## Ở đâu

- *Tools → Omnia* → **Overdue Guard**, trong mục **Chấm điểm**: công tắc, Đường đi của điểm và các
  cài đặt.
