"""Hands-free review, end to end: Auto Flip in Auto mode with Voice Answer in Auto mode.

Both real plugins, on one ease pipeline, over a faked Anki: the reviewer flips and grades
through the same calls Anki's would, and every hook fires as Anki fires it. Only the microphone
(the listener and Anki's recorder) and the speech provider are fakes. The learner never
presses a key: they speak (or not), and each card is listened to, transcribed, turned over,
graded and followed by the next. On the back, saying "done" moves on as Enter would.
"""

from __future__ import annotations

import logging
import types

import aqt
import pytest

from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.bottom_bar import BottomBar
from omnia.core.reviewer.ease_pipeline import EasePipeline
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin
from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.hands_free import MAX_SILENT_RETRIES
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    SETTLE_MS,
    FakeCard,
    FakeListener,
    FakeRecorder,
    FakeSTT,
)

#: Auto Flip's delays (ms); the answer side is graded after it.
ANSWER_DELAY_MS = 3000


class _Timer:
    def __init__(self, ms, callback) -> None:
        self.ms, self.callback, self.stopped = ms, callback, False

    def stop(self) -> None:
        self.stopped = True

    def deleteLater(self) -> None:
        """Let go once fired (``anki_compat.run_after``); nothing to free here."""


class _Review:
    """Anki's reviewer, as far as both plugins reach it: show, flip, grade, next card."""

    def __init__(self, hooks, ease: EasePipeline, cards: list) -> None:
        self.hooks = hooks
        self.ease = ease
        self.queue = list(cards)
        self.state = "question"
        self.card = None
        self.timers: list[_Timer] = []
        self.graded: list[tuple[int, int]] = []  # (card id, final ease)
        self.web = types.SimpleNamespace(eval=lambda _js: None)

    # --- what the plugins call (through anki_compat) ----------------------------------------
    def _showAnswer(self) -> None:
        self.state = "answer"
        self.hooks.reviewer_will_play_answer_sounds.fire(self.card, [])
        self.hooks.reviewer_did_show_answer.fire(self.card)

    def _defaultEase(self) -> int:
        """What Enter / Space grade the back with: Good."""
        return 3

    def _answerCard(self, ease: int) -> None:
        # The ease pipeline wraps Anki's _answerCard: every transformer has its say.
        self.hooks.reviewer_will_answer_card.fire((True, ease), self, self.card)
        final = self.ease.decide(self.card, ease, ease_max=4).final
        self.graded.append((int(self.card.id), final))
        self.next()

    # --- the test's side ---------------------------------------------------------------------
    def next(self) -> None:
        """Show the next card's question, as Anki does (sounds, then shown)."""
        if not self.queue:
            self.card = None
            return
        self.card, self.state = self.queue.pop(0), "question"
        self.hooks.reviewer_will_play_question_sounds.fire(self.card, [])
        self.hooks.reviewer_did_show_question.fire(self.card)

    def timer(self, ms, callback, _repeat=False, *, parent=None) -> _Timer:
        handle = _Timer(ms, callback)
        self.timers.append(handle)
        return handle

    def fire(self, ms: int) -> None:
        """Run every live timer set for ``ms`` (once each); there must be one."""
        due = [t for t in self.timers if t.ms == ms and not t.stopped]
        assert due, f"no live {ms} ms timer to fire"
        for handle in due:
            handle.stopped = True
            handle.callback()

    def live(self, ms: int) -> bool:
        return any(t.ms == ms and not t.stopped for t in self.timers)


@pytest.fixture
def review(request, monkeypatch, gui_hooks, tmp_path):
    ease = EasePipeline()
    cards = [
        FakeCard(1),
        FakeCard(2),
        FakeCard(3),
    ]
    rev = _Review(gui_hooks, ease, cards)
    menu = types.SimpleNamespace(
        addAction=lambda _a: None, removeAction=lambda _a: None
    )
    mw = types.SimpleNamespace(
        reviewer=rev,
        form=types.SimpleNamespace(menuTools=menu),
        progress=types.SimpleNamespace(
            timer=rev.timer,
            single_shot=lambda ms, cb: rev.timer(ms, cb),
        ),
        taskman=types.SimpleNamespace(run_on_main=lambda cb: cb()),
    )
    monkeypatch.setattr(aqt, "mw", mw)
    aqt.sound.av_player._enqueued = []
    monkeypatch.setattr(
        "omnia.plugins.reviewing.voice_answer.MicRecorder", FakeRecorder
    )
    listener = FakeListener()
    monkeypatch.setattr(
        "omnia.plugins.reviewing.voice_answer.TurnListener", lambda *_a, **_k: listener
    )
    stt = FakeSTT(text="It will pay off.")

    web = WebInjector()
    reading = ReadingPause()
    auto_flip = AutoFlipPlugin()
    auto_flip.id = "auto_flip"
    flip_ctx = types.SimpleNamespace(
        reading=reading,
        ease=ease,
        web=web,
        settings=AutoFlipSettings(
            delay_question_seconds=3,
            delay_answer_seconds=ANSWER_DELAY_MS / 1000,
            wait_for_audio=False,
            show_timer=False,
        ),
    )
    voice = VoiceAnswerPlugin()
    voice.id = "voice_answer"
    voice_ctx = types.SimpleNamespace(
        plugin_id="voice_answer",
        settings=VoiceAnswerSettings(
            mode="auto", grade_from_coverage=True, **getattr(request, "param", {})
        ),
        log=logging.getLogger("omnia.test"),
        ease=ease,
        web=web,
        bar=BottomBar(web),
        voice=VoiceInput(web),
        answers=AnswerEvents(web),
        reading=reading,
        providers=types.SimpleNamespace(
            stt=lambda **_k: stt, embedder=lambda: None, llm=lambda: None
        ),
        paths=types.SimpleNamespace(user_files_dir=tmp_path),
    )
    auto_flip.on_enable(flip_ctx)
    voice.on_enable(voice_ctx)
    auto_flip._on_toggle(True)  # Ctrl+J: Auto Flip runs
    yield types.SimpleNamespace(
        rev=rev, listener=listener, stt=stt, voice=voice, reading=reading
    )
    voice.on_disable(voice_ctx)
    auto_flip.on_disable(flip_ctx)


def _phase(space) -> str:
    return space.voice._controller.phase


class TestHandsFreeReview:
    def test_cards_are_listened_to_answered_graded_and_followed_without_a_key(
        self, review
    ):
        rev, listener = review.rev, review.listener

        # Card 1: the question is shown and Voice Answer waits for its audio; Auto Flip's
        # question timer is held, so the card is not turned over while it is being answered.
        rev.next()
        assert _phase(review) == "waiting"
        assert not rev.live(3000)

        rev.fire(SETTLE_MS)
        assert _phase(review) == "listening"

        listener.emit(SPEECH_STARTED, 400)
        listener.emit(TURN_ENDED, 2600)
        # Transcribed, checked ("pay off": 1 of 2 key phrases) and turned over by Voice Answer;
        # Auto Flip now times the answer side, as it always does.
        assert rev.state == "answer"
        assert rev.live(ANSWER_DELAY_MS)

        rev.fire(ANSWER_DELAY_MS)
        # Graded from what was said (Hard), not Auto Flip's Good; card 2 is up and listened for.
        assert rev.graded == [(1, 2)]
        assert rev.card.id == 2 and _phase(review) == "waiting"
        assert not rev.live(3000)

        # Card 2: nothing said within the start timeout listens again 3 s later, three times
        # (ADR-117); still nothing is an empty answer, graded Again.
        rev.fire(SETTLE_MS)
        for _ in range(MAX_SILENT_RETRIES):
            listener.emit(NO_SPEECH, 6000)
            assert rev.state == "question" and _phase(review) == "waiting"
            rev.fire(3000)
            assert _phase(review) == "listening"
        listener.emit(NO_SPEECH, 6000)
        assert rev.state == "answer"
        rev.fire(ANSWER_DELAY_MS)

        assert rev.graded == [(1, 2), (2, 1)]
        assert len(review.stt.calls) == 1  # the silence never reached the provider
        assert rev.card.id == 3 and _phase(review) == "waiting"

    def test_esc_hands_the_card_back_and_auto_flip_still_waits_for_it(self, review):
        rev = review.rev
        rev.next()
        rev.fire(SETTLE_MS)

        review.voice._controller.cancel()  # Esc
        # The question stays held: nothing turns it over while the learner answers by hand.
        assert _phase(review) == "idle" and not rev.live(3000)

        rev._showAnswer()  # the learner flips it
        rev.fire(ANSWER_DELAY_MS)
        # Nothing was said, so nothing measured: Auto Flip's own Good stands.
        assert rev.graded == [(1, 3)]


class TestReadingOverTheCard:
    def test_neither_moves_the_card_until_it_is_closed(self, review):
        rev, listener = review.rev, review.listener
        rev.next()
        rev.fire(SETTLE_MS)

        review.reading.hold("panel", 1)
        assert _phase(review) == "idle" and not rev.live(3000)

        review.reading.release("panel")
        assert _phase(review) == "waiting"
        rev.fire(SETTLE_MS)
        listener.emit(SPEECH_STARTED, 400)
        listener.emit(TURN_ENDED, 2600)
        assert rev.state == "answer"

        review.reading.hold("panel", 1)
        assert not rev.live(ANSWER_DELAY_MS)
        review.reading.release("panel")
        rev.fire(ANSWER_DELAY_MS)
        assert rev.graded == [(1, 2)] and _phase(review) == "waiting"


#: Voice Answer listening for "done" on the back too (its own "Start listening after").
_DONE = {"done_enabled": True}


@pytest.mark.parametrize("review", [_DONE], indirect=True)
class TestSayingDone:
    def test_done_moves_on_and_the_spoken_grade_still_counts(self, review):
        rev, listener = review.rev, review.listener
        rev.next()
        rev.fire(SETTLE_MS)
        listener.emit(SPEECH_STARTED, 400)
        listener.emit(TURN_ENDED, 2600)
        assert rev.state == "answer" and review.voice._done.phase == "waiting"

        rev.fire(SETTLE_MS)  # the back's audio is over: listening for "done"
        assert review.voice._done.phase == "listening"
        review.stt.text = "Done."
        listener.emit(SPEECH_STARTED, 300)
        listener.emit(TURN_ENDED, 900)

        # Enter's Good, replaced by the measured spoken grade (Hard), before Auto Flip's timer.
        assert rev.graded == [(1, 2)]
        assert rev.card.id == 2 and _phase(review) == "waiting"

    def test_done_grades_nothing_itself(self, review):
        rev, listener = review.rev, review.listener
        rev.next()
        review.voice._controller.cancel()  # Esc: the question is answered by hand
        rev._showAnswer()
        rev.fire(SETTLE_MS)
        review.stt.text = "done"

        listener.emit(SPEECH_STARTED, 300)
        listener.emit(TURN_ENDED, 900)

        # Nothing measured on the question, and the "done" take is no answer: Good stands.
        assert rev.graded == [(1, 3)]
        assert review.voice._controller.result_for(FakeCard(1)) is None

    def test_the_back_listens_again_once_what_was_read_is_closed(self, review):
        rev = review.rev
        rev.next()
        review.voice._controller.cancel()

        review.reading.hold("panel", 1)
        rev._showAnswer()  # turned over with the panel open: nothing listens yet
        assert review.voice._done.phase == "idle"

        review.reading.release("panel")
        rev.fire(SETTLE_MS)
        assert review.voice._done.phase == "listening"

    def test_auto_flip_answering_first_cancels_listening(self, review):
        rev = review.rev
        rev.next()
        review.voice._controller.cancel()
        rev._showAnswer()
        rev.fire(SETTLE_MS)
        assert review.voice._done.phase == "listening"

        rev.fire(ANSWER_DELAY_MS)

        assert rev.graded == [(1, 3)]
        assert review.voice._done.phase == "idle"


#: The verdict's clips the reviewer was asked to play (Anki's player's ``play_file``).
@pytest.fixture
def played(monkeypatch):
    clips: list[str] = []
    monkeypatch.setattr(aqt.sound.av_player, "play_file", clips.append, raising=False)
    return clips


def _clip_plays(gui_hooks) -> None:
    """Anki's player starts the clip and ends it, as its hooks say."""
    gui_hooks.av_player_will_play.fire(object())
    gui_hooks.av_player_did_end_playing.fire(object())


def _answer(review, text: str) -> None:
    """The learner answers the question aloud: listened to, transcribed, turned over."""
    review.rev.next()
    review.rev.fire(SETTLE_MS)
    review.stt.text = text
    review.listener.emit(SPEECH_STARTED, 400)
    review.listener.emit(TURN_ENDED, 2600)
    assert review.rev.state == "answer"


#: Every key phrase said: the spoken verdict is "Correct".
_RIGHT = "It will pay off in the long run."
#: One key phrase of two: "Not quite", graded Hard.
_WRONG = "It will pay off."


@pytest.mark.parametrize("review", [{"move_on_when_right": True}], indirect=True)
class TestMovingOnWhenItWasRight:
    def test_right_moves_on_at_once_with_the_measured_grade(self, review):
        from omnia.plugins.reviewing.voice_answer.listening.moving_on import (
            MEDIA_GRACE_MS,
        )

        _answer(review, _RIGHT)
        assert review.voice._done.action == "move_on"

        review.rev.fire(MEDIA_GRACE_MS)  # nothing plays on the back: on at once

        ((card, grade),) = review.rev.graded
        # Every key phrase said at once: the spoken score earns Easy, not Enter's Good.
        assert (card, grade) == (1, 4)
        assert not review.rev.live(ANSWER_DELAY_MS)  # Auto Flip stood down
        assert review.rev.card.id == 2

    def test_wrong_waits_for_a_key_or_auto_flip(self, review):
        _answer(review, _WRONG)
        assert review.voice._done.action == "wait"

        review.rev.fire(ANSWER_DELAY_MS)  # Auto Flip moves on

        assert review.rev.graded == [(1, 2)]


@pytest.mark.parametrize(
    "review",
    [{"say_again_when_wrong": True, "move_on_when_right": True}],
    indirect=True,
)
class TestSayingItAgainWhenItWasWrong:
    def test_a_match_says_correct_moves_on_and_the_first_grade_stands(
        self, review, played, gui_hooks
    ):
        from omnia.plugins.reviewing.voice_answer.listening.moving_on import (
            MEDIA_GRACE_MS,
        )

        _answer(review, _WRONG)
        review.rev.fire(SETTLE_MS)  # the back's "Start listening after"
        assert review.voice._done.phase == "listening"

        review.stt.text = _RIGHT
        review.listener.emit(SPEECH_STARTED, 300)
        review.listener.emit(TURN_ENDED, 2000)
        assert len(played) == 1 and review.rev.graded == []
        _clip_plays(gui_hooks)
        review.rev.fire(MEDIA_GRACE_MS)

        # The first answer's Hard: a retry is practice, never a grade.
        assert review.rev.graded == [(1, 2)]
        assert review.rev.card.id == 2

    def test_auto_flip_moving_on_first_stops_the_loop(self, review, played):
        _answer(review, _WRONG)
        review.rev.fire(SETTLE_MS)
        assert review.voice._done.phase == "listening"

        review.rev.fire(ANSWER_DELAY_MS)  # Auto Flip's answer timer: no pause, it wins

        assert review.rev.graded == [(1, 2)]
        assert review.voice._done.phase == "idle" and played == []
