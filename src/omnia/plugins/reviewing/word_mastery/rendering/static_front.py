"""A rendered card front made safe and static, for the settings page's preview.

Pure: no ``aqt``/``anki`` imports. :class:`~.renderer.CardRenderer` renders a sample note's
front the way the reviewer would (:meth:`~.renderer.CardRenderer.front`); this turns that HTML
into a whole document the page shows in a sandboxed frame. Nothing in it runs or plays:

* scripts, event handlers, ``javascript:`` links and embedded frames are taken out, and the
  document's policy refuses any script that is left;
* the typing box (``[[type:…]]``) is drawn as a disabled box, and each sound
  (``[anki:play:…]``, ``[sound:…]``) as a play mark that does nothing.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

_SCRIPT = re.compile(r"<script\b.*?(?:</script\s*>|$)", re.IGNORECASE | re.DOTALL)
_EMBEDS = re.compile(r"</?(?:iframe|object|embed|frame|base)\b[^>]*>", re.IGNORECASE)
_HANDLER = re.compile(r"\s+on[a-z]+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", re.IGNORECASE)
_JS_URL = re.compile(r"(href|src|action)\s*=\s*([\"']?)\s*javascript:", re.IGNORECASE)
_TYPE_BOX = re.compile(r"\[\[type:[^\]]*\]\]")
_SOUND = re.compile(r"\[(?:anki:play:[^\]]*|sound:[^\]]*)\]")
_STYLE_END = re.compile(r"</style", re.IGNORECASE)

#: Drawn in place of a sound: a play mark that does nothing.
_PLAY = '<span class="omnia-preview-play">▶</span>'  # i18n: keep (a symbol)
_SHEET = (
    "html,body{margin:0}body{padding:10px}"
    ".omnia-preview-play{display:inline-block;padding:0 6px;opacity:.6}"
    "#typeans{width:90%;max-width:420px;font:inherit;padding:4px 8px;margin-top:8px}"
)


@dataclass(frozen=True)
class StaticFront:
    """Builds the preview's document from a rendered front and its note type's CSS.

    Attributes:
        box_label: The words in the drawn typing box (the page's language).
    """

    box_label: str

    def document(self, question: str, css: str) -> str:
        """A whole document: the front with nothing that runs, in its card's style."""
        body = self.clean(question)
        box = self._box()
        body = _TYPE_BOX.sub(lambda _match: box, body)
        body = _SOUND.sub(_PLAY, body)
        style = _STYLE_END.sub("<\\/style", css or "")
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<meta http-equiv='Content-Security-Policy' content=\"script-src 'none'\">"
            f"<style>{style}</style><style>{_SHEET}</style></head>"
            f"<body class='card'>{body}</body></html>"
        )

    @staticmethod
    def clean(question: str) -> str:
        """``question`` without scripts, event handlers, ``javascript:`` links or frames."""
        text = _SCRIPT.sub("", question or "")
        text = _EMBEDS.sub("", text)
        text = _HANDLER.sub("", text)
        return _JS_URL.sub(r"\1=\2#", text)

    def _box(self) -> str:
        label = html.escape(self.box_label, quote=True)
        return f"<center><input id='typeans' type='text' disabled placeholder='{label}'></center>"
