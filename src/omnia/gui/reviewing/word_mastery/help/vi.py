"""Vietnamese texts of the Memory Stages settings page (see :mod:`.book` for the format).

A translation of :mod:`.en`, entry for entry; the protected terms stay in English.
"""

from __future__ import annotations

from textwrap import dedent

from omnia.gui.reviewing.word_mastery.help.book import HelpText, SettingHelp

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
        label="Phạt cue",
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
            bấm: Voice Answer gõ nó vào ô ẩn của thẻ, và Answer Grading chấm nó như câu gõ.
            """),
        effect=_md("""
            Điểm × (1 − mức này). 0 (mặc định): không trừ, nên nói đúng hoàn toàn vẫn có thể
            đạt Easy. Một lần bấm không bao giờ bị trừ mức này.
            """),
        example=_md("""
            Với 20 %: nói đúng hoàn toàn (100 %) còn 80 %: Good với các mốc mặc định.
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
            ý. Nói đáp án thì Voice Answer gõ giúp.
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
        label="Mặt trước: hỏi từ",
        what=_md("""
            Các cặp field: ở [mức gõ](terms.md#type-form), mặt trước thỉnh thoảng hỏi từ field
            thứ hai của một cặp thay cho field thứ nhất ([đổi field](terms.md#swap)), có che
            đáp án trong đó. Bạn luôn trả lời field câu trả lời: đổi field chỉ thay manh mối
            mặt trước hiện ra. Field thứ nhất chỉ chọn được trong các field mặt trước hiện ra;
            field thứ hai phải chứa cùng loại nội dung (chữ, audio, ảnh).
            """),
        effect=_md("""
            Khi có nhiều cặp, mỗi lượt ôn có đổi chọn ngẫu nhiên một trong các cặp mà note có
            điền field thứ hai, cặp nào cũng có cơ hội như nhau. Các field đi kèm đổi theo
            (Definition (audio) → Example 1 (audio)). Thêm bao nhiêu cặp tùy ý; field câu trả
            lời không bao giờ được đưa ra để chọn. Trước khi lưu một thay đổi, mỗi cặp được thử
            trên tối đa 20 note của bạn: cặp làm hỏng thẻ hoặc làm mặt trước trống bị từ chối,
            cặp mà đáp án vẫn hiện thì có cảnh báo. Lỗi trong script riêng của template không
            phát hiện được theo cách này.
            """),
        example=_md("""
            Definition → Example 1 và Definition → Example 2: lượt ôn có đổi hiện một trong hai
            câu ví dụ, từ bị che.
            """),
    ),
    "back_audio_swaps": SettingHelp(
        label="Mặt sau: phát audio",
        what=_md("""
            Các cặp field audio: ở [mức gõ](terms.md#type-form), mặt sau thỉnh thoảng phát field
            thứ hai của một cặp thay cho field thứ nhất ([audio mặt sau](terms.md#back-audio)).
            Field thứ nhất chỉ chọn được trong các audio mặt sau phát; field thứ hai phải là một
            field audio khác.
            """),
        effect=_md("""
            Mỗi lượt ôn có đổi chọn ngẫu nhiên một trong các cặp mà note có điền field thứ hai,
            cặp nào cũng có cơ hội như nhau; note để trống field đó thì phát field thứ nhất.
            Trước khi lưu một thay đổi, mỗi cặp được thử trên tối đa 20 note của bạn: cặp làm
            hỏng thẻ bị từ chối.
            """),
        example=_md("""
            Definition (audio) → Example 1 (audio) và → Example 2 (audio): một từ bạn gõ được
            phát một trong các ví dụ của nó khoảng 7/10 lần.
            """),
    ),
    "swap_share": SettingHelp(
        label="Tỉ lệ đổi",
        what=_md("""
            Tỉ lệ lượt ôn ở [mức gõ](terms.md#type-form) có đổi: các lượt đó dùng field thứ hai
            của một cặp, các lượt còn lại giữ field thứ nhất. Dưới mức gõ luôn dùng field thứ
            nhất. Mặt trước và mặt sau quyết định riêng ([đổi field](terms.md#swap)).
            """),
        effect=_md("""
            0 % không bao giờ đổi; 100 % luôn đổi, khi field thứ hai của một cặp có dữ liệu. Cặp
            được chọn cố định theo từng lượt ôn, nên câu hỏi và đáp án khớp nhau.
            """),
        example=_md("""
            70 %: 70 % lượt ôn ở mức gõ hỏi từ Example 1 và 30 % giữ định nghĩa.
            """),
    ),
    "unlocks_after": SettingHelp(
        label="Mở sau",
        what=_md("""
            Thẻ này bị khóa trong mỗi note tới khi thẻ của template được chọn trong note đó
            [vững](terms.md#secure) ([chuỗi mở khóa](terms.md#unlock-chain)).
            """),
        effect=_md("""
            Note không có thẻ đó thì thẻ này luôn mở. Vòng lặp bị từ chối.
            """),
        example=_md("""
            wordweb sau mean2word: mạng từ mở khi bạn gõ được từ.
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
        "status_open": "● Luôn mở",
        "status_waits": "🔒 Mở khi {template} vững",
        "status_open_count": "{open}/{total} note đã mở",
        "templates_title": "Các card template",
        "group_asking": "Cách hỏi",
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
        "swaps_title": "Đổi ở mức gõ",
        "swaps_note": "khi thẻ tới mức Gõ",
        "add_pair": "+ Thêm",
        "remove_pair": "Gỡ cặp này",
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
        "warn_kind_mismatch": (
            "{template}: “{field}” chứa loại nội dung (chữ, audio, ảnh) khác với "
            "“{source}”."
        ),
        "warn_field_empty_all": ("{template}: “{field}” trống ở mọi note đã kiểm tra."),
        "warn_field_empty_some": (
            "{template}: “{field}” trống ở {percent} % số note đã kiểm tra "
            "({count}/{total}); các note đó giữ field cũ."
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
        "warn_audio_not_on_back": (
            "{template}: “{field}” không được phát ở mặt sau, nên đổi audio của nó không đổi "
            "được gì."
        ),
        "warn_not_audio": (
            "{template}: “{field}” không chứa audio; mặt sau chỉ đổi các field audio."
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
        "warn_level_two_no_items": (
            "{template}: đáp án Level 2 “{field}” không có mục nào trong các note đã kiểm tra, "
            "nên không bao giờ được hỏi."
        ),
    },
)
