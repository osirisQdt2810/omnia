"""Vietnamese texts of the Memory Stages settings dialog (see :mod:`.book`).

The same content as :mod:`.en`, written for a Vietnamese learner rather than translated
word for word. Technical terms (FSRS, stability, retrievability, stage names, card states)
stay in English, glossed in Vietnamese, because that is what Anki and the cards show. Every
number matches the English text; change both together.
"""

from __future__ import annotations

from textwrap import dedent

from omnia.gui.reviewing.word_mastery.help.book import HelpText, SettingHelp


def _md(text: str) -> str:
    return dedent(text).strip()


_SETTINGS = {
    "usage_stability_days": SettingHelp(
        label="Giai đoạn usage: stability tối thiểu",
        what=_md("""
            Mức [stability](../glossary/README.md#fsrs-stability-and-retrievability) (độ bền trí nhớ) nhỏ nhất mà một thẻ cần có để
            chuyển từ [giai đoạn](../glossary/README.md#stage) **meaning** lên giai đoạn **usage**.

            Stability là số ngày [FSRS](../glossary/README.md#fsrs-stability-and-retrievability) dự đoán cho tới khi khả năng bạn nhớ ra thẻ
            giảm xuống 90 %. Đây là một trong hai điều kiện để lên usage: thẻ còn cần
            [khả năng nhớ ra](../glossary/README.md#fsrs-stability-and-retrievability) ngay lúc này đủ cao, đặt ở mục
            [Giai đoạn usage: khả năng nhớ tối thiểu](setting:usage_retrievability).
            """),
        effect=_md("""
            Khi stability của thẻ còn thấp hơn giá trị này, thẻ ở **meaning**: một
            [card template](../glossary/README.md#card-template) có theo Memory Stages sẽ hiện định nghĩa. Khi
            stability đạt mức này (và khả năng nhớ đủ cao), thẻ lên **usage** và card template hiện từ
            trong một câu ví dụ thay cho định nghĩa.

            - **Tăng lên** nếu muốn nhìn định nghĩa lâu hơn.
            - **Giảm xuống** nếu muốn sang câu ví dụ sớm hơn. Đặt 0 thì stability không bao giờ
              giữ thẻ lại, chỉ còn khả năng nhớ quyết định.

            Cài đặt này chỉ đổi thứ card template hiện ra, không bao giờ đổi ngày đến hạn của thẻ.
            Thẻ mới, thẻ đang learning / relearning và thẻ bạn vừa quên hôm nay luôn ở meaning,
            bất kể các con số (xem [trạng thái thẻ](../glossary/README.md#card-states)).
            """),
        example=_md("""
            Với mặc định **4 ngày**: bạn học một từ mới, sau vài lần ôn đầu FSRS cho nó
            S = 2.5 ngày, nên thẻ vẫn ở meaning (hiện định nghĩa). Bạn nhớ ra thêm lần nữa và S
            tăng lên 9 ngày. Lần tới thẻ hiện đúng ngày đến hạn, khả năng nhớ khoảng 90 %, cao
            hơn ngưỡng 80 %, nên thẻ lên usage và hiện câu ví dụ.

            Nếu đặt 10 ngày, cùng thẻ đó sẽ ở meaning cho tới khi thêm một lần ôn đúng nữa đưa
            stability vượt 10 ngày.
            """),
    ),
    "usage_retrievability": SettingHelp(
        label="Giai đoạn usage: khả năng nhớ tối thiểu",
        what=_md("""
            Khả năng nhớ ra thẻ **ngay lúc này** nhỏ nhất
            ([retrievability](../glossary/README.md#fsrs-stability-and-retrievability), R) mà thẻ cần để ở [giai đoạn](../glossary/README.md#stage)
            **usage**. Điều kiện còn lại là
            [Giai đoạn usage: stability tối thiểu](setting:usage_stability_days).

            Stability chỉ thay đổi khi bạn ôn; còn R giảm dần mỗi ngày bạn không ôn. Đây chính
            là cài đặt "nhận ra" bạn vừa nghỉ học một thời gian.
            """),
        effect=_md("""
            Mỗi lần thẻ hiện ra, Memory Stages đọc R của nó. Dưới ngưỡng này thẻ ở **meaning**
            dù stability lớn đến đâu, nên sau một kỳ nghỉ card template tự quay về định nghĩa. Lần ôn
            đúng tiếp theo đẩy R lên lại và câu ví dụ quay trở lại.

            Ngưỡng này được dời đi một chút bởi
            [biên độ đổi giai đoạn](setting:hysteresis_margin): thẻ lần trước ở usage hay
            transfer giữ được usage tới 77 %, còn thẻ đi lên từ meaning cần 83 %.

            Nên để **thấp hơn [desired retention](../glossary/README.md#desired-retention)** của bạn (mặc định
            90 %): thẻ ôn đúng ngày đến hạn có R xấp xỉ con số đó, nên ngưỡng cao hơn chỉ đạt
            được khi bạn ôn sớm.
            """),
        example=_md("""
            Một thẻ có S = 4 ngày, đường cong FSRS với decay 0.15, được hiện ra sau:

            | Số ngày từ lần ôn trước | R | Chưa ghi giai đoạn (ngưỡng 80 %) | Lần trước ở usage (ngưỡng 77 %) |
            |---|---|---|---|
            | 4 (đúng ngày đến hạn) | 90 % | usage | usage |
            | 13 | 80.3 % | usage | usage |
            | 14 | 79.6 % | meaning | usage |
            | 18 | 77.3 % | meaning | usage |
            | 21 | 75.8 % | meaning | meaning |

            Một thẻ có S = 30 ngày thì sau ba tháng bỏ ôn vẫn còn R = 81 %, nên nó giữ câu ví dụ
            lâu hơn nhiều.
            """),
    ),
    "transfer_stability_days": SettingHelp(
        label="Giai đoạn transfer: stability tối thiểu",
        what=_md("""
            Mức [stability](../glossary/README.md#fsrs-stability-and-retrievability) nhỏ nhất để thẻ lên **transfer**,
            [giai đoạn](../glossary/README.md#stage) cao nhất: bạn đã thuộc từ, card template có thể dùng những câu hỏi
            khó nhất (ngữ cảnh mới, các từ liên quan, tự đặt câu với từ). Điều kiện còn lại là
            [Giai đoạn transfer: khả năng nhớ tối thiểu](setting:transfer_retrievability).
            """),
        effect=_md("""
            Thẻ có stability thấp hơn mức này chỉ lên được tối đa usage.

            - **Tăng lên** (ví dụ 30 ngày) nếu câu hỏi transfer đến quá sớm và thấy quá khó.
            - **Giảm xuống** nếu những từ đã thuộc cứ bị hỏi kiểu usage dễ quá lâu.

            Nên để **bằng hoặc cao hơn**
            [Giai đoạn usage: stability tối thiểu](setting:usage_stability_days): transfer
            được xét trước, nên đặt thấp hơn sẽ khiến thẻ nhảy cóc qua usage.
            """),
        example=_md("""
            Với mặc định **21 ngày**: thẻ có S = 30 ngày hiện đúng ngày đến hạn có R ≈ 90 %.
            30 ≥ 21 và 90 % ≥ 85 %, nên thẻ ở transfer. Một thẻ "non" hơn với S = 12 ngày và
            R = 95 % chỉ ở usage, vì 12 < 21: hôm nay bạn chắc chắn đến mấy thì trí nhớ đó cũng
            chưa giữ được đủ lâu.
            """),
    ),
    "transfer_retrievability": SettingHelp(
        label="Giai đoạn transfer: khả năng nhớ tối thiểu",
        what=_md("""
            Khả năng nhớ ra thẻ ngay lúc này ([retrievability](../glossary/README.md#fsrs-stability-and-retrievability)) nhỏ nhất
            để ở [giai đoạn](../glossary/README.md#stage) **transfer**, đi cùng
            [Giai đoạn transfer: stability tối thiểu](setting:transfer_stability_days).
            """),
        effect=_md("""
            Thẻ có R tụt dưới ngưỡng này sẽ lùi về usage (hoặc thấp hơn nữa nếu cũng trượt
            ngưỡng usage), nên một từ lâu rồi chưa gặp sẽ được hỏi kiểu dễ hơn trước.
            [Biên độ đổi giai đoạn](setting:hysteresis_margin) dời ngưỡng này: thẻ lần trước ở
            transfer giữ được transfer tới 82 %; thẻ đi lên từ usage cần 88 %.

            Nên để **bằng hoặc cao hơn**
            [Giai đoạn usage: khả năng nhớ tối thiểu](setting:usage_retrievability) và thấp hơn
            [desired retention](../glossary/README.md#desired-retention) của bạn.
            """),
        example=_md("""
            Thẻ truth của bạn có S = 30 ngày, FSRS decay ≈ 0.15:

            | Khi thẻ hiện ra | R | Giai đoạn |
            |---|---|---|
            | 1 ngày sau lần ôn | 99.5 % | transfer |
            | sau 2 tháng nghỉ | 84.7 % | vừa dưới 85 %: giữ transfer nếu lần trước ở transfer (ngưỡng 82 %), nếu không thì usage |
            | sau 6 tháng nghỉ | 74.5 % | meaning (trượt cả ngưỡng usage) |

            S giữ nguyên 30 ngày ở mọi dòng; chỉ có R thay đổi.
            """),
    ),
    "hysteresis_margin": SettingHelp(
        label="Biên độ đổi giai đoạn",
        what=_md("""
            Một vùng đệm nhỏ quanh hai ngưỡng khả năng nhớ ([hysteresis](../glossary/README.md#stage-change-margin)), để
            thẻ lơ lửng gần ngưỡng không đổi [giai đoạn](../glossary/README.md#stage) qua lại cách ngày. Vùng đệm
            tính từ giai đoạn thẻ đã hiện **lần cuối bạn trả lời nó**:

            - để **lên** giai đoạn cao hơn, R phải đạt ngưỡng **cộng** biên độ;
            - để **giữ** (hoặc đi xuống lại), R chỉ cần đạt ngưỡng **trừ** biên độ.

            Đơn vị là điểm phần trăm: 3 điểm quanh ngưỡng 85 % nghĩa là 82 % và 88 %.
            """),
        effect=_md("""
            Thẻ ở gần ngưỡng ít đổi giai đoạn hơn, nên card template không đổi qua lại giữa định nghĩa
            và câu ví dụ mỗi ngày một kiểu. Đặt 0 để tắt vùng đệm.

            Giai đoạn lần trước được lưu ngay trên thẻ (nên được đồng bộ), chỉ cho các
            [note type](../glossary/README.md#note-type) bạn đã thêm, và chỉ khi
            [Báo giai đoạn cho card template](setting:expose_to_templates) đang bật. Các thẻ khác luôn
            dùng ngưỡng gốc. Biên độ không ảnh hưởng đến điều kiện stability hay
            [dạng câu hỏi](../glossary/README.md#question-format).
            """),
        example=_md("""
            Với mặc định (usage 80 %, transfer 85 %, biên độ 3 điểm):

            | Giai đoạn lần trước | Transfer cần R | Usage cần R |
            |---|---|---|
            | meaning | 88 % | 83 % |
            | usage | 88 % | 77 % |
            | transfer | 82 % | 77 % |
            | chưa ghi nhận | 85 % | 80 % |

            Thẻ có S = 30 ngày đang ở transfer sẽ giữ transfer tới khi R xuống dưới 82 %, tức
            khoảng 81 ngày sau lần ôn cuối; không có biên độ, nó sẽ rơi xuống ở 85 %, sau khoảng
            58 ngày.
            """),
    ),
    "demote_below": SettingHelp(
        label="Hạ một giai đoạn khi khả năng nhớ dưới",
        what=_md("""
            Một lưới an toàn dựa trên khả năng nhớ ([retrievability](../glossary/README.md#fsrs-stability-and-retrievability)): khi
            R tụt dưới giá trị này, thẻ bị hạ **một** [giai đoạn](../glossary/README.md#stage) so với mức nó lẽ
            ra đạt được (transfer → usage, usage → meaning).
            """),
        effect=_md("""
            **Với giá trị mặc định, cài đặt này không thay đổi gì**: thẻ có R dưới 70 % đã trượt
            ngưỡng usage (80 %, hoặc 77 % khi có biên độ) và đang ở meaning rồi.

            Nó chỉ có tác dụng khi bạn hạ một ngưỡng khả năng nhớ xuống dưới nó, ví dụ để giữ
            những từ nhớ bền ở transfer ngay cả sau kỳ nghỉ dài. Khi đó cài đặt này vẫn hỏi từ
            bạn đang quên rõ ràng bằng câu hỏi dễ hơn. Nên để thấp hơn
            [Giai đoạn usage: khả năng nhớ tối thiểu](setting:usage_retrievability), trừ khi bạn
            muốn đúng như vậy.
            """),
        example=_md("""
            Giả sử bạn hạ ngưỡng khả năng nhớ của transfer xuống 65 % và giữ cài đặt này ở 70 %.
            Một thẻ S = 30 ngày mà bạn mười tháng (300 ngày) không gặp có R ≈ 69.6 % (decay
            0.15). Lẽ ra nó đạt transfer (30 ≥ 21 ngày và 69.6 % ≥ 65 %), nhưng 69.6 % thấp hơn
            70 %, nên thẻ hiện ở usage.
            """),
    ),
    "reset_below": SettingHelp(
        label="Về lại meaning khi khả năng nhớ dưới",
        what=_md("""
            Lưới an toàn cuối cùng: khi khả năng nhớ ([retrievability](../glossary/README.md#fsrs-stability-and-retrievability))
            tụt dưới giá trị này, thẻ quay thẳng về [giai đoạn](../glossary/README.md#stage) **meaning**, bất kể
            stability.
            """),
        effect=_md("""
            Với giá trị mặc định, ngưỡng usage đã đưa những thẻ này về meaning rồi, nên cài đặt
            này chỉ có tác dụng khi bạn hạ các ngưỡng khả năng nhớ xuống rất thấp.

            Bao lâu thì thẻ tụt đến mức này tùy vào
            [đường cong quên](../glossary/README.md#forgetting-curve-and-decay) của bạn. Trên đường cong FSRS-6 thoải
            (decay khoảng 0.15), R giảm chậm: thẻ S = 4 ngày cần khoảng 13 tháng mới xuống 50 %,
            thẻ S = 30 ngày cần khoảng 8 năm. Trên đường cong dốc (decay 0.5: FSRS đời cũ, hoặc
            thẻ chưa có giá trị decay) thì đến sớm hơn nhiều.
            """),
        example=_md("""
            Trên đường cong dốc (decay 0.5), thẻ S = 10 ngày có R ≈ 51 % sau bốn tháng nghỉ và
            44 % sau sáu tháng. Ở tháng thứ tư nó vẫn được xét theo các cài đặt khác; đến tháng
            thứ sáu thì chỉ riêng quy tắc này đã đưa nó về meaning.
            """),
    ),
    "cued_from": SettingHelp(
        label="Hỏi có gợi ý từ khả năng nhớ",
        what=_md("""
            Ngưỡng đầu tiên trong hai ngưỡng [dạng câu hỏi](../glossary/README.md#question-format), đọc từ khả
            năng nhớ ([retrievability](../glossary/README.md#fsrs-stability-and-retrievability)) của thẻ đang hiện:

            - dưới giá trị này: **choice**, chọn đáp án trong vài phương án (một cú bấm, biết
              đúng sai ngay);
            - từ giá trị này tới [Tự nhớ ra từ khả năng nhớ](setting:produce_from): **cued**, có
              gợi ý như chữ cái đầu hoặc một chỗ trống (khi học rảnh tay: hỏi, dừng, rồi đáp
              án).

            Card template tự quyết định mỗi dạng trông thế nào; Memory Stages chỉ báo cho nó dạng nào
            ([window.omniaMastery](../glossary/README.md#windowomniamastery)).
            """),
        effect=_md("""
            Thẻ mới, thẻ learning / relearning và thẻ vừa quên hôm nay luôn được hỏi dạng
            choice: chưa có gì chắc chắn để nhớ ra cả ([trạng thái thẻ](../glossary/README.md#card-states)).

            - **Giảm xuống** để được gợi ý thay cho trắc nghiệm sớm hơn.
            - **Tăng lên** để giữ trắc nghiệm lâu hơn.

            Dạng câu hỏi không có biên độ: nó theo R ở mỗi lần thẻ hiện.
            """),
        example=_md("""
            Thẻ S = 30 ngày của bạn (decay 0.15): đúng ngày đến hạn R ≈ 90 % (produce); sau 45
            ngày 87 % (cued); sau 6 tháng 74.5 %, vừa dưới 75 % (choice).

            Một thẻ non hơn, S = 4 ngày: 82.7 % sau 10 ngày (cued), 75.8 % sau 21 ngày (vẫn
            cued), 72.4 % sau 30 ngày (choice).
            """),
    ),
    "produce_from": SettingHelp(
        label="Tự nhớ ra từ khả năng nhớ",
        what=_md("""
            Ngưỡng thứ hai của [dạng câu hỏi](../glossary/README.md#question-format): từ mức khả năng nhớ
            ([retrievability](../glossary/README.md#fsrs-stability-and-retrievability)) này trở lên, thẻ được hỏi dạng
            **produce**, tự gõ hoặc tự nói ra, không gợi ý.
            """),
        effect=_md("""
            Thẻ ôn đúng ngày đến hạn có R gần bằng
            [desired retention](../glossary/README.md#desired-retention) của bạn (mặc định 90 %). Vì vậy với mặc
            định 90 %, thẻ ôn đúng hạn hoặc sớm được hỏi dạng produce, còn thẻ quá hạn được gợi
            ý.

            - Nếu desired retention của bạn thấp hơn (ví dụ 85 %), hãy hạ cả cài đặt này, nếu
              không thẻ sẽ hiếm khi tới được produce.
            - Nên để cao hơn [Hỏi có gợi ý từ khả năng nhớ](setting:cued_from).
            """),
        example=_md("""
            Một thẻ S = 30 ngày (decay 0.15):

            | Số ngày từ lần ôn trước | R | Dạng câu hỏi |
            |---|---|---|
            | 7 | 96.9 % | produce |
            | 30 (đúng hạn) | 90.0 % | produce |
            | 45 | 87.0 % | cued |
            | 180 | 74.5 % | choice |
            """),
    ),
    "unlock_stability_days": SettingHelp(
        label="Mở khóa thẻ quan hệ: stability của từ tối thiểu",
        what=_md("""
            Các [thẻ quan hệ](../glossary/README.md#relation-card) của một từ (đồng nghĩa, trái nghĩa, word
            family, phrasal verb) bị [khóa](../glossary/README.md#lock-and-unlock) cho tới khi từ đó đã vững. Vững nghĩa
            là đủ cả ba điều:

            - [độ vững của từ](../glossary/README.md#word-strength) có [stability](../glossary/README.md#fsrs-stability-and-retrievability) ít nhất bằng
              số ngày này;
            - khả năng nhớ của nó ít nhất bằng
              [Mở khóa thẻ quan hệ: khả năng nhớ của từ tối thiểu](setting:unlock_retrievability);
            - không thẻ nào được xét đang learning / relearning hay bị quên hôm nay.

            Từ được đánh giá theo [thẻ truth](../glossary/README.md#truth-card) khi thẻ đó đã được ôn, trước đó
            theo [thẻ core](../glossary/README.md#core-card) yếu nhất.
            """),
        effect=_md("""
            - **Cao hơn**: thẻ quan hệ đến muộn hơn, chỉ cho những từ bạn đã thuộc kỹ.
            - **Thấp hơn**: chúng đến sớm hơn.

            Chỉ áp dụng cho các [note type](../glossary/README.md#note-type) bạn đã thêm và có card template đặt vai
            trò Relation. Khi thẻ quan hệ của một từ đã được mở thì không bao giờ bị khóa lại;
            những ngày từ lung lay, chúng được [tạm giữ lại](../glossary/README.md#hold-back) thay vào đó. Việc
            mở khóa diễn ra trong một [lần kiểm tra](../glossary/README.md#relation-check), trong giới hạn
            [số từ mỗi ngày](setting:daily_unlock_cap).
            """),
        example=_md("""
            Thẻ truth của "resilient" (gõ lại từ) có S = 12 ngày, nên thẻ wordweb của nó vẫn bị
            khóa. Bạn nhớ ra thêm lần nữa và FSRS nâng S lên 32 ngày. Lần kiểm tra chạy ngay sau
            câu trả lời thấy S = 32 ≥ 21 và R ≈ 100 % (bạn vừa nhớ ra), nên thẻ wordweb được mở
            khóa, nếu giới hạn hôm nay vẫn còn chỗ. Sau đó nó đến như một thẻ mới bình thường.
            """),
    ),
    "unlock_retrievability": SettingHelp(
        label="Mở khóa thẻ quan hệ: khả năng nhớ của từ tối thiểu",
        what=_md("""
            Khả năng nhớ ([retrievability](../glossary/README.md#fsrs-stability-and-retrievability)) mà
            [độ vững của từ](../glossary/README.md#word-strength) phải đạt trước khi các
            [thẻ quan hệ](../glossary/README.md#relation-card) của nó được [mở khóa](../glossary/README.md#lock-and-unlock), cùng với
            [Mở khóa thẻ quan hệ: stability của từ tối thiểu](setting:unlock_stability_days).
            """),
        effect=_md("""
            Một từ bạn lâu không ôn sẽ chưa được mở khóa cho tới khi một lần ôn đẩy R lên lại.
            Ngưỡng này chỉ quyết định lần mở **đầu tiên**: từ đã được mở thì được xét theo
            [Tạm giữ thẻ quan hệ khi khả năng nhớ dưới](setting:hold_below).

            Nên để **cao hơn** ngưỡng tạm giữ (mặc định 85 % so với 80 %). Nếu hai ngưỡng bằng
            nhau, một từ lơ lửng quanh con số đó sẽ đổi trạng thái qua lại mỗi ngày.
            """),
        example=_md("""
            Một từ có thẻ truth S = 30 ngày nhưng 2 tháng chưa ôn có R = 84.7 %, vừa dưới 85 %:
            thẻ quan hệ của nó vẫn bị khóa. Lần tới bạn nhớ ra thẻ truth, R nhảy lên khoảng
            100 % và các thẻ được mở khóa.
            """),
    ),
    "release_to_front": SettingHelp(
        label="Card vừa mở được học trước",
        what=_md("""
            Khi [relation card](../glossary/README.md#relation-card) của một từ được [mở khoá](../glossary/README.md#lock-and-unlock), card
            đó được đưa lên đầu hàng đợi card mới thay vì nằm ở cuối.
            """),
        effect=_md("""
            Relation card thường được tạo rất lâu sau các card khác (khi thêm một card type vào
            các note đã có), nên Anki xếp chúng sau mọi card mới khác. Bật mục này thì từ vừa mở
            hôm nay sẽ xuất hiện ngay trong buổi học tới, cạnh các card khác của nó. Không card
            nào khác bị dời chỗ.
            """),
        example=_md("""
            Bạn còn 3.000 card word2mean mới đang chờ. Hôm nay "promise" được mở: bật mục này thì
            card wordweb của nó nằm trong số card mới đầu tiên bạn gặp; tắt thì nó đứng sau cả
            3.000 card kia.
            """),
    ),
    "daily_unlock_cap": SettingHelp(
        label="Số từ mở khóa mỗi ngày",
        what=_md("""
            Mỗi ngày tối đa chừng này từ được [mở khóa](../glossary/README.md#lock-and-unlock)
            [thẻ quan hệ](../glossary/README.md#relation-card), từ vững nhất trước ([stability](../glossary/README.md#fsrs-stability-and-retrievability)
            cao nhất, rồi đến khả năng nhớ cao nhất). "Ngày" là ngày của bộ sưu tập Anki, giống
            nhau trên mọi máy đồng bộ, và số đếm vẫn giữ sau khi khởi động lại. Đặt 0 thì không
            mở thêm từ nào.
            """),
        effect=_md("""
            Nó ngăn [lần kiểm tra](../glossary/README.md#relation-check) đầu tiên trên một bộ sưu tập lớn làm ngập hàng
            thẻ mới của bạn: mỗi thẻ được mở đến như một thẻ mới, cộng thêm vào số từ mới thường
            ngày (giới hạn thẻ mới / ngày của deck vẫn áp dụng). Những từ đã sẵn sàng nhưng vượt
            giới hạn thì vẫn khóa và chờ đến ngày sau.

            Giới hạn tính theo **từ**: một note type có ba card template quan hệ sẽ mở tới ba thẻ cho
            mỗi từ.
            """),
        example=_md("""
            Ngày đầu tiên, 300 từ của bạn đã vững. Với mặc định **10**, 10 từ vững nhất được mở
            hôm nay, 10 từ tiếp theo vào ngày mai, cứ thế: khoảng một tháng để mở hết, mỗi ngày
            khoảng 10 thẻ wordweb mới. Tăng lên 30 để xong trong khoảng mười ngày, nếu bạn chịu
            được thêm 30 thẻ mới mỗi ngày.
            """),
    ),
    "hold_below": SettingHelp(
        label="Tạm giữ thẻ quan hệ khi khả năng nhớ dưới",
        what=_md("""
            Với từ đã được mở thẻ quan hệ: vào ngày từ đó lung lay, các
            [thẻ quan hệ](../glossary/README.md#relation-card) đến hạn hôm nay của nó được
            [tạm giữ lại](../glossary/README.md#hold-back), tức bị [bury](../glossary/README.md#buried) tới ngày mai. Lung lay nghĩa
            là khả năng nhớ ([retrievability](../glossary/README.md#fsrs-stability-and-retrievability)) của
            [từ](../glossary/README.md#word-strength) thấp hơn giá trị này, hoặc một thẻ của nó đang learning /
            relearning, hoặc bạn vừa quên một thẻ của nó hôm nay ([lapse](../glossary/README.md#lapse)).
            """),
        effect=_md("""
            Hỏi về "hàng xóm" của một từ trong lúc bạn đang quên chính từ đó chỉ gây nhiễu, nên
            chúng chờ một ngày. Không có gì bị xếp lịch lại: Anki tự bỏ bury vào ngày hôm sau và
            ngày đến hạn giữ nguyên. Thẻ chưa đến hạn hôm nay và thẻ còn đang khóa không bị đụng
            tới.

            Nên để **thấp hơn**
            [Mở khóa thẻ quan hệ: khả năng nhớ của từ tối thiểu](setting:unlock_retrievability),
            để một từ quanh một con số không đổi trạng thái mỗi ngày.
            """),
        example=_md("""
            "resilient" đã được mở khóa từ lâu; thẻ truth của nó có S = 30 ngày. Bạn nghỉ bốn
            tháng: khi quay lại, R = 78.4 %, dưới 80 %, nên thẻ wordweb đến hạn hôm nay bị bury.
            Ngày mai nó quay lại. Nếu hôm đó bạn quên thẻ truth thì từ bị coi là lung lay bất kể
            R, và điều tương tự xảy ra.
            """),
    ),
    "slow_answer_ms": SettingHelp(
        label="Trả lời chậm khi quá",
        what=_md("""
            Dành cho [card template](../glossary/README.md#card-template) tự chạy bài kiểm tra nhỏ và báo kết quả
            ([điểm từ card template](../glossary/README.md#quiz-score)): câu trả lời đúng hết nhưng mất lâu hơn
            mức này được chấm **Hard** thay vì **Good**. Đặt 0: tốc độ không bao giờ tính.
            """),
        effect=_md("""
            Điểm được báo về được đổi thành một [mức chấm](../glossary/README.md#grade-buttons):

            | Kết quả | Mức chấm |
            |---|---|
            | đúng hết | Good, hoặc Hard nếu chậm hơn mức này |
            | đúng một phần | Hard |
            | sai hết | Again |

            Không bao giờ là Easy: bài kiểm tra trong card template cùng lắm là bài nhận diện. Mức chấm
            này thay cho nút trả lời được bấm tiếp theo, kể cả nút Good mà
            [Auto Flip](../glossary/README.md#auto-flip) bấm theo giờ, và FSRS học từ nó
            ([stability](../glossary/README.md#fsrs-stability-and-retrievability) tăng ít hơn sau Hard so với Good). Thẻ có card template không
            báo gì thì được chấm như bình thường.
            """),
        example=_md("""
            Một thẻ wordweb hỏi một từ đồng nghĩa, một từ trái nghĩa và một dạng word family.
            Bạn đúng cả 3 trong 25 giây: Good. Đúng cả 3 trong 75 giây: Hard (chậm hơn 60 giây).
            Đúng 2/3: Hard, dù nhanh đến đâu. Đúng 0/3: Again. Thời gian do card template đo, từ lúc
            hiện bài kiểm tra tới câu trả lời cuối của bạn.
            """),
    ),
    "expose_to_templates": SettingHelp(
        label="Báo giai đoạn cho card template",
        what=_md("""
            Đưa cho [card template](../glossary/README.md#card-template) của bạn
            [window.omniaMastery](../glossary/README.md#windowomniamastery) ở cả hai mặt thẻ: [giai đoạn](../glossary/README.md#stage),
            [dạng câu hỏi](../glossary/README.md#question-format), khả năng nhớ và stability của thẻ, cùng giai
            đoạn và khả năng nhớ của cả từ.
            """),
        effect=_md("""
            **Tắt**: card template không thấy gì và dùng cách dự phòng của riêng nó (thường là theo
            interval), nên giai đoạn và dạng câu hỏi không còn thay đổi thứ bạn thấy. Omnia cũng
            ngừng ghi lại giai đoạn từng thẻ đã hiện, thứ mà
            [biên độ đổi giai đoạn](setting:hysteresis_margin) dựa vào.

            Việc khóa, mở khóa, tạm giữ thẻ quan hệ và chấm điểm theo kết quả từ card template vẫn
            hoạt động dù bật hay tắt. Tắt đi để so sánh, hoặc khi đang sửa lỗi một card template.
            """),
        example=_md("""
            Thẻ word2mean của AnkiVocabulary dời khối được tô viền từ Definition sang Example 1
            rồi Example 2 khi thẻ đi từ meaning lên usage rồi transfer. Khi tắt cài đặt này, nó
            dời theo interval, và không lùi lại sau một kỳ nghỉ.
            """),
    ),
    "answer_field": SettingHelp(
        label="Field đáp án",
        what=_md("""
            Field của [note type](../glossary/README.md#note-type) này chứa thứ bạn phải nhớ ra: từ, cụm động
            từ, công thức. Chọn field này là bật [khung hỏi đáp](../glossary/README.md#answer-overlay) cho note
            type đó: Memory Stages tự đặt câu hỏi, [card template](../glossary/README.md#card-template) của bạn không
            cần sửa gì.
            """),
        effect=_md("""
            Ở mặt câu hỏi của các thẻ [core](../glossary/README.md#core-card) và [truth](../glossary/README.md#truth-card), một
            khung hiện ra dưới thẻ, theo [dạng câu hỏi](../glossary/README.md#question-format) thẻ đang tới lượt:

            - **choice**: nội dung field này cùng ba đáp án sai, dạng nút bấm;
            - **cued**: một gợi ý, rồi một nút để lật thẻ;
            - **produce**: một ô để gõ nội dung field này, hoặc, khi
              [cách trả lời](setting:answer_mode) là Say, lời nhắc nói to nó ra.

            Note có field đáp án trống thì không có khung. **(không chọn)** tắt khung cho note
            type này, và thẻ trông y như trước.
            """),
        example=_md("""
            Note type Phrasal Verbs có các field Phrasal (*give up*), Meaning và Meaning (vi):
            chọn **Phrasal**. Khi gõ, *Give Up!* vẫn tính là *give up* (không phân biệt hoa
            thường, khoảng trắng, dấu câu), nhưng gõ sai chính tả thì không: *giev up* là sai
            (khác Typing Accuracy, vốn chấm một lần gõ gần đúng là Hard). Các cách viết khác
            được chấp nhận thì ngăn bằng dấu chấm phẩy: *colour; color* chấp nhận cả hai. Dấu
            phẩy không ngăn cách viết, nên *Yes, please* và *1,000* mỗi cái là một đáp án.
            """),
    ),
    "cue_field": SettingHelp(
        label="Field gợi ý",
        what=_md("""
            Không bắt buộc. Field được hiện làm gợi ý khi thẻ được hỏi dạng
            [cued](../glossary/README.md#question-format): một bản dịch, một định nghĩa, chữ cái đầu.
            """),
        effect=_md("""
            **(không chọn)**, hoặc note có field này trống: gợi ý là chữ cái đầu của đáp án,
            mỗi chữ còn lại là một dấu gạch dưới: *give up* → **g___ u_**. Khi đã chọn
            [field cụm từ gợi ý](setting:cue_phrases_field) và đáp án có chứa một cụm trong đó,
            gợi ý đó được ưu tiên; field này chỉ dùng cho các note không tìm thấy cụm nào.

            Nếu chính gợi ý có chứa đáp án, ở bất kỳ dạng nào, phần đó cũng được che như vậy để
            gợi ý không lộ đáp án: *she gave up smoking* → *she g___ u_ smoking*. Không thể dùng
            chính field đáp án làm gợi ý: chọn nó ở đây sẽ có cảnh báo khi lưu, và chữ cái đầu
            được hiện thay.
            """),
        example=_md("""
            Phrasal Verbs: chọn **Meaning (vi)**. Thẻ *give up* hỏi dạng cued hiện
            *Gợi ý: từ bỏ* dưới thẻ; bạn nhớ ra *give up*, bấm **Show answer** rồi tự chấm (hoặc
            [Auto Flip](../glossary/README.md#auto-flip) chấm).
            """),
    ),
    "choices_field": SettingHelp(
        label="Field lựa chọn",
        what=_md("""
            Không bắt buộc. Field chứa các đáp án sai cho
            [dạng câu hỏi](../glossary/README.md#question-format) **choice**, viết theo một trong ba cách:

            - trên một dòng, ngăn bằng hai gạch đứng: `give in || give out || take up`;
            - mỗi dòng một lựa chọn;
            - JSON có danh sách `options` (field quiz của AnkiVocabulary dùng được ngay).

            Danh sách có thể chứa cả đáp án đúng; nó được bỏ ra khỏi các đáp án sai.
            """),
        effect=_md("""
            Thẻ hỏi dạng choice hiện đáp án và ba đáp án sai, theo một thứ tự giữ nguyên trong
            lúc thẻ đang hiện và đổi từ lần ôn này sang lần sau. Nếu ghi ít hơn ba đáp án sai,
            phần còn thiếu lấy từ đáp án của các note khác cùng note type.

            **(không chọn)**: mọi đáp án sai đều là đáp án của note khác, ưu tiên cái dễ nhầm
            nhất (cùng chữ cái đầu, cùng số từ, độ dài gần bằng). Nếu note type có ít hơn bốn
            note có đáp án, thẻ được hỏi dạng cued thay vào.
            """),
        example=_md("""
            Phrasal Verbs không có field lựa chọn: thẻ *give up* đưa ra *give in*, *give out*
            và *give away* bên cạnh *give up*, lấy từ các note khác của bạn. Chọn ở đây một
            field Family ghi `give in || give out || take up` thì ba cụm đó là các lựa chọn.
            """),
    ),
    "answer_mode": SettingHelp(
        label="Cách trả lời",
        what=_md("""
            Bạn trả lời các thẻ của [note type](../glossary/README.md#note-type) này thế nào: **Type** (gõ
            đáp án, mặc định) hay **Say** (nói to ra). Chọn Say cho những đáp án là câu bạn
            luyện nói, như câu trả lời phỏng vấn.
            """),
        effect=_md("""
            Với **Say**, [khung hỏi đáp](../glossary/README.md#answer-overlay) đổi hai dạng câu hỏi:

            - **produce**: không có ô gõ. Khung nhắc bạn nói to đáp án, rồi xem nó. Không có gì
              được đo: nút bạn bấm chấm thẻ, hoặc Good của [Auto Flip](../glossary/README.md#auto-flip).
            - **cued**: bạn nói cả câu trả lời dựa vào gợi ý, bấm **Xem các phần còn thiếu**, bỏ
              chọn những phần bạn chưa nói được rồi bấm **Xong**. Tỉ lệ phần bạn giữ chọn
              chấm thẻ, như một [điểm từ card template](../glossary/README.md#quiz-score): đủ cả là Good
              (Hard nếu chậm), được một phần là Hard, không phần nào là Again. Khi Auto Flip tự
              lật mặt câu hỏi của thẻ (chế độ Auto), thẻ cued được hỏi kiểu rảnh tay: gợi ý,
              một khoảng dừng, rồi đáp án, và không có gì được đo. Ở chế độ Semi-auto bạn tự
              lật mặt câu hỏi, nên bạn vẫn được hỏi để đánh dấu.

            **choice** giữ nguyên. Với **Type**, khung hoạt động như mô tả ở
            [field đáp án](setting:answer_field).
            """),
        example=_md("""
            Một note type phỏng vấn có đáp án *I start by listening first, then I propose one
            concrete fix* và các cụm chính *listening first || one concrete fix*: hôm hỏi
            dạng cued, gợi ý là *I start by l________ f____, then I propose o__ c_______ f__*.
            Bạn nói cả câu, xem các phần còn thiếu, rồi bỏ chọn *one concrete fix* vì bạn đã
            nói khác đi: giữ 1 trên 2, nên thẻ được chấm Hard.
            """),
    ),
    "cue_phrases_field": SettingHelp(
        label="Field cụm từ gợi ý",
        what=_md("""
            Không bắt buộc. Field liệt kê các cụm từ chính của đáp án, viết như
            [field lựa chọn](setting:choices_field): `listening first || one concrete fix`,
            mỗi dòng một cụm, hoặc JSON.
            """),
        effect=_md("""
            Ở thẻ [cued](../glossary/README.md#question-format), gợi ý trở thành chính đáp án với các cụm đó bị
            che, để bạn vừa nói cả câu vừa nhớ ra những chữ còn thiếu. Một cụm được tìm thấy ở
            bất kỳ dạng nào (*gave up* cho *give up*); cụm không có trong đáp án thì bỏ qua.
            Note không tìm thấy cụm nào dùng [field gợi ý](setting:cue_field) hoặc chữ cái đầu.
            Khi [cách trả lời](setting:answer_mode) là Say, các cụm bị che cũng là những phần
            bạn đánh dấu sau khi xem chúng.
            """),
        example=_md("""
            Đáp án *We shipped it in two weeks by cutting the scope early*, các cụm chính *two
            weeks || cutting the scope*: gợi ý là *We shipped it in t__ w____ by c______ t__
            s____ early*.
            """),
    ),
    "group_field": SettingHelp(
        label="Field nhóm",
        what=_md("""
            Không bắt buộc. Field có giá trị chia các note thành nhóm: một phần, một chương,
            một bài.
            """),
        effect=_md("""
            Khi các đáp án sai của [dạng câu hỏi](../glossary/README.md#question-format) **choice** lấy từ note
            khác, các note cùng nhóm được dùng trước, để các lựa chọn trông giống đáp án; nhóm có quá ít note thì note khác
            bù vào. Note để trống field này không thuộc nhóm nào.
            """),
        example=_md("""
            Các note phỏng vấn có field Section (*Behavioural*, *System design*): câu trả lời
            behavioural nhận các câu trả lời behavioural khác làm đáp án sai, không phải một
            bước thiết kế.
            """),
    ),
    "distinct_field": SettingHelp(
        label="Field phân biệt",
        what=_md("""
            Không bắt buộc. Field có giá trị mà một đáp án sai không bao giờ được trùng: một
            chủ đề, chính câu hỏi.
            """),
        effect=_md("""
            [Dạng câu hỏi](../glossary/README.md#question-format) **choice** không bao giờ đưa đáp án của một
            note khác có cùng giá trị ở field này làm đáp án sai. Dùng nó khi nhiều note trả lời cùng một câu hỏi, nên đáp án của
            chúng đều đúng. Note để trống field này không loại gì ra. Không được trùng với
            [field nhóm](setting:group_field).
            """),
        example=_md("""
            Ba note thuộc chủ đề *Why this role* đều là câu trả lời tốt cho nó. Chọn **Topic**
            làm field phân biệt thì không note nào trong số đó bị đưa ra làm đáp án sai cho
            note khác.
            """),
    ),
    "overlay": SettingHelp(
        label="Hiện khung hỏi đáp",
        what=_md("""
            Bật hoặc tắt [khung hỏi đáp](../glossary/README.md#answer-overlay) cho [note type](../glossary/README.md#note-type)
            này, vẫn giữ các field bạn đã chọn.
            """),
        effect=_md("""
            Mặc định bật ngay khi đã chọn [field đáp án](setting:answer_field). Tắt đi cho note
            type có [card template](../glossary/README.md#card-template) đã tự hỏi theo
            [dạng câu hỏi](../glossary/README.md#question-format), để câu hỏi không bị hỏi hai lần. Giai đoạn,
            thẻ quan hệ và chấm theo [điểm từ card template](../glossary/README.md#quiz-score) vẫn hoạt động dù
            bật hay tắt.
            """),
        example=_md("""
            Card template của bộ mẫu AnkiVocabulary tự đọc dạng câu hỏi và tự vẽ các lựa chọn: để tắt
            cho nó. Note type Phrasal Verbs của riêng bạn có card template đơn giản: để bật.
            """),
    ),
    "overlay_templates": SettingHelp(
        label="Khung hỏi đáp trên loại thẻ này",
        what=_md("""
            Mỗi [card template](../glossary/README.md#card-template) có một công tắc cạnh vai trò của nó: có vẽ
            [khung hỏi đáp](../glossary/README.md#answer-overlay) trên các thẻ của loại đó hay không.
            """),
        effect=_md("""
            Mặc định bật cho loại thẻ [core](../glossary/README.md#core-card) và [truth](../glossary/README.md#truth-card), tắt
            cho loại [relation](../glossary/README.md#relation-card) và Không dùng, và đi theo vai trò bạn đổi cho
            tới khi bạn tự bật tắt nó. Thẻ có sẵn ô gõ của Anki ở mặt trước thì không có ô thứ
            hai: khi tới lượt produce, Typing Accuracy đo ô đó và không vẽ khung.
            """),
        example=_md("""
            Phrasal Verbs: bật cho *Meaning → Phrasal* (Truth) và *Example sentence* (Core), tắt
            cho *Same verb, other particles* (Relation) và *Listening* (Không dùng). Tắt ở
            *Example sentence* nếu thẻ đó chỉ để đọc rồi lật.
            """),
    ),
}

TEXT = HelpText(
    code="vi",
    settings=_SETTINGS,
    sections={
        "stages": (
            "Giai đoạn: thẻ tập trung vào điều gì",
            "Giai đoạn cho card template biết nên hiện gì: định nghĩa (meaning), câu ví dụ (usage) "
            "hay câu hỏi khó hơn (transfer).",
        ),
        "format": (
            "Dạng câu hỏi",
            "Card template nên hỏi thẻ đang hiện thế nào: chọn đáp án, trả lời có gợi ý, hay tự nhớ "
            "ra.",
        ),
        "relations": (
            "Thẻ quan hệ: mở khóa và tạm giữ",
            "Khi nào thẻ đồng nghĩa, trái nghĩa, word family của một từ được mở, và khi nào "
            "chúng phải chờ một ngày.",
        ),
        "grading": (
            "Chấm điểm thẻ tương tác",
            "Dành cho card template tự chạy bài kiểm tra nhỏ và báo điểm.",
        ),
        "templates": (
            "Card template",
            "Những gì Omnia báo cho card template của bạn.",
        ),
    },
    units={
        "days": " ngày",
        "percent": " %",
        "points": " điểm",
        "seconds": " giây",
        "words": " từ",
        "switch": "",
    },
    ui={
        "window_title": "Memory Stages — cài đặt",
        "heading": "Memory Stages",
        "intro": (
            "Card template và thẻ quan hệ đi theo việc bạn nhớ từng thẻ tới đâu ngay lúc này, không "
            "theo interval dài bao nhiêu. Dùng được với mọi note type: thêm nó, rồi chọn mỗi card "
            "template của nó dùng để làm gì (vai trò của nó; vai trò không phải là field). Muốn "
            "Memory Stages tự hỏi trong một khung, chọn field nào của bạn chứa đáp án ở Khung hỏi "
            "đáp. Bấm vào tên một cài đặt để xem giải thích đầy đủ."
        ),
        "language": "Ngôn ngữ:",
        "terms_button": "Thuật ngữ",
        "note_types": "Note type",
        "note_types_hint": (
            "Note type trong danh sách sẽ được quản lý. Gỡ một note type ra vẫn giữ vai trò "
            "của nó cho lần sau."
        ),
        "note_types_search": "Tìm note type…",
        "note_types_add": "Thêm",
        "note_types_empty": "Tìm một note type ở ô phía trên để thêm vào.",
        "note_types_remove": "Gỡ khỏi danh sách",
        "note_types_missing_tip": (
            "Note type này không có trong bộ sưu tập này (đã đổi tên, đã xóa, hoặc của thiết "
            "bị khác). Vai trò của nó vẫn được giữ."
        ),
        "templates": "Card template và vai trò",
        "no_templates": "Note type này không có card template nào ở đây.",
        "no_note_type": "Chọn một note type ở bên trái.",
        "formats_label": "Dạng câu hỏi thẻ hiển thị được",
        "roles_title": "Các vai trò",
        "roles": _md("""
            - **[Core](../glossary/README.md#core-card)**: kiểm tra chính từ đó (từ → nghĩa, điền chỗ trống).
            - **[Truth](../glossary/README.md#truth-card)**: thẻ bạn gõ lại từ; độ vững của từ đọc từ thẻ này.
            - **[Relation](../glossary/README.md#relation-card)**: đồng nghĩa, trái nghĩa, word family; bị khóa
              tới khi từ đã vững.
            - **Không dùng**: không tính vào độ vững của từ.
            """),
        "role_core": "Core",
        "role_truth": "Truth (thẻ gõ)",
        "role_relation": "Relation",
        "role_unused": "Không dùng",
        "missing_suffix": " — không có trong bộ sưu tập này",
        "stale_suffix": " — không có trong note type này",
        "link_tip": "Bấm để xem giải thích đầy đủ",
        "facts": "Hiện tại: {current} · Mặc định: {default} · Lưu là `{key} = {stored}`",
        "help_window": "Memory Stages — giải thích",
        "back": "Quay lại",
        "what": "Đây là gì",
        "effect": "Nó thay đổi gì trên thẻ của bạn",
        "example": "Ví dụ",
        "terms": "Thuật ngữ dùng ở đây",
        "overlay_box": "Khung hỏi đáp",
        "overlay_hint": (
            "Memory Stages tự đặt câu hỏi, trong một khung dưới thẻ: không cần sửa card template. "
            "Chọn field cần nhớ; các mục còn lại không bắt buộc."
        ),
        "overlay_column": "Khung",
        "field_none": "(không chọn)",
        "cue_auto": "(không chọn: chữ cái đầu, g___ u_)",
        "choices_auto": "(không chọn: đáp án của note khác)",
        "cue_phrases_auto": "(không chọn: field gợi ý)",
        "group_none": "(không chọn: mọi note như nhau)",
        "distinct_none": "(không chọn: không loại gì)",
        "mode_type": "Gõ (Type)",
        "mode_say": "Nói (Say)",
        "checks_title": "Kiểm tra note type này",
        "checks_none": "Không thấy vấn đề nào.",
        "warn_no_main": (
            "Không loại thẻ nào là Truth hay Core, nên độ vững của note không đọc được từ đâu."
        ),
        "warn_truth_untyped": (
            "Loại thẻ Truth \u201c{template}\u201d không có ô gõ, mà Auto Flip lại chấm deck "
            "của nó. Thẻ sẽ được chấm Good theo hẹn giờ, điều đó không nói gì về việc bạn nhớ."
        ),
        "warn_relation_main": (
            "Loại thẻ Relation \u201c{template}\u201d hỏi đáp án giống hệt "
            "\u201c{main}\u201d. Nó giống một thẻ chính: đổi sang vai trò Core hoặc Truth?"
        ),
        "warn_answer_missing": (
            "Field đáp án \u201c{field}\u201d không phải là field của note type này."
        ),
        "warn_answer_empty": (
            "Field đáp án \u201c{field}\u201d trống ở {percent} % số note đã kiểm tra "
            "({count} trên {total}); các thẻ đó không có khung hỏi đáp."
        ),
        "warn_cue_is_answer": (
            "Field gợi ý chính là field đáp án \u201c{field}\u201d, nên gợi ý sẽ lộ đáp án. "
            "Chữ cái đầu được hiện thay."
        ),
        "warn_cue_missing": (
            "Field gợi ý \u201c{field}\u201d không phải là field của note type này."
        ),
        "warn_choices_missing": (
            "Field lựa chọn \u201c{field}\u201d không phải là field của note type này."
        ),
        "warn_overlay_cloze": (
            "Đây là note type cloze: mỗi thẻ che một phần khác nhau của cùng một field, điều "
            "mà một field đáp án không thể chứa. Khung hỏi đáp không hữu ích ở đây; hãy tắt nó."
        ),
        "warn_template_reports": (
            "Loại thẻ \u201c{template}\u201d tự chạy bài kiểm tra và tự báo điểm, nên khung hỏi "
            "đáp không được vẽ trên nó (hai bài kiểm tra sẽ hỏi hai lần)."
        ),
        "warn_choices_unreadable": (
            "Field lựa chọn \u201c{field}\u201d không đọc được ở {percent} % số note có ghi "
            "nó ({count} trên {total}). Hãy ghi dạng a || b || c, mỗi dòng một lựa chọn, hoặc "
            "JSON có danh sách options."
        ),
        "warn_cue_phrases_missing": (
            "Field cụm từ gợi ý \u201c{field}\u201d không phải là field của note type này."
        ),
        "warn_cue_phrases_unmatched": (
            "Không cụm nào trong \u201c{field}\u201d có trong đáp án ở {percent} % số note có "
            "ghi nó ({count} trên {total}); các thẻ đó lấy field gợi ý hoặc chữ cái đầu làm "
            "gợi ý."
        ),
        "warn_group_missing": (
            "Field nhóm \u201c{field}\u201d không phải là field của note type này."
        ),
        "warn_distinct_missing": (
            "Field phân biệt \u201c{field}\u201d không phải là field của note type này."
        ),
        "warn_group_is_distinct": (
            "\u201c{field}\u201d vừa là field nhóm vừa là field phân biệt, nên nhóm không bao "
            "giờ được dùng. Hãy chọn field khác cho một trong hai."
        ),
        "warn_spoken_auto_flip": (
            "Đáp án được nói to và Auto Flip, ở chế độ Auto, tự lật mặt câu hỏi của "
            "\u201c{template}\u201d. Trong lúc đó, thẻ cued được hỏi kiểu rảnh tay và không "
            "có gì đo nó. Để đánh dấu những phần bạn đã nói, chuyển Auto Flip sang chế độ "
            "Semi-auto, hoặc tạm dừng nó (Ctrl+J)."
        ),
    },
)
