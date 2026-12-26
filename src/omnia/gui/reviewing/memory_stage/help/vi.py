"""Vietnamese texts of the Memory Stages settings page (see :mod:`.book` for the format).

A translation of :mod:`.en`, entry for entry; the protected terms stay in English.
"""

from __future__ import annotations

from textwrap import dedent

from omnia.gui.reviewing.memory_stage.help.book import HelpText, SettingHelp

_SR = "../glossary/README.md#fsrs-stability-and-retrievability"


def _md(text: str) -> str:
    return dedent(text).strip()


_SETTINGS = {
    "choice_below": SettingHelp(
        label="Choice khi khả năng nhớ dưới",
        what=_md(f"""
            Thẻ có khả năng nhớ lúc này ([retrievability]({_SR})) dưới mức này được hỏi dạng
            [choice](terms.md#choice): bốn lựa chọn. Thẻ mới, đang học, học lại, và thẻ bạn
            vừa quên hôm nay luôn là choice.
            """),
        effect=_md("""
            **Tăng lên** để quay về lựa chọn sớm hơn sau một thời gian nghỉ; **giảm xuống** để
            giữ gợi ý hoặc ô gõ lâu hơn.
            """),
        example=_md("""
            Với 70 %: một từ tám tháng không gặp còn 65 % và quay lại thành bốn lựa chọn; ở
            75 % nó có gợi ý.
            """),
    ),
    "type_stability_days": SettingHelp(
        label="Gõ từ stability",
        what=_md(f"""
            [Stability]({_SR}) thẻ cần để được hỏi ở [dạng gõ](terms.md#type-form): không gợi
            ý, gõ (hoặc nói) đáp án từ trí nhớ. Thẻ cũng cần
            [Gõ từ khả năng nhớ](setting:type_retrievability).
            """),
        effect=_md("""
            Dưới mức này thẻ được hỏi kèm [cue](terms.md#cue). Mức cao giữ gợi ý lâu hơn; mức
            thấp bắt bạn tự nhớ ra đáp án sớm hơn.
            """),
        example=_md("""
            Với 7 ngày: ba ngày sau khi học một từ (S = 2,3 ngày) bạn có gợi ý; hai tuần sau
            (S = 11 ngày) bạn gõ ra.
            """),
    ),
    "type_retrievability": SettingHelp(
        label="Gõ từ khả năng nhớ",
        what=_md(f"""
            Khả năng nhớ lúc này ([retrievability]({_SR})) thẻ cần để ở
            [dạng gõ](terms.md#type-form), cùng với
            [Gõ từ stability](setting:type_stability_days).
            """),
        effect=_md("""
            Sau thời gian nghỉ R giảm: thẻ dưới mức này lại được hỏi kèm gợi ý cho tới khi một
            lượt ôn tốt nâng nó lên.
            """),
        example=_md("""
            Với 85 %: thẻ có S = 46 ngày, hai tháng sau lượt ôn cuối còn 85 %, vẫn được gõ.
            """),
    ),
    "unlock_stability_days": SettingHelp(
        label="Vững từ stability",
        what=_md(f"""
            [Stability]({_SR}) làm thẻ [vững](terms.md#secure), cùng với
            [Vững từ khả năng nhớ](setting:unlock_retrievability). Thẻ vững mở các thẻ đang
            chờ nó trong note.
            """),
        effect=_md("""
            Mức cao giữ thẻ tiếp theo của [chuỗi mở khóa](terms.md#unlock-chain) bị khóa lâu
            hơn.
            """),
        example=_md("""
            Với 21 ngày: một từ ôn tốt khoảng một tháng thì mở thẻ tiếp theo.
            """),
    ),
    "unlock_retrievability": SettingHelp(
        label="Vững từ khả năng nhớ",
        what=_md(f"""
            Khả năng nhớ lúc này ([retrievability]({_SR})) thẻ cần để
            [vững](terms.md#secure).
            """),
        effect=_md("""
            Giữ nó bằng hoặc cao hơn [Tạm giữ dưới](setting:hold_below), để thẻ vừa mở không
            bị giữ lại ngay hôm sau.
            """),
        example=_md("""
            Với 85 %: thẻ có S = 30 ngày ôn đúng ngày đến hạn còn 90 %: vững.
            """),
    ),
    "daily_unlock_cap": SettingHelp(
        label="Số note mở mỗi ngày",
        what=_md("""
            Mỗi ngày tối đa chừng này note của note type này mở một thẻ đang chờ, mạnh nhất
            trước (xem [chuỗi mở khóa](terms.md#unlock-chain)).
            """),
        effect=_md("""
            Lần chạy đầu trên bộ sưu tập lớn không làm ngập thẻ mới. 0: không mở gì.
            """),
        example=_md("""
            Với 10: hôm nay 40 note sẵn sàng; 10 note mở ngay, số còn lại trong các ngày sau.
            """),
    ),
    "cue_penalties": SettingHelp(
        label="Phạt điểm cue",
        what=_md("""
            Câu trả lời kèm gợi ý bị trừ bao nhiêu, theo từng [kiểu gợi ý](terms.md#cue-style)
            (trừ điểm trợ giúp, xem [phạt cue](terms.md#cue-penalty)).
            """),
        effect=_md("""
            Gợi ý lộ càng nhiều thì càng ít giá trị: điểm Answer Grading đo từ câu bạn gõ bị
            hạ trước khi thành mức chấm. Bản thân Memory Stages không chấm gì.
            """),
        example=_md("""
            Gõ đúng hoàn toàn (100 %) với điền chỗ trống (5 %): 95 %. Nếu Easy từ 95 % thì là
            Easy; với xáo chữ (10 %) còn 90 %: Good.
            """),
    ),
    "hold_below": SettingHelp(
        label="Tạm giữ dưới",
        what=_md(f"""
            Thẻ đã mở mà thẻ đi trước nó có khả năng nhớ ([retrievability]({_SR})) thấp hơn
            mức này, hoặc bạn vừa quên nó, bị [tạm giữ lại](terms.md#hold-back) trong ngày.
            """),
        effect=_md("""
            Ngày mai nó quay lại; không đổi lịch ôn.
            """),
        example=_md("""
            Với 80 %: sau một tháng nghỉ một từ còn 76 %; thẻ đồng nghĩa của nó chờ một ngày.
            """),
    ),
    "release_to_front": SettingHelp(
        label="Thẻ vừa mở lên trước",
        what=_md("""
            Thẻ được [chuỗi mở khóa](terms.md#unlock-chain) mở sẽ lên đầu hàng thẻ mới.
            """),
        effect=_md("""
            Nó xuất hiện ở buổi học tới cùng các thẻ khác của note. Tắt: nó giữ chỗ cũ.
            """),
        example=_md("""
            Một template thêm vào 3.000 note: nếu không, thẻ của nó phải chờ sau mọi thẻ mới
            khác.
            """),
    ),
    "choice_spoken_penalty": SettingHelp(
        label="Nói đáp án ở choice: phạt",
        what=_md("""
            Trừ điểm trợ giúp cho câu trả lời bạn NÓI ở một [choice](terms.md#choice) thay vì
            bấm, khi Voice Answer chấm nó.
            """),
        effect=_md("""
            Điểm của Voice Answer × (1 − mức này). 0 (mặc định): không trừ, nên nói đúng hoàn
            toàn vẫn có thể đạt Easy. Một lần bấm không bao giờ bị trừ mức này.
            """),
        example=_md("""
            Với 20 %: nói được 95 % còn 76 %: Hard với các dải mặc định của Voice Answer (Good
            từ 80 %). Cũng câu đó mà bấm: 100 %, Good.
            """),
    ),
    "level_two_reward": SettingHelp(
        label="Thưởng Level 2",
        what=_md("""
            Điểm thưởng cho câu trả lời ở một lượt [Level 2](terms.md#level-2): hỏi một đáp án
            khác của note khó hơn hỏi đáp án của chính nó, nên điểm của mỗi bộ chấm được nâng
            lên trước khi thành mức chấm. Câu gõ, câu chọn và câu nói đều được thưởng.
            """),
        effect=_md("""
            Điểm s (sau khi trừ phạt gợi ý, nếu có) thành **R + (1 − R) × s**, với R là mức
            thưởng này. Thưởng lấp một phần chỗ điểm còn thiếu: điểm càng thấp càng được cộng
            nhiều, và câu đúng hoàn toàn vẫn là 100 %. Điểm thấp nhất là R, nên với 50 %, trả
            lời sai được Hard với các dải mặc định chứ không phải Again. 0: không thưởng. Mỗi
            bộ chấm vẫn chấm theo các dải của riêng nó; không nút nào bị ép.
            """),
        example=_md("""
            Với 50 %:

            | Điểm đo được | Điểm được chấm | Được cộng |
            |---|---|---|
            | 100 % | 100 % | 0 |
            | 95 % | 97,5 % | +2,5 |
            | 75 % | 87,5 % | +12,5 |
            | 40 % | 70 % | +30 |
            | 0 % | 50 % | +50 |

            Nói một từ đồng nghĩa được 79 % với gợi ý fill-blanks (5 %): 0,50 + 0,50 × 0,95 ×
            0,79 = 87,5 %, Good. Không có thưởng thì chỉ 75 %, Hard.
            """),
    ),
    "answer_field": SettingHelp(
        label="Field câu trả lời",
        what=_md("""
            Field mà thẻ này hỏi bạn nhớ ra ([field câu trả lời](terms.md#answer-field)). Không
            chọn: thẻ tự nó không hỏi gì, chỉ các cặp đổi field có thể thay đổi nó.
            """),
        effect=_md("""
            Khi có, thẻ được hỏi dạng [choice](terms.md#choice), [cue](terms.md#cue) hoặc gõ,
            theo mức nhớ, luôn trong một ô: ô gõ riêng của template, nếu không có thì một ô được
            thêm vào thẻ (card template của bạn không bao giờ bị sửa). Ở cue, ô nằm trên dòng gợi
            ý. Nói đáp án thì Voice Answer gõ giúp. Field liệt kê nhiều mục (a || b, hoặc một
            danh sách) là một đáp án: hiện các mục tách nhau (a · b), và gợi ý từng mục một.
            """),
        example=_md("""
            mean2word với Word: một từ mới hiện bốn từ để chọn.
            """),
    ),
    "choices_field": SettingHelp(
        label="Lựa chọn lấy từ",
        what=_md("""
            Field chứa các phương án sai cho [choice](terms.md#choice). Không chọn: đáp án của
            các note khác cùng note type.
            """),
        effect=_md("""
            Viết dạng a || b || c, mỗi dòng một phương án, hoặc JSON có danh sách options.
            """),
        example=_md("""
            Word (quiz) chứa “recover || resist || reside”.
            """),
    ),
    "cue_style": SettingHelp(
        label="Gợi ý",
        what=_md("""
            Cách [cue](terms.md#cue) che đáp án ([kiểu gợi ý](terms.md#cue-style)): điền chỗ
            trống, chữ đầu và cuối, nửa đầu, xáo chữ, hoặc Ngẫu nhiên.
            """),
        effect=_md("""
            Ngẫu nhiên chọn một kiểu mỗi lượt ôn, trong các kiểu hợp với đáp án. Mỗi kiểu có
            [phạt cue](terms.md#cue-penalty) riêng.
            """),
        example=_md("""
            resilient: điền chỗ trống r e _ i _ _ e _ t; nửa đầu r e s i _ _ _ _ _.
            """),
    ),
    "group_field": SettingHelp(
        label="Nhóm lựa chọn theo",
        what=_md("""
            Phương án sai của một [choice](terms.md#choice) được lấy trước từ các note có cùng
            giá trị ở field này với thẻ đang hỏi, nên các lựa chọn khó phân biệt hơn. Khi nhóm
            đó không đủ, phần còn lại lấy từ mọi note khác. Note để trống field này không thuộc
            nhóm nào. Lựa chọn ghi sẵn trong **Lựa chọn lấy từ** được giữ nguyên: chỉ các lựa
            chọn thêm từ note khác mới được nhóm.
            """),
        effect=_md("""
            Các lựa chọn cùng nhóm trông giống nhau: bạn phải nhớ ra đáp án chứ không loại trừ
            những cái lạc loài.
            """),
        example=_md("""
            `Topic`: một từ có Topic là "Health" nhận phương án sai từ các từ "Health" khác
            trước, không phải từ "Travel" hay "Work".
            """),
    ),
    "distinct_field": SettingHelp(
        label="Tách lựa chọn theo",
        what=_md("""
            Phương án sai của một [choice](terms.md#choice) không bao giờ có cùng giá trị field
            này với thẻ đang hỏi, nên một đáp án gần đúng không bao giờ bị đưa ra như một
            phương án sai. Note để trống field này không tách gì. Lựa chọn ghi sẵn trong
            **Lựa chọn lấy từ** được giữ nguyên: chỉ các lựa chọn thêm từ note khác mới được
            tách.
            """),
        effect=_md("""
            Các từ cùng họ, hay các note cùng chủ đề, thường có đáp án cũng đúng; cài đặt này
            giữ chúng khỏi lựa chọn của nhau.
            """),
        example=_md("""
            `Word (family)`: "resilient" và "resilience" đều ghi "resilient" ở đó, nên
            "resilience" không bao giờ là phương án sai cho "resilient".
            """),
    ),
    "front_swaps": SettingHelp(
        label="Đổi ở mặt trước",
        what=_md("""
            Các nhóm field: khi thẻ tới [Đổi khi](setting:swap_when), mặt trước thỉnh thoảng
            hiện một field khác thay cho field nó đang hiện ([đổi field](terms.md#swap)), có che
            đáp án trong đó. Bạn luôn trả lời field câu trả lời: đổi field chỉ thay manh mối
            mặt trước hiện ra. Field nào cũng thay được cho field nào, dù chứa gì. Mũi tên giữa
            hai field là một nút: → đặt field thứ hai vào chỗ field thứ nhất; ↔ đổi hai chiều,
            mỗi field vào chỗ của field kia ở nơi mặt trước hiện nó. **+** liên kết thêm một cặp
            vào nhóm: nó được đổi mỗi khi nhóm được đổi, nên câu và audio của nó đổi cùng nhau.
            """),
        effect=_md("""
            Khi có nhiều nhóm, mỗi lượt ôn có đổi chọn ngẫu nhiên một trong các nhóm mà note có
            điền field thứ hai, nhóm nào cũng có cơ hội như nhau, và đổi mọi cặp của nhóm. Hai
            field chứa loại nội dung khác nhau (chữ, audio, ảnh) được cảnh báo; nằm trong thẻ
            HTML hay script, nơi chỉ một loại dùng được, thì bị từ chối. Trước khi lưu một thay
            đổi, mỗi nhóm được thử trên tối đa 20 note của bạn: nhóm làm hỏng thẻ hoặc làm mặt
            trước trống bị từ chối, nhóm mà đáp án vẫn hiện thì có cảnh báo. Lỗi trong script
            riêng của template không phát hiện được theo cách này.
            """),
        example=_md("""
            Definition → Example 1, liên kết thêm Definition (audio) → Example 1 (audio): lượt
            ôn có đổi hiện câu ví dụ, từ bị che, và phát audio của nó.
            """),
    ),
    "back_swaps": SettingHelp(
        label="Đổi ở mặt sau",
        what=_md("""
            Các nhóm field, như ở mặt trước, cho mặt sau: khi thẻ tới [Đổi khi](setting:swap_when),
            mặt sau thỉnh thoảng hiện hoặc phát một field khác thay cho field nó đang hiện
            ([audio mặt sau](terms.md#back-audio) là trường hợp thường gặp). → đặt field thứ hai
            vào chỗ field thứ nhất, ↔ đổi hai chiều, **+** liên kết thêm một cặp đổi cùng nó.
            """),
        effect=_md("""
            Mỗi lượt ôn có đổi chọn ngẫu nhiên một trong các nhóm mà note có điền field thứ hai,
            nhóm nào cũng có cơ hội như nhau; note để trống field đó thì hiện field thứ nhất.
            Field câu trả lời chỉ được đổi chỗ (↔): mặt sau luôn vẫn hiện đáp án. Trước khi lưu
            một thay đổi, mỗi nhóm được thử trên tối đa 20 note của bạn: nhóm làm hỏng thẻ bị
            từ chối.
            """),
        example=_md("""
            Example 1 (audio) ↔ Example 2 (audio): khoảng 7/10 lần mặt sau phát hai ví dụ theo
            thứ tự ngược lại, mỗi cái một lần.
            """),
    ),
    "swap_share": SettingHelp(
        label="Tỉ lệ đổi",
        what=_md("""
            Tỉ lệ lượt ôn có đổi khi thẻ đã tới [Đổi khi](setting:swap_when): các lượt đó dùng
            field thứ hai của một cặp, các lượt còn lại giữ field thứ nhất. Trước đó luôn dùng
            field thứ nhất. Mặt trước và mặt sau quyết định riêng ([đổi field](terms.md#swap)).
            """),
        effect=_md("""
            0 % không bao giờ đổi; 100 % luôn đổi, khi field thứ hai của một cặp có dữ liệu. Cặp
            được chọn cố định theo từng lượt ôn, nên câu hỏi và đáp án khớp nhau.
            """),
        example=_md("""
            70 %: 70 % lượt ôn sau mốc Đổi khi hỏi từ Example 1 và 30 % giữ định nghĩa.
            """),
    ),
    "swap_when": SettingHelp(
        label="Đổi khi",
        what=_md(f"""
            Trí nhớ một thẻ cần có trước khi bắt đầu đổi field: [stability]({_SR}) và khả năng
            nhớ ngay lúc này. Khi bạn chưa đặt ở đây, nó theo dòng **Gõ** của note type
            ([mức gõ](terms.md#type-form)) và đổi theo dòng đó; **Giống mức Gõ** nối lại.
            """),
        effect=_md("""
            Dưới mốc này, mặt trước và mặt sau luôn hiện field thứ nhất. Thẻ mới, đang học hoặc
            học lại không bao giờ đổi, và một lượt [Level 2](terms.md#level-2) cũng không bao giờ
            đổi, dù trí nhớ thế nào: nó hỏi một đáp án khác, nên mặt trước giữ nguyên.
            """),
        example=_md("""
            Gõ từ S ≥ 7 ngày và R ≥ 85 %: một từ gõ tốt được một tuần bắt đầu hiện câu ví dụ. Đặt
            2 ngày ở đây thì câu ví dụ xuất hiện sau hai ngày, khi thẻ vẫn còn là cue.
            """),
    ),
    "unlocks_after": SettingHelp(
        label="Thứ tự thẻ",
        what=_md("""
            Trong mục **Mở khóa** của note type, mỗi card template cho biết nó mở sau thẻ nào:
            nó bị khóa trong mỗi note tới khi thẻ của template được chọn trong note đó
            [vững](terms.md#secure) ([chuỗi mở khóa](terms.md#unlock-chain)). *Luôn mở*: nó
            không chờ thẻ nào.
            """),
        effect=_md("""
            Note không có thẻ đó thì thẻ này luôn mở. Vòng lặp bị từ chối. Các card template chỉ
            khác nhau ở số thứ tự (Question 1, Question 2…) có thể được chờ cùng lúc: *mọi thẻ
            Question* thì nó mở khi thẻ cuối cùng trong số đó vững. Tab của mỗi card
            template cho thấy vị trí của nó: ● luôn mở, 🔒 đang chờ, 🔓 đã mở ở một số note.
            """),
        example=_md("""
            wordweb mở sau mean2word: mạng từ mở khi bạn gõ được từ.
            """),
    ),
    "forms_choice": SettingHelp(
        label="Choice — chọn trong các lựa chọn",
        what=_md("""
            Card template này có được hỏi dạng [choice](terms.md#choice) không: đáp án nằm
            giữa bốn lựa chọn. Đây là một trong các [dạng được chọn](terms.md#form-ticks); tùy
            chọn bên cạnh, **Lựa chọn lấy từ**, cho biết lựa chọn sai ở Level 1 lấy từ đâu.
            """),
        effect=_md("""
            Khi bỏ chọn, lượt cần choice sẽ được hỏi bằng dạng khó hơn kế tiếp đang được chọn
            (cue, nếu không thì gõ), và chỉ khi không còn dạng khó hơn mới dùng dạng dễ hơn. Các
            dấu chọn áp dụng ở cả hai [mức trả lời](terms.md#level-2).
            """),
        example=_md("""
            Bỏ chọn Choice: thẻ mới, lẽ ra có bốn lựa chọn, sẽ hiện cue.
            """),
    ),
    "forms_cue": SettingHelp(
        label="Cue — trả lời từ gợi ý",
        what=_md("""
            Card template này có được hỏi dạng [cue](terms.md#cue) không: đáp án bị che bớt
            chữ, theo [kiểu gợi ý](terms.md#cue-style) bên cạnh (**Gợi ý**).
            """),
        effect=_md("""
            Khi bỏ chọn, lượt cần cue sẽ phải gõ, hoặc nếu dạng gõ cũng bị bỏ chọn thì là
            choice. Choice không tìm đủ ba lựa chọn sai sẽ chuyển sang cue khi cue được chọn.
            """),
        example=_md("""
            Bỏ chọn Cue: thẻ đang ở giữa chặng (S = 3 ngày) phải gõ, không có gợi ý.
            """),
    ),
    "forms_type": SettingHelp(
        label="Gõ — trả lời không trợ giúp",
        what=_md("""
            Card template này có được hỏi bằng [dạng gõ](terms.md#type-form) không: gõ (hoặc
            nói) đáp án, không có gợi ý. Đây là dạng khó nhất.
            """),
        effect=_md("""
            Khi bỏ chọn, thẻ đã vững được hỏi bằng dạng dễ hơn gần nhất đang được chọn: cue,
            nếu không thì choice. Không chọn dạng nào cả thì Memory Stages không hỏi gì trên
            thẻ: thẻ hiện đúng như template.
            """),
        example=_md("""
            Chỉ chọn Choice: kể cả thẻ đã nhớ nhiều tháng vẫn là bốn lựa chọn.
            """),
    ),
    "answer_levels": SettingHelp(
        label="Mức trả lời",
        what=_md("""
            Một thẻ được hỏi ở một trong hai mức. [Level 1](terms.md#level-1) hỏi field câu
            trả lời của chính nó. Khi thẻ đã vững, [Level 2](terms.md#level-2) hỏi một đáp án
            khác của note (từ đồng nghĩa, trái nghĩa, cụm từ đi kèm), mỗi đáp án được thiết
            lập trong tab **Level 2**.
            """),
        effect=_md("""
            Hai tab nằm dưới **Đáp án** khi thẻ đã có field câu trả lời. Mỗi mức có các ô chọn
            dạng hỏi riêng: Level 1 kèm nguồn lựa chọn của choice và kiểu gợi ý của cue; Level 2
            nằm cạnh điều kiện vào, các đáp án và nấc thang. Template không có đáp án Level 2 thì
            luôn ở Level 1. Phần đổi field là một mục riêng và không bao giờ diễn ra ở Level 2.
            """),
        example=_md("""
            mean2word hỏi từ; sau khi đã nhớ được một tháng, nó có thể hỏi “một từ đồng nghĩa
            với resilient”.
            """),
    ),
    "entry_stability_days": SettingHelp(
        label="Level 2 từ",
        what=_md(f"""
            [Stability]({_SR}) một thẻ cần có trước khi [Level 2](terms.md#level-2) hỏi nó,
            cùng với khả năng nhớ bên cạnh. Thẻ mới, đang học, học lại, hoặc vừa quên hôm nay
            thì không bao giờ.
            """),
        effect=_md("""
            Dưới mức này thẻ được hỏi ở Level 1. Một lần quên (Again) đưa nó về đó ngay; nấc
            thang của các đáp án được giữ lại cho lúc nó quay lại.
            """),
        example=_md("""
            Với 30 ngày: một từ bạn gõ đúng suốt một tháng rưỡi (S = 40 ngày) bắt đầu hỏi từ
            đồng nghĩa.
            """),
    ),
    "entry_retrievability": SettingHelp(
        label="Level 2 từ khả năng nhớ",
        what=_md(f"""
            Khả năng nhớ lúc này ([retrievability]({_SR})) một thẻ cần có cho
            [Level 2](terms.md#level-2), cùng với [Level 2 từ](setting:entry_stability_days).
            """),
        effect=_md("""
            Sau một thời gian nghỉ R giảm: dưới mức này, thẻ lại được hỏi ở Level 1 tới khi
            một lượt ôn tốt nâng nó lên.
            """),
        example=_md("""
            Với 90 %: thẻ có S = 40 ngày ôn đúng hạn đọc khoảng 90 %; trễ hai tháng thì còn 80
            % và về lại Level 1.
            """),
    ),
    "level_two_targets": SettingHelp(
        label="Các đáp án Level 2",
        what=_md("""
            Các field có nhãn mà Level 2 có thể hỏi, tối đa năm ([đáp án Level 2](terms.md#target)).
            **+ Thêm** hỏi một nhãn (hiện trên thẻ), rồi bạn chọn field và cách đọc các
            [mục](terms.md#item) của nó. Mỗi dòng thu gọn lại thành tên field, số mục trong note
            đang xem trước, và có âm thanh hay không.
            """),
        effect=_md("""
            Mỗi lượt Level 2 chọn một trong các đáp án mà note này có, mỗi đáp án cùng khả
            năng. Đáp án note để trống thì bỏ qua; trống hết thì thẻ ở lại Level 1. Mục trùng
            với đáp án của chính thẻ không bao giờ được hỏi.
            """),
        example=_md("""
            Synonym (Synonyms) và Antonym (Antonyms): note có cả hai thì hỏi một trong hai, mỗi
            bên một nửa số lần; note không có từ trái nghĩa thì luôn hỏi từ đồng nghĩa.
            """),
    ),
    "target_label": SettingHelp(
        label="Nhãn",
        what=_md("""
            Tên của một đáp án Level 2 trên thẻ: một nhãn nhỏ trên câu hỏi cho biết đang hỏi gì
            ([đáp án Level 2](terms.md#target)).
            """),
        effect=_md("""
            Hiện ở mặt trước và mặt sau. Không thay đổi cách chấm điểm thẻ.
            """),
        example=_md("""
            “Synonym”: thẻ hiện định nghĩa kèm nhãn **Synonym**.
            """),
    ),
    "target_field": SettingHelp(
        label="Field",
        what=_md("""
            Field chứa các [mục](terms.md#item) của đáp án Level 2 này: một hoặc nhiều mục
            trong một field (*tough, hardy, strong*).
            """),
        effect=_md("""
            Choice hỏi một mục giữa các mục của note khác cùng field (không bao giờ là mục khác
            của note này); cue gợi ý một mục; dạng gõ chấp nhận bất kỳ mục nào.
            """),
        example=_md("""
            Synonyms chứa “tough; hardy”: khi gõ, từ nào cũng đúng.
            """),
    ),
    "target_items": SettingHelp(
        label="Các mục",
        what=_md("""
            Cách tách field thành các [mục](terms.md#item). **Tự động**: các mục của một danh
            sách, nếu không thì tách field ở dấu đầu tiên nó có trong `;` `|` `·`, xuống dòng,
            dấu phẩy (không bao giờ tách trong ngoặc). **Tự viết**: một biểu thức chính quy
            (mỗi kết quả khớp, hoặc nhóm đầu tiên của nó) hoặc lớp Python của bạn, một
            `ItemSplitter` với `def split(self, field: str) -> list[str]`.
            """),
        effect=_md("""
            Quy tắc tự viết được kiểm tra trên tối đa 20 note của bạn trước khi dùng (**Kiểm
            tra**): code phải biên dịch được, định nghĩa đúng một lớp như vậy với đúng chữ ký
            đó, và chạy trên các note đó dưới 2 giây. Quy tắc Python chỉ nằm trên máy tính
            này; máy tính khác đọc field theo cách tự động, quy tắc bị lỗi trên một thẻ cũng
            vậy.
            """),
        example=_md("""
            “tough (adj), hardy; strong” → *tough (adj), hardy* và *strong* (dấu phẩy nằm trong
            mục đầu, dấu `;` mới tách).
            """),
    ),
    "target_answer_part": SettingHelp(
        label="Phần đáp án",
        what=_md("""
            Phần nào của mỗi mục là đáp án ([phần đáp án](terms.md#answer-part)); phần còn lại
            hiện ở mặt sau như chi tiết của mục. **Tự động**: mục bỏ định dạng và dấu đầu dòng,
            bỏ từ loại ở đầu (*(v)*, *adj.*), cắt ở ` (` hoặc `:` đầu tiên. **Tự viết**: một
            biểu thức chính quy (kết quả khớp đầu tiên) hoặc một `AnswerPicker` với
            `def pick(self, item: str) -> str | None`.
            """),
        effect=_md("""
            Mục có phần đáp án rỗng thì bỏ qua. Được kiểm tra như Các mục trước khi dùng.
            """),
        example=_md("""
            “bounce back (informal): to recover quickly” → *bounce back*.
            """),
    ),
    "target_sound_field": SettingHelp(
        label="Field âm thanh",
        what=_md("""
            Field chứa audio của các mục (`[sound:…]`, `<audio>` hoặc tên tệp). Mặt sau chỉ phát
            audio của [mục](terms.md#item) được hỏi: tệp có tên chứa các từ của mục, nguyên từ.
            """),
        effect=_md("""
            So sánh không phân biệt hoa thường; dấu cách khớp với `-` hoặc `_`, và *note* không
            bao giờ khớp với *noted*. Nếu nhiều tệp khớp, tệp có ít từ thừa nhất thắng. Chỗ nào
            mặt sau hiện field này, nó chỉ phát đúng một audio đó.
            """),
        example=_md("""
            Synonyms (audio) có bounce_back.mp3 và rally.mp3: hỏi *bounce back* thì mặt sau chỉ
            phát bounce_back.mp3.
            """),
    ),
    "target_no_clip": SettingHelp(
        label="Khi không có audio",
        what=_md("""
            Mặt sau phát gì cho một [mục](terms.md#item) không khớp audio nào trong Field âm
            thanh: đọc mục bằng giọng TTS của bạn, hoặc không gì cả.
            """),
        effect=_md("""
            Mục được đọc chỉ tạo một lần, không chặn giao diện, và lưu trong thư mục media; lần
            đầu nó có thể phát khi mặt sau hiện, trễ một chút.
            """),
        example=_md("""
            *rally* không có audio: với **Đọc bằng TTS** mặt sau đọc “rally”.
            """),
    ),
    "move_up_after": SettingHelp(
        label="Lên nấc sau",
        what=_md("""
            Bao nhiêu câu đúng liên tiếp đưa một đáp án Level 2 lên một nấc trên
            [nấc thang](terms.md#ladder): Level 1 → choice → cue → gõ. Đúng là Good hoặc Easy.
            """),
        effect=_md("""
            Mỗi đáp án của thẻ leo riêng. Bộ đếm bắt đầu lại sau mỗi lần đổi nấc.
            """),
        example=_md("""
            Với 1: một từ đồng nghĩa chọn đúng một lần thì lần sau được hỏi dạng cue.
            """),
    ),
    "move_down_after": SettingHelp(
        label="Xuống nấc sau",
        what=_md("""
            Bao nhiêu lần sai liên tiếp đưa một đáp án Level 2 xuống một nấc trên
            [nấc thang](terms.md#ladder): gõ → cue → choice. Sai là Again hoặc Hard.
            """),
        effect=_md("""
            Sai ở choice luôn đưa nó về Level 1: các lượt chọn nó khi đó hỏi đáp án của chính thẻ,
            và một câu đúng đưa nó lên lại choice.
            """),
        example=_md("""
            Với 2: một từ đồng nghĩa gõ sai hai lần liền thì lại được hỏi dạng cue.
            """),
    ),
    "level_two_preview": SettingHelp(
        label="Xem trước",
        what=_md("""
            Một note của note type, như Level 2 đọc nó: các [mục](terms.md#item) của
            từng đáp án, phần đáp án và âm thanh của chúng.
            """),
        effect=_md("""
            🔊 phát audio của mục, hoặc đọc nó khi không có audio và đáp án cho phép. ↻ hiện
            note khác. Nó theo chỉnh sửa của bạn trước cả khi lưu.
            """),
        example=_md("""
            Synonym — Synonyms: *tough* 🔊, *hardy* 🔊.
            """),
    ),
}

TEXT = HelpText(
    code="vi",
    settings=_SETTINGS,
    sections={
        "thresholds": (
            "Ngưỡng",
            "Khi nào thẻ được hỏi dạng choice, cue hay gõ, và khi nào thẻ vững.",
        ),
        "templates": (
            "Card template",
            "Mỗi thẻ hỏi gì, hỏi thế nào, và chờ thẻ nào.",
        ),
        "global": (
            "Mọi note type",
            "Cài đặt chung cho mọi note type.",
        ),
    },
    units={
        "days": " ngày",
        "percent": " %",
        "notes": " note",
        "switch": "",
    },
    ui={
        "window_title": "Memory Stages — cài đặt",
        "heading": "Memory Stages",
        "intro": (
            "Mỗi thẻ được hỏi theo mức bạn nhớ nó: chọn khi còn mới hoặc chưa chắc, có gợi ý "
            "ở giữa, tự gõ khi đã nhớ lâu. Thêm một note type, rồi thiết lập từng card "
            "template. Bấm tên một cài đặt để xem giải thích đầy đủ."
        ),
        "terms_button": "Thuật ngữ",
        "note_types": "Note type",
        "note_types_hint": (
            "Note type trong danh sách được quản lý. Gỡ một note type vẫn giữ thiết lập của "
            "nó."
        ),
        "note_types_search": "Tìm note type…",
        "note_types_add": "Thêm",
        "note_types_empty": "Tìm một note type ở trên để thêm.",
        "note_types_remove": "Gỡ khỏi danh sách",
        "note_types_missing_tip": (
            "Note type này không có trong bộ sưu tập này (đã đổi tên, đã xóa, hoặc của máy "
            "khác). Thiết lập của nó vẫn được giữ."
        ),
        "missing_suffix": " — không có trong bộ sưu tập này",
        "stale_suffix": " — không có trong note type này",
        "no_note_type": "Chọn một note type bên trái.",
        "no_templates": "Note type này không có card template nào ở đây.",
        "facts": "Hiện tại: {current} · Mặc định: {default} · Lưu là `{key} = {stored}`",
        "help_window": "Memory Stages — trợ giúp",
        "back": "Quay lại",
        "what": "Đây là gì",
        "effect": "Tác dụng trên thẻ của bạn",
        "example": "Ví dụ",
        "terms": "Thuật ngữ",
        "field_none": "(không)",
        "choices_auto": "(đáp án của các note khác)",
        "always_open": "● luôn mở",
        "status_open": "Luôn mở",
        "status_waits": "Mở khi {template} vững",
        "status_open_count": "{open}/{total} note đã mở",
        "templates_title": "Các card template",
        "group_asking": "Cách hỏi",
        "group_forms_asked": "Khi nào hỏi dạng nào",
        "cue_penalties_title": "Phạt điểm cue",
        "card_order": "Thứ tự thẻ",
        "card_order_hint": "Mỗi card template mở sau thẻ nào.",
        "always_open_choice": "luôn mở",
        "opens_after": "mở sau {template}",
        "every_card": "mọi thẻ {name}",
        "level_one": "Level 1",
        "level_two": "Level 2",
        "answer_levels": "Mức trả lời",
        "group_answer": "Đáp án",
        "answer_field_label": "Field câu trả lời",
        "group_options_by": "Nhóm lựa chọn theo",
        "keep_options_apart_by": "Tách lựa chọn theo",
        "group_forms": "Dạng hỏi",
        "forms_hint": "Chọn các dạng Level 1 có thể hỏi thẻ này.",
        "forms_hint_two": "Chọn các dạng Level 2 có thể hỏi thẻ này.",
        "answer_none_hint": (
            "Không có field câu trả lời: Memory Stages không hỏi gì trên thẻ này; chỉ các phần "
            "đổi bên dưới thay đổi nó."
        ),
        "form_choice": "Choice — chọn trong các lựa chọn",
        "form_cue": "Cue — trả lời từ gợi ý",
        "form_type": "Gõ — trả lời không trợ giúp",
        "choices_from": "Lựa chọn lấy từ",
        "hint_style": "Gợi ý",
        "swap_share_label": "Tỉ lệ đổi",
        "front_ask_from": "Đổi ở mặt trước",
        "back_play_audio": "Đổi ở mặt sau",
        "group_entry": "Điều kiện vào",
        "entry_label": "Level 2 từ",
        "entry_from_s": "Level 2 từ stability",
        "entry_and_r": "Level 2 từ khả năng nhớ",
        "group_answers": "Các đáp án",
        "level_two_targets_label": "Các đáp án Level 2",
        "add_target": "+ Thêm",
        "target_label_placeholder": "Nhãn (ví dụ Synonym)",
        "add_ok": "Thêm",
        "add_cancel": "Hủy",
        "targets_full": "Tối đa năm đáp án.",
        "items_count": "{count} mục",
        "sound_yes": "có âm thanh ✓",
        "sound_no": "không có âm thanh",
        "no_targets": "Chưa có đáp án Level 2: thẻ ở lại Level 1.",
        "remove_target": "Gỡ đáp án này",
        "target_label": "Nhãn",
        "target_field": "Field",
        "target_items": "Các mục",
        "target_answer_part": "Phần đáp án",
        "target_sound_field": "Field âm thanh",
        "target_no_clip": "Khi không có audio",
        "no_clip_tts": "Đọc bằng TTS",
        "no_clip_none": "Không có âm thanh",
        "rule_auto": "Tự động",
        "rule_custom": "Tự viết",
        "rule_how": "Quy tắc tự viết",
        "rule_regex": "Regex",
        "rule_python": "Python",
        "regex_items_placeholder": "Mỗi kết quả khớp là một mục, ví dụ [^;,]+",
        "regex_answer_placeholder": "Kết quả khớp đầu tiên là đáp án, ví dụ ^([^(:]+)",
        "code_missing": (
            "Code này không có trên máy tính này: ở đây field được đọc theo cách tự động."
        ),
        "check_code": "Kiểm tra",
        "code_checked": "Đã kiểm tra và lưu trên máy tính này.",
        "rule_input": "Đầu vào:",
        "rule_output": "Đầu ra:",
        "rule_nothing": "(không có gì)",
        "rule_another": "Mẫu khác",
        "group_ladder": "Nấc thang",
        "move_up_after": "Lên nấc sau",
        "move_down_after": "Xuống nấc sau",
        "right_in_a_row": "câu đúng liên tiếp",
        "misses": "lần sai",
        "group_preview": "Xem trước",
        "level_two_preview_label": "Xem trước",
        "preview_another": "Note khác",
        "preview_no_note": "Chưa có note nào có các đáp án này.",
        "preview_none": "Note này không có mục nào.",
        "spoken_tip": "Đọc bằng giọng TTS của bạn",
        "play_item": "Phát",
        "preview": "Xem trước",
        "preview_tip": "Xem một thẻ ngẫu nhiên của template này được hỏi qua từng lượt ôn",
        "share": "số lượt ôn",
        "mask": "che đáp án",
        "line_choice": "Choice",
        "line_type": "Gõ",
        "line_secure": "Vững",
        "line_secure_hint": "Thẻ vững mở thẻ tiếp theo của note.",
        "line_daily_cap": "Số note mở mỗi ngày",
        "when_r_below": "khi R <",
        "from_s": "từ S ≥",
        "and_r": "R ≥",
        "group_unlocking": "Mở khóa",
        "all_note_types": "mọi note type",
        "swaps_title": "Đổi",
        "swap_when_label": "Đổi khi",
        "swaps_linked": "= dòng Gõ của note type",
        "same_as_type": "Giống mức Gõ",
        "same_as_type_tip": "Theo lại ngưỡng Gõ của note type",
        "add_pair": "+ Thêm",
        "remove_pair": "Gỡ cặp này",
        "one_way": "Một chiều: field thứ hai vào chỗ field thứ nhất. Nhấn: hai chiều.",
        "both_ways": "Hai chiều: mỗi field vào chỗ field kia. Nhấn: một chiều.",
        "link_pair": "Liên kết một cặp được đổi cùng cặp này",
        "no_pairs": "không có",
        "advanced": "Nâng cao",
        "style_random": "Ngẫu nhiên",
        "style_fill_blanks": "Điền chỗ trống",
        "style_first_last": "Chữ đầu và cuối",
        "style_first_half": "Nửa đầu",
        "style_scramble": "Xáo chữ",
        "checks_title": "Kiểm tra",
        "checks_none": "✓ không có lỗi",
        "warn_field_missing": (
            "{template}: “{field}” không phải là field của note type này."
        ),
        "warn_template_missing": (
            "{template} mở sau “{after}”, nhưng note type này không có template đó."
        ),
        "warn_unlock_cycle": (
            "Các thẻ chờ nhau thành vòng ({templates}): không thẻ nào mở được."
        ),
        "warn_swap_to_answer": (
            "{template}: dạng gõ không thể hỏi từ “{field}”, chính là field đáp " "án."
        ),
        "warn_kind_differs": (
            "{template}: “{field}” chứa loại nội dung (chữ, audio, ảnh) khác với "
            "“{source}”; hãy xem thẻ có hiện đúng như bạn muốn không."
        ),
        "warn_kind_in_markup": (
            "{template}: “{source}” nằm trong một thẻ HTML hoặc script, nơi "
            "“{field}”, loại nội dung khác, không dùng được."
        ),
        "warn_field_empty_all": ("{template}: “{field}” trống ở mọi note đã kiểm tra."),
        "warn_field_empty_some": (
            "{template}: “{field}” trống ở {percent} % số note đã kiểm tra "
            "({count}/{total}); các note đó giữ field cũ."
        ),
        "warn_answer_empty_all": (
            "“{field}” trống ở mọi note đã kiểm tra: hãy chọn field chứa câu trả lời, hoặc "
            "(không)."
        ),
        "warn_answer_empty_some": (
            "“{field}” trống ở {count}/{total} note đã kiểm tra; Memory Stages không hỏi gì "
            "trên các thẻ đó."
        ),
        "warn_mask_unmatched": (
            "{template}: không tìm thấy đáp án trong “{field}” ở {percent} % số "
            "note đã kiểm tra ({count}/{total}), nên không che được ở đó."
        ),
        "warn_render_failed": (
            "{template}: hỏi từ “{field}” làm hỏng mặt trước của thẻ ở {count}/{total} note "
            "đã thử."
        ),
        "warn_front_empty": (
            "{template}: hỏi từ “{field}” làm mặt trước của thẻ trống ở {count}/{total} "
            "note đã thử."
        ),
        "warn_front_unmasked": (
            "{template}: đáp án vẫn hiện ở mặt trước khi hỏi từ “{field}”, ở "
            "{count}/{total} note đã thử."
        ),
        "warn_back_render_failed": (
            "{template}: phát “{field}” ở mặt sau làm hỏng thẻ ở {count}/{total} note đã "
            "thử."
        ),
        "warn_swap_not_on_front": (
            "{template}: “{field}” không hiện ở mặt trước (hoặc chỉ trong ô gõ, cloze hay "
            "điều kiện), nên hỏi từ field khác không đổi được gì."
        ),
        "warn_swap_not_on_back": (
            "{template}: “{field}” không hiện ở mặt sau (hoặc chỉ trong điều kiện), nên đổi "
            "nó không đổi được gì."
        ),
        "warn_choices_unreadable": (
            "{template}: không đọc được field lựa chọn “{field}” ở {percent} % số "
            "note có điền ({count}/{total}). Viết các phương án dạng a || b || c, mỗi dòng "
            "một phương án, hoặc JSON có danh sách options."
        ),
        "warn_template_reports": (
            "{template} tự chạy bài kiểm tra và báo kết quả, nên Memory Stages không hỏi "
            "trên nó (hai bài kiểm tra sẽ hỏi hai lần)."
        ),
        "warn_answers_not_graded": (
            "{template}: Answer Grading đang tắt, nên câu gõ và câu chọn trên card template "
            "này không được chấm: nút bạn nhấn sẽ chấm thẻ."
        ),
        "warn_overlay_cloze": (
            "Đây là note type cloze: mỗi thẻ che một phần khác của cùng một field, điều mà "
            "một field đáp án không chứa được."
        ),
        "warn_regex_invalid": (
            "{template}: một quy tắc Regex của đáp án Level 2 “{field}” không phải biểu thức "
            "chính quy hợp lệ."
        ),
        "warn_answer_looks_like_id": (
            "{template}: field câu trả lời “{field}” chứa mã định danh như “{example}”, không "
            "phải câu trả lời; chúng sẽ hiện làm lựa chọn. Hãy chọn field chứa câu trả lời, "
            "hoặc (không)."
        ),
        "warn_level_two_no_items": (
            "{template}: đáp án Level 2 “{field}” không có mục nào trong các note đã kiểm tra, "
            "nên không bao giờ được hỏi."
        ),
    },
)
