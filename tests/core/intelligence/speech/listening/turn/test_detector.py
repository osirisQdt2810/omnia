"""One turn found in synthetic audio: a pause is not the end, a blip is not a start."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity import (
    EnergyGate,
    ModelGate,
    VadClient,
)
from omnia.core.intelligence.speech.listening.endpointing import (
    HIGH,
    LOW,
    MEDIUM,
    ROBUST,
    ZERO_GAP_MS,
    Endpointing,
    NoiseHandling,
)
from omnia.core.intelligence.speech.listening.features import (
    SILENCE_DB,
    FrameLevels,
    FrameReader,
)
from omnia.core.intelligence.speech.listening.turn import (
    DONE,
    LOUD_AT_TIMEOUT,
    MAX_DURATION,
    NO_SPEECH,
    PAUSED,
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
    fan,
    frames,
    hum,
    mixed,
    noise,
    silence,
    syllables,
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


class TestShortPauses:
    def test_each_pause_is_reported_once_and_the_turn_goes_on(self):
        events = _run(
            frames(
                (500, ROOM),
                (600, VOICE),  # "nail"
                (400, ROOM),  # a short pause
                (500, VOICE),  # "brush"
                (1200, ROOM),
            ),
            pause_ms=300,
        )

        assert [(e.kind, e.at_ms) for e in events] == [
            (SPEECH_STARTED, 500),
            (PAUSED, 500 + 600 + 300),
            (PAUSED, 500 + 600 + 400 + 500 + 300),
            (TURN_ENDED, 500 + 600 + 400 + 500 + 1200),
        ]

    def test_none_are_reported_unless_asked_for(self):
        events = _run(frames((500, ROOM), (600, VOICE), (400, ROOM), (1200, ROOM)))

        assert PAUSED not in [e.kind for e in events]

    def test_a_pause_as_long_as_the_end_of_speech_silence_is_the_end(self):
        events = _run(
            frames((500, ROOM), (600, VOICE), (1200, ROOM)),
            pause_ms=1200,
        )

        assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]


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
        # 5 * 60 ms = 300 ms in all, under Standard's loud-timeout rescue threshold (twice its
        # 180 ms minimum speech, ADR-122; was 8 clicks under the old 300 ms minimum).
        clicks = [(60, VOICE), (300, ROOM)] * 5

        events = _run(frames((500, ROOM), *clicks, (4000, ROOM)))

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
    audio: bytes, noise_handling: NoiseHandling, pcm=MONO_16K, **config
) -> list[TurnEvent]:
    """The events real PCM gives, read as the listen's activity asks (as the listener does)."""
    detector = TurnDetector(Endpointing(noise=noise_handling, **config))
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


class TestAHeadsetsNoiseGate:
    """ADR-117: exact digital silence between syllables (16 kHz, a headset in call mode)."""

    #: Short syllables, each under the minimum speech length, 200 ms of zeros between them:
    #: longer than the onset gap, so before ADR-117 every syllable was dropped as a blip.
    WORDS = syllables(6, on_ms=140, gap_ms=200, db=VOICE)

    def test_zero_gaps_between_syllables_do_not_reset_the_start(self):
        events = _run_pcm(
            noise(500, ROOM) + self.WORDS + noise(2000, ROOM), NoiseHandling()
        )

        assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]
        assert events[0].at_ms == 500

    def test_the_same_with_robust(self):
        events = _run_pcm(
            noise(500, ROOM) + self.WORDS + noise(2000, ROOM),
            NoiseHandling(mode=ROBUST, strictness=HIGH),
        )

        assert events[0].kind == SPEECH_STARTED

    def test_quiet_gaps_that_are_not_zeros_still_drop_a_blip(self):
        words = (voice(140, VOICE) + noise(200, ROOM)) * 6

        events = _run_pcm(noise(500, ROOM) + words + noise(6000, ROOM), NoiseHandling())

        assert SPEECH_STARTED not in [e.kind for e in events]

    def test_a_long_run_of_zeros_drops_the_start(self):
        audio = noise(500, ROOM) + voice(140, VOICE) + silence(ZERO_GAP_MS + 100)
        audio += voice(140, VOICE) + noise(6000, ROOM)

        events = _run_pcm(audio, NoiseHandling())

        assert SPEECH_STARTED not in [e.kind for e in events]

    def test_zeros_never_teach_the_floor(self):
        detector = TurnDetector(Endpointing())
        for level in frames((300, ROOM), (2000, SILENCE_DB), (500, ROOM)):
            detector.feed(level)

        assert detector.floor_db == ROOM


class TestLoudAtTheTimeout:
    """ADR-117: loud sound never confirmed as a start is transcribed at the timeout."""

    def test_choppy_loud_speech_never_confirmed_ends_as_a_turn(self):
        # Bursts too short to confirm, quiet gaps too long to bridge: but loud, 800 ms in all.
        bursts = [(100, -20.0), (200, ROOM)] * 8

        events = _run(frames((500, ROOM), *bursts, (4000, ROOM)))

        assert events == [TurnEvent(TURN_ENDED, 6000, LOUD_AT_TIMEOUT)]

    def test_sound_only_a_little_over_the_start_is_still_nothing(self):
        bursts = [(100, -45.0), (200, ROOM)] * 8

        events = _run(frames((500, ROOM), *bursts, (4000, ROOM)))

        assert events == [TurnEvent(NO_SPEECH, 6000)]

    def test_a_few_clicks_are_still_nothing(self):
        # Same reduced count as the blip test above, for the same reason (ADR-122).
        clicks = [(60, VOICE), (300, ROOM)] * 5

        events = _run(frames((500, ROOM), *clicks, (4000, ROOM)))

        assert [e.kind for e in events] == [NO_SPEECH]


class TestAFarVoiceOverAFan:
    """ADR-117: Robust judges a voice against the room it is heard in (SNR-aware)."""

    FAN_DB = -50.0
    #: Three decibels under the fan's own level: far from the microphone.
    FAR_DB = -47.0

    def _far_voice(self) -> bytes:
        return mixed((0, fan(6000, self.FAN_DB)), (2000, voice(3000, self.FAR_DB)))

    def test_the_fan_alone_never_starts_a_turn(self):
        for strictness in (LOW, MEDIUM, HIGH):
            events = _run_pcm(
                fan(6000, self.FAN_DB),
                NoiseHandling(mode=ROBUST, strictness=strictness),
                sensitivity=HIGH,
            )

            assert [e.kind for e in events] == [NO_SPEECH]

    def test_a_far_voice_over_it_starts_one_at_high_strictness(self):
        events = _run_pcm(
            self._far_voice(),
            NoiseHandling(mode=ROBUST, strictness=HIGH),
            sensitivity=HIGH,
        )

        assert events[0].kind == SPEECH_STARTED
        assert 2000 <= events[0].at_ms <= 2200


def _always_speech() -> ModelGate:
    """A Neural activity whose model always hears speech, for a build with none served."""

    def transport(_endpoint, _model, _mode, windows):
        return [0.9] * len(windows)

    client = VadClient("custom:box", "silero-vad", transport=transport)
    return ModelGate(EnergyGate.build(Endpointing()), client, threshold=0.5)


def _run_with_activity(audio: bytes, activity) -> list[TurnEvent]:
    """The events real PCM gives a detector built around a given activity directly, bypassing
    :data:`~...activity.ACTIVITIES` (Neural is unavailable in a build with no model served).
    """
    detector = TurnDetector(Endpointing(), activity=activity)
    reader = FrameReader(
        MONO_16K, spectrum=activity.needs_spectrum, samples=activity.needs_samples
    )
    events = []
    for at in range(0, len(audio), 4000):
        for frame in reader.feed(audio[at : at + 4000]):
            event = detector.feed_frame(frame)
            if event is not None:
                events.append(event)
    return events


class TestShortWordOnset:
    """ADR-122: a short one-syllable word starts a turn under every noise-handling mode."""

    #: 180 ms, in the middle of a short word's ~150-250 ms of loud voiced sound.
    WORD = noise(500, ROOM) + voice(180, VOICE) + noise(2000, ROOM)

    def test_the_word_starts_under_standard(self):
        events = _run_pcm(self.WORD, NoiseHandling())

        assert events[0].kind == SPEECH_STARTED

    def test_the_word_starts_under_robust(self):
        events = _run_pcm(self.WORD, NoiseHandling(mode=ROBUST))

        assert events[0].kind == SPEECH_STARTED

    def test_the_word_starts_under_neural(self):
        events = _run_with_activity(self.WORD, _always_speech())

        assert events[0].kind == SPEECH_STARTED

    def test_a_60ms_click_is_ignored_under_standard(self):
        events = _run(frames((500, ROOM), (60, VOICE), (6000, ROOM)))

        assert events == [TurnEvent(NO_SPEECH, 6000)]

    def test_a_click_then_a_pause_then_speech_is_not_cut_short_under_robust(self):
        # A click (flat, not voice-coloured), a pause under the end-of-speech silence, then a
        # real word: Robust's voice-likeness check must not mistake the click for the start, so
        # the pause after it never gets the chance to end a turn that has not begun.
        audio = (
            noise(500, ROOM)
            + noise(60, VOICE)
            + noise(1000, ROOM)
            + voice(1000, VOICE)
            + noise(2000, ROOM)
        )

        events = _run_pcm(audio, NoiseHandling(mode=ROBUST))

        assert [e.kind for e in events] == [SPEECH_STARTED, TURN_ENDED]
        # The turn starts with the real word, well after the click and its pause, not at the
        # click itself.
        assert events[0].at_ms >= 500 + 60 + 1000
        assert events[-1].reason == SILENCE


class TestAWordBegunAsTheMicrophoneOpens:
    """The room is measured on the first 300 ms: a word said there is speech, not the room."""

    def test_it_starts_the_turn_where_it_began(self):
        for handling in (NoiseHandling(), NoiseHandling(mode=ROBUST)):
            events = _run_pcm(
                noise(60, ROOM) + voice(600, VOICE) + noise(2000, ROOM, seed=8),
                noise_handling=handling,
            )

            assert events[0].kind == SPEECH_STARTED and events[0].at_ms <= 100
            assert events[-1].kind == TURN_ENDED

    def test_a_quiet_first_moment_still_only_measures_the_room(self):
        events = _run(frames((500, ROOM), (600, VOICE), (2000, ROOM)))

        assert events[0] == TurnEvent(SPEECH_STARTED, 500)


class TestAVeryShortWord:
    """Robust is sure of a voice only a few frames in: the frames before count too."""

    def _starts(self, sound: bytes) -> list[int]:
        audio = noise(600, ROOM) + sound + noise(2000, ROOM, seed=8)
        events = _run_pcm(audio, noise_handling=NoiseHandling(ROBUST, MEDIUM))
        return [e.at_ms for e in events if e.kind == SPEECH_STARTED]

    def test_a_tenth_of_a_second_starts_a_turn(self):
        (at,) = self._starts(voice(100, VOICE))

        assert 560 <= at <= 640

    def test_a_click_or_a_burst_of_noise_never_does(self):
        for ms in (40, 100, 200, 300):
            assert self._starts(noise(ms, VOICE, seed=ms)) == []
