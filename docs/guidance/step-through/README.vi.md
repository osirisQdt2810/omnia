# Step-through

## Cách dùng

Một câu trả lời phỏng vấn dài thì khó nói một mạch, và không thể chọn giữa bốn đoạn văn dài.
Step-through hỏi nó từng phần một, ngay ở mặt trước của thẻ: trả lời một phần, mở phần đó kèm
điểm, rồi tới phần sau. Tính năng này phục vụ các thẻ **Ask** được làm bằng **Interview Speaking**
trước bản 2.0, vẫn còn trong bộ sưu tập của bạn. Các thẻ của bản 2.0 tự hỏi từng phần
([Idea by Idea](../idea-by-idea/README.vi.md)) và không cần tính năng này.

Một note được hỏi theo từng phần khi [field](../glossary/README.vi.md#field) **Parts** có từ hai
phần trở lên, ngăn bằng `||`, hoặc, khi không có Parts, khi **Answer** dài hơn 40 từ (khi đó nó
được chia thành các nhóm câu). Câu trả lời ngắn vẫn được hỏi cả câu như trước.

1. **Viết các phần.** Mỗi phần một ý, kèm ví dụ ngắn của nó; từ phần thứ hai, mỗi phần mở đầu bằng
   từ nối gắn nó với phần trước:

   `Without a cache, every read hits the database, so p99 climbs to 300 ms. || The catch is
   staleness: a cached price can be minutes old. || That's why, at checkout, we read the price
   from the database.`

   Thêm **KeyPhrases** (`p99 || staleness || checkout`): mỗi phần được chấm theo các cụm từ khóa
   nằm trong nó.
2. **Ôn thẻ Ask.** Dưới câu hỏi, các chấm cho biết có bao nhiêu phần và phần nào đang được hỏi.
   Phần 1 được hỏi theo cách [Memory Stages](../memory-stages/README.vi.md) đang hỏi thẻ: choice
   giữa bốn phần ngắn khi bạn còn nhớ yếu, cue (đầu mỗi câu) kèm một ô khi đã nhớ hơn, chỉ một ô
   khi đã vững. Không có Memory Stages thì bạn nói to phần đó.

   ![Thẻ Ask: phần 1/3 được hỏi bằng choice, các phần sau đang chờ](images/01-ask-part.vi.png)
3. **Mở phần đó.** Nhấn → hoặc N, bấm **Phần sau ›**, hoặc Enter (khi có Omnia). Khi bật
   [Voice Answer](../voice-answer/README.vi.md), hãy nói “next” (hoặc “done”): những gì bạn nói là
   câu trả lời cho phần đó. Câu trả lời mẫu của phần hiện ra kèm điểm (✓ từ 80%, ◐ từ 50%, ✗ thấp
   hơn), đoạn âm thanh của nó trong **Parts audio** được phát, và phần sau được hỏi ngay bên dưới.

   ![Phần 1 đã mở kèm điểm, phần 2 được hỏi bằng cue và một ô](images/02-revealed.vi.png)
4. **Sau phần cuối** điểm của thẻ hiện ra: điểm từng phần, tính theo số từ của phần, rồi tới mức
   chấm, `① 100% · ② 80% · ③ 0% → 64% · Hard`. Chỉ lúc này Enter mới lật thẻ.
   [Grading Status](../grading-status/README.vi.md) hiện cùng dòng đó.

   ![Đã xong mọi phần: điểm của thẻ và mức chấm](images/03-done.vi.png)
5. **Mặt sau** hiện câu trả lời thành một đoạn liền theo từng phần, mỗi phần có dấu của nó và ▶ để
   phát đoạn âm thanh, các cụm từ khóa bạn đã nói (xanh) và bỏ sót (đỏ); **Bạn đã nói gì** liệt kê
   từng phần, và các câu hỏi tiếp theo mở 💬.

   ![Mặt sau: các phần kèm dấu, cụm từ khóa, Bạn đã nói gì](images/04-back.vi.png)

**Xem hết** mở mọi phần cùng lúc: các phần bạn chưa trả lời được tính 0.

### Cài đặt

Nằm ở **Tính năng → Step-through**, mỗi mục có một ⓘ:

- **Từ để sang phần sau** (next): nói ở cuối một phần để mở phần đó. “done” lúc nào cũng dùng được.
- **Nhớ các phần còn yếu** (tắt): giữ điểm lần trước của từng phần trên thẻ, và lần sau hỏi phần
  yếu nhất ở dạng dễ hơn một bậc (ô gõ thành cue, cue thành choice).
- Theo từng note type: **Đi qua từng phần của câu trả lời dài** (bật cho Interview Speaking),
  **Field chứa các phần của câu trả lời** (Parts), **Field chứa cả câu trả lời** (Answer), **Field cụm từ khóa** (KeyPhrases).

![Features, Step-through: Interview Speaking và các field của nó](images/05-features.vi.png)

## Lưu ý

- **Không có Omnia** (AnkiDroid, AnkiMobile): → / N và **Next part ›** vẫn đi qua từng phần và
  phát đoạn âm thanh của chúng; không gì được chấm, và Enter lật thẻ ngay.
- **Nói mà không dùng micro** thì phần đó không được chấm: nó không tính vào điểm của thẻ. Khi
  không phần nào được chấm, nút bạn nhấn được giữ nguyên.
- **Lật thẻ sớm** (**Show answer**) thì các phần chưa tới được tính 0.
- **Parts audio** giữ mỗi phần một đoạn âm thanh, theo thứ tự của Parts: Smart Notes tạo nó (dòng
  của nó đặt **Mỗi mục một đoạn (tách bởi ||)**). Thiếu đoạn nào thì phần đó không phát gì.
- **Choice cần các note khác** có chia phần: khi quá ít, phần đó được hỏi bằng cue.
- **Card template của riêng bạn** chỉ được hỏi theo từng phần khi mặt trước có khung step
  (`data-omnia-step`), như các thẻ Ask đó.

## Khi có gì đó không đúng

| Bạn thấy | Cách xử lý |
|---|---|
| Câu trả lời dài vẫn bị hỏi cả câu | Kiểm tra **Parts** có hai phần ngăn bằng `||`, và Format của nó không phải chỗ trống (cloze, number) hay một lựa chọn |
| Phần nào cũng chỉ bảo nói, không có choice hay ô gõ | Memory Stages đang tắt, hoặc chưa thiết lập cho note type này: bấm **Cập nhật** ở trang của mẫu |
| Mở một phần mà không có điểm | Không gì đo được nó: hãy nói khi bật Voice Answer, hoặc để Memory Stages hỏi nó |
| Enter lật thẻ ngay | Omnia đang tắt, hoặc tính năng đang tắt cho [note type](../glossary/README.vi.md#note-type) này |
| Không phát đoạn âm thanh nào | **Parts audio** đang trống: hãy tạo nó bằng Smart Notes |

## Ở đâu

- Tools → Omnia → **Tính năng** (bên phải **Mẫu & cách học**) → **Step-through**.
  Trang của mỗi mẫu dùng nó có một nút mở thẳng tới đây.
