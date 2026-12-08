# Conversation View

## Cách dùng

Conversation View hiện cả cuộc hội thoại phỏng vấn quanh một thẻ, từng lượt một.
Nó đi kèm mẫu **Interview Speaking**, và đang bật cho [note type](../glossary/README.vi.md#note-type) của mẫu đó.

Bạn luyện một buổi phỏng vấn thử, câu trả lời được chia ra nhiều thẻ.

1. **Mở Tính năng → Conversation View.** Note type Interview Speaking có trong danh sách, với
   **Hiện nút** đang được chọn. **Field câu hỏi** của nó là Prompt và **Field câu trả lời** là
   Answer. **Field câu trả lời dự phòng** (Back) được đọc khi Answer trống.
   ![Tính năng, Conversation View: Interview Speaking trong danh sách, với Hiện nút và các field của nó](images/01-features.vi.png)
2. **Gắn tag cho các note của một cuộc hội thoại.** Ba tag đặt một note vào đó:

   | Tag | Nghĩa là |
   |---|---|
   | `thread::mock-01` | cuộc hội thoại |
   | `thread-step::2` | lượt: số thứ tự câu hỏi của người phỏng vấn |
   | `thread-part::1` | note này giữ phần nào trong câu trả lời của bạn |

   Dùng tên tag khác? Đổi **Tiền tố tag cuộc hội thoại**, **Tiền tố tag lượt** hoặc **Tiền tố
   tag phần**.
3. **Ôn một thẻ của cuộc hội thoại.** Nút 💬 nằm cuối hàng trên cùng của thẻ. **Vị trí** có thể
   đặt nó vào một góc.
   ![Một thẻ Interview Speaking với nút 💬 ở cuối hàng trên cùng](images/02-button.vi.png)
4. **Bấm 💬.** Bảng liệt kê từng câu hỏi và câu trả lời của bạn, từng lượt một. Lượt của thẻ này
   được tô sáng. Câu trả lời của nó và các lượt sau nằm sau **Xem phần còn lại**.
   **Hiện những gì sau thẻ này** cho hiện ngay các lượt sau.
   ![Bảng hội thoại: lượt 1, lượt 2 được tô sáng, và Xem phần còn lại](images/03-panel.vi.png)
5. **Đóng nó** bằng ✕, phím Esc, hoặc bấm ra ngoài bảng.

### Thêm nó cho note type của riêng bạn

1. **Gõ note type vào Thêm note type…** dưới danh sách trong **Tính năng**, rồi chọn nó.
   Ở đó chỉ có note type của các mẫu đã cài. Khung riêng của một mẫu thì có mọi note type.
2. **Chọn field câu hỏi và câu trả lời** ở bên phải. Nút có tác dụng từ thẻ tiếp theo.

## Lưu ý

- **Xem phần còn lại sẽ lộ câu trả lời của thẻ này** ở mặt câu hỏi. Hãy thử trả lời trước.
- **Chỉ note có tag phần mới được liệt kê.** Thẻ "nói cả câu trả lời" của cùng lượt không được
  liệt kê, nhưng thẻ đó vẫn có nút.
- **Lượt và phần theo thứ tự số:** 2 đứng trước 10, và 02 giống 2.
- **Field hiện dưới dạng chữ thường.** Định dạng, hình và âm thanh bị bỏ qua.
- **Các góc:** nếu Grading Status hay Voice Answer cũng nằm ở góc, mỗi thứ một góc riêng.
- **Interview Speaking 1.1.0 trở lên** dành chỗ cho nút trong thẻ. Thẻ cũ hơn hiện nút ở trên bên
  trái: hãy cập nhật mẫu.
- **Card template của riêng bạn** cũng có thể dành chỗ: thêm
  `<span class="omnia-slot" data-omnia="thread_view"></span>` ở chỗ nút nên nằm.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có nút 💬 | Kiểm tra tính năng đang bật cho [note type](../glossary/README.vi.md#note-type), và note có tag `thread::`. Rồi hiện thẻ tiếp theo |
| Nút biến mất khỏi note type của bạn sau khi cập nhật | Giờ nó chạy theo từng note type. Thêm note type của bạn trong **Tính năng** |
| Nút biến mất khỏi thẻ Interview Speaking | Một bản cũ đã tắt nó. Chọn **Hiện nút** |
| *Chưa có gì để hiện…* | Chưa note nào có cả tag lượt lẫn tag phần. Thêm chúng vào các note câu trả lời |
| Một note không có trong bảng | Note thiếu tag phần, thiếu tag lượt, hoặc lượt không phải một số |
| Câu hỏi hoặc câu trả lời trống | Note type dùng tên [field](../glossary/README.vi.md#field) khác. Chọn **Field câu hỏi** và **Field câu trả lời** của nó |
| Note của cuộc hội thoại khác hiện ra | Chúng dùng chung tag. Đặt cho mỗi cuộc hội thoại một tên riêng |
| Nút che mất một phần thẻ | Đặt **Vị trí** là **Trong thẻ (nếu không có thì trên bên trái)**, hoặc một góc khác |
| *Note này không còn nữa.* | Note đã bị xóa. Hiện thẻ tiếp theo |

## Ở đâu

- Tools → Omnia → **Tính năng** (bên phải **Mẫu & cách học**) → **Conversation View**.
- Cùng các cài đặt đó: Tools → Omnia → **Mẫu** → **Interview Speaking** → **Tính năng của note type**.
