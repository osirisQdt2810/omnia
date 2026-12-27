"""The conversation behind the panel: one card's, from its first question until the card changes
(:class:`CardConversation`).

The Assistant's own session does the asking (its worker, its service, the learner's choices), with
a store that keeps nothing: these conversations are about a card, and would push the learner's own
out of the newest 50. What is added here:

* **a quick ask, or typed words**, become a question about the card as it stands now
  (:class:`~omnia.core.intelligence.assistant.collection.CardQuestion`), answered in the interface
  language unless the question asks for another;
* **the first question about a card** (one no earlier answer is read with), and any quick ask, is
  looked up among the answers kept on this computer before a model is asked, unless the quick ask
  is one not to remember. What is kept is a first question's answer, when it says only what
  the model knows of the card and the language: an answer about the learner's reviews or their
  settings is out of date by the next one;
* **the reading hold**: from the panel opening until it closes, nothing else moves the card
  (``ctx.reading``);
* **a talk** a feature opens about the card (:meth:`CardConversation.open_talk`): the partner's
  opening is on the panel at once, what is typed or spoken is said in the talk, and nothing of it
  is kept or saved. The card's questions and its talk are two conversations, side by side for as
  long as the card is;
* **the card**: turning it over, or drawing it again, changes nothing; another card, or leaving
  the review, stops an answer on its way, closes the panel and forgets the conversation. Closed
  and opened again on the same card, the conversation is still there.

Main thread only. Never logs a question, an answer or a field.

No ``aqt``/``anki`` import: what it needs of Anki is handed in.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional, Protocol

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.assistant import AssistantReply, ReplyKind
from omnia.core.intelligence.assistant.answering.quick_asks import (
    QuickAsk,
    QuickAskBook,
)
from omnia.core.intelligence.assistant.answering.talk import CardTalk
from omnia.core.intelligence.assistant.collection import CardOnScreen, CardQuestion
from omnia.core.language import i18n
from omnia.core.language.i18n import t, tr
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.plugins.intelligence.assistant_panel.asking.remembered import (
    RememberedAnswers,
)

logger = get_logger("assistant_panel")

#: Whose hold on the card it is.
OWNER = "assistant_panel"
#: The most of what is typed, and of what is selected, a question takes (characters).
TYPED_CHARS = 1000
SELECTED_CHARS = 500


class PanelSurface(Protocol):
    """Where the conversation is drawn (:class:`~..page.view.PanelView`)."""

    def open(self, payload: dict[str, Any]) -> None:
        """Draw the panel, open."""

    def call(self, method: str, payload: Optional[dict[str, Any]] = None) -> None:
        """Push something to the open panel."""

    def remove(self) -> None:
        """Take it off the page."""


class CardConversation:
    """Asks about the card on screen, and keeps the panel in step with it (module docstring).

    Args:
        session: Builds the Assistant's session, once, at the first open.
        mic: Builds the panel's microphone over that session and a push to the page.
        card: The card on screen, or None.
        read: A card as a question sends it.
        book: The quick asks.
        remembered: Answers kept on this computer.
        reading: Holds the card while the panel is open.
        surface: Where it is drawn.
        draw: A reply as the page draws it.
        hold_keys: Keeps Anki's typing keys from the card (True), or gives them back.
        tell: A short notice, for a key pressed with no panel open.
        language: The language answers are written in, read at each question.
    """

    def __init__(
        self,
        *,
        session: Callable[[], Any],
        mic: Callable[[Any, Callable[[str, dict[str, Any]], None]], Any],
        card: Callable[[], Any],
        read: Callable[[Any], Optional[CardOnScreen]],
        book: QuickAskBook,
        remembered: RememberedAnswers,
        reading: ReadingPause,
        surface: PanelSurface,
        draw: Callable[[AssistantReply], dict[str, Any]],
        hold_keys: Callable[[bool], None] = lambda _held: None,
        tell: Callable[[str], None] = lambda _text: None,
        language: Callable[[], str] = i18n.language,
    ) -> None:
        self._build_session = session
        self._build_mic = mic
        self._card = card
        self._read = read
        self._book = book
        self._remembered = remembered
        self._reading = reading
        self._surface = surface
        self._draw = draw
        self._hold_keys = hold_keys
        self._tell = tell
        self._language = language
        self._session: Any = None
        self._mic: Any = None
        self._is_open = False
        # The card the conversation is about (None: none yet).
        self._card_id: Optional[int] = None
        # Its note: the one an answer may be saved into.
        self._note_id = 0
        # What the answer on its way is kept under ("": it is not kept).
        self._key = ""
        # The note the answer on its way is about.
        self._asked_note = 0
        # The talk a feature opened about the card, and whether the panel is on it now.
        self._talk: Optional[CardTalk] = None
        self._talking = False
        # The other of the card's two conversations.
        self._aside: Any = None

    @property
    def is_open(self) -> bool:
        """Whether the panel is on screen."""
        return self._is_open

    # --- the panel ----------------------------------------------------------------------
    def toggle(self) -> None:
        """The 💬 or the shortcut."""
        if self._is_open:
            self.close()
        else:
            self.open()

    def open(self, run: str = "") -> None:
        """Open the panel on the card on screen; ``run`` asks that quick ask at once."""
        card = self._read(self._card())
        if card is None:
            return
        ask = self._book.find(run) if run else None
        if ask is not None and not ask.applies_to(card):
            self._tell(
                t(
                    "“{name}” is not for this card.",
                    "“{name}” không dành cho thẻ này.",
                    name=tr(ask.name),
                )
            )
            return
        if self._is_open and not self._talking:
            if ask is not None:
                self._surface.call("run", {"id": ask.id})
            return
        self._show(
            card,
            None,
            {
                "asks": self._asks(card),
                "fields": list(card.fields),
                "run": ask.id if ask is not None else "",
            },
        )

    def open_talk(self, talk: CardTalk) -> bool:
        """Open the panel on ``talk``, about the card on screen; one that is open goes on.

        Returns:
            Whether it is on screen: not when another card is.
        """
        card = self._read(self._card())
        if card is None or card.note_id != talk.note_id:
            return False
        if self._is_open and self._talking and talk.same(self._talk):
            return True
        self._show(
            card,
            talk,
            {
                "asks": [
                    {
                        "id": str(n),
                        "name": tr(ask.name),
                        "text": "",
                        "selection": False,
                        "problem": "",
                        "act": ask.act is not None,
                    }
                    for n, ask in enumerate(talk.asks)
                ],
                "fields": [],
                "run": "",
                "talk": {"opening": talk.opening, "better": talk.BETTER},
                "labels": {
                    "title": tr(talk.title),
                    "placeholder": tr(talk.placeholder),
                    "empty": tr(talk.remark),
                },
            },
        )
        return True

    def close_talk(self) -> None:
        """Close the panel when it is on a talk."""
        if self._talking:
            self.close()

    def _show(
        self, card: CardOnScreen, talk: Optional[CardTalk], payload: dict[str, Any]
    ) -> None:
        """Draw the panel on the card's questions, or on ``talk``."""
        self.close()
        if self._session is None:
            self._session = self._build_session()
            self._session.attach(self._on_event)
            self._session.warm()
            self._mic = self._build_mic(self._session, self._surface.call)
        if card.card_id != self._card_id:
            self._session.new_conversation()
            self._card_id, self._note_id = card.card_id, card.note_id
        if (talk is not None) != self._talking:
            self._talking = talk is not None
            self._aside = self._session.swap(self._aside)
        if talk is not None:
            if not talk.same(self._talk):
                self._session.new_conversation()
            self._talk = talk
        self._is_open = True
        self._reading.hold(OWNER, card.card_id)
        thread = self._session.state()["thread"]
        self._surface.open({**payload, "thread": thread})

    def close(self) -> None:
        """Close the panel: an answer on its way is stopped, the card moves again."""
        if not self._is_open:
            return
        self._is_open = False
        if self._session.busy:
            self._session.stop()
        self._mic.cancel()
        self._hold_keys(False)
        self._surface.call("close")
        if self._talking and self._talk is not None:
            self._talk.ended()
        # Last: what moves the card by itself starts again on a page the panel has left.
        self._reading.release(OWNER)

    def on_card(self, card: Any) -> None:
        """A side of ``card`` was shown: another card ends the conversation, the same one does not."""
        if self._card_id is not None and getattr(card, "id", None) != self._card_id:
            self._forget()

    def end(self) -> None:
        """The review is over, or the panel's feature stops."""
        self._forget()
        self._surface.remove()

    def shut(self) -> None:
        """The profile closes: nothing more is asked or pushed."""
        self.end()
        if self._session is not None:
            self._session.close()
        self._session = self._mic = None

    def refresh(self) -> None:
        """The quick asks may have been edited: draw the open panel's chips again."""
        asking = self._is_open and not self._talking
        card = self._read(self._card()) if asking else None
        if card is not None:
            self._surface.call("asks", {"asks": self._asks(card)})

    def _forget(self) -> None:
        self.close()
        self._card_id, self._note_id = None, 0
        self._talk = self._aside = None

    def _asks(self, card: CardOnScreen) -> list[dict[str, Any]]:
        """The chips of ``card``: every quick ask offered on it, and why one cannot be asked."""
        return [
            {
                "id": ask.id,
                "name": tr(ask.name),
                "text": ask.text,
                "selection": ask.needs_selection,
                # With a selection: the page says when one is missing, as it changes.
                "problem": tr(ask.problem(card, "x")),
            }
            for ask in self._book.all()
            if ask.applies_to(card)
        ]

    # --- asking -------------------------------------------------------------------------
    def ask(self, ask_id: str, selection: str, again: bool = False) -> dict[str, Any]:
        """Ask a quick ask about the card on screen.

        Returns:
            ``{"request": id, "note"?}`` while the answer comes, ``{"reply", "turn",
            "remembered", "question", "again"}`` for one kept from before, or ``{"error"}``.
        """
        if self._talking:
            return self._press_talk(ask_id)
        card = self._read(self._card()) if self._is_open else None
        ask = self._book.find(ask_id)
        if card is None or ask is None or not ask.applies_to(card):
            return {
                "error": t(
                    "That quick ask is not on this card.",
                    "Câu hỏi nhanh đó không có ở thẻ này.",
                )
            }
        picked = _clean(selection, SELECTED_CHARS)
        problem = ask.problem(card, picked)
        if problem:
            return {"error": tr(problem)}
        question = self._question(ask, card, picked)
        found = self._ask(tr(ask.name), question, again, kept=ask.remember, quick=True)
        repeat = {"id": ask.id, "selection": picked, "again": True}
        return {**found, "again": {"op": "ask", "data": repeat}}

    def send(self, text: str, selection: str, again: bool = False) -> dict[str, Any]:
        """Ask typed words, about the card and what is selected on it (as :meth:`ask`)."""
        card = self._read(self._card()) if self._is_open else None
        words = str(text or "").strip()[:TYPED_CHARS]
        if self._talking and words:
            return self._say(words)
        if card is None or not words:
            return {"error": t("Type a question first.", "Hãy nhập câu hỏi trước.")}
        picked = _clean(selection, SELECTED_CHARS)
        found = self._ask(words, CardQuestion(card, words, words, picked), again)
        repeat = {"text": words, "selection": picked, "again": True}
        return {**found, "again": {"op": "send", "data": repeat}}

    def _say(self, shown: str, sent: str = "") -> dict[str, Any]:
        """Say something in the talk."""
        if self._session.busy or not self._is_open:
            return {"error": _wait()}
        return dict(self._session.ask(shown, talk=self._talk, sent=sent))

    def _press_talk(self, place: str) -> dict[str, Any]:
        """Press one of the talk's buttons: something is said, or the feature acts."""
        asks = self._talk.asks if self._talk is not None and self._is_open else ()
        ask = asks[int(place)] if place.isdigit() and int(place) < len(asks) else None
        if ask is None:
            return {"error": _wait()}
        if ask.act is not None:
            ask.act()
            return {"done": True}
        return self._say(tr(ask.name), ask.text)

    def stop(self) -> None:
        """The learner pressed Stop."""
        if self._is_open and self._session.busy:
            self._session.stop()

    def press_mic(self) -> dict[str, Any]:
        """One spoken question into the box, or the end of it."""
        return self._mic.press() if self._is_open else {}

    def focus(self, inside: bool) -> None:
        """The keyboard went into the panel, or back to the card."""
        self._hold_keys(inside and self._is_open)

    def reply(self, turn: Any) -> Optional[AssistantReply]:
        """The conversation's answer number ``turn``; None when there is none, or the panel is
        closed."""
        replies = self._session.replies if self._is_open else ()
        whole = isinstance(turn, int) and not isinstance(turn, bool)
        return replies[turn] if whole and 0 <= turn < len(replies) else None

    def note_to_save(self) -> int:
        """The note an answer may be saved into: the conversation's, while its card is still the
        one on screen (0: none, a late press must not write into another card's note).
        """
        card = self._read(self._card()) if self._is_open else None
        same = card is not None and card.note_id == self._note_id
        return self._note_id if same else 0

    def cites(self, path: str, section: int) -> bool:
        """Whether one of the conversation's answers cites that section of that guide."""
        replies = self._session.replies if self._session is not None else ()
        return any(
            c.ref.kind == "guide" and (c.ref.path, c.ref.section) == (path, section)
            for reply in replies
            for c in reply.citations
        )

    @staticmethod
    def _question(ask: QuickAsk, card: CardOnScreen, selection: str) -> CardQuestion:
        # A question that names the selection already holds it.
        beside = "" if ask.needs_selection else selection
        return CardQuestion(card, ask.text, ask.expand(card, selection), beside)

    def _ask(
        self,
        shown: str,
        question: CardQuestion,
        again: bool,
        *,
        kept: bool = True,
        quick: bool = False,
    ) -> dict[str, Any]:
        """Show the answer kept from before, or ask.

        Args:
            shown: The question as the thread shows it.
            question: What is asked.
            again: Ask the model whatever is kept, and keep the new answer instead. The only
                question of the conversation starts it anew; a later one is asked after it.
            kept: Whether its answer may be kept, and shown again.
            quick: It is a quick ask, which means the same wherever it is pressed: it is
                looked up in the middle of a conversation too. Typed words there are a
                follow-up.
        """
        if self._session.busy:
            return {"error": _wait()}
        if again and len(self._session.replies) <= 1:
            self._session.new_conversation()
        first = not self._session.has_context
        key = RememberedAnswers.key(question, self._language()) if kept else ""
        if again and key:
            self._remembered.forget(key)
        found = self._remembered.get(key) if key and (first or quick) else None
        if found is not None:
            self._session.recall(shown, found, sent=question.prompt())
            return {
                "reply": self._draw(found),
                "turn": len(self._session.replies) - 1,
                "remembered": True,
                "question": shown,
            }
        started = self._session.ask(shown, card=question)
        if "error" in started:
            return dict(started)
        # An answer read with an earlier one is about that too: never kept for later.
        self._key = key if first else ""
        self._asked_note = question.card.note_id
        if question.card.shortened:
            started["note"] = t(
                "This note is long: only its first part is sent.",
                "Note này dài: chỉ phần đầu được gửi.",
            )
        return dict(started)

    @staticmethod
    def _keeps(reply: AssistantReply, note_id: int) -> bool:
        """Whether ``reply`` is as true days later: the model's own knowledge, made from the
        card's note alone. One a tool looked something up for may state a card's schedule.
        """
        return (
            reply.kind is ReplyKind.ANSWER
            and reply.own_knowledge
            and not reply.steps
            and all(
                c.ref.kind == "note" and c.ref.path == str(note_id)
                for c in reply.citations
            )
        )

    def _on_event(self, method: str, payload: dict[str, Any]) -> None:
        """An event of the session: the answer as it comes, and kept once it is whole."""
        if method == "final":
            replies = self._session.replies
            key, self._key = self._key, ""
            if key and replies and self._keeps(replies[-1], self._asked_note):
                self._remembered.put(key, replies[-1])
            payload = {**payload, "turn": len(replies) - 1}
            talk = self._talk if self._talking and self._is_open else None
            if talk is not None and replies and replies[-1].kind is ReplyKind.ANSWER:
                talk.heard(replies[-1].markdown)
        if self._is_open:
            self._surface.call(method, payload)


def _wait() -> str:
    return t(
        "Wait for the answer, or press Stop.", "Hãy chờ câu trả lời, hoặc bấm Dừng."
    )


def _clean(text: object, most: int) -> str:
    """What the page sent as selected: one line, cut."""
    return " ".join(str(text or "").split())[:most]
