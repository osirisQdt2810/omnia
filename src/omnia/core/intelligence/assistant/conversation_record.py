"""One conversation with the Assistant, as the pane keeps, lists and reopens it (:class:`ConversationRecord`).

A record holds every turn as the pane showed it — the question (redacted) and the audited reply
with its sources — so a conversation can be opened again and continued. What the next question
is read with comes from it (:meth:`ConversationRecord.history`): its in-scope turns, the
answers' words and the passages they cited. A refusal, small talk or a stopped answer stays in
the record (the pane shows it) but seeds nothing. A **bookmarked** record is kept however many
newer ones there are (:class:`~.conversation_store.ConversationStore` never prunes it).

Saved as JSON (:meth:`ConversationRecord.to_json`, :meth:`ConversationRecord.from_json`) by
:class:`~.conversation_store.ConversationStore`: every field of a reply round-trips, an EN/VI
pair as both its halves; a turn that cannot be read back is skipped, never the conversation. A
reply can hold the learner's own words (a note's fields, the collection facts), so records are
kept on this computer only.

Pure: stdlib only.
"""

from __future__ import annotations

import re
import secrets
from collections.abc import Mapping
from dataclasses import dataclass, fields
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.assistant.answering.prompting import Turn
from omnia.core.intelligence.assistant.knowledge.manual_links import ManualLink
from omnia.core.intelligence.assistant.knowledge.passage import SourceRef
from omnia.core.intelligence.assistant.reply import (
    AssistantReply,
    Citation,
    ReplyKind,
)
from omnia.core.language.i18n import Text


@dataclass(frozen=True)
class SavedTurn:
    """One question and the reply the pane showed for it.

    Attributes:
        question: The question as the learner sees it (a quick ask: its name).
        reply: What was answered.
        sent: What the model was asked, when it is not ``question``: a question about a card,
            the card's fields and the selection in it. A follow-up is read with this one.
    """

    question: str
    reply: AssistantReply
    sent: str = ""

    @property
    def answered(self) -> bool:
        """Whether a follow-up may lean on it: not stopped, not a refusal or small talk."""
        kind = self.reply.kind
        return kind is not ReplyKind.CANCELLED and not kind.refused

    @property
    def asked(self) -> str:
        """The question it answered: the earlier one a follow-up directive answered again
        (ADR-137: "answer in Vietnamese" twice redoes the same question), or its own."""
        return self.reply.redo_of or self.sent or self.question

    def turn(self) -> Turn:
        """What the next question is read with (no content when it was not answered)."""
        if not self.answered:
            return Turn("", "", False)
        citations = self.reply.citations
        cited = tuple(c.passage for c in citations if c.passage)
        own = self.reply.own_knowledge and all(c.ref.kind == "note" for c in citations)
        return Turn(self.asked, self.reply.markdown, True, cited, own)


class ConversationRecord:
    """One conversation (see the module docstring).

    Args:
        conversation_id: Its id (:meth:`valid_id`).
        created: When it started, in seconds since the epoch.
        updated: When its last turn was added (``created`` by default).
        turns: Its turns, oldest first.
        bookmarked: The learner bookmarked it: kept beyond the newest ones.
    """

    #: The most of the first question its title shows.
    TITLE_CHARS: ClassVar[int] = 60
    #: The JSON layout's version.
    VERSION: ClassVar[int] = 1
    #: What an id may be: it names a file, so nothing a page could turn into a path.
    _ID: ClassVar[re.Pattern[str]] = re.compile(r"[0-9a-f]{8,32}")

    def __init__(
        self,
        conversation_id: str,
        created: float,
        updated: Optional[float] = None,
        turns: tuple[SavedTurn, ...] = (),
        *,
        bookmarked: bool = False,
    ) -> None:
        self._id = conversation_id
        self._created = created
        self._updated = created if updated is None else updated
        self._turns = list(turns)
        self._bookmarked = bookmarked

    @classmethod
    def new(cls, now: float) -> ConversationRecord:
        """A conversation started at ``now``, with a fresh random id and no turns."""
        return cls(secrets.token_hex(8), now)

    @classmethod
    def valid_id(cls, value: object) -> bool:
        """Whether ``value`` is an id a record may have (and so a file it may be saved in)."""
        return isinstance(value, str) and cls._ID.fullmatch(value) is not None

    @property
    def id(self) -> str:
        """Its id."""
        return self._id

    @property
    def created(self) -> float:
        """When it started."""
        return self._created

    @property
    def updated(self) -> float:
        """When its last turn was added."""
        return self._updated

    @property
    def turns(self) -> tuple[SavedTurn, ...]:
        """Its turns, oldest first."""
        return tuple(self._turns)

    @property
    def bookmarked(self) -> bool:
        """Whether the learner bookmarked it (it is kept beyond the newest ones)."""
        return self._bookmarked

    @bookmarked.setter
    def bookmarked(self, on: bool) -> None:
        # Not a turn: when it was last added to stays as it was, and so does its place in
        # the list.
        self._bookmarked = bool(on)

    @property
    def title(self) -> str:
        """Its first question, cut to :attr:`TITLE_CHARS` (``""`` before the first)."""
        first = " ".join(self._turns[0].question.split()) if self._turns else ""
        if len(first) <= self.TITLE_CHARS:
            return first
        return first[: self.TITLE_CHARS - 1].rstrip() + "…"

    def add(
        self, question: str, reply: AssistantReply, now: float, *, sent: str = ""
    ) -> None:
        """Add a turn, answered at ``now`` (``sent``: see :class:`SavedTurn`)."""
        self._turns.append(SavedTurn(question, reply, sent))
        self._updated = now

    def history(self) -> tuple[Turn, ...]:
        """The in-scope turns the next question is read with, oldest first."""
        return tuple(t.turn() for t in self._turns if t.answered)

    def last_question(self) -> str:
        """The last in-scope question (``""``: none), for the guard's short follow-up."""
        return next((t.asked for t in reversed(self._turns) if t.answered), "")

    # --- JSON -------------------------------------------------------------------------------
    def to_json(self) -> dict[str, Any]:
        """The record as JSON-able data."""
        return {
            "version": self.VERSION,
            "id": self._id,
            "created": self._created,
            "updated": self._updated,
            "bookmarked": self._bookmarked,
            "turns": [
                {
                    "question": t.question,
                    "sent": t.sent,
                    "reply": ReplyJson.dump(t.reply),
                }
                for t in self._turns
            ],
        }

    @classmethod
    def from_json(cls, data: object) -> Optional[ConversationRecord]:
        """A record read back from :meth:`to_json`'s data; None when it is not one.

        A file written before bookmarks (no ``bookmarked``) reads as not bookmarked.
        """
        if not isinstance(data, Mapping) or not cls.valid_id(data.get("id")):
            return None
        created = data.get("created")
        updated = data.get("updated", created)
        if not isinstance(created, (int, float)) or not isinstance(
            updated, (int, float)
        ):
            return None
        turns = []
        for item in data.get("turns") or ():
            turn = ReplyJson.turn(item)
            if turn is not None:
                turns.append(turn)
        return cls(
            str(data["id"]),
            float(created),
            float(updated),
            tuple(turns),
            bookmarked=data.get("bookmarked") is True,
        )


class ReplyJson:
    """A reply as JSON-able data and back (every field; an EN/VI pair as both halves)."""

    @classmethod
    def dump(cls, reply: AssistantReply) -> dict[str, Any]:
        """``reply`` as JSON-able data."""
        return {
            "kind": reply.kind.value,
            "markdown": reply.markdown,
            "citations": [cls._citation(c) for c in reply.citations],
            "suggestions": [cls._ref(ref) for ref in reply.suggestions],
            "links": [
                {"title": cls._text(link.title), "url": link.url}
                for link in reply.links
            ],
            "provider": reply.provider,
            "model": reply.model,
            "usage": reply.usage,
            "trimmed": reply.trimmed,
            "redacted": reply.redacted,
            "detail": cls._text(reply.detail),
            "collection": reply.collection,
            "collection_decks": list(reply.collection_decks),
            "steps": reply.steps,
            "redo_of": reply.redo_of,
            "own_knowledge": reply.own_knowledge,
        }

    @classmethod
    def turn(cls, item: object) -> Optional[SavedTurn]:
        """One saved turn, or None when it cannot be read."""
        if not isinstance(item, Mapping):
            return None
        reply = cls.load(item.get("reply"))
        question = item.get("question")
        if reply is None or question is None:
            return None
        return SavedTurn(str(question), reply, str(item.get("sent") or ""))

    @classmethod
    def load(cls, raw: object) -> Optional[AssistantReply]:
        """A reply read back from :meth:`dump`'s data, or None when it cannot be."""
        if not isinstance(raw, Mapping):
            return None
        try:
            return AssistantReply(
                ReplyKind(raw["kind"]),
                markdown=str(raw.get("markdown", "")),
                citations=tuple(
                    cls._load_citation(c) for c in raw.get("citations", ())
                ),
                suggestions=tuple(cls._load_ref(r) for r in raw.get("suggestions", ())),
                links=tuple(
                    ManualLink(cls._load_text(link["title"]), str(link["url"]), ())
                    for link in raw.get("links", ())
                ),
                provider=str(raw.get("provider", "")),
                model=str(raw.get("model", "")),
                usage=dict(raw["usage"]) if raw.get("usage") else None,
                trimmed=bool(raw.get("trimmed", False)),
                redacted=bool(raw.get("redacted", False)),
                detail=cls._load_text(raw.get("detail", "")),
                collection=str(raw.get("collection", "")),
                collection_decks=tuple(
                    str(deck) for deck in raw.get("collection_decks", ())
                ),
                steps=int(raw.get("steps", 0)),
                redo_of=str(raw.get("redo_of", "")),
                own_knowledge=bool(raw.get("own_knowledge", False)),
            )
        # A turn written by another version, or edited by hand, is skipped, not fatal.
        except (KeyError, TypeError, ValueError):
            return None

    @classmethod
    def _citation(cls, citation: Citation) -> dict[str, Any]:
        return {
            "marker": citation.marker,
            "ref": cls._ref(citation.ref),
            "language": citation.language,
            "text": citation.text,
            "passage": citation.passage,
        }

    @classmethod
    def _load_citation(cls, raw: Mapping[str, Any]) -> Citation:
        return Citation(
            str(raw["marker"]),
            cls._load_ref(raw["ref"]),
            str(raw.get("language", "")),
            text=str(raw.get("text", "")),
            passage=str(raw.get("passage", "")),
        )

    @staticmethod
    def _ref(ref: SourceRef) -> dict[str, Any]:
        return {field.name: getattr(ref, field.name) for field in fields(ref)}

    @staticmethod
    def _load_ref(raw: Mapping[str, Any]) -> SourceRef:
        return SourceRef(
            kind=raw["kind"],
            key=str(raw["key"]),
            path=str(raw["path"]),
            section=int(raw["section"]),
            title=str(raw["title"]),
            doc_title=str(raw["doc_title"]),
        )

    @staticmethod
    def _text(value: str) -> Any:
        """A plain string as it is; an EN/VI pair as both its halves."""
        if isinstance(value, Text) and value.vi:
            return {"en": str(value), "vi": value.vi}
        return str(value)

    @staticmethod
    def _load_text(raw: Any) -> str:
        if isinstance(raw, Mapping):
            # A pair read back as it was saved, both halves.
            return Text(str(raw.get("en", "")), str(raw.get("vi", "")))  # i18n: keep
        return str(raw or "")
