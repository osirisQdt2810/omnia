# Hướng dẫn học Interview Speaking

## Cách dùng

Luyện trả lời câu hỏi phỏng vấn xin việc thành tiếng. Mỗi [note](../../guidance/glossary/README.vi.md#note) tạo một
[thẻ](../../guidance/glossary/README.vi.md#thẻ): thẻ có [field](../../guidance/glossary/README.vi.md#field) đánh dấu (**AskCard**, **OrderCard**, **ShadowCard**
hoặc **RunCard**) chứa chữ bất kỳ, ví dụ *x*.

| Thẻ | Hỏi gì | Bạn làm gì | Cần field |
|---|---|---|---|
| **Ask** | một câu hỏi của người phỏng vấn | chọn câu trả lời, điền các cụm bị che, hoặc nói cả câu | **AskCard**, **Prompt**, **Answer**; **KeyPhrases** và **Options** tạo gợi ý và các lựa chọn |
| **Order** | các phần của một câu trả lời, đã bị xáo | chạm theo thứ tự bạn sẽ nói | **OrderCard**, **Prompt**, **Options** (các phần theo đúng thứ tự, ngăn bằng \|\|) |
| **Shadow** | một câu trả lời mẫu, được phát to | nhắc lại với cùng nhịp điệu | **ShadowCard**, **Prompt**, **Back**, **Answer audio** |
| **Run** | một câu hỏi dài, mỗi phần một cue | kể cả câu trả lời trong 60 đến 120 giây | **RunCard**, **Prompt**, **RunCues**; **KeyPhrases** (các con số phải nói), **FollowUps** |

Bạn làm buổi phỏng vấn thử hôm nay:

1. **Thiết lập một lần.** Trong *Tools → Omnia* → **Samples**, chọn **Interview Speaking** rồi
   bấm **Cài**. Thêm câu hỏi và câu trả lời của bạn, hoặc nhập một deck. Khi cài, Omnia thiết lập:
   - **Memory Stages:** hỏi thẻ Ask trong một khung dưới thẻ (**Field câu trả lời** Answer, **Cụm
     từ khóa** KeyPhrases, **Lựa chọn lấy từ** Options, **Nhóm lựa chọn theo** Section, **Tách
     lựa chọn theo** Topic). Không có nó, thẻ Ask chỉ hiện câu hỏi.
   - **Voice Answer:** **Field đáp án mẫu** Back, Say và **Field cụm từ khóa** KeyPhrases.
   - **Conversation View:** nút 💬 trên note có tag `thread::` hiện cả cuộc hội thoại.

   Sau đó đặt **Auto Flip** là *Bán tự động*, bật **Overdue Guard**, bật **Hiện nhãn** của
   **Grading Status**. **Typing Accuracy** không có tác dụng: không thẻ nào có ô gõ.

   ![Trang Interview Speaking: đã cài, kèm Conversation View](images/01-install.vi.png)
2. **Ask, thẻ mới: chọn câu trả lời.** Ôn các thẻ đến hạn của deck, rồi học **▶ Mock interview**.
   Thẻ Ask mới, hoặc dưới **Choice khi khả năng nhớ dưới** (mặc định 70%),
   hiện bốn câu trả lời: của bạn và ba câu sai lấy từ **Options** (nếu thiếu, lấy câu trả lời của
   note khác cùng **Section**, không bao giờ cùng **Topic**). Chọn, rồi nói to. Đúng là Good, sai
   là Again.
   - Tạo **▶ Mock interview** một lần: *Tools → Create Filtered Deck*, tìm
     `deck:Interview is:new -is:suspended`, giới hạn **17**, thứ tự **Order due**. Mỗi ngày bấm
     **Rebuild**.

   ![Một thẻ Ask được hỏi dạng chọn một trong bốn câu trả lời](images/02-ask-choice.vi.png)
3. **Ask, nhớ một nửa: điền chỗ trống.** Từ 70%, từng
   [cụm từ khóa](../../guidance/glossary/README.vi.md#cụm-từ-khóa) của câu trả lời bị che:
   *I enjoy my current team, but I want to o _ n   a   p _ _ _ _ _ t e _ d   t o   e _ d, and this
   role gives me that* (ở đây theo kiểu chữ đầu và cuối).
   Nói cả câu, bấm **Xem các phần còn thiếu**, bỏ chọn cụm bạn chưa nói, rồi bấm **Xong**: nói đủ là
   Good, một phần là Hard, không cụm nào là Again. Không có cụm từ khóa: một ô, *Tôi đã nói được*.

   ![Câu trả lời hiện ra: own a product bị bỏ chọn, end to end được giữ, và Xong](images/03-ask-cued.vi.png)
4. **Ask, đã nhớ: nói cả câu.** Từ **Gõ từ stability** (mặc định 7 ngày) và **Gõ từ khả năng nhớ**
   (mặc định 85%),
   khung ghi *Nói to câu trả lời, rồi xem đáp án*. Trả lời, bấm **Xem đáp án**, rồi tự chấm, hoặc
   để Voice Answer chấm theo các cụm từ khóa bạn đã nói.

   ![Một thẻ Ask đã chắc: nói to câu trả lời, rồi xem đáp án](images/04-ask-say.vi.png)
5. **Order: chạm các phần.** Các phần của một câu trả lời, đã bị xáo và đánh chữ. Nói to thứ tự
   trong lúc chạm: xanh là đúng chỗ, đỏ là sai; **reset** làm lại từ đầu. Chạm hết thì thẻ tự lật và
   hiện thứ tự đúng. Memory Stages chấm theo các cú chạm: đúng chỗ hết là Good, một phần là Hard,
   không phần nào là Again.

   ![Một thẻ Order: đã chạm hai phần, một phần đúng chỗ](images/05-order.vi.png)
6. **Shadow, mặt trước: nhắc lại câu mẫu.** Câu trả lời mẫu được phát, chữ bị làm mờ. Nói hai lần
   với cùng nhịp điệu; **text** hiện chữ. Rồi bấm **Xem đáp án**.

   ![Một thẻ Shadow: chữ bị làm mờ, nút phát và text: hidden](images/06-shadow.vi.png)
7. **Shadow, mặt sau: tự chấm.** Chữ của câu mẫu và các cụm từ khóa. Nói thêm một lần, nhanh hơn
   một chút. Again nếu bạn không nhắc lại được, Good khi đúng trọng âm, Easy khi chỉ nghe là nói được.

   ![Mặt sau thẻ Shadow: chữ, các cụm từ khóa và cách chấm](images/07-shadow-back.vi.png)
8. **Run, mặt trước: kể cả câu chuyện.** Kể câu trả lời theo các cue trong lúc đồng hồ chạy, nhắm 60
   đến 120 giây; khi đã quen, ẩn cue bằng **cues**. Rồi bấm **Xem đáp án**.

   ![Một thẻ Run: bốn cue cho các phần và đồng hồ](images/08-run.vi.png)
9. **Run, mặt sau: kiểm tra từng phần.** Các phần, các con số bạn phải nói, và một câu hỏi tiếp:
   trả lời to. Again nếu thiếu một phần, Hard khi quá 2 phút, Good khi kịp giờ, Easy khi trôi chảy.

   ![Mặt sau thẻ Run: các phần, con số phải nói và một câu hỏi tiếp](images/09-run-back.vi.png)

### Mọi thẻ qua các tuần

| Thẻ | Khi nào đến | Ai chấm |
|---|---|---|
| **Ask** | thẻ mới trong ▶ Mock interview, rồi vào các ngày đến hạn: bốn câu trả lời khi còn yếu, che cụm từ khi nhớ dần, cả câu khi đã chắc | Memory Stages, theo lựa chọn hoặc dấu chọn của bạn; bạn, khi nói cả câu |
| **Order** | thẻ mới trong ▶ Mock interview, rồi vào các ngày đến hạn, luôn là chạm | Memory Stages, theo các cú chạm |
| **Shadow** | thẻ mới trong ▶ Mock interview, rồi vào các ngày đến hạn | bạn, hoặc Voice Answer |
| **Run** | tạm ngưng lúc đầu: bỏ tạm ngưng khi mọi phần đã đạt 7 ngày | bạn, hoặc Voice Answer |

Thẻ Ask hỏi cả câu từ **Gõ từ stability** (7 ngày) và **Gõ từ khả năng nhớ** (0.85), che các cụm từ
khóa khi dưới mức đó, và đưa ra bốn câu trả lời dưới **Choice khi khả năng nhớ dưới** (0.70) hoặc sau
Again. **Grading Status** (sau nút Edit) cho biết ai đã chấm; bước sau thắng, trừ khi dòng của nó ghi khác:

| Bước | Ai | Ở đây làm gì |
|---|---|---|
| 0 | **Nút bạn bấm**, hoặc **Auto Flip** | điểm khởi đầu |
| 1 | **Typing Accuracy** | không gì cả: không thẻ nào có ô gõ |
| 2 | **Voice Answer** | tỉ lệ cụm từ khóa bạn đã nói, khi bật **Chấm thẻ nói theo độ bao phủ** |
| 3 | **Memory Stages** | lựa chọn và các cú chạm của bạn; dấu chọn nhường cho điểm nói đã đo |
| 4 | **Overdue Guard** | hạ điểm trễ hạn, trừ khi được đo từ **Tin điểm đo được từ** (mặc định 100%)<!-- setting: overdue_guard.trust_measured_from --> |

## Lưu ý

- **Auto Flip ở chế độ *Tự động*:** thẻ có gợi ý không được đo, và thẻ Order lật trước khi bạn chạm
  xong. Hãy giữ *Bán tự động* vào ngày cần đánh dấu.
- **Good của Auto Flip ở thẻ nói** vẫn được ghi kể cả khi bạn bí. Bấm **Again** hoặc **Hard**
  trước khi vòng đếm hết; Enter đầu tiên dừng đếm ngược.
- **Voice Answer ở thẻ bị che cụm từ:** khi bật **Hiện đáp án sau khi chép lời**, nó lật thẻ trước
  khi bạn đánh dấu. Ở thẻ lựa chọn hoặc thẻ Order, nói lựa chọn của bạn thì không sao: nó được tính
  như một cú chạm.
- **Điểm của Voice Answer:** khi bật **Chấm thẻ nói theo độ bao phủ**, các cụm từ khóa bạn đã nói
  chấm thẻ: Good ở **Good từ** (mặc định 80%)<!-- setting: voice_answer.good_from -->,
  Hard ở **Hard từ** (mặc định 50%)<!-- setting: voice_answer.hard_from -->, thấp hơn là Again. Cue
  bạn tự đánh dấu nhường cho nó.
- **Điểm đã đo** ([điểm đã đo](../../guidance/glossary/README.vi.md#điểm-đã-đo)): đúng hết là Good, hoặc Hard
  sau **Trả lời bài kiểm tra chậm** (mặc định 60 giây)<!-- setting: word_mastery.slow_answer_ms -->. Đúng một phần là Hard, sai hết
  là Again. Không bao giờ Easy.
- **Tự chấm nghiêm khắc** khi không gì đo bạn (Shadow, Run, cả câu trả lời): Again nếu bạn bí hoặc
  phải đọc, Hard khi ngập ngừng lâu hoặc thiếu cụm từ, Easy chỉ khi trôi chảy.
- **Ô stage** trên thẻ (*stage 1*, *stage 2*…) là bước riêng của deck, lấy từ field **Stage**:
  nó không phải giai đoạn của Memory Stages.
- **Thẻ Run và thẻ pressure bắt đầu ở trạng thái tạm ngưng.** Bỏ tạm ngưng một thẻ Run khi mọi phần
  của câu trả lời đã đạt 7 ngày trở lên, và thẻ pressure khi thẻ Run của nó đạt 14 ngày.
- **Câu trả lời dài được chấm từng phần:** Again ở phần 3 không ảnh hưởng các phần khác.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Thẻ Ask chỉ hiện câu hỏi | Memory Stages đang tắt, hoặc chưa được thiết lập cho Interview Speaking: bấm **Cập nhật** trong Samples. |
| Thẻ có gợi ý được Good mà không hỏi dấu chọn của bạn | Auto Flip đang ở *Tự động*. Chuyển sang *Bán tự động*, hoặc tạm dừng bằng Ctrl+J. |
| Thẻ Order lật trước khi bạn chạm xong | Ở *Tự động*, khoảng chờ mặt hỏi vẫn chạy trong lúc bạn chạm. |
| Thẻ lật trước khi bạn đánh dấu | Voice Answer đã ghi âm ở một thẻ bị che cụm từ. |
| Điểm không phải nút bạn bấm | Điểm đã đo thay cho nó. **Grading Status** cho biết ai đã chấm. |
| Một thẻ bạn trả lời tốt lại bị Hard | Thẻ bị trễ hạn, và không gì đo nó từ **Tin điểm đo được từ** (mặc định 100%)<!-- setting: overdue_guard.trust_measured_from -->: Overdue Guard. |
| Thẻ Run hoặc pressure không bao giờ đến | Chúng bắt đầu ở trạng thái tạm ngưng. Bỏ tạm ngưng trong Browse khi chúng đã sẵn sàng. |
| Một thẻ có nhãn **verify** | Dữ kiện của nó chưa được xác nhận. Kiểm tra và sửa note. |

## Ở đâu

- *Tools → Omnia* → **Samples** → **Interview Speaking**: cài, cập nhật, Conversation View.
- *Tools → Omnia* → **Memory Stages**: các field và ngưỡng của note type này.
- *Tools → Omnia* → **Auto Flip**: **Chế độ**.
- *Tools → Omnia* → **Voice Answer**: **Chấm thẻ nói theo độ bao phủ**.
- *Tools → Create Filtered Deck*: deck ▶ Mock interview.
