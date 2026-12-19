"""A spoken answer to a card whose page declared what answers it: the page answers the card."""

from __future__ import annotations

import json

from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.core.reviewer.voice_input import CHOICE, ORDER, TEXT, Expectation
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.controller import VoiceController
from omnia.plugins.reviewing.voice_answer.listening.hands_free import (
    MAX_RETRIES,
    HandsFreeController,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.panel.view import (
    ERROR,
    IDLE,
    LISTENING,
    NO_ANSWER,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    SETTLE_MS,
    FakeBridge,
    FakeGate,
    FakeListener,
    FakeRecorder,
    FakeSTT,
    FakeVoiceInput,
    scoped,
    scoped_section,
)

OPTIONS = ("Paris", "Rome", "Madrid")


def _manual(stt_text="number two", ignore_speech_case=True, **bridge):
    bridge = FakeBridge(**bridge)
    voice = FakeVoiceInput()
    settings = VoiceAnswerSettings(ignore_speech_case=ignore_speech_case)
    controller = VoiceController(
        settings,
        bridge=bridge,
        recorder=FakeRecorder(),
        transcriber=lambda: FakeSTT(text=stt_text),
        checker=AnswerChecker(settings, embedder=lambda: None, llm=lambda: None),
        voice_input=voice,
    )
    return controller, bridge, voice


def _states(bridge):
    return [
        js.split('"phase": "', 1)[1].split('"', 1)[0]
        for js in bridge.evals
        if '"phase": "' in js
    ]


class TestThePageAnswersIt:
    def test_a_named_option_is_left_to_the_page(self):
        controller, bridge, voice = _manual()
        voice.expect(7, Expectation(CHOICE, OPTIONS))

        controller.toggle()
        controller.toggle()

        assert voice.published == [(7, "number two", "en")]
        # The page picks and grades it: no panel, no flip, nothing kept to grade here.
        assert bridge.answers_shown == 0
        assert controller.result_for(bridge.card) is None
        assert _states(bridge)[-1] == IDLE

    def test_its_back_says_what_was_heard_for_the_check_to_sit_under(self):
        controller, bridge, voice = _manual()
        voice.expect(7, Expectation(CHOICE, OPTIONS))
        controller.toggle()
        controller.toggle()

        js = controller.answer_js(bridge.card)
        assert "omnia-voice-heard" in js and json.dumps("number two") in js
        controller.on_question(bridge.card)  # the next question forgets it
        assert "omnia-voice-heard" not in controller.answer_js(bridge.card)

    def test_a_card_that_declared_nothing_is_answered_as_before(self):
        controller, bridge, voice = _manual(stt_text="It will pay off")

        controller.toggle()
        controller.toggle()

        assert voice.published == [(7, "It will pay off", "en")]
        assert bridge.answers_shown == 1
        assert controller.result_for(bridge.card).transcript == "It will pay off"

    def test_nothing_is_published_on_the_answer_side(self):
        controller, _bridge, voice = _manual(side="answer")

        controller.toggle()
        controller.toggle()

        assert voice.published == []

    def test_words_that_name_no_option_say_how_to_answer(self):
        controller, bridge, voice = _manual(stt_text="banana")
        voice.expect(7, Expectation(CHOICE, OPTIONS))

        controller.toggle()
        controller.toggle()

        assert _states(bridge)[-1] == ERROR
        assert bridge.tooltips[-1].startswith("Didn't catch which one")
        # What was heard is shown: the learner can tell a mis-heard word from a wrong one.
        assert bridge.tooltips[-1].endswith("Heard: “banana”.")

    def test_an_order_with_a_line_missing_says_to_say_them_all(self):
        controller, bridge, voice = _manual(stt_text="three one")
        voice.expect(7, Expectation(ORDER, OPTIONS))

        controller.toggle()
        controller.toggle()

        assert bridge.tooltips[-1].startswith("Say every line's number, in order")


class TestTheTypingBox:
    def test_a_spoken_number_is_typed_the_way_the_card_writes_it(self):
        controller, bridge, _voice = _manual(stt_text="zero point two five", box=True)
        bridge.expected_typed = "0.25"

        controller.toggle()
        controller.toggle()

        assert '("0.25", true)' in bridge.evals[-1]

    def test_words_take_the_cards_capitals_and_lose_the_speech_models_mark(self):
        controller, bridge, _voice = _manual(stt_text="Knitting needle.", box=True)
        bridge.expected_typed = "knitting needle"

        controller.toggle()
        controller.toggle()

        assert '("knitting needle", true)' in bridge.evals[-1]

    def test_with_the_setting_off_words_are_typed_as_said(self):
        controller, bridge, _voice = _manual(
            stt_text="Der Hund", box=True, ignore_speech_case=False
        )
        bridge.expected_typed = "der Hund"

        controller.toggle()
        controller.toggle()

        assert '("Der Hund", true)' in bridge.evals[-1]


def _hands_free(stt_text="banana"):
    bridge = FakeBridge()
    voice = FakeVoiceInput()
    listener = FakeListener()
    # Stopping at the first silence: the page's own asking again is what these tests follow.
    settings = VoiceAnswerSettings(mode="auto", listen_again_seconds=0)
    controller = HandsFreeController(
        settings,
        bridge=bridge,
        recorder=FakeRecorder(),
        transcriber=lambda: FakeSTT(text=stt_text),
        checker=AnswerChecker(settings, embedder=lambda: None, llm=lambda: None),
        listener=listener,
        gate=FakeGate(),
        voice_input=voice,
    )
    voice.expect(7, Expectation(CHOICE, OPTIONS))
    controller.on_question(bridge.card)
    bridge.fire_timers(SETTLE_MS)
    return controller, bridge, voice, listener


def _turn(listener):
    listener.emit(SPEECH_STARTED, 400)
    listener.emit(TURN_ENDED, 2000)


class TestHandsFree:
    def test_an_answer_that_names_nothing_is_listened_for_again(self):
        controller, _bridge, _voice, listener = _hands_free()

        _turn(listener)

        assert controller.phase == LISTENING and listener.starts == 2

    def test_it_gives_up_after_a_few_tries(self):
        controller, _bridge, _voice, listener = _hands_free()

        for _ in range(MAX_RETRIES + 1):
            _turn(listener)

        assert controller.phase == IDLE
        assert listener.starts == MAX_RETRIES + 1

    def test_nothing_said_is_the_pages_i_dont_know(self):
        _controller, bridge, voice, listener = _hands_free()

        listener.emit(NO_SPEECH, 6000)

        assert voice.published == [(7, "", "en")]
        assert _states(bridge)[-1] == NO_ANSWER
        assert bridge.answers_shown == 0  # the page shows its own answer


class TestANumberCard:
    def test_a_sentence_with_no_value_asks_for_just_the_value(self):
        from omnia.core.reviewer.voice_input import NUMBER

        controller, bridge, voice = _manual(stt_text="the answer is banana")
        voice.expect(7, Expectation(NUMBER))

        controller.toggle()
        controller.toggle()

        assert _states(bridge)[-1] == ERROR
        assert bridge.tooltips[-1].startswith("Didn't catch a value")


class TestAnAnswerSaidOverSeveralTakes:
    """A page whose text answer closes on a word ("next") keeps each take until it is said."""

    UNTIL = Expectation(TEXT, until=("next", "done"))

    def test_a_take_without_the_word_is_kept_and_says_to_go_on(self):
        controller, bridge, voice = _manual(stt_text="we cache the hot keys")
        voice.expect(7, self.UNTIL)

        controller.toggle()
        controller.toggle()

        assert voice.published == [(7, "we cache the hot keys", "en")]
        assert bridge.answers_shown == 0
        assert _states(bridge)[-1] == IDLE
        assert bridge.tooltips == []  # a partial take is no failure

    def test_hands_free_listens_again_for_as_many_takes_as_it_needs(self):
        controller, _bridge, voice, listener = _hands_free(stt_text="and then the db")
        voice.expect(7, self.UNTIL)

        for _ in range(MAX_RETRIES + 3):
            _turn(listener)

        assert controller.phase == LISTENING
        assert listener.starts == MAX_RETRIES + 4

    def test_the_take_that_closes_a_part_is_followed_by_the_next_part(self):
        controller, _bridge, voice, listener = _hands_free(stt_text="that is it, next")
        voice.expect(7, self.UNTIL)

        _turn(listener)

        assert voice.published[-1] == (7, "that is it, next", "en")
        assert controller.phase == LISTENING and listener.starts == 2

    def test_a_part_is_heard_by_the_note_type_s_own_speech_model(self):
        # Step-through's parts are takes of the card on screen: its own model hears them.
        pins: list[dict] = []
        voice = FakeVoiceInput()
        settings = VoiceAnswerSettings()
        controller = VoiceController(
            settings,
            bridge=FakeBridge(),
            recorder=FakeRecorder(),
            transcriber=lambda **pin: pins.append(pin) or FakeSTT(text="we cache"),
            checker=AnswerChecker(settings, embedder=lambda: None, llm=lambda: None),
            voice_input=voice,
            scoped=scoped(
                scoped_section(
                    {"own_speech_provider": "custom:home", "own_speech_model": "tiny"}
                )
            ),
        )
        voice.expect(7, self.UNTIL)

        controller.toggle()
        controller.toggle()

        assert pins == [{"provider": "custom:home", "model": "tiny", "mode": ""}]
        assert voice.published == [(7, "we cache", "en")]

    def test_silence_is_listened_to_only_a_few_times(self):
        controller, _bridge, voice, listener = _hands_free()
        voice.expect(7, self.UNTIL)

        for _ in range(MAX_RETRIES + 2):
            listener.emit(NO_SPEECH, 6000)

        assert controller.phase == IDLE
        assert listener.starts == MAX_RETRIES + 1


class TestTheLatencyRidesAlong:
    def test_a_hands_free_take_hands_its_latency_to_the_page(self):
        _controller, _bridge, voice, listener = _hands_free(stt_text="number two")

        _turn(listener)

        assert voice.latencies and voice.latencies[-1] is not None
