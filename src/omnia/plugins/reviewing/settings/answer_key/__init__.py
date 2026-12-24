"""Typed Answers: which key submits an answer typed on a card (ADR-144).

One key for every box an answer is typed in: Anki's own (``{{type:…}}``), the one Memory Stages
draws in its hint, and Voice Answer's typing bar on the back. The page script
(``gui/reviewing/settings/answer_key/web/submit.js``) hears the key before the box does and
hands the box the Enter it already understands, so none of them knows about the setting. Omnia's
own boxes are found by ``data-omnia-answer-box``.
"""

from __future__ import annotations

from typing import Optional

import omnia.gui.reviewing.settings.answer_key as _gui
from omnia.core.components.sections import SectionSetting
from omnia.core.language.i18n import Text
from omnia.core.plugin import PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.web_injector import WebAsset
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.reviewing.settings.answer_key.config import (
    KEYS,
    AnswerKeySettings,
)

_JS = read_asset(_gui.__file__, "web", "submit.js")


@register("answer_key")
class AnswerKeySetting(SectionSetting):
    """Lets another key than Enter submit a typed answer."""

    name = "Typed Answers"
    description = Text(
        "Choose the key that submits an answer you type.",
        "Chọn phím nộp câu trả lời bạn gõ.",
    )
    group = "Reviewing"
    usage = Text(
        "Under Reviewing → Settings, pick the key; then type an answer on a card and press it.",
        "Trong Ôn tập → Cài đặt, chọn phím; rồi gõ câu trả lời trên thẻ và nhấn phím đó.",
    )
    guide = "typed-answers"
    order = 61
    config_model = AnswerKeySettings

    @staticmethod
    def script(key: str) -> str:
        """The page script with ``key`` in it (one it does not know: Enter)."""
        return _JS.replace("__KEY__", f'"{key if key in KEYS else KEYS[0]}"')

    def on_enable(self, ctx: PluginContext) -> None:
        settings: Optional[AnswerKeySettings] = ctx.settings
        # With Enter too: the page may still hold another key from before the setting changed.
        js = self.script((settings or AnswerKeySettings()).submit_key)
        ctx.web.add_asset(self.id, WebAsset(question_js=js, answer_js=js))

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.web.remove(self.id)
