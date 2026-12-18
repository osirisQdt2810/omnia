"""One turn found in synthetic audio: a pause is not the end, a blip is not a start."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity import EnergyGate
from omnia.core.intelligence.speech.listening.endpointing import (
    HIGH,
    LOW,
    MEDIUM,
    ROBUST,
    Endpointing,
    NoiseHandling,
)
from omnia.core.intelligence.speech.listening.features import FrameLevels, FrameReader
from omnia.core.intelligence.speech.listening.turn import (
    DONE,
    MAX_DURATION,
    NO_SPEECH,
    SILENCE,
    SPEAKING,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnDetector,
    TurnEvent,
)
from tests.core.intelligence.speech.listening.synthetic import (
    MONO_16K,
    STEREO_48K_FLOAT,
    frames,
    hum,
    noise,
    tone,
    voice,
)

ROOM = -60.0
VOICE = -22.0


def _run(levels: list[float], **config) -> list[TurnEvent]:
    detector = TurnDetector(Endpointing(**config))
    events = []
    for level in levels:
        event = detector.feed(level)
        if event is not None:
            events.append(event)
    return events


class TestATurn:
    def test_a_short_pause_mid_answer_does_not_end_it_a_long_silence_does(self):
        events = _run(
            frames(
                (500, ROOM),  # calibration and a moment of quiet
                (1000, VOICE),  # "it pays off"
                (600, ROOM),  # hesitation, shorter than the end-of-speech silence
                (800, VOICE),  # "in the long run"
                (2000, ROOM),  # done
            )
        )

        assert [(e.kind, e.at_ms) for e in events] == [
            (SPEECH_STARTED, 500),
            # 500 + 1000 + 600 + 800 of speech and pause, then 1200 ms of silence.
            (TURN_ENDED, 4100),
        ]
        assert events[-1].reason == SILENCE

    def test_the_same_turn_from_real_pcm_through_the_frame_levels(self):
        audio = b"".join(
            [
                noise(500, ROOM),
                tone(1000, VOICE),
                noise(600, ROOM, seed=8),
                tone(800, VOICE),
                noise(2000, ROOM, seed=9),
            ]
        )
        levels = FrameLevels(MONO_16K)
        detector = TurnDetector(Endpointing())
        events = []
        # The device hands audio over in chunks that do not line up with frames.
        for at in range(0, len(audio), 1234):
            for level in levels.feed(audio[at : at + 1234]):
                event = detector.feed(level)
                if event is not None:
                    events.append(event)

        assert [(e.kind, e.at_ms) for e in events] == [
            (SPEECH_STARTED, 500),
            (TURN_ENDED, 4100),
        ]

    def test_a_longer_end_of_speech_silence_waits_through_a_longer_pause(self):
        events = _run(
            frames((500, ROOM), (500, VOICE), (1500, ROOM), (500, VOICE), (3000, ROOM)),
            end_silence_ms=2000,
        )

        assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]
        assert events[-1].at_ms == 500 + 500 + 1500 + 500 + 2000

    def test_nothing_more_is_reported_after_the_end(self):
        detector = TurnDetector(Endpointing())
        for level in frames((500, ROOM), (500, VOICE), (1200, ROOM)):
            detector.feed(level)

        assert detector.state == DONE
        assert detector.feed(VOICE) is None


class TestTheStartTimeout:
    def test_only_silence_is_no_speech_at_the_timeout(self):
        events = _run(frames((8000, ROOM)))

        assert events == [TurnEvent(NO_SPEECH, 6000)]

    def test_the_timeout_follows_the_setting(self):
        assert _run(frames((5000, ROOM)), start_timeout_ms=3000) == [
            TurnEvent(NO_SPEECH, 3000)
        ]

    def test_speech_that_started_in_time_is_not_cut_at_the_timeout(self):
        events = _run(frames((5800, ROOM), (2000, VOICE), (1200, ROOM)))

        assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]


class TestBlips:
    def test_a_click_shorter_than_the_minimum_speech_is_not_a_start(self):
        events = _run(frames((500, ROOM), (100, VOICE), (6000, ROOM)))

        assert events == [TurnEvent(NO_SPEECH, 6000)]

    def test_clicks_a_moment_apart_do_not_add_up_to_speech(self):
        clicks = [(60, VOICE), (300, ROOM)] * 8

        events = _run(frames((500, ROOM), *clicks, (3000, ROOM)))

        assert [e.kind for e in events] == [NO_SPEECH]

    def test_a_word_that_dips_between_syllables_still_counts(self):
        word = [(120, VOICE), (40, ROOM), (120, VOICE), (40, ROOM), (120, VOICE)]

        events = _run(frames((500, ROOM), *word, (1200, ROOM)))

        assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]
        assert events[0].at_ms == 500


class TestTheMaximum:
    def test_an_answer_that_never_pauses_ends_at_the_maximum(self):
        events = _run(frames((500, ROOM), (70_000, VOICE)))

        assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]
        assert events[-1].reason == MAX_DURATION
        # Counted from the start of speech, not from the start of listening.
        assert events[-1].at_ms == 500 + 60_000

    def test_the_maximum_follows_the_setting(self):
        events = _run(frames((500, ROOM), (20_000, VOICE)), max_speech_ms=10_000)

        assert events[-1] == TurnEvent(TURN_ENDED, 10_500, MAX_DURATION)


class TestTheNoiseFloor:
    def test_it_is_measured_from_the_quiet_part_of_the_calibration(self):
        detector = TurnDetector(Endpointing())
        # Speech already begins inside the first 300 ms: the floor stays the room's.
        for level in frames((100, ROOM), (200, VOICE)):
            detector.feed(level)

        assert detector.floor_db == ROOM

    def test_a_noisy_room_needs_a_louder_voice(self):
        quiet_voice = -42.0

        in_quiet = _run(frames((500, -65.0), (600, quiet_voice), (1200, -65.0)))
        in_noise = _run(frames((500, -45.0), (600, quiet_voice), (6000, -45.0)))

        assert [e.kind for e in in_quiet] == [SPEECH_STARTED, TURN_ENDED]
        assert [e.kind for e in in_noise] == [NO_SPEECH]

    def test_the_floor_follows_a_room_that_gets_quieter(self):
        detector = TurnDetector(Endpointing())
        for level in frames((300, -45.0), (1500, -65.0)):
            detector.feed(level)

        assert detector.floor_db < -60.0

    def test_it_stops_following_once_speech_starts(self):
        detector = TurnDetector(Endpointing())
        for level in frames((500, ROOM), (2000, VOICE)):
            detector.feed(level)

        assert detector.state == SPEAKING
        assert detector.floor_db == ROOM


class TestSensitivity:
    def test_high_hears_a_voice_that_low_does_not(self):
        soft = frames((500, -55.0), (600, -47.0), (6000, -55.0))

        assert _run(soft, sensitivity=HIGH)[0].kind == SPEECH_STARTED
        assert [e.kind for e in _run(soft, sensitivity=LOW)] == [NO_SPEECH]

    def test_an_unknown_sensitivity_reads_as_medium(self):
        assert _run(frames((8000, ROOM)), sensitivity="whisper") == [
            TurnEvent(NO_SPEECH, 6000)
        ]


def _run_pcm(
    audio: bytes, noise_handling: NoiseHandling, pcm=MONO_16K
) -> list[TurnEvent]:
    """The events real PCM gives, read as the listen's activity asks (as the listener does)."""
    detector = TurnDetector(Endpointing(noise=noise_handling))
    reader = FrameReader(
        pcm,
        spectrum=detector.activity.needs_spectrum,
        samples=detector.activity.needs_samples,
    )
    events = []
    for at in range(0, len(audio), 4000):
        for frame in reader.feed(audio[at : at + 4000]):
            event = detector.feed_frame(frame)
            if event is not None:
                events.append(event)
    return events


#: 500 ms of a quiet room, then 2 s of answer: the answer ends at 2500 ms.
_ANSWER = noise(500, ROOM) + voice(2000, VOICE)
_END_OF_SPEECH = 2500 + 1200
#: Some frames of slack: the spectral cues are averaged over 100 ms.
_SLACK_MS = 120


class TestARoomThatTurnsNoisy:
    """Speech followed by a constant noise as loud as a soft voice (a fan, a headset's hiss)."""

    def test_standard_keeps_the_turn_open_through_a_hiss_as_it_always_did(self):
        events = _run_pcm(_ANSWER + noise(20_000, -30.0, seed=3), NoiseHandling())

        assert [e.kind for e in events] == [SPEECH_STARTED]

    def test_robust_ends_on_time_after_a_hiss(self):
        events = _run_pcm(
            _ANSWER + noise(20_000, -30.0, seed=3), NoiseHandling(mode=ROBUST)
        )

        assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]
        assert events[-1].reason == SILENCE
        assert _END_OF_SPEECH <= events[-1].at_ms <= _END_OF_SPEECH + _SLACK_MS

    def test_robust_ends_after_a_hum_once_it_has_held_steady(self):
        for strictness, steady_ms in ((LOW, 2000), (MEDIUM, 1200), (HIGH, 800)):
            events = _run_pcm(
                _ANSWER + hum(20_000, -30.0),
                NoiseHandling(mode=ROBUST, strictness=strictness),
            )

            assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]
            end = _END_OF_SPEECH + steady_ms
            assert end - _SLACK_MS <= events[-1].at_ms <= end + _SLACK_MS

    def test_standard_never_ends_on_a_hum(self):
        events = _run_pcm(_ANSWER + hum(20_000, -30.0), NoiseHandling())

        assert [e.kind for e in events] == [SPEECH_STARTED]

    def test_in_a_quiet_room_robust_ends_where_standard_does(self):
        audio = _ANSWER + noise(3000, ROOM, seed=4)

        standard = _run_pcm(audio, NoiseHandling())
        robust = _run_pcm(audio, NoiseHandling(mode=ROBUST))

        assert (
            standard[-1] == robust[-1] == TurnEvent(TURN_ENDED, _END_OF_SPEECH, SILENCE)
        )

    def test_robust_hears_a_deep_voice_at_the_device_rate(self):
        audio = noise(500, ROOM, pcm=STEREO_48K_FLOAT) + voice(
            2000, VOICE, pcm=STEREO_48K_FLOAT, f0=110.0
        )
        audio += noise(3000, ROOM, pcm=STEREO_48K_FLOAT, seed=5)

        events = _run_pcm(audio, NoiseHandling(mode=ROBUST), pcm=STEREO_48K_FLOAT)

        assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]
        assert events[-1].at_ms == _END_OF_SPEECH

    def test_a_hiss_never_starts_a_turn_with_robust(self):
        audio = noise(500, ROOM) + noise(6000, -30.0, seed=6)

        assert _run_pcm(audio, NoiseHandling())[0].kind == SPEECH_STARTED
        assert [e.kind for e in _run_pcm(audio, NoiseHandling(mode=ROBUST))] == [
            NO_SPEECH
        ]


class TestTheActivity:
    def test_standard_is_the_default_activity_with_a_frozen_floor(self):
        detector = TurnDetector(Endpointing())

        assert isinstance(detector.activity, EnergyGate)
        assert detector.activity.learns_floor_during_speech is False

    def test_robust_floor_learns_a_noise_that_starts_mid_answer(self):
        robust = TurnDetector(Endpointing(noise=NoiseHandling(mode=ROBUST)))
        standard = TurnDetector(Endpointing())
        for level in frames((500, ROOM), (1000, VOICE), (3000, -45.0)):
            robust.feed(level)
            standard.feed(level)

        assert standard.floor_db == ROOM
        assert robust.floor_db > ROOM + 5
