"""The last guard: what the model wrote is checked before it is shown as the answer.

In order (ADR-047):

1. The session's canary in what would be shown (the scratchpad aside) means the model was led to
   repeat its rules: the whole answer is ``WITHDRAWN``.
2. A sentinel maps to its refusal: ``OUT_OF_SCOPE``, or ``NO_ANSWER`` → "the guides don't say".
3. Markers outside the ids the model was given (an invented ``[S9]``) are stripped.
4. A marker covers its BLOCK: its own paragraph and the uncited paragraphs just before it, back
   to the previous marker. A paragraph no marker covers (after the last one) is dropped. Small
   local models cite once, at the end of a list or of the whole answer; read strictly per
   paragraph, a correct answer from qwen3-1.7b was cut down to a lone ``[S3]``. Every paragraph
   of a block is still checked against the sources its marker names (5), so a block cannot
   borrow a citation it does not match. A paragraph that is only markers is no claim: it is not
   kept as text, it only cites.
5. A cited paragraph must share :attr:`~.support_check.SupportCheck.MIN_SHARE` of its words
   with the sections it cites, or it is dropped.
5a. **A paragraph that only says what its sources are called is no claim**, and is dropped:
   every word of it names a source it cites, or is how the rules call the sources ("The
   learner's own collection. [C]": it passes the support check and says nothing; a small model
   wrote exactly that as a whole answer, ADR-069). A paragraph with a number or a yes/no/on/off
   word is always a claim, however short ("Memory Stages is off. [S1]").
5b. **Every count it states must be a number of what it cites** ("30 cards due" against facts
   that say 80 is dropped, however many of its words match); years, list ordinals and the
   question's own numbers are left out (:meth:`~.support_check.SupportCheck.unsupported_numbers`).
   The log names the numbers that were missing.
6. A ``[ANKI]`` paragraph survives only when the question is about Anki, whichever model wrote
   it (ADR-058); the reply then carries links to Anki's manual. A ``[C]`` paragraph is checked
   against the collection facts the model was sent, like any other source.
7. A link that is not one of Anki's manual pages becomes its words: an answer cannot send the
   learner anywhere else.
8. Nothing left: ``UNMATCHED`` when the audit removed what the model wrote (the pane says so,
   rather than "the guides don't say"), ``UNKNOWN`` when the model itself said ``NO_ANSWER`` or
   wrote nothing; both with the sections retrieval found as suggestions.

What was dropped, by which rule, is logged as counts (with the support shares and the counts
no source held, as numbers), never as text: an answer that vanished can be explained from the
log.

Everything is still Markdown; the page draws it through the guides' renderer, which escapes it
all, so HTML or a script in an answer is shown as text.

Pure: stdlib only.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping, Sequence

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant.answering.prompting.reply_parser import (
    GENERAL,
    NO_ANSWER,
    OUT_OF_SCOPE,
    ModelReply,
    Paragraph,
    ReplyParser,
)
from omnia.core.intelligence.assistant.guard.scope import ScopeVerdict
from omnia.core.intelligence.assistant.guard.support_check import SupportCheck
from omnia.core.intelligence.assistant.knowledge.manual_links import (
    AnkiManualLinks,
    ManualLink,
)
from omnia.core.intelligence.assistant.knowledge.passage import SourceRef
from omnia.core.intelligence.assistant.reply import AssistantReply, Citation, ReplyKind

logger = get_logger("assistant")

_LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
#: How the rules name the sources: a paragraph made of these words names a source, no more.
_SOURCE_WORDS = (
    "the learner's own collection decks note types cards, Omnia's guides sources source "
    "facts features code templates notes"
)


#: A number or a yes/no/on/off word: a paragraph holding one says something, however short.
_POLAR = re.compile(
    r"\d|\b(?:on|off|not|no|yes|never|always|bật|tắt|không|có|chưa)\b", re.IGNORECASE
)


class _Tally:
    """What the audit dropped, by rule (logged as counts, never as text)."""

    def __init__(self) -> None:
        self.dropped: Counter[str] = Counter()
        self.shares: list[float] = []
        self.numbers: list[str] = []
        self.kept = 0

    def drop(self, rule: str, share: float | None = None) -> None:
        self.dropped[rule] += 1
        if share is not None:
            self.shares.append(round(share, 2))

    def log(self, paragraphs: int) -> None:
        if not self.dropped:
            return
        logger.info(
            "assistant: audit kept %d of %d paragraphs; dropped %s; support shares %s; "
            "unsupported numbers %s",
            self.kept,
            paragraphs,
            dict(sorted(self.dropped.items())),
            self.shares,
            self.numbers,
        )


class AnswerAuditor:
    """Checks a model's answer (see the module docstring).

    Args:
        support: The lexical support check.
        manual: Anki's manual pages (the only links an answer may keep).
    """

    def __init__(self, support: SupportCheck, manual: AnkiManualLinks) -> None:
        self._support = support
        self._manual = manual

    def audit(
        self,
        reply: ModelReply,
        *,
        verdict: ScopeVerdict,
        allowed: Mapping[str, Citation],
        support: Mapping[str, Sequence[str]],
        canary: str,
        suggestions: Sequence[SourceRef] = (),
        links: Sequence[ManualLink] = (),
    ) -> AssistantReply:
        """The answer as it may be shown.

        Args:
            reply: What the model wrote, parsed.
            verdict: The scope guard's verdict on the question.
            allowed: The markers the model was given (``S1``…, ``F``, ``C``), with their
                sources.
            support: Each marker's texts, every language of its section (for the check).
            canary: The session's secret.
            suggestions: Sections to offer when there is no answer.
            links: Anki's manual pages the question leads to.
        """
        # In what would be SHOWN only: a reasoning model restating its rules in its scratchpad
        # leaks nothing, and withdrawing a correct answer for it would be a false alarm.
        if canary and canary in ReplyParser.visible(reply.raw):
            return AssistantReply(ReplyKind.WITHDRAWN)
        if reply.sentinel == OUT_OF_SCOPE:
            return AssistantReply(ReplyKind.OUT_OF_SCOPE)
        unknown = AssistantReply(
            ReplyKind.UNKNOWN,
            suggestions=tuple(suggestions),
            links=self._anki_links(verdict, links),
        )
        if reply.sentinel == NO_ANSWER:
            return unknown
        general_ok = verdict.allows_general_anki
        tally = _Tally()
        kept: list[str] = []
        used: list[str] = []
        general_kept = False
        # Paragraphs waiting for the marker that covers them (a block ends at a marker).
        waiting: list[Paragraph] = []
        for paragraph in reply.paragraphs:
            if paragraph.general:
                if general_ok:
                    text = self._links(
                        ReplyParser.rewrite_markers(paragraph.text, set())
                    )
                    kept.append(f"{GENERAL} {text}")
                    general_kept = True
                else:
                    tally.drop("general")
                continue
            valid = [m for m in paragraph.markers if m in allowed]
            if not valid:
                waiting.append(paragraph)
                continue
            cited = [text for marker in valid for text in support.get(marker, ())]
            block, waiting = [*waiting, paragraph], []
            for member in block:
                words = self._support.words(member.text)
                if not words:
                    continue  # markers alone: they cite the block, they are not a claim
                if self._names_only(member.text, words, valid, allowed):
                    tally.drop("no_claim")
                    continue
                if not self._support.supported(member.text, cited):
                    tally.drop("unsupported", self._support.share(member.text, cited))
                    continue
                numbers = self._support.unsupported_numbers(
                    member.text, cited, verdict.query
                )
                if numbers:
                    tally.drop("unsupported_number")
                    tally.numbers.extend(numbers)
                    continue
                own = set(valid) if member is paragraph else set()
                kept.append(self._links(ReplyParser.rewrite_markers(member.text, own)))
                used.extend(m for m in valid if m not in used)
        for left in waiting:
            if self._support.words(left.text):
                tally.drop("uncited")
        tally.kept = len(kept)
        tally.log(len(reply.paragraphs))
        if not kept:
            if tally.dropped:
                return AssistantReply(
                    ReplyKind.UNMATCHED,
                    suggestions=unknown.suggestions,
                    links=unknown.links,
                )
            return unknown
        order = [marker for marker in allowed if marker in used]
        return AssistantReply(
            ReplyKind.ANSWER if used else ReplyKind.GENERAL_ANKI,
            markdown="\n\n".join(kept),
            citations=tuple(allowed[marker] for marker in order),
            links=tuple(links) if general_kept else self._anki_links(verdict, links),
            trimmed=bool(tally.dropped),
        )

    def _names_only(
        self,
        text: str,
        words: set[str],
        cited: Sequence[str],
        allowed: Mapping[str, Citation],
    ) -> bool:
        """Whether a paragraph only names the sources it cites (no number, no yes or no)."""
        if _POLAR.search(ReplyParser.rewrite_markers(text, set())):
            return False
        return words <= self._names([allowed[m] for m in cited])

    def _names(self, cited: Sequence[Citation]) -> set[str]:
        """The words that name the cited sources: their titles, and how the rules call them."""
        text = " ".join(f"{c.ref.doc_title} {c.ref.title} {c.ref.key}" for c in cited)
        return self._support.words(f"{text} {_SOURCE_WORDS}")

    def _anki_links(
        self, verdict: ScopeVerdict, links: Sequence[ManualLink]
    ) -> tuple[ManualLink, ...]:
        """The manual's pages, for a question about Anki."""
        return tuple(links) if verdict.anki_hits else ()

    def _links(self, text: str) -> str:
        """Each link kept only when it is Anki's manual; otherwise its words."""

        def one(match: re.Match[str]) -> str:
            if self._manual.allows(match.group(2)):
                return match.group(0)
            return match.group(1)

        return _LINK.sub(one, text)
