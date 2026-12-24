"""An answer as a field holds it (:class:`FieldHtml`, pure).

A field is shown on every device by the learner's own card template, so it gets plain structure
and nothing else: paragraphs, lists, tables, bold and italic, with no class, no attribute, no link
and no source number. Everything else the renderer drew becomes its words, escaped; ``{{`` is
written so that Anki never reads it as a field or a cloze. A formula Anki draws (``\\(..\\)``,
``\\[..\\]``) stays as the model wrote it: a ``*`` in it is no emphasis.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import html
import re
from collections.abc import Container
from html.parser import HTMLParser
from typing import ClassVar

from omnia.core.intelligence.assistant.answering.prompting import ReplyParser
from omnia.gui.shell.guides.markdown import GuideMarkdown

#: A formula as Anki writes one, inline or on its own line.
_MATH = re.compile(r"\\\(.+?\\\)|\\\[.+?\\\]", re.S)
#: Where one was held out while the rest is drawn (private-use characters: no answer has them).
_HELD = re.compile("\ue000(\\d+)\ue001")


class FieldHtml:
    """Turns an answer's Markdown into a field's HTML (see the module docstring)."""

    @staticmethod
    def of(markdown: str, issued: Container[str] = ()) -> str:
        """``markdown`` as a field's HTML.

        Args:
            markdown: The answer.
            issued: The markers of the sources it cites: any other ``[C]`` in it is text.
        """
        formulas: list[str] = []

        def hold(match: re.Match[str]) -> str:
            formulas.append(html.escape(match.group(0), quote=False))
            return f"\ue000{len(formulas) - 1}\ue001"

        words = ReplyParser.rewrite_markers(_MATH.sub(hold, markdown), set(), issued)
        keeper = _Keeper()
        keeper.feed(GuideMarkdown().html(words.replace("[ANKI] ", "")))
        keeper.close()
        whole = _HELD.sub(lambda m: formulas[int(m.group(1))], "".join(keeper.out))
        return whole.replace("{{", "&#123;&#123;").strip()


class _Keeper(HTMLParser):
    """Keeps the tags of :attr:`KEPT`, bare, and every word."""

    KEPT: ClassVar[frozenset[str]] = frozenset(
        [
            "p",
            "br",
            "ul",
            "ol",
            "li",
            "strong",
            "em",
            "table",
            "thead",
            "tbody",
            "tr",
            "th",
            "td",
            "blockquote",
            "code",
            "pre",
            "hr",
        ]
    )
    #: A heading in a field would be drawn at the size of a page's: a bold line instead.
    HEADINGS: ClassVar[frozenset[str]] = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []

    def handle_starttag(self, tag: str, attrs: object) -> None:
        if tag in self.HEADINGS:
            self.out.append("<p><strong>")
        elif tag in self.KEPT:
            self.out.append(f"<{tag}>")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.HEADINGS:
            self.out.append("</strong></p>")
        elif tag in self.KEPT and tag not in ("br", "hr"):
            self.out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        self.out.append(html.escape(data, quote=False))
