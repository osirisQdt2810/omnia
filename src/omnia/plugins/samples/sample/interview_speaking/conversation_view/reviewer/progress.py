"""Where the learner is with each note of a conversation: :class:`ProgressReader`.

Each note's cards say whether it was ever answered and how well it is recalled now (the lowest
R of its studied cards). While Study Path runs, it says more: secure at its practice bar, held
until its topics are learned and why, and the note's topics with their Learn decks. It is asked
by name (:data:`STUDY_PATH`, ADR-019), so Conversation View works the same without it, only
without the locks, the "secure" dot and the topic chips.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    LEARNING,
    NEW,
    SECURE,
    NoteProgress,
    Topic,
)

logger = get_logger("thread_view")

#: The name Study Path publishes its running service under (a string: no import of it).
STUDY_PATH = "study_path.map"
#: Study Path's own state words, as the panel's dot reads them.
_STATES = {"new": NEW, "studying": LEARNING, "locked": NEW, "secure": SECURE}


class ProgressReader:
    """Reads the progress of a conversation's notes (main thread; one read per note)."""

    def read(self, note_ids: Iterable[int]) -> dict[int, NoteProgress]:
        """Each of ``note_ids``' progress; a note gone from the collection is left out."""
        ids = list(dict.fromkeys(note_ids))
        path = self._study_path(ids)
        found: dict[int, NoteProgress] = {}
        for nid in ids:
            note = anki_compat.get_note_or_none(nid)
            if note is None:
                continue
            found[nid] = self._note(note, path.get(nid))
        return found

    @staticmethod
    def _note(note: Any, path: Any) -> NoteProgress:
        cards = list(note.cards())
        studied = [c for c in cards if int(getattr(c, "reps", 0) or 0) > 0]
        recalls = [
            r
            for r in (anki_compat.card_retrievability(c) for c in studied)
            if r is not None
        ]
        state = LEARNING if studied else NEW
        if not isinstance(path, Mapping):
            return NoteProgress(state, min(recalls) if recalls else None)
        return NoteProgress(
            state=_STATES.get(str(path.get("state")), state) if studied else NEW,
            recall=min(recalls) if recalls else None,
            locked=bool(path.get("locked")),
            waits_for=tuple(
                (str(m.get("label", "")), int(m.get("needed", 0) or 0))
                for m in path.get("missing", ())
                if isinstance(m, Mapping)
            ),
            topics=tuple(
                Topic(
                    str(t["key"]), str(t.get("label", "")), str(t.get("learnDeck", ""))
                )
                for t in path.get("topics", ())
                if isinstance(t, Mapping) and t.get("key")
            ),
        )

    @staticmethod
    def _study_path(note_ids: list[int]) -> Mapping[int, Any]:
        """What Study Path says of the notes, while it runs: ``{note id: {...}}``."""
        ask = getattr(services.lookup(STUDY_PATH), "note_states", None)
        if not callable(ask):
            return {}
        # Another feature's failure must not cost the panel: it then shows no locks.
        try:
            found = ask(note_ids)
        except Exception:
            logger.exception(
                "thread_view: Study Path could not say where the notes are"
            )
            return {}
        return found if isinstance(found, Mapping) else {}
