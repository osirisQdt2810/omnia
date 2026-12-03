# Grading Status

Một vài tính năng của Omnia có thể đổi điểm mà một thẻ nhận được: **Typing Accuracy** chấm theo
những gì bạn gõ, **Memory Stages** chấm theo một câu đố trong card template, **Overdue Guard** hạ
điểm của thẻ bạn để quá lâu, và **Auto Flip** trả lời Good thay bạn sau một khoảng chờ. Khi bật vài
tính năng cùng lúc, rất dễ quên tính năng nào đang hoạt động, và rồi một thẻ bị chấm Hard trông như
một điều bí ẩn.

Grading Status đặt một nhãn nhỏ ở một góc màn hình ôn, cho biết những tính năng nào sẽ tác động lên
thẻ đang hiện, và thẻ sắp được chấm điểm gì.

## Nhãn hiện gì

**Ở mặt câu hỏi**, những tính năng sẽ tác động lên thẻ này:

> ⚖ Tự lật Good · Gõ · Quá hạn

Tính năng đang bật nhưng không động tới thẻ này (không có ô gõ, thẻ chưa quá hạn, Auto Flip đang tạm
dừng) không có mặt trong nhãn. Khi không tính năng nào tác động, nhãn ghi *nút bạn nhấn được giữ
nguyên*: nút bạn nhấn chính là điểm. Khi mọi tính năng chấm điểm đều tắt thì không có nhãn nào.

Nếu một tính năng đã quyết định điểm của thẻ trước, một dòng thứ hai nhỏ hơn sẽ cho biết, ví dụ
*Thẻ trước: Hard do Overdue Guard*.

**Ở mặt đáp án**, điểm thẻ sắp nhận và ai quyết định:

> ⚖ → Hard do Overdue Guard

- *→ Good do Typing Accuracy*: câu bạn gõ đã được đo; điểm đó thay cho nút bạn nhấn, nút nào cũng
  vậy.
- *→ Hard do Overdue Guard*: thẻ đang quá hạn, nên Good bị hạ xuống Hard (hoặc Again, với thẻ đã để
  quá lâu).
- *→ Good do Auto Flip*: Auto Flip sẽ trả lời Good khi đồng hồ của nó hết giờ.
- *→ nút bạn nhấn được giữ nguyên*: không gì đổi nút bạn nhấn.

Câu trả lời gõ hoặc câu đố trong template được chấm một chút sau khi đáp án hiện ra; nhãn tự cập nhật
khi có điểm.

## Bảng chi tiết

Rê chuột lên nhãn, hoặc nhấn vào để giữ nó mở, để xem mọi tính năng đang hoạt động, mỗi tính năng có:

- **trạng thái** của nó, như *đang bật*, *đã đo: Good*, *quá hạn → Hard*, *đang chờ trả lời bài
  kiểm tra*, *tạm dừng (Ctrl+J)* hoặc *không áp dụng*;
- **một dòng lý do**, như *Trễ 12 ngày với interval 10 ngày* hoặc *Gõ đúng 82%*.

Tính năng không tác động lên thẻ này được liệt kê mờ đi. Ở mặt đáp án, khi đã có điểm đo được (từ
phần gõ hoặc câu đố), Overdue Guard hiện là *nhường lại*: nó chỉ hạ những điểm không do đo đạc.

Ở mặt câu hỏi, bảng còn cho biết kết quả của thẻ trước và lý do. Nhấn vào nhãn lần nữa để đóng bảng.

Tính năng đang tắt không bao giờ được liệt kê.

## Ở đâu

*Tools → Omnia* → mục **Chấm điểm** → nút **Trạng thái chấm điểm** ở góc trên bên phải, cạnh tên
mục. Grading Status không phải một tính năng để bật: nhãn lúc nào cũng có sẵn, và nút này mở phần
cài đặt của nó:

- **Hiện nhãn**: bật sẵn; tắt đi để bỏ nhãn. Nếu trước đây bạn đã tắt Grading Status trong một phiên
  bản Omnia cũ, nhãn bắt đầu ở trạng thái ẩn; bật mục này để nhãn hiện lại.
- **Vị trí**: góc của vùng thẻ nơi nhãn nằm: trên bên phải (mặc định), trên bên trái, dưới bên phải
  hoặc dưới bên trái. Dưới bên phải chừa chỗ cho vòng đếm ngược của Auto Flip.
- **Chỉ biểu tượng**: chỉ hiện biểu tượng ⚖; rê chuột hoặc nhấn vào để xem phần còn lại.

Nhấn **Lưu**; nhãn theo cài đặt mới từ thẻ kế tiếp.

Nhãn nổi trên thẻ mà không đẩy thẻ đi. Nó không bao giờ che các nút trả lời của Anki, và các góc trên
chừa chỗ cho cờ và ngôi sao đánh dấu của Anki.

## Ẩn nhãn

- Muốn nhãn không vướng mà vẫn ở ngay đó khi cần, bật **Chỉ biểu tượng**.
- Muốn bỏ hẳn, tắt **Hiện nhãn**.

## Khi có gì đó không đúng

- **Không thấy nhãn.** Kiểm tra **Hiện nhãn** đang bật (nút **Trạng thái chấm điểm** trong mục
  Chấm điểm) và có ít nhất một tính năng chấm điểm (Typing Accuracy, Memory Stages, Overdue Guard,
  Auto Flip) đang bật, rồi mở thẻ tiếp theo: nhãn được vẽ khi một thẻ hiện ra.
- **Một tính năng bạn đã bật không được liệt kê.** Nó chỉ được liệt kê khi đang bật; tính năng đang
  bật nhưng không tác động lên thẻ này có trong bảng chi tiết, mờ đi, kèm lý do.
- **Gõ được liệt kê là "không áp dụng".** Mặt trước của thẻ không có ô gõ, nên không có gì để đo.
- **Memory Stages không được liệt kê cho một thẻ câu đố.** Nó được liệt kê ngay khi template báo
  điểm. Trước đó, nó chỉ được liệt kê là *đang chờ trả lời bài kiểm tra* khi template gửi điểm theo
  cách mà [hướng dẫn Memory Stages](../memory-stages/README.md) mô tả.
- **Auto Flip ghi "tạm dừng (Ctrl+J)".** Auto Flip bắt đầu ở trạng thái tạm dừng mỗi phiên; nhấn
  Ctrl+J trong màn hình ôn để chạy nó.
- **Nhãn che mất một phần thẻ.** Dời nó sang góc khác, hoặc bật **Chỉ biểu tượng**.
