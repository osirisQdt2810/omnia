"""``POST /v1/completions`` (OpenAI's legacy text-completion shape); forwarded like chat.

Holds ``CompletionRequest``, ``CompletionChoice``, ``Completion``.
"""

from __future__ import annotations

import dataclasses
from typing import Any, Optional


@dataclasses.dataclass(frozen=True)
class CompletionRequest:
    model: str
    prompt: Any = ""
    stream: bool = False
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None


@dataclasses.dataclass(frozen=True)
class CompletionChoice:
    index: int
    text: str
    finish_reason: Optional[str] = None


@dataclasses.dataclass(frozen=True)
class Completion:
    id: str
    model: str = ""
    choices: tuple[CompletionChoice, ...] = ()
    created: int = 0
    object: str = "text_completion"
