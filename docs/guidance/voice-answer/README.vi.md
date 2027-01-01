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

   ![Trang của Voice Answer, phần Nghe](images/02-pane.vi.png)
3. **Thiết lập các thẻ.** Voice Answer chạy trên mọi thẻ với các cài đặt trên trang của nó (nhấn
   tiêu đề có › để mở):
   - **Đáp án của thẻ** chứa các field nó đọc. Đó là field của riêng một note type, nên chỉ được
     chọn cho một note type hoặc thẻ (xem ý tiếp theo); trên trang, chúng ghi *Chọn một note type
     / thẻ ở Note type / thẻ để chọn field của nó*. Để trống thì Voice Answer tự nhận ra từ thẻ:
     - **Field đáp án mẫu** (luôn dùng): ở thẻ cloze là phần chữ bị che, ở thẻ
       khác là field đầu tiên mà mặt sau hiện còn mặt trước thì không (*Back* ở thẻ Basic).
     - **Field cụm từ khóa** (không bắt buộc): [field](../glossary/README.vi.md#field) liệt kê những gì một câu trả lời
       tốt sẽ nói, các cụm cách nhau bằng `||`: *wake up || have breakfast || take the bus ||
       listen to a podcast*. Để trống thì tìm field có tên như *Key phrases* (*KeyPhrases*, *Key
       Phrases*); field khác cũng được khi bạn chọn nó, ở thẻ từ vựng chính là từ đó (*Word*).
       Thẻ không có cụm từ khóa thì được nghe, và chỉ được chấm như một đáp án ngắn; chọn
       **Không** khi note type không có chúng ([Note type không có cụm từ khóa](#note-type-không-có-cụm-từ-khóa)).
   - **Đưa về từ gốc** (trong **Chấm điểm › Khớp đáp án ›**): bật thì *invested* được tính cho
     *invest* và *resilient* cho *resilience*, cho cả đáp án mẫu lẫn cụm từ khóa; tắt thì chỉ đúng
     từ đó mới được tính. Hãy tắt khi đáp án là chính xác từ đó.
   - **Ngôn ngữ bạn trả lời** nằm trong **Nghe**.
   - **Một note type hoặc một thẻ theo cách riêng:** nhấn **Note type / thẻ** cạnh **Hướng dẫn**,
     rồi **Thêm note type hoặc thẻ…**. Tới khi bạn đổi, một thẻ dùng cài đặt của
     [note type](../glossary/README.vi.md#note-type) của nó, còn note type dùng cài đặt của trang (dải thông báo nói rõ); nhấn
     **Tùy chỉnh** rồi đổi những gì khác: mỗi thay đổi được lưu ngay khi bạn đổi. Mọi cài đặt đều có thể khác theo cách này, từ
     **Cách bắt đầu ghi âm** tới **Điểm câu trả lời nói**, và cả **Model giọng nói** lẫn **Model chấm điểm**
     ([Model riêng cho từng note type](#model-riêng-cho-từng-note-type)); phím tắt và nút 🎤
     giống nhau ở mọi nơi.
   - **Chỉ một thẻ của note type trả lời bằng giọng nói:** tắt note type bằng biểu tượng
     **Bật/Tắt**, rồi thêm thẻ của nó (ví dụ *mean2word*) và bật thẻ đó. Cài đặt vẫn được giữ.
   - **Chỉ các note type bạn liệt kê:** ở cuối **Note type / thẻ**, tắt **Chạy trên các note type
     khác**. Khi đó Voice Answer chỉ trả lời các note type và thẻ trong danh sách.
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
     ít nhất **Phần cụm từ khóa cần nói** (60%) số từ của nó, theo thứ tự nào cũng được. 3 trên 4 cụm là 75%.
   - **Kiểm tra cả nghĩa** (mặc định tắt) tính cả một cụm bị sót mà bạn nói theo cách khác, *over
     time* cho *in the long run*, khi model nhúng câu (sentence embedding) của nó thấy đủ gần
     (**Độ gần nghĩa cần đạt**). Lớp kiểm tra đầu so từng từ và không cần gì thêm; lớp này hỏi model. MiniLM
     chỉ đọc tiếng Anh; model đa ngôn ngữ đọc được mọi ngôn ngữ.
   - Khi bật **Chấm câu trả lời nói**, thanh **Các dải điểm cho câu trả lời nói** đổi điểm đó thành điểm chấm, không
     phải một model AI: Again dưới **Hard từ** (50%), Hard từ mốc đó, Good từ **Good từ** (80%),
     Easy từ **Easy từ** (95%). Kéo một mốc để dời nó. 75% là Hard: nhãn ghi *→ Hard do Voice
     Answer*. Không gì khác làm nó giảm: gợi ý không trừ điểm câu trả lời nói. Kéo mốc Easy tới
     đầu bên phải để có *Easy: chỉ 100%*: chỉ điểm tuyệt đối mới là Easy, còn 99% là Good.
   - Tắt **Hiện đáp án sau khi chép lời** (trong **Sau khi trả lời**) để xem lại lời của bạn trước
     khi thẻ lật.
   - **Khung câu trả lời** (trong **Nghe**: **Ở đáp án**, rồi **Câu trả lời của bạn**) chọn mặt
     sau hiện bao nhiêu phần kết quả này: **Đầy đủ** (tất cả, mặc định), **Gọn** (chỉ **Bạn đã
     nói:** và *✓ Đúng*, *✗ Chưa đúng* hoặc *Không có câu trả lời*; khi bật **Nhờ AI nhận xét**,
     **Xem thêm** mở phần còn lại) hoặc **Tắt** (không hiện gì, cũng không nhờ AI; câu đọc kết quả
     và điểm vẫn hoạt động). Một note type hoặc thẻ có thể có lựa chọn riêng.

   ![Mặt sau: Bạn đã nói, 3/4 cụm từ khóa (75%), "listen to a podcast" bị thiếu](images/05-result.vi.png)
7. **Kiểm tra một từ bị nghe sai.** Nhấn nút **🗣** trên thanh dưới cùng. Nó cho
   biết từ sai là do bạn hay do model nhận dạng: xem [Pronunciation check](pronunciation-check.md).

   ![Nút 🗣 Kiểm tra phát âm trên thanh dưới cùng](images/06-pronunciation-button.vi.png)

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
- **Tự sửa** ở một cụm từ: nói lại từ đầu (*"shopping, shopping cart"*; một chữ *the* thì không),
  chen từ gần giống từ kế tiếp (*"the cat sap sat"*), hoặc *sorry*/*no* sau lần thử sai.
- **Nằm giữa rất nhiều lần thử:** nhiều hơn **Lần thử tối đa cho mỗi từ** (3), hoặc nhiều hơn **Số từ thừa trên
  mỗi từ của đáp án** (3), bị tính là đoán: Again.

Ví dụ: một thẻ hỏi từ có nghĩa *able to recover quickly*, với cụm từ khóa *resilient*. Bạn nói
*"Robust… strong… resilient."* Mặt sau ghi *Tự sửa (3 lần thử)* và thẻ được chấm Hard. Nói ngay
*"Resilient."* là Easy; *"Cat, dog, bird, fish, resilient."* là Again.

- **Chỉ giữ lại đáp án:** *"Headstand… handstand"* cho đáp án *handstand* được điền vào ô và hiện
  là *handstand*, kèm một dòng nhỏ *đã nghe: Headstand Handstand* bên dưới, ở mọi thẻ, kể cả thẻ
  gõ đáp án.
- **Khớp đáp án ›** (trong **Chấm điểm**, một nhóm bạn mở bằng tiêu đề) đặt quy tắc: *Dễ tính* (mặc định, như trên) hoặc
  *Chính xác*, khi đó chỉ tính đáp án được nói đúng y như đã viết.
- **Phần câu cần nói** (90%): bạn phải nói được bao nhiêu phần của đáp án là cụm từ hoặc câu, theo đúng
  thứ tự.
- **Khớp từ (chữ viết + âm)** (0,90, luôn hiện): mức điểm mà một từ bạn nói được tính là từ của
  đáp án; thấp hơn thì cặp từ được 0. Điểm là độ giống nhau của hai từ về chữ viết và về âm, tính
  chung. *headstand* so với *handstand* được 0,82: không được chấp nhận ở 0,90, được chấp nhận ở
  0,80. Dạng khác của từ (**Đưa về từ gốc**), các từ thông dụng đọc giống nhau (*there*, *their*)
  và cách viết Anh hay Mỹ của cùng một từ (*theatre*, *theater*) luôn được tính, ở 0,90 hoặc bằng mức Khớp từ nếu mức đó cao hơn. Cả hai cách so đáp án và điểm
  câu trả lời nói đều dùng nó. Cách mọi thứ khớp với nhau: [4a. Khớp đáp án](#4a-khớp-đáp-án-b).
- **So âm theo**, hai tab ngay bên dưới, cho đáp án tiếng Anh:
  - **IPA** (mặc định) so các âm mà từ điển ghi cho mỗi từ, kể cả nguyên âm. **Tỉ lệ điểm âm**
    (60%), nằm trong tab này, là phần của âm trong điểm; phần còn lại là chữ viết: điểm = tỉ lệ ×
    âm + (1 − tỉ lệ) × chữ viết. *serial* cho *cereal*: âm 1,00, chữ viết 0,67, vậy là 0,6 × 1,00 +
    0,4 × 0,67 = 0,87.
  - **Double Metaphone** so mã phụ âm của hai từ, suy ra từ chữ viết, nửa âm và nửa chữ viết. Nó dễ
    chấp nhận hơn: *adapt* cho *adopt* được 0,90, còn với IPA là 0,80.

  *in so* cho *ensue* được 0,61 với IPA và 0,70 với Double Metaphone: cả hai đều không được tính ở
  0,90. Cặp có từ không nằm trong từ điển (viết sai, tên riêng) được tính bằng Double Metaphone,
  mỗi bên một nửa. Với ngôn ngữ khác, chỉ so chữ viết.
- **Từ viết liền hay viết rời** được tính như một: *lobster pot*, *lobster-pot* và *lobsterpot*
  khớp với nhau, *pom-pom*, *pom pom* và *pompom* cũng vậy, và một chỗ nghe nhầm vẫn được tính qua
  chỗ nối (*losterpot* cho *lobster pot* được 0,88: được tính ở 0,85, không được tính ở 0,90).
- **Theo mỗi lần thử thêm** (trong phần Chấm điểm, mặc định tắt, chỉ hiện khi mức trừ trên 0%): mức
  trừ được tính một lần cho mỗi lần thử sai, mỗi lần trên phần còn lại, không quá 100%. 25% mỗi
  lần: một lần thử sai → 75%, hai lần → 56% (0,75 × 0,75), tức Hard.
- Tắt **Chấm câu trả lời nói** cho một note type hoặc thẻ (tùy chỉnh ở đó) thì vẫn nghe và kiểm
  tra, nhưng không chấm điểm: dùng nó ở nơi bộ chấm khác quyết định.
- Một đáp án mẫu dài không được tìm nguyên cả câu: các cụm từ khóa của nó được kiểm tra như trước.

### Điểm câu trả lời nói được tính thế nào

Khi bật **Chấm câu trả lời nói**, mỗi câu trả lời đi qua bảy bước, từ trên xuống, và được chấm
từ 0% đến 100%:

**điểm = đúng × tốc độ × (1 − ngập ngừng) × (1 − tự sửa)**

Rồi **Các dải điểm cho câu trả lời nói** đổi nó thành một mức (mặc định: Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤
Easy). Grading Status cho thấy điểm được tính thế nào, từng yếu tố một.

Trong **Chấm điểm**, **Khớp đáp án ›** và **Cụm từ khóa ›** đứng trước: chúng cũng quyết định câu
đọc kết quả và việc qua thẻ bằng giọng nói, nên vẫn có tác dụng khi tắt chấm điểm. **Điểm câu trả
lời nói ›** và **Các dải điểm** thụt vào dưới **Chấm câu trả lời nói** và chỉ hiện khi nó bật.

![Chấm điểm: Khớp đáp án và Cụm từ khóa, rồi Chấm câu trả lời nói với Điểm câu trả lời nói và Các dải điểm bên dưới](images/16-grading.vi.png)

#### 1. Nghe

Ở chế độ rảnh tay, việc nghe bắt đầu khi audio của thẻ đã phát xong và qua **Bắt đầu nghe sau**
(0,25 giây). Thời gian tới từ đầu tiên của bạn là *tốc độ* của câu trả lời (bước 6). Không nói gì
trong **Chờ bạn bắt đầu nói** (6 giây) thì câu trả lời trống: Again. Ngừng nói bằng **Kết thúc sau
khi ngừng nói** (1,0 giây) thì câu trả lời kết thúc. Bản ghi âm bạn tự nhấn thì không tính giờ.

#### 2. Giọng nói thành chữ

Model nhận dạng giọng nói chép lại những gì bạn nói. **Nghiêng nhận dạng** quyết định nó được cho biết
bao nhiêu trước đó, để *pounce* không bị nghe thành *pounds* ([Nghiêng nhận dạng](#nghiêng-nhận-dạng)); **Bỏ qua
chữ hoa và dấu câu cuối từ giọng nói** bỏ chữ hoa và dấu chấm cuối mà nó thêm vào.

#### 3. Làm sạch

| Bạn nói | Phần được giữ | Được tính |
|---|---|---|
| *um*, *uh*, *er*, *hmm* | bị bỏ | mỗi cái một lần ngập ngừng |
| *…* (khoảng ngừng dài model chép lời ghi ra) | bị bỏ | mỗi cái một lần ngập ngừng |
| *sooo* (âm kéo dài) | được giữ | một lần ngập ngừng |
| *would would* (một từ nói hai lần liền) | *would* | không gì |
| *the cat… the cat sat* (một cụm nói lại) | giữ cả hai | một lần nói lại (bước 4a) |

*"um… evoke"* giữ *evoke* và tính 2 lần ngập ngừng.

#### 4a. Khớp đáp án (B)

*B* dành cho đáp án mẫu, khi nó có tối đa 15 từ. Mọi cách ghép các từ của đáp án với các từ bạn nói, **theo đúng thứ
tự**, đều được thử, và cách xếp có tổng cao nhất thắng:

- **ghép** hai từ, khi chúng đạt ít nhất **Khớp từ** (0,80 trong các ví dụ ở đây; mặc định là 0,90): + điểm
  của cặp;
- **bỏ qua một từ bạn nói** bên trong đáp án: −0,1;
- **bỏ qua một từ của đáp án**: −1,0;
- các từ trước và sau đáp án thì miễn phí.

Rồi **X** = phần các từ của đáp án được ghép. Dưới **Phần câu cần nói** (90%) thì đáp án chưa được nói
và *B* = 0; nếu không, *B* = tổng điểm các cặp chia đều cho các từ của đáp án (từ không được ghép
cộng 0, nên một từ thiếu chỉ bị trừ một lần). *2* và *two* được tính là cùng một từ.

*"book a tabel table for 2"*, đáp án *book a table for two* (*tabel* được 0,80, *table* 1,00):

| Cách xếp | Chỗ khác nhau | Cộng |
|---|---|---|
| X: *table* ghép với *tabel*, bỏ qua *table* | 0,80 − 0,1 | 0,70 |
| Y: bỏ qua *tabel*, *table* ghép với *table* | −0,1 + 1,00 | **0,90** |

Y thắng: cả 5 từ được ghép, X 100%, *B* = 5 ÷ 5 = **1,00**. *tabel* là một lần thử sai, nên câu
trả lời được tính là *tự sửa* (bước 6).

*"she recomended a quite restorant"*, đáp án *she recommended a quiet restaurant*:

| Từ của đáp án | she | recommended | a | quiet | restaurant |
|---|---|---|---|---|---|
| Nghe được | she 1,00 | recomended 0,95 | a 1,00 | quite 0,72 ✗ | restorant 0,90 |

*quite* dưới 0,80, nên *quiet* không được ghép: X = 4 ÷ 5 = 80%, dưới 90%: **chưa nói**, *B* = 0.
Nếu được tính, *B* sẽ là (1 + 0,95 + 1 + 0 + 0,90) ÷ 5 = 0,77.

*"the cad sad on a the matt"*, đáp án *the cat sat on the mat*: *cad* và *sad* được 0,67, dưới
0,80, còn *matt* được 0,90: X = 4 ÷ 6 = **67%**, chưa nói.

Bỏ qua một từ của đáp án, hay bỏ qua một từ bạn nói? Đáp án *a quiet place*:

| Bạn nói | Cách xếp tốt nhất | X |
|---|---|---|
| *"a quite place"* | bỏ qua *quiet* (−1,0): *quite* (0,72) không ghép được | 67%: chưa nói |
| *"a quite quiet place"* | bỏ qua *quite* (−0,1), *quiet* ghép với *quiet* (+1,00) | 100%, tự sửa |

Cũng bước này cho ra kết luận: **trôi chảy**; **tự sửa** (một lần thử sai hoặc một lần nói lại
trước đáp án); **chưa nói** (dưới **Phần câu cần nói**); hoặc **đoán** (nhiều hơn **Lần thử tối đa cho mỗi từ**, 3, hoặc
nhiều hơn **Số từ thừa trên mỗi từ của đáp án**, 3): Again. Các từ được ghép là phần được điền vào
ô gõ: *"Headstand… handstand"* điền *handstand*.

#### 4b. Khớp cụm từ khóa (A)

Cho từng cụm từ khóa (*A*). Các từ của cụm ghép với các từ bạn nói, theo thứ tự của cụm (từ khác có
thể nằm giữa, và các cụm có thể theo thứ tự bất kỳ); một cặp được tính từ **Khớp từ**, từ không
được ghép cộng 0; cụm lấy tổng điểm các cặp ÷ số từ của nó, và dưới 60% (**Phần cụm từ khóa cần
nói**) thì được 0 và coi như chưa nói. Rồi, khi bật
**Kiểm tra cả nghĩa**, mọi cụm từ khóa có từ hai từ trở lên được kiểm tra theo nghĩa: cụm đủ gần
(**Độ gần nghĩa cần đạt**, 0,60) được 1,00.

Một thẻ có các cụm từ khóa **postpone the picnic** và **heavy rain**. Bạn nói: *"um, we put off the
picnic because it rained a lot"*.

| Cụm từ khóa | Chỉ theo từ | Nghĩa (điểm của model) | Cụm được |
|---|---|---|---|
| postpone the picnic | (0 + 1 + 1) ÷ 3 = 0,67 | 0,63 ≥ 0,60 ✓ | **1,00** |
| heavy rain | (0 + 0,90) ÷ 2 = 0,45, dưới 60%: 0 | 0,54 < 0,60 ✗ | **0** |

*A* = (1,00 + 0) ÷ 2 = **0,50**; chỉ theo từ thì là (0,67 + 0) ÷ 2 = 0,33. *rained* được tính cho
*rain* với 0,90, một dạng khác của từ.

#### 5. Đúng

- Nói đúng từng từ (bỏ qua từ đệm, hoa thường và dấu câu): đúng = 1,00, và câu trả lời đúng.
- Nếu không, đúng = giá trị lớn hơn giữa *A* và *B*, và câu trả lời đúng khi một trong hai đúng:
  mọi cụm từ khóa đều đã nói, hoặc *B* tìm thấy chính đáp án.
- **Không có cụm từ khóa:** chỉ có *B*, cho đáp án tối đa 15 từ; đáp án dài hơn là *A*, cả đáp án
  được coi là một cụm, theo **Phần câu cần nói**.

Đáp án *the meeting was moved to friday at eleven in the morning*; bạn nói thiếu *at*:

| Thẻ | A | B | Đúng | Kết quả |
|---|---|---|---|---|
| cụm từ khóa *moved to friday*, *at eleven*, *in the morning* | (1 + 0 + 1) ÷ 3 = 0,67 | 10 ÷ 11 = 0,91 | **0,91** | Incorrect |
| không có cụm từ khóa | – | 0,91 | **0,91** | Incorrect |

Đáp án *book a table for two at seven*, với các cụm từ khóa *book a table*, *for two*, *at seven*:

| Bạn nói | A | B | Đúng khi có cụm từ khóa | Khi không có cụm từ khóa |
|---|---|---|---|---|
| *"book a table for two at seven"* | 1,00 | 1,00 | 1,00 | 1,00 |
| *"book a tabel for two at seven"* | 0,98 | 0,97 | 0,98 | 0,97 |
| *"book a table for two at eleven"* | 0,67 | 0 (X 86%) | 0,67 | 0 |
| *"book a table at seven"* | 0,67 | 0 (X 71%) | 0,67 | 0 |

*"book a tabel for two at seven"*: mọi cụm từ khóa đều đã nói: Correct, dù *B* tìm thấy *tabel*;
*"book a table at seven"*: thiếu *for two* và *B* không tìm thấy: Incorrect.

#### 6. Tốc độ, ngập ngừng, tự sửa

- **Tốc độ:** trong **Thời gian ân hạn trước khi tính tốc độ** (2 giây, + 0,5 giây cho mỗi cụm từ khóa sau cụm đầu tiên) là 1,00;
  sau đó giảm đều tới **Điểm khi trả lời chậm** (0,75) ở mốc **Chờ bạn bắt đầu nói** (6 giây). Bắt đầu sau
  4 giây, một cụm từ khóa: 1 − 0,25 × 2 ÷ 4 = **0,88**.
- **Ngập ngừng:** mỗi cụm từ khóa được miễn một lần; mỗi lần thêm bị trừ 5%, tối đa 15%; khoảng
  ngừng trên 1,2 giây được tính. 0% thì không tính.
- **Tự sửa:** **Mức trừ khi tự sửa** (25%), một lần, hoặc theo mỗi lần thử sai với **Theo mỗi lần
  thử thêm**. Nó được phát hiện một lần trên cả câu trả lời, nên nhiều cụm từ khóa chỉ chia đều mức
  trừ (ba cụm: 25% ÷ 3).

**Thời gian ân hạn trước khi tính tốc độ**, **Điểm khi trả lời chậm**, **Mức trừ khi ngập ngừng** và
**Mức trừ khi tự sửa** nằm trong **Chấm điểm › Điểm câu trả lời nói ›** (nút ⓘ của nó cho thấy
công thức). Nút ⓘ của **Mức trừ khi ngập ngừng** có công thức riêng:

![Nút ⓘ của Mức trừ khi ngập ngừng đang mở, chia thành các phần có tiêu đề](images/13-info-sections.vi.png)

#### 7. Mức điểm

Trước hết, câu hỏi có thể điều chỉnh điểm. Ở thẻ [Memory Stages](../memory-stages/README.vi.md),
gợi ý của một cue bị [trừ điểm trợ giúp](../glossary/README.vi.md#trừ-điểm-trợ-giúp) (và câu nói ở
một choice bị trừ **Nói đáp án ở choice: phạt**), còn một lượt Level 2 được
[thưởng Level 2](../glossary/README.vi.md#thưởng-level-2) (mặc định 50%): điểm s thành
R + (1 − R) × (1 − P) × s, với P là phạt và R là thưởng. Phần ngập ngừng và tự sửa của bạn vẫn nằm
trong điểm ở trên; chỉ các khoản này đến từ câu hỏi. Nói được 79% ở Level 2 với gợi ý điền chỗ
trống (5%): 0.50 + 0.50 × 0.95 × 0.79 = 87.5%, Good; không có thưởng thì 75%, Hard. Kể cả câu
đoán hoặc không nói gì cũng được thưởng: 50%, Hard.

Rồi **các dải điểm** đổi điểm thành một mức. Ở thẻ có nhiều bộ chấm cùng đo, Grading Status › **Thứ tự
chấm** quyết định: các bộ chấm chạy từ trên xuống, và mỗi bộ đứng thấp hơn đã đo được sẽ thay điểm
đã có (có thể đặt theo từng loại thẻ). Voice Answer tự đo, dù có ô gõ hay không; ô gõ chỉ cho
Answer Grading đo thêm chính tả.

#### Một từ: *evoke*

Ân hạn 2 giây, chờ 6 giây, điểm khi chậm 0,75, các dải điểm mặc định.

| Bạn nói | Lúc | Cách tính | Mức |
|---|---|---|---|
| *"evoke"* | 1,2 giây | 100% | Easy |
| *"um… evoke"* | 4 giây | tốc độ 0,88 × ngập ngừng 0,95 × tự sửa 1,00 (thừa một lần ngập ngừng so với một lần được miễn) → 83% | Good |
| *"um, uh… evoke"* | 6 giây | tốc độ 0,75 × ngập ngừng 0,90 × tự sửa 1,00 → 68% | Hard |
| *"invoke… evoke"* | 1,2 giây | tốc độ 1,00 × ngập ngừng 1,00 × tự sửa 0,75 (tự sửa) → 75% | Hard |
| *"hackstar, hackstar, hackstar"* (cho *hacksaw*) | 1,2 giây | mỗi lần 0,68, dưới 0,80: không bao giờ là từ đó → 0% | Again |

#### Những gì nó không làm được

- **Chỉ những thẻ trả lời bằng giọng nói:** thẻ tắt Voice Answer (công tắc riêng của thẻ, nếu
  không có thì của note type) không được ghi âm.
- **Phải có gì đó để chấm:** ngôn ngữ viết không có dấu cách (tiếng Nhật, tiếng Trung, tiếng Thái)
  chỉ được hiện ra, không bao giờ được chấm.
- **Thẻ có lựa chọn:** nói chữ cái, số hoặc nội dung của lựa chọn thì lựa chọn đó được chọn; Voice
  Answer không chấm nó (Answer Grading chấm lựa chọn); từ không ứng với lựa chọn nào thì "không
  hiểu".

### Trả lời rảnh tay

1. **Đặt Chế độ thành Tự động (rảnh tay).** Nó nghe khi audio của câu hỏi đã phát xong và qua
   **Bắt đầu nghe sau** (0,25 giây), và dừng khi bạn ngừng nói lâu hơn **Kết thúc sau khi ngừng
   nói** (1,0 giây).

   ![Trang của Voice Answer với Cách bắt đầu ghi âm là Tự động (rảnh tay)](images/07-mode-auto.vi.png)
2. **Nói khi nút 🎤 ghi Đang nghe…** (viền nét đứt). Trước đó nút ghi **Đang chờ…**: micro đang
   chuẩn bị, mất một thoáng, hoặc khoảng một giây với tai nghe Bluetooth, và từ nói lúc này có
   thể bị bỏ lỡ. Ở phòng ồn, đặt **Độ to cần khi trả lời** thành *Thấp*.
   - Ở thẻ trắc nghiệm, nói số thứ tự, chữ cái hoặc nội dung của lựa chọn.
   - Trong lúc chờ bạn, năm chấm sau **Đang nghe…** cho thấy nó nghe bạn to tới đâu (●●●○○);
     chấm đầy dần khi bạn gần tới mức bắt đầu một câu trả lời. Rê chuột lên 🎤 để đọc vì sao nó
     chưa bắt đầu: *Quá nhỏ*, *Đủ to nhưng chưa giống giọng nói*, hoặc *Micro không gửi âm thanh
     nào tới*.
3. **Không nói gì thì nó nghe lại.** **Khi không nghe thấy gì, nghe lại** bắt đầu
   lượt nghe kế ngay. Tắt đi thì nó dừng ngay lần im lặng đầu tiên. **Số lần nghe lại tối đa** (mặc định 3,
   *Không giới hạn* ở 0)<!-- setting: voice_answer.listen_again_times --> là số lần trên một thẻ; khi không giới hạn, micro mở cho tới
   khi bạn trả lời, lật thẻ hoặc nhấn Esc.

   ![Nút 🎤 ghi "Đang nghe…" với viền đỏ nét đứt](images/08-listening.vi.png)
4. **Đáp án ngắn nói đúng thì dừng ngay.** Khi đáp án của thẻ là một từ hoặc một cụm ngắn và
   model giọng nói của bạn đủ nhanh (chép lời câu trả lời trước trong chưa tới nửa giây), chỉ
   cần ngừng một chút sau khi nói đúng là câu trả lời kết thúc ngay, không phải chờ hết **Kết
   thúc sau khi ngừng nói**. Câu trả lời sai không bao giờ bị dừng sớm: cứ nói tiếp hoặc tự sửa,
   và nó được kiểm tra khi bạn ngừng, như mọi khi. Nói lại đáp án và “done” ở mặt sau cũng vậy.
   Câu trả lời đầu tiên sau khi mở Anki luôn chờ đủ thời gian ngừng.
5. **Trả lời trong lúc audio của câu hỏi đang phát.** Bật **Nghe trong lúc audio của thẻ đang
   phát** (dưới *Tự động*, mặc định tắt)<!-- setting: voice_answer.question_overlap --> thì nó
   nghe ngay khi câu hỏi hiện ra, từ trước khi audio bắt đầu và suốt lúc nó phát; audio không
   bao giờ bị dừng, và bạn nói lúc nào cũng được. Câu
   trả lời đầu tiên có lời là câu trả lời của bạn: nút 🎤 hiện ✓ hoặc ✗ và những gì nghe được, và
   thẻ lật (được chấm như mọi khi) khi audio phát xong; R phát lại audio và nó cũng chờ phần đó.
   Im lặng hay tiếng ồn không được tính: nó vẫn nghe tiếp sau khi audio phát xong.

### Chọn micro và cách xử lý tiếng ồn

Cả ba nằm trong **Nghe**, ngay trên **Cách bắt đầu ghi âm**.

- **Micro**: *Mặc định của hệ thống* (micro mà cài đặt âm thanh của hệ thống chọn), hoặc một trong
  các micro đang được cắm. Voice Answer ghi âm và lắng nghe bằng micro này, ở cả hai chế độ. Ví
  dụ: dùng tai nghe Bluetooth trên Mac, hãy chọn micro có sẵn của Mac để tai nghe giữ chất lượng
  âm thanh đầy đủ. Micro chỉ thuộc về máy tính này: mỗi máy bạn dùng để ôn giữ lựa chọn riêng, và
  mọi note type đều dùng nó. Trang của một note type cũng hiện mục này, kèm dòng *Máy tính này,
  mọi note type*; đổi ở đó là đổi cho máy tính này.
  - **Kiểm tra mức âm…**, ngay dưới nó, lắng nghe micro đang chọn trên màn hình và cho thấy mức
    âm: *Có âm thanh*, *rất nhỏ* (hãy tăng mức âm đầu vào), hoặc *không gửi âm thanh nào tới máy
    tính này*.
  - Khi micro hoàn toàn không gửi âm thanh, Voice Answer dừng và báo *"… không gửi âm thanh nào
    tới máy tính này"*, kèm **Dùng** *(micro có sẵn của máy)* để đổi chỉ bằng một cú bấm và
    **Cách khắc phục**. Hãy xem thanh mức âm đầu vào của nó trong cài đặt âm thanh của hệ thống.
    Tai nghe Bluetooth đang kết nối cả với điện thoại (multipoint), hoặc bật Speak-to-Chat, có
    thể không gửi gì: ngắt kết nối nó khỏi điện thoại, hoặc tắt các tính năng đó.
- **Tai nghe Bluetooth**, ngay dưới **Micro** (mặc định *Chờ chuyển xong*)<!-- setting: voice_answer.bluetooth_headset -->:
  Voice Answer làm gì khi micro và loa của bạn là cùng một tai nghe Bluetooth. Tai nghe như vậy
  chuyển sang chế độ gọi khi micro của nó mở và chuyển lại khi micro đóng; mỗi lần chuyển mất
  từ một tới vài giây và làm mất phần đầu của âm thanh đang phát lúc đó (*"Correct"* nghe thành
  *"…rect"*). Dòng bên dưới cho biết lúc này micro và loa của bạn có phải là một tai nghe không:
  nếu là hai thiết bị, không có gì được làm, dù bạn chọn gì. Giống **Micro**, mục này thuộc về
  máy tính này.
  - *Chờ chuyển xong*: sau mỗi câu trả lời, âm thanh tiếp theo (kết quả, audio của thẻ, các mục
    được đọc) tự chờ tới khi tai nghe trở lại chất lượng đầy đủ, rồi phát ngay lúc đó: không có
    gì phải chỉnh. Nếu tai nghe không chuyển, không có gì phải chờ, nên cứ để nguyên lựa chọn
    này. Trong lúc bạn ôn, tai nghe cũng được giữ thức bằng một âm thanh im lặng, nên audio của thẻ
    phát ngay cả khi thẻ trước im lặng lâu; micro vẫn đóng, và
    âm thanh im lặng này tự nghỉ sau hai phút không có thẻ mới. Nó hợp khi bạn ôn xa máy tính, nơi micro của máy không nghe được bạn.
  - *Giữ micro mở*: micro mở từ thẻ đầu tiên cho tới khi bạn rời màn hình ôn, nên tai nghe không
    chuyển qua lại giữa các câu trả lời, và mọi âm thanh nghe như cuộc gọi trong lúc đó. Hãy chọn
    khi một âm thanh ổn định quan trọng với bạn hơn chất lượng đầy đủ.
- **Cách xử lý tiếng ồn**: ba tab, **Tiêu chuẩn | Chống ồn | AI**, mặc định là *Tiêu chuẩn*. Mục này
  được đồng bộ như các cài đặt khác, và một note type hay một thẻ có thể có lựa chọn riêng (ví
  dụ *Chống ồn* cho deck bạn ôn trên xe buýt).
  - *Tiêu chuẩn* chỉ dựa vào độ to; **Độ to cần khi trả lời** quyết định to tới mức nào.
  - *Chống ồn* kiểm tra thêm âm thanh có giống giọng nói và có thay đổi liên tục không, nên quạt,
    máy lạnh hay một tiếng rè đều đều không giữ cho việc nghe mãi mở. **Độ khắt khe với giọng
    nói** (*Thấp*, *Vừa*, *Cao*) quyết định âm thanh phải giống giọng nói tới mức nào: *Thấp*
    cho giọng nhỏ trong phòng yên tĩnh, *Cao* khi ngồi cạnh quạt kêu to. Nó đánh giá giọng bạn
    so với tiếng của căn phòng: giọng to hơn tiếng quạt một chút vẫn được tính, còn riêng tiếng
    quạt thì không. Khi ngồi xa micro, hãy chọn *Vừa* hoặc *Thấp*.
  - *AI* hỏi một model nhỏ biết lời nói nghe như thế nào, nên hơi thở, tiếng ghế, tiếng gõ hay tiếng
    nhai không làm bắt đầu một câu trả lời, dù to tới đâu. Xem phần tiếp theo.

### Phân biệt lời nói với tiếng ồn bằng AI

Chọn cách này khi micro bắt đầu một câu trả lời dù bạn chưa nói gì.

1. **Có omnia-infer trên máy tính này**, bản 1.7 trở lên:
   [cài một lần](../ai-settings/omnia-infer.vi.md) và để nó chạy trong lúc bạn ôn.
2. **Chọn tab *AI*** của **Cách xử lý tiếng ồn**, ở trang của Voice Answer hoặc của một note type.
3. **Tải model.** Bấm **Tải model…** dưới **Model nhận biết giọng nói**. Trên thẻ omnia-infer của bạn,
   mở **Model nhận biết giọng nói**, bấm **⬇ Tải về** ở **Silero VAD** (2 MB), chọn nó rồi **Lưu**.
   Một note type hoặc một thẻ có thể dùng model khác: chọn ở trang riêng của nó.
4. **Ôn như bình thường.** Không có gì khác: nói câu trả lời sau khi thấy **Đang nghe…**, hoặc sớm
   hơn một chút cũng được.

- **Ngưỡng nhận là giọng nói** là 50%. Tăng lên khi tiếng ồn vẫn làm bắt đầu câu trả lời; giảm xuống
  khi từ nói nhỏ bị bỏ sót. **Độ to cần khi trả lời** vẫn có tác dụng.
- **Nếu không hỏi được model** (omnia-infer đang tắt, model chưa cài, hoặc quá chậm), riêng lượt nghe
  đó tiếp tục như *Chống ồn* và không mất lời nào của bạn. Khung câu trả lời cho biết lý do.
- **Câu trả lời đầu tiên sau một lúc nghỉ** có thể hiện **Đang chờ…** lâu hơn khoảng 2 giây, vì model
  đang được nạp. Những gì bạn nói trong lúc đó vẫn được nghe.
- **Với server ở nơi khác**, mỗi âm thanh phải đi và về trước, nên Omnia nhận ra lúc bạn bắt đầu và
  ngừng nói chậm hơn. omnia-infer trên máy tính này trả lời trong khoảng 1/25 giây.

### Nghiêng nhận dạng

Một từ nói riêng lẻ không có ngữ cảnh, nên model nhận dạng đoán thành một từ phổ biến hơn: một
tiếng *pounce* rõ ràng lại thành *Pounds.* **Nghiêng nhận dạng**, trong mục **Nhận dạng**, quyết
định model được cho biết bao nhiêu trước khi nghe bạn. Càng được cho biết nhiều, nó càng nghiêng
về đáp án, kể cả khi bạn nói sai. Mỗi câu trả lời một mức, từ ít gợi ý nhất tới nhiều nhất:

| Mức | Model được cho biết | Ví dụ, với *pounce* |
|---|---|---|
| **Tắt** | Không gì cả. | nghe thành *Pounds.*, chấm như vậy |
| **Kiểm tra âm học** | Không gì cả; sau đó **Model chấm điểm** so âm thanh của bạn với những gì nghe được và với đáp án. | nghe thành *Pounds.*; theo âm thì khớp *pounce* hơn hẳn, nên *pounce* được chấm, kèm *→ theo âm* |
| **Nhẹ** | Ngữ cảnh của thẻ, với đáp án và các dạng của nó được che đi. | *To jump forward suddenly to attack someone, after waiting. The cat … on the mouse.* |
| **Câu dẫn** | Một câu ví dụ của thẻ, cắt ngay trước đáp án. | *The cat was hiding in the bushes, ready to* |
| **Từ nghe giống** | Đáp án đặt giữa các từ nghe giống nó. | *bounce, pounds, pounce, pounced.* |
| **Danh sách từ** | Đáp án giấu giữa vài từ thông dụng; sau đó **Kiểm tra âm học** chạy trên những gì nghe được. | *done, pounce, engine, lemon, rabbit.* |
| **Đầy đủ** (mặc định) | Chính đáp án. | *pounce.* |

**Cách chấm điểm: theo từ hay theo âm** (dưới **Nghiêng nhận dạng**) chọn cách Kiểm tra âm học và **Khớp với đáp án** so âm
thanh của bạn, và **Model chấm điểm** bên dưới liệt kê các model của cách đó trên các
[endpoint](../glossary/README.vi.md#endpoint) của bạn: **Theo từ** (mặc định), một model Whisper
trên [omnia-infer](../glossary/README.vi.md#omnia-infer) 1.3+, mang cả cách đoán của Whisper; **Theo
âm**, bộ nhận dạng âm *wav2vec2-phonemes-large* (omnia-infer 1.4+), chỉ so các âm. Một note type có
thể có cách và model riêng.

Mỗi mức hiện các hàng riêng của nó ngay bên dưới:

- **Kiểm tra âm học**
  1. **Chấp nhận khi đáp án có khả năng ít nhất** (85%, cả hai cách): đáp án thay cho những gì nghe
     được khi P(đáp án) ÷ P(nghe được) đạt mức này (từ nghe được chỉ được giữ khi có khả năng cao
     hơn 1,18 lần). *pounce* nghe thành *Pounds.*: theo từ ≈ 16%, giữ nguyên; theo âm ≈ 335%, nên
     kết quả ghi *Nghe được: “Pounds.” → Kiểm tra âm học: “Pounce.”* kèm lý do, rồi được chấm như
     thường.
     Theo âm, đáp án còn phải gần với các âm nghe được: một nguyên âm lệch do giọng của bạn chỉ bị
     trừ ít, còn khác phụ âm thì bị trừ nhiều. Nếu không đủ gần, những gì nghe được được giữ lại và
     dòng đó nói rõ: *Lý do: âm của bạn /s oʊ s oʊ/ quá xa so với âm của đáp án /s w aɪ p/.*
     Tiếng thở hay tiếng ghế mà model giọng nói viết thành *Thank you.* được coi là chưa nói gì,
     không phải một lần sai, khi model nghe âm không nghe thấy âm nào của nó.
  2. Với đáp án dài, từng cụm từ khóa bị sót cũng được so riêng, nên một cụm nghe sai có thể được
     tính mà không cần cả câu.
     Đáp án dài không có cụm từ khóa thì từng đoạn bị nghe sai (tối đa bốn từ) được so như vậy,
     ngay tại chỗ, không bao giờ thêm từ bạn đã bỏ: đáp án *felt yes zebra then*, nói *felt yes
     then* và nghe thành *fell yes then*, có thể được tính là *felt yes then*.

  ![Nghiêng nhận dạng ở Kiểm tra âm học: Model chấm điểm và Chấp nhận khi đáp án có khả năng ít nhất, thụt vào bên dưới](images/09-hint-acoustic.vi.png)
- **Nhẹ**: **Field ngữ cảnh, theo thứ tự**, ở trang của một note type hoặc thẻ (**Note type / thẻ**): các
  field có nội dung dùng để gợi ý, theo thứ tự. Để trống thì dùng các field có tên như
  *Definition*, rồi *Meaning*, rồi *Example*. Hãy chọn field bằng ngôn ngữ bạn trả lời: ở deck từ
  vựng tiếng Anh là định nghĩa tiếng Anh, không phải nghĩa tiếng Việt. Ở deck phỏng vấn, *Prompt*
  gợi ý bằng câu hỏi của người phỏng vấn.
- **Câu dẫn**: **Field câu dẫn, theo thứ tự**, ở trang của một note type hoặc thẻ (**Note type / thẻ**): các
  field được thử theo thứ tự để tìm một câu chứa đáp án. Để trống thì dùng các field tên
  *Example*, *Example 1*, *Example 2*, *Sentence* hoặc *Context*. Câu đầu tiên chứa đáp án (hoặc
  một dạng của nó, *pounced* với *pounce*) được cắt ngay trước đáp án: model được cho biết những
  chữ bạn nói ngay trước đáp án, không bao giờ là chính đáp án.
  - Vì sao có ích: model đọc lời gợi ý như những gì được nói ngay trước câu trả lời của bạn.
    Tiếng *pounce* của một người học thành *Pounds* ở mọi mức khác, và thành *pounce.* sau *The
    cat was hiding in the bushes, ready to*.
  - Đáp án là câu (câu trả lời phỏng vấn) đi sau câu hỏi của nó, nên lời gợi ý là nguyên câu
    hỏi: để trống thì dùng các field tên *Prompt* hoặc *Question*.
  - Khi không field nào có câu với chữ đứng trước đáp án, câu trả lời đó được nghe ở mức
    **Nhẹ**, và kết quả ghi: *không Field câu dẫn nào có câu chứa đáp án với chữ đứng trước nó,
    nên nó được nghe ở mức Nhẹ.*
- **Từ nghe giống**: **Số từ nghe giống trộn vào** (3): đáp án được đặt giữa bao nhiêu từ nghe giống nó.
  Chúng lấy từ omnia-infer (1.3 trở lên), chỉ có từ tiếng Anh, cho đáp án một từ.

  ![Nghiêng nhận dạng ở Từ nghe giống: hàng Số từ nghe giống trộn vào, thụt vào bên dưới](images/10-hint-sound-alikes.vi.png)
- **Danh sách từ**: cho đáp án là một từ tiếng Anh. Nó hiện các hàng của Kiểm tra âm học, vì bước đó
  chạy ngay sau.
  - Được gì: nó nghe đúng nhiều đáp án nhất. Trên 27 bản ghi từ đơn mà riêng **Kiểm tra âm học** đúng
    20, nó đúng 24.
  - Mất gì: nó để lọt nhiều từ sai hơn khi từ đó nghe gần giống đáp án. Trong 72 từ như vậy nó chấp
    nhận 9, còn **Kiểm tra âm học** 5. Nếu bạn đang luyện phân biệt các từ gần giống (*bend*, *band*),
    hãy ở lại **Kiểm tra âm học**.
  - Im lặng không phải là câu trả lời: khi model chép lại danh sách, hoặc ghi đáp án cho một hơi thở
    hay tiếng ghế, Omnia nghe lại bản ghi không có gợi ý và coi như bạn chưa nói gì. Hãy chọn **Theo
    âm** ở **Cách chấm điểm**: nó chắc hơn ở việc này, và nhanh hơn **Theo từ**, vốn phải nghe mỗi
    câu đúng hai lần.
  - Đáp án nhiều từ, hoặc bằng ngôn ngữ khác, được nghe như **Kiểm tra âm học**, và kết quả ghi rõ.
  - Ở mặt sau, từ để qua thẻ và các mục chính là danh sách.
- **Đầy đủ**: nếu kết quả có gợi ý trống hoặc chắc chắn dưới 15%, câu trả lời được nghe lại không
  có gợi ý và kết quả tốt hơn được giữ.

Mức mà thẻ không dùng được thì được nghe như **Tắt**, và kết quả nói lý do: Nhẹ ở thẻ không có
ngữ cảnh, Từ nghe giống ở đáp án nhiều từ (Danh sách từ khi đó được nghe như Kiểm tra âm học). Mức mà model của bạn không dùng được bị làm mờ kèm lý
do: Nhẹ, Câu dẫn, Từ nghe giống, Danh sách từ và Đầy đủ cần model giọng nói đọc được lời gợi ý, còn
Kiểm tra âm học và Danh sách từ cần một model chấm điểm được ([Những model nào gợi ý và chấm điểm được](#những-model-nào-gợi-ý-và-chấm-điểm-được)).
Như mọi cài đặt của Voice Answer, một note type hoặc một thẻ có thể có mức riêng (**Note type /
thẻ**).

### Những model nào gợi ý và chấm điểm được

Lời gợi ý và việc chấm điểm chỉ chạy với một số model. ⓘ của **Nghiêng nhận dạng** và **Khớp với đáp án**
trong Kiểm tra phát âm dẫn tới đây (**Những model nào? →**).

| Model giọng nói | Đọc lời gợi ý (Nhẹ, Câu dẫn, Từ nghe giống, Danh sách từ, Đầy đủ) | Chấm điểm được (Kiểm tra âm học, Danh sách từ, Khớp với đáp án) |
|---|---|---|
| Whisper trên [omnia-infer](../glossary/README.vi.md#omnia-infer), mọi cỡ (*tiny* tới *large-v3*, và các bản *.en*) | Có | Theo từ (omnia-infer 1.3 trở lên) |
| Distil-Whisper *small.en* trên omnia-infer | Có | Có |
| Distil-Whisper *medium.en* và *large-v3* trên omnia-infer | Không | Có |
| Parakeet và Moonshine trên omnia-infer | Không | Không |
| Bộ nhận dạng âm (wav2vec2) | Không bao giờ được gợi ý: nó nghe âm | Theo âm (omnia-infer 1.4 trở lên) |
| Model trên mây (OpenAI, Groq) | Omnia gửi lời gợi ý, nhưng không biết được model có đọc nó không | Không |

- Danh sách **Model chấm điểm** chỉ có các model của **Cách chấm điểm** đã chọn. Nó có thể khác
  model giọng nói: một model trên mây chép lời, còn Whisper hoặc bộ nhận dạng âm trên omnia-infer
  chấm điểm.
- Để trống (*Theo từ*), **Model chấm điểm** chính là model giọng nói khi đó là một model Whisper
  trên omnia-infer và Omnia đã hiện danh sách model của server đó từ lúc mở Anki (trong
  **Cài đặt: AI** hoặc ở đây): câu trả lời của bạn chỉ được gửi một lần. Model giọng nói trên
  server khác không chấm điểm được: hãy chọn một **Model chấm điểm** trên omnia-infer.
- **Model chấm điểm** ở server khác với model giọng nói sẽ gửi mỗi câu trả lời được kiểm tra hai
  lần. Với đường truyền chậm, bạn phải chờ sau mỗi câu: hãy chọn một model trên cùng server.
- Trên omnia-infer của bạn, thẻ của model trong **🔑 Key** liệt kê những gì nó làm được.

### Model riêng cho từng note type

Một note type, hoặc một thẻ của nó, có thể dùng **Model giọng nói** và **Model chấm điểm** riêng:
model nhỏ, nhanh cho thẻ từ ngắn, model lớn hơn cho câu trả lời dài.

1. Nhấn **Note type / thẻ** cạnh **Hướng dẫn**, chọn note type (hoặc thẻ), rồi **Tùy chỉnh**.
2. **Model giọng nói** và **Model chấm điểm** (trong **Nhận dạng**) ghi *Như mọi note type —
   …*: model mà trang đang dùng. Chọn model khác ở mục nào bạn muốn.

   ![Trang của một note type: Model chấm điểm và Model giọng nói ghi "Như mọi note type — …"](images/11-note-type-models.vi.png)
3. Nó được lưu ngay khi bạn chọn. Câu trả lời của nó giờ được nghe (và chấm) bằng model đó; các note
   type khác giữ model của trang. Cũng model đó nghe các thẻ của nó khi luyện nói trong
   Conversation View và Step-through, **Kiểm tra lại bằng** trong Kiểm tra phát âm bắt đầu bằng
   nó, và **Nghiêng nhận dạng** trên trang của note type làm mờ những mức model đó không dùng được.

Để ở *Như mọi note type* thì note type đi theo model của trang mỗi khi bạn đổi. Danh sách nhà cung
cấp và [endpoint](../glossary/README.vi.md#endpoint) giống nhau cho mọi note type: thêm ở **🔑
Key**.

### Nói một từ để qua thẻ

Ở mặt sau của thẻ, nói **“done”**, hoặc một từ của chính note đó (một từ đồng nghĩa, một từ trái
nghĩa), là thẻ được qua, y như khi bạn nhấn Enter: thẻ được chấm **Good**. Nếu câu trả lời nói ở
mặt trước đã được đo (**Chấm câu trả lời nói**), mức điểm đó thay cho Good, theo [thứ tự
chấm](../glossary/README.vi.md#thứ-tự-chấm-điểm). Bản thân từ dùng để qua thẻ không bao giờ được
chấm.

1. **Bật nó lên.** Trên trang của Voice Answer, trong **Nghe**, hàng **Cách bắt đầu ghi âm** có
   một công tắc ở bên phải: **Ở câu hỏi | Ở đáp án**. Chọn **Ở đáp án**, rồi tab **Lượt 1** bên dưới, và bật **Lượt 1: nói một từ để qua thẻ**. Như mọi cài đặt của Voice Answer, một note type hoặc một thẻ có thể có cài đặt riêng
   (**Note type / thẻ**).
2. **Chọn cách bắt đầu** (**Chế độ ở đáp án**, hàng đầu tiên của tab **Cả hai lượt**):
   - *Tự động (rảnh tay)*, mặc định: nó bắt đầu nghe khi **toàn bộ** audio của mặt sau đã phát
     xong và qua **Bắt đầu nghe sau** (0,25 giây). Nói “done” khi audio còn phát thì không được
     tính.
   - *Thủ công*: nhấn phím ghi âm hoặc nút 🎤 một lần ở mặt sau; sau đó nó nghe y như vậy.
3. **Nói “done”.** Chỉ đúng từ đó được tính (“Done.”, “okay, done” được; “down” hay “dawn” thì
   không), cùng các từ của chính note khi note type của nó liệt kê chúng (*Qua thẻ bằng cách nói
   một từ của note*, bên dưới). Từ khác sẽ hiện *Hãy nói “done” để qua thẻ — đã nghe: “…”*, và nó nghe tiếp ngay.

Cách nó nghe và nói nằm ở tab **Cả hai lượt**: một cài đặt chung cho [hai
lượt](#nói-thêm-một-mục-nữa-lượt-2). Khi Lượt 1 đang tắt, tab đó chỉ có một dòng nhắc.
**Chế độ ở đáp án** đứng đầu, gồm hai tab: **Thủ công | Tự động
(rảnh tay)**. **Bắt đầu nghe sau** nằm dưới *Tự động* và chỉ hiện ở đó. Các hàng tiếp theo dùng
cho cả hai tab: **Kết thúc sau khi ngừng nói**, **Độ to cần để nghe “done” hoặc một mục** và
**Tắt micro nếu bạn vắng mặt quá**. **Đọc thành tiếng cùng các mục** nằm cuối. Những gì mỗi lượt có
riêng thì nằm ở tab của lượt đó, **Lượt 1** hoặc **Lượt 2**: công tắc của nó, **Trả lời các mục bằng**, **Field có mục để
qua thẻ** (trên trang của một note type), số lần thử và **“done” cũng qua thẻ**.

![Ở đáp án, tab Cả hai lượt: hai tab của Chế độ ở đáp án đang ở Tự động (rảnh tay), rồi Bắt đầu nghe sau](images/18-answer-mode.vi.png)

Nó nghe mãi tới khi nghe thấy “done”. Nó chỉ dừng khi thẻ được trả lời (nhấn phím hoặc Auto Flip,
cái nào tới trước), khi bạn rời thẻ, khi bạn tắt nó, hoặc khi bạn không nói gì suốt **Tắt micro
nếu bạn vắng mặt quá** (5 phút); bất cứ điều gì bạn nói đều tính lại thời gian chờ đó từ đầu. Khi
đó nó hiện *Đã tạm dừng nghe: nhấn 🎤 để nghe lại*. Khi **Kiểm tra phát âm** đang mở, nó không
nghe, và nghe lại khi bạn đóng nó. Nhấn phím vẫn hoạt động như thường.

Nó nghe thế nào:

- **Phòng yên tĩnh:** bạn nói “done” → ngừng một chút (**Kết thúc sau khi ngừng nói**, 0,8 giây)
  → được nhận ra → thẻ tiếp theo.
- **Tiếng ồn nền liên tục:** nó nghe từng đoạn 3 giây nối tiếp nhau. Mỗi đoạn được kiểm tra; đoạn
  không có “done” thì đoạn tiếp theo được nghe ngay; đoạn có “done” → thẻ tiếp theo.

#### Qua thẻ bằng cách nói một từ của note

Một note type có thể cho một từ trong note của nó cũng qua thẻ được: nói bất kỳ mục nào của các
field bạn liệt kê (bất kỳ từ đồng nghĩa, từ trái nghĩa nào) là thẻ được qua, nên thẻ nào cũng kết
thúc bằng thêm một từ nói thành tiếng.

1. **Mở note type.** **Note type / thẻ** → thêm note type, **Tùy chỉnh**, rồi **Ở đáp án** bên
   phải **Cách bắt đầu ghi âm**, và tab **Lượt 1**. **Field có mục để qua thẻ** nằm dưới **Lượt 1: nói một từ để qua thẻ**,
   sau các hàng về cách nghe, chỉ có trên trang của một note type hoặc một thẻ.
2. **Thêm các field.** **+ Thêm field**, rồi chọn **Field** của nó (ví dụ *Synonyms*). **Các
   mục** cho biết field được cắt thành các mục thế nào, **Phần đáp án** cho biết phần nào của mỗi
   mục được nói: để cả hai ở **Tự động**, hoặc chọn **Tự viết** để dùng **Regex** hay **Python**
   của bạn. Thẻ gập lại ghi *Synonyms · 3 mục*; thẻ mở ra kết thúc bằng *ví dụ* và các mục nó đọc
   được từ một note của bạn. Thêm bao nhiêu field cũng được (ví dụ thêm *Antonyms*).
3. **Dạng khác cũng được.** **Dạng khác của từ cũng tính** (mặc định bật)<!-- setting: voice_answer.done_word_forms -->
   nhận *disturbed* cho mục *disturb*. Nó chỉ dành cho các mục: đáp án của thẻ vẫn theo **Đưa về từ
   gốc**, nên vẫn chặt được.
4. **Giữ “done” hay không.** **“done” cũng qua thẻ** (mặc định bật)<!-- setting: voice_answer.done_word_too -->
   cho “done” qua thẻ bên cạnh các mục. Tắt nó thì chỉ một mục mới qua thẻ được khi note có mục,
   nên thẻ đó kết thúc bằng một đáp án nói thành tiếng; note có các field trống vẫn nghe “done”.
5. **Đặt số lần thử.** **Số lần thử tối đa** (mặc định 3, *Không giới hạn* khi là 0)<!-- setting: voice_answer.done_tries -->
   đếm các từ không phải mục nào, kể cả khi gõ; im lặng hay tiếng ồn không tính là một lần thử.
   Sau lần cuối, mặt sau đưa ra đáp án, mục đầu tiên của note, rồi qua thẻ: tooltip ghi *Đáp án
   là “…”*, khi bật **Đọc kết quả và mục** một giọng nói *The answer is* và phát âm thanh của mục
   đó trước, còn khi gõ thì mục đó được so với những gì bạn gõ.

   ![Trang của một note type, Ở đáp án, tab Lượt 1: Field có mục để qua thẻ, đã tick Ẩn với 3 giây để tự nhớ, thẻ Synonyms đang mở với 3 mục (ví dụ fearless · courageous · bold) và thẻ Antonyms đang gập, rồi Số lần thử tối đa và “done” cũng qua thẻ](images/17-words.vi.png)
6. **Ẩn chúng trong lúc bạn tự nhớ.** Tick **Ẩn** trên cùng dòng (mặc định
   tắt)<!-- setting: voice_answer.done_hide_items -->: ngay khi mặt sau hỏi một mục (lúc bắt đầu
   nghe hoặc thanh gõ mở ra, sau lời nhận xét, audio của thẻ và *Hãy nói lại*), ô của mỗi field đã
   liệt kê trên thẻ thu lại thành một nút nhỏ *Hiện Synonyms*. Các ô tự mở ra sau số giây đặt cạnh ô
   tick (**3** *giây để tự nhớ*, từ 1 đến 60)<!-- setting: voice_answer.done_hide_seconds --> và để
   mở luôn; bấm vào nút để xem sớm hơn. Một mục đúng, đáp án được đưa ra sau lần thử cuối, hoặc thẻ
   tiếp theo cũng hiện lại chúng.

   Tính năng này dùng được cho mọi note type và bạn không phải sửa gì trong card template: Omnia tự
   đánh dấu các field đã liệt kê, sau khi backup, và tự đánh dấu lại mỗi khi template bị thay. Khi
   **Ẩn** đang tắt, dấu không làm thẻ thay đổi gì. Field xuất hiện ở nhiều chỗ thì chỉ có một nút, các
   chỗ còn lại ẩn và hiện theo. Nếu có dòng *Không ẩn được Synonyms*, field đó do một script hoặc mặt
   trước của thẻ hiện ra, nên nó vẫn hiện.
7. **Ẩn cả những gì làm lộ chúng.** Thẻ có thể lặp lại một từ ở chỗ khác: dòng *≈* của AnkiVocabulary
   hiện lại một từ trong Synonyms. Mở thẻ của field: dưới **Phần đáp án**, mục **Ẩn kèm** liệt kê những gì
   ẩn và hiện cùng field đó (mục này hiện ra khi đã tick **Ẩn**). Bấm **Thêm** rồi chọn phần của thẻ; mỗi
   phần được gọi bằng đúng chữ nó hiện trên thẻ. Mẫu AnkiVocabulary đã chọn sẵn hai dòng của word2mean:
   dòng *≈* với Synonyms, dòng *≠* với Antonyms. Bấm ✕ trên một phần để nó luôn hiện.

Ví dụ: một note *word2mean* cho *brave* có Synonyms là *fearless, courageous, bold* và Antonyms
là *cowardly, timid, fearful*. Ở mặt sau bạn nói *courageous*: thẻ tiếp theo. Bạn nói *happy*:
*Không phải mục nào — đã nghe: “happy”*, và nó nghe tiếp; sau ba từ như vậy, *Đáp án là
“fearless”* và thẻ tiếp theo.

Bạn cũng có thể nói hoặc gõ nhiều từ một lần, khi gõ thì đặt dấu phẩy ở giữa: *bold, fearless,
courageous*. Chỉ cần một từ đúng là qua thẻ, miễn là ít nhất một nửa số từ có trên thẻ. Khi nói,
hãy nói liền mạch: ngừng một nhịp sau một từ đúng thì thẻ có thể qua luôn.

Nói bất kỳ mục nào của bất kỳ field nào đã liệt kê đều qua thẻ. Những gì bạn nói được đối chiếu
với từng mục bằng **Khớp đáp án**; mục gần nhất rồi được đo bằng **Kiểm tra âm học** khi nó bật (cả **Danh sách từ**)
(*ban* chép thành *Bang* qua thẻ khi âm của bạn khớp *ban*; *bang* giữ là *Bang*), và **Khớp đáp
án** quyết định: từ ghép liền hay tách (*well known*, *well-known*) và một lỗi nhỏ vẫn được tính.
Note có các field trống thì không có mục: nó nghe “done”. Sau khi **Khi trả lời sai: nói lại** hết
số lần thử, một mục hoặc *“next”* sẽ qua thẻ.

#### Nói thêm một mục nữa: Lượt 2

Một thẻ có thể hỏi hai thứ, lần lượt từng thứ: nói một từ đồng nghĩa, rồi một từ trái nghĩa, rồi sang
thẻ tiếp theo.

1. **Bật nó lên.** Trên trang của note type, **Ở đáp án**, mở tab **Lượt 2** cạnh **Lượt 1** và bật **Lượt 2: nói thêm một mục** (mặc định
   tắt)<!-- setting: voice_answer.done2_enabled -->. Nó bị mờ cho tới khi bật **Lượt 1: nói một từ để qua thẻ**.
2. **Thêm field.** Ở **Field của lượt 2**, bấm **+ Thêm field** như bạn đã làm ở lượt đầu. Với ví dụ
   trên, chỉ để *Synonyms* ở **Lượt 1** và thêm *Antonyms* ở đây.
3. **Chọn khi nào thì sang lượt 2.** **Sang lượt 2** là *Luôn luôn* (mặc
   định)<!-- setting: voice_answer.done2_when -->: khi lượt đầu hết số lần thử, mặt sau đưa ra đáp án
   rồi sang lượt 2. Chọn *Khi nói đúng một mục* thì lúc đó thẻ qua luôn.
4. **Đặt phần còn lại như ở lượt đầu.** **Ẩn** với số giây của nó, **Số lần thử tối đa**
   (mặc định 3)<!-- setting: voice_answer.done2_tries -->, **Dạng khác của từ cũng tính** (mặc định
   bật)<!-- setting: voice_answer.done2_word_forms --> và **“done” cũng qua thẻ** (mặc định
   bật)<!-- setting: voice_answer.done2_word_too --> là của riêng lượt 2, và **Trả lời các mục
   bằng** (mặc định giống lượt 1)<!-- setting: voice_answer.done2_answer_by --> cũng vậy: gõ một từ đồng nghĩa, rồi nói một từ trái
   nghĩa. **Trả lời trong lúc audio của thẻ đang phát** cũng riêng từng lượt. Cách nghe và nói (Thủ công hay Tự động, độ to, **Đọc thành tiếng cùng các mục**) dùng chung cho
   cả hai, ở tab **Cả hai lượt**.

Ví dụ: với *brave*, bạn nói *courageous*. Thẻ ở lại và một dòng hiện ra: *Lượt 2: thêm một mục, từ
Antonyms*. Bạn nói *cowardly*: thẻ tiếp theo.

Nên biết:

- “done”, hoặc một phím, qua thẻ ngay ở bất kỳ lượt nào.
- Note không có gì trong các field của một lượt thì bỏ qua lượt đó.
- **Ẩn** tính theo từng lượt: mỗi lượt chỉ ẩn các field của lượt đó, khi nó bắt đầu hỏi, và hiện lại sau số
  giây đã đặt hoặc khi xong lượt. Trong ví dụ, *Antonyms* vẫn hiện ở lượt đầu và chỉ ẩn khi lượt 2 hỏi.
- Mục bạn đã nói ở lượt đầu không được tính lại ở lượt 2, trừ khi ở đó chỉ có mỗi mục đó.

#### Nghe hỏi mục và nghe đọc lại mục

Ở thẻ mà note có mục để nói, một giọng đọc cũng có thể lên tiếng, để bạn qua thẻ mà không cần nhìn
màn hình.

1. **Bật nó lên.** Trên trang của note type, ở tab **Cả hai lượt**, bật
   **Đọc thành tiếng cùng các mục**. Hai công tắc hiện ra bên dưới; bật một hoặc cả hai:
   - **Hỏi một mục thành tiếng**: khoảng một giây sau audio của thẻ, một giọng đọc
     hỏi *“Say a synonym, or an antonym, or done, to move on”*, dựa trên tên các field mà note có
     mục, và chỉ nói *or done* khi “done” còn qua thẻ. Rồi nó chờ (**rồi chờ** trên cùng dòng,
     mặc định 0,3 giây)<!-- setting: voice_answer.done_aloud_ask_pause_seconds --> và bắt đầu nghe. Nó chỉ hỏi một lần ở mỗi mặt sau
     của thẻ: sau một từ nó đã nghe thấy, nó nghe lại ngay mà không hỏi. Lần chờ này thay cho
     **Bắt đầu nghe sau**.
   - **Đọc kết quả và mục**: nói một mục thì bạn nghe *Correct*, ngừng một chút, âm thanh của
     chính mục đó, ngừng một chút, rồi thẻ tiếp theo. Nói một từ khác thì bạn nghe
     *Incorrect*, và nó nghe lại. “done” qua thẻ mà không đọc kết quả. Tắt **Đọc lại mục** ngay
     dưới nó (mặc định bật)<!-- setting: voice_answer.done_aloud_item --> để chỉ nghe kết quả, rồi qua thẻ.
2. **Cho các mục âm thanh của chúng.** Âm thanh của một mục là file media **\_omnia_tts_*mục*.mp3**
   trong thư mục media của bộ sưu tập: mục viết thường, dấu cách thành `_`, và bỏ các ký tự mà
   tên file không chứa được; chữ có dấu được giữ, nên *Dũng cảm* là *\_omnia_tts_dũng_cảm.mp3*. Đó
   là một tên chung cho cả Omnia, dù là note type nào: mọi note có từ đó phát cùng một file, và
   file được đồng bộ cùng bộ sưu tập. Dấu \_ ở đầu giữ cho Check Media của Anki không coi nó là
   file thừa. Không có file đó thì thẻ qua mà không có âm thanh, trừ khi
   bật **Tạo âm thanh còn thiếu bằng TTS**: khi đó mục được đọc bằng **Model âm thanh**, theo ngôn
   ngữ của chính mục, lưu dưới tên đó, rồi được phát. Cả hai nằm ở tab **Âm thanh** (mờ đi khi
   **Đọc thành tiếng cùng các mục** đang tắt); khi **Đọc kết quả và mục** đang tắt, **Tạo âm thanh
   còn thiếu bằng TTS** bị làm mờ và cho biết cần bật công tắc nào. Câu hỏi cũng được đọc bằng
   model này.
3. **Cho một note type giọng riêng.** Mở note type (hoặc một thẻ của nó) ở **Note type / thẻ**, chọn
   **Ở đáp án**, rồi tab **Âm thanh**, và mở menu của **Model âm
   thanh** (mặc định *Như mọi note type*)<!-- setting: voice_answer.own_sound_model -->: chọn nhà cung cấp, model, rồi giọng, ví dụ
   *Edge TTS ▸ (default) ▸ English (UK) · Hollie · Female* cho thẻ luyện thi và một giọng Mỹ cho phim.
   *Như mọi note type* đưa về giọng chung. Khi đó mỗi từ được tạo thêm một lần bằng giọng ấy ở lần
   đầu bạn nghe, bên cạnh âm thanh mà các note type khác dùng.

   ![Trang của một note type, Ở đáp án, tab Âm thanh: menu của Model âm thanh đang mở ở Edge TTS và các giọng của nó, trong đó có English (UK) · Hollie · Female](images/20-own-voice.vi.png)

Ví dụ: ở *brave*, giọng đọc hỏi *Say a synonym, or an antonym, or done, to move on*. Bạn nói
*courageous*: *Correct*, *courageous*, thẻ tiếp theo. Bạn nói *happy*: *Incorrect*, và bạn có
thể nói ngay một từ khác.

#### Gõ các mục thay vì nói

Ở nơi không tiện nói, như văn phòng, hãy gõ các mục. Ở tab **Lượt 1**, đặt **Trả lời các
mục bằng** (mặc định là *Giọng*)<!-- setting: voice_answer.done_answer_by --> thành **Bàn phím**. **Lượt 2** có lựa
chọn riêng: khi bạn chưa chọn, nó giống lượt 1. Mỗi note type hoặc thẻ có thể
chọn riêng: gõ từ của bộ này, nói từ của bộ kia. Để đổi ngay
cho lượt đang hỏi, bấm nút ⌨ / 🎙 ngay sau nút 🎤 ở thanh dưới cùng của Anki, hoặc nhấn
phím tắt của nó (mặc định là **Ctrl+Shift+V**)<!-- setting: voice_answer.answer_by_shortcut -->: lựa chọn được đổi ngay ở nơi lưu cài
đặt của thẻ đó.
Nút chỉ hiện ở mặt sau của thẻ có nói một từ để qua thẻ; phím tắt dùng được cả ở mặt câu hỏi, để
bạn đổi lượt 1 trước khi lật thẻ.

Ví dụ: lượt 1 gõ, lượt 2 nói. Bạn gõ *courageous* rồi nhấn Enter; thanh gõ biến mất, micro mở, và bạn nói
*cowardly*.

**Tự động: từ mới thì gõ, từ cũ thì nói.** Đặt **Trả lời các mục bằng** thành **Tự động**, và **Gõ tới lần ôn thứ** hiện ra ngay
dưới (mặc định 1)<!-- setting: voice_answer.done_typed_reviews -->. Lượt 2 có số riêng (mặc định
1)<!-- setting: voice_answer.done2_typed_reviews -->.

| Số | Bạn gõ | Bạn nói |
|---|---|---|
| 0 | khi thẻ còn đang học | từ lần ôn đầu tiên |
| 1 | khi thẻ còn đang học, và ở lần ôn đầu tiên | từ lần ôn thứ hai |
| 3 | tới hết lần ôn thứ ba | từ lần ôn thứ tư |

Học lại một thẻ đã quên không tính thêm lần ôn. Mỗi note type hoặc thẻ có thể đặt số riêng. Nút ⌨ / 🎙 và phím tắt của nó
vẫn đổi được, nhưng chỉ cho thẻ đang hiện và lần ôn này; thẻ sau lại theo Tự động.

Khi chọn Bàn phím, micro không bao giờ mở cho lượt đó. Lúc lẽ ra nó bắt đầu nghe (sau audio của thẻ),
một thanh gõ hiện dưới thẻ,
sẵn sàng để gõ. Nhấn Enter: những gì bạn gõ phải đúng hết chính tả (*fre* không phải *free*; chữ hoa hay thường
không quan trọng, còn **Khớp đáp án** và dạng khác của từ chỉ dành cho giọng nói), và hiện dưới
thanh, so từng chữ với mục gần nhất, như Anki hiện một câu trả lời đã gõ (xanh là đúng, đỏ là sai,
xám là thiếu). Gõ nhiều từ cách nhau bằng dấu phẩy thì mỗi từ có màu riêng: xanh khi nó có trên thẻ, đỏ khi không, và
một từ xanh, chọn ngẫu nhiên, được đọc lại. Mục đúng (hoặc “done”) qua thẻ như trước; mục sai nói *Incorrect* khi kết quả được
đọc thành tiếng, và thanh được xóa trống để thử lại. Khi bạn gõ, Space, Enter và các phím số ở
lại trong thanh; **Esc** trả chúng lại cho Anki, và bấm vào thanh để nhận lại. **Nói lại khi trả
lời sai** vẫn nghe như cũ.

### Nghe kết quả khi đáp án hiện

Đeo tai nghe, bạn có thể ôn mà không cần nhìn: khi mặt sau của thẻ hiện ra, một giọng đọc cho biết
câu trả lời nói của bạn đúng hay sai, rồi audio đáp án của thẻ mới phát.

1. **Bật nó lên.** Trên trang của Voice Answer, trong **Nghe**, chọn **Ở đáp án** bên phải **Cách
   bắt đầu ghi âm**, rồi ở tab **Câu trả lời của bạn** bật **Đọc kết quả khi hiện đáp án**. Như mọi cài đặt của Voice Answer, một note type hoặc một thẻ có thể có cài đặt
   riêng (**Note type / thẻ**).
2. **Đặt khoảng nghỉ.** **Khoảng nghỉ trước audio đáp án** (mặc định 1,0 giây, từ 0,3 tới 3
   giây)<!-- setting: voice_answer.verdict_pause_seconds --> là khoảng lặng giữa câu đọc kết quả và audio của thẻ.
3. **Chọn đọc những gì.** Mặc định tắt, **Đọc cả khi trả lời đúng** giữ yên lặng khi bạn trả lời
   đúng: chỉ câu sai hoặc thiếu được đọc. Bật lên để nghe cả khi đúng.

   ![Ở đáp án, tab Câu trả lời của bạn: Đọc kết quả khi hiện đáp án đang bật, bên dưới là Khoảng nghỉ trước audio đáp án và Đọc cả khi trả lời đúng](images/12-verdict.vi.png)

Bạn sẽ nghe:

- **Sai:** *Incorrect*, *Wrong*, *Not quite*, *That's not it*, *Nope* hoặc *Missed it*.
- **Đúng** (khi bật **Đọc cả khi trả lời đúng**): *Correct*, *Right*, *That's right*, *Exactly*,
  *Yes* hoặc *Well done*.
- **Không nghe thấy gì:** *No answer* hoặc *I didn't hear an answer*.

Câu đọc đổi ngẫu nhiên mỗi lần và không lặp lại hai lần liền. Câu trả lời đúng khi được nói đúng
từng từ, hoặc khi Khớp đáp án hay các cụm từ khóa đúng (xem [Câu trả lời nói được chấm đúng hay sai
và chấm điểm thế nào](#câu-trả-lời-nói-được-chấm-đúng-hay-sai-và-chấm-điểm-thế-nào)); khi tắt **Đưa về từ gốc**, *pounced* cho *pounce* là chưa
đúng. Thẻ không trả lời bằng giọng nói thì không đọc gì. Nó vẫn phát cả ở deck không tự phát audio, trên mọi note type, và không bao giờ sửa card
template của bạn. Template tự phát audio của nó (một trình phát audio trong thẻ, như của
AnkiVocabulary) cũng chờ câu đọc kết quả và khoảng nghỉ, tối đa vài giây.

### Note type không có cụm từ khóa

Chọn **Không** ở **Field cụm từ khóa** của một note type (**Note type / thẻ**): trang của nó ẩn
những gì chỉ dùng cho cụm từ khóa (**Cụm từ khóa ›** và phần ân hạn cho mỗi cụm từ khóa thêm).
Trên trang chung, các dòng đó ghi *Chỉ cho note type có cụm từ khóa*.

![Trang của một note type: Field cụm từ khóa là Không, và Chấm điểm không còn nhóm Cụm từ khóa](images/15-key-phrases-none.vi.png)

### Qua thẻ bằng giọng nói

Sau một câu trả lời nói, mặt sau của thẻ có thể tự qua mà không cần nhấn phím. Voice Answer đánh
giá câu trả lời đầu tiên của bạn như câu đọc kết quả (đúng, sai, hoặc không nghe thấy gì), rồi
làm theo công tắc của nó:

1. **Bật chúng lên.** Trên trang của Voice Answer, trong **Nghe**, ở **Cách bắt đầu ghi âm** →
   **Ở đáp án**, tab **Câu trả lời của bạn**, dưới các hàng đọc kết quả:
   - **Khi trả lời đúng: qua thẻ**: câu trả lời đầu tiên đúng thì qua thẻ ngay, khi câu đọc kết
     quả và audio của thẻ đã phát xong. Khi tắt, thẻ ở lại: **Lượt 1** (hoặc một
     phím) sẽ qua thẻ.
   - **Khi trả lời sai: nói lại**: sau câu trả lời sai, nó nghe lại đáp án (nếu bạn không nói gì
     thì không có gì để nói lại: nó sang bước sau). Nút 🎤 ghi *Hãy nói lại…*; di chuột lên nó để
     xem đang ở lần thử nào, *Lần thử 2/3*. Nói sai thì nghe *Not quite* và nó nghe tiếp. **Số lần thử tối đa** (mặc định 3)<!-- setting: voice_answer.say_again_tries -->
     dừng nó sau ngần ấy lần thử; khi tắt thì không giới hạn. Nói đúng thì nghe *Correct* và
     bước nói lại đã xong: đã nói đúng thì không bao giờ bị hỏi lại.
     **Ở lại thẻ sau khi nói lại đúng** (mặc định tắt)<!-- setting: voice_answer.say_again_practise -->
     quyết định điều tiếp theo: tắt thì sang thẻ sau; bật thì thẻ ở lại và **Nói một từ để qua
     thẻ** bắt đầu nghe (khi mục đó tắt, thẻ chờ một phím). Quy tắc đầu (đúng: qua thẻ) không ảnh hưởng ở đây. Khi tắt, câu trả lời sai giữ
     thẻ lại: **Lượt 1** (hoặc một phím) sẽ qua thẻ.

   Như mọi cài đặt của Voice Answer, một note type hoặc một thẻ có thể có cài đặt riêng (**Note
   type / thẻ**).

   ![Ở đáp án, tab Câu trả lời của bạn: Khi trả lời đúng: qua thẻ và Khi trả lời sai: nói lại đang bật, Số lần thử tối đa 3](images/14-move-on.vi.png)
2. **Trả lời thẻ thành tiếng**, như mọi khi. Mặt sau hiện, câu đọc kết quả được đọc (khi bật
   **Đọc kết quả khi hiện đáp án**), audio của thẻ phát.
3. **Đúng:** thẻ tiếp theo đến (khi tắt **Khi trả lời đúng: qua thẻ**, thẻ ở lại cho tới khi bạn
   qua thẻ bằng giọng nói hoặc một phím). **Sai:** nói lại đáp án cho tới khi nghe *Correct*,
   rồi thẻ tiếp theo đến. Khi bật **Ở lại thẻ sau khi nói lại đúng**, hoặc khi hết số lần thử,
   nút 🎤 đổi thành *Hãy nói một mục…* (hoặc *Hãy nói “done”…*), và bạn nói một từ của note, hoặc
   *“done”*, để sang thẻ tiếp theo.

Ví dụ, khi bật **Ở lại thẻ sau khi nói lại đúng**: thẻ hỏi *pounce*. Bạn nói *pounds*: mặt sau hiện, *Not quite*, audio của thẻ. Bạn nói
*pounce*: *Correct*. Nút 🎤 mời nói một mục; bạn nói *leap*: thẻ tiếp theo.

- **Mức điểm là của câu trả lời đầu tiên:** qua thẻ như nhấn Enter; nói lại chỉ là luyện tập.
- **Xong bước này mới tới bước sau:** khi bật **Lượt 1: nói một từ để qua thẻ**, “done” (hoặc một mục) được
  nghe sau câu đúng khi tắt **Khi trả lời đúng: qua thẻ**, sau khi không trả lời, và sau câu sai
  khi **Khi trả lời sai: nói lại** đã xong (nghe ngay nếu nó tắt), không bao giờ trong lúc nói lại.
  Khi hết số lần thử, từ cần nói là *“next”* thay cho *“done”* (một mục vẫn được
  tính): bạn chưa nói đúng,
  nên chỉ bỏ qua sang thẻ sau. Nếu không, thẻ chờ bạn nhấn phím hoặc Auto Flip.
- **Giữa các lần thử** chỉ đọc câu ngắn, audio của thẻ không phát lại; không nói gì thì không tính.
- **Auto Flip** không tạm dừng: bên nào qua thẻ trước thì thắng, kể cả khi bạn đang nói lại đáp án.
  Nếu nó qua thẻ quá sớm, hãy tăng thời gian chờ mặt sau của nó, hoặc dùng *Bán tự động: chỉ tự lật*
  để mặt đáp án chỉ do giọng nói quyết định.

**Nói lại khi audio đang phát.** Trên dòng **Khi trả lời sai: nói lại**, khi công tắc đang bật,
có một ô tick ngay bên trái công tắc: **khi audio đang phát** (mặc định bật)<!-- setting: voice_answer.say_again_overlap -->.
Khi tick, thứ tự là: đọc xong *Correct* hoặc *Not quite*, rồi audio của thẻ mới phát, và nó nghe
trong lúc audio đó phát. Audio không bao giờ bị dừng, và không đọc gì đè lên nó. Nói sai thì nút 🎤
hiện ✗ cùng điều đã nghe và được tính là một lần thử; nói đúng thì hiện ✓. Bước tiếp theo (thẻ tiếp
theo, hoặc **Lượt 1: nói một từ để qua thẻ**) chờ audio phát xong, và *Correct* hay *Not quite* bị bỏ qua
trong lúc đó không được đọc lại sau. **Lượt 1: nói một từ để qua thẻ** cũng chờ, trừ khi [lượt đó được trả lời trong lúc audio phát](#trả-lời-một-lượt-trong-lúc-audio-của-thẻ-đang-phát). Ô này bị làm mờ, kèm lý do dưới dòng, khi
âm thanh phát ra loa: khi đó nó nghe sau khi audio phát xong, như trước.

### Nói ngay khi hiện ✓ hoặc ✗

Sau mỗi lần thử ở mặt sau, micro mở cùng lúc với ✓ hoặc ✗, trong khi Omnia còn đang báo kết quả hoặc
đọc lại từ đó. Nếu bạn đã biết từ tiếp theo, cứ nói: Omnia ngừng đọc và nghe bạn.

Ví dụ, lượt 1 hỏi *disturb* và lượt 2 hỏi *calm*: bạn nói *disturb*, ✓ hiện ra, và trong lúc *disturb*
được đọc lại, bạn đã nói *calm*. ✓, *calm* được đọc lại, rồi sang thẻ tiếp theo.

Ba cài đặt nằm ở tab **Nâng cao** của **Ở đáp án**, và một note type hoặc một thẻ có thể có cài đặt
riêng (**Note type / thẻ**):

- **Cách báo đúng và sai**: **Giọng** (mặc định)<!-- setting: voice_answer.retry_told_by --> đọc
  *Correct* hoặc *Not quite*; **Tiếng báo ngắn** phát một tiếng cao khi đúng và một tiếng thấp khi sai,
  mỗi tiếng một phần ba giây. Với các mục, bạn nghe thấy nó khi bật **Đọc kết quả và mục**.
- **Nói ngay khi hiện ✓ hoặc ✗** (mặc định bật)<!-- setting: voice_answer.speak_at_once -->: khi tắt,
  nó chỉ nghe sau khi Omnia đọc xong.
- **Chờ trước khi qua thẻ** (mặc định 0 giây)<!-- setting: voice_answer.done_next_after_seconds -->: thẻ ở lại bao lâu
  trước khi Voice Answer sang thẻ kế, dù vì lý do gì: trả lời đúng, nói đúng một từ, “done”, hay hết số lần thử. Để 0,5 giây thì bạn có nửa giây nhìn lại thẻ.

![Ở đáp án, tab Nâng cao: Cách báo đúng và sai đang ở Giọng, Nói ngay khi hiện ✓ hoặc ✗ đang bật, và Chờ trước khi qua thẻ](images/19-advanced.vi.png)

Nên biết:

- Cả ba chỉ dành cho việc nói lại đáp án và nói một từ để qua thẻ. Câu trả lời cho câu hỏi, và kết
  quả được đọc khi hiện đáp án, không đổi.
- Nói ngay khi hiện ✓ hoặc ✗ cần có tai nghe. Khi dùng loa, cài đặt này bị làm mờ, và nó nghe sau khi Omnia đọc xong.
- Khi audio của chính thẻ đang phát (cả khi nhấn **R**), việc nói một từ để qua thẻ chờ audio phát xong,
  trừ khi lượt đó được trả lời trong lúc audio phát (mục tiếp theo).
- Tiếng thở hay tiếng ồn không làm dừng phần đang đọc và không tính là một lần thử. Nhấn 🎤 thì dừng.
- Sau từ cuối cùng, micro không mở: từ đó được đọc lại, rồi sang thẻ tiếp theo.

### Trả lời một lượt trong lúc audio của thẻ đang phát

Bạn không cần chờ hết một câu ví dụ dài rồi mới nói, hoặc gõ, một từ đồng nghĩa.

1. Mở note type (**Note type / thẻ**), **Ở mặt sau**, rồi tab **Lượt 1**.
2. Bật **Trả lời trong lúc audio của thẻ đang phát** (mặc định tắt)<!-- setting: voice_answer.done_over_audio -->, ngay dưới
   **Trả lời các mục bằng**.
3. Làm tương tự ở **Lượt 2** (mặc định tắt)<!-- setting: voice_answer.done2_over_audio --> nếu bạn cũng muốn ở đó.

Ví dụ, khi bật cả hai: mặt sau của *disturb* hiện ra và câu ví dụ bắt đầu phát. Bạn gõ *bother*: ✓. Thanh gõ của lượt 2
hiện ngay, bạn gõ *calm*: ✓. Câu ví dụ phát tới hết, rồi mới sang thẻ tiếp theo.

Nên biết:

- Audio của thẻ không bao giờ bị dừng, và thẻ chỉ qua khi nó phát xong. Muốn qua sớm thì nhấn Enter hoặc Space.
- Omnia không nói gì đè lên nó. *Say a synonym…*, *Correct* và từ được đọc lại trôi qua trong im lặng, đúng thời gian
  thường lệ; ✓ hoặc ✗ vẫn hiện. Audio phát xong thì Omnia lại nói bình thường.
- **Nói** thì cần tai nghe để micro không thu tiếng thẻ; dùng loa ngoài thì lượt đó chờ audio phát xong, và một
  dòng dưới cài đặt cho biết lý do. **Gõ** thì dùng loa ngoài cũng được.

## Câu trả lời nói được chấm đúng hay sai và chấm điểm thế nào

Cách một câu trả lời nói thành *Correct* hay *Not quite*, và một điểm số. Các cài đặt in đậm thay
đổi nó.

Những gì được nghe đến từ model giọng nói, nghiêng về đáp án tới mức **Nghiêng nhận dạng** cho
phép; ở mức **Kiểm tra âm học** và **Danh sách từ**, **Model chấm điểm** có thể đặt đáp án vào chỗ đó (**Chấp nhận khi
đáp án có khả năng ít nhất**). **Đưa về từ gốc** cho phép câu trả lời đúng từng từ dùng dạng
khác của từ (*pounced* thay cho *pounce*). **Khớp đáp án ›** tìm một đáp án ngắn (**Cách so đáp án ngắn**,
**Khớp từ (chữ viết + âm)**, **So âm theo**, **Phần câu cần nói**, **Lần thử tối đa cho mỗi từ**, **Số từ thừa
trên mỗi từ của đáp án**). **Cụm từ khóa ›** kiểm tra từng cụm từ khóa (**Phần cụm từ khóa cần
nói**, **Kiểm tra cả nghĩa**). Khi bật **Chấm câu trả lời nói**, **Các dải điểm cho câu trả lời
nói** đổi điểm số thành một mức. Toàn bộ logic:

```text
heard = what the speech model writes down          # chữ model giọng nói chép: Nghiêng nhận dạng
if Bias recognition is Acoustic check or Word list, and the answer is likely enough:
    heard = the answer                             # Chấp nhận khi đáp án có khả năng ít nhất
if heard is empty:
    verdict = No answer, grade = Again, stop       # không nghe được gì

if heard is the answer word for word:              # bỏ qua từ đệm, hoa thường, dấu câu;
    verdict = Correct, correctness = 100%          # cả dạng từ khi bật Đưa về từ gốc;
    go to GRADE                                    # "nail brush" = "nailbrush"

if the answer is one line of at most 15 words:     # Khớp đáp án
    look for the answer in heard
    if more tries than allowed, or too many extra words:
        verdict = Not quite (a guess), correctness = 0, go to GRADE   # đoán
    found = enough of its words heard, in order, each at Word match or above
    right = found and the words found ARE the answer   # đúng là chính đáp án
    score = its pairs added up ÷ its words if found, else 0

parts = the key phrases, or the whole answer when it is long and has none
if there are parts:                                # kiểm tra cụm từ khóa
    for each part:
        line its words up with heard, in order; a pair counts at Word match or above
        part score = its pairs added up ÷ its words
        if Also check meaning hears it in other words: part score = 100%
        else if part score < Share: part score = 0, the part is missed   # bị sót
    right = no part missed, score = the average of the part scores

verdict     = Correct if ANY check is right, else Not quite   # một cách đúng là đủ
correctness = the HIGHER score of the checks                 # điểm CAO HƠN
# độ giống nghĩa của cả câu trả lời (Kiểm tra cả nghĩa) chỉ được hiện, không được chấm

GRADE (only with Grade spoken answers):            # chỉ khi bật Chấm câu trả lời nói
    score = correctness × speed × (1 − hesitation) × (1 − self-correction)
    grade = Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy    # các dải điểm

ITEMS ON THE BACK (Fields whose items move on), nothing graded:   # các mục ở mặt sau
    item = the item heard fits best, by Answer match
    if Acoustic check or Word list, and the take was said, not typed: check heard against that item alone
    judge heard against that item as above; Correct: move on      # Correct thì qua thẻ
```

*Share* là **Phần cụm từ khóa cần nói** (60%) với một cụm từ khóa, **Phần câu cần nói** (90%) với
cả đáp án. Đáp án không cách nào chấm được (một ngôn ngữ viết không có dấu cách) thì chỉ được
hiện, không bao giờ được chấm. Các thành phần của điểm nằm ở [Điểm câu trả lời nói được tính thế
nào](#điểm-câu-trả-lời-nói-được-tính-thế-nào).

### Mỗi kết quả dùng vào đâu

- Kết quả đúng/sai, *Correct* hay *Not quite*: câu đọc, **Khi trả lời sai: nói lại**, việc chấp
  nhận sớm khi bạn ngừng, và các mục của **Field có mục để qua thẻ**.
- Điểm số: Hard, Good hay Easy.
- Độ giống nghĩa của cả câu trả lời (**Kiểm tra cả nghĩa**): chỉ hiện trên khung; nó không
  quyết định kết quả đúng/sai lẫn điểm số.

### Ví dụ cụ thể

Cài đặt mặc định. Điểm chấm được ghi ở những chỗ cần: nói trong thời gian ân hạn (2 s, + 0,5 s cho
mỗi cụm từ khóa sau cụm đầu tiên) thì tốc độ là 1,00; sau đó nó giảm dần về 0,75 ở 6 s.

| | Thẻ | Được nghe | Điều quyết định | Kết quả, độ đúng | Điểm chấm |
|---|---|---|---|---|---|
| a | *pounce* | *um, Pounce.* | đúng từng từ (bỏ qua *um*): lối tắt | Correct, 100% | ở 1 s: 100% → Easy. *um… pounce* ở 4 s: 100% × 0,875 × (1 − 0,05) = 83% → Good |
| b | *she recommended a quiet restaurant* | *she recomended a quiet restaurant* | Khớp đáp án tìm thấy nó (*recomended* 0,95): (1 + 0,95 + 1 + 1 + 1) ÷ 5 = 99%, nhưng các từ tìm được không đúng là chính đáp án | Not quite, 99% | |
| c | *pounce* | *pounced* | bật **Đưa về từ gốc**: cùng gốc, lối tắt. Tắt: dạng khác của từ được 0, Khớp đáp án không tìm thấy | bật: Correct, 100%; tắt: Not quite, 0% | |
| d | *pounce* | *pounds* | Khớp đáp án không tìm thấy | Not quite, 0% | Again |
| e | *allege* | *Alleged.*, ở mức **Kiểm tra âm học** | Model chấm điểm thấy *allege* có khả năng ít nhất 85% so với *Alleged*: được nghe thành *allege*, lối tắt (ghi *→ by sounds*). Không có bước kiểm tra này, *Alleged* chỉ đúng khi bật Đưa về từ gốc | Correct, 100% | |
| f | *we moved the meeting to friday because two of the team were travelling and needed more time* (17 từ, không có cụm từ khóa) | cả câu trừ *more* | cả đáp án là một phần: 16 ÷ 17 = 94%, ít nhất 90% | Correct, 94% | ở 3 s: tốc độ 0,94, 94% × 0,94 = 88% → Good |
| | cùng thẻ đó | *we moved the meeting to friday* | 6 ÷ 17 = 35%, dưới 90%: 0, bị sót | Not quite, 0% | Again |
| g | một đáp án dài với các cụm từ khóa *postpone the picnic*, *heavy rain*, *next saturday* | *we postponed the picnic since they said heavy rain, so it is next saturday now* | hơn 15 từ, nên không có Khớp đáp án. Cụm từ khóa: 97% (*postponed* 0,90), 100%, 100%; không cụm nào bị sót | Correct, 99% | ba cụm từ khóa, ân hạn 3 s; ở 4 s: tốc độ 0,92, 99% × 0,92 = 91% → Good |
| h | *a quiet table by the window*, cụm từ khóa *quiet table*, *window seat* | *um, a quiet table by the window, please* | *please* là từ thừa, nên không đúng từng từ. Khớp đáp án tìm thấy chính đáp án: đúng, 100%. Cụm từ khóa: 100%, *window seat* 50% → 0, bị sót: không đúng, 50%. MỘT cách đúng là đủ; lấy điểm CAO HƠN | Correct, 100% | |
| i | *book a table for two at seven*, cụm từ khóa *book a table*, *for two*, *at seven* | *book a table at seven* | Khớp đáp án: 5 trên 7 từ, dưới 90%: không tìm thấy, 0. Cụm từ khóa: 100%, *for two* bị sót (0), 100%: 67% | Not quite, 67% | ở 1,5 s: 67% → Hard |
| j | một đáp án dài với các cụm từ khóa *skilled staff*, *teach them* | *we hire staff who are skilled and teach them* | theo thứ tự, chỉ một từ của *skilled staff* xếp được: 50%, dưới 60%: 0, bị sót. *teach them* 100%: 50% | Not quite, 50% | |
| k | *pounce* | *bounce, pounds, ounce, pounce* | bốn lần thử, nhiều hơn **Lần thử tối đa cho mỗi từ** (3): đoán | Not quite, 0% | Again |
| l | bất kỳ | không gì cả | không nghe được gì | Không có câu trả lời | Again |

Các mục: field có tên trong **Field có mục để qua thẻ** chứa *ban, prohibit, forbid*.

| Được nghe | Mục gần nhất | Điều quyết định | Kết quả |
|---|---|---|---|
| *forbid* | *forbid* | đúng từng từ | Correct: thẻ qua |
| *permit* | *prohibit* | không đúng từng từ, không tìm thấy | Not quite: không phải mục |
| *Bang* (bạn nói *ban*) | *ban* | ở mức **Kiểm tra âm học**, âm của bạn khớp với *ban*: được nghe thành *ban*, đúng từng từ | Correct: thẻ qua |
| *Bang* (bạn nói *bang*) | *ban* | bước kiểm tra giữ *Bang*: không tìm thấy | Not quite: không phải mục |
| gõ *forbidd* | *forbid* | gõ, nên không có Kiểm tra âm học. Khớp đáp án tìm thấy nó (93%), nhưng nó không đúng là chính mục | Not quite: không phải mục |
| gõ *forbid* | *forbid* | đúng từng từ | Correct: thẻ qua |

## Lưu ý

- **Nó ngừng nghe khi bạn hỏi Trợ lý:** mở [bảng 💬](../assistant/README.vi.md) thì micro dừng và không có gì qua
  thẻ bằng giọng nói. Đóng bảng để tiếp tục.

- **Nghe trong lúc có tiếng phát ra cần tai nghe:** với loa, micro sẽ nghe thấy thẻ và Omnia, nên nó chỉ chạy
  khi âm thanh phát ra tai nghe (có dây hoặc Bluetooth) và micro không phải chính tai nghe
  Bluetooth đó, hoặc **Tai nghe Bluetooth** là *Giữ micro mở*. Nếu không, ô dưới **Khi trả lời
  sai: nói lại**, **Nghe trong lúc audio của thẻ đang phát** và **Nói ngay khi hiện ✓ hoặc ✗** bị
  làm mờ và cho biết lý do, và nó nghe sau khi âm thanh đó phát xong.

- **Tai nghe Bluetooth chuyển sang chế độ gọi khi micro của nó mở:** âm thanh tụt xuống chất
  lượng điện thoại trong suốt lúc Voice Answer nghe hoặc ghi âm. Hãy chọn micro có sẵn của máy ở
  **Micro** để tai nghe chỉ dùng để nghe, hoặc, khi bạn cần micro của tai nghe, giữ **Tai nghe
  Bluetooth** ở *Chờ chuyển xong* (mặc định) để âm thanh phát sau mỗi câu trả lời không bị mất.
- **Tai nghe Bluetooth kết nối với hai thiết bị** (multipoint, điện thoại và máy tính này) hoặc
  bật Speak-to-Chat có thể không gửi âm thanh nào: khi đó Voice Answer báo như vậy và đề nghị
  micro có sẵn của máy. **Kiểm tra mức âm…** dưới **Micro** cho bạn biết trước khi ôn.
- **Ngồi xa micro,** với **Cách xử lý tiếng ồn** là *Chống ồn*, hãy đặt **Độ khắt khe với giọng nói**
  thành *Vừa* hoặc *Thấp*: *Cao* có thể coi giọng nhỏ, ở xa, lẫn tiếng quạt là tiếng ồn. Các chấm
  sau **Đang nghe…** cho thấy nó có nghe thấy bạn không.
- **Một tiếng ồn đều đều có thể giữ cho việc nghe mãi mở:** với *Tiêu chuẩn*, quạt hay tiếng rè to
  ngang giọng bạn nghe như bạn vẫn đang nói, nên câu trả lời chỉ kết thúc ở **Câu trả lời dài
  nhất được ghi**. Hãy đặt **Cách xử lý tiếng ồn** thành *Chống ồn* hoặc *AI*.
- **Micro chọn trên máy khác** không được mang sang: **Micro** được đặt trên từng máy, và micro
  chưa được cắm sẽ được thay bằng micro mặc định của hệ thống.
- **Auto Flip:** ở chế độ *Thủ công*, đồng hồ của nó vẫn chạy khi bạn ghi âm. Tạm dừng bằng
  `Ctrl+J`, hoặc dùng *Tự động (rảnh tay)*, chế độ này giữ Auto Flip lại tới khi bạn trả lời xong.
- **Thẻ hỏi theo từng bước** (thẻ bài học, [Idea by Idea](../idea-by-idea/README.vi.md)) được trả lời từng
  bước, mỗi bước được nghe, nói lại và đi tiếp theo chính các cài đặt này. Ở đó Auto Flip không bị giữ lại.
- **Thẻ gõ** được đo hai lần: bởi Answer Grading (ô gõ) và bởi Voice Answer (cụm từ khóa). Chỉ bộ
  chấm đứng thấp hơn trong [thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm) được tính.
- **Overdue Guard** giữ điểm theo [độ bao phủ](terms.vi.md#độ-bao-phủ) trên thẻ quá hạn khi **Câu trả lời nói giữ điểm** được tick trong
  các [câu trả lời đáng tin](../glossary/README.vi.md#câu-trả-lời-đáng-tin) của nó. [Thứ tự chấm điểm](../glossary/README.vi.md#thứ-tự-chấm-điểm): xem [Grading Status](../grading-status/README.md).
- **Không có cụm từ khóa** thì thẻ được chấm theo mức bạn nói khớp đáp án; đáp án dài (hơn 15 từ)
  được coi là một cụm. Câu trả lời tiếng Nhật, tiếng Trung hay tiếng Thái không có điểm.
- **Bản ghi âm được gửi tới nhà cung cấp nhận dạng giọng nói bạn chọn:** dịch vụ trên mạng, hoặc
  [endpoint](../glossary/README.vi.md#endpoint) của riêng bạn (trên máy này, [omnia-infer](../glossary/README.vi.md#omnia-infer) giữ nó ở đây).
- **Kiểm tra nghĩa cần một model nhúng câu (sentence embedding):** bật **Kiểm tra cả nghĩa**, rồi chọn
  model ở **Model nhúng câu (sentence embedding)** ngay bên dưới ([mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia) cho tới khi bạn chọn). Danh
  sách gồm các model đã cài trên [endpoint](../glossary/README.vi.md#endpoint) của bạn: hãy cài một model trên thẻ của endpoint trong **🔑 Key** trước.
- **Endpoint và key thuộc từng máy.** Thêm chúng trên mỗi máy bạn ôn bài.
- **Model riêng cho từng note type có thể khiến omnia-infer đổi model:** khi hai note type bạn ôn
  trong cùng một buổi dùng hai model khác nhau trên cùng một omnia-infer, nó có thể gỡ model này
  để nạp model kia, vài giây mỗi lần đổi. Hãy dùng một model ở nơi cần nhanh.
- **Cửa sổ hẹp** hoặc **Hide bottom bar during review** của Anki làm ẩn nút 🎤: phím tắt vẫn dùng
  được. Nút 🗣 chỉ nằm trên thanh khi nút 🎤 cũng ở đó.
- **Nhận dạng một từ nói riêng lẻ:** hãy dùng micro có sẵn của máy tính thay vì micro của tai
  nghe Bluetooth. Micro tai nghe gửi âm thanh chất lượng thấp, làm nhòe các âm như *s* và *f*, nên
  "surf" có thể thành một từ khác. Rồi chọn một [Nghiêng nhận dạng](#nghiêng-nhận-dạng): model càng được cho biết
  nhiều thì càng nghiêng về đáp án, kể cả khi bạn nói sai. Kiểm tra phát âm có **Gợi ý đáp án**
  riêng, trong cửa sổ của nó.
- **Chữ hoa và dấu câu cuối từ giọng nói:** khi bật **Bỏ qua chữ hoa và dấu câu cuối từ giọng
  nói** (bật sẵn, trong mục **Nhận dạng**), những gì bạn nói được điền vào ô gõ theo đúng chữ hoa
  của thẻ và không có dấu chấm, ! hay ? mà model nhận dạng thêm vào, nên "Knitting needle." không
  bị tính sai so với "knitting needle". Câu trả lời bạn tự gõ không bao giờ bị đổi.
- **Sau khi chép lời:** trong **Sau khi trả lời**, **Hiện đáp án sau khi chép lời** (bật sẵn) lật
  thẻ
  khi lời bạn đã được chép xong. **Khi vẫn không nghe thấy gì**, chỉ hiện khi mục đó bật, quyết
  định chế độ Tự động làm gì khi bạn không nói gì, sau khi các lần nghe lại đã hết: **Vẫn hiện
  đáp án** (mặc định), hoặc **Ở lại câu hỏi** tới khi bạn nhấn để trả lời lại. Trả lời sai thì
  đáp án vẫn hiện và vẫn được chấm. Tùy chỉnh chúng cho một note type hoặc thẻ bằng **Note type /
  thẻ**.
- **Cài đặt hiện theo công tắc của nó:** một cài đặt chỉ có tác dụng khi mục khác bật (các cài đặt
  Tự động dưới **Cách bắt đầu ghi âm**) sẽ ẩn khi công tắc đó tắt, và vẫn giữ giá
  trị. **Bắt đầu nghe sau** đi từ 0 giây, theo bước 0,25 giây.
- **“done” ở mặt sau** được nghe bằng tiếng Anh, dù **Ngôn ngữ bạn trả lời** của thẻ là gì, và chỉ báo cho
  model nhận dạng chờ “done” khi **Nghiêng nhận dạng** là **Nhẹ**, **Câu dẫn**, **Từ nghe giống**, **Danh sách
  từ** hoặc **Đầy đủ**. Các hàng của nó (**Ở đáp án** → **Cả hai lượt**) tách riêng khỏi các hàng của câu hỏi.
- **Các mục ở mặt sau được nghe bằng ngôn ngữ của chính chúng** (tiếng Anh hoặc tiếng Việt,
  nhận ra từ các mục; nếu không thì theo **Ngôn ngữ bạn trả lời** của thẻ): từ đồng nghĩa tiếng
  Anh vẫn qua thẻ được cả trên thẻ bạn trả lời bằng tiếng Việt. Chỉ trên thẻ mà Voice
  Answer đang bật. Các mục chỉ để qua thẻ: không có gì nói ở mặt sau được
  chấm.
- **Đọc thành tiếng cùng các mục:** câu hỏi được đọc bằng tiếng Anh, và mỗi câu hỏi chỉ được tạo
  một lần rồi giữ trên máy tính này. Một âm thanh mục mới mất một lúc và một request tới **Model
  âm thanh**; Auto Flip chờ trong lúc một mục được đọc, và thẻ không bao giờ qua trước khi âm thanh
  đó phát xong.
- **Quy tắc Python chỉ ở trên máy tính này:** một field đọc bằng **Python** của bạn sẽ được đọc
  theo cách **Tự động** trên máy khác, và thẻ của nó cho biết điều đó.
- **Ở chế độ Tự động không cần tai nghe:** nó chỉ bắt đầu nghe sau khi audio của thẻ phát xong
  (và sau **Bắt đầu nghe sau**, 0,25 giây), trừ khi bật **Nghe trong lúc audio của thẻ đang
  phát**. Tai nghe chỉ có ích nếu bạn phát lại audio trong lúc
  nó đang nghe, hoặc template phát audio muộn; trường hợp sau, hãy tăng **Bắt đầu nghe sau**.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| *"… giờ chạy trong omnia-infer: hãy cài nó …"* | Một lựa chọn từ bản cũ trỏ tới engine cục bộ đã bị xóa. Hãy chọn một model nhận dạng giọng nói (bước 1). |
| *"Chưa chọn model nhúng câu (sentence embedding)"* | Chọn một model ở **Model nhúng câu (sentence embedding)**, ngay bên dưới **Kiểm tra cả nghĩa** trong trang Voice Answer. Danh sách trống? Hãy cài một model trên thẻ [endpoint](../glossary/README.vi.md#endpoint) [omnia-infer](../glossary/README.vi.md#omnia-infer) của bạn trong **🔑 Key**. Hoặc tắt kiểm tra nghĩa. |
| *"Không mở được micro"* | Kiểm tra quyền dùng micro của Anki trong hệ điều hành, và micro đã được cắm. |
| *"Không nghe thấy gì"* | Bản ghi âm im lặng hoặc quá nhỏ. Nói gần micro hơn. Khi dòng này nói thêm rằng micro đang thu quá nhỏ, hãy cắm giắc vào hết cỡ, xem nút tắt micro trên dây, hoặc chọn micro khác ở **Micro**. |
| *"… không gửi âm thanh nào tới máy tính này"* | Micro không gửi gì tới. Bấm **Dùng** *(micro có sẵn của máy)*, hoặc xem thanh mức âm đầu vào trong cài đặt âm thanh của hệ thống; tai nghe Bluetooth: ngắt kết nối khỏi điện thoại, hoặc tắt multipoint và Speak-to-Chat. |
| *Không nghe thấy gì*, rồi nó nghe lại | Bạn không nói gì kịp lúc; nó nghe lại ngay. Nhấn Esc để dừng, hoặc tắt **Khi không nghe thấy gì, nghe lại**. |
| Không có 🎤 sau **Edit** | Cửa sổ quá hẹp, thanh đang bị ẩn, hoặc **Hiện nút 🎤** đang tắt. Mở rộng cửa sổ, hoặc bật nút. Phím tắt vẫn dùng được. |
| Phím tắt không có tác dụng | Một phím khác đang dùng nó; Omnia đã báo tên khi bạn bắt đầu ôn. Chọn **Phím tắt để ghi âm câu trả lời** khác. |
| Thẻ tự lật khi bạn đang nói | Auto Flip đang tính giờ ở chế độ *Thủ công*. Tạm dừng nó (`Ctrl+J`) hoặc chuyển **Cách bắt đầu ghi âm** sang *Tự động (rảnh tay)*. |
| *Không có câu trả lời* dù bạn đã nói | Nó không nghe thấy bạn bắt đầu. Xem các chấm sau **Đang nghe…**: ít chấm, đặt **Độ to cần khi trả lời** thành *Cao* hoặc lại gần hơn; đầy chấm kèm *chưa giống giọng nói*, hạ **Độ khắt khe với giọng nói**. Hoặc tăng **Chờ bạn bắt đầu nói**. |
| Câu trả lời bắt đầu dù bạn chưa nói gì | Hơi thở, tiếng ghế hay tiếng nhai to ngang lời nói. Đặt **Cách xử lý tiếng ồn** thành *AI*. |
| "Lần này AI không phân biệt được lời nói với tiếng ồn" | Câu đó đã được nghe như *Chống ồn*. Dòng đó cho biết lý do: hãy bật omnia-infer, cập nhật nó, hoặc tải **Silero VAD** trên thẻ của nó trong **🔑 Key**. |
| Câu trả lời không kết thúc khi quạt hoặc tiếng rè vẫn kêu | Với *Tiêu chuẩn*, tiếng ồn nghe như giọng nói. Đặt **Cách xử lý tiếng ồn** thành *Chống ồn*, và tăng **Độ khắt khe với giọng nói** nếu nó vẫn chờ. |
| Tai nghe nghe như đang gọi điện khi nó lắng nghe | Micro của tai nghe đã mở ở chế độ gọi. Chọn micro có sẵn của máy ở **Micro**. |
| Với tai nghe Bluetooth, phần đầu của kết quả hoặc audio của thẻ bị mất sau khi bạn trả lời | Tai nghe đang chuyển lại từ chế độ gọi. Kiểm tra **Tai nghe Bluetooth** đang ở *Chờ chuyển xong* và dòng bên dưới có tên tai nghe của bạn. Nếu vẫn bị mất, chọn *Giữ micro mở*. |
| Nó chuyển sang *nhấn để dừng* | Omnia không nghe trực tiếp được micro. Kiểm tra thiết bị thu âm, hoặc thử thiết bị khác (tai nghe Bluetooth có thể gây ra điều này), rồi nhấn phím tắt hoặc 🎤 để kết thúc câu trả lời: nó vẫn được ghi âm và chấm như bình thường. |
| *"Voice Answer đang tắt cho thẻ này"* | Thẻ, hoặc note type của nó, đang bị tắt ở **Note type / thẻ**. Mở nó ở đó và bật lại bằng biểu tượng **Bật/Tắt** của nó. |
| Một thẻ không bao giờ được chấm | **Chấm câu trả lời nói** đang tắt cho thẻ đó, hoặc ngôn ngữ của nó viết không có dấu cách. Mở **Note type / thẻ**, thêm note type của nó và xem **Ngôn ngữ bạn trả lời**. |
| Một dạng của từ bạn đã nói bị đánh ✗ | **Đưa về từ gốc** của thẻ đang tắt: chỉ đúng từ đó mới được tính. Bật nó lên nếu một dạng khác cũng nên được tính. |
| Lời bạn nói bị so với sai đoạn chữ | Mở **Note type / thẻ**, thêm [note type](../glossary/README.vi.md#note-type) và chọn **Field đáp án mẫu** của nó. |
| Một từ bạn nói rõ lại thành một từ khác | Nói vào micro có sẵn của máy, không phải micro của tai nghe Bluetooth, và tăng **Nghiêng nhận dạng** (Kiểm tra âm học, Câu dẫn, Từ nghe giống, Danh sách từ hoặc Đầy đủ). |
| Nó kiểm tra dù bạn chưa nói gì, hoặc báo nghe thấy *Thank you* | Một hơi thở hay cú chạm vào micro đã đủ to để bắt đầu. Đặt **Độ to cần khi trả lời** (ở mặt câu hỏi) và **Độ to cần để nghe “done” hoặc một mục** (ở mặt đáp án) thành *Thấp*, và nói to như bình thường. |
| Một mức của **Nghiêng nhận dạng** bị làm mờ | Đọc dòng bên dưới nó: chọn một model Whisper làm model giọng nói, hoặc thêm [omnia-infer](../glossary/README.vi.md#omnia-infer) trong **🔑 Key**. |
| Mỗi câu trả lời mất vài giây mới được kiểm tra | Câu trả lời của bạn đi qua một đường truyền chậm tới server. Hãy chọn **Model giọng nói** trên máy này, và **Model chấm điểm** trên cùng server với **Model giọng nói**. |
| Danh sách **Model chấm điểm** trống | Theo từ: cài một model Whisper (omnia-infer 1.3 trở lên); theo âm: bộ nhận dạng âm (1.4 trở lên), trên thẻ của omnia-infer trong **🔑 Key**. |
| Một note type được nghe bằng model sai | Mở **Note type / thẻ**, chọn nó: **Model giọng nói** của nó ghi *Như mọi note type* hoặc model nó dùng. |
| Câu trả lời đầu tiên sau khi đổi note type rất lâu | omnia-infer đang nạp model riêng của note type đó. Dùng một model cho cả hai, hoặc chờ: các câu sau chỉ mất vài giây. |
| *"… nên nó được nghe không có gợi ý"* | Thẻ không dùng được mức của nó (không có ngữ cảnh cho Nhẹ, nhiều từ cho Từ nghe giống). Chọn **Field ngữ cảnh, theo thứ tự** của nó, hoặc một mức khác cho note type của nó. |
| *"… được nghe như Kiểm tra âm học"* | Thẻ không dùng được Danh sách từ: đáp án có nhiều từ, hoặc không phải tiếng Anh. Không cần làm gì, hoặc chọn mức khác cho note type của nó. |
| *"… nên nó được nghe ở mức Nhẹ"* | Không **Field câu dẫn, theo thứ tự** nào của thẻ có câu với chữ đứng trước đáp án. Chọn **Field câu dẫn, theo thứ tự** của nó, hoặc thêm một câu ví dụ vào note. |
| Một câu trả lời sai lại *được chấp nhận nhờ kiểm tra âm học* | Tăng **Chấp nhận khi đáp án có khả năng ít nhất**, chuyển từ *Danh sách từ* về *Kiểm tra âm học*, hoặc đặt **Nghiêng nhận dạng** về *Tắt*. |
| Một [cụm từ khóa](../glossary/README.vi.md#cụm-từ-khóa) bạn đã nói bị đánh ✗ | Model có thể đã nghe nhầm: mở **Kiểm tra phát âm**. Hoặc hạ **Phần cụm từ khóa cần nói** xuống một chút. |
| *Tự sửa* dù bạn chỉ nói đáp án một lần | Một từ nói trước nó bị tính là một lần thử. Chỉ nói đáp án, hoặc đặt **Cách so đáp án ngắn** thành *Chính xác*. |
| Bị chấm Again dù bạn đã nói đáp án | Nó đến sau quá nhiều lần thử hoặc quá nhiều từ. Hãy nói riêng đáp án, hoặc tăng **Lần thử tối đa cho mỗi từ** hay **Số từ thừa trên mỗi từ của đáp án**. |
| Nói “done” không có tác dụng | **Lượt 1: nói một từ để qua thẻ** đang tắt cho thẻ này (Chế độ → **Ở đáp án** → **Lượt 1**), hoặc nó đã hiện *Đã tạm dừng nghe* sau 5 phút im lặng: nhấn 🎤. Ở *Thủ công*, hãy nhấn 🎤 một lần ở mặt sau trước. |
| *Không phải mục nào — đã nghe: “…”* dù bạn đã nói một mục | Mở note type trong **Note type / thẻ**, **Ở đáp án** → **Lượt 1**: field đó có trong **Field có mục để qua thẻ** không, và dòng *ví dụ* của nó có mục đó không? Nếu không, hãy đổi quy tắc **Các mục** của nó. Kiểm tra cả **Ngôn ngữ bạn trả lời** của thẻ. |
| Một mục không qua thẻ, chỉ “done” qua được | Các field đã liệt kê của note đang trống, hoặc cài đặt riêng của thẻ (**Note type / thẻ**) không liệt kê field nào. |
| *Correct* nhưng không có âm thanh của mục | Chưa có file *\_omnia_tts_…mp3* cho mục đó. Bật **Tạo âm thanh còn thiếu bằng TTS**, hoặc kiểm tra **Model âm thanh**, cả hai ở **Ở đáp án** → **Âm thanh**. |
| Không có câu hỏi nào trước khi nó nghe | Bật **Đọc thành tiếng cùng các mục** và **Hỏi một mục thành tiếng** cho note type của thẻ (**Note type / thẻ**); note cần có mục trong các field đã liệt kê. |
| Lần chép lời đầu tiên lâu | Server của bạn đang nạp model. Các lần sau chỉ mất vài giây. |

## Ở đâu

- *Tools → Omnia* → **Voice Answer**, trong mục **Ôn tập**: công tắc và các cài đặt, từ trên
  xuống theo thứ tự một câu trả lời đi qua: **Nghe**, **Nhận dạng**, **Đáp án của thẻ**, **Chấm
  điểm** (**Khớp đáp án ›** và **Cụm từ khóa ›**, cũng quyết định câu đọc kết quả và việc qua
  thẻ bằng giọng nói, rồi **Chấm câu trả lời nói** với **Điểm câu trả lời nói ›** và **Các dải
  điểm** bên dưới, chỉ hiện khi nó bật) và **Sau khi trả lời**. Nhóm có › mở bằng tiêu đề và giữ
  như bạn để lại.
- **Note type / thẻ**, cạnh **Hướng dẫn** trên trang của nó: cài đặt riêng của một note type hoặc
  một thẻ, kể cả **Model giọng nói** và **Model chấm điểm** riêng.
- Grading Status › **Thứ tự chấm**: Answer Grading hay Voice Answer quyết định.
- *Tools → Omnia* → ⚙ **Cài đặt: AI** → **Giọng nói**: model giọng nói [mặc định của Omnia](../glossary/README.vi.md#mặc-định-của-omnia); **🔑 Key**: các [endpoint](../glossary/README.vi.md#endpoint) và model của chúng.
- Trong màn hình ôn: `Ctrl+Shift+R`, hoặc nút 🎤 sau **Edit**.
- [Thuật ngữ của Voice Answer](terms.vi.md): các từ chỉ nó dùng; các từ dùng chung nằm trong
  [bảng thuật ngữ](../glossary/README.vi.md).
