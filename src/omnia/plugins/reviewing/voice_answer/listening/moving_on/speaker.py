"""What the back of a card says aloud while it moves on by voice (:class:`BackSpeaker`).

The back's own clips, never the card's: the verdict said between tries of saying it again
("Correct", "Not quite"), and with **Speak aloud with the items** (TODO 58) the prompt asking for
an item and a right item's own sound (:class:`~omnia.plugins.reviewing.voice_answer.listening.
items_aloud.AloudClips`). While an item is said, Auto Flip is held on the card, so it moves on
after the item, not over it. Which clip plays when is the listener's
(:class:`~.listener.BackListener`); this only makes and plays them, and knows whether one of
them is playing.

It names each clip to the audio gate just before playing it (``own_clip``), so what Omnia says is
never taken for the card's own audio.

While one of them plays, the template's own HTML5 audio waits (the page's media watcher holds
it), so a clip the template starts a moment later never talks over it.

No ``aqt`` import: the reviewer is reached through the bridge.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.reviewer.media_watch import MediaWatch
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    VerdictClips,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side import (
    DoneSetup,
    Outcome,
)
from omnia.plugins.reviewing.voice_answer.listening.items_aloud import AloudClips, Step
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import PROMPT
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")

#: Who holds the template's plays while a clip of the back's own is said, and for at most how
#: long (a clip whose end is never reported must not leave the card silent).
PAGE_HOLDER = "voice_answer.back"
PAGE_HOLD_S = 15.0


class BackSpeaker:
    """Makes and plays the back's own clips, and holds Auto Flip while an item is said.

    Args:
        bridge: The reviewer operations (it plays, stops and holds through them).
        clips: The verdict clips said between tries (None: none are said).
        aloud: The prompt asking for an item and the items' own sounds (None: nothing is
            said of the items).
        own_clip: Told each file about to play (the audio gate's).
    """

    def __init__(
        self,
        bridge: ReviewerBridge,
        clips: Optional[VerdictClips] = None,
        aloud: Optional[AloudClips] = None,
        own_clip: Callable[[str], None] = lambda _path: None,
    ) -> None:
        self._bridge = bridge
        self._own_clip = own_clip
        self._clips = clips
        self._aloud = aloud
        # One of its own clips is playing (a press stops it before listening).
        self._speaking = False
        # The template's plays wait for that clip.
        self._page_held = False
        # The card Auto Flip is held on while an item is said (None: none).
        self._held: Optional[int] = None

    @property
    def speaking(self) -> bool:
        """Whether one of the back's own clips is playing."""
        return self._speaking

    def warm(self, asking: str, done: DoneSetup) -> None:
        """Have the prompt ``asking`` made while the back's audio plays, so it is ready when
        asked for (``""``: nothing is asked)."""
        if self._aloud is not None and asking:
            self._aloud.prompt(asking, lambda _clip: None, done.aloud.sound)

    def make(
        self, step: Step, done: DoneSetup, ready: Callable[[Optional[Path]], None]
    ) -> None:
        """Make ``step``'s clip (the prompt, or an item's sound, in ``done``'s language) and
        hand it to ``ready`` (None: there is none)."""
        if self._aloud is None:
            ready(None)
        elif step.kind == PROMPT:
            self._aloud.prompt(step.text, ready, done.aloud.sound)
        else:
            language = step.language or done.item_language
            aloud = done.aloud
            self._aloud.item(
                step.text, language, aloud.makes_sounds, ready, aloud.sound
            )

    @staticmethod
    def result(outcome: Outcome, done: DoneSetup) -> str:
        """The verdict "Say the result and the item" says of a take on the items: "Correct"
        for an item, "Incorrect" for another word (``""``: none, or the answer given).
        """
        if not done.aloud.says_result or outcome.revealed:
            return ""
        if outcome.move_on and outcome.item:
            return CORRECT
        return INCORRECT if outcome.missed else ""

    def say(self, verdict: str, *, tone: bool = False) -> bool:
        """Say ``verdict``'s clip, or sound its ``tone`` (whether one is playing now; ``""``:
        none)."""
        if self._clips is None or not verdict:
            return False
        try:
            clip = self._clips.tone(verdict) if tone else self._clips.pick(verdict)
        except KeyError as exc:
            logger.warning("voice_answer: could not say %s: %s", verdict, exc)
            return False
        return self.play(str(clip))

    def play(self, path: str) -> bool:
        """Play one of the back's own clips (whether it is playing now)."""
        # Before the clip starts: the player may say so at once.
        self._speaking = self._page_held = True
        self._bridge.eval(MediaWatch.hold_script(PAGE_HOLD_S, PAGE_HOLDER))
        self._own_clip(path)
        try:
            self._bridge.play_file(path)
        # Boundary: a clip that cannot be played is no reason to stop moving on.
        except OSError as exc:
            logger.warning("voice_answer: could not play %s: %s", path, exc)
            self.quiet()
            return False
        return True

    def stop(self) -> None:
        """Stop the back's own clip, if one plays."""
        if self._speaking:
            self._speaking = False
            self._bridge.stop_audio()
        self.free_page()

    def leave(self) -> None:
        """Stop the back's own clip as its card goes: what the page held is never played."""
        if self._page_held:
            self._page_held = False
            self._bridge.eval(MediaWatch.cancel_script())
        self.stop()

    def free_page(self) -> None:
        """The template's plays held for the back's own clip go."""
        if self._page_held:
            self._page_held = False
            self._bridge.eval(MediaWatch.release_script(PAGE_HOLDER))

    def quiet(self) -> None:
        """No clip of its own plays any more (the side's audio ended, or the back reset)."""
        self._speaking = False
        self.free_page()

    def hold(self, card: Any) -> None:
        """Keep Auto Flip from moving on while an item is said: the card goes after it."""
        self._held = int(card.id)
        self._bridge.hold_auto_flip_answer(self._held)

    def release(self) -> None:
        """Let Auto Flip time the card again: the item was not said to the end."""
        if self._held is not None:
            self._bridge.release_auto_flip_answer(self._held)
            self._held = None

    def let_go(self) -> None:
        """Forget the hold without releasing it: answering the card (or its having gone)
        ends Auto Flip's hold by itself."""
        self._held = None
