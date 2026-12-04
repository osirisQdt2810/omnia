"""The panel's ``load`` message, validated: :class:`LoadRequest`."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.plugins.thread_view.domain.conversation import QUESTION, SIDES


@dataclass(frozen=True)
class LoadRequest:
    """A ``omnia:thread_view:load:<note id>:<side>`` message from the reviewer page."""

    note_id: int
    side: str

    @classmethod
    def parse(cls, data: Mapping[str, Any]) -> Optional[LoadRequest]:
        """The request in ``data`` (the web injector's ``{"args": [...]}``), or None.

        The page is a trust boundary: a note id that is not a whole number is refused, and a
        side the page did not send, or sent wrong, reads as the question side (it hides more).
        """
        args = data.get("args")
        if not isinstance(args, list) or not args or not isinstance(args[0], str):
            return None
        if not (args[0].isascii() and args[0].isdigit()):
            return None
        side = args[1] if len(args) > 1 and args[1] in SIDES else QUESTION
        return cls(int(args[0]), side)
