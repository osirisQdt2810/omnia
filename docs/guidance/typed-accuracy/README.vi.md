# Typing Accuracy

Với thẻ bắt bạn gõ đáp án, Anki đánh dấu từng ký tự bạn gõ là đúng, sai hay thiếu. Typing Accuracy
biến kết quả đó thành một điểm số, là số ký tự đúng chia cho tổng số ký tự Anki đánh dấu, rồi chọn
điểm ôn dựa trên điểm số này. Điểm được chọn ngay khi mặt đáp án hiện ra, và nút trả lời nào bạn nhấn
sau đó (kể cả Enter và Space) cũng ghi nhận đúng điểm này. Mọi kết quả cũng được lưu lại cho một bảng
thống kê trên màn hình Statistics của Anki.

Điểm số rơi vào một trong bốn dải, từ thấp đến cao, và mỗi dải luôn cho cùng một điểm:

| Điểm số | Điểm ôn |
|---|---|
| dưới mốc Again | Again |
| từ mốc Again tới dưới mốc đạt | Hard |
| từ mốc đạt tới dưới mốc Easy | Good |
| từ mốc Easy trở lên | Easy |

Mỗi mốc thuộc về dải phía trên nó: điểm số đúng bằng mốc đạt là Good. Một dải có thể được chuyển sang
**Không**: khi đó dải ấy không chọn điểm nào, và nút bạn nhấn được tính như bình thường.

Mặc định không có dải Again (mốc của nó ở `0`) và không có dải Easy, nên điểm chỉ là Hard (dưới mốc
đạt `0.70`) hoặc Good.

## Ở đâu

*Tools → Omnia* → ô **Typing Accuracy** → bật công tắc → *Thiết lập…*. Dòng **Các dải điểm** là một
thanh trượt với ba tay kéo (Again khi dưới, Mốc đạt, Easy từ) và bốn dải nằm giữa chúng. Dưới thanh
trượt, ô cạnh tên mỗi mốc nhận một giá trị chính xác (`0.72` cũng được, còn tay kéo thì nhích từng
bước `0.05`).

Nếu **Display Interval** đang bật, nhãn "interval: …" của nó hiện interval của điểm sẽ thật sự được
ghi nhận.

## Thiết lập

Typing Accuracy hoạt động trên thẻ có card template yêu cầu gõ đáp án, như note type có sẵn của Anki
**Basic (type in the answer)**.

- **Dời một mốc:** kéo tay kéo của nó, hoặc gõ giá trị vào ô của nó. Tay kéo dừng lại ở mốc bên cạnh;
  nó không bao giờ đẩy mốc khác đi theo.
- **Thêm dải Again:** kéo tay kéo bên trái lên khỏi `0`, ví dụ tới `0.40`. Với FSRS, một câu trả lời
  sai gần hết sẽ được ghi là đã quên, còn câu suýt đúng vẫn là Hard.
- **Thêm dải Easy:** khi chưa có dải này, tay kéo Easy chờ dưới dạng một vòng tròn rỗng ngay sau đầu
  phải của thanh trượt. Kéo nó vào, hoặc gõ giá trị vào ô **Easy từ**.
- **Chỉ cho Easy khi gõ đúng hoàn toàn:** kéo tay kéo Easy tới đầu phải của thanh trượt và thả ở đó,
  gõ `1` vào ô **Easy từ**, hoặc chọn tay kéo Easy rồi nhấn mũi tên phải cho tới khi nó ghi `1`. Dải
  Easy khi đó là một dải hẹp ở đầu phải.
- **Mọi câu đạt đều Easy:** đặt mốc Easy bằng mốc đạt.
- **Bỏ dải Easy:** kéo tay kéo của nó ra khỏi đầu phải của thanh trượt và thả ở đó, nhấn **End** khi
  đang chọn nó, xóa trống ô **Easy từ**, hoặc gõ `0` (hay bất kỳ giá trị nào dưới mốc đạt) vào ô đó.
- **Chuyển một dải sang Không:** nhấn vào dải đó. Nó sẽ ghi **Không**; nhấn lần nữa để bật lại.

Khi hai tay kéo nằm cùng một chỗ, nhấn vào đó rồi kéo: kéo sang phải lấy mốc cao hơn, kéo sang trái
lấy mốc thấp hơn. Khi đang chọn một tay kéo, phím mũi tên dời nó một bước, còn Page Up / Page Down
dời mười bước.

## Cách tính điểm số

Với mốc đạt `0.70`, mốc Easy `0.95` và không có dải Again, cho từ `necessary`:

| Bạn gõ | Điểm số | Điểm ôn |
|---|---|---|
| `necessary` | 1.00 | Easy |
| `necesary` | 0.89 | Good |
| `nesesary` | 0.74 | Good |
| `nesry` | 0.56 | Hard |
| không gõ gì | 0 | Hard |

Điểm số không phải là "số chữ cái đúng trên số chữ cái của từ". Khi bạn gõ sai, Anki hiện dòng bạn
gõ và, dưới một mũi tên, dòng đúng, và mọi ký tự được đánh dấu trên cả hai dòng đều được tính: chữ
khớp được tính hai lần, mỗi chỗ thiếu một lần. Các điểm số trên đây là đúng như phép so sánh của chính
Anki cho ra.

## Bảng thống kê

Khi **Hiện thống kê** đang bật, màn hình *Statistics* của Anki có thêm một thẻ Typing Accuracy: một
biểu đồ vòng và phần chia Good / Bad / Miss / Empty của các câu bạn đã gõ. Khi tắt, việc chấm điểm
vẫn chạy; chỉ bảng thống kê bị ẩn.

## Khi có gì đó không đúng

| Bạn thấy | Nguyên nhân thường gặp |
|---|---|
| Không có điểm nào được chọn | Thẻ không có field để gõ, hoặc dải đó đang được chuyển sang **Không** |
| Luôn là **Hard** | Câu trả lời để trống, hoặc mốc đạt cao hơn bạn nghĩ: kiểm tra giá trị trong ô của nó |
| Không bao giờ ra **Again** | Không có dải Again: mốc của nó đang ở `0` |
| Không bao giờ ra **Easy** | Không có dải Easy (ô của nó đang trống), hoặc mốc Easy cao hơn mức bạn đạt được (`1.00` cần gõ đúng hoàn toàn) |
| Điểm thay đổi sau khi đồng bộ | Một thiết bị dùng Omnia cũ hơn đã lưu cài đặt riêng của nó: cập nhật Omnia trên thiết bị đó nữa |
| Nhãn interval hiện sai điểm | Omnia bản cũ vẽ nhãn trước khi chọn điểm: cập nhật Omnia |
