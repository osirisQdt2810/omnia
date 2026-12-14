"""A model's answer as review findings (:class:`FindingParser`, :class:`LlmFinding`).

The base parser reads the first choice's message, strips a Markdown code fence, and decodes
ONE JSON object ``{"findings": [...]}`` (a bare list is taken as the findings). Anything else
is :class:`MalformedOutputError`: the source asks once more, then gives up. Each finding needs a
``path`` the chunk shows, a ``line`` the chunk shows on that path (a diff line GitHub accepts a
comment on), a severity the parser can map, and a title; any other finding is dropped and
counted. A provider subclass names its own severity words (:attr:`FindingParser.SEVERITIES`)
and reads its own message shape (:meth:`FindingParser.content`). A finding's title and body
are model text, posted as Markdown: :class:`ModelText` escapes them first.

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any, ClassVar

from review_gate.llm.diff.chunks import ReviewChunk

#: The four severities the gate knows, most severe first.
SEVERITIES = ("Critical", "Major", "Minor", "Trivial")


class ModelText:
    """Model-written text made safe to post as GitHub Markdown.

    GitHub renders raw HTML, so a ``<think>`` the model quotes vanishes as a tag. Outside code
    (fenced blocks and backtick spans, which GitHub shows literally) ``<`` and ``>`` become
    ``&lt;`` and ``&gt;``; everywhere an HTML comment opener is broken, so model text can never
    carry (or forge) one of the gate's hidden markers.
    """

    CODE = re.compile(r"(```.*?```|`[^`\n]+`)", re.DOTALL)

    @classmethod
    def escape(cls, text: str) -> str:
        """``text`` with its HTML neutralised outside code spans."""
        parts = cls.CODE.split(text.replace("<!--", "<! --"))
        for index in range(0, len(parts), 2):  # the even parts are outside code
            parts[index] = parts[index].replace("<", "&lt;").replace(">", "&gt;")
        return "".join(parts)


class MalformedOutputError(Exception):
    """The answer is not the JSON object the prompt asked for."""


@dataclass(frozen=True)
class LlmFinding:
    """One finding a model raised on a diff line."""

    path: str
    line: int
    severity: str
    title: str
    body: str
    #: The exact code the finding criticises, as the model copied it (checked against the
    #: file by :class:`~review_gate.llm.precision.evidence.EvidenceCheck`).
    quote: str = ""

    @property
    def key(self) -> tuple[str, str]:
        """``(path, title)``, case- and space-folded: the same finding raised twice."""
        return self.path, self.fold(self.title)

    @staticmethod
    def fold(title: str) -> str:
        """``title`` compared loosely: spaces, case and a final full stop ignored."""
        return " ".join(title.split()).casefold().rstrip(".")


@dataclass(frozen=True)
class ParsedAnswer:
    """The findings kept from one answer, and how many were dropped (with why)."""

    findings: tuple[LlmFinding, ...]
    off_diff: int = 0
    invalid: int = 0


class FindingParser:
    """Reads one provider's chat answer into findings; subclasses name their quirks."""

    #: Severity words (lower case) -> the gate's severity. Subclasses extend it.
    SEVERITIES: ClassVar[Mapping[str, str]] = {
        "critical": "Critical",
        "major": "Major",
        "minor": "Minor",
        "trivial": "Trivial",
    }
    FENCE = re.compile(r"^```[\w-]*\s*\n(?P<body>.*?)\n?```\s*$", re.DOTALL)
    TITLE_LIMIT = 120
    BODY_LIMIT = 1500
    QUOTE_LIMIT = 800
    #: Where models put the quoted code (the prompt asks for ``quote``).
    QUOTE_FIELDS = ("quote", "code", "evidence", "snippet")

    def content(self, answer: Mapping[str, Any]) -> str:
        """The answer's text: the first choice's ``message.content``."""
        try:
            content = answer["choices"][0]["message"].get("content")
        except (KeyError, IndexError, TypeError, AttributeError) as error:
            raise MalformedOutputError("no message in the answer") from error
        if isinstance(content, list):  # content parts: keep the text ones
            content = "".join(
                part.get("text") or ""
                for part in content
                if isinstance(part, dict) and part.get("type", "text") == "text"
            )
        if not isinstance(content, str) or not content.strip():
            raise MalformedOutputError("an empty message")
        return content

    def severity(self, word: Any) -> str:
        """The gate's severity for ``word``; empty when it is not one of this provider's."""
        if not isinstance(word, str):
            return ""
        return self.SEVERITIES.get(word.strip().strip("*_").lower(), "")

    def parse(self, answer: Mapping[str, Any], chunk: ReviewChunk) -> ParsedAnswer:
        """Return the findings of ``answer`` that sit on a line ``chunk`` shows."""
        items = self.items(self.content(answer))
        kept: list[LlmFinding] = []
        off_diff = invalid = 0
        for item in items:
            finding = self.finding(item)
            if finding is None:
                invalid += 1
                continue
            finding = self._on_chunk(finding, chunk)
            if finding is None or finding.line not in chunk.commentable(finding.path):
                off_diff += 1
            else:
                kept.append(finding)
        return ParsedAnswer(tuple(kept), off_diff, invalid)

    def items(self, text: str) -> list[Any]:
        """The ``findings`` list of the JSON in ``text``; :class:`MalformedOutputError` otherwise."""
        text = text.strip()
        fenced = self.FENCE.match(text)
        if fenced:
            text = fenced["body"].strip()
        try:
            value = json.loads(text)
        except ValueError as error:
            raise MalformedOutputError(f"not JSON ({error})") from error
        if isinstance(value, list):
            return value
        if isinstance(value, dict) and isinstance(value.get("findings"), list):
            return value["findings"]
        raise MalformedOutputError('no "findings" list in the JSON')

    def normalise(self, item: dict[str, Any]) -> dict[str, Any]:
        """The item with this provider's field names mapped to the prompt's (identity here)."""
        return item

    def finding(self, item: Any) -> LlmFinding | None:
        """One finding from one JSON item; ``None`` when a field is missing or wrong."""
        if not isinstance(item, dict):
            return None
        item = self.normalise(item)
        path = item.get("path")
        title = item.get("title")
        severity = self.severity(item.get("severity"))
        line = self._line(item.get("line"))
        if not isinstance(path, str) or not path.strip():
            return None
        if not isinstance(title, str) or not title.strip() or not severity:
            return None
        if line is None:
            return None
        body = item.get("body")
        quote = next(
            (q for q in (item.get(k) for k in self.QUOTE_FIELDS) if isinstance(q, str)),
            "",
        )
        return LlmFinding(
            self._path(path),
            line,
            severity,
            ModelText.escape(" ".join(title.split())[: self.TITLE_LIMIT]),
            ModelText.escape(body.strip() if isinstance(body, str) else "")[
                : self.BODY_LIMIT
            ],
            quote.strip("\n")[: self.QUOTE_LIMIT],
        )

    @staticmethod
    def _line(value: Any) -> int | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.strip().isdigit():
            return int(value.strip())
        return None

    @staticmethod
    def _path(path: str) -> str:
        """The path without backticks or a leading ``./``."""
        path = path.strip().strip("`")
        return path[2:] if path.startswith("./") else path

    @staticmethod
    def _on_chunk(finding: LlmFinding, chunk: ReviewChunk) -> LlmFinding | None:
        """The finding with its path as ``chunk`` names it (a ``b/`` prefix of git's diff
        dropped); ``None`` when ``chunk`` shows no such file."""
        if finding.path in chunk.paths:
            return finding
        bare = finding.path[2:] if finding.path[:2] in ("a/", "b/") else ""
        return replace(finding, path=bare) if bare in chunk.paths else None
