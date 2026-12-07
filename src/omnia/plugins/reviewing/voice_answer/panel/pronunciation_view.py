"""The Pronunciation check's reviewer scripts, built from ``gui/reviewing/voice_answer/web`` (pure).

:class:`PronunciationView` builds them: the button that opens the check on the answer side, the
panel (redrawn whole from a payload each time something arrives), and the snippets that close or
remove it. Every value reaches a script as JSON and every word comes from Python (the reviewer's
scripts hold no English, as :mod:`.view`'s ``LABELS`` pattern requires). The panel is the shared
one (``gui/shell/kit/web/pronunciation-panel.js``, drawn from
:class:`~omnia.core.intelligence.speech.pronunciation.check.CheckReport`'s payload), with the shared word drawing
(``gui/shell/kit/web/speech-words.js``) and the re-check's picker (``gui/shell/kit/web/model-source.js``).

The button and the panel are drawn after Anki has put the answer in ``#qa``
(:meth:`VoiceView.after_render`): Anki swaps ``#qa`` only once the back's images and imported
stylesheets have loaded, and a box drawn before that is wiped and never drawn again.
"""

from __future__ import annotations

import json
from typing import Any

import omnia.gui.reviewing.voice_answer as _gui
from omnia.core.language.i18n import Text, tr
from omnia.gui.shell.kit.assets import (
    ScriptSections,
    model_source,
    pronunciation_panel,
    read_asset,
    speech_words,
)
from omnia.plugins.reviewing.voice_answer.panel.view import VoiceView

#: The words of the button that opens the check (the panel's are ``PANEL_LABELS``).
LABELS = {
    "open": Text("🗣 Pronunciation check", "🗣 Kiểm tra phát âm"),
    "open_title": Text(
        "Hear what you said, see which words the model was unsure of, and find out whether "
        "a mistake was yours or the model's.",
        "Nghe lại câu bạn nói, xem model chưa chắc ở những từ nào, và tìm hiểu lỗi là do bạn "
        "hay do model.",
    ),
}

_JS = ScriptSections(_gui.__file__, "web", "pronunciation.js")
_WORDS_CSS, _WORDS_JS = speech_words()
_SOURCE_CSS, _SOURCE_JS = model_source()
_PANEL_CSS, _PANEL_JS = pronunciation_panel()
#: The shared word drawing, model picker and panel, then the box's own look.
CSS = (
    _WORDS_CSS
    + _SOURCE_CSS
    + _PANEL_CSS
    + read_asset(_gui.__file__, "web", "pronunciation.css")
)


class PronunciationView:
    """Builds the snippets the plugin evaluates in the reviewer for the Pronunciation check."""

    @staticmethod
    def labels() -> dict[str, str]:
        """:data:`LABELS` in the interface language."""
        return {key: tr(text) for key, text in LABELS.items()}

    @classmethod
    def button_js(cls) -> str:
        """Draw (once) the button that opens the check, and take a stale panel away."""
        return VoiceView.after_render(
            _JS["BUTTON"]
            .replace("/*__BOX__*/", _JS["BOX"])
            .replace("__LABELS__", json.dumps(cls.labels()))
        )

    @staticmethod
    def render_js(payload: dict[str, Any]) -> str:
        """Draw the panel from ``payload`` (``CheckReport.payload``, plus ``reveal``)."""
        return VoiceView.after_render(
            _JS["RENDER"]
            .replace("/*__BOX__*/", _JS["BOX"])
            .replace("/*__PANEL__*/", "\n".join([_WORDS_JS, _SOURCE_JS, _PANEL_JS]))
            .replace("__PAYLOAD__", json.dumps(payload))
        )

    @staticmethod
    def close_js() -> str:
        """Take the panel away, leaving the button."""
        return _JS["CLOSE"]

    @staticmethod
    def remove_js() -> str:
        """Take the button and the panel off the page."""
        return _JS["REMOVE"]
