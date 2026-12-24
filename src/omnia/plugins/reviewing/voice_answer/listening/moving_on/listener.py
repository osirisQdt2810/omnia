"""Moving on from the back of a card by voice (TODO 48, ADR-106): never a grade.

When a back is shown, :class:`BackListener` asks the card's :class:`~..answer_side.plan.BackPlan` what to do
after the first answer's spoken verdict (today's
:class:`~omnia.plugins.reviewing.voice_answer.feedback.verdict.VerdictJudge`):

* **move on** (right, with "When the answer is right: move on"): once ALL of the back's own audio has
  ended (the verdict said, the card's audio played), the card is answered at once;
* **say it again** (wrong or nothing heard, with "When the answer is wrong: say it again"): it
  listens for the answer again (:class:`~..answer_side.again.SayAgain`), "Not quite" after a
  miss and again, until it is right ("Correct", then the card moves on, or with "Stay on the
  card after saying it right" it stays for "done") or the tries run out,
  which falls back to "next" when "Say a word to move on" is on, else the card waits;
* **"done"** (any other card, with "Say a word to move on"): a take that says the word "done"
  (:class:`~..answer_side.DoneSetup`), or any item of the note's fields listed in "Fields whose items
  move on" (read with the core :class:`~omnia.core.language.notes.items.ItemReader`), moves on;
* otherwise it does nothing: the card waits for a key or Auto Flip.

Moving on is exactly Enter / Space: the reviewer's default ease (Good), through its own answer,
so the ease pipeline folds it as any key press and a grade measured from the spoken answer on
the question side replaces Good by the Grading order. A take on the back is never scored for
the grade, never kept as a ``VoiceResult``, nothing is typed, and it is not kept for the
Pronunciation check. Auto Flip is never paused by it (the two stay apart: a learner whose Auto
Flip moves on too soon turns it off or lengthens it): whichever moves first wins, and the other
stands down (this listener stops when the card is answered; Auto Flip drops its timer).

A listen **starts** by itself once ALL of the back's own audio has ended (the shared side
audio gate: its ``[sound:]`` clips and the template's HTML5 audio) and "Start listening after"
has passed; "done" in Manual waits for the first press of the record shortcut or the 🎤 instead.
From then on it **keeps listening**, one short take after another, each endpointed like a
hands-free answer (Anki's recorder records, the turn listener ends the take after a pause) and
transcribed on its own:

* a take that does not move on: a tooltip says what was heard (after a wrong answer, a clip
  says "Not quite" first, and it listens once the clip has played), and it listens again;
* nothing said within :data:`~..answer_side.setup.REARM_MS`: it quietly listens again;
* the back's audio starting again (R, or the template's): the take is dropped and it waits for
  the audio to end, so nothing said over it counts;
* a press while it listens checks what was said so far;
* when it waits for something short ("done", an item, a short answer said again) on a fast
  speech model, the take so far is heard at each short pause, and one that moves on or is right
  ends the take at once (:meth:`~.take.BackTake.arm`); anything else never ends it, and the
  take is judged as ever once it ends.

It **stops** when it moves on, the card is answered (a key, Auto Flip), the card or side
changes, Voice Answer or its switch is turned off, the tries of saying it again run out with
"Say a word to move on" off (on, saying it again is followed by it, "next" its word then), or no speech at all was heard for "Turn the mic off if you’re away for" (the core :class:`~omnia.core.
intelligence.speech.listening.Rearm`): then it says "Listening paused" and a press starts it
again. The Pronunciation check's open panel pauses it (:meth:`pause`); closing the panel resumes
it (:meth:`resume`). A failure (no microphone, a failed transcription) stops it with a message,
never a loop. Once a take is checked, the 🎤 shows what was heard, marked ✓ or ✗, while the
back says its result.

With **Speak aloud with the items** on a card that has items (TODO 58,
:mod:`~omnia.plugins.reviewing.voice_answer.listening.items_aloud`), the back speaks too, one
thing at a time and never over its own audio: **Ask for an item aloud** says the prompt once on
a back, before its first listen for an item (about a second after the back's audio, then the
prompt, then the row's wait); every listen after that is never asked again: after a clip it
waits half a second alone, after a word with no clip, a silence or the idle pause it listens
at once. **Say the result and the item** says "Incorrect" after a word that is no item (then it
listens again, as before), and after an item "Correct", a pause, that item's own sound, a
pause, and only then moves on, with Auto Flip held meanwhile. A press while it speaks stops its
clip and listens at once.

**Listening while the back's audio plays** (TODO 77): with "while the audio plays" ticked on
"When the answer is wrong: say it again" (on by default) or on "Say a word to move on" (off), and this
computer's sound going to headphones the microphone cannot hear (``private_output``, read as
each back is shown; never by filtering what was heard), that listen starts as the back shows,
over its audio, which is never stopped or cut, and nothing of Omnia's is said over it. While
the audio plays, a take that does not end the listen (a miss, a silence) shows only on the 🎤
(✗ and what was heard) and it listens on at once, a miss counted as a try; a take that ends it
(right, out of tries, an item) shows ✓ or ✗ and what follows waits for the audio to end, then
goes on as it would have: saying it again drops its clip ("Correct", "Not quite"), the items
say theirs then ("Correct", the item's sound). A take still running as the audio ends is
judged as any other; the audio playing again (R) is the audio playing, not a reason to drop
the take. Speaking over the audio is optional: a listen that has heard nothing (a silence, or a
take with no words, never a try) as the audio ends stands down, and the back goes on exactly as
it does after its audio: the wait, the prompt asking for an item (held back while the audio
played), then listening.

**Tries at the items** ("Tries at most", ``done_tries``, 0: no limit): each take with words
that names no item and is not "done" is a try, typed ones too; a silence or a take with no
words never is. Once the tries are used up on a back, the first item is the answer given
(``Outcome.revealed``, :meth:`~..answer_side.DoneSetup.after_misses`): with "Say the result and
the item" on, "The answer is" and that item's sound are said, then the card moves on as after a
right item; typed, the item is shown against what was typed first.

**Typing the items instead** (TODO 78): with "Answer the items by" Keyboard on this computer
(``keyboard``, read at each listen, so the bar's ⌨ switch acts at once through
:meth:`BackListener.switched`), a listen for "done" or the items opens no microphone: at the
moment it would start (after the audio, or over it when "while the audio plays" is ticked, no
headphones needed), the typing bar (:class:`~...panel.typing_bar.TypingBar`) shows under the
card and takes the keyboard. Enter (:meth:`BackListener.typed`) is one take, read by the same
cue as a spoken one, so everything after it is the same: "Correct" and the item's sound then
moving on (a right item with nothing to say shows its comparison briefly first), "Incorrect"
then another try. Anki's comparison of what was typed against the closest item is the reply the
bar draws. While the bar has the keyboard (:meth:`BackListener.typing_focus`), Anki's typing
keys are held, so Space, Enter and the digits never answer the card; Esc in the bar gives them
back, and the bar goes (keys released) whenever the back stops waiting for an item. Saying it
again stays spoken.

**Hiding the items** ("Hide them until moved on"): the note's item fields' blocks the card
template marks fold into "Show <field>" buttons (:class:`~.item_blocks.ItemBlocks`) in the same
step as the items step's bar opens (listening for an item, or the typing bar), each time it
does; never at the flip, nor while the verdict, the card's audio (unless the items listen over
it) or Say it again still run. Five seconds after the first bar they show by themselves and
stay shown; moving on (a right item, the answer given) or leaving the card shows them sooner.

Nothing of a back outlives its card: once the card is being answered (the reviewer's
"transition") or another side is shown, no clip of it starts, however late it was made, and
:meth:`cancel` (a key, Auto Flip, moving on, the next question about to play its audio, the
reviewer closing) stops a clip of its own still playing and drops whatever was still to be
said.

Each take is one core hands-free listen (:class:`~omnia.core.intelligence.speech.listening.
HandsFreePipeline`, with no early input check, and a stream that measured nothing is a silence
like any other). The question's controller owns the microphone while its own take runs
(``busy``): the back is listened to only once it is idle.

The listener is the back's flow: what it waits for, in which order, and what a judged take leads
to. What the back does for a card and what its takes listen for are its
:class:`~.reader.BackReader`'s; the clips it says and Auto Flip's hold, its
:class:`~.speaker.BackSpeaker`'s; opening, ending and transcribing a take, its
:class:`~.take.BackTake`'s. No ``aqt`` import: the reviewer is reached through the bridge.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.pipelines import (
    InterimPass,
    Rearm,
    TurnHooks,
)
from omnia.core.intelligence.speech.listening.turn import TurnEvent
from omnia.core.language.i18n import shortcut_label, t
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.take import TakeFeedback, short
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    VerdictClips,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side import (
    DoneSetup,
    Outcome,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.plan import (
    DONE,
    MOVE_ON,
    SAY_AGAIN,
)
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.items_aloud import AloudClips, Step
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import (
    ASK_AFTER_MS,
    PAUSE,
)
from omnia.plugins.reviewing.voice_answer.listening.moving_on.item_blocks import (
    ItemBlocks,
)
from omnia.plugins.reviewing.voice_answer.listening.moving_on.reader import (
    BackReader,
)
from omnia.plugins.reviewing.voice_answer.listening.moving_on.speaker import (
    BackSpeaker,
)
from omnia.plugins.reviewing.voice_answer.listening.moving_on.take import (
    BackTake,
)
from omnia.plugins.reviewing.voice_answer.listening.spoken_typing import (
    TranscriptCleaner,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.panel.record_button import RecordButton
from omnia.plugins.reviewing.voice_answer.panel.typing_bar import TypingBar
from omnia.plugins.reviewing.voice_answer.panel.view import (
    IDLE,
    LISTENING,
    RECORDING,
    TRANSCRIBING,
    WAITING,
)
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")

#: Before moving on by itself, how long the back's own template audio has to say it started
#: (it reports over the bridge a moment after the side is drawn); not a delay the learner sets.
MEDIA_GRACE_MS = 400
#: What the back listens for after each plan: an answer said again, or the word "done".
_LISTENS = (DONE, SAY_AGAIN)
#: The back waits for an item typed in its bar (TODO 78): no microphone is open.
TYPING = "typing"
#: A right item typed with nothing to say after it: how long its comparison shows before the
#: card moves on (not a setting).
TYPED_RIGHT_MS = 600


class BackListener:
    """Moves on from the back of the card on screen by voice (see the module docstring).

    Args:
        settings: The plugin's settings snapshot (its shortcut is named in the words).
        bridge: The reviewer operations.
        card: Reads the settings each card reads (shared with the question's controller).
        recorder: Anki's recorder (shared with the question's controller).
        listener: Endpoints each take (shared with the question's controller).
        gate: Says when the side's own audio has ended (shared with the question's controller).
        transcriber: Builds the configured speech provider, per take (pinned by keyword to the
            card's own speech model, as the question's take is).
        button: The 🎤 button, which says what the take is doing.
        busy: Whether the question's controller holds the microphone (its take runs).
        clock: Seconds, monotonic, for the idle limit.
        checker: The answer check a take said again is judged with.
        result_for: The card's first spoken answer (None: not answered by voice), whose
            verdict decides what the back does.
        clips: The verdict clips said between tries (None: none are said).
        user_files: The add-on's ``user_files``, where the learner's Python rules for "Fields
            whose items move on" are kept (None: a Python rule reads the Auto way).
        aloud: The prompt asking for an item and the items' own sounds (None: nothing is
            said of the items).
        private_output: Whether this computer's sound goes to headphones the microphone cannot
            hear and opening it switches nothing, read as each back is shown: a listen whose
            tick box asks may then run over the back's audio (TODO 77).
        interim: Hears a take so far at its short pauses (shared with the question's
            controller; None: one of its own).
        keyboard: Whether this computer types the items rather than saying them ("Answer the
            items by", read at each listen for them, TODO 78).
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        *,
        bridge: ReviewerBridge,
        card: CardReader,
        recorder: Any,
        listener: Any,
        gate: Any,
        transcriber: Callable[..., Any],
        button: RecordButton,
        busy: Callable[[], bool] = lambda: False,
        clock: Callable[[], float] = time.monotonic,
        checker: AnswerChecker,
        result_for: Callable[[Any], Any] = lambda _card: None,
        clips: Optional[VerdictClips] = None,
        user_files: Optional[Path] = None,
        aloud: Optional[AloudClips] = None,
        private_output: Callable[[], bool] = lambda: False,
        interim: Optional[InterimPass] = None,
        keyboard: Callable[[], bool] = lambda: False,
    ) -> None:
        self._settings = settings
        self._bridge = bridge
        self._speaker = BackSpeaker(bridge, clips, aloud)
        self._reader = BackReader(
            card=card,
            bridge=bridge,
            checker=checker,
            result_for=result_for,
            speaker=self._speaker,
            user_files=user_files,
        )
        self._takes = BackTake(
            bridge=bridge,
            card=card,
            recorder=recorder,
            listener=listener,
            transcriber=transcriber,
            current=lambda: self._take,
            on_heard=self._on_heard,
            on_failed=self._failed,
            on_stalled=self._stalled,
            interim=interim or InterimPass(bridge.run_in_background),
        )
        self._hooks = TurnHooks(
            on_speech=self._speech_started,
            on_end=self._turn_over,
            on_nothing=self._heard_nothing,
            on_lost=self._lost,
        )
        self._gate = gate
        self._feedback = TakeFeedback(settings, button, bridge)
        self._busy = busy
        self._idle = Rearm(clock=clock)
        self._cleaner = TranscriptCleaner()
        self._phase = IDLE
        self._take = 0
        self._card_id: Optional[int] = None
        # Listening is on for this back (by itself, or once pressed) until it stops.
        self._started = False
        # The back moves on once its audio has ended, without listening.
        self._moving_on = False
        # The Pronunciation check's panel is open.
        self._paused = False
        # What the back says aloud or waits for, in turn, before it listens or moves on.
        self._steps: list[Step] = []
        # The take whose clip is being made: nothing advances past it until it is ready.
        self._making: Optional[int] = None
        # The card whose back has listened for what the prompt asks: it is asked once a back.
        self._asked_on: Optional[int] = None
        # The takes on this back that named no item ("Tries at most").
        self._misses = 0
        self._private_output = private_output
        # This back's sound goes where the microphone cannot hear it (read as it was shown).
        self._private = False
        # What a take that ended the listen while the back's audio played goes on with, once
        # that audio has ended (None: nothing waits).
        self._pending: Optional[Callable[[], None]] = None
        self._keyboard = keyboard
        # The items' blocks on the card, folded while it waits for an item.
        self._blocks = ItemBlocks(bridge.eval, bridge.single_shot)
        # The typing bar is on the page, and whether it has Anki's typing keys (TODO 78).
        self._bar_up = False
        self._keys_held = False
        gate.subscribe(self._audio_quiet, self._audio_busy)

    @property
    def phase(self) -> str:
        """``idle`` / ``waiting`` / ``listening`` / ``recording`` / ``transcribing`` /
        ``typing``."""
        return self._phase

    @property
    def action(self) -> str:
        """What the back on screen does (:data:`~..answer_side.plan.MOVE_ON`, ``say_again``, ``done``,
        ``wait``), as last worked out."""
        return self._reader.action

    # --- what the plugin calls --------------------------------------------------------
    def on_answer(self, card: Any) -> None:
        """A back was shown: move on, say it again or "done" start by themselves, waiting for
        its audio; Manual "done" waits for a press; nothing else listens."""
        self._abandon()
        self._blocks.unfold()  # a back shown again folds afresh
        self._asked_on = None  # a back shown again (an undo) is asked again
        self._misses = 0
        plan = self._reader.ready(card)
        action = self._reader.action
        self._moving_on = action == MOVE_ON
        self._started = action in (MOVE_ON, SAY_AGAIN) or (
            action == DONE and plan.done.hands_free
        )
        # Read once a back, and only when a tick box would listen over its audio.
        self._private = plan.wants_overlap and action in _LISTENS
        if self._private:
            self._private = self._private_output()
        logger.info(
            "voice_answer: the back of card %s: %s%s",
            card.id,
            action,
            " (listens over its audio)" if self._overlaps() else "",
        )
        if self._started:
            self._idle.heard()
            if not self._paused:
                self._begin(card)

    def cancel(self) -> None:
        """Leaving the card, a key press, Auto Flip answering, or switched off: stop, and stop
        a clip of its own still playing (the plugin calls this before the next card's audio
        plays), so nothing of this back is heard over the next card."""
        self._started = self._moving_on = False
        self._blocks.unfold()
        if self._phase == IDLE:
            return
        self._speaker.leave()
        self._abandon()
        self._feedback.push(IDLE, "", self._feedback.idle_state().title)

    def pause(self) -> None:
        """The Pronunciation check's panel opened: nothing happens on the back until it closes."""
        self._paused = True
        if self._phase != IDLE:
            self._abandon()
            self._feedback.push(IDLE, "", self._feedback.idle_state().title)

    def resume(self) -> None:
        """The panel closed: the back goes on where it had started, from its audio."""
        if not self._paused:
            return
        self._paused = False
        card = self._bridge.current_card()
        on_back = self._bridge.side() == "answer" and card is not None
        if self._started and on_back and self._reader.ready_for == int(card.id):
            self._idle.heard()
            self._begin(card)

    def claims(self) -> bool:
        """Whether the record shortcut / 🎤 is for the back now (not the question's take)."""
        if self._phase != IDLE or self._moving_on:
            return True
        if self._paused or self._busy() or self._bridge.side() != "answer":
            return False
        card = self._bridge.current_card()
        if card is None:
            return False
        if self._reader.ready_for != int(card.id):
            self._reader.ready(card)
        return self._reader.action in _LISTENS

    def toggle(self) -> None:
        """A press: start listening now ("done" in Manual, after a pause, or saying it again
        once more after the tries ran out); while a take runs, check what was said so far.
        """
        if self._moving_on or self._pending is not None:
            return  # the back goes on by itself once its audio ends
        if self._phase == WAITING:
            # Now: what was still to be said is skipped, and its clip never heard as a take.
            self._steps = []
            self._making = None
            self._speaker.stop()
            self._listen()
        elif self._phase in (LISTENING, RECORDING):
            self._stop()
        elif self._phase == IDLE:
            card = self._bridge.current_card()
            if card is not None and self._reader.ready_for != int(card.id):
                self._reader.ready(card)
            self._started = True
            self._idle.heard()
            if (
                card is not None
                and self._reader.cue.asking
                and not self._has_asked(int(card.id))
            ):
                self._await_audio(card)  # asked aloud first
            else:
                self._listen()

    # --- waiting for the back's own audio ---------------------------------------------
    def _begin(self, card: Any) -> None:
        """Start the back: listen at once, over its audio, when it plays and the listen may;
        else wait for the audio to end, as ever."""
        if self._moving_on or not self._overlaps() or self._gate.quiet:
            self._await_audio(card)
            return
        # Nothing is asked first: a prompt waits for the audio's end (``_audio_quiet``).
        self._take += 1
        self._phase = WAITING
        self._card_id = int(card.id)
        take = self._take
        self._bridge.single_shot(0, lambda: self._after_audio(take))

    def _overlaps(self) -> bool:
        """Whether the listen in progress may run while the back's own audio plays: its tick
        box is ticked, and the sound goes where the microphone cannot hear it, or the items are
        typed (no microphone hears anything)."""
        if not self._reader.plan.overlap(self._reader.action):
            return False
        return self._private or self._typing()

    def _typing(self) -> bool:
        """Whether the items (or "done") are typed rather than said, here and now."""
        return self._reader.action == DONE and self._keyboard()

    def _over_audio(self) -> bool:
        """Whether a take now is heard over the back's own audio (it plays, and may)."""
        return self._overlaps() and not self._gate.quiet

    def _await_audio(self, card: Any) -> None:
        self._take += 1
        self._phase = WAITING
        self._card_id = int(card.id)
        if not self._moving_on and not self._steps:
            self._steps = self._before_listening()
        if self._gate.quiet:
            self._settle(self._take)

    def _before_listening(self) -> list[Step]:
        """What the back says before its next listen, when the card asks aloud: the prompt
        before the first listen for what it asks, and after that only the fixed pause after a
        clip (the prompt is asked once a back)."""
        asked = self._has_asked(self._card_id)
        done = self._reader.done
        return list(done.aloud.before_listening(self._reader.cue.asking, asked=asked))

    def _has_asked(self, card_id: Optional[int]) -> bool:
        """Whether the back of card ``card_id`` has already listened for what the prompt
        asks."""
        return card_id is not None and self._asked_on == card_id

    def _here(self) -> bool:
        """Whether the card this back is about is still on screen, on its back. Not while the
        card is being answered (the reviewer's "transition"), nor once the next card shows:
        nothing of this back may start then."""
        card = self._bridge.current_card()
        return (
            card is not None
            and int(card.id) == self._card_id
            and self._bridge.side() == "answer"
        )

    def _settle(self, take: int) -> None:
        if self._steps:
            wait = 0  # the steps carry their own pauses
        elif self._moving_on:
            wait = MEDIA_GRACE_MS
        else:
            wait = self._reader.cue.settle_ms
        self._bridge.single_shot(wait, lambda: self._after_audio(take))

    def _after_audio(self, take: int) -> None:
        if take != self._take or self._phase != WAITING:
            return
        if not self._gate.quiet:
            if not self._may_listen_over():
                return
            self._steps = []  # a prompt is held back until the audio's end
        if not self._here():
            self.cancel()  # its card is going or gone: nothing more of this back
            return
        if self._making == take:
            return  # a clip is still being made: its readiness goes on, not the gate
        if self._pending is not None:
            pending, self._pending = self._pending, None
            pending()
            return
        if self._steps:
            self._next_step()
            return
        if self._moving_on:
            self._move_on()
            return
        if self._busy():
            # The question's take still has the microphone: look again a moment later.
            self._settle(take)
            return
        self._listen()

    def _may_listen_over(self) -> bool:
        """Whether a listen is what comes next, and may start over the card's audio; moving on,
        a take's outcome and a clip of the back's own wait for its end."""
        waits = self._moving_on or self._pending or self._speaker.speaking
        return not waits and self._overlaps()

    def clip_ended(self, *_args: Any) -> None:
        """Anki's player finished a clip: the template's plays held for one of the back's own
        go now (the gate stays busy while they do)."""
        self._speaker.free_page()

    def _audio_quiet(self) -> None:
        """The side's own audio ended (the gate), its clips included. A listen over it goes on
        (a word begun just then would be lost), unless a prompt was held back until now: then
        one that has heard nothing yet stands down for it.
        """
        self._speaker.quiet()
        if self._phase == WAITING:
            if self._steps and self._steps[0].kind != PAUSE:
                # The pause before what is said next ran before the audio began (a template
                # plays a moment after its side shows, or between its clips): it runs again
                # from the audio's end, so nothing is said over the clip that follows.
                self._steps.insert(0, Step(PAUSE, ASK_AFTER_MS))
            self._settle(self._take)
        elif (
            self._phase == LISTENING
            and self._overlaps()
            and self._here()
            and any(step.kind != PAUSE for step in self._before_listening())
        ):
            self._takes.discard()
            self._await_audio(self._bridge.current_card())

    def _audio_busy(self) -> None:
        """The side's own audio started again: the take is dropped until it ends (then the
        fixed pause, when the card asks aloud: it was asked already); a listen that may run
        over the audio goes on, or starts now when it was waiting to."""
        if self._phase == WAITING and self._may_listen_over():
            self._take += 1
            self._making = None
            take = self._take
            self._bridge.single_shot(0, lambda: self._after_audio(take))
            return
        if self._phase not in (LISTENING, RECORDING) or self._overlaps():
            return
        self._takes.discard()
        self._take += 1
        self._phase = WAITING
        self._steps = self._before_listening()

    # --- what the back says aloud, in turn (items_aloud) --------------------------------
    def _next_step(self) -> None:
        """The next step: a pause by the clock, or a clip played once it is ready (skipped
        when there is none); the gate says when a clip has ended."""
        step = self._steps.pop(0)
        self._take += 1
        take = self._take
        if step.kind == PAUSE:
            self._bridge.single_shot(step.ms, lambda: self._after_audio(take))
            return
        self._making = take
        self._speaker.make(
            step, self._reader.done, partial(self._clip_ready, take, step)
        )

    def _clip_ready(self, take: int, step: Step, clip: Optional[Path]) -> None:
        """``step``'s clip is ready (None: there is none): play it, or go on without it."""
        if take == self._making:
            self._making = None
        if take != self._take or self._phase != WAITING:
            return  # the card changed, or a press, while it was being made
        if not self._here():
            self.cancel()  # made while its card was answered: never said over the next one
            return
        if clip is not None and not self._gate.quiet:
            # The card's own audio started while it was made: said once that has ended.
            self._steps.insert(0, step)
            self._after_audio(take)
            return
        if clip is not None and self._speaker.play(str(clip)):
            return
        self._after_audio(take)

    def _move_on(self) -> None:
        """The card on the back moves on, as Enter would (the reviewer's default ease)."""
        # Answering the card (or its having gone) ends Auto Flip's hold by itself.
        self._speaker.let_go()
        card = self._bridge.current_card()
        if (
            card is None
            or int(card.id) != self._card_id
            or self._bridge.side() != "answer"
        ):
            self._reset()
            return
        logger.info("voice_answer: card %s moves on by voice", card.id)
        self._started = self._moving_on = False
        self._reset()
        self._feedback.push(IDLE, "", self._feedback.idle_state().title)
        self._bridge.answer_default()

    # --- a take -------------------------------------------------------------------------
    def _listen(self, heard: str = "", right: bool = False) -> None:
        """Open the microphone: the recorder records, the listener ends the take (``heard``:
        what a take over the back's audio heard, which the 🎤 keeps showing, marked ✓ when
        ``right``)."""
        card = self._bridge.current_card()
        if card is None:
            self._reset()
            return
        if self._typing():
            self._type(card)
            return
        error = self._takes.record()
        if error is not None:
            self._failed(error)
            return
        self._take += 1
        self._card_id = int(card.id)
        cue = self._reader.cue
        self._takes.arm(
            cue, self._accepts_early, partial(self._accept_early, self._take)
        )
        error = self._takes.listen(cue.endpointing, self._hooks)
        if error is not None:
            self._failed(error)
            return
        self._phase = LISTENING
        self._fold_items()  # with the listening it opens, never before
        if cue.asking and not self._over_audio():
            # Listened for what the prompt asks (asked or skipped by a press): never again here.
            self._asked_on = self._card_id
        label, title = cue.prompt(shortcut_label(self._settings.shortcut))
        if heard:
            self._feedback.listening_after(heard, right, title)
        else:
            self._feedback.push(LISTENING, label, title)

    # --- the items typed instead (TODO 78) -----------------------------------------------
    def _type(self, card: Any) -> None:
        """Show the typing bar where the microphone would open: nothing listens. A bar already
        on the page stays as it is (what is typed in it is kept)."""
        self._take += 1
        self._card_id = int(card.id)
        self._phase = TYPING
        cue = self._reader.cue
        if cue.asking and not self._over_audio():
            self._asked_on = self._card_id  # as a listen for what the prompt asks
        label, title = cue.typing_prompt() if isinstance(cue, DoneSetup) else ("", "")
        self._bar_up = True
        self._bridge.eval(TypingBar.show_js(label, title))
        self._fold_items()  # with the bar, never before
        self._feedback.push(IDLE, label, title)

    def _fold_items(self) -> None:
        """The items step opened its bar (listening for an item, or the typing bar): the item
        fields fold with it ("Hide them until moved on"), never at the flip nor while Say it
        again runs."""
        if self._reader.action == DONE:
            self._blocks.fold(self._reader.done)

    def typed(self, text: str) -> dict[str, Any]:
        """Enter in the typing bar: ``text`` is one take, judged exactly as a spoken one on the
        items, then shown against the closest item by Anki's own comparison. Typed over a clip
        of its own ("Incorrect", the prompt), that clip stops. Refused (``ok`` False) while
        nothing waits for it: the card moving on, another side, no bar."""
        waits = self._phase == TYPING or (self._phase == WAITING and self._typing())
        if not (self._bar_up and waits and text.strip()):
            return {"ok": False}
        if self._moving_on or self._pending is not None or not self._here():
            return {"ok": False}
        card = self._bridge.current_card()
        text = text.strip()
        if self._phase == WAITING:
            self._steps = []
            self._making = None
            self._speaker.stop()
        self._take += 1
        self._idle.heard()
        cue = self._reader.cue
        outcome = self._judge(card, text, typed=True)
        right = outcome.move_on and not outcome.revealed
        # The answer given once the tries ran out, else the item nearest to what was typed.
        if outcome.revealed:
            shown = outcome.item
        else:
            shown = cue.closest(text) if isinstance(cue, DoneSetup) else ""
        compare = self._bridge.compare_typed(shown, text) if shown else ""
        return {"ok": True, "right": right, "compare": TypingBar.comparison(compare)}

    def typing_focus(self, focused: bool) -> None:
        """The typing bar took the keyboard (``focused``) or gave it up (Esc, a click
        elsewhere): Anki's typing keys are held only while it has it and waits for an item.
        """
        waits = self._phase in (TYPING, WAITING)
        self._hold_keys(focused and self._bar_up and waits)

    def switched(self) -> None:
        """ "Answer the items by" was switched (the bar's button, its key): a listen or the
        bar waiting for an item starts over the other way."""
        if self._reader.action != DONE or not self._here():
            return
        if self._phase in (LISTENING, RECORDING, TYPING):
            self._abandon()
            self._listen()

    def _hold_keys(self, held: bool) -> None:
        if held != self._keys_held:
            self._keys_held = held
            self._bridge.hold_typing_keys(held)

    # --- what the take heard (the pipeline's hooks, main thread) ------------------------
    def _speech_started(self, _event: TurnEvent) -> None:
        if self._phase == LISTENING:
            self._phase = RECORDING
            self._idle.heard()
            # As on the question: Listening → Recording → Transcribing, never a jump.
            self._feedback.push(RECORDING, t("Recording…", "Đang ghi âm…"))

    def _turn_over(self) -> None:
        """A pause after speech, the take's maximum, or the stream lost while recording."""
        if self._phase in (LISTENING, RECORDING):
            self._stop()

    def _heard_nothing(self) -> None:
        """Nothing said within the listen's window (by the audio or by the clock)."""
        if self._phase == LISTENING:
            self._silent()

    def _lost(self, reason: object) -> None:
        """The live stream failed before any speech: stop with a message."""
        if self._phase == LISTENING:
            logger.warning("voice_answer: listening on the back stopped: %s", reason)
            self._takes.discard()
            self._failed(reason)

    def _silent(self) -> None:
        """Nothing was said in the window: listen again, quietly, unless idle too long."""
        self._takes.discard()
        self._again()

    def _again(self, heard: str = "", right: bool = False) -> None:
        """Listen once more, or pause once no speech was heard for the idle limit."""
        if not self._idle.again(self._reader.cue.idle_ms):
            self._idle_stop()
        else:
            self._listen(heard, right)

    def _stop(self) -> None:
        """End the take and check what it said."""
        self._takes.close()
        self._phase = TRANSCRIBING
        self._feedback.push(TRANSCRIBING, t("Transcribing…", "Đang chép lời…"))
        self._takes.finish(self._take, self._reader.cue)

    def _accepts_early(self, transcript: Any) -> bool:
        """Whether the take so far moves on or is right, as its cue reads it (nothing
        counted)."""
        text = self._cleaner.clean(str(getattr(transcript, "text", "") or ""))
        return bool(text) and self._reader.cue.accepts(text)

    def _accept_early(self, take: int, transcript: Any) -> None:
        """The take so far moves on or is right: end it now, and judge that transcript (the
        recording is dropped, as every take on the back is)."""
        if take != self._take or self._phase != RECORDING:
            return
        logger.info(
            "voice_answer: the back of card %s heard it at a short pause: the take ends "
            "early",
            self._card_id,
        )
        self._takes.discard()
        self._phase = TRANSCRIBING
        self._on_heard(take, transcript)

    def _stalled(self) -> None:
        """The recorder never handed the stopped take back: it failed silently."""
        if self._phase == TRANSCRIBING:
            self._failed(
                t("The recording could not be saved.", "Không lưu được bản ghi âm.")
            )

    def _on_heard(self, take: int, transcript: Any) -> None:
        """The take's words, read by the cue: move on, try again, or stop."""
        if take != self._take:
            return
        card = self._bridge.current_card()
        if (
            card is None
            or int(card.id) != self._card_id
            or self._bridge.side() != "answer"
        ):
            self._reset()
            return
        text = self._cleaner.clean(str(getattr(transcript, "text", "") or ""))
        self._judge(card, text)

    def _judge(self, card: Any, text: str, *, typed: bool = False) -> Outcome:
        """Read ``text`` (said, or ``typed`` in the bar) by the cue, and go on from it: move
        on, try again, give the answer, or stop. What it came to."""
        cue = self._reader.cue
        outcome = cue.outcome(text, short(text))
        if isinstance(cue, DoneSetup) and outcome.missed:
            self._misses += 1
            outcome = cue.after_misses(outcome, self._misses)
        if typed:
            # What was typed is shown under the bar, never as "heard" in a tooltip.
            outcome = replace(outcome, message="")
        logger.info("voice_answer: a take on the back of card %s: %s", card.id, outcome)
        verdict = outcome.clip or self._speaker.result(outcome, self._reader.done)
        right = (outcome.move_on and not outcome.revealed) or verdict == CORRECT
        if self._over_audio():
            self._heard_over_audio(card, text, outcome, verdict, right)
            return outcome
        if outcome.message:
            self._bridge.tooltip(outcome.message, 3000)
        said = self._speaker.say(verdict)
        # Off "Transcribing…": what was heard, marked, while the result is said; listening
        # again, moving on or stopping then shows what comes next.
        self._feedback.judged(text, right)
        self._go_on(card, outcome, said, typed=typed)
        return outcome

    def _heard_over_audio(
        self, card: Any, text: str, outcome: Outcome, verdict: str, right: bool
    ) -> None:
        """A take judged while the back's own audio plays (TODO 77): nothing is said over it.
        One that does not end the listen shows on the 🎤 alone and it listens on at once; one
        that does shows its mark, and the rest waits for the audio to end: then the items say
        their clip, and saying it again goes on without its own."""
        if not (outcome.move_on or outcome.then_done or outcome.stop):
            if outcome.message:
                self._bridge.tooltip(outcome.message, 3000)
            self._again(text, right)
            return
        self._feedback.judged(text, right)
        kept = verdict if self._reader.action == DONE else ""
        self._take += 1
        self._phase = WAITING
        self._pending = partial(self._after_over_audio, card, outcome, kept)

    def _after_over_audio(self, card: Any, outcome: Outcome, verdict: str) -> None:
        """The back's audio has ended after a take that ended the listen over it: on as that
        take would have gone, saying ``verdict`` (``""``: nothing) first."""
        if outcome.message:
            self._bridge.tooltip(outcome.message, 3000)
        self._go_on(card, outcome, self._speaker.say(verdict))

    def _go_on(
        self, card: Any, outcome: Outcome, said: bool, *, typed: bool = False
    ) -> None:
        """What follows a judged take: move on, the loop over, stop, or listen again (once the
        clip, when ``said``, has played; a ``typed`` item's comparison is seen first).
        """
        if outcome.move_on:
            self._moving_on = True
            self._blocks.unfold()  # a right item, or the answer given
            # "Correct", then the item's own sound between two pauses, before it moves on; once
            # the tries ran out, "The answer is" in place of "Correct".
            aloud = self._reader.done.aloud
            if outcome.revealed:
                self._steps = list(aloud.giving(outcome.item))
            else:
                self._steps = list(aloud.after_item(outcome.item))
            if typed and not (said or self._steps):
                self._steps = [Step(PAUSE, TYPED_RIGHT_MS)]
            if self._steps:
                self._speaker.hold(card)
            if said or self._steps:
                self._await_audio(card)  # moves on once the clip has played
            else:
                self._move_on()
        elif outcome.then_done:
            self._switch_to_done(card, said, outcome.then_word)
        elif outcome.stop:
            # The tries ran out: the card waits; a press says it again, the tries anew.
            self._started = False
            self._reader.forget()
            self._reset()
            self._feedback.push(IDLE, "", self._feedback.idle_state().title)
        elif said:
            self._await_audio(card)  # listens again once the clip has played
        else:
            self._listen_again(card)

    def _listen_again(self, card: Any) -> None:
        """After a take that did not move on, with no clip said: asked aloud first when the
        card asks and has not asked on this back yet, else at once."""
        if self._reader.cue.asking and not self._has_asked(int(card.id)):
            self._await_audio(card)
        else:
            self._again()

    def _switch_to_done(self, card: Any, said: bool, word: str) -> None:
        """Saying it again is over: ``word`` ("done", or "next" when the tries ran out) is
        listened for from now on, once the clip has played (by itself in Auto; in Manual from
        the next press).
        """
        self._reader.switch_to_done(word)
        if not self._reader.done.hands_free:
            self._started = False
            self._reset()
            self._feedback.push(IDLE, "", self._feedback.idle_state().title)
            return
        if said:
            self._await_audio(card)
        else:
            self._listen_again(card)

    # --- state helpers ----------------------------------------------------------------
    def _idle_stop(self) -> None:
        """No speech for the idle limit (the learner walked away): pause until a press."""
        logger.info(
            "voice_answer: no speech for the idle limit: the back stops listening"
        )
        self._started = False
        self._reset()
        message = t(
            "Listening paused: press 🎤 to listen again",
            "Đã tạm dừng nghe: nhấn 🎤 để nghe lại",
        )
        self._feedback.push(IDLE, "", message)
        self._bridge.tooltip(message, 5000)

    def _failed(self, error: object) -> None:
        self._started = self._moving_on = False
        self._reset()
        self._feedback.failed(
            t(
                "Could not listen on the back of the card: {error}",
                "Không nghe được ở mặt sau của thẻ: {error}",
                error=error,
            )
        )

    def _abandon(self) -> None:
        """End the take, if any: drop it, what was still to be said, and its late results."""
        if self._phase in (LISTENING, RECORDING):
            self._takes.discard()
        self._take += 1
        self._speaker.release()
        self._reset()

    def _reset(self) -> None:
        if self._bar_up:
            self._bar_up = False
            self._bridge.eval(TypingBar.remove_js())
        self._hold_keys(False)
        self._phase = IDLE
        self._pending = None
        self._takes.reset()
        self._card_id = None
        self._steps = []
        self._making = None
        self._speaker.quiet()
