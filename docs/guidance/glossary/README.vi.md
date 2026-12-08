# Thuật ngữ

Các từ mà hướng dẫn của Omnia dùng, mỗi từ giải thích một lần. Các tab bắt đầu bằng **Anki** là
thuật ngữ của chính Anki; các tab bắt đầu bằng **Omnia** là những gì Omnia thêm vào. Một từ có liên
kết trong bất kỳ hướng dẫn nào sẽ mở mục của nó ở đây.

## Anki · Note và thẻ

### Note

Một điều bạn học, lưu thành một bộ field: ví dụ một từ cùng nghĩa, câu ví dụ và audio của nó. Anki
tạo một hay nhiều [thẻ](#thẻ) từ mỗi note.

### Note type

Khuôn của một note: nó có những [field](#field) nào, và những [card template](#card-template) nào
biến nó thành thẻ. *Basic* và *Cloze* có sẵn trong Anki; Sample Library cài thêm các note type làm
sẵn. Nhiều cài đặt của Omnia được chọn theo note type. Trong Anki: *Tools → Manage Note Types*.

### Field

Một phần có tên của note, như **Front**, **Back** hay **KeyPhrases**. Thẻ hiện một field ở chỗ
template của nó gọi tên: `{{Back}}` hiện field Back.

### Card template

Trang mà Anki vẽ cho một thẻ, cả mặt trước và mặt sau: HTML với tên field trong cặp ngoặc nhọn kép.
Mỗi template của một note type tạo một thẻ cho mỗi note. Trong Anki: **Browse** → một thẻ →
**Cards…**.

### Thẻ

Một câu hỏi Anki hỏi bạn, tạo từ một note bằng một card template của nó. Đó là thứ bạn ôn và chấm
điểm. Một note có note type gồm hai template sẽ cho hai thẻ.

### Ô gõ

Phần `{{type:Back}}` trong card template (thay Back bằng tên field bất kỳ). Anki vẽ nó thành một ô
nhập chữ ở mặt trước của thẻ; ở mặt sau, Anki so từng chữ bạn gõ với field đó. Typing Accuracy chỉ
chấm những thẻ có ô gõ ở template mặt trước.

![Mặt trước của thẻ: câu hỏi, và ô gõ bên dưới với vài chữ đã gõ](images/01-typing-box.png)

## Anki · Ôn tập

### Nút chấm điểm

**Again**, **Hard**, **Good** và **Easy**: bốn nút dưới mặt sau của thẻ. Again nghĩa là bạn quên;
ba nút còn lại là bạn nhớ, dễ hay khó tùy nút. Anki gọi nút kết thúc một lượt ôn là *ease* của nó
(1 là Again, đến 4 là Easy), và xếp lịch cho thẻ theo đó.

### Interval

Khoảng Anki chờ trước khi hiện lại một thẻ: thời gian từ lượt ôn này tới lượt sau. Good ở một thẻ
bạn đã thuộc cho interval dài; Again cho interval ngắn.

### Đến hạn và quá hạn

Một thẻ đến hạn vào ngày interval của nó hết. Thẻ quá hạn khi bạn ôn nó muộn hơn ngày đó, chẳng hạn
sau một thời gian nghỉ. Overdue Guard chỉ coi thẻ là quá hạn khi nó trễ một phần lớn so với interval
và trễ ít nhất vài ngày (**Trễ ít nhất** và **Và trễ ít nhất** trong trang của nó). Thẻ bạn chưa
từng ôn, thẻ mới hay đang học, không bao giờ quá hạn.

### Interval cũ

[Interval](#interval) mà thẻ nhận ở lượt ôn gần nhất: con số FSRS đã xếp lịch lúc đó. Bạn xem nó ở
*Card info* và ở cột **Interval** của **Browse**, không phải trên các nút chấm điểm. Ví dụ: Good ngày
1/11 xếp lịch 10 ngày, nên interval cũ là 10 ngày, dù bạn mở thẻ trễ bao lâu.

### Interval mới

Thời gian mỗi [nút chấm điểm](#nút-chấm-điểm) sẽ xếp lịch nếu bạn nhấn nó bây giờ: những con số nhỏ
trên **Again**, **Hard**, **Good** và **Easy**. FSRS tính chúng từ trí nhớ của thẻ, có tính cả số
ngày trễ. Ví dụ: cùng thẻ đó mở trễ 50 ngày hiện Hard *1mo* và Good *2.5mo*.

### Thưởng ôn trễ

Vì sao một thẻ trễ mà bạn vẫn nhớ lại nhận [interval mới](#interval-mới) dài: nhớ được sau một
khoảng dài cho thấy trí nhớ bền hơn FSRS tưởng, và FSRS tăng stability nhiều nhất khi khả năng nhớ
thấp nhất. Ví dụ: thẻ 10 ngày được nhớ lại khi trễ 50 ngày nhận Good *2.5mo*, không phải 25 ngày.

### FSRS, stability và retrievability

FSRS là bộ xếp lịch Anki có trong *Deck options → FSRS*. Nó giữ hai con số cho mỗi thẻ:
**stability**, trí nhớ giữ được bao nhiêu ngày, và **retrievability**, khả năng bạn nhớ ra thẻ hôm
nay. Memory Stages và Cultivation đọc hai con số này.

### Tạm hoãn

Thẻ bị tạm hoãn (suspend) vẫn được giữ nhưng không bao giờ hiện khi ôn, cho tới khi bạn bỏ tạm hoãn
(**Browse** → thẻ → **Toggle Suspend**). Memory Stages giữ các thẻ quan hệ ở trạng thái tạm hoãn cho
tới khi từ đó đã vững.

## Omnia · Chấm điểm

### Điểm đã đo

Điểm Omnia tính từ chính câu trả lời của bạn trên thẻ này, không phải từ cảm giác của bạn và không
phải từ một phỏng đoán. Nó thay cho nút bạn nhấn. Ba tính năng đo điểm:

- **Typing Accuracy**, từ những gì bạn gõ: đúng 89% số chữ → Good.
- **Voice Answer**, từ những gì bạn nói: 3 trên 4 [cụm từ khóa](#cụm-từ-khóa) → Hard.
- **Memory Stages**, từ bài kiểm tra của thẻ: chọn đúng đáp án → Good.

| Điểm | Là gì |
|---|---|
| Nút bạn nhấn | Bạn tự đánh giá: điểm khởi đầu |
| Điểm đã đo | Bằng chứng từ câu trả lời của bạn |
| Điểm của Overdue Guard | Phỏng đoán từ việc thẻ trễ bao lâu: một quy tắc ước chừng |

Bằng chứng thắng một phỏng đoán dựa trên thời gian, nên Overdue Guard giữ điểm đã đo khi nó đạt
[mức tin cậy](#mức-tin-cậy), và không bao giờ đổi một điểm đã đo thành Again.

### Mức tin cậy

Điểm số từ đó Overdue Guard giữ một [điểm đã đo](#điểm-đã-đo) trên thẻ
[quá hạn](#đến-hạn-và-quá-hạn): **Tin điểm đo được từ** trong trang của nó, mặc định 100%. Từ mức
này trở lên, Good hay Easy được giữ; dưới mức này, Good hay Easy thành Hard (Again đã đo vẫn là
Again). Ví dụ: thẻ trễ gõ đúng 100% giữ Good; gõ đúng 85% thì thành Hard.

### Giới hạn Hard

Thẻ [quá hạn](#đến-hạn-và-quá-hạn) được trả lời Hard chờ được bao lâu: [interval cũ](#interval-cũ)
× **Hard khi trễ chờ tối đa** (mặc định 1.2×), tối đa **…và tối đa** ngày khi bạn đặt mục đó, và
luôn ít nhất thêm một ngày so với interval cũ (kể cả khi vượt giới hạn ngày đó). Nó chỉ rút ngắn [interval mới](#interval-mới) của Anki, và điểm vẫn là
Hard. Ví dụ: interval cũ 10 ngày, Hard sẽ chờ *1mo*, nên thẻ quay lại sau 12 ngày.

### Force Again

Bước cuối tùy chọn của Overdue Guard (**Again khi Hard vẫn chờ quá**, mặc định *Không bao giờ*):
điểm không do đo đạc thành Again khi Hard vẫn chờ lâu hơn ngần ấy ngày. Nó không bao giờ áp dụng cho
[điểm đã đo](#điểm-đã-đo). Ví dụ: đặt 7 ngày, một lần nhấn Good trên thẻ trễ có Hard *1mo* sẽ thành
Again.

### Thứ tự chấm điểm

Thứ tự cố định mà các tính năng chấm điểm chạy: nút của bạn, rồi Typing Accuracy, Voice Answer,
Memory Stages và Overdue Guard. Mỗi tính năng chỉ tác động lên những thẻ nó áp dụng, bắt đầu từ điểm
mà tính năng trước để lại, nên tính năng cuối cùng tác động là tính năng quyết định. Bảng đầy đủ ở
mục *Lưu ý* của [Grading Status](../grading-status/README.vi.md#lưu-ý).

### Thẻ nói

Thẻ bạn trả lời bằng cách nói thay vì gõ: template mặt trước của nó không có [ô gõ](#ô-gõ). Voice
Answer ghi lại những gì bạn nói và so với đáp án mẫu ở mặt sau. Khi bật **Chấm thẻ nói theo độ bao
phủ**, nó chỉ chấm thẻ nói có note liệt kê [cụm từ khóa](#cụm-từ-khóa), và thẻ bạn ghi âm mà không
nói gì bị chấm Again.

### Cụm từ khóa

Các cụm từ mà một câu trả lời nói tốt nên có, liệt kê trong một field của note (mặc định là
**KeyPhrases**), cách nhau bằng `||` hoặc mỗi dòng một cụm. Voice Answer đánh dấu những cụm bạn đã
nói.

![Mặt sau của một thẻ nói: những gì bạn đã nói, rồi 3/4 cụm từ khóa, mỗi cụm được đánh dấu đúng hoặc sai](images/02-key-phrases.vi.png)

### Độ bao phủ

Tỉ lệ cụm từ khóa của thẻ nói mà bạn đã nói: 3 trên 4 là 75%. Khi bật **Chấm thẻ nói theo độ bao
phủ**, Voice Answer đổi nó thành điểm trên **Các dải điểm** của nó: dưới **Hard từ** (50%) là Again,
từ đó là Hard, từ **Good từ** (80%) là Good, từ **Easy từ** (95%) là Easy.

### Điểm bài kiểm tra

Thứ một bài kiểm tra của Memory Stages báo lại khi bạn trả lời: bạn đúng bao nhiêu phần, trên tổng
bao nhiêu, và mất bao lâu. Nó đến từ bảng trả lời của Memory Stages, hoặc từ một card template tự
chạy bài kiểm tra và gửi điểm ([Memory Stages cho người viết template](../memory-stages/templates.vi.md)).
Đúng hết → Good (Hard khi chậm), đúng một phần → Hard, sai hết → Again.

![Một bài kiểm tra của Memory Stages: nghĩa của từ, và bốn lựa chọn bên dưới](images/03-quiz.vi.png)

## Omnia · Model AI

### Nhà cung cấp

Bên chạy model cho Omnia: một dịch vụ đám mây như OpenAI hay OpenRouter, hoặc một
[endpoint](#endpoint) của riêng bạn. Nhà cung cấp trả phí tính tiền mỗi yêu cầu.

### Endpoint

Một máy chủ của riêng bạn mà Omnia gửi yêu cầu AI tới: một địa chỉ (**Base URL** của nó), một key,
và các model nó có. Bạn thêm nó ở *Cài đặt: AI* → **🔑 Key** → **Thêm endpoint**; sau đó nó
hiện như một nhà cung cấp, với tên riêng của nó. Xem [Model tự chạy](../local-server/README.vi.md).

### API key

Mã bí mật nhà cung cấp đưa cho bạn, để họ biết ai đang hỏi và tính tiền ai. Dán nó vào thẻ của nhà
cung cấp trong **🔑 Key**. Nó chỉ nằm trên máy tính này và không bao giờ được đồng bộ.

### Loại model

Việc mà một model làm, mỗi loại một tab trong *Cài đặt: AI*: **Văn bản** viết và kiểm tra chữ,
**Hình ảnh** vẽ ảnh cho note, **Âm thanh** đọc chữ thành giọng, **Giọng nói** đổi lời bạn nói thành
chữ. Mỗi loại có model mặc định riêng.

### Mặc định của Omnia

Model mà *Cài đặt: AI* đặt cho mỗi loại. Mọi tính năng dùng nó, trừ khi bạn cho tính năng đó model
riêng ở dòng **Model** trong trang của nó.

### Kế thừa

*(kế thừa)* ở một field của Smart Notes nghĩa là "không có lựa chọn riêng": field dùng model của
Smart Notes. Chọn **Nhà cung cấp** và **Model** ở field để cho nó model riêng.

### Chế độ CPU và GPU

Nơi một máy chủ omnia-infer chạy model: trên bộ xử lý (**CPU**: chạy được trên mọi máy, chậm hơn)
hoặc trên card đồ họa (**GPU**: nhanh hơn nhiều, cần một card chạy được nó). Mỗi chế độ có danh sách
model riêng, và một model có thể được [cài](#đã-cài-model) cho một chế độ hoặc cả hai; chế độ mà
máy chủ không chạy được sẽ bị làm mờ, kèm lý do.

## Omnia · Runtime cục bộ

### Runtime cục bộ

Tab của *Cài đặt: AI* dùng để cài những gì Omnia không mang theo được bên trong Anki: omnia-infer,
để chạy model trên máy tính này, và **Runtime khác** như bộ mã hóa âm thanh dùng để cắt âm thanh cloze.

### omnia-infer

Máy chủ model của chính Omnia. Cài từ **Runtime cục bộ**, nó chạy model văn bản, nhận dạng giọng
nói, giọng đọc và nhúng câu trên máy tính này, hoặc trên một máy khác bạn tự chạy, và Omnia kết nối
với nó như một [endpoint](#endpoint). Xem [omnia-infer](../ai-settings/omnia-infer.vi.md).

### Chuẩn bị

Cài runtime mà một model cần trên omnia-infer, cho CPU hoặc GPU: *Runtime cục bộ* → **Model** →
**Chuẩn bị**. Mọi cỡ trên thẻ của model dùng chung runtime đó. Chỉ model đã chuẩn bị mới
[cài](#đã-cài-model) được trên thẻ omnia-infer trong **🔑 Key**.

### Đã cài (model)

Model có [trọng số](#trọng-số) nằm trên máy chủ cho một chế độ: mọi yêu cầu gọi tới nó ở chế độ đó
đều dùng được, và nó được nạp khi có yêu cầu đầu tiên. Trên thẻ của endpoint trong **🔑 Key**, nó
ghi **Đã cài · 2.5 GB**; model chưa cài ghi **⬇ Tải về · 2.5 GB** (chọn nó rồi **Lưu** để cài). Mọi
ô chọn model chỉ liệt kê model đã cài. **🗑 Gỡ** trên dòng của nó gỡ model đó, cho cả CPU và GPU.

### Trọng số

Chính bản thân model: những tệp lớn chứa các con số nó đã học, thường vài trăm megabyte.
omnia-infer tải chúng xuống khi bạn cài một model đã chuẩn bị trên thẻ của nó (**⬇ Tải về**, rồi
**Lưu**), và xóa chúng khi bạn gỡ model (**🗑**); runtime vẫn ở trạng thái đã chuẩn bị.
