"""How this computer answers the items on the back of a card, and its switch in Anki's bottom bar
(pure).

"Answer the items by" (``done_answer_by``, TODO 78) is Voice or Keyboard, this computer's own
(``per_machine``, like the microphone): at home the items are said, in the office typed in a bar
under the card. :class:`AnswerBy` keeps it, switches it at once from Voice Answer's third bar
button (ADR-038, ``name="answer_by"``, after the 🎤) or its shortcut, and stores the switch, so the
next session starts the way the last one ended. Which way a take goes is the back listener's.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any, Optional

from omnia.core.language.i18n import shortcut_label, t
from omnia.core.reviewer.bottom_bar import BarButton, BottomBar, ButtonLook
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    KEYBOARD,
    VOICE,
)

#: Its symbol in each way: a studio microphone (the 🎤 before it records), and a keyboard.
ICONS = {VOICE: "🎙", KEYBOARD: "⌨"}  # i18n: keep (symbols)
#: Its name in the bar, after the plugin id (``voice_answer.answer_by``).
NAME = "answer_by"
#: Its place: right after the 🎤 (10), before the 🗣 (15) (ADR-038).
ORDER = 12
#: The op a click sends.
CLICK_OP = "answer_by"
#: Where it is stored.
KEY = "done_answer_by"


class AnswerBy:
    """This computer's Voice | Keyboard for the items, and its switch.

    Args:
        value: The stored way (anything but Keyboard reads as Voice).
        bar: The bottom bar seam (``ctx.bar``; None: no button).
        plugin_id: Voice Answer's id.
        shortcut: The key that switches it, bound and named in the button's tip (``""``:
            none).
        remember: Stores a switch (``{KEY: value}`` into Voice Answer's section).
        tell: Says a switch in a tooltip.
        on_change: Told after each switch (a take on the items in progress starts over).
    """

    def __init__(
        self,
        value: str = VOICE,
        *,
        bar: Optional[BottomBar] = None,
        plugin_id: str = "",
        shortcut: str = "",
        remember: Callable[[Mapping[str, Any]], None] = lambda _values: None,
        tell: Callable[[str], None] = lambda _text: None,
        on_change: Callable[[], None] = lambda: None,
    ) -> None:
        self._way = KEYBOARD if value == KEYBOARD else VOICE
        self._bar = bar
        self._plugin_id = plugin_id
        self._shortcut = shortcut
        self._remember = remember
        self._tell = tell
        self.on_change = on_change

    @classmethod
    def of(
        cls,
        settings: Any,
        every: Iterable[Any],
        ctx: Any,
        plugin_id: str,
        *,
        tell: Callable[[str], None],
        on_change: Callable[[], None],
    ) -> AnswerBy:
        """The switch Voice Answer's ``settings`` ask for, stored in ``plugin_id``'s section of
        ``ctx.config``, used only while any of the settings each note type and card reads
        (``every``) says a word to move on: then its key is bound, and it sits in ``ctx.bar``
        while the 🎤 does (``show_button``)."""
        used = any(scope.done_enabled for scope in every)
        return cls(
            settings.done_answer_by,
            bar=ctx.bar if used and settings.show_button else None,
            plugin_id=plugin_id,
            shortcut=settings.answer_by_shortcut if used else "",
            remember=lambda values: ctx.config.update_section(plugin_id, dict(values)),
            tell=tell,
            on_change=on_change,
        )

    @property
    def keyboard(self) -> bool:
        """Whether the items are typed on this computer now."""
        return self._way == KEYBOARD

    @property
    def shortcut(self) -> str:
        """The key that switches it (``""``: none bound)."""
        return self._shortcut

    def declare(self) -> None:
        """Put the switch in the bar, showing the way in use."""
        if self._bar is None:
            return
        button = BarButton(order=ORDER, click_op=CLICK_OP)
        self._bar.add_button(self._plugin_id, button, name=NAME)
        self._show()

    def flip(self) -> None:
        """Switch to the other way: stored, shown on the button, said, and acted on."""
        self._way = VOICE if self.keyboard else KEYBOARD
        self._remember({KEY: self._way})
        self._show()
        self._tell(
            t("The items are typed now.", "Giờ các mục được gõ.")
            if self.keyboard
            else t("The items are said now.", "Giờ các mục được nói.")
        )
        self.on_change()

    def _show(self) -> None:
        if self._bar is None:
            return
        look = ButtonLook(ICONS[self._way], "", self._tip())
        self._bar.show(self._plugin_id, look, name=NAME)

    def _tip(self) -> str:
        """What hovering the button says: the way in use, and how to switch."""
        keys = shortcut_label(self._shortcut) if self._shortcut else ""
        if self.keyboard:
            if keys:
                return t(
                    "The items are typed. Click or press {keys} to say them.",
                    "Các mục được gõ. Bấm hoặc nhấn {keys} để nói.",
                    keys=keys,
                )
            return t(
                "The items are typed. Click to say them.",
                "Các mục được gõ. Bấm để nói.",
            )
        if keys:
            return t(
                "The items are said. Click or press {keys} to type them.",
                "Các mục được nói. Bấm hoặc nhấn {keys} để gõ.",
                keys=keys,
            )
        return t(
            "The items are said. Click to type them.",
            "Các mục được nói. Bấm để gõ.",
        )
