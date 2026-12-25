"""Shadowing's settings: one note type's entry, and the feature's section ``[shadowing]``."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text


class ShadowingNoteType(PersistedModel):
    """One entry of ``[shadowing] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text(
            "Check what I say in Shadowing", "Kiểm tra câu tôi nói khi Shadowing"
        ),
        description=Help(
            what=Text(
                "The Shadowing tab gets a microphone: say the line and see which words were "
                "heard.",
                "Tab Shadowing có thêm micro: nói lại câu thoại và xem từ nào nghe được.",
            ),
            why=Text(
                "A word the model cannot make out is one to say again.",
                "Từ nào model không nghe ra thì hãy nói lại từ đó.",
            ),
            watch_out=Text(
                "It uses Voice Answer's microphone and speech model, so Voice Answer must be "
                "on. It never grades the card.",
                "Tính năng dùng micro và model giọng nói của Voice Answer, nên cần bật Voice "
                "Answer. Nó không bao giờ chấm thẻ.",
            ),
        ),
    )


class ShadowingSettings(PersistedModel):
    """Shadowing's section: when the microphone opens, and its note types."""

    listen_after_line: bool = Field(
        False,
        title=Text(
            "Listen as soon as the line ends", "Nghe ngay khi câu thoại kết thúc"
        ),
        description=Help(
            what=Text(
                "The microphone opens by itself when a line has played, instead of at the "
                "button.",
                "Micro tự mở khi câu thoại phát xong, thay vì phải bấm nút.",
            ),
            why=Text(
                "You repeat line after line without touching the computer.",
                "Bạn nhại lại từng câu mà không cần chạm vào máy tính.",
            ),
        ),
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=ShadowingNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether its Shadowing tab has a microphone.",
                "Theo từng note type: tab Shadowing của nó có micro hay không.",
            ),
            why=Text(
                "Only a card with a Shadowing tab, as Movie Listening has, can use it.",
                "Chỉ thẻ có tab Shadowing, như Movie Listening, mới dùng được.",
            ),
        ),
    )
