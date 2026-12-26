"""Minimal pure-Python Markdown → HTML converter for generated text fields.

Ported from the reference Smart Notes add-on's ``convert_markdown_to_html`` so generated
text renders as HTML in Anki cards. Deliberately tiny (no third-party Markdown dependency,
which would break the pure-Python / cross-platform vendoring rule): it covers bold, italic,
ATX headers, leading whitespace, and newlines — the subset LLMs actually emit. No Anki
imports, so it unit-tests headless.
"""

from __future__ import annotations

import json
import re
from typing import Optional

# (pattern, replacement) pairs applied in order. Bold runs before italic so ``**x**`` is not
# eaten by the single-``*`` italic rule. Single-char emphasis follows CommonMark's intraword
# rules so it doesn't corrupt real text: asterisk emphasis requires non-space flanking (so
# ``3 * 4 * 5`` is left alone) but may be intraword; underscore emphasis additionally requires
# word boundaries (so ``read_file_now`` / ``a_b_c`` stay intact — CommonMark forbids intraword
# ``_``). Headers run from the most ``#`` to the fewest so ``###`` isn't matched by ``#`` first.
_INLINE_RULES: tuple[tuple[str, str], ...] = (
    (r"\*\*(.*?)\*\*", r"<strong>\1</strong>"),
    (r"__(.*?)__", r"<strong>\1</strong>"),
    (r"\*(?!\s)(.+?)(?<!\s)\*", r"<em>\1</em>"),
    (r"(?<![\w])_(?!\s)(.+?)(?<!\s)_(?![\w])", r"<em>\1</em>"),
)
_HEADER_RULES: tuple[tuple[str, str], ...] = (
    (r"###### (.*?)\n", r"<h6>\1</h6>\n"),
    (r"##### (.*?)\n", r"<h5>\1</h5>\n"),
    (r"#### (.*?)\n", r"<h4>\1</h4>\n"),
    (r"### (.*?)\n", r"<h3>\1</h3>\n"),
    (r"## (.*?)\n", r"<h2>\1</h2>\n"),
    (r"# (.*?)\n", r"<h1>\1</h1>\n"),
)
# Leading spaces/tabs only (not newlines), so list/indented lines keep their offset.
_LEADING_WS_RE = re.compile(r"^([ \t]+)", flags=re.MULTILINE)
# Three underscores or more standing alone are a gap to fill in, never emphasis: read as
# emphasis, "act ___ when" lost its gap. Kept out of the rules' way as a character no text holds.
_GAP_RE = re.compile(r"(?<!\w)_{3,}(?!\w)")
_GAP_MARK = "\x00"
# An answer that is one fenced block and nothing else.
_FENCED_RE = re.compile(r"\A\s*```\w*\s*\n(.*?)\n?\s*```\s*\Z", re.DOTALL)


def answer_to_html(answer: str) -> str:
    """A model's answer as the field holds it: data as it is, any other text as HTML.

    An answer that is a JSON object or list is read by a card's script, so it is kept as JSON on
    one line, taken out of the code fence a model likes to put around it.
    """
    data = _data_in(answer)
    return convert_markdown_to_html(answer) if data is None else data


def _data_in(answer: str) -> Optional[str]:
    """The JSON object or list ``answer`` is, on one line; None for any other text."""
    fenced = _FENCED_RE.match(answer)
    try:
        data = json.loads(fenced.group(1) if fenced else answer)
    except ValueError:
        return None
    return (
        json.dumps(data, ensure_ascii=False) if isinstance(data, (dict, list)) else None
    )


def convert_markdown_to_html(markdown: str) -> str:
    """Convert a small Markdown subset to HTML for display inside an Anki field.

    Handles bold (``**x**`` / ``__x__``), italic (``*x*`` / ``_x_``), ATX headers
    (``# x`` … ``###### x``), preserves leading whitespace as ``&nbsp;``, and turns newlines
    into ``<br>`` tags. Anything else passes through untouched, a gap to fill in (``___``) too.

    Args:
        markdown: The raw model text (may already contain HTML, which is left intact).

    Returns:
        The HTML rendering of ``markdown``.
    """
    text = _GAP_RE.sub(lambda m: _GAP_MARK * len(m.group()), markdown)
    for pattern, replacement in _INLINE_RULES:
        text = re.sub(pattern, replacement, text)
    for pattern, replacement in _HEADER_RULES:
        text = re.sub(pattern, replacement, text)
    text = _LEADING_WS_RE.sub(lambda m: "&nbsp;" * len(m.group(1)), text)
    return text.replace("\n", "<br>").replace(_GAP_MARK, "_")
