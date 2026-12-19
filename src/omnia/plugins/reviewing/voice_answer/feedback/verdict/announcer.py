"""The spoken verdict, put in front of the answer side's sounds (:class:`VerdictAnnouncer`).

Fed Anki's ``reviewer_will_play_answer_sounds(card, sounds)``: Anki plays ``sounds`` right after
the hook, and passes the list even when the deck does not play audio by itself (then empty), so
the verdict clip and its pause are inserted at its front. No card template is touched, and every
note type gets it. The hook runs before Voice Answer's own audio gate reads the same list, so a
hands-free "done" waits for the verdict as for any other clip.

Pure: no ``aqt``/``anki`` import (the plugin hands in how a file becomes a sound tag).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.plugins.reviewing.voice_answer.cards.spoken_verdict import (
    SpokenVerdictSetup,
)
from omnia.plugins.reviewing.voice_answer.feedback.verdict.clips import VerdictClips
from omnia.plugins.reviewing.voice_answer.feedback.verdict.judge import (
    CORRECT,
    VerdictJudge,
)

logger = get_logger("voice_answer")


class VerdictAnnouncer:
    """Says a card's verdict before its answer audio, as its settings ask.

    Args:
        result_for: The card's spoken-answer result (None: not answered by voice).
        setup_for: What the card reads of the spoken verdict's settings.
        clips: The verdict clips and the pause.
        tag: Turns a file path into what Anki's player queues (``SoundOrVideoTag``).
    """

    def __init__(
        self,
        result_for: Callable[[Any], Any],
        setup_for: Callable[[Any], SpokenVerdictSetup],
        clips: VerdictClips,
        tag: Callable[[str], Any],
    ) -> None:
        self._result_for = result_for
        self._setup_for = setup_for
        self._clips = clips
        self._tag = tag
        self._judge = VerdictJudge()

    @classmethod
    def bundled(
        cls,
        result_for: Callable[[Any], Any],
        settings_for: Callable[[Any], Any],
        user_files: Path,
        tag: Callable[[str], Any],
    ) -> VerdictAnnouncer:
        """With the clips that ship in ``gui/reviewing/voice_answer/web/verdict``, the pauses
        written under ``user_files``, and each card's settings read by ``settings_for``.
        """
        import omnia.gui.reviewing.voice_answer as gui

        clips = VerdictClips(
            Path(gui.__file__).parent / "web" / "verdict", user_files / "voice_answer"
        )
        return cls(
            result_for,
            lambda card: SpokenVerdictSetup.of(settings_for(card)),
            clips,
            tag,
        )

    def answer_sounds(self, card: Any, sounds: Any) -> None:
        """Anki is about to play ``sounds`` on ``card``'s answer side: put the verdict first."""
        verdict = self.verdict(card)
        if verdict is None or not isinstance(sounds, list):
            return
        setup = self._setup_for(card)
        try:
            clip = self._clips.pick(verdict)
            pause = self._clips.silence(setup.pause_s)
        # Boundary: a verdict that cannot be said is no reason to stop the card's audio.
        except OSError as exc:
            logger.warning("voice_answer: could not say the verdict: %s", exc)
            return
        sounds[:0] = [self._tag(str(clip)), self._tag(str(pause))]

    def verdict(self, card: Any) -> Optional[str]:
        """What is said on ``card``'s answer side (None: nothing)."""
        if card is None or not self._setup_for(card).say:
            return None
        verdict = self._judge.judge(self._result_for(card))
        if verdict == CORRECT and not self._setup_for(card).when_correct:
            return None
        return verdict
