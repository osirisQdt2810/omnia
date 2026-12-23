"""Moving on from the back of a card by voice (TODO 48, ADR-106): never a grade.

When a back is shown, :class:`BackListener` asks the card's :class:`~.plan.BackPlan` what to do
after the first answer's spoken verdict (today's
:class:`~omnia.plugins.reviewing.voice_answer.feedback.verdict.VerdictJudge`):

* **move on** (right, with "Move on when it was right"): once ALL of the back's own audio has
  ended (the verdict said, the card's audio played), the card is answered at once;
* **say it again** (wrong or nothing heard, with "Say it again when it was wrong"): it listens
  for the answer again (:class:`~.again.SayAgain`), "Not quite" after a miss and again, until
  it is right ("Correct", then the card moves on when "Move on when it was right" is on) or the
  tries run out; a loop over with nothing moving on by itself falls back to "done" ("next"
  once the tries ran out) when "Say a word to move on" is on, else the card waits;
* **"done"** (any other card, with "Say a word to move on"): a take that says the word "done"
  (:class:`~.setup.DoneSetup`), or any item of the note's fields listed in "Fields whose items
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
* nothing said within :data:`~.setup.REARM_MS`: it quietly listens again;
* the back's audio starting again (R, or the template's): the take is dropped and it waits for
  the audio to end, so nothing said over it counts;
* a press while it listens checks what was said so far.

It **stops** when it moves on, the card is answered (a key, Auto Flip), the card or side
changes, Voice Answer or its switch is turned off, the tries of saying it again run out with
"Say a word to move on" off (on, it listens for "next" instead), or no speech at all was heard for "Turn the mic off if you’re away for" (the core :class:`~omnia.core.
intelligence.speech.listening.Rearm`): then it says "Listening paused" and a press starts it
again. The Pronunciation check's open panel pauses it (:meth:`pause`); closing the panel resumes
it (:meth:`resume`). A failure (no microphone, a failed transcription) stops it with a message,
never a loop. Once a take is checked, the 🎤 shows what was heard, marked ✓ or ✗, while the
back says its result.

With **Speak aloud with the items** on a card that has items (TODO 58,
:mod:`~omnia.plugins.reviewing.voice_answer.listening.items_aloud`), the back speaks too, one
thing at a time and never over its own audio: **Ask for an item aloud** says the prompt once on
a back, before its first listen for an item (half a second after the back's audio, then the
prompt, then the row's wait); every listen after that is never asked again: after a clip it
waits that half second alone, after a word with no clip, a silence or the idle pause it listens
at once. **Say the result and the item** says "Incorrect" after a word that is no item (then it
listens again, as before), and after an item "Correct", a pause, that item's own sound, a
pause, and only then moves on, with Auto Flip held meanwhile. A press while it speaks stops its
clip and listens at once.

**Listening while the back's audio plays** (TODO 77): with "while the audio plays" ticked on
"Say it again when it was wrong" (on by default) or on "Say a word to move on" (off), and this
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

Nothing of a back outlives its card: once the card is being answered (the reviewer's
"transition") or another side is shown, no clip of it starts, however late it was made, and
:meth:`cancel` (a key, Auto Flip, moving on, the next question about to play its audio, the
reviewer closing) stops a clip of its own still playing and drops whatever was still to be
said.

Each take is one core hands-free listen (:class:`~omnia.core.intelligence.speech.listening.
HandsFreePipeline`, with no early input check, and a stream that measured nothing is a silence
like any other). The question's controller owns the microphone while its own take runs
(``busy``): the back is listened to only once it is idle. No ``aqt`` import: the reviewer is
reached through the bridge.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.pipelines import (
    HandsFreePipeline,
    Rearm,
    TurnHooks,
)
from omnia.core.intelligence.speech.listening.turn import TurnEvent
from omnia.core.language.i18n import shortcut_label, t
from omnia.core.language.notes.items import ItemReader, ItemSource
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.take import TakeFeedback, short
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    VerdictClips,
    VerdictJudge,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.again import SayAgain
from omnia.plugins.reviewing.voice_answer.listening.answer_side.cue import Cue, Outcome
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    RULES_FOLDER,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.plan import (
    DONE,
    MOVE_ON,
    SAY_AGAIN,
    WAIT,
    BackPlan,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.items_aloud import AloudClips, Step
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import (
    PAUSE,
    PROMPT,
)
from omnia.plugins.reviewing.voice_answer.listening.spoken_typing import (
    TranscriptCleaner,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.panel.record_button import RecordButton
from omnia.plugins.reviewing.voice_answer.panel.view import (
    IDLE,
    LISTENING,
    RECORDING,
    TRANSCRIBING,
    WAITING,
)
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")

#: The recorder writes its file ~0.5 s after stop; past this a take that never came back is
#: dropped.
STOP_WATCHDOG_MS = 10_000
#: Before moving on by itself, how long the back's own template audio has to say it started
#: (it reports over the bridge a moment after the side is drawn); not a delay the learner sets.
MEDIA_GRACE_MS = 400
#: What the back listens for after each plan: an answer said again, or the word "done".
_LISTENS = (DONE, SAY_AGAIN)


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
    ) -> None:
        self._settings = settings
        self._bridge = bridge
        self._card = card
        self._recorder = recorder
        self._listener = listener
        self._turns = HandsFreePipeline(listener, bridge.single_shot)
        self._hooks = TurnHooks(
            on_speech=self._speech_started,
            on_end=self._turn_over,
            on_nothing=self._heard_nothing,
            on_lost=self._lost,
        )
        self._gate = gate
        self._transcriber = transcriber
        self._feedback = TakeFeedback(settings, button, bridge)
        self._busy = busy
        self._idle = Rearm(clock=clock)
        self._result_for = result_for
        self._checker = checker
        self._clips = clips
        self._aloud = aloud
        self._items = (
            ItemReader.in_folder(user_files, RULES_FOLDER)
            if user_files is not None
            else ItemReader()
        )
        self._judge = VerdictJudge()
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
        # The take is with the speech provider (no longer waiting for the recorder).
        self._transcribing = False
        # What this back does, for the card it was worked out on (``_ready``).
        self._action = WAIT
        self._cue: Cue = DoneSetup()
        self._plan = BackPlan()
        # How this back listens for "done", with the note's items that move on too.
        self._done = DoneSetup()
        self._ready_for: Optional[int] = None
        # What the back says aloud or waits for, in turn, before it listens or moves on.
        self._steps: list[Step] = []
        # The take whose clip is being made: nothing advances past it until it is ready.
        self._making: Optional[int] = None
        # One of its own clips is playing (a press stops it before listening).
        self._speaking = False
        # The card Auto Flip is held on while an item is said (None: none).
        self._held: Optional[int] = None
        # The card whose back has listened for what the prompt asks: it is asked once a back.
        self._asked_on: Optional[int] = None
        self._private_output = private_output
        # This back's sound goes where the microphone cannot hear it (read as it was shown).
        self._private = False
        # What a take that ended the listen while the back's audio played goes on with, once
        # that audio has ended (None: nothing waits).
        self._pending: Optional[Callable[[], None]] = None
        gate.subscribe(self._audio_quiet, self._audio_busy)

    @property
    def phase(self) -> str:
        """``idle`` / ``waiting`` / ``listening`` / ``recording`` / ``transcribing``."""
        return self._phase

    @property
    def action(self) -> str:
        """What the back on screen does (:data:`~.plan.MOVE_ON`, ``say_again``, ``done``,
        ``wait``), as last worked out."""
        return self._action

    # --- what the plugin calls --------------------------------------------------------
    def on_answer(self, card: Any) -> None:
        """A back was shown: move on, say it again or "done" start by themselves, waiting for
        its audio; Manual "done" waits for a press; nothing else listens."""
        self._abandon()
        self._asked_on = None  # a back shown again (an undo) is asked again
        plan = self._ready(card)
        self._moving_on = self._action == MOVE_ON
        self._started = self._action in (MOVE_ON, SAY_AGAIN) or (
            self._action == DONE and plan.done.hands_free
        )
        # Read once a back, and only when a tick box would listen over its audio.
        self._private = plan.wants_overlap and self._action in _LISTENS
        if self._private:
            self._private = self._private_output()
        logger.info(
            "voice_answer: the back of card %s: %s%s",
            card.id,
            self._action,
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
        if self._phase == IDLE:
            return
        self._stop_own_audio()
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
        if self._started and on_back and self._ready_for == int(card.id):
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
        if self._ready_for != int(card.id):
            self._ready(card)
        return self._action in _LISTENS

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
            self._stop_own_audio()
            self._listen()
        elif self._phase in (LISTENING, RECORDING):
            self._stop()
        elif self._phase == IDLE:
            card = self._bridge.current_card()
            if card is not None and self._ready_for != int(card.id):
                self._ready(card)
            self._started = True
            self._idle.heard()
            if (
                card is not None
                and self._cue.asking
                and not self._has_asked(int(card.id))
            ):
                self._await_audio(card)  # asked aloud first
            else:
                self._listen()

    # --- what this back does ------------------------------------------------------------
    def _ready(self, card: Any) -> BackPlan:
        """Work out what ``card``'s back does, after its first answer's verdict (nothing on a
        card Voice Answer does not run on)."""
        plan = (
            BackPlan.of(self._card.settings(card))
            if self._card.runs_on(card)
            else BackPlan()
        )
        self._plan = plan
        self._action = plan.action(self._judge.judge(self._result_for(card)))
        self._done = self._done_of(card, plan.done)
        self._cue = self._cue_of(card, plan)
        self._ready_for = int(card.id)
        self._warm()
        return plan

    def _warm(self) -> None:
        """Have the prompt made while the back's audio plays, so it is ready when asked for."""
        if self._aloud is not None and self._cue.asking:
            self._aloud.prompt(self._cue.asking, lambda _clip: None)

    def _cue_of(self, card: Any, plan: BackPlan) -> Cue:
        """What a take on ``card``'s back listens for: the answer again, or "done"."""
        first = self._result_for(card)
        if self._action != SAY_AGAIN or first is None:
            return self._done
        settings = self._card.settings(card)
        return SayAgain(
            first,
            self._checker.using(settings),
            self._card.hint(card),
            settings,
            plan.tries,
            move_on=plan.when_right,
            done=self._done,
            practise=plan.practise,
        )

    def _done_of(self, card: Any, done: DoneSetup) -> DoneSetup:
        """``done``, moving on as well when a take says an item of ``card``'s note in the
        fields its settings list; ``done`` itself when there are none, or they cannot be read.
        """
        if not done.enabled:
            return done
        settings = self._card.settings(card)
        sources = ItemSource.all_of(settings.done_items)
        if not sources:
            return done
        try:
            fields = self._bridge.note_fields(card)
            answers: list[str] = []
            seen: set[str] = set()
            # The fields the note has items in: the ones the prompt names.
            named: list[str] = []
            for source in sources:
                items = source.read(self._items, fields)
                if items and source.field not in named:
                    named.append(source.field)
                for item in items:
                    if item.answer.casefold() not in seen:
                        seen.add(item.answer.casefold())
                        answers.append(item.answer)
            # The items' own language: an English word card answered in Vietnamese lists
            # English synonyms.
            language = DoneSetup.items_language(answers, self._card.language(card))
        # Boundary: a note that cannot be read costs its items, never "done".
        except Exception:
            logger.exception("voice_answer: could not read the items that move on")
            return done
        said = partial(
            self._checker.using(settings).said_any,
            answers=tuple(answers),
            language=language,
            stem=settings.stem is not False,
        )
        return done.with_items(tuple(answers), language, said, tuple(named))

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
        box is ticked, and the sound goes where the microphone cannot hear it."""
        return self._private and self._plan.overlap(self._action)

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
        return list(self._done.aloud.before_listening(self._cue.asking, asked=asked))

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
            wait = self._cue.settle_ms
        self._bridge.single_shot(wait, lambda: self._after_audio(take))

    def _after_audio(self, take: int) -> None:
        if take != self._take or self._phase != WAITING:
            return
        # A plain listen may start over the audio when it may; anything said or waiting for
        # its end (a prompt, a clip, moving on, a take's outcome) waits for the end.
        listens = not (self._steps or self._moving_on or self._pending)
        if not self._gate.quiet and not (listens and self._overlaps()):
            return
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

    def _audio_quiet(self) -> None:
        """The side's own audio ended (the gate), its clips included. A take over it that has
        heard speech goes on; a listen that has heard nothing yet stands down, and the back
        goes on from here exactly as it does after its audio (the wait, a prompt it held
        back, then listening): speaking over the audio is the learner's choice, never owed.
        """
        self._speaking = False
        if self._phase == WAITING:
            self._settle(self._take)
        elif self._phase == LISTENING and self._overlaps() and self._here():
            self._discard()
            self._await_audio(self._bridge.current_card())

    def _audio_busy(self) -> None:
        """The side's own audio started again: the take is dropped until it ends (then the
        fixed pause, when the card asks aloud: it was asked already); a listen that may run
        over the audio goes on."""
        if self._phase not in (LISTENING, RECORDING) or self._overlaps():
            return
        self._discard()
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
        ready = partial(self._clip_ready, take, step)
        self._making = take
        if self._aloud is None:
            ready(None)
        elif step.kind == PROMPT:
            self._aloud.prompt(step.text, ready)
        else:
            done = self._done
            self._aloud.item(
                step.text, done.item_language, done.aloud.makes_sounds, ready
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
            return
        if clip is not None and self._play(str(clip)):
            return
        self._after_audio(take)

    def _result(self, outcome: Outcome) -> str:
        """The verdict "Say the result and the item" says of a take on the items: "Correct"
        for an item, "Incorrect" for another word (``""``: none)."""
        if not self._done.aloud.says_result:
            return ""
        if outcome.move_on and outcome.item:
            return CORRECT
        return INCORRECT if outcome.missed else ""

    def _hold(self, card: Any) -> None:
        """Keep Auto Flip from moving on while an item is said: the card goes after it."""
        self._held = int(card.id)
        self._bridge.hold_auto_flip_answer(self._held)

    def _release(self) -> None:
        """Let Auto Flip time the card again: the item was not said to the end."""
        if self._held is not None:
            self._bridge.release_auto_flip_answer(self._held)
            self._held = None

    def _stop_own_audio(self) -> None:
        """Stop the back's own clip, if one plays."""
        if self._speaking:
            self._speaking = False
            self._bridge.stop_audio()

    def _move_on(self) -> None:
        """The card on the back moves on, as Enter would (the reviewer's default ease)."""
        # Answering the card (or its having gone) ends Auto Flip's hold by itself.
        self._held = None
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
        try:
            self._recorder.start()
        # Boundary: whatever the platform's recorder raises is a message, not a crash.
        except Exception as exc:
            logger.warning("voice_answer: could not record on the back: %s", exc)
            self._failed(exc)
            return
        self._take += 1
        self._card_id = int(card.id)
        try:
            self._turns.listen(
                self._cue.endpointing,
                self._hooks,
                check_input=False,
                deaf_is_lost=False,
            )
        # Boundary: Qt's audio input failing to open is the learner's to know, not a crash.
        except Exception as exc:
            logger.warning("voice_answer: could not listen on the back: %s", exc)
            self._recorder.stop(lambda _data, _error: None)
            self._failed(exc)
            return
        self._phase = LISTENING
        if self._cue.asking and not self._over_audio():
            # Listened for what the prompt asks (asked or skipped by a press): never again here.
            self._asked_on = self._card_id
        label, title = self._cue.prompt(shortcut_label(self._settings.shortcut))
        if heard:
            self._feedback.listening_after(heard, right, title)
        else:
            self._feedback.push(LISTENING, label, title)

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
            self._discard()
            self._failed(reason)

    def _silent(self) -> None:
        """Nothing was said in the window: listen again, quietly, unless idle too long."""
        self._discard()
        self._again()

    def _again(self, heard: str = "", right: bool = False) -> None:
        """Listen once more, or pause once no speech was heard for the idle limit."""
        if not self._idle.again(self._cue.idle_ms):
            self._idle_stop()
        else:
            self._listen(heard, right)

    def _stop(self) -> None:
        """End the take and check what it said."""
        self._stop_listening()
        self._phase = TRANSCRIBING
        take = self._take
        self._feedback.push(TRANSCRIBING, t("Transcribing…", "Đang chép lời…"))
        self._recorder.stop(lambda data, error: self._on_recorded(take, data, error))
        self._bridge.single_shot(STOP_WATCHDOG_MS, lambda: self._stop_watchdog(take))

    def _stop_watchdog(self, take: int) -> None:
        # Still waiting for the recorder itself: it failed silently.
        if (
            take == self._take
            and self._phase == TRANSCRIBING
            and not self._transcribing
        ):
            self._failed(
                t("The recording could not be saved.", "Không lưu được bản ghi âm.")
            )

    def _on_recorded(self, take: int, data: bytes, error: str) -> None:
        if take != self._take:
            return
        if error or not data:
            self._failed(error or t("Nothing was recorded.", "Không ghi âm được gì."))
            return
        hint, language = self._cue.hint, self._cue.language
        try:
            # The card's own speech model: the one its question was heard with, never a swap.
            provider = self._transcriber(
                **self._card.speech_pin(self._bridge.current_card())
            )
        # Boundary: an unknown provider or a config that cannot build it is a message.
        except Exception as exc:
            self._failed(exc)
            return
        self._transcribing = True
        self._bridge.run_in_background(
            lambda: hint.transcribe(provider, data, language=language).transcript,
            lambda heard: self._on_heard(take, heard),
            lambda exc: self._on_transcribe_failed(take, exc),
        )

    def _on_transcribe_failed(self, take: int, exc: Exception) -> None:
        self._transcribing = False
        if take == self._take:
            logger.warning("voice_answer: transcribing on the back failed: %s", exc)
            self._failed(exc)

    def _on_heard(self, take: int, transcript: Any) -> None:
        """The take's words, read by the cue: move on, try again, or stop."""
        self._transcribing = False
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
        outcome = self._cue.outcome(text, short(text))
        logger.info("voice_answer: a take on the back of card %s: %s", card.id, outcome)
        verdict = outcome.clip or self._result(outcome)
        right = outcome.move_on or verdict == CORRECT
        if self._over_audio():
            self._heard_over_audio(card, text, outcome, verdict, right)
            return
        if outcome.message:
            self._bridge.tooltip(outcome.message, 3000)
        said = self._say(verdict)
        # Off "Transcribing…": what was heard, marked, while the result is said; listening
        # again, moving on or stopping then shows what comes next.
        self._feedback.judged(text, right)
        self._go_on(card, outcome, said)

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
        kept = verdict if self._action == DONE else ""
        self._take += 1
        self._phase = WAITING
        self._pending = partial(self._after_over_audio, card, outcome, kept)

    def _after_over_audio(self, card: Any, outcome: Outcome, verdict: str) -> None:
        """The back's audio has ended after a take that ended the listen over it: on as that
        take would have gone, saying ``verdict`` (``""``: nothing) first."""
        if outcome.message:
            self._bridge.tooltip(outcome.message, 3000)
        self._go_on(card, outcome, self._say(verdict))

    def _go_on(self, card: Any, outcome: Outcome, said: bool) -> None:
        """What follows a judged take: move on, the loop over, stop, or listen again (once the
        clip, when ``said``, has played)."""
        if outcome.move_on:
            self._moving_on = True
            # "Correct", then the item's own sound between two pauses, before it moves on.
            self._steps = list(self._done.aloud.after_item(outcome.item))
            if self._steps:
                self._hold(card)
            if said or self._steps:
                self._await_audio(card)  # moves on once the clip has played
            else:
                self._move_on()
        elif outcome.then_done:
            self._switch_to_done(card, said, outcome.then_word)
        elif outcome.stop:
            # The tries ran out: the card waits; a press says it again, the tries anew.
            self._started = False
            self._ready_for = None
            self._reset()
            self._feedback.push(IDLE, "", self._feedback.idle_state().title)
        elif said:
            self._await_audio(card)  # listens again once the clip has played
        else:
            self._listen_again(card)

    def _listen_again(self, card: Any) -> None:
        """After a take that did not move on, with no clip said: asked aloud first when the
        card asks and has not asked on this back yet, else at once."""
        if self._cue.asking and not self._has_asked(int(card.id)):
            self._await_audio(card)
        else:
            self._again()

    def _switch_to_done(self, card: Any, said: bool, word: str) -> None:
        """Saying it again is over and nothing moves on by itself: ``word`` ("done", or "next"
        when the tries ran out) is listened for from now on, once the clip has played (by itself
        in Auto; in Manual from the next press).
        """
        self._action = DONE
        self._cue = self._done.saying(word)
        self._warm()
        if not self._done.hands_free:
            self._started = False
            self._reset()
            self._feedback.push(IDLE, "", self._feedback.idle_state().title)
            return
        if said:
            self._await_audio(card)
        else:
            self._listen_again(card)

    def _say(self, verdict: str) -> bool:
        """Say ``verdict``'s clip (whether one is playing now; ``""``: none)."""
        if self._clips is None or not verdict:
            return False
        try:
            clip = self._clips.pick(verdict)
        except KeyError as exc:
            logger.warning("voice_answer: could not say %s: %s", verdict, exc)
            return False
        return self._play(str(clip))

    def _play(self, path: str) -> bool:
        """Play one of the back's own clips (whether it is playing now)."""
        try:
            self._bridge.play_file(path)
        # Boundary: a clip that cannot be played is no reason to stop moving on.
        except OSError as exc:
            logger.warning("voice_answer: could not play %s: %s", path, exc)
            return False
        self._speaking = True
        return True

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

    def _discard(self) -> None:
        """Close the listen and drop the recording."""
        self._stop_listening()
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)

    def _stop_listening(self) -> None:
        if self._listener.listening:
            logger.info("voice_answer: back listen ended: %s", self._listener.summary())
        self._turns.cancel()

    def _abandon(self) -> None:
        """End the take, if any: drop it, what was still to be said, and its late results."""
        if self._phase in (LISTENING, RECORDING):
            self._discard()
        self._take += 1
        self._release()
        self._reset()

    def _reset(self) -> None:
        self._phase = IDLE
        self._pending = None
        self._transcribing = False
        self._card_id = None
        self._steps = []
        self._making = None
        self._speaking = False
