"""AI: a loud frame is voice while the model hears speech; Robust whenever it cannot be asked."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity import ModelGate, VoiceScore
from omnia.core.intelligence.speech.listening.activity.neural.model_gate import (
    PATIENCE_MS,
    START_PATIENCE_MS,
)
from omnia.core.intelligence.speech.listening.endpointing import (
    NEURAL,
    Endpointing,
    NoiseHandling,
)
from omnia.core.intelligence.speech.listening.features import FrameFeatures
from omnia.core.intelligence.speech.listening.turn import NO_SPEECH, TurnDetector
from tests.core.intelligence.speech.listening.activity.neural.fakes import FakeDetector

ROOM = -60.0
LOUD = -22.0


def _frame(level: float = LOUD) -> FrameFeatures:
    return FrameFeatures(level, samples=(0.1, -0.1) * 160, sample_rate=16000)


def _gate(detector: FakeDetector | None) -> ModelGate:
    return ModelGate.build(
        Endpointing(noise=NoiseHandling(mode=NEURAL, detector=detector))
    )


def _judge(gate: ModelGate, count: int, *, holding=True, level=LOUD) -> list[bool]:
    """What the gate says of each frame, in the order it hands them out."""
    return [
        gate.voiced(frame, ROOM, holding=holding)
        for _ in range(count)
        for frame in gate.judged(_frame(level))
    ]


class TestTheModel:
    def test_a_frame_waits_until_the_model_has_judged_its_windows(self):
        gate = _gate(FakeDetector())

        handed = [len(list(gate.judged(_frame()))) for _ in range(7)]

        # 20 ms frames, 32 ms windows: none is judged before the first window is whole.
        assert handed[0] == 0
        assert sum(handed) == 6

    def test_speech_is_voice_and_a_loud_sound_that_is_not_is_none(self):
        assert all(_judge(_gate(FakeDetector(lambda _n: 0.9)), 30))
        assert not any(_judge(_gate(FakeDetector(lambda _n: 0.1)), 30))

    def test_a_quiet_frame_is_never_voice(self):
        assert not any(_judge(_gate(FakeDetector()), 30, level=-64.0))

    def test_a_soft_word_over_the_microphones_own_hiss_is_voice(self):
        """A few decibels above the room: loudness alone would miss it."""
        hiss, word = -50.0, -46.0
        heard = _gate(FakeDetector())
        frames = [f for _ in range(30) for f in heard.judged(_frame(word))]

        assert all(heard.voiced(frame, hiss, holding=False) for frame in frames)
        assert heard.start_db(hiss) < word

    def test_a_word_said_softer_than_the_last_one_is_voice(self):
        """Said again 5 dB softer, it falls under the level loudness alone would need."""
        gate = _gate(FakeDetector())

        assert all(_judge(gate, 30, holding=False, level=-57.0))
        assert not any(
            _judge(_gate(FakeDetector(lambda _n: 0.1)), 30, holding=False, level=-57.0)
        )

    def test_without_the_model_a_voice_stands_out_from_the_room(self):
        assert _gate(None).start_db(-50.0) > -46.0

    def test_speech_goes_on_a_little_less_sure_than_it_starts(self):
        def said(holding):
            return _judge(_gate(FakeDetector(lambda _n: 0.4)), 30, holding=holding)

        assert all(said(True)) and not any(said(False))

    def test_each_verdict_is_laid_over_its_own_audio(self):
        # Speech in window 10 (320 to 352 ms) alone, answered 5 windows late.
        said = _judge(_gate(FakeDetector(lambda n: 0.9 * (n == 10), behind=5)), 60)

        assert [i for i, voiced in enumerate(said) if voiced] == [16, 17]

    def test_a_loud_word_is_speech_before_the_room_is_measured(self):
        def knows(says, level=LOUD):
            gate = _gate(FakeDetector(lambda _n: says))
            return [
                gate.knows_speech(f)
                for _ in range(9)
                for f in gate.judged(_frame(level))
            ]

        assert all(knows(0.9)) and not any(knows(0.3)) and not any(knows(0.9, -70.0))

    def test_loudness_the_model_heard_is_not_trusted_on_its_own(self):
        assert _gate(FakeDetector()).trusts_loudness is False


class TestWithoutTheModel:
    def _is_robust(self, gate: ModelGate, frames: int) -> None:
        robust = VoiceScore.build(Endpointing())
        assert [gate.voiced(f, ROOM, holding=True) for f in gate.judged(_frame())] == [
            robust.voiced(_frame(), ROOM, holding=True) for _ in range(frames)
        ]

    def test_no_model_listens_as_robust_at_once(self):
        gate = _gate(None)

        self._is_robust(gate, 1)
        assert gate.fell_back and gate.trusts_loudness

    def test_one_that_never_answers_is_given_up_and_no_frame_is_lost(self):
        detector = FakeDetector()
        gate = _gate(detector)
        waits = START_PATIENCE_MS // 20
        for at in range(waits):
            if at == 0:
                handed = list(gate.judged(_frame()))
                detector.tracks[0].ready = False
            else:
                handed = list(gate.judged(_frame()))
            assert handed == []
        assert gate.fell_back == ""

        self._is_robust(gate, waits + 1)
        assert "in time" in gate.fell_back
        assert detector.tracks[0].closed

    def test_a_cold_model_catches_up_with_all_that_waited(self):
        detector = FakeDetector()
        gate = _gate(detector)
        list(gate.judged(_frame()))
        detector.tracks[0].ready = False
        for _ in range(99):
            assert list(gate.judged(_frame())) == []

        detector.tracks[0].ready = True

        assert len(list(gate.judged(_frame()))) >= 99
        assert gate.fell_back == ""

    def test_a_cold_model_working_through_its_backlog_is_not_given_up(self):
        detector = FakeDetector()
        gate = _gate(detector)
        list(gate.judged(_frame()))
        track = detector.tracks[0]
        track.ready = False
        for _ in range(99):
            list(gate.judged(_frame()))
        # It answers, first about the oldest audio only: still 2 s behind.
        track.ready, track._behind = True, 60

        handed = []
        for _ in range(20):
            track._behind = max(0, track._behind - 5)
            handed += gate.judged(_frame())

        assert gate.fell_back == "" and len(handed) >= 118

    def test_a_stream_that_breaks_leaves_the_rest_to_robust(self):
        detector = FakeDetector()
        gate = _gate(detector)
        read = len(_judge(gate, 30))

        detector.tracks[0].broken = "it stopped"

        self._is_robust(gate, 31 - read)
        assert gate.fell_back == "it stopped"

    def test_one_that_falls_behind_is_given_up(self):
        detector = FakeDetector()
        gate = _gate(detector)
        _judge(gate, 30)
        detector.tracks[0]._behind = 10**6
        detector.tracks[0].__class__ = type(
            "Stuck", (type(detector.tracks[0]),), {"probabilities": [0.9] * 5}
        )

        _judge(gate, PATIENCE_MS // 20 + 2)

        assert "in time" in gate.fell_back

    def test_closing_it_closes_the_model(self):
        detector = FakeDetector()
        gate = _gate(detector)
        gate.close()
        list(gate.judged(_frame()))

        gate.close()

        assert detector.tracks[0].closed == 1


class TestAListenWhoseModelStops:
    def test_a_click_in_a_quiet_room_is_still_no_speech(self):
        """Room frames that reached the model's own low start level say nothing once loudness
        decides: they must not add up to a loud take."""
        detector = FakeDetector(lambda _n: 0.05)
        turn = TurnDetector(
            Endpointing(
                start_timeout_ms=6000,
                noise=NoiseHandling(mode=NEURAL, detector=detector),
            )
        )
        events = []
        for at in range(0, 6100, 20):
            if at == 3500 and detector.tracks:
                detector.tracks[0].broken = "it stopped"
            click = 4000 <= at < 4100
            events += turn.hear(_frame(-20.0 if click else -42.0))

        assert [event.kind for event in events] == [NO_SPEECH]
