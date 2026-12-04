# Cultivation

Ôn hàng trăm lượt mỗi tuần mà vẫn có thể thấy như đứng yên. Cultivation biến chúng thành một cấp độ
bạn nhìn thấy được lớn lên, gọi tên theo một thang bạn đã quen và theo cảnh giới tu luyện.

![Cultivation: đã nhớ ra 15 từ, cấp A1, kèm phần tăng hôm nay và chuỗi ngày](images/vocabulary.png)

## Tác dụng

- **Hai cấp độ thay đổi mỗi ngày:** trình độ **tiếng Anh** của bạn, tính từ vốn từ vựng trong Anki,
  và trình độ **DSA**, tính từ repository `dsa-journey` của bạn. Mỗi cấp độ là một con số tăng lên khi
  bạn luyện tập thật sự và giảm xuống khi bạn ngừng.
- **Được gọi tên hai lần:** tiếng Anh theo cấp CEFR (A1 tới C2), DSA theo bậc rating giống LeetCode,
  và cả hai theo cảnh giới tu luyện (Luyện Khí, Trúc Cơ, Kim Đan, …).
- **Chỉ đọc.**
  - **Từ vựng** đọc toàn bộ bộ sưu tập của bạn. Cultivation không bao giờ thay đổi thẻ, note hay deck
    nào.
  - **DSA** đọc một file nhỏ mà `dsa-journey` ghi ra mỗi lần bạn chạy lệnh `/commit-progress` của nó.
- **Tính từ ngày bắt đầu.** Chỉ những gì diễn ra từ ngày bắt đầu của bạn trở đi mới được tính. Vào
  ngày đầu tiên cả hai cấp độ đều bắt đầu từ con số không, và **Bắt đầu lại từ hôm nay** đặt lại ngày
  bắt đầu là hôm nay.

## Ở đâu

- *Tools → Omnia* → **Cultivation** ở thanh bên, trong mục **Tiến độ**: công tắc của nó, ở góc trên
  bên phải trang.
- **Mở Cultivation…** trên trang đó: chính cửa sổ Cultivation, với ngày bắt đầu, vị trí file DSA
  và việc có tính thẻ đang tạm ngưng hay không.

| Thẻ | Hiện gì |
|---|---|
| **Tổng quan** | cả hai cấp độ, thay đổi hôm nay, chuỗi ngày, tích lũy và biểu đồ lịch sử |
| **DSA** | các món nợ còn mở và những lời giải gần nhất của bạn, mỗi lời giải kèm rating của bài và mức nó làm rating của bạn thay đổi |
| **Cách tính điểm** | ngày bắt đầu cùng nút **Bắt đầu lại từ hôm nay**, và những gì làm mỗi điểm tăng hay giảm |

## Cách dùng

1. *Tools → Omnia* → **Cultivation** ở thanh bên → bật nó. Ngày đó trở thành ngày bắt đầu của bạn.
2. Không cần đặt gì thêm: mọi deck đều được tính, và Cultivation tự tìm ra field nào chứa từ của mỗi
   note và mỗi loại thẻ chứng minh được bao nhiêu.
3. Nếu thẻ từ vựng cảnh báo rằng một số thẻ chưa có trạng thái trí nhớ FSRS, hãy bật FSRS trong *Deck
   options → FSRS* và nhấn *Optimize*.
4. Học như thường lệ, và mở cửa sổ để xem cấp độ, thay đổi hôm nay, chuỗi ngày và biểu đồ lịch sử của
   bạn.

### DSA

Không cần làm gì trong Anki. Trong `dsa-journey`, chạy `/commit-progress` như thường lệ. Khi lệnh
commit một lời giải mới, nó hỏi ba câu về lời giải đó:

| Câu hỏi | Câu trả lời |
|---|---|
| status | `self` (tự làm), `hint` (có gợi ý), `editorial` (đọc lời giải rồi tự viết lại), `copied` (chép) |
| time | số phút tới khi được chấp nhận, hoặc tới khi bạn bỏ cuộc |
| wa | số lần nộp sai trước khi được chấp nhận |

- Chính những câu trả lời này làm rating trung thực. Lời giải không có chúng vẫn được tính, nhưng là
  một tín hiệu yếu hơn.
- Khi lệnh chạy xong, nó cập nhật file DSA, và cửa sổ Cultivation đang mở sẽ nhận thay đổi trong vài
  giây.

## Ví dụ

Sau phiên học đầu tiên, cửa sổ ghi *A1 · Luyện Khí*, *15 từ*, *còn 1.485* tới *A2 · Trúc Cơ* ở mốc
1.500 từ.

- Mỗi từ được tính theo khả năng bạn nhớ ra nó ngay lúc này.
- Một từ bạn gõ ra từ trí nhớ được tính nhiều hơn một từ bạn chỉ nhận ra (xem các trọng số bên dưới).

## Các cấp độ

| Cảnh giới | Tiếng Anh (số từ) | CEFR | DSA (rating) | Bậc |
|---|---|---|---|---|
| Luyện Khí | dưới 1.500 | A1 | dưới 1.200 | Newbie |
| Trúc Cơ | 1.500 | A2 | 1.200 | Pupil |
| Kim Đan | 2.500 | B1 | 1.400 | Specialist |
| Nguyên Anh | 3.250 | B2 | 1.600 | Expert |
| Hóa Thần | 3.750 | C1 | 1.900 | Candidate Master |
| Luyện Hư | 4.500 | C2 | 2.100 | Master |
| Hợp Thể | 8.000 | C2+ | 2.400 | Grandmaster |
| Đại Thừa | 14.000 | C2+ | 2.600 | International Grandmaster |
| Chân Tiên | 17.000 | C2+ | 3.000 | Legendary Grandmaster |

Không có kỳ thi và không có thời gian chờ. Cấp độ là mức mà con số của bạn đạt tới hôm nay, nên nó có
thể đi xuống cũng như đi lên.

### Tiếng Anh: những từ bạn thật sự nhớ ra được

Với mỗi thẻ, Cultivation hỏi khả năng bạn nhớ ra thẻ ngay lúc này là bao nhiêu, bằng đúng mô hình trí
nhớ mà bộ xếp lịch FSRS của Anki dùng. Khả năng đó được nhân với trọng số theo độ mạnh của bằng chứng
mà thẻ đưa ra:

| Loại thẻ | Trọng số |
|---|---|
| Gõ ra từ | 1.0 |
| Nhớ ra từ tiếng Anh | 0.9 |
| Nhớ ra nghĩa của từ bạn thấy | 0.8 |
| Nhận ra từ giữa các lựa chọn | 0.6 |

- **Độ mạnh của một từ là thẻ tốt nhất của nó**, và con số của bạn là tổng trên mọi từ.
- **Đơn vị là "số từ bạn biết"**, vì vậy các cấp độ nằm ở những mốc vốn từ đã được công bố: các mốc
  CEFR từ nghiên cứu về vốn từ của Milton, rồi 8.000, 14.000 và 17.000 từ (một người bản ngữ có học).
- **Một từ được tính khi bạn ôn nó vào hoặc sau ngày bắt đầu.** Những từ bạn đã biết từ trước ngày
  bắt đầu sẽ quay lại tổng ngay khi bạn ôn chúng lần nữa.
- **Việc quên tự làm con số giảm xuống:** một từ bạn ngừng ôn sẽ từ từ mờ dần khỏi tổng.
- **Hôm nay** là phần mà các lượt ôn hôm nay đã thêm vào, so với trạng thái của các thẻ lúc đầu ngày,
  nên phần quên đi qua đêm không bị trừ vào đây. **Tích lũy** cộng dồn mọi lần tăng và không bao giờ
  giảm.

### DSA: một rating, giống trên LeetCode

- Mỗi lời giải là một ván đấu với bài toán. Độ khó của bài lấy từ rating contest LeetCode đã được công
  bố; bài không có rating được tính là 1200 (Easy), 1600 (Medium) hoặc 2000 (Hard).
- Tự giải một bài khó làm rating của bạn tăng nhiều, còn cần trợ giúp ở một bài dễ làm nó giảm một
  chút.
- Bạn bắt đầu ở 1500, đúng mức khởi điểm của LeetCode.
- Sau một tuần không làm bài, rating từ từ trôi xuống, nhưng không bao giờ mất quá một nửa những gì
  bạn từng tăng được.
- Chép một lời giải sẽ mở ra một **món nợ**. Nó được xóa khi bạn tự giải lại chính bài đó, ít nhất
  một tuần sau.

## Lưu ý

> **⚠ Con số có nghĩa là gì**
>
> - Vốn từ chỉ là một phần của cấp độ CEFR. Ngữ pháp, nghe và nói không được đo ở đây.
> - Mọi deck đều được tính, nên học một deck không phải tiếng Anh cũng làm con số tiếng Anh thay đổi.
> - Không có FSRS, Cultivation chỉ có thể ước lượng trí nhớ từ interval của thẻ, kém chính xác hơn
>   nhiều.
> - Không gì trước ngày bắt đầu được tính cho tới khi bạn ôn lại nó.

## Cài đặt

| Cài đặt | Tác dụng |
|---|---|
| **Counting since** (trong cửa sổ Cultivation) | Ngày bắt đầu. Đặt về một ngày sớm hơn để tính cả lịch sử cũ hơn. |
| **DSA feed file** (trong cửa sổ Cultivation) | Vị trí file DSA. Nó nằm trong thư mục `.omnia/cultivation` trong thư mục home của bạn; nếu bạn dời nó đi, đặt mục này tới chỗ mới, và trỏ dsa-journey tới cùng file đó. |
| Thẻ đang tạm ngưng (trong cửa sổ Cultivation) | Có tính thẻ đang tạm ngưng hay không. |
| **initial rating** (trong file cài đặt của add-on) | Nếu bạn có rating contest LeetCode, đặt nó ở đây để rating DSA của bạn bắt đầu đúng chỗ. |
| File cài đặt của add-on | Trọng số của thẻ, điểm cho từng trạng thái lời giải, giới hạn thời gian của một lần giải "nhanh", mức trôi của rating và các ngưỡng cấp độ đều nằm trong mục của tính năng này. Trọng số và mức trôi là những lựa chọn theo kinh nghiệm, được đánh dấu [HEURISTIC] ở đó. |

## Khi có gì đó không đúng

| Bạn thấy | Nên làm gì |
|---|---|
| Tiếng Anh là 0 ngay sau khi bật | Bình thường: chưa có gì được tính trước lượt ôn đầu tiên trong ngày bắt đầu. Hãy ôn vài thẻ. |
| DSA ghi **Chưa có feed** | Chạy `/commit-progress` trong dsa-journey một lần. Kiểm tra **DSA feed file** trỏ đúng chỗ repository ghi ra. |
| Rating DSA gần như không đổi | Các lời giải của bạn không có `status`, nên mỗi lời giải chỉ được tính nửa trọng số. Trả lời ba câu hỏi lúc commit. |
| Từ vựng thay đổi khi bạn học một deck không phải tiếng Anh | Bình thường: mọi deck đều được tính, nên học gì cũng làm nó thay đổi. |
| Cửa sổ hiện "undefined" ngay sau khi cập nhật | Khởi động lại Anki: nó chỉ nạp code của add-on lúc khởi động. |
| Hôm nay hiện một dấu gạch | Đây là ngày đầu tiên được ghi lại kể từ ngày bắt đầu. Ngày mai nó sẽ có số. |
