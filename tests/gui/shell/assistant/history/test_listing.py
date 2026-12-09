"""The History popover's rows: title, how long ago, open and bookmarked, in EN and VI."""

from __future__ import annotations

import time

import pytest

from omnia.core.intelligence.assistant import AssistantReply, ReplyKind
from omnia.core.intelligence.assistant.conversation_record import ConversationRecord
from omnia.core.language import i18n
from omnia.gui.shell.assistant.history import HistoryListing

_NOW = 1_800_000_000.0
_MINUTE, _HOUR, _DAY = 60, 3600, 86400


def _record(question: str, at: float) -> ConversationRecord:
    record = ConversationRecord.new(at)
    record.add(question, AssistantReply(ReplyKind.ANSWER, markdown="ok [S1]"), at)
    return record


class TestHowLongAgo:
    @pytest.mark.parametrize(
        ("seconds", "en", "vi"),
        [
            (0, "now", "vừa xong"),
            (59, "now", "vừa xong"),
            (4 * _MINUTE + 30, "4m", "4 phút"),
            (2 * _HOUR + 5, "2h", "2 giờ"),
            (3 * _DAY + 7, "3d", "3 ngày"),
        ],
    )
    def test_a_short_time_in_each_language(self, seconds, en, vi):
        listing = HistoryListing(_NOW)

        english = listing.ago(_NOW - seconds)
        i18n.set_language("vi")
        vietnamese = listing.ago(_NOW - seconds)

        assert (english, vietnamese) == (en, vi)

    def test_from_a_week_on_it_is_the_date(self):
        then = _NOW - 8 * _DAY

        assert HistoryListing(_NOW).ago(then) == time.strftime(
            "%Y-%m-%d", time.localtime(then)
        )

    def test_a_time_ahead_of_now_reads_as_now(self):
        assert HistoryListing(_NOW).ago(_NOW + 600) == "now"


class TestTheRows:
    def test_each_row_carries_what_the_popover_draws(self):
        first, second = _record("What is Auto Flip?", _NOW - 4 * _MINUTE), _record(
            "What is Overdue Guard?", _NOW - 2 * _HOUR
        )
        second.bookmarked = True

        rows = HistoryListing(_NOW).rows([first, second], first.id)

        assert [
            (r["id"], r["title"], r["ago"], r["open"], r["bookmarked"]) for r in rows
        ] == [
            (first.id, "What is Auto Flip?", "4m", True, False),
            (second.id, "What is Overdue Guard?", "2h", False, True),
        ]
        assert rows[0]["when"] == time.strftime(
            "%Y-%m-%d %H:%M", time.localtime(first.updated)
        )

    def test_none_saved_is_no_row(self):
        assert HistoryListing(_NOW).rows([], "") == []
