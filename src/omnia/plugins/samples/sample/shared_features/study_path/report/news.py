"""What the unlock toast says: one short line per topic that opened (:class:`UnlockNews`).

Pure: no ``aqt``/``anki`` import. The lines are ``Text`` pairs; only the code that shows them
resolves the language.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    PathPlan,
    PathSnapshot,
    Role,
)

_PRACTICE = Text(
    "Practice open: {topic} (+{count})", "Đã mở luyện tập: {topic} (+{count})"
)
_MOCK = Text("Mock ready: {topic}", "Thẻ Mock đã sẵn sàng: {topic}")
_NO_TOPIC = Text("your notes", "các note của bạn")
#: At most this many lines: a toast is read at a glance.
MAX_LINES = 3


class UnlockNews:
    """Turns a sweep's opened notes into toast lines, grouped by topic and role."""

    def lines(self, plan: PathPlan, snapshot: PathSnapshot) -> list[Text]:
        """The toast's lines, practice first (empty when nothing opened)."""
        topic_of = {
            card.note_id: (min(card.topics).label if card.topics else "")
            for card in snapshot.cards
        }
        lines: list[Text] = []
        for role, template in ((Role.PRACTICE, _PRACTICE), (Role.MOCK, _MOCK)):
            counts: dict[str, int] = {}
            for note_id in plan.released_notes.get(role, []):
                label = topic_of.get(note_id, "")
                counts[label] = counts.get(label, 0) + 1
            for label, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
                lines.append(template.format(topic=label or _NO_TOPIC, count=count))
        return lines[:MAX_LINES]
