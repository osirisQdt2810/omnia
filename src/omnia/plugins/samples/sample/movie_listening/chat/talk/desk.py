"""The page's ops of a chat (:class:`ChatDesk`): ``omnia:scene_chat:open`` and ``:close``.

The Assistant's panel is reached by the name it publishes, so a chat is refused with a reason, never
an error, where that panel is not there.
"""

from __future__ import annotations

from typing import Any

from omnia.core.components import services
from omnia.core.intelligence.assistant.answering.talk import CardTalk
from omnia.plugins.samples.sample.movie_listening.chat.config import SceneChatNoteType
from omnia.plugins.samples.sample.movie_listening.chat.talk.aloud import ReplyVoice
from omnia.plugins.samples.sample.movie_listening.chat.talk.subject import ChatSubject
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink

#: ``(CardTalk) -> bool`` opens the panel on a talk about the card on screen; ``(None)`` closes it.
PANEL = "assistant_panel.talk"
#: On the card, whose text is English.
NO_PANEL = "The Assistant's panel is not there. Restart Anki, then try again."


class ChatDesk:
    """Opens the talk about the scene on screen, and closes it.

    Args:
        link: The messages with the page.
        voice: Reads answers aloud.
    """

    def __init__(self, link: SceneLink, voice: ReplyVoice) -> None:
        self._link = link
        self._voice = voice

    def open(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """``open {card_id}``: ``{"ok": True}``, or ``{"error"}`` for the page to show."""
        card = self._link.card(data, context)
        entry = self._link.entry(card) if card is not None else None
        if card is None or not isinstance(entry, SceneChatNoteType):
            return {"ok": False}
        panel = services.lookup(PANEL)
        if not callable(panel) or panel(self.talk(card, entry)) is not True:
            return {"ok": False, "error": NO_PANEL}
        self._link.tell("chat", on=True)
        return {"ok": True}

    def close(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """``close {card_id}``: the learner went to another mode."""
        if self._link.card(data, context) is not None:
            self.shut()
        return {"ok": True}

    def shut(self) -> None:
        """Close the panel, if it is on a talk."""
        self._voice.stop()
        panel = services.lookup(PANEL)
        if callable(panel):
            panel(None)

    def talk(self, card: Any, entry: SceneChatNoteType) -> CardTalk:
        """The talk about ``card``'s scene."""
        note = card.note()

        def heard(reply: str) -> None:
            if entry.aloud:
                self._voice.say(CardTalk.answer_of(reply), entry.sound_choice)

        def ended() -> None:
            self._voice.stop()
            self._link.tell("chat", on=False)

        return ChatSubject(int(note.id), dict(note.items())).talk(
            entry,
            play=lambda: self._link.tell("chat", act="line", on=True),
            heard=heard,
            ended=ended,
        )
