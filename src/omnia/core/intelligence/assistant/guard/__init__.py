"""The Assistant's guardrails: before, during and after the model call (ADR-047).

* :mod:`.redactor` — :class:`QuestionRedactor`, keys, e-mail addresses and long numbers out;
* :mod:`.injection` — :class:`InjectionDetector`, attempts to change the rules, EN and VI;
* :mod:`.lexicon` — :class:`ScopeLexicon`, Omnia's and Anki's own terms, and what
  asks about a language;
* :mod:`.scope` — :class:`ScopeGuard`, the local verdict on a question's scope;
* :mod:`.support_check` — :class:`SupportCheck`, a cited paragraph against its sources;
* :mod:`.answer_audit` — :class:`AnswerAuditor`, what the model wrote, checked;
* :mod:`.refusals` — :class:`Refusals`, the pane's words when there is no answer.

Seven modules: at the package limit, so the next one splits it first.

Modules:

- ``answer_audit``: The last guard: what the model wrote is checked before it is shown as the
  answer.
- ``injection``: Prompt injection in a question, caught before any model sees it (EN and VI).
- ``lexicon``: The words that say a question is about Omnia, about Anki or about a language (the
  scope guard's lexicon).
- ``redactor``: Things that look private, taken out of a question before anything reads it.
- ``refusals``: What the pane says when there is no answer, and the notes beside an answer (EN
  and VI).
- ``scope``: Is a question about Omnia, Anki, a language or the card on screen? Decided
  locally, before any model is called.
- ``support_check``: Does a cited paragraph say what its sources say? A lexical check, after the
  answer.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.guard.answer_audit import AnswerAuditor
from omnia.core.intelligence.assistant.guard.injection import InjectionDetector
from omnia.core.intelligence.assistant.guard.lexicon import ScopeLexicon
from omnia.core.intelligence.assistant.guard.redactor import REMOVED, QuestionRedactor
from omnia.core.intelligence.assistant.guard.refusals import (
    GENERAL_LABEL,
    MANUAL_LABEL,
    OWN_KNOWLEDGE,
    REDACTED,
    TRIMMED,
    Refusals,
)
from omnia.core.intelligence.assistant.guard.scope import (
    ScopeGuard,
    ScopeVerdict,
    Verdict,
)
from omnia.core.intelligence.assistant.guard.support_check import SupportCheck

__all__ = [
    "GENERAL_LABEL",
    "MANUAL_LABEL",
    "OWN_KNOWLEDGE",
    "REDACTED",
    "REMOVED",
    "TRIMMED",
    "AnswerAuditor",
    "InjectionDetector",
    "QuestionRedactor",
    "Refusals",
    "ScopeGuard",
    "ScopeLexicon",
    "ScopeVerdict",
    "SupportCheck",
    "Verdict",
]
