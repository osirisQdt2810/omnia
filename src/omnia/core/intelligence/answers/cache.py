"""Remembering a model's answer, so coming back to a question does not spend another call.

A clipper's panel is transient by design — click outside and it is gone — and without this, coming
back to the same text costs another request, another wait, and another few cents. Worse, it can
come back DIFFERENT: models are not deterministic, so a second look at an identical sentence can
disagree with the first, which reads as the tool being unreliable rather than as sampling.

What makes two questions one is the feature's to say: its key is a :class:`Question`, whose
``digest()`` covers everything the answer depends on (the text, the language, the model…). This
module keeps the answers, and knows when to forget one.

Pure apart from the store it is handed, so the eviction rules are testable without a file.
"""

from __future__ import annotations

import contextlib
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional, Protocol

#: How many answers to keep. One is a few kilobytes of JSON, so this stays well under a
#: megabyte — small enough to read whole on every request, large enough that a study session never
#: evicts something the user is still going back and forth over.
MAX_ENTRIES = 500

#: Serialises the whole read-modify-write, not merely the write.
#:
#: Module-level, because a per-instance lock would protect nothing: a feature builds its
#: cache PER REQUEST, so two concurrent requests hold two different objects over one file.
#: They land on HTTP worker threads and the server threads every connection, so two finishing
#: at once is ordinary rather than exotic -- and read-then-write without this means the later
#: write is built from a snapshot taken before the earlier one, which silently drops it.
#:
#: Within this process only. Two Anki profiles sharing a file would still race, but the write
#: is atomic (rename-over), so the worst case there is one lost entry rather than a torn file.
_MUTATE_LOCK = threading.RLock()

#: How long one stays useful. Not a cost measure: an answer a month old came from a model and a
#: prompt that may both have changed since. Re-asking occasionally is what stops the cache
#: becoming a museum.
MAX_AGE_SECONDS = 30 * 24 * 60 * 60


class Question(Protocol):
    """Exactly what a stored answer was the answer to: a feature's own key."""

    @property
    def text(self) -> str:
        """The text it was asked about, kept beside the answer."""
        ...

    def digest(self) -> str:
        """A stable, short id for this question: the key it is stored under."""
        ...


@dataclass(frozen=True)
class Remembered:
    """A stored answer, and the phrase it was an answer TO.

    The second half is not bookkeeping. Phrase Check's key ignores punctuation at the edges, so
    the phrase being asked now and the one that produced the answer can differ by a full stop — and
    a correction is re-read against its original to decide whether anything changed and which
    words to mark. Re-reading a cached answer against a DIFFERENT sentence made the panel report
    a correct sentence as corrected, bold a full stop nobody wrote, and list no fix explaining
    it. So the answer travels with its question.
    """

    payload: dict[str, Any]
    text: str


class AnswerCache:
    """Answers already paid for, by question.

    Args:
        read: Returns the whole stored map. Called on every lookup, so it must be cheap.
        write: Persists the whole map.
        clock: Seconds since some epoch, injected so the expiry rules are testable.
        max_entries: How many to keep.
        max_age: How old one may get before it is re-asked.
    """

    def __init__(
        self,
        read: Callable[[], dict[str, Any]],
        write: Callable[[dict[str, Any]], None],
        *,
        clock: Callable[[], float] = time.time,
        max_entries: int = MAX_ENTRIES,
        max_age: float = MAX_AGE_SECONDS,
    ) -> None:
        self._read = read
        self._write = write
        self._clock = clock
        self._max_entries = max_entries
        self._max_age = max_age

    def get(self, key: Question) -> Optional[Remembered]:
        """The stored answer to this exact question, and what it answered — or None.

        An entry past its age is treated as absent AND removed, rather than returned with a
        warning: a stale answer that still renders is one the user acts on.

        Under the lock too, not only :meth:`put` — the expiry sweep WRITES, so without it a
        sweep on one HTTP worker can save a snapshot taken before a concurrent put on another
        and drop the entry it just paid for. A read that only read would not need this.
        """
        with _MUTATE_LOCK:
            store = self._load()
            entry = store.get(key.digest())
            if not isinstance(entry, dict):
                return None
            if self._expired(entry):
                store.pop(key.digest(), None)
                self._save(store)
                return None
            payload = entry.get("payload")
            if not isinstance(payload, dict):
                return None
            # An entry written before answers carried their question falls back to asking for
            # the phrase in hand, which is the behaviour it was stored under. Such entries age
            # out on their own; nothing has to migrate them.
            text = entry.get("text")
            return Remembered(payload, text if isinstance(text, str) else "")

    def put(self, key: Question, payload: dict[str, Any]) -> None:
        """Remember an answer, the phrase it answered, and evict the oldest if there are now
        too many.

        The phrase comes off the key rather than being passed separately: they cannot then
        disagree, and an answer filed under the wrong sentence is the bug this exists to stop.
        """
        with _MUTATE_LOCK:
            store = self._load()
            store[key.digest()] = {
                "at": self._clock(),
                "text": key.text,
                "payload": payload,
            }
            self._save(self._evict(store))

    def __len__(self) -> int:
        # Under the lock like the rest: a read taken mid-write would be a count of a store that
        # never existed. Cheap, and consistency here costs nothing.
        with _MUTATE_LOCK:
            return len(self._load())

    # --- housekeeping ---------------------------------------------------------------------
    def _load(self) -> dict[str, Any]:
        try:
            store = self._read()
        except Exception:
            # A cache that cannot be read must never stop an answer; the worst case is paying
            # for one more request.
            return {}
        return dict(store) if isinstance(store, dict) else {}

    def _save(self, store: dict[str, Any]) -> None:
        # The same reasoning in the other direction: failing to remember is not a failure. The
        # user gets their answer; the next identical request pays for one more.
        with contextlib.suppress(Exception):
            self._write(store)

    def _expired(self, entry: dict[str, Any]) -> bool:
        try:
            return (self._clock() - float(entry.get("at", 0))) > self._max_age
        except (TypeError, ValueError):
            return True  # an unreadable timestamp is not one to trust

    def _evict(self, store: dict[str, Any]) -> dict[str, Any]:
        """Keep the newest ``max_entries``, and drop anything already too old."""
        alive = {
            digest: entry
            for digest, entry in store.items()
            if isinstance(entry, dict) and not self._expired(entry)
        }
        if len(alive) <= self._max_entries:
            return alive
        newest = sorted(alive.items(), key=lambda item: _at(item[1]), reverse=True)
        return dict(newest[: self._max_entries])


def _at(entry: Any) -> float:
    try:
        return float(entry.get("at", 0))
    except (AttributeError, TypeError, ValueError):
        return 0.0
