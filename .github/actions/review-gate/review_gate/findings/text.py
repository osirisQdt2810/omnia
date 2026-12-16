"""Model-written text made safe to post as GitHub Markdown (:class:`ModelText`).

Pure: stdlib only, no I/O.
"""

from __future__ import annotations

import re


class ModelText:
    """Model-written text made safe to post as GitHub Markdown.

    GitHub renders raw HTML, so a ``<think>`` the model quotes vanishes as a tag. Outside code
    (fenced blocks and backtick spans, which GitHub shows literally) ``<`` and ``>`` become
    ``&lt;`` and ``&gt;``; everywhere an HTML comment opener is broken, so model text can never
    carry (or forge) one of the gate's hidden markers.
    """

    #: A fenced block, or a code span: a run of backticks closed by a run of the SAME length
    #: (Markdown's rule), so two backticks closed by one open no span.
    CODE = re.compile(r"```.*?```|(?<!`)(`+)(?!`)[^\n]+?(?<!`)\1(?!`)", re.DOTALL)

    @classmethod
    def escape(cls, text: str) -> str:
        """``text`` with its HTML neutralised outside code spans."""
        text = text.replace("<!--", "<! --")
        parts: list[str] = []
        last = 0
        for match in cls.CODE.finditer(text):
            parts.append(cls._outside(text[last : match.start()]))
            parts.append(match.group(0))
            last = match.end()
        parts.append(cls._outside(text[last:]))
        return "".join(parts)

    @staticmethod
    def _outside(text: str) -> str:
        return text.replace("<", "&lt;").replace(">", "&gt;")
