"""What a message asks of the answer itself, beside any question: done again, in a language
(ADR-137).

* :mod:`.reader` — :class:`DirectiveReader`, a follow-up directive ("answer in Vietnamese",
  "shorter", "trả lời câu hỏi bạn vừa hỏi"), and :class:`Directive`, what it asks;
* :mod:`.language_request` — :class:`LanguageRequest`, the language a message asks its answer
  in.

Modules:

- ``reader``: A follow-up directive: a message that asks for the last answer again, done
  differently.
- ``language_request``: The language a message explicitly asks its answer in.

Pure: stdlib only.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.answering.directives.language_request import (
    LanguageRequest,
)
from omnia.core.intelligence.assistant.answering.directives.reader import (
    Directive,
    DirectiveKind,
    DirectiveReader,
)

__all__ = ["Directive", "DirectiveKind", "DirectiveReader", "LanguageRequest"]
