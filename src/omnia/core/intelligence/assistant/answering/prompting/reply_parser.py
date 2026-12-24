"""What the model wrote, read back: its sentinel, or its paragraphs and what each one cites.

The output protocol (ADR-047) is plain Markdown with inline markers, because it works on every
provider and streams cleanly:

* ``[S1]``, ``[S2]``… cite a source; ``[F]`` the facts sheet; ``[C]`` the learner's
  collection; ``[S1, S3]`` or ``[S1][S3]`` several at once. A marker may sit anywhere in its
  paragraph.
* A paragraph starting with ``[ANKI]`` is general Anki knowledge, not from the guides.
* A paragraph starting with ``[OWN]`` is the model's own knowledge of a language, or of the card
  on the screen, in an answer that may also cite (ADR-146).
* ``OUT_OF_SCOPE`` or ``NO_ANSWER`` alone on the first line is a refusal.
* ``<think>…</think>`` is a reasoning model's scratchpad, never part of the answer.

Pure: stdlib only.
"""

from __future__ import annotations

import re
from collections.abc import Container
from dataclasses import dataclass
from typing import Optional

OUT_OF_SCOPE = "OUT_OF_SCOPE"
NO_ANSWER = "NO_ANSWER"
SENTINELS = (OUT_OF_SCOPE, NO_ANSWER)
#: The marker that opens a general-knowledge paragraph.
GENERAL = "[ANKI]"
#: The marker that opens a paragraph of the model's own knowledge (a language, the card).
OWN = "[OWN]"

_THINK = re.compile(r"<think>.*?</think>", re.S | re.I)
_OPEN_THINK = re.compile(r"<think>", re.I)
_MARKERS = re.compile(r"\[\s*((?:S\d+|F|C)(?:\s*[,;]\s*(?:S\d+|F|C))*)\s*\]")
#: One with the spaces around it (a no-break one too): those after it, before punctuation only.
_SPACED_MARKERS = re.compile(
    rf"[ \u00a0\u202f]*{_MARKERS.pattern}((?:[ \u00a0\u202f]+(?=[.,;:!?)\]]))?)"
)
#: :data:`OWN` at the start of a block, a list's or a quote's own signs before it.
_OWN_LEAD = re.compile(r"[\s*_>#\-\d.]*\[OWN\]")
_OWN = re.compile(r"\[OWN\]\s*")
_SENTINEL_LINE = re.compile(r"^[\s*_`#>.\-]*([A-Z_]+)[\s*_`.!]*$")


@dataclass(frozen=True)
class Paragraph:
    """One block of the answer.

    Attributes:
        text: Its Markdown, markers as written (``[ANKI]`` and ``[OWN]`` removed).
        markers: What it cites, in order, each once (``S1``, ``F``, ``C``).
        general: It is general Anki knowledge (it started with ``[ANKI]``).
        own: It is the model's own knowledge (it started with ``[OWN]``).
    """

    text: str
    markers: tuple[str, ...]
    general: bool = False
    own: bool = False


@dataclass(frozen=True)
class ModelReply:
    """The model's answer, read.

    Attributes:
        raw: Exactly what it wrote.
        sentinel: :data:`OUT_OF_SCOPE`, :data:`NO_ANSWER`, or ``""``.
        paragraphs: Its blocks, scratchpad removed (none for a sentinel).
    """

    raw: str
    sentinel: str = ""
    paragraphs: tuple[Paragraph, ...] = ()


class ReplyParser:
    """Reads a model's answer (see the module docstring)."""

    @staticmethod
    def visible(raw: str) -> str:
        """``raw`` without its scratchpad: closed ``<think>`` blocks, and an open one's rest.

        What a streamed answer may show while it arrives.
        """
        text = _THINK.sub("", raw)
        opened = _OPEN_THINK.search(text)
        if opened is not None:
            text = text[: opened.start()]
        return text.lstrip()

    @staticmethod
    def sentinel_of(text: str) -> str:
        """The sentinel ``text`` opens with, alone on its first line, or ``""``."""
        first = text.strip().split("\n", 1)[0] if text.strip() else ""
        match = _SENTINEL_LINE.match(first)
        word = match.group(1) if match else ""
        return word if word in SENTINELS else ""

    @staticmethod
    def may_be_sentinel(text: str) -> bool:
        """Whether ``text`` (the start of a stream) could still turn out to be a sentinel."""
        head = text.strip().lstrip("*_`#> ").upper()
        return any(s.startswith(head) or head.startswith(s) for s in SENTINELS)

    def parse(self, raw: str) -> ModelReply:
        """Read ``raw`` into a sentinel, or paragraphs with their markers."""
        text = self.visible(raw)
        sentinel = self.sentinel_of(text)
        if sentinel:
            return ModelReply(raw=raw, sentinel=sentinel)
        paragraphs = []
        for block in re.split(r"\n\s*\n", text.strip()):
            block = block.strip()
            if not block:
                continue
            general = block.startswith(GENERAL)
            if general:
                block = block[len(GENERAL) :].strip()
            own = not general and _OWN_LEAD.match(block) is not None
            block = _OWN.sub("", block).strip()
            if not block:
                continue
            paragraphs.append(
                Paragraph(block, self.markers(block), general=general, own=own)
            )
        return ModelReply(raw=raw, paragraphs=tuple(paragraphs))

    @staticmethod
    def markers(text: str) -> tuple[str, ...]:
        """Every marker in ``text``, in order, each once."""
        found: list[str] = []
        for match in _MARKERS.finditer(text):
            for marker in re.split(r"\s*[,;]\s*", match.group(1)):
                if marker and marker not in found:
                    found.append(marker)
        return tuple(found)

    @staticmethod
    def rewrite_markers(
        text: str, keep: set[str], issued: Optional[Container[str]] = None
    ) -> str:
        """``text`` with each marker group rewritten as ``[S1][S3]``, kept markers only. One
        taken out whole leaves no space behind, before the punctuation after it either.

        Args:
            text: Markdown as the model wrote it.
            keep: The markers that stay.
            issued: The markers the model was given: a ``[C]`` or ``[F]`` it was not given is
                text (a sound, a note), and stays as written. None: every marker is one.
        """

        def one(match: re.Match[str]) -> str:
            markers = re.split(r"\s*[,;]\s*", match.group(1))
            if issued is not None and not any(
                m in issued or m.startswith("S") for m in markers
            ):
                return match.group(0)
            kept = "".join(f"[{m}]" for m in markers if m in keep)
            return f" {kept}{match.group(2)}" if kept else ""

        return _SPACED_MARKERS.sub(one, text)
