"""Grading-status settings model (the plugin's own Pydantic v1 config).

The generic settings form is derived from it via
:func:`omnia.core.config.schema.schema_from_model`.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.config.base import PersistedModel
from omnia.core.i18n import Text
from omnia.plugins.grading_status.logic import DEFAULT_POSITION, POSITIONS


class GradingStatusSettings(PersistedModel):
    """Settings for the reviewer's grading-status label."""

    # Where the plugin's old on/off switch went (``GradingStatusPlugin.switch_setting``): until
    # it is saved, it reads the old ``[plugins.grading_status] enabled`` flag, so a learner who
    # had switched Grading Status off keeps the label hidden.
    show_label: bool = Field(
        True,
        title=Text("Show the label", "Hiện nhãn"),
        description=Text(
            "Draw the label in a corner of the reviewer.\n"
            "• Off: no label at all; the features it describes grade exactly as before.\n"
            "• To keep it at hand but small, leave this on and turn on Icon only.",
            "Vẽ nhãn ở một góc màn hình ôn.\n"
            "• Tắt: không có nhãn nào; các tính năng mà nhãn mô tả vẫn chấm điểm y như "
            "trước.\n"
            "• Muốn giữ nhãn trong tầm tay mà gọn, hãy để bật và bật Chỉ biểu tượng.",
        ),
    )
    # A plain ``str`` with ``choices`` rather than a ``Literal`` (ADR-010): a corner added by a
    # newer build must not make this one refuse the section; an unknown value is drawn in the
    # default corner (``logic.normalize_position``).
    position: str = Field(
        DEFAULT_POSITION,
        title=Text("Position", "Vị trí"),
        choices=POSITIONS,
        choice_labels={
            "top_right": Text("Top right", "Trên bên phải"),
            "top_left": Text("Top left", "Trên bên trái"),
            "bottom_right": Text("Bottom right", "Dưới bên phải"),
            "bottom_left": Text("Bottom left", "Dưới bên trái"),
        },
        description=Text(
            "Which corner of the card area the label sits in.\n"
            "• Top right (default), top left, bottom right or bottom left.\n"
            "• It floats over the card without moving it, and never covers Anki's "
            "answer buttons; the top corners sit below Anki's flag and mark star.\n"
            "• Bottom right leaves room for Auto Flip's countdown ring.",
            "Nhãn nằm ở góc nào của vùng thẻ.\n"
            "• Trên bên phải (mặc định), trên bên trái, dưới bên phải hoặc dưới bên trái.\n"
            "• Nhãn nổi trên thẻ mà không đẩy thẻ đi, và không bao giờ che các nút trả lời "
            "của Anki; hai góc trên nằm dưới cờ và ngôi sao đánh dấu của Anki.\n"
            "• Dưới bên phải chừa chỗ cho vòng đếm ngược của Auto Flip.",
        ),
    )
    compact: bool = Field(
        False,
        title=Text("Icon only", "Chỉ biểu tượng"),
        description=Text(
            "Hide the label's text and keep only its ⚖ icon.\n"
            "• Hover over the icon, or click it, to see which features grade the card.\n"
            "• To remove the label completely, turn off Show the label.",
            "Ẩn chữ của nhãn, chỉ giữ biểu tượng ⚖.\n"
            "• Rê chuột lên biểu tượng, hoặc bấm vào nó, để xem tính năng nào chấm thẻ.\n"
            "• Muốn bỏ hẳn nhãn, hãy tắt Hiện nhãn.",
        ),
    )
