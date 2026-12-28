"""Shortcuts: the keys of a review. Which one submits an answer typed on a card (ADR-144), and
whether Anki's letter shortcuts act meanwhile (ADR-172).

One key for every box an answer is typed in: Anki's own (``{{type:…}}``), the one Memory Stages
draws in its hint, and Voice Answer's typing bar on the back. The page script
(``gui/reviewing/settings/answer_key/web/submit.js``) hears the key before the box does and
hands the box the Enter it already understands, so none of them knows about the setting. Omnia's
own boxes are found by ``data-omnia-answer-box``.

The letters are Anki's window's own (``anki_compat.turn_off_letter_shortcuts``): off as a review
starts, and again at each question, since Anki may have made its keys anew; back on as it ends.
"""

from __future__ import annotations

import json
from typing import Any, Optional

import omnia.gui.reviewing.settings.answer_key as _gui
from omnia.core.components.sections import SectionSetting
from omnia.core.language.i18n import Text
from omnia.core.plugin import PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.reviewing.settings.answer_key.config import AnswerKeySettings
from omnia.plugins.reviewing.settings.answer_key.page.press import page_press

_JS = read_asset(_gui.__file__, "web", "submit.js")


@register("answer_key")
class AnswerKeySetting(SectionSetting):
    """Lets another key than Enter submit a typed answer, and keeps Anki's letters quiet."""

    name = "Shortcuts"
    description = Text(
        "Choose the key that submits what you type, and keep stray letters from opening windows.",
        "Chọn phím nộp câu bạn gõ, và không để chữ gõ nhầm mở cửa sổ khác.",
    )
    group = "Reviewing"
    usage = Text(
        "Under Reviewing → Settings, press the key you want; then type an answer on a card and use it.",
        "Trong Ôn tập → Cài đặt, nhấn phím bạn muốn; rồi gõ câu trả lời trên thẻ và dùng phím đó.",
    )
    guide = "shortcuts"
    order = 61
    config_model = AnswerKeySettings

    @staticmethod
    def script(key: str) -> str:
        """The page script with ``key`` (Qt's text, ``""``: Enter) in it."""
        return _JS.replace("__KEY__", json.dumps(page_press(key)))

    def on_enable(self, ctx: PluginContext) -> None:
        stored: Optional[AnswerKeySettings] = ctx.settings
        settings = stored or AnswerKeySettings()
        # With Enter too: the page may still hold another key from before the setting changed.
        js = self.script(settings.submit_key)
        ctx.web.add_asset(self.id, WebAsset(question_js=js, answer_js=js))

        if settings.letters_off:
            for hook, act in self._hooks():
                anki_compat.subscribe_hook(hook, act)
            self._quiet()

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.web.remove(self.id)
        for hook, act in self._hooks():
            anki_compat.unsubscribe_hook(hook, act)
        anki_compat.turn_off_letter_shortcuts(False)

    def _hooks(self) -> tuple[tuple[str, Any], ...]:
        return (
            ("state_did_change", self._quiet),
            ("reviewer_did_show_question", self._quiet),
        )

    @staticmethod
    def _quiet(*_args: Any) -> None:
        """Anki's letters are off while it reviews, and on anywhere else."""
        anki_compat.turn_off_letter_shortcuts(anki_compat.reviewing())
