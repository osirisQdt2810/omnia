"""The Markdown Omnia's guides are written in, drawn as HTML for a page.

A guide is read inside the settings window now (decision items 14 and 15), on the same page as
everything else, so it is drawn as HTML on Omnia's tokens rather than by ``QTextBrowser``. No
Markdown library ships with the add-on and none may be pip-installed (vendored deps are
pure-Python and few), so this draws exactly the subset the guides use, and nothing it does
not know: headings, paragraphs, bullet and numbered lists (nested by indentation), quotes,
pipe tables, fenced code, rules, and inline code, bold, italic, links and images. A hidden
note (``<!-- … -->``) in prose is dropped.

EVERYTHING is escaped before any of it becomes markup: raw HTML in a guide is shown as text,
never let in. A link is drawn without a target the page would follow; the page sends where it
points to Python, which decides (``catalog.GuideCatalog.follow``). A heading carries its anchor
(``data-anchor``, :meth:`GuideSections.slug`), which a link to it scrolls to. An image is drawn only from
what :class:`GuideMarkdown`'s owner resolves it to (a ``data:`` URI of a file inside the
guides), else its words are shown.

Pure: no ``aqt``/``anki``, so every rule here tests headless.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable
from typing import Optional

from omnia.core.language.guides.sections import CODE as _CODE
from omnia.core.language.guides.sections import COMMENT as _COMMENT
from omnia.core.language.guides.sections import HEADING as _HEADING
from omnia.core.language.guides.sections import LINK as _LINK
from omnia.core.language.guides.sections import GuideSections

_FENCE = re.compile(r"^ {0,3}(```|~~~)")
_RULE = re.compile(r"^ {0,3}([-*_])(?:\s*\1){2,}\s*$")
_QUOTE = re.compile(r"^ {0,3}>\s?(.*)$")
_ITEM = re.compile(r"^( *)([-*+]|\d{1,9}[.)])\s+(.*)$")
_TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")

_STRONG = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*|__(?=\S)(.+?)(?<=\S)__")
#: Code, a link or an image held out of a run while its emphasis is drawn (``inline``).
_HELD = re.compile("\x00(\\d+)\x00")
_EM = re.compile(r"\*(?=\S)(.+?)(?<=\S)\*|(?<!\w)_(?=\S)(.+?)(?<=\S)_(?!\w)")

#: Resolves an image's source, as written in the guide, to what the page may show (a
#: ``data:`` URI), or None to show its words instead.
ImageSource = Callable[[str], Optional[str]]


class GuideMarkdown:
    """Draws a guide's Markdown as HTML.

    Args:
        image: Resolves each image's source to a ``data:`` URI, or None (none by default).
    """

    def __init__(self, image: ImageSource = lambda _src: None) -> None:
        self._image = image

    def html(self, text: str) -> str:
        """``text`` (Markdown) as HTML."""
        return self._blocks(text.replace("\t", "    ").splitlines())

    # --- blocks --------------------------------------------------------------------------
    def _blocks(self, lines: list[str]) -> str:
        out: list[str] = []
        i = 0
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
            elif _FENCE.match(line):
                i = self._fence(lines, i, out)
            elif _HEADING.match(line):
                match = _HEADING.match(line)
                level, words = len(match.group(1)), match.group(2)
                anchor = html.escape(GuideSections.slug(words))
                out.append(
                    f'<h{level} data-anchor="{anchor}">{self.inline(words)}</h{level}>'
                )
                i += 1
            elif _RULE.match(line):
                out.append("<hr>")
                i += 1
            elif _QUOTE.match(line):
                i = self._quote(lines, i, out)
            elif self._is_table(lines, i):
                i = self._table(lines, i, out)
            elif _ITEM.match(line):
                i = self._list(lines, i, out)
            else:
                i = self._paragraph(lines, i, out)
        return "".join(out)

    @staticmethod
    def _starts_block(lines: list[str], i: int) -> bool:
        line = lines[i]
        return bool(
            not line.strip()
            or _FENCE.match(line)
            or _HEADING.match(line)
            or _RULE.match(line)
            or _QUOTE.match(line)
            or _ITEM.match(line)
            or GuideMarkdown._is_table(lines, i)
        )

    @staticmethod
    def _is_table(lines: list[str], i: int) -> bool:
        return (
            "|" in lines[i]
            and i + 1 < len(lines)
            and bool(_TABLE_RULE.match(lines[i + 1]))
        )

    def _fence(self, lines: list[str], i: int, out: list[str]) -> int:
        marker = _FENCE.match(lines[i]).group(1)
        body: list[str] = []
        i += 1
        while i < len(lines) and not lines[i].lstrip().startswith(marker):
            body.append(lines[i])
            i += 1
        out.append(f"<pre><code>{html.escape(chr(10).join(body))}</code></pre>")
        return i + 1

    def _quote(self, lines: list[str], i: int, out: list[str]) -> int:
        inner: list[str] = []
        while i < len(lines):
            match = _QUOTE.match(lines[i])
            if match is None:
                break
            inner.append(match.group(1))
            i += 1
        out.append(f"<blockquote>{self._blocks(inner)}</blockquote>")
        return i

    def _table(self, lines: list[str], i: int, out: list[str]) -> int:
        head = _cells(lines[i])
        i += 2
        rows: list[list[str]] = []
        while i < len(lines) and lines[i].strip() and "|" in lines[i]:
            rows.append(_cells(lines[i]))
            i += 1
        head_html = "".join(f"<th>{self.inline(cell)}</th>" for cell in head)
        body_html = "".join(
            "<tr>"
            + "".join(
                f"<td>{self.inline(row[k] if k < len(row) else '')}</td>"
                for k in range(len(head))
            )
            + "</tr>"
            for row in rows
        )
        out.append(
            f"<table><thead><tr>{head_html}</tr></thead><tbody>{body_html}</tbody></table>"
        )
        return i

    def _list(self, lines: list[str], i: int, out: list[str]) -> int:
        first = _ITEM.match(lines[i])
        indent = len(first.group(1))
        ordered = first.group(2)[0].isdigit()
        items: list[str] = []
        while i < len(lines):
            match = _ITEM.match(lines[i])
            if (
                match is None
                or len(match.group(1)) != indent
                or match.group(2)[0].isdigit() != ordered
            ):
                break
            body = [match.group(3)]
            inner = match.start(3)
            loose = False
            i += 1
            while i < len(lines):
                line = lines[i]
                if not line.strip():
                    after = next(
                        (k for k in range(i + 1, len(lines)) if lines[k].strip()),
                        len(lines),
                    )
                    if after < len(lines) and _indent(lines[after]) > indent:
                        loose = True
                        body.append("")
                        i += 1
                        continue
                    break
                if _indent(line) > indent:
                    body.append(line[min(_indent(line), inner) :])
                elif not self._starts_block(lines, i):
                    body.append(line.strip())  # a lazy continuation of the paragraph
                else:
                    break
                i += 1
            items.append(self._item(body, loose))
        tag = "ol" if ordered else "ul"
        start = int(first.group(2)[:-1]) if ordered else 1
        attr = f' start="{start}"' if ordered and start != 1 else ""
        out.append(f"<{tag}{attr}>{''.join(items)}</{tag}>")
        return i

    def _item(self, body: list[str], loose: bool) -> str:
        inner = self._blocks(body)
        # A tight item's first paragraph is its line, not a paragraph of its own.
        if not loose and inner.startswith("<p>"):
            end = inner.index("</p>")
            inner = inner[3:end] + inner[end + 4 :]
        return f"<li>{inner}</li>"

    def _paragraph(self, lines: list[str], i: int, out: list[str]) -> int:
        words = [lines[i].strip()]
        i += 1
        while i < len(lines) and not self._starts_block(lines, i):
            words.append(lines[i].strip())
            i += 1
        drawn = self.inline(" ".join(words))
        if drawn:  # a paragraph of only a hidden note draws nothing, not an empty <p>
            out.append(f"<p>{drawn}</p>")
        return i

    # --- inline --------------------------------------------------------------------------
    def inline(self, text: str) -> str:
        """One line's words as HTML: code, links and images, then bold and italic over the run.

        Code, links and images are held out of the run by placeholders while its emphasis is
        drawn, so emphasis may span them: a bold link (``**[Core](term:core_card)**``) is bold,
        and an italic line with code in it is italic, rather than showing their marks.
        """
        held: list[str] = []

        def hold(markup: str) -> str:
            held.append(markup)
            return f"\x00{len(held) - 1}\x00"

        parts: list[str] = []
        at = 0
        for match in _CODE.finditer(text):
            parts.append(self._links(text[at : match.start()], hold))
            parts.append(hold(f"<code>{html.escape(match.group(2).strip())}</code>"))
            at = match.end()
        parts.append(self._links(text[at:], hold))
        return _HELD.sub(lambda m: held[int(m.group(1))], _emphasis("".join(parts)))

    def _links(self, text: str, hold: Callable[[str], str]) -> str:
        """``text`` escaped, each link and image drawn and held by ``hold``; a hidden note
        (``<!-- … -->``) is dropped."""
        text = _COMMENT.sub("", text)
        parts: list[str] = []
        at = 0
        for match in _LINK.finditer(text):
            parts.append(html.escape(text[at : match.start()]))
            words, target = match.group(2), match.group(3)
            if match.group(1):
                parts.append(hold(self._img(words, target)))
            else:
                parts.append(
                    hold(
                        '<a href="#" class="omnia-guide-link" '
                        f'data-href="{html.escape(target)}">'
                        f"{_emphasis(html.escape(words))}</a>"
                    )
                )
            at = match.end()
        parts.append(html.escape(text[at:]))
        return "".join(parts)

    def _img(self, words: str, source: str) -> str:
        uri = self._image(source)
        if not uri:
            return f'<span class="omnia-guide-noimage">{html.escape(words)}</span>'
        return f'<img src="{html.escape(uri)}" alt="{html.escape(words)}">'


def _emphasis(escaped: str) -> str:
    """Bold, then italic, in text that is already escaped (escaping leaves ``*``/``_``)."""
    escaped = _STRONG.sub(
        lambda match: f"<strong>{match.group(1) or match.group(2)}</strong>", escaped
    )
    return _EM.sub(
        lambda match: f"<em>{match.group(1) or match.group(2)}</em>", escaped
    )


def _cells(row: str) -> list[str]:
    """A table row's cells: split on ``|``, but not inside code or after a backslash."""
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith("\\|"):
        row = row[:-1]
    cells: list[str] = []
    current: list[str] = []
    in_code = False
    escaped = False
    for char in row:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\" and not in_code:
            escaped = True
        elif char == "`":
            in_code = not in_code
            current.append(char)
        elif char == "|" and not in_code:
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    cells.append("".join(current).strip())
    return cells


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))
