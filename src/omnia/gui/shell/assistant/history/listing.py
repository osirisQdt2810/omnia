"""The History popover's rows: each saved conversation by its title and how long ago it was used.

The pane lists the saved conversations (:class:`HistoryListing`), the one last added to first.
Each row carries what the popover draws and filters on: the title (the first question), a short
time since it was last added to ("now", "4m", "2h", "3d", then its date; in Vietnamese "vừa
xong", "4 phút", "2 giờ", "3 ngày"), the full date and time for its tooltip, whether it is the
one on screen, and whether it is bookmarked (the popover groups those apart).

Pure: stdlib and Omnia's i18n only.
"""

from __future__ import annotations

import time
from collections.abc import Iterable
from typing import Any, ClassVar

from omnia.core.intelligence.assistant.conversation_record import ConversationRecord
from omnia.core.language.i18n import t


class HistoryListing:
    """Builds the popover's rows as of ``now`` (see the module docstring).

    Args:
        now: Seconds since the epoch: what "how long ago" is counted from.
    """

    #: Seconds in a minute, an hour and a day.
    _MINUTE: ClassVar[int] = 60
    _HOUR: ClassVar[int] = 60 * 60
    _DAY: ClassVar[int] = 24 * 60 * 60
    #: From this many days on, a row shows its date instead.
    DATE_AFTER_DAYS: ClassVar[int] = 7

    def __init__(self, now: float) -> None:
        self._now = now

    def rows(
        self, records: Iterable[ConversationRecord], open_id: str
    ) -> list[dict[str, Any]]:
        """``[{id, title, ago, when, open, bookmarked}]``, in the order ``records`` come."""
        return [
            {
                "id": record.id,
                "title": record.title,
                "ago": self.ago(record.updated),
                "when": time.strftime("%Y-%m-%d %H:%M", time.localtime(record.updated)),
                "open": record.id == open_id,
                "bookmarked": record.bookmarked,
            }
            for record in records
        ]

    def ago(self, then: float) -> str:
        """How long before ``now`` ``then`` was, as short as a row's right edge allows.

        A time ahead of ``now`` (another computer's clock) reads as "now".
        """
        seconds = max(0, int(self._now - then))
        if seconds < self._MINUTE:
            return t("now", "vừa xong")
        if seconds < self._HOUR:
            return t("{n}m", "{n} phút", n=seconds // self._MINUTE)
        if seconds < self._DAY:
            return t("{n}h", "{n} giờ", n=seconds // self._HOUR)
        if seconds < self.DATE_AFTER_DAYS * self._DAY:
            return t("{n}d", "{n} ngày", n=seconds // self._DAY)
        return time.strftime("%Y-%m-%d", time.localtime(then))
