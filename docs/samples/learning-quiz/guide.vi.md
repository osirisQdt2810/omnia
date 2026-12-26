# Hướng dẫn học Learning Quiz

## Cách dùng

Học một môn kỹ thuật theo từng bài. Một [note](../../guidance/glossary/README.vi.md#note) là một **vòng**: tối đa sáu câu hỏi của
một bài, hỏi lần lượt. Nó tạo một [thẻ](../../guidance/glossary/README.vi.md#thẻ), **Lesson**: thẻ ghi tên bài và
tình huống, giáo viên mở bài, rồi hỏi lần lượt từng câu. Sai một câu thì cả vòng quay lại.

Bạn học bài đầu tiên của một môn Python:

1. **Thiết lập một lần.** Trong *Tools → Omnia* → **Samples**, chọn **Interview Prep** (nó gồm
   **Learning Quiz** và Interview Speaking) rồi bấm **Cài**. Khi cài, Omnia thiết lập:
   - **Idea by Idea:** bật. Nhờ đó Voice, Auto và điểm số chạy theo từng câu hỏi.
   - **Teacher's Note:** bật, cho câu trả lời bằng lời của bạn. Nó cần một model văn bản; không có
     thì bạn tự đánh dấu.
   - **Answer Grading:** chọn, gõ hay sắp xếp đúng là Good, sai là Again; câu trả lời bằng lời của bạn
     theo số dấu. Không câu nào bị tính là chậm.
   - **Voice Answer** và **Auto Flip:** sẵn sàng, và tắt cho đến khi bạn nhấn **Voice** hoặc **Auto** trên thẻ.

   Phần còn lại là của bạn: bật **Overdue Guard**, cho **Grading Status** hiện nhãn, và đừng thêm **Learning
   Quiz** vào **Memory Stages**. Chạy Smart Notes cho note mới: **Opening audio** là giọng của giáo viên. Cho
   mỗi bài một deck riêng, đánh số để A→Z là thứ tự học, với một preset như sau:

   | Option | Value |
   |---|---|
   | New cards/day | 999 trong preset; con số mỗi ngày của bạn (ví dụ 2) ở *This deck* trên deck lớn nhất của môn |
   | Insertion order | Sequential |
   | New card gather order | Deck |
   | New card sort order | Order gathered |
   | FSRS | bật, desired retention 0.90 |

   ![Khung Learning Quiz trong Mẫu, đã cài](images/01-install.vi.png)
2. **Mở một vòng.** Đọc tên bài và tình huống. Giáo viên mở bài, rồi câu đầu tiên tự hiện ra; nhấn Enter
   để đến thẳng câu đó. Nút **(i)** cạnh tên bài cho biết cách học thẻ này.

   ![Thẻ lúc mở ra: tên bài, tình huống, điều bạn sẽ biết, và lời của giáo viên](images/02-opening.png)
3. **Chọn.** Trả lời trong đầu, rồi bấm một phương án, nhấn số của nó hoặc nói nó ra; **0** là *I don't
   know* (không biết). Sau đó phương án nào cũng nói vì sao nó đúng hay sai, và dòng cần nhớ
   nằm lại bên trái. Enter để đi tiếp. **Larger** cho xem hình hoặc mã dài thật lớn; Esc đóng lại.

   ![Một lần chọn sai: cả hai phương án được đánh dấu, dưới mỗi phương án có lý do](images/03-pick.png)
4. **Gõ một giá trị.** Tính ra nó, đi từng dòng nếu là mã, rồi gõ: 0.25, .25, 1/4
   và 25% là như nhau.

   ![Đoạn mã và ô để gõ một giá trị](images/04-value.png)
5. **Sắp xếp các dòng.** Chạm dòng đầu tiên trước. **Start over** xóa hết để làm lại; lần chạm cuối là câu
   trả lời của bạn.

   ![Bốn dòng, hai dòng đã được chạm](images/05-order.png)
6. **Trả lời bằng lời của bạn,** gõ hoặc nói khi bật Voice; hay nhấn **I said it aloud** (đã nói thành tiếng)
   rồi tự đánh dấu. Nhận xét đánh dấu những ý bạn đã nêu, nói một điều cần sửa, và cho xem câu
   của bạn khi đã đủ ý. Bấm vào một dấu để đổi: dấu của bạn mới được tính.

   ![Câu trả lời bằng lời của người học: ba ý, hai ý được đánh dấu, và nhận xét của giáo viên](images/06-own-words.png)
7. **Đọc kết quả.** Thẻ lật lại: điểm, rồi từng câu hỏi với câu trả lời của bạn cạnh câu đúng. Bấm vào một
   câu để xem lại toàn bộ câu đó. Đúng hết thì vòng đó quay lại sau vài ngày, rồi vài tuần, các phương án
   đứng ở chỗ khác; có câu sai thì cả vòng quay lại ngay trong ngày.

   ![Mặt sau: điểm, và từng câu trả lời cạnh câu đúng](images/07-result.png)

### Viết một vòng

Điền **Track** (môn học), **Module** (`03 Dictionaries`), **Round** (`1/2`), **Title** (tên bài), **Context**
(tình huống, một câu), **Opening** (lời giáo viên, các câu ngăn bằng `||`) và **Ideas**:

```text
    ## Looking up | You look up one name among 100,000. What does a dictionary do?
    * Works out the name's place and looks there
    because: The place comes from the name itself.
    - Reads the names one by one until the right one turns up
    why: The work does not grow with the number of names.
    ## Writing twice | What does this print?
    ```
    ages = {"Ana": 31}
    print(len(ages))
    ```
    answer: 1
    ## What can be a key | Why can a list not be a key?
    say: A key's place comes from its hash. A list can change, so its hash would change too.
    check: The place comes from the hash
    check: A list can change
```

| Dòng | Là gì |
|---|---|
| `## tên \| câu hỏi` | mở một câu hỏi; tên của nó nằm trong danh sách bên trái |
| `*` và `-` | phương án đúng, và một phương án khác; `because:` ngay dưới nói vì sao |
| `answer:` | giá trị, như thẻ hiện ra. `value:` con số trần khi quanh nó có chữ, `near:` lệch bao nhiêu vẫn tính (`5%` hoặc `0.5`), `also:` cách viết khác, ngăn bằng `\|\|` |
| `1.` `2.` `3.` | các dòng cần sắp xếp, viết theo thứ tự đúng |
| `say:` và `check:` | một câu trả lời đầy đủ, và từng ý chính của nó |
| `why:` và `recap:` | vì sao câu trả lời đúng, và một dòng cần nhớ |
| các dòng nằm giữa hai dòng ba dấu backtick, và `step: tên \| nội dung` | mã, và một bước giải (nội dung là `?` thì bước đó để trống). Viết “line 7” trong câu hỏi hay một phương án thì code hiện số dòng |
| `figure: 1`, `after: 2` | hình trong field **Figures**, theo thứ tự: đi cùng câu hỏi, đi cùng câu trả lời |
| `before:` và `linked: yes` | ở trên `##` đầu tiên: điều một vòng trước đã dạy, và việc câu sau có dùng câu trước (khi đó thẻ mới nói vậy) |

## Lưu ý

- **Cả vòng nhận điểm của câu thấp nhất.** Đúng hết là Good; câu trả lời bằng lời của bạn mới nêu được một phần
  các ý là Hard; một câu sai, hoặc *I don't know*, là Again.
- **Câu đã trả lời thì khóa lại** cho đến khi vòng đó quay lại. Bạn xem lại được, không trả lời lần hai.
- **Câu trả lời bằng lời của bạn mà chưa có dấu nào thì điểm là của bạn.** Hãy đánh dấu, ở mặt sau cũng được,
  hoặc tự nhấn một nút.
- **Voice trên thẻ quiz:** nói lời của phương án hoặc số của nó, một giá trị, hoặc số của các dòng theo thứ tự;
  nói “done” để đi tiếp. Giá trị nào nó không đọc được thì nó hỏi lại.
- **Overdue Guard** hạ Good xuống Hard ở một vòng trễ hạn, trừ khi bạn tick **Lựa chọn và bài kiểm tra** trong
  **Câu trả lời đáng tin** của nó.
- **Các thẻ Quiz và Self cũ của bạn** giữ nguyên và vẫn được ôn như trước. Note mới không tạo chúng.
- **Không có Omnia** (điện thoại, bản xem trước) thẻ vẫn chạy bằng tay, và dòng trên cùng cho biết nên nhấn nút nào.

## Khi có gì đó không đúng

| Bạn thấy | Cách xử lý |
|---|---|
| Một dòng màu vàng hoặc đỏ dưới tên bài | Dòng đó nói note còn thiếu gì: tên bài, phương án đúng, dòng `say:` |
| “No audio yet” | Chạy Smart Notes cho note đó: **Opening audio** |
| “Opening audio has not one clip for each sentence” | Bạn đã đổi **Opening**: xóa **Opening audio** rồi tạo lại |
| Giá trị đúng mà bị tính sai | Nới `near:`, hoặc thêm cách viết của bạn vào `also:` |
| Câu trả lời bằng lời của bạn không bao giờ được đánh dấu | Chưa có model văn bản, hoặc Teacher's Note đang tắt: xem [hướng dẫn](../../guidance/teacher-note/README.vi.md) của nó |
| Thẻ không có nút **Voice** | Bật **Idea by Idea** cho Learning Quiz trong *Tools → Omnia* → **Tính năng** |
| Nhấn phím số mà không có gì xảy ra | Bấm vào thẻ một lần để nó nhận bàn phím |

## Ở đâu

- *Tools → Omnia* → **Samples** → **Interview Prep**: cài hoặc cập nhật note type (cùng
  Interview Speaking).
- *Tools → Omnia* → **Tính năng**: [Idea by Idea](../../guidance/idea-by-idea/README.vi.md) và
  [Teacher's Note](../../guidance/teacher-note/README.vi.md), mỗi cái có một công tắc cho Learning Quiz.
- **💬** ở thanh dưới của Anki khi đang ôn: **Tôi nên học thẻ này thế nào?**, **Vì sao tôi trả lời
  sai?**, **Giải thích dễ hiểu** hoặc **Đố tôi thêm**, về câu đang hiện. Chúng cần một model văn
  bản; bạn sửa chúng trong [Trợ lý](../../guidance/assistant/README.vi.md), mục **Câu hỏi nhanh**.
