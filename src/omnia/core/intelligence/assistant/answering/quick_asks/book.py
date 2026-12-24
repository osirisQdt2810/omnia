"""The learner's quick asks, kept in ``[assistant]`` (:class:`QuickAskBook`, synced).

* ``quick_asks``: the list, in the order its chips are drawn. An edit is merged onto what is
  stored, by id (ADR-010): a key a newer Omnia wrote into an ask, and an ask it cannot read, stay.
  Nothing is deleted by being left out of a post, since the editor's list may be older than what
  is stored (a sample installed meanwhile, a sync): a deletion is named.
* ``quick_asks_shipped``: the ids of every ask a sample has ever added. One is added once, so an
  ask the learner rewrote stays rewritten, and one they deleted stays deleted, whatever the
  sample's next version ships.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import secrets
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import replace
from typing import Any, ClassVar

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.quick_asks.question import (
    AskScope,
    QuickAsk,
)

logger = get_logger("assistant")


class QuickAskBook:
    """Reads and writes the learner's quick asks (see the module docstring).

    Args:
        repo: The config repository.
    """

    SECTION: ClassVar[str] = "assistant"
    #: Persisted key names (ADR-010: never renamed).
    ASKS: ClassVar[str] = "quick_asks"
    SHIPPED: ClassVar[str] = "quick_asks_shipped"
    #: The longest question kept: what the scope guard reads whole.
    TEXT_CHARS: ClassVar[int] = 1000
    NAME_CHARS: ClassVar[int] = 80

    def __init__(self, repo: Any) -> None:
        self._repo = repo

    def all(self) -> list[QuickAsk]:
        """Every ask that can be read, in order."""
        read = (QuickAsk.from_value(raw) for raw in self._stored(self.ASKS))
        return [ask for ask in read if ask is not None]

    def find(self, ask_id: str) -> QuickAsk | None:
        """The ask with ``ask_id``, or None."""
        return next((ask for ask in self.all() if ask.id == ask_id), None)

    def save(
        self, posted: Sequence[Mapping[str, Any]], deleted: Collection[str] = ()
    ) -> list[QuickAsk]:
        """Store the list as the editor posted it, and return it as stored.

        A new one with no question in it yet is left out; one stored already keeps its
        question when the post has none. One without an id gets one of its own; a name left as
        it was shown keeps both its languages. What is stored and neither posted nor
        ``deleted`` stays, after the posted ones.
        """
        before = {
            raw["id"]: raw
            for raw in self._stored(self.ASKS)
            if isinstance(raw, Mapping) and isinstance(raw.get("id"), str)
        }
        kept: list[Any] = []
        seen: set[str] = set()
        for item in posted:
            ask_id = str(item.get("id") or "")
            if not ask_id or ask_id in seen:
                ask_id = f"my-{secrets.token_hex(4)}"
            old = QuickAsk.from_value(before.get(ask_id))
            text = str(item.get("text") or "")
            if not text.strip() and old is not None:
                text = old.text
            ask = QuickAsk.from_value({**item, "id": ask_id, "text": text})
            if ask is None or ask_id in deleted:
                continue
            seen.add(ask_id)
            name = " ".join(str(ask.name).split())[: self.NAME_CHARS]
            if old is not None and name in (
                str(old.name),
                getattr(old.name, "vi", old.name),
            ):
                name = old.name
            ask = replace(ask, name=name, text=ask.text.strip()[: self.TEXT_CHARS])
            kept.append({**before.get(ask.id, {}), **ask.to_value()})
        for raw in self._stored(self.ASKS):
            stored = QuickAsk.from_value(raw)
            if stored is None or stored.id not in seen.union(deleted):
                kept.append(raw)
        self._repo.update_section(self.SECTION, {self.ASKS: kept})
        return self.all()

    def add_shipped(
        self, sample: str, asks: Sequence[QuickAsk], note_type_id: str, name: str
    ) -> int:
        """Add the asks ``sample`` ships, on the note type it is installed as; the ones it
        added before are left as the learner has them.

        Args:
            sample: The sample's id (its asks are ``<sample>.<id>``).
            asks: What it ships; a scope names only the card template, if any.
            note_type_id: The installed note type's id, as text.
            name: Its name.

        Returns:
            How many were added.
        """
        shipped = [str(ask_id) for ask_id in self._stored(self.SHIPPED)]
        new = [
            replace(
                ask,
                id=f"{sample}.{ask.id}",
                where=tuple(
                    AskScope(note_type_id, name, scope.card)
                    for scope in ask.where or (AskScope("", name),)
                ),
            )
            for ask in asks
            if f"{sample}.{ask.id}" not in shipped
        ]
        if new:
            self._repo.update_section(
                self.SECTION,
                {
                    self.ASKS: [
                        *self._stored(self.ASKS),
                        *(ask.to_value() for ask in new),
                    ],
                    self.SHIPPED: [*shipped, *(ask.id for ask in new)],
                },
            )
        return len(new)

    def rebind(
        self, sample: str, note_type_id: str, name: str, exists: Callable[[str], bool]
    ) -> int:
        """Point the asks of a note type that is gone at the one now installed in its place (a
        sample deleted and installed again has a new id).

        Args:
            sample: The sample's id: an ask it shipped is its note type's whatever that was
                called then; any other is matched by the note type's name.
            note_type_id: The installed note type's id, as text.
            name: Its name.
            exists: Whether the collection has a note type with an id.

        Returns:
            How many asks changed.
        """
        changed = 0
        kept: list[Any] = []
        for raw in self._stored(self.ASKS):
            ask = QuickAsk.from_value(raw)
            if ask is not None:
                own = ask.id.startswith(f"{sample}.")
                where = tuple(
                    (
                        AskScope(note_type_id, name, scope.card)
                        if (own or scope.name == name)
                        and scope.note_type_id
                        and not exists(scope.note_type_id)
                        else scope
                    )
                    for scope in ask.where
                )
                if where != ask.where:
                    changed += 1
                    raw = {**raw, "where": [scope.to_value() for scope in where]}
            kept.append(raw)
        if changed:
            self._repo.update_section(self.SECTION, {self.ASKS: kept})
        return changed

    def _stored(self, key: str) -> list[Any]:
        try:
            value = self._repo.raw_section(self.SECTION).get(key)
        # Boundary: a config that cannot be read shows no asks; it never stops a review.
        except Exception:
            logger.exception("assistant: cannot read [%s] %s", self.SECTION, key)
            return []
        return list(value) if isinstance(value, list) else []
