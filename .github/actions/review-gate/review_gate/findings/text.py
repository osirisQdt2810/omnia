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

    CODE = re.compile(r"(```.*?```|`[^`\n]+`)", re.DOTALL)

    @classmethod
    def escape(cls, text: str) -> str:
        """``text`` with its HTML neutralised outside code spans."""
        parts = cls.CODE.split(text.replace("<!--", "<! --"))
        for index in range(0, len(parts), 2):  # the even parts are outside code
            parts[index] = parts[index].replace("<", "&lt;").replace(">", "&gt;")
        return "".join(parts)
