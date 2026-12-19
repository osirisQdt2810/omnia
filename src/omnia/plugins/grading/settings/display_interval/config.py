"""Display-interval settings model (the plugin's own Pydantic v1 config).

The generic settings form is derived from this model via
:func:`omnia.core.components.config.schema.schema_from_model`; the ``text_color`` field is named like a
colour so the deriver renders it with a colour picker.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text


class DisplayIntervalSettings(PersistedModel):
    """Settings for the next-interval grading-bar label."""

    # Where the old card switch went (``DisplayIntervalSetting.switch_setting``, ADR-041): until
    # it is saved, it reads the old ``[plugins.display_interval] enabled`` flag, so whoever had
    # the feature on keeps the label and whoever never turned it on does not get it.
    show_interval: bool = Field(
        False,
        title=Text("Show the interval", "Hiện interval"),
        description=Help(
            what=Text(
                "Show, on the answer side, when the card comes back if you press Good.",
                "Hiện ở mặt đáp án khi nào thẻ quay lại nếu bạn nhấn Good.",
            ),
            why=Text(
                "You see what Good will do before you press it.",
                "Bạn thấy Good sẽ làm gì trước khi nhấn.",
            ),
            example=Text(
                "“interval: 12d” at the bottom-right of the grading bar.",
                "“interval: 12d” ở góc dưới bên phải thanh chấm điểm.",
            ),
            watch_out=Text(
                "Off: no label, and nothing is handed to card templates.",
                "Tắt: không có nhãn, và không đưa gì cho card template.",
            ),
        ),
    )
    text_color: str = Field(
        "#c62828",
        title=Text("Color of the label", "Màu chữ của nhãn"),
        requires="show_interval",
        description=Help(
            what=Text(
                'Colour of the "interval: X" label shown in the grading bar.',
                'Màu của nhãn "interval: X" trên thanh chấm điểm.',
            ),
            why=Text(
                "Pick one that stands out on your card's background.",
                "Chọn màu nổi bật trên nền thẻ của bạn.",
            ),
            details=(
                Text(
                    "Appears on the answer side, at the bottom-right of the "
                    "Again/Hard/Good/Easy bar.",
                    "Hiện ở mặt đáp án, góc dưới bên phải thanh Again/Hard/Good/Easy.",
                ),
                Text(
                    "A subtle shadow keeps it legible on both light and dark themes.",
                    "Một lớp bóng mờ giúp nhãn dễ đọc trên cả giao diện sáng lẫn tối.",
                ),
                Text(
                    "Default: #c62828 (a muted red).",
                    "Mặc định: #c62828 (đỏ trầm).",
                ),
            ),
        ),
    )
    expose_to_templates: bool = Field(
        True,
        title=Text("Expose to card templates", "Đưa vào card template"),
        requires="show_interval",
        description=Help(
            what=Text(
                "Give card templates the predicted next interval as "
                "`window.omniaIntervals`.",
                "Đưa interval tiếp theo dự kiến cho card template qua "
                "`window.omniaIntervals`.",
            ),
            why=Text(
                "Template JS can branch on it (e.g. play the definition while an "
                "answer is still shaky, the example once it is well learned).",
                "JS của template có thể rẽ nhánh theo nó (ví dụ phát phần định nghĩa "
                "khi câu trả lời còn lung lay, phát câu ví dụ khi đã thuộc chắc).",
            ),
            details=(
                Text(
                    "On: the answer side gets {next_seconds, next_days, next_label, "
                    "current_days} BEFORE the template's own scripts run.",
                    "Bật: mặt đáp án nhận {next_seconds, next_days, next_label, "
                    "current_days} TRƯỚC khi script riêng của template chạy.",
                ),
                Text(
                    "The value is the same pipeline preview as the grading-bar label: "
                    "a Good press folded through omnia's ease transformers "
                    "(overdue_guard reflected; answer_grading is not — its ease "
                    "arrives async).",
                    "Giá trị này giống bản xem trước của nhãn trên thanh chấm điểm: "
                    "một lần nhấn Good đi qua các ease transformer của omnia (có tính "
                    "overdue_guard; answer_grading thì không — điểm của nó đến sau, "
                    "bất đồng bộ).",
                ),
            ),
            watch_out=Text(
                "Only injected while at least one ease transformer is active "
                "(overdue_guard / answer_grading on) — otherwise, and when this is "
                "Off, templates see no omnia variables and their own fallback (the "
                "current interval) applies.",
                "Chỉ được đưa vào khi có ít nhất một ease transformer đang chạy "
                "(overdue_guard / answer_grading bật) — ngoài ra, và khi tùy chọn này "
                "Tắt, template không thấy biến omnia nào và phương án dự phòng của "
                "chính nó (interval hiện tại) được dùng.",
            ),
        ),
    )
