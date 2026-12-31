# Note clippers

## Cách dùng

Các clipper gửi một từ vào Anki từ bất kỳ trang hay ứng dụng nào, chỉ với một cú bấm, kèm câu
chứa nó. Sau đó Smart Notes viết phần còn lại của note.

- **Omnia Web Clipper:** một tiện ích Chrome, cho mọi trang web.
- **Omnia Desktop Clipper:** một ứng dụng cho macOS, Windows và Linux, chạy trên mọi chương trình.
  Nó còn đọc được chữ bạn không chọn được, như chữ trong ảnh.

Bạn đọc một bài báo trong Chrome và gặp từ *ubiquitous*.

1. **Cài một clipper.** Tools → Omnia, bấm **Tính năng** trên tiêu đề **AI** ở thanh bên, rồi
   chọn tab **Clipper**. Bấm **Cài ứng dụng** trên khung của Desktop Clipper, hoặc **Thiết lập…**
   trên khung của Web Clipper, rồi làm theo các bước trên màn hình. Dưới **(+) Note mới với Smart
   Notes**, chọn ô để Smart Notes điền các note mà clipper đó gửi tới: ô này tắt cho tới khi bạn
   chọn.
   ![Trang Clipper: dịch vụ kết nối ở trên, rồi Web Clipper và Desktop Clipper cạnh nhau, mỗi clipper có năm công tắc](images/01-page.vi.png)
2. **Cài AnkiConnect.** Tools → Add-ons → Get Add-ons…, mã **2055492159**, rồi khởi động lại
   Anki. Nút **(+)** thêm note thông qua nó. Web Clipper còn cần AnkiConnect cho phép nó:
   [trang của Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper#ankiconnect-setup-required)
   chỉ cách làm.
3. **Nhấn đúp vào từ.** Một thanh nhỏ hiện ra với các nút của nó. Để Anki mở trong lúc bạn đọc.
   ![Thanh nhỏ của Web Clipper dưới một từ đã chọn: thêm, tra cứu (có số 1) và sửa](images/pill.png)
4. **Nhìn nút 🔍 trước.** Một con số nghĩa là bạn đã có từng ấy thẻ cho từ này; nút mờ nghĩa là
   chưa có. Bấm vào để xem note, phát âm thanh hoặc mở nó trong Anki.
   ![Word Lookup: note của từ "resilient" đã có trong bộ sưu tập](images/lookup.png)
5. **Bấm (+).** Một note mới vào Anki với từ và câu chứa nó. Smart Notes điền định nghĩa, âm thanh
   và hình ảnh.
6. **Chọn câu của chính bạn và bấm 🪄.** Phrase Check sửa từng lỗi, kèm **Why?** để xem lý do.
   **Copy** câu đã sửa, hoặc **Save to Anki** để luyện sau.
   ![Phrase Check: "I am agree with you" thành "I agree with you", kèm lý do](images/fix.png)
7. **Chọn một câu bạn không hiểu và bấm nút dịch màu xanh dương.** Khung **Translation** hiện câu đó
   bằng ngôn ngữ của bạn. Mỗi clipper có cài đặt **Translate into** riêng, ban đầu là tiếng Việt.

Trong Desktop Clipper, bạn còn có thể bấm:

- `Ctrl+Shift+A` (`Cmd+Shift+A` trên Mac) để lấy phần bạn đã chọn;
- `Ctrl+Shift+O` (`Cmd+Shift+O` trên Mac) để khoanh một vùng chữ trên màn hình.

Khung của mỗi clipper có năm công tắc. Mỗi công tắc hiện hoặc ẩn một nút của clipper đó, để bạn
giữ mỗi clipper đúng với việc bạn dùng nó:

- **🔍 Tra từ:** nút kính lúp. Khi bật, **Thiết lập tra cứu…** nằm ngay dưới: các
  [note type](../glossary/README.vi.md#note-type) mà clipper đó tìm, các
  [field](../glossary/README.vi.md#field) nó tìm trong đó và hiện ra, và bao nhiêu note, bao
  nhiêu field được trả về.
- **(+) Note mới với Smart Notes:** nút **+**, và nút **Add to Anki** trong khung tra cứu khi
  từ chưa có trong bộ sưu tập. Ô bên dưới cho Smart Notes điền các note mới. Nếu Smart Notes
  đang tắt, khung sẽ báo, kèm đường dẫn để mở nó.
- **↻ Tạo lại từ khung tra cứu:** các nút tạo lại trong khung tra cứu. Nó làm trên note mà
  khung tra cứu tìm thấy, nên chỉ bật được khi cả **Tra từ** và **Note mới với Smart Notes**
  đều bật; nếu không, nó bị mờ đi, và chú thích khi rê chuột cho biết vì sao. Tắt một trong hai
  công tắc đó cũng tắt luôn công tắc này.
- **🪄 Sửa một câu:** nút đũa phép. Khi bật, **Deck** và **Note type** mà câu bạn lưu từ clipper
  đó sẽ vào nằm ngay dưới. Chọn một cái có sẵn hoặc gõ tên mới: nó được tạo ở lần lưu đầu tiên.
  Cả hai clipper bắt đầu với nơi lưu mà Phrase Check dùng trước đây. Nếu Phrase Check đang tắt,
  khung sẽ báo, kèm đường dẫn để mở nó.
  ![Sửa một câu đang bật: deck và note type mà câu lưu từ clipper này sẽ vào](images/02-fix-phrase.vi.png)
- **🌐 Dịch phần đã chọn:** nút dịch. Nút này chỉ hiện khi Translate cũng đang bật trong Omnia; nếu
  Translate đang tắt, khung sẽ báo, kèm đường dẫn để mở nó.

Trang này còn có:

- **Dịch vụ kết nối**, ở dải trên cùng: các clipper đến bộ sưu tập của bạn qua nó, bên trong
  Anki và chỉ trên máy tính này. Nó cho biết dịch vụ có đang chạy không, và ở **Cổng** nào.
- **Số note nó đã thêm**, chữ nhỏ dưới tên mỗi clipper.
- **Bỏ note đã clip khi không tạo được gì**, ở cuối trang.

Clipper tự nhận công tắc bạn vừa đổi: Web Clipper khi bạn quay lại trình duyệt, Desktop Clipper
ở lần chọn chữ tiếp theo. Clipper không kết nối được với Omnia sẽ hiện mọi nút, như trước.

## Lưu ý

- **Anki phải đang mở.** Các clipper trao đổi với nó trong lúc bạn đọc.
- **(+) cần AnkiConnect.** Web Clipper còn cần AnkiConnect cho phép nó.
- **🪄 cần Phrase Check** đang bật, kèm một model văn bản trong [cài đặt AI](../ai-settings/README.md).
  Xem [hướng dẫn Phrase Check](../phrase-check/README.md).
- **Nút dịch cần Translate** đang bật. Xem [hướng dẫn Translate](../translate/README.vi.md).
- **Smart Notes chỉ điền note type đã được thiết lập.** Xem
  [hướng dẫn Smart Notes](../smart-notes/README.md).
- **Tạo lại từ khung tra cứu** cần bật **Tạo lại từ clipper** trong tùy chọn của Smart Notes,
  cùng với công tắc **↻ Tạo lại** của chính clipper đó. Nó thay nội dung đang có của
  [field](../glossary/README.vi.md#field), kể cả chỗ bạn tự sửa.
- **Công tắc là của từng clipper.** Tắt một nút trong khung của Web Clipper không đổi gì ở
  Desktop Clipper.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| **(+)** không thêm gì | Kiểm tra Anki đang mở và đã cài AnkiConnect (mã 2055492159); với Web Clipper, kiểm tra AnkiConnect cho phép nó |
| Thiếu một nút cạnh phần đã chọn | Công tắc của nút đó đang tắt trong khung của clipper ở trang **Clipper**. Nếu thiếu cả 🔍 và 🪄, có thể tùy chọn tra từ của chính clipper đang tắt, hoặc clipper đã cũ: cập nhật nó ở đó |
| *Phrase Check is switched off in Omnia* | Bật Phrase Check: Tools → Omnia → **Phrase Check** |
| Không có nút dịch | Bật Translate: Tools → Omnia → **Translate**. Nếu đã bật, hãy cập nhật clipper |
| Note mới chỉ có từ và câu chứa nó | Chọn ô dưới **(+) Note mới với Smart Notes** trong khung của clipper đó; kiểm tra Smart Notes đang bật và đã thiết lập cho [note type](../glossary/README.vi.md#note-type) đó |
| Không bật được **↻ Tạo lại** | Bật **🔍 Tra từ** và **(+) Note mới với Smart Notes** trong cùng khung trước |
| Các nút tạo lại trong khung tra cứu bị mờ | Bật **Tạo lại từ clipper** trong tùy chọn của Smart Notes |
| *Không khởi động được Word Lookup: cổng 8766 đang bị dùng…* | Một chương trình khác đang giữ cổng đó. Ở trang **Clipper**, nhập **Cổng** khác trong **Dịch vụ kết nối** rồi bấm **Áp dụng**. Sau đó đặt cùng cổng đó trong thiết lập **Lookup service URL** của từng clipper |
| Khung 🔍 hiện sai note hoặc sai field | Bấm **Thiết lập tra cứu…** dưới **🔍 Tra từ** trong khung của clipper đó và chọn note type, field của nó |
| Câu đã lưu không nằm ở chỗ bạn nghĩ | Xem **Deck** và **Note type** dưới **🪄 Sửa một câu** trong khung của clipper bạn đã lưu từ đó |

## Ở đâu

- Tools → Omnia → **AI** → **Tính năng** → **Clipper**: cài đặt, dịch vụ kết nối, công tắc và
  thiết lập của từng clipper. **⚙ Tùy chọn** → **Nâng cao** của Smart Notes cũng có đường tới đó.
- Trang riêng của mỗi clipper: [Omnia Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper)
  · [Omnia Desktop Clipper](https://github.com/osirisQdt2810/omnia-desktop-clipper).
