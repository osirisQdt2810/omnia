# Pronunciation check

## Cách dùng

Kiểm tra phát âm cho biết từ bị nghe sai là do bạn hay do model nhận dạng.

Bạn vừa trả lời một thẻ luyện nói bằng giọng nói, và một từ bạn nói bị đánh sai:

1. **Mở bảng.** Ở mặt sau, nhấn **🗣 Kiểm tra phát âm** dưới những gì bạn đã nói. Nút 🗣 trên thanh
   dưới cùng, hoặc `Ctrl+Shift+K` (**Phím kiểm tra phát âm**), cũng làm vậy. Nó mở thành một bảng
   bên phải, cạnh thẻ.
   - Kéo cạnh trái của bảng để làm nó rộng hơn hay hẹp hơn; lần sau nó giữ độ rộng đó. **✕** hoặc
     `Esc` đóng bảng.
   - **▶ Nghe lại câu tôi nói** phát lại bản ghi âm của bạn.
   - Mỗi từ model nghe được là một ô, bên dưới ghi nó chắc bao nhiêu (*chắc 58%*). Gạch chân chấm là
     từ model chưa chắc; gạch lượn sóng và **?** là nó gần như đoán. **ⓘ** cho biết ý nghĩa các
     kiểu gạch.
   - Dòng điểm cho biết bao nhiêu từ của đáp án được nghe đúng.
   - Mỗi từ của đáp án có một ô. Từ nghe đúng chỉ hiện chính từ đó. Từ **tô đỏ** bị nghe khác: bên
     dưới ghi *nghe thành "…"* (model nghe ra gì) hoặc *không nghe thấy*.
   - Từ bạn nói thêm ngoài đáp án có ô màu xám: *từ thừa*, bên dưới là từ đó.

   ![Bảng Kiểm tra phát âm: Nghe lại câu tôi nói, những gì model nghe được, từng từ của đáp án](images/p01-panel.vi.png)
2. **Nhấn "Do tôi hay do model?"** Nút này chỉ hiện khi có từ bị nghe sai. Một giọng đọc tổng hợp
   đọc đáp án, và cùng model đó chép lại.
   **Ý nghĩa:** khi đó có một dòng cho mỗi từ sai:

   | Với giọng đọc tổng hợp, model… | Kết luận |
   |---|---|
   | cũng nghe sai từ đó | Từ này khó với model này. Thử model lớn hơn. |
   | nghe đúng từ đó | Model nghe được từ này, nhưng không phải theo cách bạn nói: hãy luyện nó. |

   ![Ý nghĩa: mỗi từ bị nghe sai có một dòng kết luận](images/p02-verdict.vi.png)
3. **Kiểm tra lại bằng engine khác.** Chọn một [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) và model ở **Kiểm tra lại bằng** rồi nhấn
   **Kiểm tra lại**: chính bản ghi âm đó được nghe lại. Nếu engine kia nghe đúng, engine đầu tiên là
   chỗ yếu.
   - **Kiểm tra lại bằng** bắt đầu bằng model bạn đã dùng để kiểm tra lại gần nhất ở đây; lần đầu
     là model đã nghe bản ghi của bạn. Một engine bạn chưa thiết lập sẽ báo lỗi tới khi bạn thêm key
     hoặc [endpoint](../glossary/README.vi.md#endpoint) cho nó.

   ![Kiểm tra lại bằng: một Nhà cung cấp, một Model, và nút Kiểm tra lại](images/p03-recheck.vi.png)
4. **Nghe các âm của bạn.** Đặt **Kiểm tra phát âm nghe** thành **Âm** và chọn một **Model nghe
   âm** (cả hai ở *Tools → Omnia* → **Voice Answer**, phần Kiểm tra). Bảng khi đó có thêm một
   phần, mỗi từ của đáp án là một thẻ:
   - **âm đúng** là từ đó viết bằng ký hiệu âm (IPA, như */s ɜː v/*); **nghe được** là những gì model
     nghe âm nghe thấy ở chỗ đó.
   - Thẻ có viền đỏ là có khác biệt, mỗi khác biệt một dòng: */ɜː/ nghe thành /oʊ/* (bạn phát ra âm
     khác), *không nghe thấy /f/*, hoặc *thừa /t/* (một âm bạn thêm vào).
   - *không có âm mẫu* đánh dấu một từ không có âm đã biết (tên riêng, con số): nó được bỏ qua.
   - **Do tôi hay do model?** cũng gửi giọng đọc tổng hợp cho model nghe âm: nếu nó vẫn nghe ra khác
     biệt với giọng tổng hợp, thì model nghe âm là chỗ yếu với từ đó.

   Model nghe âm là model nghe âm chứ không nghe từ, cài trên một server của riêng bạn (xem
   [Server cục bộ](../local-server/README.vi.md#nên-cài-model-giọng-nói-nào)). Trên server từ Omnia 1.2
   trở lên, nó hiện trong **Model nghe âm** sau khi cài.

### Ở khu chạy thử

1. **Thử mà không cần thẻ.** *Cài đặt AI* → **Giọng nói** → **Khu chạy thử**. Gõ câu bạn
   định nói vào **Câu bạn định nói (không bắt buộc)**, rồi ghi âm hoặc chọn một tệp.

   ![Cài đặt AI, Giọng nói: Khu chạy thử với Câu bạn định nói (không bắt buộc)](images/p04-playground.vi.png)

## Lưu ý

- **Nó không bao giờ đổi điểm.** Câu trả lời của bạn luôn được chép lời mà không biết trước đáp án,
  nên một từ phát âm sai không bị che đi.
- **Bản ghi âm chỉ là tạm thời.** Nó nằm trên máy này tới thẻ tiếp theo, lúc kết thúc buổi ôn, hoặc
  lúc đóng Anki. Nó không bao giờ được lưu vào bộ sưu tập hay đồng bộ.
- **Mọi engine nhận dạng giọng nói đều ở trên mạng.** Nó nhận lại bản ghi âm, và cả giọng đọc tổng
  hợp; một số không báo độ chắc chắn cho từng từ.
- **Auto Flip** chờ khi bảng đang mở: thẻ không bị đồng hồ chấm.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có nút **Kiểm tra phát âm** | Nút chỉ hiện ở mặt sau của thẻ bạn trả lời bằng giọng nói, tới thẻ tiếp theo. Dùng nút 🗣 trên thanh dưới cùng hoặc `Ctrl+Shift+K`. |
| Nút 🗣 trên thanh dưới cùng bị mờ | Chưa có gì để kiểm tra: trả lời thẻ bằng giọng nói, rồi hiện đáp án. |
| *"Không còn bản ghi của thẻ này"* | Bản ghi âm đã bị bỏ khi thẻ đổi. Trả lời lại thẻ bằng giọng nói. |
| **🔊** hoặc *Do tôi hay do model?* báo lỗi về giọng đọc | Đặt một giọng mặc định ở *Cài đặt AI* → **Âm thanh**, rồi nhấn **Chạy thử** ở đó. |
| **Kiểm tra lại** lâu ở lần đầu | Kích cỡ model đó đang được tải về; một cửa sổ tiến trình báo điều đó. |
| *"Không kiểm tra lại được: …"* | Model chọn ở **Kiểm tra lại bằng** không chạy được; thông báo cho biết lý do. Chọn model khác, hoặc thiết lập nó trong *Cài đặt AI*. |
| *"Hãy chọn Model nghe âm…"* trong phần Âm | Chọn một model ở **Model nghe âm**. Không có model nào: cài model nhận dạng âm trên thẻ server của bạn trong *Cài đặt AI* → 🔑 **Key**. |
| *"Server này trả lời mà không có âm…"* | Server cũ hơn 1.2, hoặc model đã chọn nghe từ. Hãy cập nhật server, hoặc chọn model nhận dạng âm. |
| Nhiều âm bị đánh dấu ở một từ bạn chắc là đúng | Model nghe âm cũng có thể nghe sai: nhấn **Do tôi hay do model?**. Nếu giọng tổng hợp cũng có khác biệt thì đó là do model, không phải do bạn. |
| Bảng che mất thẻ | Cửa sổ quá hẹp cho cả hai. Mở rộng cửa sổ, hoặc kéo cạnh của bảng cho nó hẹp lại. |

## Ở đâu

- Ở mặt sau của thẻ bạn trả lời bằng giọng nói: **🗣 Kiểm tra phát âm**, nút 🗣 trên thanh dưới
  cùng, hoặc `Ctrl+Shift+K`.
- *Tools → Omnia* → **Voice Answer** → **Kiểm tra phát âm nghe** và **Model nghe âm**: Từ hay Âm,
  và model nghe các âm của bạn.
