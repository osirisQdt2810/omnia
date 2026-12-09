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
            chờ nó trong note, và mặt sau phát [audio mặt sau](terms.md#back-audio) mức chắc.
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
    "audio_mid_stability_days": SettingHelp(
        label="Audio vừa từ stability",
        what=_md(f"""
            [Stability]({_SR}) thẻ cần để mặt sau phát [audio mặt sau](terms.md#back-audio)
            mức vừa, cùng với [Audio vừa từ khả năng nhớ](setting:audio_mid_retrievability).
            """),
        effect=_md("""
            Dưới mức này mặt sau phát ô đầu tiên (chưa chắc).
            """),
        example=_md("""
            Với 4 ngày: một từ đã ôn hai lần phát Example 1 thay cho định nghĩa.
            """),
    ),
    "audio_mid_retrievability": SettingHelp(
        label="Audio vừa từ khả năng nhớ",
        what=_md(f"""
            Khả năng nhớ lúc này ([retrievability]({_SR})) thẻ cần cho
            [audio mặt sau](terms.md#back-audio) mức vừa.
            """),
        effect=_md("""
            Sau thời gian nghỉ mặt sau tự quay về ô đầu tiên.
            """),
        example=_md("""
            Với 80 %: hai tuần không gặp thẻ có S = 4 ngày, nó lại phát định nghĩa.
            """),
    ),
    "cue_penalties": SettingHelp(
        label="Phạt cue",
        what=_md("""
            Câu trả lời có đo điểm mà kèm gợi ý bị trừ bao nhiêu, theo từng
            [kiểu gợi ý](terms.md#cue-style) (xem [phạt cue](terms.md#cue-penalty)).
            """),
        effect=_md("""
            Gợi ý lộ càng nhiều thì càng ít giá trị: điểm Typing Accuracy hoặc Voice Answer đo
            được bị hạ trước khi thành mức chấm.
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
    "slow_answer_ms": SettingHelp(
        label="Trả lời bài kiểm tra chậm",
        what=_md("""
            Với card template tự chạy bài kiểm tra ([điểm bài kiểm tra](terms.md#quiz-score)):
            đúng hết thì Good, hoặc Hard nếu lâu hơn mức này.
            """),
        effect=_md("""
            0: tốc độ không tính.
            """),
        example=_md("""
            Với 60 giây: đúng 4/4 trong 75 giây được Hard.
            """),
    ),
    "answer_field": SettingHelp(
        label="Field câu trả lời",
        what=_md("""
            Field mà thẻ này hỏi bạn nhớ ra ([field câu trả lời](terms.md#answer-field)). Không
            chọn: thẻ tự nó không hỏi gì, chỉ audio mặt sau có thể đổi.
            """),
        effect=_md("""
            Khi có, thẻ được hỏi dạng [choice](terms.md#choice), [cue](terms.md#cue) hoặc gõ,
            theo mức nhớ. Ô gõ được thêm khi template chưa có; card template của bạn không bao
            giờ bị sửa.
            """),
        example=_md("""
            mean2word với Word: một từ mới hiện bốn từ để chọn.
            """),
    ),
    "answer_mode": SettingHelp(
        label="Trả lời bằng",
        what=_md("""
            Gõ hay nói [field câu trả lời](terms.md#answer-field).
            """),
        effect=_md("""
            Gõ: ô gõ hỏi và Typing Accuracy đo. Nói: không có ô; [cue](terms.md#cue) che các
            cụm từ khóa và bạn tự đánh dấu phần đã nói.
            """),
        example=_md("""
            Câu trả lời phỏng vấn được nói ra: Nói.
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
    "cue_phrases_field": SettingHelp(
        label="Cụm từ khóa",
        what=_md("""
            Với câu trả lời nói: field liệt kê các cụm mà [cue](terms.md#cue) che trong đáp
            án.
            """),
        effect=_md("""
            Bạn nói cả câu, rồi đánh dấu các cụm đã nói được.
            """),
        example=_md("""
            “root cause || rolled back”: các từ đó bị che trong đáp án hiện ra.
            """),
    ),
    "group_field": SettingHelp(
        label="Nhóm lựa chọn theo",
        what=_md("""
            Phương án sai cho [choice](terms.md#choice) lấy trước từ các note có cùng giá trị
            ở field này.
            """),
        effect=_md("""
            Các lựa chọn giống nhau hơn, nên bạn phải nhớ chứ không đoán.
            """),
        example=_md("""
            Section: lựa chọn lấy từ cùng phần phỏng vấn.
            """),
    ),
    "distinct_field": SettingHelp(
        label="Tách lựa chọn theo",
        what=_md("""
            Phương án sai cho [choice](terms.md#choice) không bao giờ có cùng giá trị field này
            với thẻ.
            """),
        effect=_md("""
            Các note cùng chủ đề thường có đáp án cũng đúng.
            """),
        example=_md("""
            Topic: hai câu trả lời về cùng một dự án không bao giờ được đưa ra cùng lúc.
            """),
    ),
    "swap": SettingHelp(
        label="Ở dạng gõ, hỏi từ",
        what=_md("""
            Ở [dạng gõ](terms.md#type-form), thỉnh thoảng hỏi từ một field khác
            ([đổi field](terms.md#swap)), có che đáp án trong đó.
            """),
        effect=_md("""
            Các field đi kèm đổi theo (Definition (audio) → Example 1 (audio)). Note có field
            mới trống thì giữ field cũ.
            """),
        example=_md("""
            Definition → Example 1 ở 70 %: khoảng 7/10 lượt ôn hiện câu ví dụ với từ bị che.
            """),
    ),
    "back_audio": SettingHelp(
        label="Audio mặt sau",
        what=_md("""
            Với thẻ không có field câu trả lời: audio mặt sau phát theo mức nhớ thẻ
            ([audio mặt sau](terms.md#back-audio)): chưa chắc, vừa, chắc.
            """),
        effect=_md("""
            Các field audio của field được chọn phát thay cho của field đầu tiên.
            """),
        example=_md("""
            Definition, Example 1, Example 2: một từ đã vững phát ví dụ thứ hai.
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
            "Khi nào thẻ được hỏi dạng choice, cue hay gõ, khi nào thẻ vững, và audio mặt "
            "sau.",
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
        "seconds": " giây",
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
        "opens_when": "🔒 mở khi {template} vững",
        "audio_weak": "chưa chắc",
        "audio_mid": "vừa",
        "audio_strong": "chắc",
        "share": "số lượt ôn",
        "mask": "che đáp án",
        "advanced": "Nâng cao",
        "mode_type": "Gõ",
        "mode_say": "Nói",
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
        "warn_back_without_answer": (
            "{template}: mặt sau không hiện field đáp án “{field}”."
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
        "warn_swap_unswappable": (
            "{template}: “{field}” chỉ được dùng trong ô gõ, cloze hoặc điều kiện "
            "ở mặt trước, những chỗ mà việc đổi field giữ nguyên."
        ),
        "warn_choices_unreadable": (
            "{template}: không đọc được field lựa chọn “{field}” ở {percent} % số "
            "note có điền ({count}/{total}). Viết các phương án dạng a || b || c, mỗi dòng "
            "một phương án, hoặc JSON có danh sách options."
        ),
        "warn_cue_phrases_unmatched": (
            "{template}: không cụm nào trong “{field}” có trong đáp án ở {percent} "
            "% số note có điền ({count}/{total})."
        ),
        "warn_template_reports": (
            "{template} tự chạy bài kiểm tra và báo điểm, nên Memory Stages không hỏi trên "
            "nó (hai bài kiểm tra sẽ hỏi hai lần)."
        ),
        "warn_overlay_cloze": (
            "Đây là note type cloze: mỗi thẻ che một phần khác của cùng một field, điều mà "
            "một field đáp án không chứa được."
        ),
        "warn_spoken_auto_flip": (
            "{template}: câu trả lời được nói ra và Auto Flip, ở chế độ Auto, tự lật câu "
            "hỏi, nên không gì đo được chúng. Chuyển Auto Flip sang chế độ Semi-auto, hoặc "
            "tạm dừng nó (Ctrl+J)."
        ),
    },
)
