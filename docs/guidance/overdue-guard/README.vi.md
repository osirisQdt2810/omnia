# Overdue Guard

## Cách dùng

Overdue Guard dành cho những thẻ bạn để [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn) lâu. Trên thẻ như vậy, Good hay Easy mà bạn
chưa thật sự đạt bị hạ xuống Hard, và Hard đưa thẻ quay lại sớm thay vì đẩy nó đi xa.

Bạn quay lại một deck sau một thời gian nghỉ:

1. **Bật tính năng.** **Đường đi của điểm** ở đầu trang thử với một thẻ ví dụ: chọn [interval](../glossary/README.vi.md#interval), số
   ngày trễ, nút bạn nhấn và **câu trả lời đến từ** đâu. Nó cho thấy từng bước và Anki nhận điểm
   gì.
   - Thẻ tính là quá hạn khi *số ngày trễ ÷ interval* đạt **Trễ ít nhất** (`0.8×`) và số ngày trễ
     đạt **Và trễ ít nhất** (`2 ngày`).

   | Interval | Số ngày trễ | Quá hạn? |
   |---|---|---|
   | 10 ngày | 3 | Không: 0.3× |
   | 10 ngày | 8 | Có: 0.8× |
   | 1 ngày | 1 | Không: dưới **Và trễ ít nhất** |

   ![Trang của Overdue Guard: Đường đi của điểm đưa một thẻ ví dụ tới "Anki nhận", rồi các cài đặt](images/01-grade-path.vi.png)

   Nút ⓘ sau **Trễ ít nhất** đưa ra quy tắc dưới dạng công thức, kèm ví dụ:

   ![Nút ⓘ của Trễ ít nhất đang mở, chia thành các phần có tiêu đề in đậm](images/04-info-sections.vi.png)
2. **Gặp một thẻ trễ.** Nhãn sau nút **Edit** có *Quá hạn*: nó sẽ tác động lên thẻ này.

   ![Thanh dưới cùng ở mặt câu hỏi: nhãn ghi "Quá hạn"](images/02-question.vi.png)
3. **Hiện đáp án.** Các nút của Anki hiện [interval mới](../glossary/README.vi.md#interval-mới) của từng điểm. Khi **Display Interval**
   đang bật, Hard ghi *1mo → 12d*: Overdue Guard giới hạn thời gian chờ của nó. Good và Easy giữ
   thời gian của Anki. Nhãn sau nút **Edit** ghi *→ Hard do Overdue Guard*, và bảng chi tiết của nó
   nêu lý do.

   ![Mặt đáp án: "→ Hard do Overdue Guard", lý do trong bảng chi tiết, và nhãn interval](images/03-answer.vi.png)
4. **Trả lời.** Điều xảy ra tùy vào điểm đến từ đâu:

   | Điểm của bạn trên thẻ quá hạn | Anki nhận |
   |---|---|
   | Again | Again. Không bao giờ bị đổi. |
   | Một lần nhấn nút (của bạn, hay Good của Auto Flip): Hard, Good hoặc Easy | Hard, với [giới hạn Hard](../glossary/README.vi.md#giới-hạn-hard). Chỉ thành Again khi [Force Again](terms.vi.md#force-again) đang bật. |
   | Good hay Easy [đã đo](../glossary/README.vi.md#điểm-đã-đo) từ một [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin) | Good hay Easy: bạn đã chứng tỏ là vẫn nhớ. |
   | Good hay Easy đã đo từ câu trả lời không đáng tin | Hard, với giới hạn Hard. |
   | Hard đã đo | Hard, với giới hạn Hard. Điểm đã đo không bao giờ thành Again. |

   - [Giới hạn Hard](../glossary/README.vi.md#giới-hạn-hard) là [interval cũ](../glossary/README.vi.md#interval-cũ) × **Hard khi trễ chờ tối đa** (`1.2×`), và tối đa
     **…và tối đa** ngày khi bạn đặt mục đó. Nó chỉ rút ngắn: thẻ quay lại theo giới hạn hoặc theo
     Hard của chính Anki, cái nào sớm hơn. Điểm được ghi vẫn là Hard.
   - Các [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin) được tick trong **Câu trả lời đáng tin**: **Câu trả lời gõ giữ điểm**
     và **Câu trả lời nói giữ điểm** bật, **Lựa chọn và bài kiểm tra giữ điểm** tắt. Chọn đúng cho thấy bạn nhận ra
     đáp án, chưa chắc bằng tự nhớ ra.

### Ví dụ

Bạn nhấn Good ngày 1/11, và FSRS xếp lịch 10 ngày: thẻ đến hạn ngày 11/11. Bạn mở nó ngày 31/12,
trễ 50 ngày.

1. Ở mặt sau, các nút hiện [interval mới](../glossary/README.vi.md#interval-mới): Again *10m*, Hard *1mo*, Good *1.4mo*, Easy *2.3mo*.
   Chúng có tính 50 ngày trễ ([thưởng ôn trễ](../glossary/README.vi.md#thưởng-ôn-trễ)).
2. Thẻ [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn): trễ 50 ngày, ít nhất 0.8 × 10 ngày, và ít nhất 2 ngày.
3. [Giới hạn Hard](../glossary/README.vi.md#giới-hạn-hard) là [interval cũ](../glossary/README.vi.md#interval-cũ) × 1.2: 10 × 1.2 = 12 ngày.
4. Khi Display Interval đang bật, Hard ghi *1mo → 12d*; Good và Easy giữ thời gian của Anki.
5. Anki nhận:
   - **Không đo**: bạn nhấn Good, hoặc Auto Flip nhấn. Hard, và thẻ quay lại sau 12 ngày. Chỉ khi
     [Force Again](terms.vi.md#force-again) đang bật thì nó mới thành Again.
   - **[Đã đo](../glossary/README.vi.md#điểm-đã-đo)**: bạn gõ đáp án, với Answer Grading đang bật: Good được giữ (quay lại sau
     1.4 tháng). Nếu thay vào đó bạn bấm đúng một lựa chọn: Hard, quay lại sau 12 ngày. Overdue
     Guard không bao giờ đổi điểm đã đo thành Again.

## Lưu ý

- **[Điểm đã đo](../glossary/README.vi.md#điểm-đã-đo)** của Answer Grading hay Voice Answer chỉ được giữ khi loại câu trả lời của nó là
  [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin): mặc định, một cú bấm vào choice của Memory Stages thì không.
  [Thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm): xem [Grading Status](../grading-status/README.md); đưa Overdue Guard lên trên một bộ
  chấm ở đó sẽ làm mất sự bảo vệ của nó.
- **Good của Auto Flip** là một lần bấm nút: nó bị hạ như một lần bấm.
- **Thẻ mới và thẻ đang học** không có [interval](../glossary/README.vi.md#interval) tính bằng ngày: chúng không bao giờ [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn).
- **Với FSRS:** [FSRS](../glossary/README.vi.md#fsrs-stability-và-retrievability) đã tính đến việc trễ hạn, và Again ghi thẻ là đã quên. Hãy giữ
  [Force Again](terms.vi.md#force-again) (**Again khi Hard vẫn chờ quá**) ở *Không bao giờ*, mặc định của nó.
- **Giới hạn Hard là một lần xếp lịch lại sau khi trả lời.** Lịch sử ôn vẫn ghi Hard; *Set Due
  Date* của Anki dời thẻ tới giới hạn. Một lần hoàn tác lấy lại cả hai.
- **Trong filtered deck** (như Custom Study), thẻ quá hạn được trả lời Hard sẽ về lại deck gốc
  khi thời gian chờ của nó bị rút ngắn: *Set Due Date* đưa thẻ ra khỏi filtered deck.
- **Thời gian Anki ghi trên các nút** không biết tới Overdue Guard. Bật **Display Interval** để
  xem thời gian thật.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Bạn nhấn Good mà thẻ bị chấm Hard hoặc Again | Overdue Guard coi thẻ là [quá hạn](../glossary/README.vi.md#đến-hạn-và-quá-hạn). Bảng chi tiết của nhãn nêu lý do, ví dụ *Trễ 12 ngày với interval 10 ngày*. |
| Câu trả lời đã đo trên thẻ trễ thành Hard | Loại của nó không được tick trong [Câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin): bảng chi tiết ghi, ví dụ, *một lựa chọn hoặc bài kiểm tra không thuộc loại câu trả lời đáng tin*. Tick nó để giữ các điểm đó. |
| Quá nhiều thẻ thành Again | Đặt **Again khi Hard vẫn chờ quá** thành *Không bao giờ*, hoặc tăng nó lên. |
| Một Hard khi trễ quay lại sớm hơn thời gian Anki ghi trên nút Hard | Đó là [giới hạn Hard](../glossary/README.vi.md#giới-hạn-hard). Tăng **Hard khi trễ chờ tối đa** để chờ lâu hơn. |
| Thẻ chỉ trễ một hai ngày cũng bị bắt | Tăng **Và trễ ít nhất** hoặc **Trễ ít nhất**. |
| Đường đi của điểm ghi [interval](../glossary/README.vi.md#interval) "khoảng" | Đó là ước tính theo tùy chọn deck mặc định của Anki. Các điểm nó hiện là của quy tắc thật. |
| Một thẻ trễ rất lâu không bị hạ | Điểm của nó đã được [đo](../glossary/README.vi.md#điểm-đã-đo) từ một [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin), hoặc đó là thẻ mới hay thẻ đang học. |
| Display Interval và thời gian Anki ghi trên một nút khác nhau | Bình thường với thẻ quá hạn: Display Interval hiện điều Overdue Guard sẽ làm. |

## Ở đâu

- *Tools → Omnia* → **Overdue Guard**, trong mục **Chấm điểm**: công tắc, Đường đi của điểm và các
  cài đặt.
- **Note type / thẻ** cạnh **Hướng dẫn** trên trang đó: quy tắc quá hạn và giới hạn Hard
  [riêng của một note type hay một thẻ](../glossary/README.vi.md#cài-đặt-theo-note-type).
- [Thuật ngữ của Overdue Guard](terms.vi.md): các từ chỉ nó dùng; các từ dùng chung nằm trong
  [bảng thuật ngữ](../glossary/README.vi.md).
