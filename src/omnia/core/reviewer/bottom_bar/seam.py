"""Omnia's buttons in Anki's bottom bar, right after Edit: the :class:`BottomBar` seam (ADR-038).

The reviewer's bottom bar is its own webview (``mw.reviewer.bottom.web``), built once per review
session; per card Anki only replaces its middle cell (Show Answer, then the answer buttons), so
a row added after the Edit button in its left cell stays from card to card. A plugin that wants
a button there declares it once (:meth:`BottomBar.add_button`) and says how it looks whenever
that changes (:meth:`BottomBar.show`); the seam keeps one row for every plugin, in a fixed order,
and puts it back whenever Anki rebuilds the page.

The order is each button's :attr:`BarButton.order`, so the row reads the same whichever plugins
are on (``Edit 🎤 ⚖``, or ``Edit ⚖`` with Voice Answer off). The keys in use:

* 5 — the Assistant panel's 💬;
* 10 — Voice Answer's 🎤 record button;
* 15 — Voice Answer's 🗣 Pronunciation check (its second button, named ``pron``);
* 20 — Grading Status' ⚖ label.

A plugin may declare more than one button: each further one has a ``name``, and goes by the id
``<plugin id>.<name>`` in the bar (:func:`~.button.button_id`). A click on any of them is the
plugin's own op; disabling the plugin takes all of them away.

The bar is too short to hold anything opened from it, so a button's panel and its hover tip are
drawn in the CARD webview, above the bar (:mod:`.popover`), and closed on Esc, a click outside
them and the next card. A click on a button without a panel sends the plugin's own ``pycmd`` op
(``omnia:<plugin>:<op>``), routed by the web injector to the plugin's handler with Anki's
``ReviewerBottomBar`` as the context. Hovering and pinning are the seam's own messages, under
the router namespace :data:`NAMESPACE` (:mod:`.event`).

The bottom webview is shared with the deck browser and the overview, so nothing is evaluated in
either webview outside the review screen.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.language.i18n import Text
from omnia.core.reviewer.bottom_bar.button import (
    BarButton,
    ButtonLook,
    button_id,
)
from omnia.core.reviewer.bottom_bar.event import (
    CLOSE,
    HOVER,
    LEAVE,
    OPS,
    PIN,
    BarEvent,
)
from omnia.core.reviewer.bottom_bar.page import BarPage
from omnia.core.reviewer.bottom_bar.popover import Popover
from omnia.core.reviewer.placement.places import Placements
from omnia.core.reviewer.web_injector import PycmdHandler, WebInjector
from omnia.core.system import anki_compat

#: A widget's ``position`` value for the bottom bar.
BOTTOM_BAR = "bottom_bar"
#: Where a bar widget may be put: the bar (its default), then the four corners.
BAR_PLACEMENTS = Placements(
    BOTTOM_BAR, Text("Bottom bar, after Edit", "Thanh dưới cùng, sau nút Edit")
)
#: The router namespace of the seam's own messages; not a plugin id.
NAMESPACE = "bottom_bar"

_REFUSED: dict[str, Any] = {"ok": False}
_DONE: dict[str, Any] = {"ok": True}


class BottomBar:
    """Keeps the plugins' buttons in Anki's bottom bar and opens their popovers above it.

    Built once by the plugin manager and handed to every plugin as ``ctx.bar``.

    Args:
        web: The web injector, whose ``pycmd`` router carries the bar's messages.
    """

    def __init__(self, web: WebInjector) -> None:
        self._web = web
        self._buttons: dict[str, BarButton] = {}
        # The look each button was last shown with; a declared button without one is not drawn.
        self._looks: dict[str, ButtonLook] = {}
        # The button the pointer is on, and where (a fraction of the bar's width): a tip shown
        # for it follows its look.
        self._hovered: Optional[tuple[str, float]] = None
        self._installed = False

    # --- registration (used by feature plugins via the context) --------------------
    def add_button(self, plugin_id: str, button: BarButton, name: str = "") -> None:
        """Declare ``plugin_id``'s button (``name``: a further one); drawn from its first show."""
        key = button_id(plugin_id, name)
        self._buttons[key] = button
        self._looks.pop(key, None)

    def show(self, plugin_id: str, look: Optional[ButtonLook], name: str = "") -> None:
        """Draw ``plugin_id``'s button with ``look`` now; None takes it off for this card.

        A look for a button that is no longer declared is dropped: it is the late callback of a
        plugin switched off meanwhile (a transcription that finished after the disable).
        """
        key = button_id(plugin_id, name)
        button = self._buttons.get(key)
        if button is None:
            return
        if look is None:
            if self._looks.pop(key, None) is not None:
                self._forget_hover(key)
                self._bar_eval(BarPage.drop_js(key))
            return
        self._looks[key] = look
        self._bar_eval(BarPage.upsert_js(button.spec(key, look)))
        self._follow_tip(key)

    def remove_button(self, plugin_id: str) -> None:
        """Take every button of ``plugin_id``, their popovers and tip away (on disable).

        Idempotent. With no button left, the row, the bar's script and the popover's script go
        as well.
        """
        keys = [
            key
            for key in self._buttons
            if key == plugin_id or key.startswith(plugin_id + ".")
        ]
        for key in keys:
            del self._buttons[key]
            self._looks.pop(key, None)
            self._forget_hover(key)
        if not keys:
            return
        if self._buttons:
            for key in keys:
                self._card_eval(Popover.close_js(key))
                self._bar_eval(BarPage.drop_js(key))
        else:
            self._card_eval(Popover.remove_js())
            self._bar_eval(BarPage.remove_js())

    # --- pure helpers ---------------------------------------------------------------
    def specs(self) -> list[dict[str, Any]]:
        """What the row shows: every button with a look, in bar order."""
        drawn = sorted(
            (button.order, plugin_id)
            for plugin_id, button in self._buttons.items()
            if plugin_id in self._looks
        )
        return [
            self._buttons[plugin_id].spec(plugin_id, self._looks[plugin_id])
            for _order, plugin_id in drawn
        ]

    # --- Anki glue ------------------------------------------------------------------
    def install(self) -> None:
        """Attach the show hooks and the bar's message handlers. Idempotent."""
        if self._installed:
            return
        anki_compat.subscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.subscribe_hook("reviewer_did_show_answer", self._on_answer)
        for op in OPS:
            self._web.add_handler(NAMESPACE, op, self._handler(op))
        self._installed = True

    def uninstall(self) -> None:
        """Detach what :meth:`install` attached (profile close). Idempotent."""
        if not self._installed:
            return
        anki_compat.unsubscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.unsubscribe_hook("reviewer_did_show_answer", self._on_answer)
        self._web.remove(NAMESPACE)
        self._installed = False

    def _on_question(self, _card: Any) -> None:
        """A new card: close every popover, and put the row back if Anki rebuilt the bar."""
        if not self._buttons:
            return
        self._hovered = None
        self._card_eval(Popover.close_js())
        self._ensure()

    def _on_answer(self, _card: Any) -> None:
        if self._buttons:
            self._ensure()

    def _ensure(self) -> None:
        specs = self.specs()
        if specs:
            self._bar_eval(BarPage.ensure_js(specs))

    def _handler(self, op: str) -> PycmdHandler:
        return lambda data, context: self._on_event(op, data, context)

    def _on_event(self, op: str, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """A hover, a leave, a pin or an Esc from the bar (pycmd handler)."""
        if not anki_compat.is_reviewer_bottom_bar(context):
            return _REFUSED
        event = BarEvent.parse(op, data)
        if event is None:
            return _REFUSED
        if event.op == CLOSE:
            self._card_eval(Popover.close_js())
            return _DONE
        button = self._buttons.get(event.plugin)
        if button is None:
            return _REFUSED
        if event.op == HOVER:
            self._hovered = (event.plugin, event.at)
            if button.panel:
                self._card_eval(Popover.peek_js(event.plugin, event.at))
            else:
                self._follow_tip(event.plugin)
        elif event.op == LEAVE:
            self._forget_hover(event.plugin)
        elif event.op == PIN and button.panel:
            self._card_eval(Popover.pin_js(event.plugin, event.at))
        return _DONE

    def _follow_tip(self, plugin_id: str) -> None:
        """Show the hovered button's current tip (none: hide it); its panel is not a tip."""
        if self._hovered is None or self._hovered[0] != plugin_id:
            return
        if self._buttons[plugin_id].panel:
            return
        look = self._looks.get(plugin_id)
        if look is not None and look.tip:
            self._card_eval(Popover.tip_js(look.tip, self._hovered[1]))
        else:
            self._card_eval(Popover.untip_js())

    def _forget_hover(self, plugin_id: str) -> None:
        """The pointer is no longer on ``plugin_id``'s button: its peek or tip closes."""
        if self._hovered is None or self._hovered[0] != plugin_id:
            return
        self._hovered = None
        button = self._buttons.get(plugin_id)
        if button is not None and button.panel:
            self._card_eval(Popover.unpeek_js(plugin_id))
        else:
            self._card_eval(Popover.untip_js())

    @staticmethod
    def _bar_eval(js: str) -> None:
        if anki_compat.reviewing():
            anki_compat.reviewer_bottom_eval(js)

    @staticmethod
    def _card_eval(js: str) -> None:
        if anki_compat.reviewing():
            anki_compat.reviewer_eval(js)
