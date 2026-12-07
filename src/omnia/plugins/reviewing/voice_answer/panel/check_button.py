"""The 🗣 in Anki's bottom bar: the Pronunciation check, from anywhere on the card (pure).

The check's own button sits in the card, under what was heard; on a long back, a template that
draws the result itself, or a card its page answered, that is easy to miss. :class:`CheckBarButton`
is Voice Answer's second bar button (ADR-038, ``name="pron"``), after the 🎤: dimmed until the
answer of a card with a kept take is on screen, then a click opens or closes the panel, as the
shortcut does.
"""

from __future__ import annotations

from omnia.core.language.i18n import shortcut_label, t
from omnia.core.reviewer.bottom_bar import BarButton, BottomBar, ButtonLook

#: Its symbol.
ICON = "🗣"
#: Its name in the bar, after the plugin id (``voice_answer.pron``).
NAME = "pron"
#: Its place: right after the 🎤 (10), before Grading Status' ⚖ (20) (ADR-038).
ORDER = 15
#: The op a click sends.
CLICK_OP = "pron_toggle"


class CheckBarButton:
    """Declares the 🗣 and says whether the card on screen can be checked.

    Args:
        bar: The bottom bar seam (``ctx.bar``).
        plugin_id: Voice Answer's id.
        shortcut: The check's key, named in its tip (``""``: none bound).
    """

    def __init__(self, bar: BottomBar, plugin_id: str, shortcut: str) -> None:
        self._bar = bar
        self._plugin_id = plugin_id
        self._shortcut = shortcut

    def declare(self) -> None:
        """Put the 🗣 in the bar (drawn from its first :meth:`show`)."""
        button = BarButton(order=ORDER, click_op=CLICK_OP)
        self._bar.add_button(self._plugin_id, button, name=NAME)

    def show(self, available: bool) -> None:
        """Draw it enabled when the card on screen can be checked, dimmed otherwise."""
        if available:
            tip = (
                t(
                    "Pronunciation check ({shortcut})",
                    "Kiểm tra phát âm ({shortcut})",
                    shortcut=shortcut_label(self._shortcut),
                )
                if self._shortcut
                else t("Pronunciation check", "Kiểm tra phát âm")
            )
        else:
            tip = t(
                "Pronunciation check: answer the card by voice, then show its answer.",
                "Kiểm tra phát âm: hãy trả lời thẻ bằng giọng nói, rồi hiện đáp án.",
            )
        look = ButtonLook(ICON, "", tip, enabled=available)
        self._bar.show(self._plugin_id, look, name=NAME)
