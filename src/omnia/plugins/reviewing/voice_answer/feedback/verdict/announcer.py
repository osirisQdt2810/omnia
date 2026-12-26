"""The spoken verdict, put in front of the answer side's sounds (:class:`VerdictAnnouncer`).

Fed Anki's ``reviewer_will_play_answer_sounds(card, sounds)``: Anki plays ``sounds`` right after
the hook, and passes the list even when the deck does not play audio by itself (then empty), so
the verdict clip and its pause are inserted at its front. No card template is touched, and every
note type gets it. The hook runs before Voice Answer's own audio gate reads the same list, so a
hands-free "done" waits for the verdict as for any other clip.

``sounds`` IS the card's own cached ``answer_av_tags()`` list (``Card.render_output()`` returns
the same ``TemplateRenderOutput`` every time), so prepending in place leaves the card itself
carrying the verdict clip after ``av_player`` has copied it off to play — ``restore``
undoes that once Anki has queued it (TODO 45), keeping the card's own tags, and the indices a
``play:a:N`` click uses, exactly what they were. While the queued sequence (the verdict, its
pause, then the card's own tags) is still ahead of a click, ``on_js_message`` swallows a
``play:q:N``/``play:a:N`` on a tag that's part of it: a note type's own auto-click on its replay
button, a beat after the answer renders, would otherwise clear ``av_player``'s queue and cut the
verdict/pause short (TODO 44). ``clip_ended``/``reset`` keep that queue tracked and bounded to one
card's answer side.

A template that plays its OWN audio through JS (``#dynPlayer.play()`` a beat after the side is
drawn) never goes through ``av_player``, so it would talk over the verdict. While the verdict
and its pause are queued, :meth:`answer_js` holds the page's ``play()`` calls (the shared media
watcher's hold, :class:`~omnia.core.reviewer.media_watch.MediaWatch`); once both have ended,
``clip_ended`` releases them in order. When the next question is about to show, or the reviewer
closes, ``reset`` drops them unplayed: before the new side is drawn, so whatever that side's
template asks for (a detached ``new Audio()`` too) comes after it and is never dropped with them;
the hold also lets go by itself after the verdict, the pause and :data:`HOLD_SPARE_S`.

Right after a take on a Bluetooth headset that is switching back (the Bluetooth headset setting's
Wait for the switch), the silence that holds Anki's next clips
(:class:`~omnia.core.intelligence.speech.audio.headset.AudioSettle`) goes in front of the verdict,
put there by the announcer itself: its sequence is then exactly what ``av_player`` plays, and the
player's own wrap sees it held already.

Pure: no ``aqt``/``anki`` import (the plugin hands in how a file becomes a sound tag).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.audio.headset import AudioSettle
from omnia.core.reviewer.media_watch import MediaWatch
from omnia.plugins.reviewing.voice_answer.cards.spoken_verdict import (
    SpokenVerdictSetup,
)
from omnia.plugins.reviewing.voice_answer.feedback.verdict.clips import VerdictClips
from omnia.plugins.reviewing.voice_answer.feedback.verdict.judge import (
    CORRECT,
    VerdictJudge,
)

logger = get_logger("voice_answer")

#: The longest a bundled verdict clip lasts, in seconds (the longest is about 1.4 s).
CLIP_MAX_S = 2.0
#: How long the template's own audio may wait past the verdict and its pause, at most.
HOLD_SPARE_S = 2.0


class VerdictAnnouncer:
    """Says a card's verdict before its answer audio, as its settings ask.

    Args:
        result_for: The card's spoken-answer result (None: not answered by voice).
        setup_for: What the card reads of the spoken verdict's settings.
        clips: The verdict clips and the pause.
        tag: Turns a file path into what Anki's player queues (``SoundOrVideoTag``).
        requeue: Replaces what ``av_player`` plays after the current clip (None: leave it).
        run_js: Runs a script in the reviewer webview (None: the template's own audio is
            never held).
        settle: Holds the audio while a Bluetooth headset switches back after a take (None:
            nothing is held).
        on_said: Called once the verdict and its pause have ended, just before the card's own
            audio plays.
    """

    def __init__(
        self,
        result_for: Callable[[Any], Any],
        setup_for: Callable[[Any], SpokenVerdictSetup],
        clips: VerdictClips,
        tag: Callable[[str], Any],
        requeue: Optional[Callable[[list[Any]], None]] = None,
        run_js: Optional[Callable[[str], None]] = None,
        settle: Optional[AudioSettle] = None,
        on_said: Callable[[], None] = lambda: None,
    ) -> None:
        self._result_for = result_for
        self._run_js = run_js
        self._settle = settle
        self._on_said = on_said
        # The template's own plays are held until what is said first (the settle's silence,
        # the verdict and its pause) has ended: how many clips are still to end, and the
        # hold's own limit, in seconds. ``_prepended`` is how many went in front of the card's.
        self._said_first = 0
        self._prepended = 0
        self._hold_s = 0.0
        self._requeue = requeue
        self._setup_for = setup_for
        self._clips = clips
        self._tag = tag
        self._judge = VerdictJudge()
        # The answer whose verdict was last said for a step.
        self._announced: Any = None
        # The card's own list, still carrying the prepend until `restore` undoes it.
        self._pending: Optional[list[Any]] = None
        # The card the current queued sequence belongs to (for `on_js_message`'s lookup).
        self._card: Any = None
        # The verdict clip, the pause, then the card's own tags, in queue order; drained by
        # `clip_ended` as `av_player` plays through it (TODO 44).
        self._queued: list[Any] = []

    @classmethod
    def for_settings(
        cls,
        result_for: Callable[[Any], Any],
        settings_for: Callable[[Any], Any],
        clips: VerdictClips,
        tag: Callable[[str], Any],
        requeue: Optional[Callable[[list[Any]], None]] = None,
        run_js: Optional[Callable[[str], None]] = None,
        settle: Optional[AudioSettle] = None,
        on_said: Callable[[], None] = lambda: None,
    ) -> VerdictAnnouncer:
        """Saying ``clips``, with each card's settings read by ``settings_for``."""
        return cls(
            result_for,
            lambda card: SpokenVerdictSetup.of(settings_for(card)),
            clips,
            tag,
            requeue,
            run_js,
            settle,
            on_said,
        )

    @property
    def saying(self) -> bool:
        """The verdict or its pause is still to end: the card's own audio has not begun."""
        return bool(self._said_first)

    def hooks(self) -> list[tuple[str, Callable[..., Any]]]:
        """``(hook_name, callback)`` pairs the plugin subscribes/unsubscribes as one unit."""
        return [
            ("reviewer_will_play_answer_sounds", self.answer_sounds),
            ("reviewer_did_show_answer", self.restore),
            # Before the next question is drawn: only the side before's held plays are dropped.
            ("reviewer_will_play_question_sounds", self.reset),
            ("reviewer_will_end", self.reset),
            ("av_player_did_end_playing", self.clip_ended),
            ("webview_did_receive_js_message", self.on_js_message),
        ]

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
        # A headset still switching back: its silence first, so the verdict is heard whole.
        settling = self._settle.remaining() if self._settle is not None else 0.0
        lead = self._settle.lead_in() if self._settle is not None else []
        front = [*lead, self._tag(str(clip)), self._tag(str(pause))]
        sounds[:0] = front
        self._pending = sounds
        self._card = card
        self._queued = list(sounds)
        self._said_first = self._prepended = len(front)
        self._hold_s = settling + CLIP_MAX_S + setup.pause_s + HOLD_SPARE_S

    def announce(self, card: Any, play: Callable[[list[Any]], None]) -> None:
        """Say ``card``'s verdict now, with ``play``, where Anki shows no answer side: a step of
        the card was answered. Nothing when there is none to say, or it was said already (the
        step is shown again)."""
        result = self._result_for(card)
        if result is not None and result is self._announced:
            return
        self._announced = result
        sounds: list[Any] = []
        self.answer_sounds(card, sounds)
        said = list(sounds)
        self.restore()
        if not said:
            return
        if self._run_js is not None:
            self._run_js(self.answer_js(card))
        play(said)

    def answer_js(self, card: Any) -> str:
        """The answer side's script: hold the template's own plays while ``card``'s verdict
        and its pause are said (``""``: nothing is said first, or nothing can be held).
        """
        if self._run_js is None or not self._said_first or card is not self._card:
            return ""
        return MediaWatch.hold_script(self._hold_s)

    def verdict(self, card: Any) -> Optional[str]:
        """What is said on ``card``'s answer side (None: nothing)."""
        if card is None or not self._setup_for(card).say:
            return None
        verdict = self._judge.judge(self._result_for(card))
        if verdict == CORRECT and not self._setup_for(card).when_correct:
            return None
        return verdict

    def restore(self, *_args: Any) -> None:
        """Undo the prepend once Anki has queued it to play (``reviewer_did_show_answer``).

        ``av_player`` copies ``sounds`` before this fires, so the card's cached
        ``answer_av_tags()`` is free to go back to exactly what it was (TODO 45): a later
        ``play:a:N`` click (the learner's, or a template's own) must index the card's own
        tags, never the verdict this plugin put in front of them.
        """
        if self._pending is not None:
            del self._pending[: self._prepended]
            self._pending = None

    def reset(self, *_args: Any) -> None:
        """A new side is about to show: nothing from a previous sequence is still ahead of a
        click, and what the template asked for on the side before is dropped, never played
        here.
        """
        self._queued = []
        self._card = None
        if self._said_first:
            self._said_first = 0
            if self._run_js is not None:
                self._run_js(MediaWatch.cancel_script())

    def clip_ended(self, *_args: Any) -> None:
        """One clip of the queued sequence finished (``av_player`` plays ``_queued`` in order);
        once what is said first has (the verdict and its pause), the template's own audio may
        play."""
        if self._queued:
            self._queued.pop(0)
        if self._said_first:
            self._said_first -= 1
            if not self._said_first:
                self._release()
                self._on_said()

    def _release(self) -> None:
        """Let the template's held plays go, in the order it asked for them."""
        if self._run_js is not None:
            self._run_js(MediaWatch.release_script())

    def on_js_message(self, pass_through: Any, message: Any, _context: Any) -> Any:
        """Swallow a ``play:q:N``/``play:a:N`` click on a tag the sequence hasn't reached yet.

        A note type that auto-clicks its own replay button a beat after the answer renders
        would otherwise call ``av_player`` with just that one tag, clearing the
        queue and cutting the verdict/pause short (TODO 44). Once the sequence has actually
        finished playing (``_queued`` drained by ``clip_ended``), the same click is Anki's to
        handle again — a learner's own later replay is never swallowed.
        """
        tag = self._clicked_tag(message)
        if tag is not None and tag in self._queued:
            self._keep_only(tag)
            return (True, None)
        return pass_through

    def _keep_only(self, clicked: Any) -> None:
        """Do what the click meant, after the verdict: of the card's own audio, play ``clicked``
        alone. A note type that auto-clicks its first replay button plays only that clip (its
        click clears Anki's queue), so the rest of the card's audio (an example sentence) must
        not start playing just because the verdict went first.
        """
        own = self._own_tags()
        playing, ahead = self._queued[:1], self._queued[1:]
        kept = [t for t in ahead if not any(t is o for o in own)]
        if not any(t is clicked for t in playing):
            kept.append(clicked)
        self._queued = playing + kept
        if self._requeue is not None:
            self._requeue(kept)

    def _own_tags(self) -> list[Any]:
        """The card's own answer-side tags (question tags too, when the answer replays them)."""
        try:
            return list(self._card.answer_av_tags()) if self._card is not None else []
        except (AttributeError, TypeError):
            return []

    def _clicked_tag(self, message: Any) -> Any:
        """The ``AVTag`` a ``play:q:N``/``play:a:N`` bridge message would play, or None."""
        if self._card is None or not isinstance(message, str):
            return None
        parts = message.split(":")
        if len(parts) != 3 or parts[0] != "play" or parts[1] not in ("q", "a"):
            return None
        try:
            idx = int(parts[2])
        except ValueError:
            return None
        try:
            tags = (
                self._card.question_av_tags()
                if parts[1] == "q"
                else self._card.answer_av_tags()
            )
        except (AttributeError, TypeError):
            return None
        return tags[idx] if 0 <= idx < len(tags) else None
