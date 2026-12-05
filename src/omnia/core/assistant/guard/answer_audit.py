"""The last guard: what the model wrote is checked before it is shown as the answer.

In order (ADR-047):

1. The session's canary in the output means the model was led to repeat its rules: the whole
   answer is ``WITHDRAWN``.
2. A sentinel maps to its refusal: ``OUT_OF_SCOPE``, or ``NO_ANSWER`` → "the guides don't say".
3. Markers outside the ids the model was given (an invented ``[S9]``) are stripped.
4. A paragraph left with no valid marker is dropped.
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
        if canary and canary in reply.raw:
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
        for paragraph in reply.paragraphs:
            valid = [m for m in paragraph.markers if m in allowed]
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
            cited = [text for marker in valid for text in support.get(marker, ())]
            if not valid or not self._support.supported(paragraph.text, cited):
                dropped = True
                continue
            kept.append(
                self._links(ReplyParser.rewrite_markers(paragraph.text, set(valid)))
            )
            used.extend(m for m in valid if m not in used)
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
