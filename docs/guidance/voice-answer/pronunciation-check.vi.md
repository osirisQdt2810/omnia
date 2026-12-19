# Pronunciation check

## Cách dùng

Kiểm tra phát âm cho biết từ bị nghe sai là do bạn hay do model nhận dạng.

Bạn vừa trả lời một thẻ luyện nói bằng giọng nói, và một từ bạn nói bị đánh sai:

1. **Mở bảng.** Ở mặt sau, nhấn **🗣 Kiểm tra phát âm** dưới những gì bạn đã nói. Nút 🗣 trên thanh
   dưới cùng, hoặc `Ctrl+Shift+K` (**Phím kiểm tra phát âm**), cũng làm vậy. Nó mở thành một bảng
   bên phải, cạnh thẻ.
   - Kéo cạnh trái của bảng để làm nó rộng hơn hay hẹp hơn; lần sau nó giữ độ rộng đó. **✕** hoặc
     `Esc` đóng bảng.
   - Hàng trên cùng: **▶ Nghe lại giọng tôi** phát lại bản ghi âm của bạn, **🔊 Nghe đáp án** đọc
     đáp án bằng giọng mặc định, **↺ Chạy lại trên bản ghi này** nghe và so lại chính bản ghi đó
     từ đầu (sau khi một model tải xong, hoặc omnia-infer chạy lại), **↻ Thử lại** ghi âm bạn lần
     nữa (bước 2), và **Nghe** chuyển giữa **Từ** và **Âm** (bước 5).
   - Thẻ bên dưới là những gì model nghe được. Dòng đầu ghi tên model, độ tin cậy chung và độ dài
     bản ghi. Dưới **Đã nghe** là chữ model viết ra: gạch chân chấm là từ model chưa chắc; gạch lượn
     sóng và **?** là nó gần như đoán. Trỏ vào một từ để xem nó chắc bao nhiêu (*chắc 34%*); **ⓘ**
     cho biết ý nghĩa các kiểu gạch.
   - **Khớp với đáp án** cho biết bản ghi của bạn khớp với đáp án tới đâu (bước 2).
   - **Từng từ của đáp án** có một ô, bên dưới ghi model chắc bao nhiêu (*97%*). Từ **tô đỏ** bị
     nghe khác: bên dưới ghi *nghe thành "…"* (model nghe ra gì) hoặc *không nghe thấy*; nút
     **🔊** của nó đọc từ đó. Từ bạn nói thêm ngoài đáp án có ô viền chấm: *từ thừa*, bên dưới là
     từ đó. Nhãn cạnh tiêu đề cho biết bao nhiêu từ được nghe đúng: **✓** tất cả, **✗** chưa đủ.

   ![Bảng Kiểm tra phát âm: hàng nút, những gì model nghe được, Khớp với đáp án, từng từ của đáp án](images/p01-panel.vi.png)
2. **Xem mức khớp, rồi thử lại.** **Khớp với đáp án** so bản ghi của bạn với đáp án và với chữ
   model đã viết, rồi cho biết nó khớp với đáp án tới đâu, từ 0 tới 100%:

   | Thanh | Ghi | Nên làm gì |
   |---|---|---|
   | từ 80%, xanh lá | **Nghe đúng rồi** | Bản ghi của bạn ủng hộ đáp án, dù model viết ra từ khác. |
   | 50 tới 80%, cam | **Gần đúng — xem lại âm được tô sáng** | Các chữ khác nhau được tô sáng: nói phần đó rõ hơn. |
   | dưới 50%, đỏ | **Nghe giống từ khác** | Bản ghi của bạn khớp với từ kia hơn: hãy luyện từ này. |

   Dòng dưới thanh gọi tên từ kia: *Âm thanh của bạn khớp với "pounce" bằng 63% so với
   "pounds"*. Với một câu có cụm từ khóa, mỗi cụm từ khóa có thanh riêng. Không có cụm từ khóa, đáp án dài
   có thanh riêng, rồi mỗi đoạn bị nghe khác có một thanh (*felt* thay cho *fell*). Ở chế độ **Âm**, âm bị
   nghe khác hiện cạnh con số (*/s/*); trỏ vào nó để xem khác chỗ nào. Tiêu đề ghi **Cách chấm
   điểm**; các dải chỉ để tham khảo.

   **Thử một nghiêng nhận dạng khác.** Dưới **Khớp với đáp án**, **Nghiêng nhận dạng** bắt đầu ở mức của note
   type: **Tắt**, **Kiểm tra âm học**, **Nhẹ**, **Câu dẫn**, **Từ nghe giống** hoặc
   **Đầy đủ**. Chọn mức khác để nghe lại chính bản ghi đó ở mức ấy, như khi chấm điểm, với cài
   đặt hiện tại của note type (Field ngữ cảnh, Field câu dẫn, Số từ nghe giống trộn vào, mức chấp
   nhận và các model): không có gì được đặt trong bảng. *Nghe ở mức Nhẹ: "…"* cho biết mức đó
   nghe được gì. Chỉ **Kiểm tra âm học** có thanh; một mức có gợi ý hiện thêm các từ, từ của đáp án
   màu xanh; mức đang nghe hiện vòng xoay.
   - Mức không chạy được ở thẻ này có một chấm đỏ, và khi chọn nó, một dòng đỏ ngay dưới bộ chọn
     nói thiếu gì: *Thiếu: Model chấm điểm…*, *Thiếu: Field ngữ cảnh…*, *Thiếu: Field câu
     dẫn…*, *Thiếu: đáp án một từ…*, hoặc một model giọng nói không đọc lời gợi ý.
   - Dòng bên dưới cảnh báo rằng lời gợi ý và việc chấm điểm chỉ chạy với một số model; **Những
     model nào? →** mở [danh sách](README.vi.md#những-model-nào-gợi-ý-và-chấm-điểm-được).

   ![Nghiêng nhận dạng dưới Khớp với đáp án ở mức Nhẹ: một dòng đỏ nói thiếu Field ngữ cảnh, rồi lời cảnh báo kèm Những model nào?](images/p06-levels.vi.png)

   Sau đó nghe và nói lại mà không rời bảng: **▶ Nghe lại giọng tôi**, **🔊 Nghe đáp án**, rồi
   **↻ Thử lại**. Nói, rồi nhấn **■ Dừng**. Bản ghi mới được nghe và so như lần đầu, và các thanh
   cập nhật. Thẻ giữ điểm của câu trả lời đầu tiên.

   **Khớp với đáp án** cần một **Model chấm điểm** (*Voice Answer* → **Nghiêng nhận dạng** → **Kiểm tra
   âm học**, xem [Nghiêng nhận dạng](README.vi.md#nghiêng-nhận-dạng)), hoặc model riêng của note type
   ([Model riêng cho từng note type](README.vi.md#model-riêng-cho-từng-note-type)). Chưa có, thẻ
   hiện một dòng chỉ chỗ chọn.

   ![Khớp với đáp án ở thẻ một từ: pounce bị nghe thành Pounds, 63%, chữ "ce" được tô sáng](images/p05-fit.vi.png)
3. **Nhấn "Do tôi hay do model?"** Nút này chỉ hiện khi có từ bị nghe sai. Một giọng đọc tổng hợp
   đọc đáp án, và cùng model đó chép lại.
   **Ý nghĩa:** khi đó có một dòng cho mỗi từ sai:

   | Với giọng đọc tổng hợp, model… | Kết luận |
   |---|---|
   | cũng nghe sai từ đó | Từ này khó với model này. Thử model lớn hơn. |
   | nghe đúng từ đó | Model nghe được từ này, nhưng không phải theo cách bạn nói: hãy luyện nó. |

   ![Ý nghĩa: mỗi từ bị nghe sai có một dòng kết luận](images/p02-verdict.vi.png)
4. **Kiểm tra lại bằng engine khác.** Mở **› Kiểm tra lại bằng**, chọn một [nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp) và model, rồi nhấn
   **Kiểm tra lại**: chính bản ghi âm đó được nghe lại, trong một thẻ mới dưới các thẻ kia (thẻ mới
   nhất ở trên), với **Khớp với đáp án** của riêng nó. Nếu engine kia nghe đúng, engine đầu tiên là
   chỗ yếu.
   - **Kiểm tra lại bằng** bắt đầu bằng model bạn đã dùng để kiểm tra lại gần nhất ở đây; lần đầu
     là model đã nghe bản ghi của bạn (model riêng của note type, nếu có). Một engine bạn chưa
     thiết lập sẽ báo lỗi tới khi bạn thêm key hoặc [endpoint](../glossary/README.vi.md#endpoint)
     cho nó.
   - Tên dài trong một danh sách kết thúc bằng *…*: trỏ vào danh sách để đọc đủ.
   - **Gợi ý đáp án** (cạnh **Chế độ**, bật sẵn) cho model nhận dạng biết đáp án thẻ đang chờ
     trước khi nghe bản ghi của bạn, như phần chấm điểm. Bỏ tick để nghe model hiểu bản ghi của bạn
     ra sao khi không có gợi ý; bản ghi được nghe lại ngay. Bảng nhớ lựa chọn này.

   ![Kiểm tra lại bằng: Nhà cung cấp, Model, Chế độ, Gợi ý đáp án, và thẻ riêng của lần kiểm tra lại](images/p03-recheck.vi.png)
5. **Nghe các âm của bạn.** Trong bảng, đặt **Nghe** thành **Âm** và chọn một **Model nghe âm**
   ngay bên dưới. Bảng nhớ cả hai, và có thêm một phần, mỗi từ của đáp án là một thẻ:
   - **âm đúng** là từ đó viết bằng ký hiệu âm (IPA, như */s ɜː v/*); **nghe được** là những gì model
     nghe âm nghe thấy ở chỗ đó.
   - Thẻ có viền đỏ là có khác biệt, mỗi khác biệt một dòng: */ɜː/ nghe thành /oʊ/* (bạn phát ra âm
     khác), *không nghe thấy /f/*, hoặc *thừa /t/* (một âm bạn thêm vào).
   - *không có âm mẫu* đánh dấu một từ không có âm đã biết (tên riêng, con số): nó được bỏ qua.
   - **Do tôi hay do model?** cũng gửi giọng đọc tổng hợp cho model nghe âm: nếu nó vẫn nghe ra khác
     biệt với giọng tổng hợp, thì model nghe âm là chỗ yếu với từ đó.
   - Với đáp án một từ, phần âm hiện trước trong kết quả, trước những từ nghe được: một từ nói
     riêng lẻ là lúc model giọng nói đoán nhiều nhất, nên các âm của nó là kết luận công bằng hơn.

   Model nghe âm là model nghe âm chứ không nghe từ, cài trên một server của riêng bạn (xem
   [Server cục bộ](../local-server/README.vi.md#nên-cài-model-giọng-nói-nào)). Chưa có: liên kết dưới ô
   chọn mở **🔑 Key**, nơi bạn **⬇ Tải về** nó trong danh sách **Model giọng nói** của server.

### Từ và Âm: phần kiểm tra hoạt động thế nào

1. **Các bước chung.** Bạn trả lời bằng giọng nói và Voice Answer giữ bản ghi. Model nhận dạng
   chuyển nó thành chữ (ví dụ *Stove*), và Voice Answer chấm những chữ đó so với đáp án
   (*surf*). Model nghe âm không tham gia chấm điểm. Ở mặt sau, nút 🗣 hoặc phím tắt mở phần
   kiểm tra, nơi **Nghe** có **Từ** hoặc **Âm**.
2. **Từ.** Các từ của model giọng nói được so với đáp án. Một model nhận dạng (model của note type
   bạn, hoặc model chọn ở **Kiểm tra lại bằng**) trả về các từ, mỗi từ kèm mức chắc chắn. Từng từ
   của đáp án được so, từ sai tô đỏ: *surf → nghe thành "Stove"*. Bạn biết từ nào sai, chứ không
   biết âm nào sai.
3. **Âm.** Một model âm vị nghe bạn từng âm một. Bản ghi và chữ của đáp án được gửi tới model
   nghe âm: wav2vec2 được huấn luyện để viết ra âm thay vì từ (model CTC âm vị), chạy dạng ONNX
   trên CPU bởi omnia-infer. Nó nghe bản ghi thành các âm, */s t ɑː f/*, không đoán từ, và chuyển
   đáp án thành các âm cần có, */s ɜː f/*, theo một từ điển phát âm. Đáp án chỉ cho các âm để so:
   nó không bao giờ dẫn hướng những gì model nghe, nên model nghe âm không bao giờ được gợi ý. Hai
   chuỗi âm được xếp thẳng hàng:

   ```
   chuẩn: s – ɜː f
   bạn:   s t ɑː f
   ```

   Các khác biệt được gọi tên: thừa */t/* sau */s/* (một chỗ ngập ngừng nghe như "st"), và
   */ɜː/ nghe thành /ɑː/* (nguyên âm mở quá). Bạn biết chính xác âm nào cần luyện.

| | Model nhận dạng | Model nghe âm |
|---|---|---|
| Cho ra | từ | âm |
| Dùng để chấm điểm | có | không |
| Ở đâu | Voice Answer, và **Từ** ở đây | chỉ **Âm** ở đây |
| Trả lời câu hỏi | "Bạn đã nói từ nào?" | "Bạn phát âm từng âm thế nào?" |
| Được gợi ý bằng đáp án | khi **Gợi ý đáp án** được đánh dấu | không bao giờ |

**Chỉ để chẩn đoán:** Âm không bao giờ đổi điểm của thẻ, và chọn một model nghe âm không bao giờ
thay model nhận dạng của Voice Answer.

### Ở khu chạy thử

1. **Thử mà không cần thẻ.** *Cài đặt AI* → **Giọng nói** → **Khu chạy thử**. Gõ câu bạn
   định nói vào **Câu bạn định nói (không bắt buộc)**, rồi ghi âm hoặc chọn một tệp.

   ![Cài đặt AI, Giọng nói: Khu chạy thử với Câu bạn định nói (không bắt buộc)](images/p04-playground.vi.png)

## Lưu ý

- **Nó không bao giờ đổi điểm.** Không lựa chọn nào ở đây (gợi ý, Nghe, các model) ảnh hưởng tới
  điểm, kể cả bản ghi làm bằng **↻ Thử lại**.
- **↻ Thử lại dùng micro.** Khi Voice Answer đang ghi âm hay chép lời một câu trả lời, nó chờ;
  phím ghi âm dừng bản ghi đang làm trong bảng.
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
| Dưới **Khớp với đáp án** không có thanh, chỉ có một dòng | Chưa chọn **Model chấm điểm**. Chọn một model ở *Voice Answer* → **Nghiêng nhận dạng** → **Kiểm tra âm học** (một model Whisper trên omnia-infer 1.3 trở lên). |
| *"Không tính được mức khớp với đáp án: …"* | Model chấm điểm không chạy được; thông báo cho biết lý do. Bật hoặc cập nhật omnia-infer, hoặc chọn Model chấm điểm khác, rồi nhấn **↺ Chạy lại trên bản ghi này**. |
| Một dòng đỏ *Thiếu: …* dưới **Nghiêng nhận dạng** | Mức đó không chạy được ở thẻ này: làm theo điều dòng đó nói (chọn Model chấm điểm, Field ngữ cảnh của note type, một model giọng nói đọc được lời gợi ý), hoặc chọn mức khác. |
| *"Đang nghe bản ghi của bạn ở mức …"* rất lâu | Model đang được nạp hoặc tải về. Chờ, hoặc nhấn **↺ Chạy lại trên bản ghi này** khi nó sẵn sàng. |
| **↻ Thử lại** báo Voice Answer đang dùng micro | Chờ tới khi câu trả lời được chép lời xong, rồi nhấn lại. |
| *"Không kiểm tra lại được: …"* | Model chọn ở **Kiểm tra lại bằng** không chạy được; thông báo cho biết lý do. Chọn model khác, hoặc thiết lập nó trong *Cài đặt AI*. |
| *"Hãy chọn một model nghe âm…"* trong phần Âm | Chọn một model ở **Model nghe âm**. Không có model nào: bấm **Tải một model nghe âm trong Cài đặt AI → Key**, rồi **⬇ Tải về** model nhận dạng âm trong danh sách **Model giọng nói** của server. |
| *"Server này trả lời mà không có âm…"* | Server cũ hơn 1.2, hoặc model đã chọn nghe từ. Hãy cập nhật server, hoặc chọn model nhận dạng âm. |
| Nhiều âm bị đánh dấu ở một từ bạn chắc là đúng | Model nghe âm cũng có thể nghe sai: nhấn **Do tôi hay do model?**. Nếu giọng tổng hợp cũng có khác biệt thì đó là do model, không phải do bạn. |
| Bảng che mất thẻ | Cửa sổ quá hẹp cho cả hai. Mở rộng cửa sổ, hoặc kéo cạnh của bảng cho nó hẹp lại. |

## Ở đâu

- Ở mặt sau của thẻ bạn trả lời bằng giọng nói: **🗣 Kiểm tra phát âm**, nút 🗣 trên thanh dưới
  cùng, hoặc `Ctrl+Shift+K`.
- Ngay trong bảng: **▶ Nghe lại giọng tôi**, **🔊 Nghe đáp án**, **↺ Chạy lại trên bản ghi này**,
  **↻ Thử lại** và **Nghe** (Từ hay Âm) ở trên cùng; **Khớp với đáp án** trong mỗi thẻ, kèm **Mức
  gợi ý** ở thẻ bản ghi của bạn; **Kiểm tra lại bằng** và **Gợi ý đáp án**, **Model nghe âm** và
  liên kết tới *Cài đặt AI* → 🔑 **Key**.
- Model chấm điểm cho **Khớp với đáp án**: *Voice Answer* → **Nghiêng nhận dạng** → **Kiểm tra âm học** →
  **Model chấm điểm**, hoặc model riêng của một note type trong **Note type / thẻ**.
- *Cài đặt AI* → **Giọng nói** → **Khu chạy thử**: cùng bảng đó, dưới một bản ghi đã chép lời.
