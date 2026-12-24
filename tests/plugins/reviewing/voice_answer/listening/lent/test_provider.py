"""Voice Answer as the core seam's provider (ADR-124): one turn at a time, its own takes
dropped first, the grade bands of the card, whether it answers a card itself, and its service.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.turn import SPEECH_STARTED, TURN_ENDED
from omnia.core.reviewer.spoken_answer import ExpectedAnswer, SpokenAnswers
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.lent import LentAnswers
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from tests.plugins.reviewing.voice_answer.listening.lent.test_turn import FakeQueue
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    NOTE_TYPE_ID,
    FakeBridge,
    FakeListener,
    FakeRecorder,
    FakeSTT,
    scoped,
    scoped_section,
)

SETTINGS = VoiceAnswerSettings(language="en")


def _provider(section=None, *, dropped=None):
    bridge = FakeBridge()
    listener = FakeListener()
    queue = FakeQueue()
    queue.hold = True
    provider = LentAnswers(
        reader=CardReader(SETTINGS, bridge, scoped(section or {})),
        scoped=scoped(section or {}),
        bridge=bridge,
        recorder=FakeRecorder(),
        listener=listener,
        transcriber=lambda **_pin: FakeSTT("sturdy"),
        checker=AnswerChecker(SETTINGS, embedder=lambda: None, llm=lambda: None),
        clips=None,
        before=lambda: dropped.append("own take") if dropped is not None else None,
        queue=queue,  # type: ignore[arg-type]
        note_type_id=lambda name: NOTE_TYPE_ID if name == "Interview" else None,
    )
    provider.listener = listener  # type: ignore[attr-defined]  # the tests' handle
    return provider, bridge, queue


def _say(provider) -> None:
    """The learner speaks once, to whichever turn is listening."""
    provider.listener.emit(SPEECH_STARTED, 300)
    provider.listener.emit(TURN_ENDED, 900)


class TestAsking:
    def test_each_ask_drops_voice_answers_own_take_and_the_turn_before(self):
        dropped: list[str] = []
        provider, bridge, queue = _provider(dropped=dropped)
        first: list = []

        second: list = []
        provider.ask(bridge.card, ExpectedAnswer("sturdy", ("a.mp3",)), first.append)
        provider.ask(bridge.card, ExpectedAnswer("weak", ("b.mp3",)), second.append)
        queue.finish()
        _say(provider)

        assert dropped == ["own take", "own take"]
        assert queue.said == [("a.mp3",), ("b.mp3",)]
        # The first turn was dropped: its prompt ending starts no listening, and what is
        # said answers the second turn only.
        assert provider.listener.starts == 1
        assert first == [] and len(second) == 1

    def test_cancel_drops_the_turn(self):
        provider, bridge, queue = _provider()
        heard: list = []
        provider.ask(bridge.card, ExpectedAnswer("sturdy"), heard.append)

        provider.cancel()
        queue.finish()

        # Its prompt ending starts no listening, so nothing it could hear answers it.
        assert provider.listener.starts == 0
        assert heard == []


class TestGrading:
    def test_the_bands_are_the_cards_own(self):
        section = scoped_section(
            note_type={"hard_from": 0.4, "good_from": 0.6, "easy_from": 0.9}
        )
        provider, bridge, _queue = _provider(section)

        assert [provider.ease_for(bridge.card, s) for s in (0.3, 0.5, 0.7, 0.95)] == [
            1,
            2,
            3,
            4,
        ]
        assert "60%" in provider.bands(bridge.card)


class TestWhetherItAnswersACard:
    def test_the_switch_is_read_card_then_note_type(self):
        section = scoped_section(
            note_type={},
            cards={"mean2word": {}},
            switches={"": False, "mean2word": True},
        )
        provider, _bridge, _queue = _provider(section)

        assert provider.answers_card("Interview", "wordweb") is False
        assert provider.answers_card("Interview", "mean2word") is True

    def test_a_scope_switched_off_keeps_its_settings_and_is_still_lent(self):
        # The card is lent precisely while Voice Answer itself is off for it.
        section = scoped_section(note_type={"good_from": 0.6}, switches={"": False})
        provider, bridge, queue = _provider(section)
        heard: list = []

        provider.ask(bridge.card, ExpectedAnswer("sturdy", ("a.mp3",)), heard.append)
        queue.finish()

        assert provider.answers_card("Interview", "wordweb") is False
        assert queue.said == [("a.mp3",)]
        assert "60%" in provider.bands(bridge.card)

    def test_its_own_switch_on_a_note_type_with_nothing_of_its_own(self):
        provider, _bridge, _queue = _provider()

        assert provider.answers_card("Interview", "wordweb") is True

    def test_a_note_type_the_collection_lacks_is_not_answered(self):
        provider, _bridge, _queue = _provider()

        assert provider.answers_card("Elsewhere", "wordweb") is False


class TestTheService:
    def test_published_it_is_found_and_withdrawn_it_is_gone(self):
        provider, _bridge, _queue = _provider()

        provider.publish()
        assert SpokenAnswers.lookup() is provider
        provider.withdraw()
        assert SpokenAnswers.lookup() is None


class TestWhileSomethingIsRead:
    def _resting(self):
        provider, bridge, queue = _provider()
        reading = {"on": False}
        provider._resting = lambda _card: reading["on"]
        return provider, bridge, queue, reading

    def test_a_turn_still_listening_is_asked_again_after(self):
        provider, bridge, queue, reading = self._resting()
        heard: list = []
        provider.ask(bridge.card, ExpectedAnswer("sturdy", ("a.mp3",)), heard.append)
        queue.finish()

        reading["on"] = True
        provider.rest()
        _say(provider)
        assert heard == []

        reading["on"] = False
        provider.resume()
        queue.finish()
        _say(provider)
        assert queue.said == [("a.mp3",), ("a.mp3",)]
        assert len(heard) == 1 and heard[0].right

    def test_one_asked_meanwhile_waits(self):
        provider, bridge, queue, reading = self._resting()
        reading["on"] = True

        provider.ask(bridge.card, ExpectedAnswer("sturdy", ("a.mp3",)), print)
        assert queue.said == []

        reading["on"] = False
        provider.resume()
        assert queue.said == [("a.mp3",)]

    def test_an_answer_already_heard_is_kept(self):
        provider, bridge, queue, _reading = self._resting()
        heard: list = []
        bridge.defer = True
        provider.ask(bridge.card, ExpectedAnswer("sturdy"), heard.append)
        queue.finish()
        provider.listener.emit(SPEECH_STARTED, 300)
        provider.listener.emit(TURN_ENDED, 900)

        provider.rest()
        provider.resume()
        op, succeeded, _failed = bridge.deferred.pop()
        succeeded(op())

        assert provider.listener.starts == 1 and len(heard) == 1

    def test_one_cancelled_meanwhile_is_never_asked(self):
        provider, bridge, queue, reading = self._resting()
        reading["on"] = True
        provider.ask(bridge.card, ExpectedAnswer("sturdy", ("a.mp3",)), print)

        provider.cancel()
        provider.resume()

        assert queue.said == []
