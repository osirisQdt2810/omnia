"""What the Assistant answers, and the events an answer arrives in while it streams."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Union

from omnia.core.intelligence.assistant.knowledge.manual_links import ManualLink
from omnia.core.intelligence.assistant.knowledge.passage import SourceRef
from omnia.core.language.i18n import Text


class ReplyKind(Enum):
    """What kind of reply it is: an answer, or why there is none."""

    ANSWER = "answer"
    GENERAL_ANKI = "general_anki"
    #: The model said the sources do not answer it (``NO_ANSWER``), or wrote nothing.
    UNKNOWN = "unknown"
    #: The model wrote an answer, and the audit could match none of it to its sources.
    UNMATCHED = "unmatched"
    OUT_OF_SCOPE = "out_of_scope"
    INJECTION = "injection"
    TOO_LONG = "too_long"
    EMPTY = "empty"
    OFFLINE = "offline"
    STOPPED = "stopped"
    NEEDS_SETUP = "needs_setup"
    WITHDRAWN = "withdrawn"
    CANCELLED = "cancelled"
    #: Something unexpected went wrong in Omnia itself (logged, never shown in detail).
    FAILED = "failed"
    #: A greeting, a thanks or an "ok": a short friendly reply in the question's language that
    #: says what the Assistant can help with (ADR-070), no model called.
    SMALL_TALK = "small_talk"

    @property
    def refused(self) -> bool:
        """It never seeds a follow-up (the conversation keeps no content of it): a refusal,
        or small talk, which has nothing a follow-up could lean on."""
        return self in (
            ReplyKind.OUT_OF_SCOPE,
            ReplyKind.INJECTION,
            ReplyKind.TOO_LONG,
            ReplyKind.EMPTY,
            ReplyKind.WITHDRAWN,
            ReplyKind.SMALL_TALK,
        )


@dataclass(frozen=True)
class Citation:
    """A source the model was shown, under the marker it may cite it by.

    Attributes:
        marker: ``S1``… for a source (a guide section, code, a template, a note, a deck's
            numbers — from the prompt or an agent's tool, ADR-070), ``F`` for the facts sheet,
            ``C`` for the learner's collection.
        ref: The section.
        language: The language of the passage the model read (the reader falls back to it when
            the guide's translation has other sections).
        text: What the model read, for a source that is not a guide page (code, a card
            template, a note, a deck's numbers): its chip opens exactly this (``""`` for a
            guide).
        passage: The id of the passage the model read (``""`` for the facts and the
            collection facts): a follow-up shows the passages the last answer cited again.
    """

    marker: str
    ref: SourceRef
    language: str
    text: str = ""
    passage: str = ""


@dataclass(frozen=True)
class AssistantReply:
    """One finished reply.

    Attributes:
        kind: :class:`ReplyKind`.
        markdown: The answer, Markdown with its ``[S1]`` markers (``""`` for a refusal).
        citations: The sources the answer cites, in marker order.
        suggestions: Sections that may help when there is no answer (from retrieval, which
            works offline).
        links: Pages of Anki's manual, for a question about Anki itself.
        provider: The provider that answered (``""``: none was called).
        model: The model that answered.
        usage: Its token usage (``{"in", "out"}`` when the provider reports it).
        trimmed: The audit removed part of what the model wrote.
        redacted: Something that looked private was removed from the question first.
        detail: Why it failed, for :attr:`ReplyKind.OFFLINE` (in the current language).
        collection: The collection facts sent with the question, exactly as sent (``""``:
            none were). The ``[C]`` source shows it.
        collection_decks: The decks those facts and the agent's deck sources describe (the
            sources offer to browse them).
        steps: How many tools the agent called for it (0: answered in one call).
        redo_of: The earlier question it answered again, for a follow-up directive ("answer
            in Vietnamese", ADR-137): the next question reads this turn as that question
            (``""``: it answered its own).
        own_knowledge: Part of it is the model's own knowledge, about a language or the card
            on the screen: written without a source, and said so beside it (ADR-146).
    """

    kind: ReplyKind
    markdown: str = ""
    citations: tuple[Citation, ...] = ()
    suggestions: tuple[SourceRef, ...] = ()
    links: tuple[ManualLink, ...] = ()
    provider: str = ""
    model: str = ""
    usage: Optional[dict[str, int]] = None
    trimmed: bool = False
    redacted: bool = False
    detail: str = ""
    collection: str = ""
    collection_decks: tuple[str, ...] = ()
    steps: int = 0
    redo_of: str = ""
    own_knowledge: bool = False


@dataclass(frozen=True)
class Begin:
    """The model is called: the sources it was shown, by marker, and who answers."""

    citations: tuple[Citation, ...] = ()
    provider: str = ""
    model: str = ""
    #: The model runs on this computer (the pane says it may take a moment to start).
    local: bool = False


@dataclass(frozen=True)
class Step:
    """The agent is working: a tool runs (ADR-070). The page shows :attr:`label` dimmed, in the
    place of any draft, until the answer comes.

    Attributes:
        label: What it is doing, an EN/VI pair ("Searching your notes for resilient…").
        tool: The tool's name.
        citations: The sources the steps so far have read (the draft's chips may cite them).
    """

    label: Text
    tool: str = ""
    citations: tuple[Citation, ...] = ()


@dataclass(frozen=True)
class Chunk:
    """The next piece of the answer as the model writes it (before the audit)."""

    text: str


@dataclass(frozen=True)
class Final:
    """The reply, audited: it replaces whatever was streamed."""

    reply: AssistantReply = field(
        default_factory=lambda: AssistantReply(ReplyKind.UNKNOWN)
    )


#: What ``AssistantService.answer_stream`` yields: one :class:`Begin` when a model is called,
#: :class:`Step` while the agent's tools run, :class:`Chunk` pieces while it writes, and always
#: one :class:`Final`, last.
AnswerEvent = Union[Begin, Step, Chunk, Final]
