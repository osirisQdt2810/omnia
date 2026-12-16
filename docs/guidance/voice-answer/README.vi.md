# Voice Answer

## Cách dùng

Voice Answer cho bạn nói câu trả lời thay vì gõ. Nhận dạng giọng nói luôn qua mạng — một key trên
mạng hoặc một [endpoint](../glossary/README.vi.md#endpoint) của riêng bạn — và chưa có lựa chọn nào cho tới khi bạn chọn.

Bạn học một thẻ luyện nói:

1. **Thiết lập nhận dạng giọng nói, một lần.** *Tools → Omnia* → nút ⚙ bên trái mục **AI** (**Cài
   đặt: AI**) → **Giọng nói** → chọn một **[Nhà cung cấp](../glossary/README.vi.md#nhà-cung-cấp)** (OpenAI, Groq, hoặc [omnia-infer](../glossary/README.vi.md#omnia-infer)
   của riêng bạn) và nhập key của nó ở **🔑 Key**: xem [Cài đặt AI](../ai-settings/README.md).
2. **Bật Voice Answer.** **Model giọng nói** để ở **[Mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia)**, trừ khi bạn cho
   nó model riêng ở **Model**.

   ![Trang của Voice Answer: Phím ghi âm, Model giọng nói và Chế độ](images/02-pane.vi.png)
3. **Thiết lập các thẻ.** Voice Answer chạy trên mọi thẻ với các cài đặt trên trang của nó. Các
   field nó đọc nằm cùng phần kiểm tra dùng chúng (nhấn tiêu đề của một nhóm để mở):
   - **Field cụm từ khóa** (trong **So cụm từ khóa ›**): [field](../glossary/README.vi.md#field) liệt kê những gì một câu trả lời tốt sẽ nói, các cụm cách
     nhau bằng `||`: *wake up || have breakfast || take the bus || listen to a podcast*. Field nào
     cũng được: ở thẻ từ vựng, chính là từ đó (*Word*). Thẻ mà note không có field này thì được
     nghe, nhưng không bao giờ được chấm.
   - **Đưa về từ gốc**: bật thì *invested* được tính cho *invest* và *resilient* cho *resilience*;
     tắt thì chỉ đúng từ đó mới được tính. Hãy tắt khi đáp án là chính xác từ đó.
   - **Field đáp án mẫu** nằm trong **Cách so đáp án ›**, còn **Ngôn ngữ** trong **Nghe & nhận
     dạng**.
   - **Một note type hoặc một thẻ theo cách riêng:** nhấn **Note type / thẻ** cạnh **Hướng dẫn**,
     rồi **Thêm note type hoặc thẻ…**. Tới khi bạn đổi, một thẻ dùng cài đặt của
     [note type](../glossary/README.vi.md#note-type) của nó, còn note type dùng cài đặt của trang (dải thông báo nói rõ); nhấn
     **Tùy chỉnh**, đổi những gì khác, rồi **Lưu**. Mọi cài đặt đều có thể khác theo cách này, từ
     **Chế độ** tới **Điểm câu trả lời nói**; phím tắt và nút 🎤 giống nhau ở mọi nơi.
   - **Chỉ một thẻ của note type trả lời bằng giọng nói:** tùy chỉnh note type với **Trả lời bằng
     giọng nói** tắt, rồi tùy chỉnh thẻ của nó (ví dụ *mean2word*) với mục đó bật.
4. **Gặp thẻ.** Thẻ hỏi *Describe your morning routine.* Field **KeyPhrases** của nó liệt kê bốn
   ý cần nói.

   ![Mặt câu hỏi: thanh dưới cùng có Edit, 🎤, 🗣 và nhãn của Grading Status](images/03-question.vi.png)
5. **Nói.** Nhấn `Ctrl+Shift+R` (`Cmd+Shift+R` trên macOS), hoặc nút 🎤 sau **Edit**. Nút chuyển
   đỏ: **Đang ghi âm…**. Nói câu trả lời của bạn.
   - Lần đầu, hệ điều hành có thể hỏi Anki có được dùng micro không: hãy cho phép.
   - Với omnia-infer của riêng bạn, hãy cài model giọng nói trên thẻ của nó trong **🔑 Key** trước
     (lúc đó [trọng số](../glossary/README.vi.md#trọng-số) được tải), để câu trả lời đầu không phải chờ tải.

   ![Nút 🎤 ghi "Đang ghi âm…" màu đỏ](images/04-recording.vi.png)
6. **Dừng và xem kết quả.** Nhấn phím tắt lần nữa. Thẻ lật sang: **Bạn đã nói:**,
   *3/4 cụm từ khóa (75%)*, và cụm bị thiếu có dấu ✗.
   - **Điểm được tính thế nào:** N trên M [cụm từ khóa](../glossary/README.vi.md#cụm-từ-khóa). Một cụm được tính khi bạn đã nói
     ít nhất **Khớp cụm từ** (60%) số từ của nó, theo thứ tự nào cũng được. 3 trên 4 cụm là 75%.
   - **Kiểm tra cả nghĩa** (mặc định tắt) tính cả một cụm bị sót mà bạn nói theo cách khác, *over
     time* cho *in the long run*, khi model nhúng câu (sentence embedding) của nó thấy đủ gần
     (**Khớp nghĩa**). Lớp kiểm tra đầu so từng từ và không cần gì thêm; lớp này hỏi model. MiniLM
     chỉ đọc tiếng Anh; model đa ngôn ngữ đọc được mọi ngôn ngữ.
   - Khi bật **Chấm câu trả lời nói**, thanh **Các dải điểm** đổi điểm đó thành điểm chấm, không
     phải một model AI: Again dưới **Hard từ** (50%), Hard từ mốc đó, Good từ **Good từ** (80%),
     Easy từ **Easy từ** (95%). Kéo một mốc để dời nó. 75% là Hard: nhãn ghi *→ Hard do Voice
     Answer*. Không gì khác làm nó giảm: gợi ý không trừ điểm câu trả lời nói. Kéo mốc Easy tới
     đầu bên phải để có *Easy: chỉ 100%*: chỉ điểm tuyệt đối mới là Easy, còn 99% là Good.
   - Tắt **Hiện đáp án sau khi chép lời** (trong **Sau khi trả lời**) để xem lại lời của bạn trước
     khi thẻ lật.

   ![Mặt sau: Bạn đã nói, 3/4 cụm từ khóa (75%), "listen to a podcast" bị thiếu](images/05-result.vi.png)
7. **Kiểm tra một từ bị nghe sai.** Nhấn **🗣 Kiểm tra phát âm** dưới những gì bạn đã nói. Nó cho
   biết từ sai là do bạn hay do model nhận dạng: xem [Pronunciation check](pronunciation-check.md).

   ![Nút 🗣 Kiểm tra phát âm](images/06-pronunciation-button.vi.png)

### Ai chấm một câu trả lời nói

- Ở thẻ có ô gõ, kể cả choice của Memory Stages, lời bạn nói được điền vào ô. Answer Grading
  so từng chữ; Voice Answer cũng kiểm tra chúng, theo cụm từ khóa của thẻ.
- Bộ chấm đứng thấp hơn trong Grading Status › **Thứ tự chấm** quyết định. Mặc định Voice Answer
  đứng thấp hơn. Đưa Answer Grading xuống dưới để điểm gõ quyết định, ví dụ khi chính tả cần
  được tính.
- Một lần nhấn vào lựa chọn, hoặc một lần chạm trong quiz của template, do phần **Chọn** của Answer
  Grading chấm.
- Thẻ không có ô gõ và không có lựa chọn chỉ do Voice Answer chấm.

### Khi bạn ngập ngừng

Bạn có thể nói một đáp án ngắn (một từ, một cụm từ hoặc một câu) sau vài lần thử sai hoặc nói lại.
Voice Answer tìm nó trong những gì bạn nói và bỏ qua *uh*, *um*, *sorry*, *I mean* cùng các từ bị
lặp:

- **Nói đúng ngay lần đầu:** chấm như bình thường.
- **Đúng sau vài lần thử sai hoặc nói lại:** vẫn đúng, nhưng là *tự sửa*. Mặt sau ghi rõ điều đó
  dưới điểm. Khi bật **Chấm câu trả lời nói**, điểm của nó bị trừ **Mức trừ khi tự sửa** (mặc định
  25%) rồi rơi vào Các dải điểm: câu trả lời đủ sau một lần thử sai được 100% × (1 − 0,25) = 75%, tức
  Hard. 0%: chấm như câu trả lời trôi chảy.
- **Nằm giữa rất nhiều lần thử:** nhiều hơn **Số lần thử** (3), hoặc nhiều hơn **Số từ thừa trên
  mỗi từ của đáp án** (3), bị tính là đoán: Again.

Ví dụ: một thẻ hỏi từ có nghĩa *able to recover quickly*, với cụm từ khóa *resilient*. Bạn nói
*"Robust… strong… resilient."* Mặt sau ghi *Tự sửa (3 lần thử)* và thẻ được chấm Hard. Nói ngay
*"Resilient."* là Easy; *"Cat, dog, bird, fish, resilient."* là Again.

- **Chỉ giữ lại đáp án:** *"Headstand… handstand"* cho đáp án *handstand* được điền vào ô và hiện
  là *handstand*, kèm một dòng nhỏ *đã nghe: Headstand Handstand* bên dưới, ở mọi thẻ, kể cả thẻ
  gõ đáp án.
- **Cách so đáp án ›** (một nhóm bạn mở bằng tiêu đề) đặt quy tắc: *Dễ tính* (mặc định, như trên) hoặc
  *Chính xác*, khi đó chỉ tính đáp án được nói đúng y như đã viết.
- **Khớp câu** (90%): bạn phải nói được bao nhiêu phần của đáp án là cụm từ hoặc câu, theo đúng
  thứ tự.
- **Khớp từ (chữ viết + âm)** (0,80, luôn hiện): mức điểm mà một từ bạn nói được tính là từ của
  đáp án (chữ viết, âm và dạng từ); thấp hơn thì cặp từ được 0. *hacksaw* so với *hackstar* được
  0,75: không được tính ở 0,80. *headstand* so với *handstand* được 0,78: không được chấp nhận ở
  0,80, được chấp nhận ở 0,75. Cả hai cách so đáp án và điểm câu trả lời nói đều dùng nó.
  Cách mọi thứ khớp với nhau: [Dễ tính xếp lời bạn với đáp án thế nào](#dễ-tính-xếp-lời-bạn-với-đáp-án-thế-nào).
- **Theo mỗi lần thử thêm** (trong phần Chấm điểm, mặc định tắt, chỉ hiện khi mức trừ trên 0%): mức
  trừ được tính một lần cho mỗi lần thử sai, mỗi lần trên phần còn lại, không quá 100%. 25% mỗi
  lần: một lần thử sai → 75%, hai lần → 56% (0,75 × 0,75), tức Hard.
- Tắt **Voice Answer chấm các thẻ này** (trong **Chấm điểm**) thì vẫn nghe và kiểm
  tra, nhưng không chấm điểm: hãy tùy chỉnh nó tắt cho note type hoặc thẻ mà bộ chấm khác quyết
  định.
- Một đáp án mẫu dài không được tìm nguyên cả câu: các cụm từ khóa của nó được kiểm tra như trước.

### Điểm câu trả lời nói được tính thế nào

Khi bật **Chấm câu trả lời nói**, một câu trả lời nói được chấm từ 0% đến 100%, rồi **Các dải
điểm** đổi nó thành một mức (mặc định: Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy):

**điểm = đúng × tốc độ × (1 − ngập ngừng) × (1 − tự sửa)**

- **Đúng:** mỗi cụm từ khóa được tính theo phần bạn nói đúng, và thẻ lấy trung bình của chúng.
  Mỗi từ của cụm được tính theo độ giống của từ bạn nói (chữ viết, dạng từ, âm), và cụm lấy tổng
  của chúng chia cho số từ; một cụm dài được nói ít hơn khoảng một phần ba (34%) thì không được
  gì. Cụm mà
  **Kiểm tra cả nghĩa** tìm thấy trong câu trả lời của bạn được 100%. Một đáp án ngắn mà **Cách
  so đáp án** chấp nhận nâng điểm này lên mức khớp của nó khi mức đó cao hơn. Ở thẻ không có cụm
  từ khóa, điểm đúng chỉ là mức khớp đáp án đó ("khớp đáp án 91%" khi nói đúng 10 trên 11 từ);
  đáp án dài (hơn 15 từ) mà không có cụm từ khóa thì không được chấm.
- **Tốc độ:** trong **Ân hạn** (2 giây, cộng 0,5 giây cho mỗi cụm từ khóa sau cụm đầu tiên; đặt
  số thứ hai là 0 để có thời gian ân hạn cố định) điểm giữ 100%. Sau đó
  giảm đều tới **Điểm khi chậm** (75%) ở mốc **Chờ bạn bắt đầu nói** (6 giây). Thời gian tính từ
  lúc bắt đầu nghe, nên chế độ Thủ công không tính giờ.
- **Ngập ngừng:** từ đệm (*um*, *uh*), khoảng ngừng dài (dấu *…* model chép lời ghi ra) và âm kéo
  dài (*sooo*). Mỗi cụm từ khóa được miễn một lần; mỗi lần thêm bị trừ **Ngập ngừng** (5% mỗi
  lần), tối đa 15%. Đặt mức trừ là 0 để không tính ngập ngừng.
- **Tự sửa:** **Mức trừ khi tự sửa** (25%), chỉ trên phần của cụm được sửa, và tổng cộng không
  quá mức trừ đó.

Mọi phần luôn được tính. Ba dòng của nó (**Ân hạn**, **Điểm khi chậm**, **Ngập ngừng**) nằm trong
**Điểm câu trả lời nói ›**, gập lại bên trong Chấm điểm: nhấn để mở; nút ⓘ của nó cho thấy công
thức kèm ví dụ. Như mọi cài đặt, chúng có
thể khác theo note type hoặc thẻ. Grading Status cho thấy điểm được tính thế nào, ví dụ *đúng 100% × tốc độ 0.88 × ngập
ngừng −5% = 83% → Good*.

#### Một ví dụ, từng bước

Thẻ hỏi *"Why did your weekend plans change?"*, với các cụm từ khóa **weather forecast** và
**postpone the picnic**. Sau 3,5 giây bạn nói: *"Um, so the whether forcast said it would rain all
day, uh, so we decided to postpone our picnick until next weekend."*

1. **Làm sạch lời nói.** *um* và *uh* được bỏ ra và đếm: 2 lần ngập ngừng.
2. **Chấm từng cặp từ** (1,00 là cùng một từ; một cặp được tính từ 0,80):

   | Từ của cụm từ khóa | Từ nghe được | Điểm | Ghép? |
   |---|---|---|---|
   | weather | whether | 0,90 (đọc giống nhau) | ✓ |
   | forecast | forcast | 0,88 | ✓ |
   | postpone | postpone | 1,00 | ✓ |
   | the | the (ở đầu câu trả lời) | 1,00 | ✗ nó đứng trước *postpone* |
   | the | our | 0,00 | ✗ |
   | picnic | picnick | 0,86 | ✓ |

3. **Tìm cách xếp tốt nhất cho mỗi cụm.** *weather forecast* = (0,90 + 0,88) ÷ 2 = **0,89**.
   *postpone the picnic* = (1,00 + 0 + 0,86) ÷ 3 = **0,62** (thiếu *the*).
4. **Đúng** = (0,89 + 0,62) ÷ 2 = **0,75**.
5. **Tốc độ:** ân hạn = 2 + 0,5 = 2,5 giây; 3,5 giây là quá 1 giây, trên 3,5 giây còn lại tới mốc
   chờ 6 giây: 1 − 0,25 × 1 ÷ 3,5 = **0,93**.
6. **Ngập ngừng:** 2 lần, và được miễn 2 (mỗi cụm từ khóa một lần): không bị trừ.
7. **Tự sửa:** không có.
8. **Điểm** = 0,75 × 0,93 = **70% → Hard**.

Khi bật **Kiểm tra cả nghĩa**, *postpone our picnic* có nghĩa là *postpone the picnic*: cụm được
1,00, đúng = 0,94, và điểm là 0,94 × 0,93 = **88% → Good**.

#### Một cụm từ khóa được so thế nào

1. Bản chép lời được làm sạch: bỏ từ đệm, chữ hoa và dấu câu.
2. Mỗi cụm từ khóa được xếp riêng với toàn bộ bản chép lời: các từ của nó theo đúng thứ tự, cho
   phép có từ khác xen giữa, và các cụm theo thứ tự nào cũng được.
3. Cụm lấy tổng điểm của các từ đã ghép, chia cho số từ của cụm; chỉ cặp từ 0,80 trở lên mới được
   ghép, và dưới 0,34 thì cụm được 0.

Ví dụ *delivered on time* nghe thành *"deliverd on time"*: (0,89 + 1 + 1) ÷ 3 = **0,96**.

**Cách xếp tốt nhất, từng bước:** cụm từ khóa *delivered on time*, nghe được *"we delivered in
time"*.

| | we | delivered | in | time |
|---|---|---|---|---|
| **delivered** | 0,11 | **1,00** | 0,11 | 0,22 |
| **on** | 0,00 | 0,00 | 0,50 | 0,00 |
| **time** | 0,25 | 0,22 | 0,25 | **1,00** |

*on* và *in* giống nhau một chữ trên hai và có mã âm quá ngắn để được tính: 0,50, không ghép.
Các cách xếp các từ theo thứ tự:

- *delivered* với *delivered* và *time* với *time*, bỏ qua *in*, thiếu *on*: **2,00** (tốt nhất);
- chỉ *delivered*: 1,00; chỉ *time*: 1,00;
- *on* với *in*: không được (dưới 0,80).

Vậy cụm được 2,00 ÷ 3 = **0,67** nếu chỉ xét từ, và 1,00 khi **Kiểm tra cả nghĩa** thấy cùng
nghĩa.

| Bạn nói | Chỉ xét từ | Có Kiểm tra cả nghĩa |
|---|---|---|
| delivered on time | 1,00 | 1,00 |
| deliverd on time | 0,96 | 1,00 |
| delivered in time | 0,67 | 1,00 |
| delivered late | 0 (0,33 dưới 0,34) | 0 (nghĩa ngược lại) |
| arrived on schedule | 0 | 1,00 nếu đủ gần nghĩa |
| finished the project | 0 | 0 |

Không cần tách gì trước; từ không được ghép bị tính là thiếu; chỉ **Kiểm tra cả nghĩa** cứu được
một câu nói theo cách khác.

#### Các trường hợp đặc biệt

Cụm từ khóa: ① *tight deadline* ② *split the work* ③ *daily check-ins* ④ *delivered on time*.

| # | Bạn nói | Được bao nhiêu |
|---|---|---|
| 1 | Các cụm theo thứ tự khác (④ ③ ② ①) | 1,00 mỗi cụm: thứ tự các cụm không quan trọng |
| 2 | *"on time, we delivered"* | ④ 0,67: cách xếp tốt nhất là *on time*; 1,00 khi bật kiểm tra nghĩa |
| 3 | *"delivered everything on time"* | ④ 1,00: có từ xen giữa vẫn được |
| 4 | *"we delivered it"* | ④ 0: 0,33 dưới 0,34 |
| 5 | *"delivered on thyme"* | ④ 0,97: *thyme* đọc giống *time* (0,90) |
| 6 | *"delivered late, sorry, delivered on time"* | ④ 1,00 nhờ cách xếp tốt nhất; khi câu trả lời được nhận là tự sửa, 25% ÷ 4 = −6,25% |
| 7 | *"tight deadline"* với cụm thứ hai *deadline extension* | 1,00 và 0,50: một từ có thể dùng cho hai cụm |
| 8 | *"shipped on time"* | ④ 0,67 nếu chỉ xét từ; 1,00 khi bật kiểm tra nghĩa |
| 9 | Một cụm không được nói | 0, làm phần đúng giảm 25% |

#### Một câu trả lời đầy đủ

Sau 3 giây (ân hạn 2 + 3 × 0,5 = 3,5 giây với bốn cụm từ khóa) bạn nói: *"Um, we deliverd on time
— thanks to daily check-ins. I had to split up the work… under a tight deadline."* Các cụm được
1,00 / 1,00 / 1,00 / 0,96, nên đúng = **0,99**; tốc độ 1,00; một *um* và một khoảng ngừng, được
miễn bốn: không bị trừ. Điểm **99% → Easy**.

#### Một từ: *evoke*

Ân hạn 2 giây, chờ 6 giây, điểm khi chậm 75%, các dải điểm mặc định.

| Bạn nói | Khi nào | Cách tính | Mức |
|---|---|---|---|
| *"evoke"* | 1,2 giây | 100% | Easy |
| *"evokes"* | 1,2 giây | một dạng khác của từ: 0,90 → 90% | Good |
| *"um… evoke"* | 4 giây | tốc độ 0,88 × ngập ngừng 0,95 × tự sửa 1,00 (một từ đệm và một khoảng ngừng, miễn một) → 83% | Good |
| *"um, uh… evoke"* | 6 giây | tốc độ 0,75 × ngập ngừng 0,90 × tự sửa 1,00 → 68% | Hard |
| *"invoke… evoke"* | 3 giây | tốc độ 0,94 × ngập ngừng 1,00 × tự sửa 0,75 → 70% | Hard |
| *"provoke"* | 1,2 giây | 0,57, dưới 0,80: không phải từ đó → 0% | Again |

*evokes* chỉ được tính là *evoke* khi **Đưa về từ gốc** của thẻ đang bật.

#### Nói sai cụm

Sau 3 giây: *"We had a tight timeline, I divided the tasks, we had weekly meetings, and we
shipped on time."*

- Chỉ xét từ: ① 0,50 (*tight*) ② 0 (chỉ có *the* là 0,33, dưới 0,34) ③ 0 ④ 0,67 → đúng **0,29 →
  Again**.
- Khi **Kiểm tra cả nghĩa** tìm thấy ①, ② và ④: 1 / 1 / 0 / 1 → **75% → Hard**.

### Dễ tính xếp lời bạn với đáp án thế nào

Mỗi từ của đáp án được so với mỗi từ bạn đã nói, theo chữ viết và âm đọc: một điểm từ 0 tới 1.
Một cặp chỉ được tính khi đạt **Khớp từ** trở lên (mặc định 0,80).

Rồi một bảng được điền, mỗi hàng là một từ của đáp án và mỗi cột là một từ bạn đã nói. Mỗi ô giữ
nước đi tốt nhất trong ba nước:

- **ghép cặp** hai từ: được điểm của cặp;
- **bỏ qua một từ bạn nói**: một từ thừa, −0,1;
- **thiếu một từ của đáp án**: −1,0.

Các từ trước cặp đầu tiên và sau cặp cuối cùng không bị trừ gì, nên đáp án có thể bắt đầu và kết
thúc ở bất kỳ đâu trong lời bạn nói, nhưng các từ của nó giữ đúng thứ tự. Đọc ngược bảng từ ô tốt
nhất sẽ biết từ bạn nói nào ghép với từ nào của đáp án:

- **Độ bao phủ** = số từ của đáp án được ghép ÷ số từ của đáp án (phải đạt **Khớp câu**);
- **số từ thừa** = số từ bạn nói không ghép với từ nào ÷ số từ của đáp án (tối đa **Số từ thừa trên
  mỗi từ của đáp án**);
- các từ trước điểm bắt đầu mà mở đầu đáp án lại là **nói lại**: đáp án là *tự sửa*, được chấm theo
  **Mức trừ khi tự sửa**.

Ví dụ nhỏ: đáp án là *cat sat*, bạn nói *cat sa cat sat*. *sa* so với *sat* được 0,67, dưới 0,80,
nên không ghép.

|         | –  | cat | sa   | cat | sat   |
|---------|----|-----|------|-----|-------|
| –       | 0  | 0   | 0    | 0   | 0     |
| **cat** | −1 | 1   | 0,9  | 1   | 0,9   |
| **sat** | −2 | 0   | −0,1 | 0   | **2** |

Ô tốt nhất là 2, dưới *sat*. Đọc ngược, *sat* ghép với *sat* và *cat* với *cat* thứ hai. *cat* đầu
tiên đứng trước điểm bắt đầu và mở đầu đáp án lại: một lần nói lại, nên là tự sửa. Độ bao phủ 2
trên 2.

Ví dụ lớn hơn: đáp án là *the cat sat on the mat*, bạn nói *"um, the cat sa- the cat sat on a the
mat"*.

1. Từ đệm bị bỏ: *the cat sa the cat sat on a the mat*.
2. Các từ của đáp án được ghép theo thứ tự: *the cat sat on [a] the mat*. *the cat sa* phía trước là
   một lần nói lại, và *a* ở giữa là một từ thừa.
3. Độ bao phủ 6 trên 6 = 100%, đạt **Khớp câu** (90%). Số từ thừa 4 (*the, cat, sa, a*) ÷ 6 = 0,7,
   không quá 3: đã nói.
4. Có một lần nói lại: tự sửa, nên điểm bị trừ (100% × 0,75 = 75%, mặc định là Hard). Ô đáp án nhận
   *the cat sat on the mat*.

*"the cat on the mat"* thiếu *sat*: 5 trên 6 = 83%, dưới 90%: chưa nói.

### Trả lời rảnh tay

1. **Đặt Chế độ thành Tự động (rảnh tay).** Nó nghe khi audio của câu hỏi đã phát xong và qua
   **Bắt đầu nghe sau** (1 giây), và dừng khi bạn ngừng nói lâu hơn **Kết thúc sau khi ngừng nói**
   (1.2 giây).

   ![Trang của Voice Answer với Chế độ là Tự động (rảnh tay)](images/07-mode-auto.vi.png)
2. **Cứ nói.** Nút 🎤 ghi **Đang nghe…** với viền nét đứt. Ở phòng ồn, đặt **Độ nhạy** thành
   *Thấp*.
   - Ở thẻ trắc nghiệm, nói số thứ tự, chữ cái hoặc nội dung của lựa chọn.

   ![Nút 🎤 ghi "Đang nghe…" với viền đỏ nét đứt](images/08-listening.vi.png)

## Lưu ý

- **Auto Flip:** ở chế độ *Thủ công*, đồng hồ của nó vẫn chạy khi bạn ghi âm. Tạm dừng bằng
  `Ctrl+J`, hoặc dùng *Tự động (rảnh tay)*, chế độ này giữ Auto Flip lại tới khi bạn trả lời xong.
- **Thẻ gõ** được đo hai lần: bởi Answer Grading (ô gõ) và bởi Voice Answer (cụm từ khóa). Chỉ bộ
  chấm đứng thấp hơn trong [thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm) được tính.
- **Overdue Guard** giữ điểm theo [độ bao phủ](terms.vi.md#độ-bao-phủ) trên thẻ quá hạn khi **Câu trả lời nói** được tick trong
  các [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin) của nó. [Thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm): xem [Grading Status](../grading-status/README.md).
- **Không có cụm từ khóa** thì thẻ được chấm theo mức bạn nói khớp đáp án, khi đáp án ngắn (tối
  đa 15 từ); đáp án dài hơn thì không được chấm. Câu trả lời tiếng Nhật, tiếng Trung hay
  tiếng Thái không có điểm.
- **Bản ghi âm được gửi tới nhà cung cấp nhận dạng giọng nói bạn chọn:** dịch vụ trên mạng, hoặc
  [endpoint](../glossary/README.vi.md#endpoint) của riêng bạn (trên máy này, [omnia-infer](../glossary/README.vi.md#omnia-infer) giữ nó ở đây).
- **Kiểm tra nghĩa cần một model nhúng câu (sentence embedding):** bật **Kiểm tra cả nghĩa**, rồi chọn
  model ở **Model nhúng câu (sentence embedding)** ngay bên dưới ([mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia) cho tới khi bạn chọn). Danh
  sách gồm các model đã cài trên [endpoint](../glossary/README.vi.md#endpoint) của bạn: hãy cài một model trên thẻ của endpoint trong **🔑 Key** trước.
- **Endpoint và key thuộc từng máy.** Thêm chúng trên mỗi máy bạn ôn bài.
- **Cửa sổ hẹp** hoặc **Hide bottom bar during review** của Anki làm ẩn nút 🎤: phím tắt vẫn dùng
  được. Nút 🗣 chỉ nằm trên thanh khi nút 🎤 cũng ở đó.
- **Nhận dạng một từ nói riêng lẻ:** hãy dùng micro có sẵn của máy tính thay vì micro của tai
  nghe Bluetooth. Micro tai nghe gửi âm thanh chất lượng thấp, làm nhòe các âm như *s* và *f*, nên
  "surf" có thể thành một từ khác. **Nghiêng phần nhận dạng về phía đáp án** (bật sẵn, trong mục
  **Nghe & nhận dạng**) cho model nhận dạng giọng nói biết thẻ đang chờ câu trả lời nào, để nó không bị
  nghe thành một từ phổ biến hơn; model vẫn chép đúng những gì bạn nói, và đó là thứ được chấm.
  Nó chỉ gửi đáp án, nguyên vẹn, dù là một từ hay một câu, ví dụ: *English vocabulary practice.
  Expected answer: surf.* Nếu kết quả có gợi ý trống hoặc chắc chắn dưới 15%, câu trả lời được
  nghe lại không có gợi ý và kết quả tốt hơn được giữ. Kiểm tra phát âm có **Gợi ý đáp án** riêng,
  trong cửa sổ của nó.
- **Chữ hoa và dấu câu cuối từ giọng nói:** khi bật **Bỏ qua chữ hoa và dấu câu cuối từ giọng
  nói** (bật sẵn, trong mục **Nghe & nhận dạng**), những gì bạn nói được điền vào ô gõ theo đúng chữ hoa
  của thẻ và không có dấu chấm, ! hay ? mà model nhận dạng thêm vào, nên "Knitting needle." không
  bị tính sai so với "knitting needle". Câu trả lời bạn tự gõ không bao giờ bị đổi.
- **Sau khi chép lời:** trong **Sau khi trả lời**, **Hiện đáp án sau khi chép lời** (bật sẵn) lật
  thẻ
  khi lời bạn đã được chép xong. **Khi không nghe thấy gì**, chỉ hiện khi mục đó bật, quyết định
  chế độ Tự động làm gì khi bạn không nói gì: **Vẫn hiện đáp án** (mặc định), hoặc **Ở lại câu
  hỏi** tới khi bạn nhấn để trả lời lại. Trả lời sai thì đáp án vẫn hiện và vẫn được chấm. Tùy
  chỉnh chúng cho một note type hoặc thẻ bằng **Note type / thẻ**.
- **Cài đặt hiện theo công tắc của nó:** một cài đặt chỉ có tác dụng khi mục khác bật (các cài đặt
  Tự động dưới **Chế độ**) sẽ ẩn khi công tắc đó tắt, và vẫn giữ giá
  trị. **Bắt đầu nghe sau** đi từ 0 giây, theo bước 0,25 giây.
- **Ở chế độ Tự động không cần tai nghe:** nó chỉ bắt đầu nghe sau khi audio của thẻ phát xong
  (và sau **Bắt đầu nghe sau**, 1 giây). Tai nghe chỉ có ích nếu bạn phát lại audio trong lúc nó
  đang nghe, hoặc template phát audio muộn; trường hợp sau, hãy tăng **Bắt đầu nghe sau**.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *"… giờ chạy trong omnia-infer: hãy cài nó …"* | Một lựa chọn từ bản cũ trỏ tới engine cục bộ đã bị xóa. Hãy chọn một model nhận dạng giọng nói (bước 1). |
| *"Chưa chọn model nhúng câu (sentence embedding)"* | Chọn một model ở **Model nhúng câu (sentence embedding)**, ngay bên dưới **Kiểm tra cả nghĩa** trong trang Voice Answer. Danh sách trống? Hãy cài một model trên thẻ [endpoint](../glossary/README.vi.md#endpoint) [omnia-infer](../glossary/README.vi.md#omnia-infer) của bạn trong **🔑 Key**. Hoặc tắt kiểm tra nghĩa. |
| *"Không mở được micro"* | Kiểm tra quyền dùng micro của Anki trong hệ điều hành, và micro đã được cắm. |
| *"Không nghe thấy gì"* | Bản ghi âm im lặng hoặc quá nhỏ. Nói gần micro hơn. |
| Không có 🎤 sau **Edit** | Cửa sổ quá hẹp, thanh đang bị ẩn, hoặc **Hiện nút 🎤** đang tắt. Mở rộng cửa sổ, hoặc bật nút. Phím tắt vẫn dùng được. |
| Phím tắt không có tác dụng | Một phím khác đang dùng nó; Omnia đã báo tên khi bạn bắt đầu ôn. Chọn **Phím ghi âm** khác. |
| Thẻ tự lật khi bạn đang nói | Auto Flip đang tính giờ ở chế độ *Thủ công*. Tạm dừng nó (`Ctrl+J`) hoặc chuyển **Chế độ** sang *Tự động (rảnh tay)*. |
| *Không có câu trả lời* dù bạn đã nói | Nó không nghe thấy bạn bắt đầu. Đặt **Độ nhạy** thành *Cao*, hoặc tăng **Chờ bạn bắt đầu nói**. |
| Nó chuyển sang *nhấn để dừng* | Omnia không nghe trực tiếp được micro. Kiểm tra thiết bị thu âm, hoặc thử thiết bị khác (tai nghe Bluetooth có thể gây ra điều này), rồi nhấn phím tắt hoặc 🎤 để kết thúc câu trả lời: nó vẫn được ghi âm và chấm như bình thường. |
| *"Voice Answer chưa được thiết lập cho thẻ này"* | **Trả lời bằng giọng nói** đang tắt cho thẻ này hoặc note type của nó. Mở **Note type / thẻ**, chọn thẻ, **Tùy chỉnh**, rồi bật nó. |
| Một thẻ không bao giờ được chấm | Note của nó không có **Field cụm từ khóa** tên đó. Chọn đúng field, trên trang hoặc cho note type của nó trong **Note type / thẻ**. |
| Một dạng của từ bạn đã nói bị đánh ✗ | **Đưa về từ gốc** của thẻ đang tắt: chỉ đúng từ đó mới được tính. Bật nó lên nếu một dạng khác cũng nên được tính. |
| Lời bạn nói bị so với sai đoạn chữ | Mở **Note type / thẻ**, thêm [note type](../glossary/README.vi.md#note-type) và chọn **Field đáp án mẫu** của nó. |
| Một từ bạn nói rõ lại thành một từ khác | Nói vào micro có sẵn của máy, không phải micro của tai nghe Bluetooth, và để bật **Nghiêng phần nhận dạng về phía đáp án**. |
| Một [cụm từ khóa](../glossary/README.vi.md#cụm-từ-khóa) bạn đã nói bị đánh ✗ | Model có thể đã nghe nhầm: mở **Kiểm tra phát âm**. Hoặc hạ **Khớp cụm từ** xuống một chút. |
| *Tự sửa* dù bạn chỉ nói đáp án một lần | Một từ nói trước nó bị tính là một lần thử. Chỉ nói đáp án, hoặc đặt **Cách so đáp án** thành *Chính xác*. |
| Bị chấm Again dù bạn đã nói đáp án | Nó đến sau quá nhiều lần thử hoặc quá nhiều từ. Hãy nói riêng đáp án, hoặc tăng **Số lần thử** hay **Số từ thừa trên mỗi từ của đáp án**. |
| Lần chép lời đầu tiên lâu | Server của bạn đang nạp model. Các lần sau chỉ mất vài giây. |

## Ở đâu

- *Tools → Omnia* → **Voice Answer**, trong mục **Ôn tập**: công tắc và các cài đặt, từ trên
  xuống theo thứ tự một câu trả lời đi qua: **Nghe & nhận dạng**, **Khớp từ**, **Cách so đáp án
  ›**, **So cụm từ khóa ›**, **Chấm điểm** (với **Điểm câu trả lời nói ›**) và **Sau khi trả
  lời** (với **Nâng cao ›**: nhận xét của AI). Nhóm có › mở bằng tiêu đề và giữ như bạn để lại.
- **Note type / thẻ**, cạnh **Hướng dẫn** trên trang của nó: cài đặt riêng của một note type hoặc
  một thẻ.
- Grading Status › **Thứ tự chấm**: Answer Grading hay Voice Answer quyết định.
- *Tools → Omnia* → ⚙ **Cài đặt: AI** → **Giọng nói**: model giọng nói [mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia); **🔑 Key**: các [endpoint](../glossary/README.vi.md#endpoint) và model của chúng.
- Trong màn hình ôn: `Ctrl+Shift+R`, hoặc nút 🎤 sau **Edit**.
- [Thuật ngữ của Voice Answer](terms.vi.md): các từ chỉ nó dùng; các từ dùng chung nằm trong
  [bảng thuật ngữ](../glossary/README.vi.md).
