# Hướng dẫn học Interview Speaking

## Cách dùng

Luyện trả lời câu hỏi phỏng vấn xin việc thành tiếng. Một [note](../../guidance/glossary/README.vi.md#note)
chứa một câu hỏi và tạo tối đa năm [thẻ](../../guidance/glossary/README.vi.md#thẻ), mỗi thẻ từ
[field](../../guidance/glossary/README.vi.md#field) riêng của nó. Thẻ nào cũng cần **Prompt**:

| Thẻ | Hỏi gì | Bạn làm gì | Được tạo khi note có |
|---|---|---|---|
| **Ask** | một câu hỏi của người phỏng vấn | chọn câu trả lời, rồi trả lời theo gợi ý, rồi cả câu, gõ hoặc nói; câu trả lời dài thì từng phần một | **Answer**; **Options** tạo các lựa chọn; **Parts** chia câu trả lời dài |
| **Order** | các phần của câu trả lời, đã bị xáo | chạm theo thứ tự bạn sẽ nói | **Parts** (các phần theo đúng thứ tự, ngăn bằng \|\|) |
| **Shadow** | câu trả lời, được phát to | nhắc lại với cùng nhịp điệu, cả câu hoặc từng phần | **Answer audio**: Smart Notes đọc to **Answer** (và **Prompt** vào Prompt audio, **Parts** vào Parts audio, mỗi phần một đoạn) |
| **Run** | câu hỏi, mỗi phần một cue | kể cả câu trả lời trong 60 đến 120 giây | **RunCues**; **KeyPhrases** (các con số phải nói), **FollowUps** |
| **Mock** | một tình huống, có đồng hồ | nói hết trong thời gian cho phép, rồi đánh dấu rubric | **MockCard** (số phút); **Back** (rubric, ngăn bằng \|\|), **FollowUps**. Note như vậy chỉ tạo thẻ này |

Bạn làm buổi phỏng vấn thử hôm nay:

1. **Thiết lập một lần.** Trong *Tools → Omnia* → **Samples**, chọn **Interview Prep** (nó gồm **Interview Speaking**
   và Learning Quiz) rồi bấm **Cài**. Thêm câu hỏi, hoặc nhập một deck. Khi cài, Omnia thiết lập:
   - **Memory Stages:** hỏi thẻ Ask trong một khung dưới thẻ (**Field câu trả lời** Answer, **Lựa
     chọn lấy từ** Options, **Nhóm lựa chọn theo** Section, **Tách lựa chọn theo** Topic), và **Mở
     sau** (Order sau Ask, Shadow sau Order, Run sau Shadow). Không có nó, thẻ Ask chỉ hiện câu
     hỏi.
   - **Voice Answer:** cho note type (**Note type / thẻ**): **Field đáp án mẫu** Back, Say; **Field cụm từ khóa** KeyPhrases.
   - **Conversation View:** 💬 trên note thuộc `thread::` hiện cả cuộc hội thoại và cho luyện nói cả cuộc.
   - **Step-through:** câu trả lời dài được hỏi từng phần một ([hướng dẫn của nó](../../guidance/step-through/README.vi.md)).

   Sau đó đặt **Auto Flip** là *Bán tự động*, bật **Hiện nhãn** của **Grading Status**, và bật
   **Overdue Guard**, **Answer Grading** (nó chấm lựa chọn và các cú chạm ở thẻ Order) cùng **Chấm
   câu trả lời nói** của Voice Answer.

   ![Trang Interview Speaking: đã cài, kèm Conversation View](images/01-install.vi.png)
2. **Ask, thẻ mới: chọn câu trả lời.** Ôn các thẻ đến hạn của deck, rồi học **▶ Mock interview**.
   Thẻ Ask mới, hoặc dưới **Choice khi khả năng nhớ dưới** (mặc định 70%), hiện bốn câu trả lời: của
   bạn và ba câu sai lấy từ **Options** (nếu thiếu, lấy câu trả lời của note khác cùng **Section**,
   không bao giờ cùng **Topic**). Chọn, rồi nói to. Đúng là Good, sai là Again.
   - Tạo **▶ Mock interview** một lần: *Tools → Create Filtered Deck*, tìm
     `deck:Interview card:Ask (is:due OR is:new) -is:suspended`, giới hạn **17**, thứ tự **Order due**; mỗi ngày bấm **Rebuild**.

   ![Một thẻ Ask được hỏi dạng chọn một trong bốn câu trả lời](images/02-ask-choice.vi.png)
3. **Ask, nhớ một nửa: trả lời theo gợi ý.** Từ 70%, khung gợi ý cả câu trả lời, ở đây theo kiểu
   chữ đầu và cuối: *I e _ _ _ y m y c _ _ _ _ _ t t _ _ m, b _ t I w _ _ t …*, kèm một ô để trả
   lời ngay trên dòng gợi ý. Gõ câu trả lời vào đó, hoặc nói và Voice Answer gõ giúp; Enter lật
   thẻ. Voice Answer chấm theo các cụm từ khóa bạn đã nói, khi bật **Chấm câu trả lời
   nói**; nếu không, Answer Grading chấm những gì có trong ô.

   ![Gợi ý của một thẻ Ask, kèm ô để trả lời](images/03-ask-cued.vi.png)
4. **Ask, đã nhớ: cả câu.** Từ **Gõ từ stability** (mặc định 7 ngày) và **Gõ từ khả năng nhớ**
   (mặc định 85%), không còn gợi ý: chỉ ô của thẻ hỏi. Gõ hoặc nói cả câu trả lời, rồi bấm Enter
   hoặc **Xem đáp án**.

   ![Một thẻ Ask đã chắc: chỉ còn ô hỏi](images/04-ask-say.vi.png)
5. **Ask, câu trả lời dài: từng phần một.** Khi **Parts** có từ hai phần trở lên (hoặc **Answer**
   dài hơn 40 từ), thẻ Ask hỏi lần lượt từng phần, theo dạng ở trên: bốn phần ngắn để chọn, cue kèm
   một ô, hoặc chỉ một ô. Trả lời phần đó, rồi nhấn → hoặc N (với Omnia, Enter, hoặc nói “next”):
   câu trả lời mẫu của phần hiện ra kèm điểm và đoạn âm thanh của nó trong **Parts audio**, và
   phần sau được hỏi ngay bên dưới. Sau phần cuối, điểm của thẻ hiện ra (`① 100% · ② 80% → 90% ·
   Good`); chỉ lúc này Enter mới lật thẻ.

   ![Câu trả lời dài: phần 1 đã mở kèm điểm, phần 2 đang được hỏi](images/11-step-part.vi.png)

   Mặt sau của nó hiện câu trả lời thành một đoạn liền, mỗi phần có dấu của nó (✓ ◐ ✗) và ▶, các
   cụm từ khóa bạn đã nói và bỏ sót, và **Bạn đã nói gì**, theo từng phần.

   ![Mặt sau của câu trả lời dài: dấu của từng phần, cụm từ khóa, Bạn đã nói gì](images/12-step-back.vi.png)
6. **Order: chạm các phần.** Khi Ask đã vững, các phần của câu trả lời, đã bị xáo và đánh chữ. Nói
   to thứ tự trong lúc chạm: xanh là đúng chỗ, đỏ là sai; **reset** làm lại từ đầu. Chạm hết thì thẻ
   tự lật và hiện thứ tự đúng. Answer Grading chấm theo các cú chạm: đúng chỗ từ 80 % là Good, từ
   50 % là Hard, ít hơn là Again. Phần nào mở đầu bằng First, Then hay Finally thì hiện không có từ
   đó, để chữ không làm lộ vị trí của nó; mặt sau vẫn giữ nguyên.

   ![Một thẻ Order: đã chạm hai phần, một phần đúng chỗ](images/05-order.vi.png)
7. **Shadow: nhắc lại câu mẫu.** Khi Order đã vững, câu trả lời được phát, chữ bị làm mờ. Nói hai
   lần cùng nhịp điệu (**text** hiện chữ), bấm **Xem đáp án**, nói thêm một lần rồi tự chấm: Again
   nếu không nhắc lại được, Good khi đúng trọng âm, Easy khi chỉ nghe là nói được. Khi có **Parts
   audio**, **part by part** phát từng phần một (① ▶, ② ▶…, hoặc → / N).

   ![Một thẻ Shadow: chữ bị làm mờ, nút phát và text: hidden](images/06-shadow.vi.png)
8. **Run: kể cả câu chuyện.** Khi Shadow đã vững, kể câu trả lời theo các cue trong lúc đồng hồ
   chạy, 60 đến 120 giây; khi đã quen, ẩn cue bằng **cues**. Rồi bấm **Xem đáp án**.

   ![Một thẻ Run: bốn cue cho các phần và đồng hồ](images/08-run.vi.png)

   Mặt sau của nó liệt kê các phần, các con số bạn phải nói, và một câu hỏi tiếp: trả lời to.
   Again nếu thiếu một phần, Hard khi quá 2 phút, Good khi kịp giờ, Easy khi trôi chảy.

   ![Mặt sau thẻ Run: các phần, con số phải nói và một câu hỏi tiếp](images/09-run-back.vi.png)
9. **Xem thẻ nào đang chờ.** Mỗi thẻ mở khi thẻ đứng trước nó trong note đã
   [vững](../../guidance/memory-stages/terms.vi.md#vững); trong *Browse*, thẻ đang chờ bị tạm ngưng.

   ![Browse: một note câu hỏi, các thẻ Order, Shadow và Run đang chờ](images/10-chain.png)

### Mọi thẻ qua các tuần

| Thẻ | Khi nào đến | Ai chấm |
|---|---|---|
| **Ask** | thẻ mới trong ▶ Mock interview, rồi vào các ngày đến hạn: Memory Stages hỏi bốn câu trả lời khi còn yếu, gợi ý kèm ô khi nhớ dần, cả câu khi đã chắc; câu trả lời dài thì từng phần | Answer Grading, theo lựa chọn của bạn hoặc những gì có trong ô; Voice Answer, theo những gì bạn nói; câu trả lời dài: Step-through, theo các phần |
| **Order** | khi thẻ Ask của nó đã vững, rồi vào các ngày đến hạn, luôn là chạm | Answer Grading, theo các cú chạm |
| **Shadow** | khi thẻ Order của nó đã vững, rồi vào các ngày đến hạn | bạn, hoặc Voice Answer |
| **Run** | khi thẻ Shadow của nó đã vững, rồi vào các ngày đến hạn | bạn, hoặc Voice Answer |

Thẻ Ask hỏi cả câu từ **Gõ từ stability** (7 ngày) và **Gõ từ khả năng nhớ** (0.85), gợi ý câu trả
lời khi dưới mức đó, và đưa ra bốn câu trả lời dưới **Choice khi khả năng nhớ dưới** (0.70) hoặc sau
Again. **Grading Status** (sau nút Edit) cho biết ai đã chấm; các bộ chấm chạy từ trên xuống, bộ
chấm sau cùng đo được câu trả lời quyết định, và Overdue Guard đứng cuối (**Thứ tự chấm** của Grading Status):

| Bước | Ai | Ở đây làm gì |
|---|---|---|
| 0 | **Nút bạn bấm**, hoặc **Auto Flip** | điểm khởi đầu |
| 1 | **Answer Grading** | lựa chọn ở choice của Memory Stages và các cú chạm ở thẻ Order (phần **Chọn** của nó) |
| 2 | **Voice Answer** | tỉ lệ cụm từ khóa bạn đã nói, khi bật **Chấm câu trả lời nói** |
| 3 | **Overdue Guard** | hạ điểm trễ hạn, trừ khi nó đến từ câu trả lời đáng tin: mặc định là gõ hoặc nói, lựa chọn chỉ khi bạn tick (mặc định tắt)<!-- setting: overdue_guard.trust_choice --> |

## Lưu ý

- **Auto Flip ở chế độ *Tự động*:** thẻ có gợi ý lật trước khi bạn nói, và thẻ Order lật trước khi
  bạn chạm xong. Hãy giữ *Bán tự động* vào ngày luyện nói.
- **Good của Auto Flip ở thẻ nói** vẫn được ghi kể cả khi bạn bí. Bấm **Again** hoặc **Hard**
  trước khi vòng đếm hết; Enter đầu tiên dừng đếm ngược.
- **Voice Answer ở thẻ lựa chọn hoặc thẻ Order:** nói lựa chọn của bạn thì không sao: nó được tính
  như một cú chạm.
- **Điểm của Voice Answer:** khi bật **Chấm câu trả lời nói**, các cụm từ khóa bạn đã nói
  chấm thẻ: Good ở **Good từ** (mặc định 80%)<!-- setting: voice_answer.good_from -->,
  Hard ở **Hard từ** (mặc định 50%)<!-- setting: voice_answer.hard_from -->, thấp hơn là Again. Gợi
  ý không làm nó giảm.
- **Lựa chọn hoặc các cú chạm** ([điểm đã đo](../../guidance/glossary/README.vi.md#điểm-đã-đo)): tỉ lệ
  đúng, từ 80 % là Good, từ 50 % là Hard, ít hơn là Again; chậm hơn **Chậm hơn** (mặc định 10 giây
  mỗi phần)<!-- setting: answer_grading.choice_slow_seconds --> thì bị **Trừ điểm khi chậm**. Không bao giờ Easy.
- **Tự chấm nghiêm khắc** khi không gì đo bạn (Shadow, Run, cả câu trả lời): Again nếu bạn bí hoặc
  phải đọc, Hard khi ngập ngừng lâu hoặc thiếu cụm từ, Easy chỉ khi trôi chảy.
- **Ô stage** trên thẻ (*stage 1*, *stage 2*…) là bước riêng của deck, lấy từ field **Stage**:
  nó không phải giai đoạn của Memory Stages.
- **Note tạo trước 1.6.0** điền một trong các field **AskCard**, **OrderCard**, **ShadowCard** hoặc
  **RunCard** và vẫn tạo đúng một thẻ đó như trước: không có gì tự gộp chúng. Note không điền
  field nào trong số đó thì tạo thẻ theo nội dung của nó. Cập nhật lên 1.6.0 thêm field Parts, nên
  Anki sẽ đòi đồng bộ toàn bộ: đồng bộ các thiết bị khác trước, rồi chọn **Upload** ở máy này.
- **Câu trả lời dài trong một note** được hỏi và chấm theo từng phần (Step-through), mỗi phần tính
  theo số từ của nó; khi bật **Nhớ các phần còn yếu**, lần sau phần yếu nhất được hỏi ở dạng dễ hơn
  một bậc. **Câu trả lời chia ra nhiều note** (`thread-part::1`, `thread-part::2`…) được chấm theo
  từng note: Again ở phần 3 không ảnh hưởng các phần khác.
- **Thời gian** (lúc thẻ Order lật, mốc vàng và đỏ của đồng hồ Run): sửa khối Settings ở đầu script
  của thẻ (**Manage Note Types → Cards**); một lần Update của Sample Library sẽ thay mất phần bạn sửa.
  Mặt sau thẻ Run rút một câu hỏi tiếp theo mỗi lần ôn: nút ⓘ cạnh nó cho thấy khả năng của từng câu.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Thẻ Ask chỉ hiện câu hỏi | Memory Stages đang tắt, hoặc chưa được thiết lập cho Interview Speaking: bấm **Cập nhật** trong Samples. |
| Thẻ có gợi ý lật trước khi bạn nói | Auto Flip đang ở *Tự động*. Chuyển sang *Bán tự động*, hoặc tạm dừng bằng Ctrl+J. |
| Thẻ Order lật trước khi bạn chạm xong | Ở *Tự động*, khoảng chờ mặt hỏi vẫn chạy trong lúc bạn chạm. |
| Điểm không phải nút bạn bấm | Điểm đã đo thay cho nó. **Grading Status** cho biết ai đã chấm. |
| Một thẻ bạn trả lời tốt lại bị Hard | Thẻ bị trễ hạn, và điểm của nó đến từ lựa chọn hoặc các cú chạm, loại mà Overdue Guard mặc định không tin: tick **Lựa chọn và bài kiểm tra** trong **Câu trả lời đáng tin** của nó (mặc định tắt)<!-- setting: overdue_guard.trust_choice -->, hoặc giữ Hard. |
| Thẻ Order, Shadow hoặc Run không bao giờ đến | Chúng chờ thẻ đứng trước trong cùng note: học thẻ Ask tới khi nó vững. **Mở sau** của Memory Stages đặt thứ tự này. |
| Một note cũ chỉ tạo một thẻ | Nó điền một field đánh dấu (**AskCard**, **OrderCard**…): note như vậy giữ đúng một thẻ của nó. |
| Anki hỏi tải lên hay tải xuống toàn bộ | Bản cập nhật đã thêm một field (Parts, Parts audio). Chọn **Upload** trên máy bạn đã cập nhật. |
| Câu trả lời dài vẫn bị hỏi cả câu | **Parts** của nó có ít hơn hai phần, hoặc Step-through đang tắt cho note type này (khung Interview Speaking, **Note type features**). |
| Một phần không phát âm thanh | **Parts audio** đang trống: chạy Smart Notes cho note đó (dòng Parts audio của nó tạo mỗi phần một đoạn). |
| Một thẻ có nhãn **verify** | Dữ kiện của nó chưa được xác nhận. Kiểm tra và sửa note. |
| Thẻ Mock mãi không tới | Study Path của Interview Prep giữ nó cho tới khi chủ đề của nó đã luyện xong: bản đồ ở đầu khung Interview Prep cho biết còn bao xa |

## Ở đâu

- *Tools → Omnia* → **Samples** → **Interview Prep**: cài và cập nhật (cùng Learning Quiz).
- Khung riêng của **Interview Speaking** (tìm nó trong Samples): Conversation View, Step-through.
- *Tools → Omnia* → **Memory Stages**: các field, ngưỡng và **Mở sau** của note type này.
- *Tools → Omnia* → **Auto Flip**: **Chế độ**; **Voice Answer**: **Chấm câu trả lời nói**.
- *Tools → Create Filtered Deck*: deck ▶ Mock interview.
