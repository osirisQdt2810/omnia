"""Display-interval settings model (the plugin's own Pydantic v1 config).

The generic settings form is derived from this model via
:func:`omnia.core.components.config.schema.schema_from_model`; the ``text_color`` field is named like a
colour so the deriver renders it with a colour picker.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Text


class DisplayIntervalSettings(PersistedModel):
    """Settings for the next-interval grading-bar label."""

    # Where the old card switch went (``DisplayIntervalSetting.switch_setting``, ADR-041): until
    # it is saved, it reads the old ``[plugins.display_interval] enabled`` flag, so whoever had
    # the feature on keeps the label and whoever never turned it on does not get it.
    show_interval: bool = Field(
        False,
        title=Text("Show the interval", "Hiện interval"),
        description=Text(
            "Show, on the answer side, when the card comes back if you press Good.\n"
            "• Off: no label, and nothing is handed to card templates.",
            "Hiện ở mặt đáp án khi nào thẻ quay lại nếu bạn nhấn Good.\n"
            "• Tắt: không có nhãn, và không đưa gì cho card template.",
        ),
    )
    text_color: str = Field(
        "#c62828",
        title=Text("Text color", "Màu chữ"),
        requires="show_interval",
        description=Text(
            'Colour of the "interval: X" label shown in the grading bar.\n'
            "• Appears on the answer side, at the bottom-right of the "
            "Again/Hard/Good/Easy bar.\n"
            "• A subtle shadow keeps it legible on both light and dark themes.\n"
            "• Default: #c62828 (a muted red).",
            'Màu của nhãn "interval: X" trên thanh chấm điểm.\n'
            "• Hiện ở mặt đáp án, góc dưới bên phải thanh Again/Hard/Good/Easy.\n"
            "• Một lớp bóng mờ giúp nhãn dễ đọc trên cả giao diện sáng lẫn tối.\n"
            "• Mặc định: #c62828 (đỏ trầm).",
        ),
    )
    expose_to_templates: bool = Field(
        True,
        title=Text("Expose to card templates", "Đưa vào card template"),
        requires="show_interval",
        description=Text(
            "Give card templates the predicted next interval as `window.omniaIntervals`.\n"
            "• On: the answer side gets {next_seconds, next_days, next_label, current_days}\n"
            "  BEFORE the template's own scripts run, so template JS can branch on it\n"
            "  (e.g. play the definition while an answer is still shaky, the example once\n"
            "  it is well learned).\n"
            "• The value is the same pipeline preview as the grading-bar label: a Good press\n"
            "  folded through omnia's ease transformers (overdue_guard reflected;\n"
            "  typed_accuracy is not — its ease arrives async).\n"
            "• Only injected while at least one ease transformer is active (overdue_guard /\n"
            "  typed_accuracy on) — otherwise, and when this is Off, templates see no omnia\n"
            "  variables and their own fallback (the current interval) applies.",
            "Đưa interval tiếp theo dự kiến cho card template qua `window.omniaIntervals`.\n"
            "• Bật: mặt đáp án nhận {next_seconds, next_days, next_label, current_days}\n"
            "  TRƯỚC khi script riêng của template chạy, nên JS của template có thể rẽ nhánh\n"
            "  theo nó (ví dụ phát phần định nghĩa khi câu trả lời còn lung lay, phát câu ví dụ\n"
            "  khi đã thuộc chắc).\n"
            "• Giá trị này giống bản xem trước của nhãn trên thanh chấm điểm: một lần nhấn\n"
            "  Good đi qua các ease transformer của omnia (có tính overdue_guard;\n"
            "  typed_accuracy thì không — điểm của nó đến sau, bất đồng bộ).\n"
            "• Chỉ được đưa vào khi có ít nhất một ease transformer đang chạy (overdue_guard /\n"
            "  typed_accuracy bật) — ngoài ra, và khi tùy chọn này Tắt, template không thấy\n"
            "  biến omnia nào và phương án dự phòng của chính nó (interval hiện tại) được dùng.",
        ),
    )
