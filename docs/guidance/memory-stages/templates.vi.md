# Memory Stages cho người viết template

## Cách dùng

Memory Stages cho [card template](../glossary/README.vi.md#card-template) của riêng bạn đi theo giai đoạn của thẻ, và chấm theo bài kiểm tra
của riêng bạn.

Bạn viết một card template hiện các lựa chọn, chữ cái đầu hoặc không gì cả, theo dạng câu hỏi của
thẻ:

1. **Bật Báo giai đoạn cho card template.** Cài đặt này nằm trên trang của Memory Stages, trong
   mục *Templates*.
2. **Đọc `window.omniaMastery`.** Nó có ở cả hai mặt, trước khi script của template chạy. Nó không
   có trong trình sửa thẻ, trong bản xem trước, và khi Memory Stages đang tắt: hãy cho template một
   cách hiển thị dự phòng.

   | Khóa | Giá trị |
   |---|---|
   | `card_id` | id của thẻ đang hiện; gửi lại cùng điểm số |
   | `stage` / `stage_index` | `"meaning"`, `"usage"` hoặc `"transfer"` / `0`, `1` hoặc `2` |
   | `retrievability` | khả năng nhớ thẻ lúc này, từ 0 tới 1 |
   | `stability_days` | [stability](../glossary/README.vi.md#fsrs-stability-và-retrievability) của thẻ, tính bằng ngày |
   | `format` | `"choice"`, `"cued"` hoặc `"produce"`: luôn là một dạng được chọn ở **Dạng câu hỏi thẻ hiển thị được** |
   | `format_wanted` | dạng mà riêng khả năng nhớ gợi ý |
   | `word_stage` / `word_retrievability` | giai đoạn và khả năng nhớ của note, đọc từ thẻ Truth |
   | `truth_stage` / `truth_retrievability` | của thẻ Truth, hoặc `null` khi nó chưa được ôn |
   | `auto_flip_active` | `true` khi Auto Flip sẽ chấm thẻ này theo giờ |
   | `reps` / `lapses` | số lần bạn đã trả lời / đã quên thẻ này |

3. **Đổi gợi ý theo dạng câu hỏi.** Mặt trước của *Meaning → Phrasal (typed)*:

   ```html
   <div>{{Meaning}}</div>
   <div id="hint"></div>
   {{type:Phrasal}}

   <script>
   (function () {
     var m = window.omniaMastery;            // missing in the editor and the previewer
     var format = m ? m.format : "produce";  // missing: the card looks as it always did
     var answer = "{{text:Phrasal}}";
     var hint = document.getElementById("hint");
     if (format === "choice") {
       var options = [answer].concat("{{text:Family}}".split(" · ")).sort();
       hint.textContent = "One of: " + options.join(" · ");
     } else if (format === "cued") {
       hint.textContent = "Starts with: " + answer.charAt(0) + "…";
     }
   })();
   </script>
   ```

4. **Báo điểm bài kiểm tra của bạn.** Gửi `omnia:word_mastery:score:CORRECT:TOTAL:MILLISECONDS:CARD_ID`
   qua `pycmd` (kiểm tra `pycmd` có tồn tại trước). Ví dụ, đúng 3 trên 4 trong 5,2 giây ở thẻ 1234:
   `omnia:word_mastery:score:3:4:5200:1234`.

   | Kết quả | Điểm |
   |---|---|
   | đúng hết | Good, hoặc Hard nếu quá **Trả lời chậm khi quá** (mặc định 60 giây)<!-- setting: word_mastery.slow_answer_ms --> |
   | đúng một phần | Hard |
   | không đúng câu nào | Again |
   | không hỏi gì: `0:0` (lần này chỉ có gợi ý) | nút bạn bấm |

## Lưu ý

- **Các tên không bao giờ đổi.** Mọi thứ [template](../glossary/README.vi.md#card-template) đọc vẫn mang tên *word_mastery* hoặc *mastery*:
  `window.omniaMastery`, sự kiện `omnia:mastery`, tiền tố `omnia:word_mastery:`. Có thể có thêm
  khóa mới; không khóa nào bị đổi tên hay bị bỏ.
- **Điểm được báo thay cho mọi nút**, kể cả Again, Easy và Good của Auto Flip. Nó thắng điểm của
  Typing Accuracy trên cùng thẻ. Trên thẻ quá hạn, Overdue Guard chỉ giữ nó khi tỉ lệ đúng đạt
  [mức tin cậy](../glossary/README.vi.md#mức-tin-cậy) (mặc định 100%)<!-- setting: overdue_guard.trust_measured_from -->, và không bao giờ đổi nó thành Again.
- **Điểm gửi từ bản xem trước hay Card Layout bị bỏ qua.** Chỉ thẻ trong màn hình ôn được chấm.
- **Điểm được báo bị quên** khi thẻ tiếp theo hiện ra. Nhấn nút trả lời khi câu hỏi còn hiện thì
  không chấm gì và vẫn giữ điểm đó.
- **Dạng câu hỏi mà thẻ không hiển thị được** được thay bằng dạng gần nhất đã chọn; `format_wanted`
  giữ dạng mà riêng khả năng nhớ gợi ý.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| [Template](../glossary/README.vi.md#card-template) lúc nào cũng hiện giống nhau | Bật **Báo giai đoạn cho card template**, và thử trong màn hình ôn, không phải bản xem trước. |
| [Điểm bài kiểm tra](terms.vi.md#điểm-bài-kiểm-tra) của bạn không được dùng | Gửi kèm `card_id` của thẻ, từ màn hình ôn. Điểm bị quên ở thẻ tiếp theo. |
| Grading Status không liệt kê Memory Stages cho bài kiểm tra của bạn | Nó được liệt kê khi template của bạn báo điểm. |
| Grading Status báo đang chờ bài kiểm tra ở thẻ không hỏi gì | Gửi `0:0` khi lượt hiện này không hỏi gì để chấm. |
