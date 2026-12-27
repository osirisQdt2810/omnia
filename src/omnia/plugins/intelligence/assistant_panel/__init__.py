"""The Assistant panel: ask the Omnia Assistant about the card being reviewed, without leaving it.

The 💬 right after Edit in Anki's bottom bar, or a key, opens a side panel on either side of the
card: the learner's quick asks as chips, a box, and the answers (ADR-146). It is the Assistant
of the settings window (the same model, scope and rules), so it has no card and no switch of its own: a
facility of the AI section, whose button, key and questions are set in the Assistant's pane.

* :mod:`.asking`: the card as it is sent, its conversation, and the answers kept on this computer;
* :mod:`.page`: the panel's script and words, and the ops its page sends;
* :mod:`.saving`: an answer kept in one of the note's fields.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.sections import SectionFacility
from omnia.core.intelligence.assistant import AssistantSettings
from omnia.core.intelligence.assistant.answering.quick_asks import QuickAskBook
from omnia.core.intelligence.assistant.answering.talk import CardTalk
from omnia.core.language.i18n import Text, shortcut_label, t
from omnia.core.plugin import PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.bottom_bar import BarButton, ButtonLook
from omnia.core.reviewer.keys import ReviewerKey, ReviewerKeys
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.assistant_panel.asking import (
    CardConversation,
    CardReader,
    PanelAssistant,
    RememberedAnswers,
)
from omnia.plugins.intelligence.assistant_panel.config import AssistantPanelSettings
from omnia.plugins.intelligence.assistant_panel.page import (
    PanelOps,
    PanelView,
    PanelWindows,
)
from omnia.plugins.intelligence.assistant_panel.page.view import CSS
from omnia.plugins.intelligence.assistant_panel.saving import AnswerWriter

_ICON = "💬"
#: The name a talk about the card on screen is opened by: ``(talk) -> bool``
#: (:meth:`~.asking.CardConversation.open_talk`), and closed: ``None`` in place of the talk.
TALK_CAPABILITY = "assistant_panel.talk"
#: Its place in the bar: right after Anki's Edit, before Voice Answer's 🎤 (10) (ADR-038).
_BAR_ORDER = 5


@register("assistant_panel")
class AssistantPanelFacility(SectionFacility):
    """Asks the Assistant about the card on screen."""

    name = "Assistant panel"
    description = Text(
        "Ask the Omnia Assistant about the card you are reviewing.",
        "Hỏi Trợ lý Omnia về thẻ bạn đang ôn.",
    )
    group = "AI"
    guide = "assistant"
    order = 90
    config_model = AssistantPanelSettings

    def __init__(self) -> None:
        self._talk: Optional[CardConversation] = None
        self._hooks: list[tuple[str, Callable[..., Any]]] = []
        self._stop_pausing: Callable[[], None] = lambda: None
        # Whether Anki's Auto Advance was running and was stopped for the panel.
        self._advance_paused = False

    def on_enable(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        self._settings = AssistantSettings(ctx.config)
        self._book = QuickAskBook(ctx.config)
        self._keys = ReviewerKeys("Assistant")
        view = PanelView(
            anki_compat.reviewer_eval,
            self._settings.panel_width,
            anki_compat.focus_reviewer_card,
        )
        kept = ctx.paths.user_files_dir / "assistant" / "card_answers.json"
        assistant = PanelAssistant(ctx)
        self._talk = talk = CardConversation(
            session=assistant.session,
            mic=assistant.microphone,
            card=anki_compat.current_card,
            read=CardReader().read,
            book=self._book,
            remembered=RememberedAnswers(kept),
            reading=ctx.reading,
            surface=view,
            draw=assistant.draw,
            hold_keys=lambda held: anki_compat.hold_reviewer_typing_keys(held, self.id),
            tell=lambda text: anki_compat.show_tooltip(text, 3000),
        )
        ops = PanelOps(
            talk,
            self._settings,
            writer=AnswerWriter(),
            view=view,
            from_reviewer=self._from_reviewer,
            windows=PanelWindows(talk.refresh),
        )
        ctx.web.add_asset(self.id, WebAsset(css=CSS))
        services.provide(TALK_CAPABILITY, self._open_talk)
        for op, handler in ops.handlers().items():
            ctx.web.add_handler(self.id, op, handler)
        ctx.bar.add_button(self.id, BarButton(order=_BAR_ORDER, click_op="toggle"))
        self._hooks = [
            ("reviewer_did_show_question", self._on_question),
            ("reviewer_did_show_answer", talk.on_card),
            ("reviewer_will_end", talk.end),
            ("state_shortcuts_will_change", self._on_shortcuts),
        ]
        for hook, callback in self._hooks:
            anki_compat.subscribe_hook(hook, callback)
        self._stop_pausing = ctx.reading.subscribe(self._on_reading)

    def _open_talk(self, talk: Optional[CardTalk]) -> bool:
        if self._talk is None:
            return False
        if talk is not None:
            return self._talk.open_talk(talk)
        self._talk.close_talk()
        return True

    def on_disable(self, ctx: PluginContext) -> None:
        services.revoke(TALK_CAPABILITY)
        for hook, callback in self._hooks:
            anki_compat.unsubscribe_hook(hook, callback)
        self._hooks = []
        if self._talk is not None:
            self._talk.shut()
        self._talk = None
        # After the panel let go of the card: Anki's Auto Advance is on again.
        self._stop_pausing()
        ctx.bar.remove_button(self.id)
        ctx.web.remove(self.id)

    # --- the reviewer ---------------------------------------------------------------------
    def _on_question(self, card: Any) -> None:
        if self._talk is not None:
            self._talk.on_card(card)
        # Read at each card, so the Assistant pane's switch and key show at once.
        shortcut = self._settings.card_shortcut()
        tip = (
            t(
                "Ask about this card ({shortcut})",
                "Hỏi về thẻ này ({shortcut})",
                shortcut=shortcut_label(shortcut),
            )
            if shortcut
            else t("Ask about this card", "Hỏi về thẻ này")
        )
        shown = self._settings.card_button()
        self._ctx.bar.show(self.id, ButtonLook(_ICON, "", tip) if shown else None)

    def _on_reading(self, _held: bool) -> None:
        """Something is read over the card, or no more: Anki's Auto Advance waits too."""
        card_id = getattr(anki_compat.current_card(), "id", None)
        if self._ctx.reading.held(card_id):
            self._advance_paused |= anki_compat.pause_auto_advance()
        elif self._advance_paused:
            self._advance_paused = False
            anki_compat.resume_auto_advance()

    def _on_shortcuts(self, state: str, shortcuts: list[Any]) -> None:
        """Add the panel's key and each quick ask's own to the reviewer's, unless something
        holds them."""
        if state != "review" or self._talk is None:
            return
        # Bound through this object: the reviewer keeps its key list until the next state, so
        # a key bound to the conversation would outlive a disable.
        keys = [
            ReviewerKey(self._settings.card_shortcut(), lambda: self._press(), _ICON)
        ]
        for ask in self._book.all():
            keys.append(ReviewerKey(ask.shortcut, partial(self._press, ask.id), _ICON))
        self._keys.bind(keys, shortcuts)

    def _press(self, ask_id: str = "") -> None:
        if self._talk is None:
            return
        if ask_id:
            self._talk.open(run=ask_id)
        else:
            self._talk.toggle()

    @staticmethod
    def _from_reviewer(context: Any) -> bool:
        """Whether a message came from the reviewer on screen or its bottom bar."""
        reviewer = getattr(anki_compat.main_window(), "reviewer", None)
        return reviewer is not None and (
            context is reviewer or anki_compat.is_reviewer_bottom_bar(context)
        )
