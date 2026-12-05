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
6. A ``[ANKI]`` paragraph survives only when the question is about Anki AND the budget allows
   general knowledge (a cloud model); the reply then carries links to Anki's manual. A local
   model's reply gets the links without the paragraph.
7. A link that is not one of Anki's manual pages becomes its words: an answer cannot send the
   learner anywhere else.
8. Nothing left: ``UNKNOWN``, with the sections retrieval found as suggestions.

Everything is still Markdown; the page draws it through the guides' renderer, which escapes it
all, so HTML or a script in an answer is shown as text.

Pure: stdlib only.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from omnia.core.assistant.guard.scope_guard import ScopeVerdict
from omnia.core.assistant.guard.support_check import SupportCheck
from omnia.core.assistant.knowledge.manual_links import AnkiManualLinks, ManualLink
from omnia.core.assistant.knowledge.passage import SourceRef
from omnia.core.assistant.prompting.budget import ContextBudget
from omnia.core.assistant.prompting.reply_parser import (
    GENERAL,
    NO_ANSWER,
    OUT_OF_SCOPE,
    ModelReply,
    Paragraph,
    ReplyParser,
)
from omnia.core.assistant.reply import AssistantReply, Citation, ReplyKind

_LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")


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
        budget: ContextBudget,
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
            budget: Whether general knowledge is allowed on this endpoint.
            allowed: The markers the model was given (``S1``…, ``F``), with their sources.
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
        general_ok = verdict.allows_general_anki and budget.general_anki
        kept: list[str] = []
        used: list[str] = []
        dropped = False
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
                    dropped = True
                continue
            valid = [m for m in paragraph.markers if m in allowed]
            if not valid:
                waiting.append(paragraph)
                continue
            cited = [text for marker in valid for text in support.get(marker, ())]
            block, waiting = [*waiting, paragraph], []
            for member in block:
                if not self._support.words(member.text):
                    continue  # markers alone: they cite the block, they are not a claim
                if not self._support.supported(member.text, cited):
                    dropped = True
                    continue
                own = set(valid) if member is paragraph else set()
                kept.append(self._links(ReplyParser.rewrite_markers(member.text, own)))
                used.extend(m for m in valid if m not in used)
        if any(self._support.words(left.text) for left in waiting):
            dropped = True
        if not kept:
            return unknown
        order = [marker for marker in allowed if marker in used]
        return AssistantReply(
            ReplyKind.ANSWER if used else ReplyKind.GENERAL_ANKI,
            markdown="\n\n".join(kept),
            citations=tuple(allowed[marker] for marker in order),
            links=tuple(links) if general_kept else self._anki_links(verdict, links),
            trimmed=dropped,
        )

    def _anki_links(
        self, verdict: ScopeVerdict, links: Sequence[ManualLink]
    ) -> tuple[ManualLink, ...]:
        """The manual's pages, for a question about Anki (a local model's whole say on it)."""
        return tuple(links) if verdict.anki_hits else ()

    def _links(self, text: str) -> str:
        """Each link kept only when it is Anki's manual; otherwise its words."""

        def one(match: re.Match[str]) -> str:
            if self._manual.allows(match.group(2)):
                return match.group(0)
            return match.group(1)

        return _LINK.sub(one, text)
