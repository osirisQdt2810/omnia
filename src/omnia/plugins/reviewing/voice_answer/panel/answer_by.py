"""How this computer answers the items on the back of a card, and its switch in Anki's bottom bar
(pure).

"Answer the items by" (``done_answer_by``, TODO 78) is Voice, Keyboard or Auto, this computer's own
(``per_machine``, like the microphone): at home the items are said, in the office typed in a bar
under the card. Auto types them while the card is young
(:class:`~..cards.answer_way.young.YoungCard`), and a switch then lasts for the review on screen
alone. Each round has its own (``done2_answer_by``): a synonym typed, then an antonym
said. :class:`AnswerBy` keeps them, switches the round being asked at once from Voice Answer's third bar
button (ADR-038, ``name="answer_by"``, after the 🎤) or its shortcut, and stores the switch, so the
next session starts the way the last one ended. Which way a take goes is the back listener's.

The button shows only on the back of a card that says a word to move on (``done_enabled``): on
a question, or a back without one, there is nothing to say or type. Its shortcut works on both
sides, so the way can be switched before the card is turned over (round 1's there).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any, Optional

from omnia.core.language.i18n import shortcut_label, t
from omnia.core.reviewer.bottom_bar import BarButton, BottomBar, ButtonLook
from omnia.plugins.reviewing.voice_answer.cards.answer_way.fields import (
    BY_REVIEWS,
    KEYBOARD,
    VOICE,
)
from omnia.plugins.reviewing.voice_answer.cards.answer_way.young import YoungCard
from omnia.plugins.reviewing.voice_answer.cards.second_round.fields import (
    FIRST,
    SECOND,
)

#: Its symbol in each way: a studio microphone (the 🎤 before it records), and a keyboard.
ICONS = {VOICE: "🎙", KEYBOARD: "⌨"}  # i18n: keep (symbols)
#: Its name in the bar, after the plugin id (``voice_answer.answer_by``).
NAME = "answer_by"
#: Its place: right after the 🎤 (10), before the 🗣 (15) (ADR-038).
ORDER = 12
#: The op a click sends.
CLICK_OP = "answer_by"
#: Where each round's is stored.
KEY = "done_answer_by"
KEY_2 = "done2_answer_by"


class AnswerBy:
    """This computer's Voice | Keyboard for the items, and its switch.

    Args:
        value: Round 1's stored way (one this build does not know reads as Voice).
        second: Round 2's (None: no card asks for a round 2).
        asking: The round being asked now: the one the button shows and switches.
        bar: The bottom bar seam (``ctx.bar``; None: no button).
        plugin_id: Voice Answer's id.
        shortcut: The key that switches it, bound and named in the button's tip (``""``:
            none).
        remember: Stores a switch (``{KEY: value}`` into Voice Answer's section).
        tell: Says a switch in a tooltip.
        on_change: Told after each switch (a take on the items in progress starts over).
        used_on: Whether a card says a word to move on on its back (the button shows there).
        types: Whether Auto types a round (its number) on the card on screen.
        here: Which review is on screen: a switch in Auto lasts for it alone.
    """

    def __init__(
        self,
        value: str = VOICE,
        second: Optional[str] = None,
        *,
        asking: Callable[[], int] = lambda: FIRST,
        bar: Optional[BottomBar] = None,
        plugin_id: str = "",
        shortcut: str = "",
        remember: Callable[[Mapping[str, Any]], None] = lambda _values: None,
        tell: Callable[[str], None] = lambda _text: None,
        on_change: Callable[[], None] = lambda: None,
        used_on: Callable[[Any], bool] = lambda _card: False,
        types: Callable[[int], bool] = lambda _round: False,
        here: Callable[[], Any] = lambda: None,
    ) -> None:
        self._types = types
        self._here = here
        # What Auto was switched to, by round, and the review it was switched on.
        self._once: dict[int, tuple[Any, str]] = {}
        self._ways = {
            asked: way if way in (KEYBOARD, BY_REVIEWS) else VOICE
            for asked, way in ((FIRST, value), (SECOND, second))
            if way is not None
        }
        self._asking = asking
        self._bar = bar
        self._plugin_id = plugin_id
        self._shortcut = shortcut
        self._remember = remember
        self._tell = tell
        self.on_change = on_change
        self._used_on = used_on
        # Shown on the back of a card that says a word to move on; hidden elsewhere.
        self._shown = False

    @classmethod
    def of(
        cls,
        settings: Any,
        every: Iterable[Any],
        ctx: Any,
        plugin_id: str,
        *,
        bridge: Any,
        card: Any,
        on_change: Callable[[], None],
        asking: Callable[[], int] = lambda: FIRST,
    ) -> AnswerBy:
        """The switch Voice Answer's ``settings`` ask for, stored in ``plugin_id``'s section of
        ``ctx.config``, used only while any of the settings each note type and card reads
        (``every``) says a word to move on: then its key is bound, and it sits in ``ctx.bar``
        while the 🎤 does (``show_button``), on the back of a card that says one. ``bridge`` has the
        card on screen and its reviews, ``card`` the settings each card reads."""
        scopes = list(every)
        used = any(scope.done_enabled for scope in scopes)
        two = any(scope.done_enabled and scope.done2_enabled for scope in scopes)
        stored = ctx.config.raw_section(plugin_id) if two else {}
        if KEY in stored and KEY_2 not in stored:
            # Read as round 1's until now: its own from here on, so it no longer goes with it.
            ctx.config.update_section(plugin_id, {KEY_2: settings.done2_answer_by})
        young = YoungCard(bridge, card.settings)
        return cls(
            settings.done_answer_by,
            settings.done2_answer_by if two else None,
            asking=asking,
            bar=ctx.bar if used and settings.show_button else None,
            plugin_id=plugin_id,
            shortcut=settings.answer_by_shortcut if used else "",
            remember=lambda values: ctx.config.update_section(plugin_id, dict(values)),
            tell=lambda text: bridge.tooltip(text, 3000),
            on_change=on_change,
            used_on=card.moves_on_by_word,
            types=young.typed,
            here=young.here,
        )

    def keyboard(self, asked: Optional[int] = None) -> bool:
        """Whether the items of round ``asked`` (None: the one being asked) are typed on this
        computer."""
        return self._way(self._round() if asked is None else asked) == KEYBOARD

    def _way(self, asked: int) -> str:
        """Voice or Keyboard for round ``asked`` now: as chosen, or as Auto finds the card, unless
        it was switched on this review."""
        if self._ways[asked] != BY_REVIEWS:
            return self._ways[asked]
        review, way = self._once.get(asked, (None, ""))
        if way and review == self._here():
            return way
        return KEYBOARD if self._types(asked) else VOICE

    def _round(self) -> int:
        """The round being asked, of those there are."""
        asked = self._asking()
        return asked if asked in self._ways else FIRST

    @property
    def shortcut(self) -> str:
        """The key that switches it (``""``: none bound)."""
        return self._shortcut

    def declare(self) -> None:
        """Put the switch in the bar, drawn from the first back that uses it."""
        if self._bar is None:
            return
        button = BarButton(order=ORDER, click_op=CLICK_OP)
        self._bar.add_button(self._plugin_id, button, name=NAME)

    def hooks(self) -> list[tuple[str, Callable[[Any], None]]]:
        """The reviewer hooks that show the button on a back that uses it, and hide it (none
        without a button)."""
        if self._bar is None:
            return []
        return [
            ("reviewer_did_show_question", self._on_question),
            ("reviewer_did_show_answer", self._on_answer),
        ]

    def _on_question(self, _card: Any) -> None:
        self._shown = False
        self._show()

    def _on_answer(self, card: Any) -> None:
        self._shown = self._used_on(card)
        self._show()

    def flip(self) -> None:
        """Switch the round being asked to the other way: stored (in Auto: for this review alone),
        shown on the button, said, and acted on."""
        asked, other = self._round(), VOICE if self.keyboard() else KEYBOARD
        if self._ways[asked] == BY_REVIEWS:
            self._once[asked] = (self._here(), other)
        else:
            self._ways[asked] = other
            # Both, so that a round 2 that was as round 1 until now does not go with it.
            keys = {FIRST: KEY, SECOND: KEY_2}
            self._remember({keys[each]: way for each, way in self._ways.items()})
        self._show()
        self._tell(
            t("{items}: typed now.", "{items}: giờ thì gõ.", items=self._items())
            if self.keyboard()
            else t("{items}: said now.", "{items}: giờ thì nói.", items=self._items())
        )
        self.on_change()

    def asks(self) -> None:
        """The back asks for a round's items: the button shows that round's way."""
        if self._shown:
            self._show()

    def _items(self) -> str:
        """The items the button is about, by their round when there are two."""
        if SECOND not in self._ways:
            return t("Items on the back", "Mục ở mặt sau")
        return t(
            "Items of round {number}", "Mục của lượt {number}", number=self._round()
        )

    def _show(self) -> None:
        if self._bar is None:
            return
        way = self._way(self._round())
        look = ButtonLook(ICONS[way], "", self._tip()) if self._shown else None
        self._bar.show(self._plugin_id, look, name=NAME)

    def _tip(self) -> str:
        """What hovering the button says: the way in use, how to switch, and that Auto chose it."""
        if self._ways[self._round()] != BY_REVIEWS:
            return self._way_tip()
        return t(
            "{tip} Auto chose it: a switch is for this card, this time.",
            "{tip} Tự động đã chọn: đổi thì chỉ cho thẻ này, lần này.",
            tip=self._way_tip(),
        )

    def _way_tip(self) -> str:
        keys = shortcut_label(self._shortcut) if self._shortcut else ""
        items = self._items()
        if self.keyboard():
            if keys:
                return t(
                    "{items}: typed (⌨). Click or press {keys} to say them " "instead.",
                    "{items}: gõ (⌨). Bấm hoặc nhấn {keys} để nói thay vì gõ.",
                    keys=keys,
                    items=items,
                )
            return t(
                "{items}: typed (⌨). Click to say them instead.",
                "{items}: gõ (⌨). Bấm để nói thay vì gõ.",
                items=items,
            )
        if keys:
            return t(
                "{items}: said (🎙). Click or press {keys} to type them " "instead.",
                "{items}: nói (🎙). Bấm hoặc nhấn {keys} để gõ thay vì nói.",
                keys=keys,
                items=items,
            )
        return t(
            "{items}: said (🎙). Click to type them instead.",
            "{items}: nói (🎙). Bấm để gõ thay vì nói.",
            items=items,
        )
