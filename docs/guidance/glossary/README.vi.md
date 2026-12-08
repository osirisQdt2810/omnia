# Thuật ngữ

Các từ mà hướng dẫn của Omnia dùng, mỗi từ giải thích một lần. Các tab bắt đầu bằng **Anki** là
thuật ngữ của chính Anki; các tab bắt đầu bằng **Omnia** là những gì Omnia thêm vào. Một từ có liên
kết trong bất kỳ hướng dẫn nào sẽ mở mục của nó ở đây.

Mỗi thuật ngữ nói **Là gì**, có hình minh họa khi hình giúp hiểu rõ hơn, và kết thúc bằng một
**Ví dụ**. Phần lớn ví dụ theo cùng một thẻ: bạn nhấn Good ngày 1/11, FSRS xếp lịch 10 ngày (đến hạn
11/11), và bạn mở lại nó ngày 31/12, trễ 50 ngày.

## Anki · Note và thẻ

### Note

**Là gì**

Một điều bạn học, lưu thành một bộ [field](#field). Anki tạo một hay nhiều [thẻ](#thẻ) từ mỗi note.

**Ví dụ**

Từ *reluctant*, cùng nghĩa *unwilling and hesitant*, là một note.

### Note type

**Là gì**

Khuôn của một note: nó có những [field](#field) nào, và những [card template](#card-template) nào
biến nó thành thẻ. *Basic* và *Cloze* có sẵn trong Anki; Sample Library cài thêm các note type làm
sẵn. Nhiều cài đặt của Omnia được chọn theo note type.

**Ví dụ**

*Basic* có hai field **Front** và **Back**. Trong Anki: *Tools → Manage Note Types*.

### Field

**Là gì**

Một phần có tên của note, như **Front**, **Back** hay **KeyPhrases**. Thẻ hiện một field ở chỗ
template của nó gọi tên.

![Cửa sổ Add: các field của một note, Front, Back và KeyPhrases, mỗi field một ô](images/11-key-phrases-field.png)

**Ví dụ**

`{{Back}}` trong template hiện field Back: *unwilling and hesitant*.

### Card template

**Là gì**

Trang mà Anki vẽ cho một thẻ, cả mặt trước và mặt sau: HTML với tên field trong cặp ngoặc nhọn kép.
Mỗi template của một note type tạo một thẻ cho mỗi note.

**Ví dụ**

Template mặt trước `{{Front}}` hiện *reluctant*. Trong Anki: **Browse** → một thẻ → **Cards…**.

### Thẻ

**Là gì**

Một câu hỏi Anki hỏi bạn, tạo từ một note bằng một card template của nó. Đó là thứ bạn ôn và chấm
điểm.

**Ví dụ**

Một note có note type gồm hai template, từ → nghĩa và nghĩa → từ, sẽ cho hai thẻ.

### Ô gõ

**Là gì**

Phần `{{type:Back}}` trong card template (thay Back bằng tên field bất kỳ). Anki vẽ nó thành một ô
nhập chữ ở mặt trước; ở mặt sau, Anki so từng chữ bạn gõ với field đó. Typing Accuracy chỉ chấm
những thẻ có ô gõ ở template mặt trước.

![Mặt trước của thẻ: câu hỏi, và ô gõ bên dưới với vài chữ đã gõ](images/01-typing-box.png)

**Ví dụ**

Thẻ hỏi *to make someone extremely interested*; bạn gõ *fasci…* vào ô.

## Anki · Ôn tập

### Nút chấm điểm

**Là gì**

**Again**, **Hard**, **Good** và **Easy**: bốn nút dưới mặt sau của thẻ. Again nghĩa là bạn quên;
ba nút còn lại là bạn nhớ, dễ hay khó tùy nút. Anki gọi nút kết thúc một lượt ôn là *ease* của nó
(1 là Again, đến 4 là Easy), và xếp lịch cho thẻ theo đó.

**Ví dụ**

Ngày 1/11 bạn nhớ thẻ khá dễ và nhấn **Good**.

### Interval

**Là gì**

Khoảng Anki chờ trước khi hiện lại một thẻ: thời gian từ lượt ôn này tới lượt sau. Good ở một thẻ
bạn đã thuộc cho interval dài; Again cho interval ngắn.

![Browser: ngày Due và Interval của từng thẻ, 10 ngày cho hai thẻ đã ôn](images/04-browser.png)

**Ví dụ**

Good ngày 1/11, và FSRS xếp lịch 10 ngày: interval là 10 ngày.

### Đến hạn và quá hạn

**Là gì**

Một thẻ đến hạn vào ngày interval của nó hết, và quá hạn khi bạn ôn nó muộn hơn ngày đó, chẳng hạn
sau một thời gian nghỉ. Overdue Guard chỉ coi thẻ là quá hạn khi nó trễ một phần lớn so với interval
và trễ ít nhất vài ngày (**Trễ ít nhất** và **Và trễ ít nhất** trong trang của nó). Thẻ bạn chưa
từng ôn, thẻ mới hay đang học, không bao giờ quá hạn.

![Cột Due của Browser: một thẻ đến hạn hôm nay, một thẻ đến hạn từ vài tuần trước (quá hạn), một thẻ mới](images/04-browser.png)

**Ví dụ**

Thẻ đến hạn ngày 11/11. Mở ngày 31/12, nó trễ 50 ngày: gấp 5 lần interval 10 ngày, nên Overdue
Guard coi nó là quá hạn.

### Interval cũ

**Là gì**

[Interval](#interval) mà thẻ nhận ở lượt ôn gần nhất: con số FSRS đã xếp lịch lúc đó. Bạn xem nó ở
*Card info* và ở cột **Interval** của **Browse**, không phải trên các nút chấm điểm.

![Card info: Latest Review, Due và Interval 10 ngày, rồi Stability và Retrievability](images/05-card-info.png)

**Ví dụ**

Good ngày 1/11 xếp lịch 10 ngày, nên interval cũ là 10 ngày, dù bạn mở thẻ trễ bao lâu.

### Interval mới

**Là gì**

Thời gian mỗi [nút chấm điểm](#nút-chấm-điểm) sẽ xếp lịch nếu bạn nhấn nó bây giờ: những con số nhỏ
trên **Again**, **Hard**, **Good** và **Easy**. FSRS tính chúng từ trí nhớ của thẻ, có tính cả số
ngày trễ.

![Một thẻ 10 ngày được mở đúng ngày đến hạn: Again <10m, Hard 19d, Good 24d, Easy 1.1mo](images/06-new-interval.png)

**Ví dụ**

Mở ngày 31/12, trễ 50 ngày, thẻ hiện Hard *1mo* trên nút của nó.

### Thưởng ôn trễ

**Là gì**

Vì sao một thẻ trễ mà bạn vẫn nhớ lại nhận [interval mới](#interval-mới) dài: nhớ được sau một
khoảng dài cho thấy trí nhớ bền hơn FSRS tưởng, và FSRS tăng stability nhiều nhất khi khả năng nhớ
thấp nhất.

![Một thẻ 10 ngày được mở khi trễ 50 ngày: Hard 1mo, Good 1.4mo, Easy 2.3mo](images/07-late-bonus.png)

**Ví dụ**

Vào ngày đến hạn, thẻ 10 ngày sẽ hiện Hard *19d*. Bạn vẫn nhớ nó vào 31/12, trễ 50 ngày: Hard hiện
*1mo*.

### FSRS, stability và retrievability

**Là gì**

FSRS là bộ xếp lịch Anki có trong *Deck options → FSRS*. Nó giữ hai con số cho mỗi thẻ:
**stability**, trí nhớ giữ được bao nhiêu ngày, và **retrievability**, khả năng bạn nhớ ra thẻ hôm
nay. Memory Stages và Cultivation đọc hai con số này.

![Card info: Stability 10 ngày và Retrievability 64%](images/05-card-info.png)

**Ví dụ**

Ngày 31/12, stability của thẻ là 10 ngày, và retrievability đã giảm còn 64%.

### Filtered deck

**Là gì**

Một deck mượn thẻ từ các deck khác của bạn trong một thời gian, theo một phép tìm kiếm: *Custom
Study* tạo ra một deck như vậy. Mỗi thẻ về lại deck gốc khi bạn trả lời xong hẳn, hoặc khi bạn làm
trống deck đó.

**Ví dụ**

*Custom Study* → *Review forgotten cards* gom các thẻ bạn đã nhấn Again hôm nay.

### Tạm hoãn

**Là gì**

Thẻ bị tạm hoãn (suspend) vẫn được giữ nhưng không bao giờ hiện khi ôn, cho tới khi bạn bỏ tạm hoãn
(**Browse** → thẻ → **Toggle Suspend**).

**Ví dụ**

Memory Stages giữ các thẻ quan hệ của một từ ở trạng thái tạm hoãn cho tới khi từ đó đã vững.

## Omnia · Chấm điểm

### Điểm đã đo

**Là gì**

Điểm Omnia tính từ chính câu trả lời của bạn trên thẻ này, không phải từ cảm giác của bạn và không
phải từ một phỏng đoán. Nó thay cho nút bạn nhấn. Typing Accuracy (những gì bạn gõ), Voice Answer
(những gì bạn nói) và Memory Stages (bài kiểm tra của thẻ) đo điểm.

![Một câu trả lời gõ thiếu một chữ, và bảng chi tiết: đã đo Good, gõ đúng 89%](images/10-measured.vi.png)

**Ví dụ**

Bạn gõ *fasinate* thay cho *fascinate*: đúng 89% số chữ, một điểm Good đã đo. Trên thẻ quá hạn,
Overdue Guard chỉ giữ nó từ [mức tin cậy](#mức-tin-cậy), và không bao giờ đổi nó thành Again.

### Mức tin cậy

**Là gì**

Điểm số từ đó Overdue Guard giữ một [điểm đã đo](#điểm-đã-đo) trên thẻ
[quá hạn](#đến-hạn-và-quá-hạn): **Tin điểm đo được từ** trong trang của nó, mặc định 100%. Từ mức
này trở lên, Good hay Easy được giữ; dưới mức này, Good hay Easy thành Hard (Again đã đo vẫn là
Again).

![Mục Tin điểm đo được từ của Overdue Guard, ở 100%](images/09-trust-mark.vi.png)

**Ví dụ**

Ngày 31/12 bạn gõ đáp án đúng 100%: Good được giữ. Đúng 85% là dưới mức đó: Hard.

### Giới hạn Hard

**Là gì**

Thẻ [quá hạn](#đến-hạn-và-quá-hạn) được trả lời Hard chờ được bao lâu: [interval cũ](#interval-cũ)
× **Hard khi trễ chờ tối đa** (mặc định 1.2×), tối đa **…và tối đa** ngày khi bạn đặt mục đó, và
luôn ít nhất thêm một ngày so với interval cũ (kể cả khi vượt giới hạn ngày đó). Nó chỉ rút ngắn
[interval mới](#interval-mới) của Anki, và điểm vẫn là Hard.

![Các nút của một thẻ quá hạn khi bật Display Interval: Hard 1mo → 12d, Good và Easy → Hard 12d](images/08-hard-cap.png)

**Ví dụ**

Interval cũ 10 ngày × 1.2 = 12 ngày. Ngày 31/12 Hard sẽ chờ *1mo*; nút ghi *1mo → 12d*, và thẻ quay
lại sau 12 ngày.

### Force Again

**Là gì**

Bước cuối tùy chọn của Overdue Guard (**Again khi Hard vẫn chờ quá**, mặc định *Không bao giờ*):
điểm không do đo đạc thành Again khi Hard vẫn chờ lâu hơn ngần ấy ngày. Nó không bao giờ áp dụng cho
[điểm đã đo](#điểm-đã-đo).

**Ví dụ**

Đặt 7 ngày: ngày 31/12 Hard sẽ chờ *1mo*, hơn 7, nên một lần nhấn Good thành Again. Mức này so
với Hard của Anki, trước [giới hạn Hard](#giới-hạn-hard).

### Thứ tự chấm điểm

**Là gì**

Thứ tự cố định mà các tính năng chấm điểm chạy: nút của bạn, rồi Typing Accuracy, Voice Answer,
Memory Stages và Overdue Guard. Mỗi tính năng chỉ tác động lên những thẻ nó áp dụng, bắt đầu từ điểm
mà tính năng trước để lại, nên tính năng cuối cùng tác động là tính năng quyết định. Bảng đầy đủ ở
mục *Lưu ý* của [Grading Status](../grading-status/README.vi.md#lưu-ý).

**Ví dụ**

Một câu trả lời gõ được đo là Good trên thẻ quá hạn sẽ đi tiếp tới Overdue Guard, tính năng chạy
cuối cùng.

### Thẻ nói

**Là gì**

Thẻ bạn trả lời bằng cách nói thay vì gõ: template mặt trước của nó không có [ô gõ](#ô-gõ). Voice
Answer ghi lại những gì bạn nói và so với đáp án mẫu ở mặt sau.

**Ví dụ**

*Describe your morning routine.* Khi bật **Chấm thẻ nói theo độ bao phủ**, thẻ chỉ được chấm khi
note của nó liệt kê [cụm từ khóa](#cụm-từ-khóa); không nói gì thì bị chấm Again.

### Cụm từ khóa

**Là gì**

Các cụm từ mà một câu trả lời nói tốt nên có, liệt kê trong một field của note (mặc định là
**KeyPhrases**), cách nhau bằng `||` hoặc mỗi dòng một cụm. Voice Answer đánh dấu những cụm bạn đã
nói.

![Field KeyPhrases của một note nói: wake up || have breakfast || take the bus || listen to a podcast](images/11-key-phrases-field.png)

**Ví dụ**

*wake up || have breakfast || take the bus || listen to a podcast*: bốn cụm.

### Độ bao phủ

**Là gì**

Tỉ lệ [cụm từ khóa](#cụm-từ-khóa) của thẻ nói mà bạn đã nói. Khi bật **Chấm thẻ nói theo độ bao
phủ**, Voice Answer đổi nó thành điểm trên [các dải điểm](#các-dải-điểm) của nó.

![Mặt sau của một thẻ nói: những gì bạn đã nói, rồi 3/4 cụm từ khóa, mỗi cụm được đánh dấu đúng hoặc sai](images/02-key-phrases.vi.png)

**Ví dụ**

Bạn nói ba trong bốn cụm: 3/4 là 75%, Hard theo các dải mặc định.

### Các dải điểm

**Là gì**

Thanh đổi một điểm số đã đo thành điểm chấm: mỗi dải, từ Again tới Easy, phủ một khoảng điểm số, và
bạn kéo mốc giữa hai dải để dời nó. Typing Accuracy và Voice Answer mỗi tính năng có một thanh trong
trang của nó.

![Thanh Các dải điểm của Typing Accuracy: Hard dưới 0.7, Good từ 0.7, Easy từ 0.95](../typed-accuracy/images/04-easy-band.vi.png)

**Ví dụ**

Các dải mặc định của Voice Answer: dưới 50% là Again, từ 50% là Hard, từ 80% là Good, từ 95% là
Easy. 75% rơi vào Hard.

### Điểm bài kiểm tra

**Là gì**

Thứ một bài kiểm tra của Memory Stages báo lại khi bạn trả lời: bạn đúng bao nhiêu phần, trên tổng
bao nhiêu, và mất bao lâu. Nó đến từ bảng trả lời của Memory Stages, hoặc từ một card template tự
chạy bài kiểm tra và gửi điểm ([Memory Stages cho người viết template](../memory-stages/templates.vi.md)).

![Một bài kiểm tra của Memory Stages: nghĩa của từ, và bốn lựa chọn bên dưới](images/03-quiz.vi.png)

**Ví dụ**

Đúng hết → Good (Hard khi chậm), đúng một phần → Hard, sai hết → Again.

## Omnia · Model AI

### Nhà cung cấp

**Là gì**

Bên chạy model cho Omnia: một dịch vụ đám mây như OpenAI hay OpenRouter, hoặc một
[endpoint](#endpoint) của riêng bạn. Nhà cung cấp trả phí tính tiền mỗi yêu cầu.

**Ví dụ**

OpenRouter, với key của bạn, chạy model mà Phrase Check gọi.

### Endpoint

**Là gì**

Một máy chủ của riêng bạn mà Omnia gửi yêu cầu AI tới: một địa chỉ (**Base URL** của nó), một key,
và các model nó có. Nó hiện như một nhà cung cấp, với tên riêng của nó. Xem
[Model tự chạy](../local-server/README.vi.md).

**Ví dụ**

*Cài đặt: AI* → **🔑 Key** → một cái tên như `my-server` → **Thêm endpoint**, rồi Base URL
`http://<server>:8000/v1` của nó.

### API key

**Là gì**

Mã bí mật nhà cung cấp đưa cho bạn, để họ biết ai đang hỏi và tính tiền ai. Nó chỉ nằm trên máy
tính này và không bao giờ được đồng bộ.

**Ví dụ**

Dán key OpenRouter của bạn vào thẻ **OpenRouter** trong **🔑 Key**, rồi **Lưu**.

### Loại model

**Là gì**

Việc mà một model làm, mỗi loại một tab trong *Cài đặt: AI*: **Văn bản** viết và kiểm tra chữ,
**Hình ảnh** vẽ ảnh cho note, **Âm thanh** đọc chữ thành giọng, **Giọng nói** đổi lời bạn nói thành
chữ. Mỗi loại có model mặc định riêng.

**Ví dụ**

Field Definition của Smart Notes dùng một model Văn bản; field Example audio dùng một model Âm thanh.

### Mặc định của Omnia

**Là gì**

Model mà *Cài đặt: AI* đặt cho mỗi loại. Mọi tính năng dùng nó, trừ khi bạn cho tính năng đó model
riêng ở dòng **Model** trong trang của nó.

**Ví dụ**

Phrase Check để ở **Mặc định của Omnia** sẽ dùng model của tab Văn bản.

### Kế thừa

**Là gì**

*(kế thừa)* ở một field của Smart Notes nghĩa là "không có lựa chọn riêng": field dùng model của
Smart Notes.

**Ví dụ**

Chọn **Nhà cung cấp** và **Model** ở field để cho nó model riêng.

### Chế độ CPU và GPU

**Là gì**

Nơi một máy chủ omnia-infer chạy model: trên bộ xử lý (**CPU**: chạy được trên mọi máy, chậm hơn)
hoặc trên card đồ họa (**GPU**: nhanh hơn nhiều, cần một card chạy được nó). Mỗi chế độ có danh sách
model riêng, và một model có thể được [cài](#đã-cài-model) cho một chế độ hoặc cả hai; chế độ mà
máy chủ không chạy được sẽ bị làm mờ, kèm lý do.

![Một menu Model: một endpoint omnia-infer, rồi GPU và model đã cài cho nó](../ai-settings/images/05-cascade.vi.png)

**Ví dụ**

Văn bản trên GPU, giọng nói trên CPU: mỗi dòng trên thẻ của endpoint giữ chế độ riêng của nó.

## Omnia · Runtime cục bộ

### Runtime cục bộ

**Là gì**

Tab của *Cài đặt: AI* dùng để cài những gì Omnia không mang theo được bên trong Anki: omnia-infer,
để chạy model trên máy tính này, và **Runtime khác** như bộ mã hóa âm thanh dùng để cắt âm thanh cloze.

![Runtime cục bộ: omnia-infer đang chạy, với địa chỉ và key của nó, rồi danh sách Model](../ai-settings/images/06-native.vi.png)

**Ví dụ**

*Cài đặt: AI* → **Runtime cục bộ** → **Cài omnia-infer**.

### omnia-infer

**Là gì**

Máy chủ model của chính Omnia. Cài từ **Runtime cục bộ**, nó chạy model văn bản, nhận dạng giọng
nói, giọng đọc và nhúng câu trên máy tính này, hoặc trên một máy khác bạn tự chạy, và Omnia kết nối
với nó như một [endpoint](#endpoint). Xem [omnia-infer](../ai-settings/omnia-infer.vi.md).

**Ví dụ**

Khi nó chạy, thêm nó vào **🔑 Key** với **Địa chỉ** và **API key** mà dòng của nó hiện.

### Chuẩn bị

**Là gì**

Cài runtime mà một model cần trên omnia-infer, cho CPU hoặc GPU: *Runtime cục bộ* → **Model** →
**Chuẩn bị**. Mọi cỡ trên thẻ của model dùng chung runtime đó. Chỉ model đã chuẩn bị mới
[cài](#đã-cài-model) được trên thẻ omnia-infer trong **🔑 Key**.

![Model: một model đã chuẩn bị, một model đang chuẩn bị có nút Hủy, và nút Chuẩn bị ở model thứ ba](../ai-settings/images/o03-models.vi.png)

**Ví dụ**

**Chuẩn bị cho GPU** trên thẻ của một model tải runtime nó cần, không phải chính model đó.

### Đã cài (model)

**Là gì**

Model có [trọng số](#trọng-số) nằm trên máy chủ cho một chế độ: mọi yêu cầu gọi tới nó ở chế độ đó
đều dùng được, và nó được nạp khi có yêu cầu đầu tiên. Mọi ô chọn model chỉ liệt kê model đã cài.

**Ví dụ**

Trên thẻ của endpoint trong **🔑 Key**, nó ghi **Đã cài · 2.5 GB**; model chưa cài ghi **⬇ Tải về ·
2.5 GB** (chọn nó rồi **Lưu** để cài). **🗑 Gỡ** trên dòng của nó gỡ model đó, cho cả CPU và GPU.

### Trọng số

**Là gì**

Chính bản thân model: những tệp lớn chứa các con số nó đã học, thường vài trăm megabyte.

**Ví dụ**

omnia-infer tải chúng xuống khi bạn cài một model đã chuẩn bị trên thẻ của nó (**⬇ Tải về**, rồi
**Lưu**), và xóa chúng khi bạn gỡ model (**🗑**); runtime vẫn ở trạng thái đã chuẩn bị.
