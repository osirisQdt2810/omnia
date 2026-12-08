# Note clippers

## Cách dùng

Các clipper gửi một từ vào Anki từ bất kỳ trang hay ứng dụng nào, chỉ với một cú bấm, kèm câu
chứa nó. Sau đó Smart Notes viết phần còn lại của note.

- **Omnia Web Clipper:** một tiện ích Chrome, cho mọi trang web.
- **Omnia Desktop Clipper:** một ứng dụng cho macOS, Windows và Linux, chạy trên mọi chương trình.
  Nó còn đọc được chữ bạn không chọn được, như chữ trong ảnh.

Bạn đọc một bài báo trong Chrome và gặp từ *ubiquitous*.

1. **Cài một clipper.** Tools → Omnia → **Smart Notes** → **⚙ Tùy chọn** → **Tích hợp**.
   Bấm **Cài ứng dụng** cạnh Desktop Clipper, hoặc **Thiết lập…** cạnh Web Clipper, rồi làm
   theo các bước trên màn hình. Chọn ô của clipper để Smart Notes điền các note nó gửi tới:
   mỗi ô đều tắt cho tới khi bạn chọn.
   ![Tùy chọn của Smart Notes, Tích hợp: hai clipper với Cài ứng dụng và Thiết lập…](images/01-integrations.vi.png)
2. **Cài AnkiConnect.** Tools → Add-ons → Get Add-ons…, mã **2055492159**, rồi khởi động lại
   Anki. Nút **(+)** thêm note thông qua nó. Web Clipper còn cần AnkiConnect cho phép nó:
   [trang của Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper#ankiconnect-setup-required)
   chỉ cách làm.
3. **Nhấn đúp vào từ.** Một thanh nhỏ hiện ra với ba nút. Để Anki mở trong lúc bạn đọc.
   ![Thanh nhỏ của Web Clipper dưới một từ đã chọn: thêm, tra cứu (có số 1) và sửa](images/pill.png)
4. **Nhìn nút 🔍 trước.** Một con số nghĩa là bạn đã có từng ấy thẻ cho từ này; nút mờ nghĩa là
   chưa có. Bấm vào để xem note, phát âm thanh hoặc mở nó trong Anki.
   ![Word Lookup: note của từ "resilient" đã có trong bộ sưu tập](images/lookup.png)
5. **Bấm (+).** Một note mới vào Anki với từ và câu chứa nó. Smart Notes điền định nghĩa, âm thanh
   và hình ảnh.
6. **Chọn câu của chính bạn và bấm 🪄.** Phrase Check sửa từng lỗi, kèm **Why?** để xem lý do.
   **Copy** câu đã sửa, hoặc **Save to Anki** để luyện sau.
   ![Phrase Check: "I am agree with you" thành "I agree with you", kèm lý do](images/fix.png)

Trong Desktop Clipper, bạn còn có thể bấm:

- `Ctrl+Shift+A` (`Cmd+Shift+A` trên Mac) để lấy phần bạn đã chọn;
- `Ctrl+Shift+O` (`Cmd+Shift+O` trên Mac) để khoanh một vùng chữ trên màn hình.

## Lưu ý

- **Anki phải đang mở.** Các clipper trao đổi với nó trong lúc bạn đọc.
- **(+) cần AnkiConnect.** Web Clipper còn cần AnkiConnect cho phép nó.
- **🪄 cần Phrase Check** đang bật, kèm một model văn bản trong [cài đặt AI](../ai-settings/README.md).
  Xem [hướng dẫn Phrase Check](../phrase-check/README.md).
- **Smart Notes chỉ điền note type đã được thiết lập.** Xem
  [hướng dẫn Smart Notes](../smart-notes/README.md).
- **Tạo lại từ bảng tra cứu** cần bật **Tạo lại từ clipper** trong tùy chọn của Smart Notes.
  Nó thay nội dung đang có của [field](../glossary/README.vi.md#field), kể cả chỗ bạn tự sửa.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| **(+)** không thêm gì | Kiểm tra Anki đang mở và đã cài AnkiConnect (mã 2055492159); với Web Clipper, kiểm tra AnkiConnect cho phép nó |
| Không có 🔍 và 🪄 cạnh phần đã chọn | Clipper đó đang tắt tra từ, hoặc đã cũ: cập nhật nó trong **Tích hợp** |
| *Phrase Check is switched off in Omnia* | Bật Phrase Check: Tools → Omnia → **Phrase Check** |
| Note mới chỉ có từ và câu chứa nó | Chọn ô của clipper trong **Tích hợp**; kiểm tra Smart Notes đang bật và đã thiết lập cho [note type](../glossary/README.vi.md#note-type) đó |
| Các nút tạo lại trong bảng tra cứu bị mờ | Bật **Tạo lại từ clipper** trong tùy chọn của Smart Notes |
| *Không khởi động được Word Lookup: cổng 8766 đang bị dùng…* | Một chương trình khác đang giữ cổng đó. Mở **Tra cứu…** trên dòng của một clipper trong **Tích hợp**, chọn **Cổng dịch vụ** khác rồi bấm **Lưu** |

## Ở đâu

- Cài đặt: Tools → Omnia → **Smart Notes** → **⚙ Tùy chọn** → **Tích hợp**.
- Trang riêng của mỗi clipper: [Omnia Web Clipper](https://github.com/osirisQdt2810/omnia-web-clipper)
  · [Omnia Desktop Clipper](https://github.com/osirisQdt2810/omnia-desktop-clipper).
