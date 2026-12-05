# Memory Stages

Interval của một thẻ cho biết lần trước Anki đã chờ bao lâu, chứ không cho biết hôm nay bạn nhớ thẻ
đó tới đâu. Memory Stages theo dõi khả năng bạn nhớ ra từng thẻ **ngay lúc này**, và hỏi thẻ theo
đúng cách mà khả năng đó cần: chọn đáp án khi thẻ còn lung lay, có gợi ý khi thẻ vững dần, tự nhớ ra
khi bạn đã biết rõ.

![Một thẻ Phrasal Verbs hỏi kiểu chọn đáp án; lựa chọn sai chuyển đỏ và đáp án đúng chuyển xanh](images/overlay-choice.png)

## Tác dụng

Học một tháng, nghỉ sáu tuần rồi quay lại: mọi interval vẫn dài, và một card template chuyển từ định
nghĩa sang câu ví dụ ở mốc "interval từ 4 ngày trở lên" sẽ coi thẻ là đã thuộc chắc. Memory Stages
đo một thứ khác: khả năng bạn nhớ ra thẻ ngay lúc này. Với FSRS, đó là *retrievability* của thẻ, và
nó giảm dần mỗi ngày bạn vắng mặt. Memory Stages dùng nó cho bốn việc:

- **Cho card template biết bạn đang ở đâu** với từng thẻ: giai đoạn của thẻ (meaning, usage hay
  transfer) và cách hỏi phù hợp nhất (chọn đáp án, có gợi ý, hay tự nhớ ra). Nhờ đó template có thể
  hiện định nghĩa khi thẻ còn lung lay, hiện câu ví dụ khi thẻ đã vững, và tự quay về định nghĩa sau
  một kỳ nghỉ.
- **Giữ khóa các thẻ quan hệ cho tới khi note đã vững.** Thẻ về "hàng xóm" của một note (đồng nghĩa,
  trái nghĩa, word family, các phrasal verb khác cùng động từ) chỉ có ích khi bạn đã biết chính note
  đó. Chúng được tạm ngưng cho tới khi note đủ vững, mỗi ngày chỉ mở khóa vài note, và vào ngày note
  bị lung lay thì chúng được giữ lại tới ngày mai.
- **Chấm điểm theo bài kiểm tra của chính template.** Một template tự chạy bài kiểm tra (chọn đúng
  nghĩa, điền chỗ trống) có thể báo kết quả, và thẻ được chấm theo kết quả đó thay vì theo nút bạn
  nhấn. Kể cả điểm Good mà Auto Flip nhấn giúp bạn.
- **Tự đặt câu hỏi.** Chọn field bạn cần nhớ ra, và một khung dưới thẻ sẽ hỏi bạn đúng dạng: bốn nút
  chọn, một gợi ý, hoặc một ô để gõ. Không cần sửa template, với bất kỳ note type nào. Xem
  [Hỏi mà không cần sửa template](#hỏi-mà-không-cần-sửa-template-khung-hỏi-đáp).

Nên biết:

- **Nó dùng được với mọi note type.** Từ vựng là cách dùng dễ thấy nhất, nhưng phrasal verb, mẫu ngữ
  pháp, công thức hay chữ Hán đều hoạt động như nhau, và không cần field đặc biệt nào. Xem
  [Dùng cho mọi note type](#dùng-cho-mọi-note-type) để có một ví dụ trọn vẹn chẳng liên quan gì tới
  mẫu AnkiVocabulary.
- **"Note" là bất cứ thứ gì một note của bạn dạy:** một từ, một phrasal verb, một mẫu ngữ pháp. Cửa
  sổ cài đặt và các khóa của template gọi nó là *từ* (độ vững của từ, `word_stage`), một cái tên còn
  giữ lại từ hồi tính năng được làm cho từ vựng.
- **FSRS giúp nó chính xác.** Memory Stages chạy tốt nhất khi bật FSRS (*Deck options → Advanced →
  FSRS*). Không có FSRS, interval của thẻ được dùng thay cho stability và kết quả kém chính xác hơn.

**Nên dùng cho**

- Mọi note type có một thẻ mà bạn thật sự phải tự nói ra đáp án: gán cho thẻ đó vai trò **Truth**.
- Bất kỳ note type nào, khi đã chọn một **Field đáp án**: kể cả một note type hai field đơn giản cũng
  có chọn đáp án, gợi ý và ô gõ đi theo trí nhớ của bạn.
- Những đáp án bạn luyện bằng cách nói to: đặt **Cách trả lời** là **Say** rồi tự đánh dấu phần bạn
  đã nói.

**Tránh dùng cho**

- Vẽ khung hỏi đáp trên note type có template đã tự vẽ các lựa chọn (như mẫu AnkiVocabulary): nó sẽ
  hỏi hai lần. Để field đáp án của nó ở (không chọn).
- Khung trên note type cloze: mỗi thẻ cloze che một phần khác nhau của cùng một field, điều mà một
  field đáp án không chứa được.
- Vai trò **Relation** cho một thẻ hỏi đáp án giống hệt một thẻ Truth hay Core: bị khóa, nó sẽ giấu
  đi chính thẻ giúp note trở nên vững.
- Thẻ cued nói to tự đánh dấu khi Auto Flip ở chế độ **Auto**: Auto Flip tự lật mặt câu hỏi, nên
  chúng được hỏi kiểu rảnh tay, và không có gì đo chúng. Hãy dùng **Semi-auto** thay vào.

## Ở đâu

- *Tools → Omnia* → **Memory Stages** ở thanh bên, trong mục **Ôn tập**. Bật công tắc ở góc trên
  bên phải trang của nó; cài đặt của nó nằm ngay trên trang đó, bên dưới. Bạn có thể thiết lập cả
  khi nó đang tắt.

Phần cài đặt có ba phần:

- **Ở trên cùng**, các note type của bạn ở bên trái và các card template của note type đang chọn ở
  bên cạnh, mỗi template kèm vai trò và công tắc **Khung** của nó, bên dưới là các dạng câu hỏi mà
  thẻ của nó hiển thị được. Dưới nữa là **Khung hỏi đáp** của note type (field cần nhớ ra, một field
  gợi ý, một field lựa chọn) và **Kiểm tra note type này**. Một lời nhắc ngắn về ý nghĩa các vai trò
  nằm ngay cạnh.
- **Bên dưới**, các ngưỡng, chia thành năm mục: *Giai đoạn*, *Dạng câu hỏi*, *Thẻ quan hệ: mở khóa
  và tạm giữ*, *Chấm điểm thẻ tương tác* và *Card template*.
- **Ở góc trên bên phải**, một nút **Thuật ngữ**; **ở dưới cùng**, **Hoàn lại** và **Lưu**.

Trợ giúp chỉ cách một cú nhấn:

- **Tên của mọi cài đặt đều là một liên kết.** Nhấn vào đó (hoặc vào dấu ⓘ nhỏ phía sau) và một khung
  giải thích mở ra phía bên phải trang, gồm bốn phần: cài đặt đó là gì, nó thay đổi gì trên thẻ của bạn, một
  ví dụ có số liệu thật, và các thuật ngữ nó dùng.
- Mỗi thuật ngữ là một liên kết tới mục của nó trong bảng thuật ngữ; **Quay lại** đưa bạn về trang
  trước, **×** (hoặc phím Escape) đóng khung giải thích.
- Khung giải thích vẫn mở khi bạn đổi giá trị, nên bạn vừa đọc vừa chỉnh được.
- Dòng đầu của mỗi trang cho biết giá trị hiện tại, giá trị mặc định, và giá trị được lưu thế nào
  trong cấu hình của Omnia.

Phần cài đặt và phần giải thích của nó hiện theo ngôn ngữ của Omnia: đổi bằng công tắc **EN | VI** ở
cuối thanh bên trong cài đặt của Omnia; công tắc này đổi cả phần còn lại của Omnia và đi theo bộ sưu
tập sang các máy tính khác của bạn. Khi trang này còn thay đổi chưa lưu, công tắc đưa bạn quay lại
đây thay vì đổi ngôn ngữ: hãy lưu hoặc hoàn lại trước.

Giá trị được hiện bằng đơn vị quen thuộc:

- khả năng nhớ ra tính bằng phần trăm (85 %, lưu là 0.85);
- biên độ đổi giai đoạn tính bằng điểm phần trăm (3 điểm);
- thời lượng tính bằng ngày hoặc giây (ngưỡng trả lời chậm hiện là 60 giây);
- giới hạn mở khóa mỗi ngày tính bằng số từ (note).

Số thập phân luôn dùng dấu chấm. Giá trị bạn không động tới được lưu đúng như cũ.

## Cách dùng

1. **Thêm note type** bạn muốn nó quản lý: gõ một phần tên vào ô tìm kiếm bên trái rồi chọn (hoặc
   nhấn Enter, hoặc nhấn **Thêm**). Note type đó vào danh sách bên dưới: từ vựng, phrasal verb, bất kỳ
   note type nào bạn học. Dấu **×** trên một dòng gỡ nó ra; vai trò của nó vẫn được giữ cho lần bạn
   thêm lại.
2. **Gán vai trò cho từng card template** ở bên phải:
   - **Core**: thẻ kiểm tra chính note đó, như từ → nghĩa hoặc cloze của câu ví dụ.
   - **Truth (thẻ gõ)**: thẻ mà bạn thật sự phải tự nói ra đáp án, thường là thẻ bắt bạn gõ. Mức bạn
     biết note được đọc từ thẻ này, vì những thẻ học rảnh tay với Auto Flip được chấm Good theo đồng
     hồ và trông vững hơn thực tế. Cho tới khi thẻ truth được ôn lần đầu, thẻ core yếu nhất sẽ thay
     nó. Một note type bạn chưa từng thiết lập bắt đầu với các thẻ gõ là Truth và mọi thẻ còn lại là
     Core.
   - **Relation**: thẻ về "hàng xóm" của note (đồng nghĩa, trái nghĩa, word family, các phrasal verb
     liên quan). Đây là những thẻ bị khóa.
   - **Không dùng**: thẻ không được tính vào độ vững của note.
3. **Đánh dấu các dạng câu hỏi mà thẻ hiển thị được** bên dưới danh sách template (*Dạng câu hỏi thẻ
   hiển thị được*: choice, cued, produce; mặc định cả ba). Bỏ chọn những dạng template của bạn không
   vẽ được; xem [Khi thẻ không hiển thị được mọi dạng](#khi-thẻ-không-hiển-thị-được-mọi-dạng).
4. **Tùy chọn: để Memory Stages tự đặt câu hỏi.** Trong *Khung hỏi đáp*, chọn **Field đáp án**, và nếu
   muốn, một **Field gợi ý** và một **Field lựa chọn**; xem
   [Hỏi mà không cần sửa template](#hỏi-mà-không-cần-sửa-template-khung-hỏi-đáp).
5. **Lưu** (ở dưới cùng; chưa có gì được giữ cho tới khi bạn nhấn nút này, và **Hoàn lại** bỏ các
   thay đổi của bạn). Trước tiên Memory Stages kiểm tra phần thiết lập của mọi note type trong danh
   sách. Nếu có gì
   trông chưa đúng (xem [Phần kiểm tra khi bạn lưu](#phần-kiểm-tra-khi-bạn-lưu)) nó liệt kê các vấn
   đề, và bạn chọn **Vẫn lưu** hoặc **Quay lại sửa**.

![Trang của Memory Stages: các card template của AnkiVocabulary với vai trò, khung hỏi đáp và phần kiểm tra của nó](images/settings.png)

Sau khi lưu:

- Lượt quét thẻ quan hệ đầu tiên chạy vài giây sau đó, và chạy lại mỗi lần bạn mở profile, sau mỗi
  lần đồng bộ, và sau khi bạn trả lời một thẻ core hoặc truth.
- Cho tới khi một note type được thêm vào, không có gì bị khóa hay bị giữ lại. Template của mọi note
  type vẫn nhận giai đoạn riêng của từng thẻ.

### Ví dụ

Giả sử bạn đã lưu một note type *Phrasal Verbs* với **Phrasal** là field đáp án. Một note của nó
hiện nghĩa *to stop trying to do something*, và bạn phải nhớ ra `give up`:

| Khi nào | Khả năng bạn nhớ ra | Thẻ hỏi thế nào |
|---|---|---|
| Ngày đầu | thẻ mới | **choice**: bốn nút, *give up*, *give in*, *take up*, *find out* (như trong hình ở đầu *Tác dụng*) |
| Sau một kỳ nghỉ dài | từ 75% tới dưới 90% | **cued**: một gợi ý, *g___ u_* (hoặc field gợi ý của bạn, như *từ bỏ*) |
| Khi bạn đã biết rõ | từ 90% trở lên | **produce**: một ô trống; bạn tự gõ ra |

Trong lúc đó thẻ quan hệ của nó (*give in*, *give out*, *give away*: mỗi cái nghĩa là gì?) vẫn bị
khóa cho tới khi *give up* đã vững. Bức tranh đầy đủ theo từng ngày nằm ở
[Ví dụ: note type Phrasal Verbs](#ví-dụ-note-type-phrasal-verbs), trong *Dùng cho mọi note type*.

## Lưu ý

> **⚠ Ai quyết định mức chấm**
>
> Các tính năng chấm điểm của Omnia chạy theo một thứ tự cố định. Mỗi tính năng bắt đầu từ mức
> chấm mà tính năng trước để lại, nên **tính năng sau thắng**:
>
> - **0 · Nút bạn bấm**, hoặc **Good** của Auto Flip: mức chấm ban đầu.
> - **1 · Typing Accuracy**: thẻ có ô gõ.
> - **2 · Voice Answer**: chỉ khi bật *Chấm thẻ nói theo độ bao phủ*, và không bao giờ trên thẻ
>   có ô gõ.
> - **3 · Memory Stages**: điểm bài kiểm tra: bài kiểm tra riêng của template (như thẻ Order của
>   mẫu Interview Speaking), hoặc lựa chọn, ô gõ hay phần tự đánh dấu câu nói (cued) của bảng
>   trả lời.
> - **4 · Overdue Guard**: cuối cùng. Nó chỉ hạ mức chấm mà không gì đo được (bước 1 đến 3).
>
> *Tính năng sau thắng:* bạn gõ đáp án của một thẻ đúng 89% (Typing Accuracy: **Good**), và bài
> kiểm tra trong template của thẻ được 1 trên 2 (Memory Stages: **Hard**). Memory Stages đến
> sau, nên **Hard** được ghi lại, dù bạn bấm nút nào. Overdue Guard không đụng tới, kể cả khi
> thẻ trễ hạn.
>
> **Grading Status** hiện quyết định này ngay trên thẻ, ở một góc.

> **⚠ Thẻ bị khóa và việc gỡ Omnia**
>
> - **Thẻ bạn tự tạm ngưng không bao giờ bị động tới.** Memory Stages chỉ bỏ tạm ngưng những thẻ nó
>   đã đánh dấu là đã khóa.
> - **Tắt Memory Stages** sẽ bỏ tạm ngưng mọi thẻ nó đã khóa và gỡ các dấu của nó. Những thẻ nó đã ẩn
>   hôm nay sẽ quay lại vào ngày mai như thường.
> - **Trước khi gỡ Omnia, hãy tắt Memory Stages trước** và chờ vài giây. Gỡ add-on khi Memory Stages
>   đang bật sẽ để các thẻ quan hệ đã khóa của nó bị tạm ngưng mãi, không còn gì để mở khóa chúng;
>   khi đó bạn phải tự tìm và bỏ tạm ngưng chúng trong Browser.
> - Mỗi lượt kiểm tra là một bước trong *Edit → Undo*, tên là "Omnia: Memory Stages". Sau khi bạn
>   trả lời một thẻ, những thay đổi do câu trả lời đó gây ra nằm trong chính bước hoàn tác của câu
>   trả lời, nên một lần undo rút lại cả hai.

> **⚠ Với Auto Flip**
>
> - Khi một câu chọn đáp án hay một ô gõ của khung hỏi đáp đang chờ bạn, Auto Flip không lật thẻ:
>   thẻ lật khi bạn trả lời, và được chấm theo câu trả lời của bạn.
> - Một gợi ý (cued) thì không chờ: Auto Flip lật thẻ theo đồng hồ của nó, và không có gì được đo.
> - Thẻ cued nói to (*Cách trả lời: Say*) tùy chế độ của Auto Flip. Ở **Semi-auto** bạn tự lật mặt
>   câu hỏi, thẻ cued hỏi bạn đánh dấu, Auto Flip chờ bạn, và thẻ được chấm theo đánh dấu đó. Ở
>   **Auto** thẻ được hỏi kiểu rảnh tay (gợi ý, khoảng dừng của Auto Flip, rồi đáp án) và không có
>   gì được đo. Muốn tự đánh dấu, hãy chuyển Auto Flip sang Semi-auto, hoặc tạm dừng nó (Ctrl+J).

## Cài đặt

Mọi ngưỡng đều là **giá trị khởi đầu**. Học với giá trị mặc định vài tuần, rồi chỉnh chúng; nhấn vào
tên cài đặt trước để xem nó sẽ thay đổi điều gì.

| Cài đặt | Mặc định | Thay đổi điều gì |
|---|---|---|
| **Giai đoạn usage: stability tối thiểu** / **khả năng nhớ tối thiểu** | 4 ngày / 80% | khi nào thẻ lên *usage* |
| **Giai đoạn transfer: stability tối thiểu** / **khả năng nhớ tối thiểu** | 21 ngày / 85% | khi nào thẻ lên *transfer*; nếu thẻ transfer có vẻ quá khó, tăng stability (chẳng hạn lên 30 ngày) |
| **Biên độ đổi giai đoạn** | 3 điểm | cần cao hơn ngưỡng một chút mới được lên và thấp hơn một chút mới bị xuống, để thẻ không nhảy qua nhảy lại cách ngày |
| **Hỏi có gợi ý từ khả năng nhớ** | 75% | dưới mức này, thẻ được hỏi kiểu chọn đáp án; nếu những note bạn biết rõ cứ bị hỏi kiểu chọn đáp án, giảm nó |
| **Tự nhớ ra từ khả năng nhớ** | 90% | từ mức này trở lên, thẻ được hỏi không có gợi ý |
| **Mở khóa thẻ quan hệ: stability của từ tối thiểu** / **khả năng nhớ của từ tối thiểu** | 21 ngày / 85% | khi nào note đủ vững để mở khóa thẻ quan hệ của nó |
| **Số từ mở khóa mỗi ngày** | 10 | mỗi ngày bao nhiêu note được mở khóa thẻ quan hệ, note vững nhất trước |
| **Card vừa mở được học trước** | bật | thẻ quan hệ vừa mở khóa được dời lên đầu hàng thẻ mới |
| **Tạm giữ thẻ quan hệ khi khả năng nhớ dưới** | 80% | vào ngày note dưới mức này, các thẻ quan hệ đến hạn hôm nay của nó bị ẩn tới ngày mai |
| **Trả lời chậm khi quá** | 60 giây | một bài kiểm tra hay câu chọn đáp án đúng hết mà mất lâu hơn bị chấm Hard thay vì Good |
| **Báo giai đoạn cho card template** | | đưa `window.omniaMastery` cho template (xem *Dành cho người viết template*) |
| **Hiện khung hỏi đáp** | bật khi đã chọn field đáp án | vẽ khung hỏi đáp cho note type này |
| **Dạng câu hỏi thẻ hiển thị được** | cả ba | thẻ của note type được hỏi theo những dạng nào trong choice, cued và produce |

## Điều gì xảy ra với thẻ quan hệ

- **Tiếp quản một thẻ.** Một thẻ quan hệ đang là thẻ mới, chưa bị tạm ngưng và chưa được Memory
  Stages xử lý sẽ được tiếp quản ngay lần đầu Memory Stages thấy nó. Kể cả hàng nghìn thẻ mà Anki tạo
  ra khi bạn thêm một template quan hệ vào một note type có sẵn.
  - Nếu note chưa vững, thẻ bị **tạm ngưng và đánh dấu là đã khóa**.
  - Nếu note đã vững và số lượt mở khóa hôm nay chưa dùng hết, thẻ vẫn hoạt động và được **đánh dấu
    là đã mở khóa**.
- **Khi nào note là vững.** Thẻ truth của nó có stability ít nhất **21 ngày** và khả năng nhớ ra ngay
  lúc này ít nhất **85%**. Mỗi ngày tối đa **10** note được mở khóa, note vững nhất trước, để một bộ
  sưu tập lớn không làm ngập hàng thẻ mới của bạn trong một lần.
- **Thẻ vừa mở khóa lên đầu hàng thẻ mới.**
  - Khi bạn thêm một template quan hệ vào những note đã có, Anki đặt các thẻ mới ở cuối hàng, sau mọi
    thẻ mới khác trong deck, nên một thẻ vừa mở khóa có thể phải chờ hàng tuần mới được hiện.
  - Khi **Card vừa mở được học trước** đang bật (mặc định), các thẻ quan hệ của một note được dời lên
    đầu khi chúng mở khóa và xuất hiện ngay phiên học tiếp theo, cùng với các thẻ khác của note.
  - Chỉ những thẻ bạn chưa từng học mới được dời; các thẻ mới còn lại giữ nguyên thứ tự.
  - Những thẻ đã mở khóa từ trước khi có tùy chọn này được dời lên đầu một lần, ở lượt kiểm tra đầu
    tiên sau khi cập nhật.
  - Tắt tùy chọn này để các thẻ vừa mở khóa nằm yên chỗ Anki đặt.
- **Bị giữ lại vào ngày lung lay.** Một khi đã mở khóa, các thẻ quan hệ của note không bao giờ bị khóa
  lại. Vào ngày note bị lung lay (khả năng nhớ ra dưới **80%**, hoặc bạn vừa trả lời sai một thẻ của
  nó), những thẻ quan hệ đến hạn hôm nay của nó bị **ẩn tới ngày mai** (bury). Không có gì bị xếp lịch
  lại.

## Các giai đoạn

| Giai đoạn | Khi nào | Template thường hiện gì |
|---|---|---|
| meaning | thẻ mới, đang learning, vừa trả lời sai, hoặc chưa vững | định nghĩa |
| usage | stability từ 4 ngày trở lên và khả năng nhớ ra ít nhất 80% | một câu ví dụ |
| transfer | stability từ 21 ngày trở lên và khả năng nhớ ra ít nhất 85% | câu hỏi khó hơn |

Sau một kỳ nghỉ, khả năng nhớ ra giảm, nên thẻ transfer tụt về usage, và sau kỳ nghỉ dài thì về
meaning. Để thẻ không nhảy qua nhảy lại giữa hai giai đoạn cách ngày, nó cần cao hơn ngưỡng một chút
mới được lên và thấp hơn ngưỡng một chút mới bị xuống (**Biên độ đổi giai đoạn**, 3 điểm phần trăm).

Dạng câu hỏi đi theo khả năng nhớ ra của thẻ đang hiện, trong giới hạn các dạng mà thẻ của note type
hiển thị được:

| Dạng | Khi nào | Dành cho |
|---|---|---|
| choice | dưới 75%, và mọi thẻ mới hoặc đang learning | chọn đáp án bằng một cú nhấn, có phản hồi ngay |
| cued | từ 75% tới dưới 90% | một gợi ý (chữ cái đầu, một chỗ trống), hoặc hỏi, ngừng, trả lời khi học rảnh tay |
| produce | từ 90% trở lên | gõ hoặc nói ra đáp án |

## Đọc các con số, kèm ví dụ

- **S, stability (ngày):** khoảng bao nhiêu ngày nữa thì khả năng bạn nhớ ra thẻ giảm xuống 90%. Nó
  tăng mỗi lần bạn nhớ ra thẻ và giảm khi bạn quên. Thời gian vắng mặt không làm nó thay đổi.
- **R, khả năng nhớ ra (0 tới 1):** khả năng bạn nhớ ra thẻ ngay lúc này. Gần 1 ngay sau một lượt
  ôn, rồi giảm dần mỗi ngày theo đường cong quên của chính bạn. Một kỳ nghỉ dài làm R giảm và giữ S
  nguyên.

Thẻ bạn trả lời Again hôm nay được tính là meaning cho tới ngày mai, hoặc cho tới khi bạn nhớ ra nó
trong một lượt ôn. Cả note (thứ quyết định mở khóa và giữ lại các thẻ quan hệ của nó) được đánh giá
theo thẻ truth; giai đoạn và dạng câu hỏi của từng thẻ thì đi theo con số của chính thẻ đó.

Lấy một thẻ truth có **S = 30 ngày**:

| Khi nào | R | Dạng | Giai đoạn | Thẻ quan hệ |
|---|---|---|---|---|
| ôn hôm qua | khoảng 0.99 | produce | transfer | đã mở khóa |
| vắng 2 tháng | khoảng 0.85 | cued | ngay ở ngưỡng transfer: giữ transfer nếu lần trước là transfer, nếu không thì usage | vẫn học được |
| vắng 6 tháng | khoảng 0.74 | choice | meaning | bị giữ lại trong ngày |

S vẫn là 30 ngày ở mọi dòng; chỉ R thay đổi. Các giá trị R này giả định một đường cong quên khá thoải
(FSRS decay khoảng 0.15). Với đường cong dốc hơn (decay 0.5, mặc định cũ của FSRS, cũng được giả định
cho thẻ không có giá trị decay) R giảm nhanh hơn: khoảng 0.82 sau hai tháng và 0.64 sau sáu tháng.

Mọi ngưỡng đều là **giá trị khởi đầu**. Học với giá trị mặc định vài tuần, rồi chỉnh chúng trên
trang của nó: ví dụ, nếu thẻ transfer có vẻ quá khó, tăng **Giai đoạn transfer: stability tối thiểu**
(chẳng hạn từ 21 lên 30 ngày); nếu những note bạn biết rõ cứ bị hỏi kiểu chọn đáp án, giảm **Hỏi có
gợi ý từ khả năng nhớ**. Nhấn vào tên cài đặt trước để xem nó sẽ thay đổi điều gì.

## Dùng cho mọi note type

Memory Stages không nhìn vào bên trong note của bạn. Nó đọc những con số xếp lịch mà Anki vốn đã lưu
trên mọi thẻ, nên nó hoạt động như nhau với từ vựng, phrasal verb, mẫu ngữ pháp hay bất cứ thứ gì
khác bạn học.

**Nó cần gì:**

- **Không cần field đặc biệt.** Note type của bạn có thể có bất kỳ field và loại thẻ nào; không có gì
  phải đặt tên hay điền theo một cách riêng.
- **Bật FSRS** (*Deck options → Advanced → FSRS*). Không có FSRS nó vẫn chạy, với interval của thẻ
  thay cho stability; kết quả kém chính xác hơn.
- **Note type đã được thêm vào, và mỗi loại thẻ có một vai trò** (Truth, Core, Relation hoặc Không
  dùng), như trong [Cách dùng](#cách-dùng). Thiếu bước này, template vẫn nhận giai đoạn riêng của từng
  thẻ, nhưng không có gì bị khóa, mở khóa hay giữ lại.
- **Tùy chọn, một field đáp án.** Khi đã chọn một field, Memory Stages tự vẽ câu hỏi, nên kể cả một
  note type hai field đơn giản cũng có chọn đáp án, gợi ý và ô gõ đi theo trí nhớ của bạn. Không chọn
  thì không có gì được vẽ và template của bạn tự quyết định.

**Giai đoạn và dạng câu hỏi là gì:** những gợi ý mà một card template *có thể* đọc, qua
`window.omniaMastery.stage` và `window.omniaMastery.format`. Template không đọc chúng trông y như
trước. Việc khóa, mở khóa và giữ lại thẻ quan hệ chạy bất kể template của bạn chứa gì, và một template
tự báo điểm bài kiểm tra của nó được chấm theo điểm đó dù có đọc giai đoạn hay không.

### Ba dạng câu hỏi

- **choice**: chọn đáp án từ vài lựa chọn. Đây là nhận diện, kiểu câu hỏi dễ nhất, dành cho thẻ bạn
  còn đang học hoặc đã lâu không gặp. Ví dụ: *to stop doing something* → give in · give out · give
  up · give away?
- **cued**: một gợi ý được hiện ra (chữ cái đầu, một bản dịch) và bạn nhớ ra phần còn lại, thầm hoặc
  nói to, rồi lật thẻ để kiểm tra. Không cần gõ hay nhấn gì, nên rất hợp khi học rảnh tay với Auto
  Flip. Ví dụ: *to stop doing something* → g… u…
- **produce**: gõ hoặc nói ra mà không có gợi ý nào. Dành cho thẻ bạn đã biết rõ. Ví dụ: *to stop
  doing something* → một ô gõ trống.

### Khi thẻ không hiển thị được mọi dạng

Không phải template nào cũng vẽ được cả ba dạng. Thẻ không có danh sách lựa chọn thì không có gì để
đưa ra làm chọn đáp án; thẻ không có gợi ý thì chỉ hỏi được kiểu có trợ giúp hoặc không. Hãy cho
Memory Stages biết thẻ của một note type hiển thị được dạng nào: trong cài đặt, bên dưới các card
template của note type đang chọn, đánh dấu chúng ở **Dạng câu hỏi thẻ hiển thị được**. Cả ba được
đánh dấu cho tới khi bạn đổi, và dạng cuối cùng không bỏ chọn được.

Dạng câu hỏi vẫn được chọn theo khả năng nhớ ra trước tiên. Khi thẻ không hiển thị được dạng đó, dạng
gần nhất đã đánh dấu sẽ được dùng thay:

- thẻ đáng lẽ nhận **choice** sẽ nhận **cued**, hoặc **produce** nếu cued cũng không được đánh dấu;
- thẻ đáng lẽ nhận **produce** sẽ nhận **cued**, hoặc **choice** nếu cued cũng không được đánh dấu;
- thẻ đáng lẽ nhận **cued**, khi chỉ choice và produce được đánh dấu, sẽ nhận **choice**, dạng dễ hơn
  trong hai: một câu hỏi quá dễ chỉ tốn của bạn một câu trả lời dễ, còn câu hỏi quá khó thì tốn một
  thẻ bị trả lời sai;
- khi chỉ đánh dấu một dạng, mọi thẻ đều được hỏi theo dạng đó.

Template của bạn được báo cả hai: `format`, dạng cần hiện (luôn là một dạng đã đánh dấu), và
`format_wanted`, dạng mà riêng khả năng nhớ ra gợi ý. Một template chỉ có gợi ý vẫn có thể dùng
`format_wanted` để làm gợi ý mạnh hơn khi dạng mong muốn là choice.

Với ví dụ Phrasal Verbs bên dưới: nếu thẻ phrasal verb của bạn không có danh sách lựa chọn (chẳng hạn
không có field Family để dựng danh sách), chỉ đánh dấu **cued** và **produce**. Khi đó một phrasal
verb bạn gần như đã quên, đáng lẽ được hỏi kiểu chọn đáp án, sẽ nhận bản có gợi ý: *to stop doing
something* → g… u…, thay cho một câu chọn đáp án mà thẻ không vẽ được.

### Ví dụ: note type Phrasal Verbs

Giả sử bạn có note type riêng **Phrasal Verbs** với các field Phrasal (*give up*), Meaning (*to stop
doing something*), Example (*She ___ smoking last year.*) và Family (*give in · give out · give
away*). Bốn loại thẻ của nó nhận các vai trò sau:

| Loại thẻ | Hỏi gì | Vai trò | Vì sao |
|---|---|---|---|
| Meaning → Phrasal (typed) | nghĩa; bạn gõ *give up* | Truth | bạn phải tự nói ra đáp án, nên thẻ này cho biết bạn thật sự biết nó tới đâu |
| Example sentence | câu có chỗ trống; bạn nói phrasal verb rồi lật thẻ | Core | kiểm tra chính phrasal verb, và đại diện cho note cho tới khi thẻ gõ được học |
| Same verb, other particles | *give in*, *give out*, *give away*: mỗi cái nghĩa là gì? | Relation | chỉ có ích khi chính *give up* đã vững; sớm hơn thì nó tranh chỗ với *give up* |
| Listening (hands-free) | âm thanh của *give up*, học với Auto Flip | Không dùng | Auto Flip chấm Good theo đồng hồ, nên nó không nói gì về việc nhớ ra |

Đây là những gì bạn thấy với note *give up*, theo ngưỡng mặc định. Thẻ gõ được ôn đúng ngày đến hạn
mỗi lần (nên R là 0.90 khi nó hiện ra), đường cong quên là đường thoải ở trên (decay khoảng 0.15), và
các giá trị stability chỉ là ví dụ: của bạn tùy vào câu trả lời của bạn.

| Ngày | Thẻ gõ lúc hiện ra | Giai đoạn | Dạng | Thẻ quan hệ |
|---|---|---|---|---|
| 1 | thẻ mới | meaning | choice | bị khóa (tạm ngưng) ở lượt kiểm tra đầu tiên |
| 4 | S = 3 ngày, R = 0.90 | meaning | produce | bị khóa |
| 12 | S = 8 ngày, R = 0.90 | usage | produce | bị khóa |
| 31 | S = 19 ngày, R = 0.90 | usage | produce | mở khóa ngay sau khi bạn trả lời |
| 76 | S = 45 ngày, R = 0.90 | transfer | produce | một thẻ bình thường |
| 316, sau 8 tháng vắng | S = 60 ngày, R = 0.78 | usage | cued | bị giữ lại trong ngày |

- **Ngày 1.** Mọi thứ đều mới. Thẻ gõ hỏi theo dạng *choice*, và một template có đọc dạng câu hỏi sẽ
  hiện bốn lựa chọn (nếu chỉ đánh dấu cued và produce, nó sẽ là *cued*: chữ cái đầu). Thẻ quan hệ là
  thẻ mới và note chưa vững, nên ở lượt kiểm tra đầu tiên nó bị tạm ngưng và đánh dấu là đã khóa: bạn
  không bao giờ thấy nó.
- **Ngày 4.** Stability mới 3 ngày, dưới mức 4 ngày mà *usage* cần, nên giai đoạn vẫn là *meaning*.
  Bạn ôn đúng hạn (R = 0.90), nên dạng câu hỏi là *produce*: không có gợi ý. Nếu bạn trễ một ngày, R
  sẽ là 0.88 và dạng câu hỏi là *cued*.
- **Ngày 12.** S = 8 ngày và R = 0.90, cao hơn mức 83% cần để lên giai đoạn (80% cộng biên độ 3
  điểm): *usage*. Một template có đọc giai đoạn giờ hiện câu ví dụ thay cho định nghĩa.
- **Ngày 31.** Vẫn là *usage*: S = 19 ngày dưới mức 21 ngày của *transfer*. Bạn trả lời, FSRS tăng S
  lên 45 ngày, và lượt kiểm tra ngay sau đó thấy S = 45 và R gần 1.00: note đã vững. Thẻ quan hệ được
  bỏ tạm ngưng, đánh dấu là đã mở khóa và dời lên đầu hàng thẻ mới. Nó xuất hiện ở phiên học tiếp
  theo: ngay hôm nay nếu giới hạn thẻ mới mỗi ngày của bạn còn chỗ, không thì ngày mai. Nếu hôm nay đã
  mở khóa đủ 10 note, nó chờ lượt kiểm tra ngày mai.
- **Ngày 76.** S = 45 ngày và R = 0.90, cao hơn mức 88% cần để lên *transfer*. Bạn trả lời và S tăng
  lên 60 ngày.
- **Ngày 316, sau 8 tháng vắng.** S vẫn là 60 ngày, nhưng R đã giảm xuống 0.78. *Transfer* cần 82%
  để giữ (85% trừ biên độ), *usage* cần 77%, nên giai đoạn tụt về *usage*. Từ 75% tới dưới 90% dạng
  câu hỏi là *cued*: chữ cái đầu được hiện ra. Note đang dưới 80%, nên thẻ quan hệ của nó, nếu đến
  hạn hôm nay, bị ẩn tới ngày mai. Nhớ ra thẻ gõ thì R quay về gần 1.00: ngày mai thẻ quan hệ trở lại.
  Trả lời Again thì thẻ gõ phải học lại, ở *meaning* với dạng *choice*, và thẻ quan hệ chờ tới khi bạn
  nhớ ra thẻ gõ lần nữa.
- **Sau trọn một năm vắng** (S = 60 ngày), R sẽ là 0.74: *meaning* và *choice*, một khởi đầu lại nhẹ
  nhàng (hoặc *cued*, nếu choice không được đánh dấu).

Thẻ *Example sentence* leo lên các giai đoạn y như vậy theo con số của riêng nó, và template của nó có
thể hiện định nghĩa cạnh chỗ trống ở *meaning* rồi bỏ đi ở *usage*.

### Một template đổi gợi ý theo dạng câu hỏi

Mặt trước của *Meaning → Phrasal (typed)*. Nó đọc dạng câu hỏi và hiện các lựa chọn, một chữ cái đầu
hoặc không gì cả. Các lựa chọn lấy từ chính field Family của note; đó là lựa chọn của template, Omnia
không bao giờ đọc field này.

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

Khi Memory Stages tắt, hoặc trong màn hình xem trước, `window.omniaMastery` không tồn tại và thẻ vẫn
là thẻ gõ bình thường như xưa nay.

## Hỏi mà không cần sửa template (khung hỏi đáp)

Giai đoạn và dạng câu hỏi chỉ thay đổi những gì bạn thấy khi card template có đọc chúng, và viết
template đó mới là phần khó. Khung hỏi đáp làm việc đó giúp bạn: Memory Stages vẽ câu hỏi trong một
khung ở cuối vùng thẻ, ở mặt câu hỏi, bên ngoài thẻ của bạn. Thẻ của bạn trông y như hôm nay; khung nổi
phía trên phần cuối thẻ, ở cả giao diện sáng lẫn tối, và một thẻ dài được chừa thêm một chút chỗ ở cuối
để bạn vẫn cuộn được những dòng cuối lên trên khung.

### Chọn các field

Trong cài đặt, chọn note type, rồi trong **Khung hỏi đáp**:

| Cài đặt | Chọn gì | Nếu để (không chọn) |
|---|---|---|
| **Field đáp án** | field bạn cần nhớ ra | note type này không có khung |
| **Field gợi ý** | một gợi ý: bản dịch, định nghĩa | các chữ cái đầu của đáp án, *give up* → *g___ u_* |
| **Cách trả lời** | **Type** (gõ), hoặc **Say** (nói) cho những đáp án bạn nói to | Type |
| **Field cụm từ gợi ý** | các cụm từ chính của một đáp án dài cả câu | field gợi ý làm gợi ý |
| **Field lựa chọn** | các lựa chọn sai do bạn tự viết | đáp án của các note khác |
| **Field nhóm** | field chia note thành nhóm: một phần, một bài | mọi note như nhau |
| **Field phân biệt** | field mà không lựa chọn sai nào được trùng: một chủ đề | không loại gì |
| **Hiện khung hỏi đáp** | bật (ngay khi đã chọn field đáp án) | |

Cạnh mỗi card template, cột **Khung** bật hoặc tắt khung cho loại thẻ đó. Mặc định nó bật cho các
loại thẻ Truth và Core, tắt cho Relation và Không dùng; cho tới khi bạn tự nhấn một công tắc, nó đi
theo vai trò bạn gán cho loại thẻ.

### Bạn thấy gì

- **choice**: đáp án và ba lựa chọn sai dưới dạng nút (mỗi nút một dòng khi chúng là câu). Nhấn một
  nút: nó chuyển xanh nếu đúng, đỏ nếu
  sai kèm nút đúng chuyển xanh, đáp án được hiện ra, và khoảng một giây sau thẻ lật sang. Thẻ được
  chấm theo cú nhấn của bạn: đúng là Good (Hard nếu mất lâu hơn **Trả lời chậm khi quá**), sai là
  Again, bất kể nút nào được nhấn sau đó, kể cả nút của Auto Flip.
- **cued**: *Gợi ý* và gợi ý, kèm nút **Xem đáp án**. Nhớ ra đáp án, lật thẻ và tự chấm như bình
  thường (hoặc để Auto Flip làm). Không có gì được đo.
- **produce**: một ô gõ. Gõ đáp án rồi nhấn Enter (hoặc **Kiểm tra**). Chữ hoa, khoảng trắng và dấu
  câu không quan trọng: *Give Up!* là *give up*. Chính tả thì có: gõ sai một chữ là sai, trong khi
  Typing Accuracy sẽ chấm Hard cho một lần suýt đúng. Một field chứa nhiều cách viết ngăn cách bằng
  dấu chấm phẩy (*colour; color*) chấp nhận bất kỳ cách nào; dấu phẩy không ngăn cách các cách viết,
  nên *Yes, please* và *1,000* đều là một đáp án. Không biết? Nhấn Enter khi ô trống: đáp án được hiện
  ra và thẻ bị chấm Again. Ô chuyển xanh hoặc đỏ, đáp án được hiện, thẻ lật sang, và được chấm giống
  như dạng choice.

Thẻ có mặt trước đã có ô gõ của chính Anki thì không nhận ô thứ hai: khi đến lượt produce, không có gì
được vẽ, và Typing Accuracy chấm những gì bạn gõ trong ô của Anki. Gợi ý và các lựa chọn vẫn được vẽ
cho nó ở các dạng khác; khi ô của Anki hỏi cùng field với field đáp án, một cú nhấn vào lựa chọn cũng
điền luôn vào ô đó, để mặt đáp án so sánh đúng thứ bạn đã chọn.

Một loại thẻ có template đã tự chạy bài kiểm tra và tự báo điểm (ví dụ thẻ *wordweb* của
AnkiVocabulary) không bao giờ nhận khung: nó sẽ hỏi hai lần.

**Với Auto Flip.** Khi một câu chọn đáp án hay một ô gõ đang chờ bạn, Auto Flip không lật thẻ: thẻ lật
khi bạn trả lời, rồi Auto Flip tính giờ mặt đáp án như thường, chấm theo câu trả lời của bạn. Một gợi
ý (cued) thì không chờ: Auto Flip lật thẻ theo đồng hồ của nó, như khi không có khung. Đáp án nói
có quy tắc riêng: xem *Đáp án nói to* bên dưới.

### Gợi ý và các lựa chọn

- **Gợi ý không bao giờ để lộ đáp án.** Nếu field gợi ý chứa đáp án, ở bất kỳ dạng nào, phần đó được
  che theo cùng cách với chữ cái đầu: *she gave up smoking* thành *she g___ u_ smoking*.
- **Tự viết lựa chọn sai.** Đặt chúng vào một field theo một trong ba cách: trên một dòng, ngăn cách
  bằng hai vạch (`give in || give out || take up`), mỗi lựa chọn một dòng, hoặc dạng JSON có danh sách
  `options`. Đáp án có thể nằm trong danh sách; nó sẽ được bỏ ra. Nếu ít hơn ba, phần còn lại lấy từ
  các note khác.
- **Không có field lựa chọn**, các lựa chọn sai là đáp án của các note khác cùng note type, dễ nhầm
  nhất trước: cùng chữ cái đầu, cùng số từ, độ dài tương tự. Các lựa chọn và thứ tự của chúng giữ
  nguyên khi thẻ đang hiện và thay đổi giữa các lượt ôn. Note type có ít hơn bốn note có đáp án thì
  không dựng được câu chọn đáp án, và thẻ được hỏi bằng gợi ý thay vào.
- Khung tôn trọng **Dạng câu hỏi thẻ hiển thị được**: dạng bạn bỏ chọn không bao giờ được vẽ.

### Đáp án nói to (Cách trả lời: Say)

Có những đáp án bạn luyện bằng cách nói to: câu trả lời phỏng vấn, một bài nói ngắn, một định nghĩa
bạn phải giải thích được. Với chúng, đặt **Cách trả lời** là **Say**. Hai dạng câu hỏi thay đổi;
choice giữ nguyên.

- **produce: nói ra.** Không có ô gõ. Khung ghi *Nói to câu trả lời, rồi xem đáp án*, kèm nút
  **Xem đáp án**. Không có gì được đo: thẻ nhận nút bạn bấm ở mặt đáp án, hoặc Good của Auto Flip.
- **cued: nói ra, rồi tự đánh dấu.** Khung hiện gợi ý (thường là chính đáp án với các cụm từ chính bị
  che, xem mục kế tiếp) và nút **Xem các phần còn thiếu**. Nói to cả câu trả lời, rồi bấm nút đó: toàn
  bộ đáp án hiện ra, kèm mỗi cụm bị che một ô đã được chọn. Bỏ chọn những cụm bạn chưa nói được, rồi
  bấm **Xong**. Khoảng một giây sau thẻ lật sang và được chấm theo đánh dấu của bạn, giống dạng
  choice: giữ chọn cả là Good (Hard nếu bạn nói lâu hơn **Trả lời chậm khi quá**), giữ một phần là
  Hard, không giữ ô nào là Again. Nếu đáp án không có cụm nào bị che, chỉ có
  một ô, *Tôi đã nói được*: bỏ chọn nó nếu bạn không nói được câu trả lời.

Với **Say**, dấu chấm phẩy hay dấu gạch chéo có khoảng trắng nằm trong một câu chỉ là dấu câu: đáp
án chỉ được đọc thành nhiều cách viết khi mọi phần đều không quá bốn từ (*look forward to it / can't
wait*).

**Với Auto Flip.** Tùy chế độ của nó:

- **Semi-auto**: bạn tự lật mặt câu hỏi, nên thẻ cued hỏi bạn đánh dấu, và Auto Flip chờ bạn. Sau
  **Xong**, mặt đáp án được tính giờ và chấm như thường, theo đánh dấu của bạn.
- **Auto**: Auto Flip tự lật mặt câu hỏi, nên thẻ cued được hỏi kiểu rảnh tay: gợi ý, khoảng dừng
  của Auto Flip, rồi đáp án, và không có gì được đo. Muốn tự đánh dấu, hãy chuyển Auto Flip sang
  Semi-auto, hoặc tạm dừng nó (Ctrl+J).

### Gợi ý bằng cụm từ chính

Chữ cái đầu không phải là gợi ý cho một đáp án dài cả câu. Hãy chọn một **Field cụm từ gợi ý** liệt
kê các cụm mà một câu trả lời tốt phải có, viết như field lựa chọn (`two weeks || cutting the scope`,
mỗi dòng một cụm, hoặc JSON). Ở thẻ cued, gợi ý khi đó là chính đáp án với đúng các cụm đó bị che:

> *We shipped it in t__ w____ by c______ t__ s____ early.*

Bạn vừa nói cả câu vừa nhớ ra những chữ còn thiếu. Một cụm được tìm thấy ở bất kỳ dạng nào (cụm
*give up* cũng che được *gave up*); cụm không có trong đáp án thì bỏ qua. Note không tìm thấy cụm
nào thì dùng field gợi ý, rồi tới chữ cái đầu. Cách này dùng được với cả hai cách trả lời; với
**Say**, các cụm bị che cũng là những ô bạn đánh dấu.

### Lựa chọn sai lấy từ đâu (field nhóm / field phân biệt)

Khi không có lựa chọn viết sẵn, dạng choice mượn đáp án của các note khác. Hai field không bắt buộc
giúp nhắm việc mượn đó:

- **Field nhóm** (một phần, một bài): note cùng nhóm được dùng trước, để các lựa chọn sai trông giống
  đáp án. Nhóm có quá ít note thì note khác bù vào.
- **Field phân biệt** (một chủ đề, chính câu hỏi): đáp án của note có cùng giá trị không bao giờ bị
  đưa ra làm lựa chọn sai. Dùng nó khi nhiều note trả lời cùng một câu hỏi: đáp án của chúng đều
  đúng, và đưa một cái ra làm "sai" sẽ dạy bạn điều sai.

Note để trống field này không thuộc nhóm nào và không loại gì ra. Hai field không được là cùng một
field. Khi đáp án là một câu (từ bốn từ trở lên), lựa chọn sai dễ nhầm nhất là những câu có số từ
tương tự, bất kể bắt đầu bằng chữ gì.

### Ví dụ: Phrasal Verbs

Với note type trong ví dụ ở trên, chọn **Phrasal** làm field đáp án và **Meaning (vi)** làm field gợi
ý. Field lựa chọn là tùy chọn: để (không chọn) thì các lựa chọn sai lấy từ các phrasal verb khác của
bạn, hoặc trỏ nó tới một field chứa `give in || give out || take up`. Tắt công tắc **Khung** cho
*Listening*, thẻ bạn học rảnh tay.

Với *give up*, bạn sẽ thấy trên thẻ *Meaning → Phrasal*: bốn nút vào ngày 1 (*give in*, *give out*,
*give away*, *give up*); *Gợi ý: từ bỏ* sau một kỳ nghỉ dài; một ô gõ khi bạn đã biết rõ. Nếu thẻ đó
đã có ô gõ của Anki, những ngày produce sẽ dùng ô của Anki.

### Khi nào không nên dùng

Một note type có template đã đọc dạng câu hỏi và tự vẽ các lựa chọn, như mẫu AnkiVocabulary, không
nên nhận thêm một câu hỏi thứ hai: để field đáp án của nó ở (không chọn), hoặc bỏ chọn **Hiện khung
hỏi đáp**.

## Phần kiểm tra khi bạn lưu

Khi bạn nhấn **Save** (Lưu), mọi note type trong danh sách đều được kiểm tra. Nếu một note type bạn
vừa thêm hoặc vừa đổi từ khi mở trang trông chưa đúng, các vấn đề của nó được liệt kê phía trên thanh
Lưu và bạn chọn:
**Vẫn lưu** giữ nguyên cài đặt như bạn đặt, **Quay lại sửa** để bạn sửa chúng. Vấn đề của những note
type bạn không đổi được liệt kê bên dưới, chỉ để bạn biết, và tự chúng không bao giờ chặn việc lưu.
Cùng danh sách đó được hiện dưới các field của mỗi note type, ở mục **Kiểm tra note type này**, và
cập nhật ngay khi bạn thay đổi.

| Được liệt kê | Vì sao quan trọng |
|---|---|
| không loại thẻ nào là Truth hay Core | độ vững của note không đọc được từ đâu |
| một loại thẻ Truth không có ô gõ, Auto Flip chấm deck của nó, và khung không được vẽ trên nó | đồng hồ chấm Good, điều đó không nói gì về việc nhớ ra |
| một loại thẻ Relation hỏi đáp án giống hệt một thẻ Truth hay Core | nó thật ra là thẻ chính; bị khóa, nó sẽ giấu đi chính thẻ giúp note trở nên vững |
| field đáp án không có trong note type, hoặc trống ở hơn 20% số note đã kiểm tra | những thẻ đó không có khung |
| field lựa chọn không đọc được ở hơn 20% số note có điền nó | các lựa chọn sai quay về dùng đáp án của note khác |
| field gợi ý chính là field đáp án | gợi ý sẽ là đáp án, nên chữ cái đầu được hiện thay |
| khung đang bật cho một note type cloze | mỗi thẻ cloze che một phần khác nhau của cùng một field, điều mà một field đáp án không chứa được |
| khung đang bật cho một loại thẻ có template tự chạy bài kiểm tra | khung không được vẽ trên nó |
| field cụm từ gợi ý không có trong note type, hoặc không cụm nào của nó có trong đáp án ở hơn 20% số note có điền nó | những thẻ đó lấy field gợi ý hoặc chữ cái đầu làm gợi ý |
| field nhóm hoặc field phân biệt không có trong note type | nó không phân nhóm gì cả |
| field nhóm cũng là field phân biệt | nhóm sẽ không bao giờ được dùng |
| đáp án được nói to, và Auto Flip ở chế độ Auto tự lật mặt câu hỏi của một loại thẻ có khung | trong lúc đó, thẻ cued được hỏi kiểu rảnh tay và không có gì đo nó |

Các field được kiểm tra trên một mẫu tối đa 300 note của note type.

## Dành cho người viết template

**Những cái tên template dùng vẫn giữ tên gốc của tính năng.** Tính năng tên là Memory Stages trong
cài đặt, nhưng mọi thứ một template hay bộ sưu tập lưu lại vẫn ghi *word_mastery* hoặc *mastery*: đối
tượng **window.omniaMastery**, sự kiện **omnia:mastery**, tiền tố thông điệp **omnia:word_mastery:**,
các khóa như **word_stage**, mục cài đặt *word_mastery*, và các dấu Omnia để lại trên thẻ. Có thể có
thêm khóa mới trong đối tượng (như *format_wanted* đã được thêm); không khóa nào bị đổi tên hay bị bỏ.
Chúng nằm trong template và bộ sưu tập của bạn, được đồng bộ sang các thiết bị khác, và không được
nâng cấp cùng add-on, nên chúng không bao giờ thay đổi: một template viết theo chúng sẽ luôn chạy.

Memory Stages đưa cho template một đối tượng JavaScript tên **window.omniaMastery** ở cả mặt câu hỏi
lẫn mặt đáp án. Nó được đặt trước khi các script riêng của template chạy, nên cứ đọc thẳng nó. Memory
Stages cũng phát một sự kiện của document tên **omnia:mastery** với phần detail là chính đối tượng đó;
lúc script của bạn chạy thì sự kiện đã phát xong rồi, nên đọc đối tượng mới là cách chạy được. Đối
tượng không tồn tại trong trình sửa thẻ, màn hình xem trước và khi Memory Stages tắt; hãy cho template
của bạn một phương án dự phòng cho trường hợp đó.

| Khóa | Giá trị |
|---|---|
| card_id | id của thẻ đang hiện; gửi lại kèm điểm số (xem bên dưới) |
| stage | "meaning", "usage" hoặc "transfer" (của thẻ đang hiện) |
| stage_index | 0, 1 hoặc 2 |
| retrievability | khả năng nhớ ra thẻ ngay lúc này, 0 tới 1 |
| stability_days | stability của thẻ, tính bằng ngày |
| format | "choice", "cued" hoặc "produce": dạng cần hiện, luôn là một dạng đã đánh dấu ở *Dạng câu hỏi thẻ hiển thị được* |
| word_stage | giai đoạn của note: theo thẻ truth, hoặc thẻ core yếu nhất trước khi thẻ truth được ôn |
| word_retrievability | khả năng nhớ ra note ngay lúc này |
| truth_stage | giai đoạn của thẻ truth, hoặc null khi chưa thẻ truth nào được ôn |
| truth_retrievability | khả năng nhớ ra thẻ truth ngay lúc này, hoặc null |
| auto_flip_active | true khi Auto Flip đang chạy và sẽ chấm thẻ này theo đồng hồ |
| reps | bạn đã trả lời thẻ này bao nhiêu lần trước đây (0 ở lần đầu bạn thấy nó) |
| lapses | bạn đã quên thẻ này bao nhiêu lần (trả lời Again trong một lượt ôn) |
| format_wanted | dạng mà riêng khả năng nhớ ra gợi ý; chỉ khác format khi thẻ không hiển thị được dạng đó |

Một thẻ quan hệ hỏi một trong nhiều mục (đồng nghĩa, trái nghĩa) có thể dùng **reps** để chọn mục
nào: lần hiện đầu tiên hỏi cặp gần nhất, lần tiếp theo hỏi cặp kế tiếp, và cứ thế. Khác với ngày
tháng, con số này tăng mỗi lần thẻ được hiện, kể cả hai lần trong một ngày.

Để báo kết quả bài kiểm tra của chính template, gửi thông điệp bridge
**omnia:word_mastery:score:CORRECT:TOTAL:MILLISECONDS:CARD_ID** qua hàm pycmd của Anki, trong đó
CARD_ID là card_id ở trên. Ví dụ, đúng 3 trên 4 trong 5,2 giây trên thẻ 1234 là
omnia:word_mastery:score:3:4:5200:1234. Có thể bỏ id thẻ đi, nhưng có nó thì một điểm số không bao giờ
bị tính cho nhầm thẻ. Kiểm tra pycmd có tồn tại không trước khi gọi: không phải chỗ nào vẽ thẻ cũng có
nó. Card Layout và màn hình xem trước cũng có, nhưng điểm gửi từ đó bị bỏ qua; chỉ thẻ trong màn hình
ôn mới được chấm. Thẻ khi đó được chấm:

| Kết quả | Điểm |
|---|---|
| đúng hết | Good, hoặc Hard nếu mất lâu hơn **Trả lời chậm khi quá** (60 giây) |
| đúng một phần | Hard |
| sai hết | Again |

Điểm áp dụng cho nút trả lời được nhấn tiếp theo, bất kể nút nào, kể cả của Auto Flip. Một lần báo
điểm bị quên khi thẻ tiếp theo hiện ra, và thẻ không có lần báo điểm nào được chấm như thường. Nếu
Display Interval đang bật, nhãn của nó cập nhật theo điểm được báo.

Thời gian được tính từ lúc thẻ hiện ra, gồm cả phần âm thanh của nó. Mặc định thành 60 giây vì một
bài kiểm tra có nhiều chỗ trống, có chỗ nhiều đáp án đúng, mất nhiều thời gian hơn một cú nhấn; giá
trị bạn đã lưu trước đó được giữ nguyên.

Điểm được báo kết hợp với các tính năng chấm điểm khác của Omnia thế nào:

- Nó thay cho mọi nút được nhấn, kể cả Again và Easy, và cả điểm Good của Auto Flip.
- **Typing Accuracy** đo ô gõ của chính Anki. Nếu một thẻ có cả điểm được báo lẫn câu trả lời gõ,
  điểm được báo thắng.
- **Overdue Guard** để nguyên điểm được báo, dù thẻ trễ bao lâu; nó chỉ hạ những điểm không do đo
  đạc.
- Nhấn phím trả lời khi câu hỏi còn đang hiện thì không chấm gì, và giữ nguyên lần báo điểm cho câu
  trả lời thật.

Hướng dẫn của mẫu AnkiVocabulary (*Mẫu & cách học*) có bức tranh đầy đủ cho ba thẻ của nó, từng thẻ
một.

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Không có gì bị khóa cả | Kiểm tra note type có trong danh sách và các template quan hệ của nó được đặt là Relation, và Memory Stages đang bật trong cài đặt của Omnia (dòng của nó ở trang tổng quan cho biết điều đó). Thẻ quan hệ bạn tự tạm ngưng, hoặc thẻ bạn đã học rồi, không bao giờ bị khóa. |
| Quá nhiều hoặc quá ít thẻ quan hệ được mở khóa | Giảm hoặc tăng **Số từ mở khóa mỗi ngày**, hoặc hai ngưỡng **Mở khóa thẻ quan hệ: …**. Nhớ rằng độ vững của note lấy từ thẻ truth: nếu thẻ đó còn mới, thẻ core yếu nhất sẽ quyết định thay. |
| Một note cứ ở "meaning" dù bạn đã biết nó | Xem thẻ truth của nó trong Browser: nếu gần đây bạn trả lời sai, nó vẫn đang relearning, hoặc stability của nó vẫn còn thấp. Những thẻ rảnh tay được Auto Flip chấm điểm không được tính khi đã có một thẻ truth được ôn. |
| Những thẻ bạn tưởng có hôm nay lại không thấy | Chúng bị giữ lại vì hôm nay note đang lung lay; ngày mai chúng quay lại. *Browser → tìm "is:buried"* liệt kê chúng. |
| Một thẻ quan hệ đã mở khóa mà mãi không xuất hiện | Kiểm tra **Card vừa mở được học trước** đang bật. Giới hạn thẻ mới mỗi ngày của bạn vẫn áp dụng, nên các thẻ vừa mở khóa chia nó với những thẻ mới khác ở đầu hàng. Nếu thẻ quan hệ nằm trong subdeck riêng, tùy chọn deck *New card gather order* quyết định subdeck nào được lấy trước: với "Deck", một subdeck ở dưới danh sách chỉ tới lượt sau các subdeck phía trên, bất kể vị trí của thẻ. |
| Template lúc nào cũng hiện cùng một thứ | Template cần đọc window.omniaMastery; kiểm tra **Báo giai đoạn cho card template** đang bật và bạn đang ở màn hình ôn, không phải màn hình xem trước. Template không bao giờ đọc nó thì không sai: nó chỉ trông y như trước. |
| Một thẻ đang bị khóa cần được học ngay | Bỏ tạm ngưng nó trong Browser như thường. Memory Stages không tạm ngưng nó lại. |
| Khung hỏi đáp không xuất hiện | Kiểm tra note type đã được chọn, đã chọn một **Field đáp án** và **Hiện khung hỏi đáp** đang bật, công tắc **Khung** của loại thẻ đang bật, và field đáp án của note này không trống. Thẻ có ô gõ của chính Anki không hiện khung khi đến lượt produce. Khung không được vẽ trong màn hình xem trước hay trình sửa thẻ. |
| Khung hỏi bằng gợi ý thay vì chọn đáp án | Thẻ này không có đủ ba lựa chọn sai: viết vài lựa chọn vào một **Field lựa chọn**, hoặc thêm note vào note type. |
| Một câu trả lời gõ bị chấm sai dù đúng | Chỉ phần chữ của field đáp án (và các cách viết trong đó ngăn cách bằng dấu chấm phẩy) được chấp nhận, đúng chính xác; hãy thêm cách viết kia vào field, ngăn cách bằng `;`. |
| Thẻ cued nói to không có phần nào để đánh dấu | Auto Flip ở chế độ Auto đang tự lật mặt câu hỏi của thẻ đó, nên thẻ được hỏi kiểu rảnh tay. Chuyển Auto Flip sang Semi-auto, hoặc tạm dừng nó (Ctrl+J), để tự đánh dấu. |
| Gợi ý hiện chữ cái đầu thay vì che các cụm từ chính | Không cụm nào được liệt kê của note có trong đáp án: kiểm tra chính tả trong **Field cụm từ gợi ý**. |
| Lưu thì hiện một danh sách vấn đề | Đọc từng dòng; **Quay lại sửa** để sửa, hoặc **Vẫn lưu** nếu đó đúng là điều bạn muốn. |
