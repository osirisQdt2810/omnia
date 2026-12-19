# Cultivation

## Cách dùng

Cultivation biến các lượt ôn thành một cấp độ từ vựng tiếng Anh mà bạn thấy tăng dần.
Cấp độ có hai tên: cấp CEFR (A1 đến C2) và một cảnh giới tu tiên (Luyện Khí, Trúc Cơ, …).

Bạn học các deck tiếng Anh trong một tuần và muốn thấy kết quả.

1. **Bật Cultivation.** Trang của nó hiện cấp độ, số từ bạn nhớ được lúc này, và còn bao nhiêu
   từ nữa để lên cấp. Ngày bạn bật là ngày bắt đầu.
   ![Cultivation, Tổng quan: cấp A1 · Luyện Khí, số từ đã tính và số từ còn lại](images/01-level.vi.png)
2. **Học như thường lệ, rồi bấm Làm mới.** **Hôm nay** cho biết các lượt ôn hôm nay thêm được
   bao nhiêu. **Chuỗi ngày**, **Tích lũy** và biểu đồ lịch sử đầy dần theo ngày.
   ![Cultivation, Tổng quan: Hôm nay, Tỉ lệ nhớ 30 ngày, Chuỗi ngày, Tích lũy, Từ và Quá hạn](images/02-today.vi.png)
3. **Mở Cách tính điểm.** **Tính từ được ôn kể từ ngày** là ngày bắt đầu: lùi về trước để tính cả các lượt ôn
   cũ hơn. **Tính cả thẻ bị tạm hoãn và bị ẩn** ban đầu đang bật. **Bắt đầu lại từ hôm nay**
   quên các ngày đã ghi.
   ![Cultivation, Cách tính điểm: ngày bắt đầu, thẻ tạm hoãn, Bắt đầu lại, và điều gì làm cấp độ tăng](images/03-how-it-counts.vi.png)

Các cấp, theo số từ bạn nhớ được lúc này:

| Cảnh giới | Số từ | CEFR |
|---|---|---|
| Luyện Khí | dưới 1.500 | A1 |
| Trúc Cơ | 1.500 | A2 |
| Kim Đan | 2.500 | B1 |
| Nguyên Anh | 3.250 | B2 |
| Hóa Thần | 3.750 | C1 |
| Luyện Hư | 4.500 | C2 |
| Hợp Thể | 8.000 | C2+ |
| Đại Thừa | 14.000 | C2+ |
| Chân Tiên | 17.000 | C2+ |

- Mỗi từ được tính theo khả năng bạn nhớ ra nó ngay lúc này.
- Gõ ra một từ được tính nhiều hơn nhận ra nó giữa các lựa chọn.
- Từ bạn không ôn nữa sẽ phai dần, nên cấp độ cũng có thể giảm.

## Lưu ý

- **Chỉ từ vựng.** Ngữ pháp, nghe và nói không được đo.
- **Deck nào cũng được tính.** Một deck không phải tiếng Anh cũng làm con số thay đổi.
- **Tốt nhất là dùng FSRS.** Không có [FSRS](../glossary/README.vi.md#fsrs-stability-và-retrievability), Cultivation đoán trí nhớ từ [interval](../glossary/README.vi.md#interval), kém chính xác
  hơn. Trang sẽ cảnh báo khi có thẻ chưa có trạng thái trí nhớ FSRS.
- **Không gì trước ngày bắt đầu được tính** cho tới khi bạn ôn lại nó.
- **Nó chỉ đọc.** Cultivation không bao giờ đổi thẻ, note hay deck nào.
- **Đang tắt vẫn thiết lập được.** Trang của nó vẫn mở mục **Cách tính điểm**: bạn có thể đặt
  **Tính từ được ôn kể từ ngày** trước nếu muốn. Cấp độ hiện ra khi nó được bật.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| 0 từ ngay sau khi bật | Bình thường: chưa có gì được tính trước lượt ôn đầu tiên trong ngày bắt đầu. Ôn vài thẻ |
| Cấp độ đổi khi bạn học một deck không phải tiếng Anh | Bình thường: deck nào cũng được tính |
| *…thẻ đã ôn chưa có trạng thái trí nhớ FSRS…* | Deck options → [FSRS](../glossary/README.vi.md#fsrs-stability-và-retrievability) → bật lên, rồi bấm Optimize |
| **Hôm nay** hiện một gạch ngang | Ngày đầu tiên được ghi. Ngày mai nó sẽ có số |
| **Tính từ được ôn kể từ ngày** quay về ngày cũ | Bạn chọn một ngày sau hôm nay. Chọn hôm nay hoặc sớm hơn |
| Trang hiện "undefined" sau khi cập nhật | Khởi động lại Anki |

## Ở đâu

- Tools → Omnia → **Cultivation** trên thanh bên, trong mục **Tiến độ**.
