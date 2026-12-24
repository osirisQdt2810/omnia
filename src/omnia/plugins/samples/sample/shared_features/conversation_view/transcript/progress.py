"""How far the learner is with a step: :class:`NoteProgress` per note, read into a step's.

The reviewer glue reads each note's progress (its cards' reviews and recall, and what Study Path
says of it while it runs: secure, waiting and why, its topics); the panel shows a step's as a
status dot, its R, a 🔒 with the reason, and its topic chips.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import Text, tr

NEW = "new"
LEARNING = "learning"
SECURE = "secure"
#: The order a step's notes are merged in: the least advanced note says where the step is.
_ORDER = (NEW, LEARNING, SECURE)

#: The status dot's words.
STATES = {
    NEW: Text("new", "mới"),
    LEARNING: Text("learning", "đang học"),
    SECURE: Text("secure", "vững"),
}


@dataclass(frozen=True)
class Topic:
    """One topic a note is tagged with, as Study Path names it.

    Attributes:
        key: Its tag path below the prefix (``serving::rag::chunking``).
        label: How the map says it (``chunking``).
        learn_deck: The deck its lessons sit in (``""`` when unknown).
    """

    key: str
    label: str
    learn_deck: str = ""


@dataclass(frozen=True)
class NoteProgress:
    """Where one note stands.

    Attributes:
        state: :data:`NEW` (never answered), :data:`LEARNING` or :data:`SECURE`.
        recall: The lowest chance of recall now of its studied cards (0..1), or None when none
            is studied or it cannot be told.
        locked: Study Path holds it until its topics are ready.
        waits_for: Why it waits: each topic still in the way and how many more cards to secure.
        topics: Its topics (empty while Study Path is off).
    """

    state: str = NEW
    recall: Optional[float] = None
    locked: bool = False
    waits_for: tuple[tuple[str, int], ...] = ()
    topics: tuple[Topic, ...] = ()

    @property
    def unreached(self) -> bool:
        """Not studied yet: new, or still held by Study Path."""
        return self.state == NEW or self.locked

    @classmethod
    def merged(cls, notes: Iterable[NoteProgress]) -> NoteProgress:
        """A step's progress from its notes': the least advanced state, the lowest recall,
        locked while any note is, every reason and topic once."""
        found = list(notes)
        if not found:
            return cls()
        recalls = [n.recall for n in found if n.recall is not None]
        return cls(
            state=min((n.state for n in found), key=_rank),
            recall=min(recalls) if recalls else None,
            locked=any(n.locked for n in found),
            waits_for=tuple(dict.fromkeys(r for n in found for r in n.waits_for)),
            topics=tuple(dict.fromkeys(t for n in found for t in n.topics)),
        )

    @classmethod
    def of_step(
        cls, note_ids: Iterable[int], known: Mapping[int, NoteProgress]
    ) -> NoteProgress:
        """A step's progress from its ``note_ids`` (a note not in ``known`` counts as new)."""
        return cls.merged(known.get(nid, cls()) for nid in note_ids)

    def payload(self) -> dict[str, Any]:
        """What the panel draws of it: its dot, R, lock and reason, and topic chips."""
        reason = ""
        if self.locked:
            reason = tr(
                _WAITS.format(
                    topics=", ".join(
                        tr(_WAITS_FOR.format(topic=topic, count=count))
                        for topic, count in self.waits_for
                    )
                    or tr(_A_TOPIC)
                )
            )
        return {
            "state": self.state,
            "word": tr(STATES.get(self.state, STATES[NEW])),
            "recall": round(self.recall, 3) if self.recall is not None else None,
            "locked": self.locked,
            "reason": reason,
            "topics": [
                {"key": t.key, "label": t.label, "learnDeck": t.learn_deck}
                for t in self.topics
            ],
        }


def _rank(state: str) -> int:
    return _ORDER.index(state) if state in _ORDER else 0


_WAITS = Text(
    "Opens when its topics are learned: {topics}.",
    "Mở khi các chủ đề của nó đã học xong: {topics}.",
)
_WAITS_FOR = Text(
    "{topic} ({count} more cards secure)", "{topic} (thêm {count} thẻ vững)"
)
_A_TOPIC = Text("a topic", "một chủ đề")
