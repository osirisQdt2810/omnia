"""Grading-status settings model (the plugin's own Pydantic v1 config).

The generic settings form is derived from it via
:func:`omnia.core.components.config.schema.schema_from_model`; ``grader_order`` is a map, which
that form skips: its own page edits it (``gui/grading/settings/grading_status``).
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text
from omnia.core.reviewer.bottom_bar import BAR_PLACEMENTS
from omnia.plugins.grading.settings.grading_status.pill.label import (
    DEFAULT_POSITION,
    POSITIONS,
)


class GradingStatusSettings(PersistedModel):
    """Settings for the reviewer's grading-status label."""

    # Where the plugin's old on/off switch went (``GradingStatusSetting.switch_setting``): until
    # it is saved, it reads the old ``[plugins.grading_status] enabled`` flag, so a learner who
    # had switched Grading Status off keeps the label hidden.
    show_label: bool = Field(
        True,
        per_note_type=True,
        title=Text("Show the label", "Hiện nhãn"),
        description=Help(
            what=Text(
                "Draw the label in the reviewer.",
                "Vẽ nhãn trong màn hình ôn.",
            ),
            why=Text(
                "It says which features grade the card on screen.",
                "Nhãn cho biết tính năng nào chấm thẻ đang hiện.",
            ),
            details=Text(
                "To keep it at hand but small, leave this on and turn on Show only "
                "the icon.",
                "Muốn giữ nhãn trong tầm tay mà gọn, hãy để bật và bật Chỉ hiện biểu "
                "tượng.",
            ),
            watch_out=Text(
                "Off: no label at all; the features it describes grade exactly as "
                "before.",
                "Tắt: không có nhãn nào; các tính năng mà nhãn mô tả vẫn chấm điểm y "
                "như trước.",
            ),
        ),
    )
    # A plain ``str`` with ``choices`` rather than a ``Literal`` (ADR-010): a place added by a
    # newer build must not make this one refuse the section; an unknown value is drawn in the
    # bottom bar (``logic.normalize_position``). A corner stored by an earlier build is kept.
    position: str = Field(
        DEFAULT_POSITION,
        per_note_type=True,
        title=Text("Where the label sits", "Nhãn nằm ở đâu"),
        choices=POSITIONS,
        choice_labels=BAR_PLACEMENTS.labels,
        requires="show_label",
        description=Help(
            what=Text(
                "Where the label sits.",
                "Nhãn nằm ở đâu.",
            ),
            why=Text(
                "Keep it where you look, without covering your card.",
                "Đặt nó ở chỗ bạn hay nhìn, mà không che thẻ.",
            ),
            details=(
                Text(
                    "Bottom bar, after Edit (default): in Anki's bottom bar, right "
                    "after the Edit button. Hover it for the details, which open "
                    "above the bar; click it to keep them open.",
                    "Thanh dưới cùng, sau nút Edit (mặc định): trong thanh dưới cùng "
                    "của Anki, ngay sau nút Edit. Rê chuột lên nhãn để xem chi tiết, "
                    "hiện phía trên thanh; bấm vào để giữ chi tiết mở.",
                ),
                Text(
                    "Or a corner of the card area: top right, top left, bottom right "
                    "or bottom left. It floats over the card without moving it.",
                    "Hoặc một góc của vùng thẻ: trên bên phải, trên bên trái, dưới "
                    "bên phải hoặc dưới bên trái. Nhãn nổi trên thẻ mà không đẩy thẻ "
                    "đi.",
                ),
            ),
            watch_out=Text(
                "The top corners sit below Anki's flag and mark star, and bottom "
                "right leaves room for Auto Flip's countdown ring.",
                "Hai góc trên nằm dưới cờ và ngôi sao đánh dấu của Anki, còn dưới bên "
                "phải chừa chỗ cho vòng đếm ngược của Auto Flip.",
            ),
        ),
    )
    compact: bool = Field(
        False,
        per_note_type=True,
        title=Text("Show only the icon", "Chỉ hiện biểu tượng"),
        requires="show_label",
        description=Help(
            what=Text(
                "Hide the label's text and keep only its ⚖ icon.",
                "Ẩn chữ của nhãn, chỉ giữ biểu tượng ⚖.",
            ),
            why=Text(
                "Hover over the icon, or click it, to see which features grade the "
                "card.",
                "Rê chuột lên biểu tượng, hoặc bấm vào nó, để xem tính năng nào chấm "
                "thẻ.",
            ),
            watch_out=Text(
                "To remove the label completely, turn off Show the label.",
                "Muốn bỏ hẳn nhãn, hãy tắt Hiện nhãn.",
            ),
        ),
    )
    # The learner's order of the graders and rules (ADR-094): ``{plugin id: priority}`` over the
    # priorities they registered with. A note type's own order is stored in its override entry
    # (``note_type_overrides``, ADR-090) under this same key, written by the order page; it is
    # not flagged ``per_note_type`` because the generic note-type form cannot draw a map.
    # ``Any`` values: an entry another build wrote that is not a number is ignored where it is
    # read (``EasePipeline.set_order_overrides``), never refused here (ADR-010).
    grader_order: dict[str, Any] = Field(
        default_factory=dict,
        title=Text("Grading order", "Thứ tự chấm"),
        description=Help(
            what=Text(
                "The order the graders run in, top to bottom, and where Overdue Guard "
                "runs.",
                "Thứ tự các bộ chấm chạy, từ trên xuống, và Overdue Guard chạy ở đâu.",
            ),
            why=Text(
                "A lower grader that measured the answer replaces the grade above it.",
                "Bộ chấm đứng thấp hơn đã đo câu trả lời sẽ thay điểm phía trên.",
            ),
            details=Text(
                "Set on the Grading order page below.",
                "Đặt ở trang Thứ tự chấm bên dưới.",
            ),
        ),
    )
    # A card template's own order (ADR-104): ``{note type id: {template name: {plugin id:
    # priority}}}``, written by the order page; it wins over its note type's order, which wins
    # over ``grader_order``. Values another build wrote that are not numbers are ignored where
    # they are read, never refused here (ADR-010).
    template_overrides: dict[str, Any] = Field(
        default_factory=dict,
        title=Text("Grading order per card type", "Thứ tự chấm theo loại thẻ"),
        description=Help(
            what=Text(
                "A card type's own grading order, over its note type's.",
                "Thứ tự chấm riêng của một loại thẻ, thay cho thứ tự của note type.",
            ),
            why=Text(
                "One card type can trust another grader than the rest of its note "
                "type.",
                "Một loại thẻ có thể tin một bộ chấm khác với phần còn lại của note "
                "type.",
            ),
            details=Text(
                "Set on the Grading order page below.",
                "Đặt ở trang Thứ tự chấm bên dưới.",
            ),
        ),
    )
