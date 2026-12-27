"""One spoken turn → its text, headless: a fake recorder, listener, provider and clock."""

from __future__ import annotations

from collections.abc import Callable
from types import SimpleNamespace
from typing import Any, Optional

import pytest

from omnia.core.intelligence.speech.listening import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
    DictationPipeline,
    TurnEvent,
    TurnUpdate,
)
from omnia.core.intelligence.speech.listening.endpointing import (
    NO_AUDIO_MS,
    Endpointing,
)
from omnia.core.intelligence.speech.listening.pipelines.dictation import (
    IDLE,
    LISTENING,
    MAX_RECORDING_MS,
    RECORDING,
    TRANSCRIBING,
)


class _Recorder:
    def __init__(self, fail: Optional[Exception] = None) -> None:
        self.recording = False
        self.fail = fail
        self.on_done: Optional[Callable[[bytes, str], None]] = None
        self.discarded = 0

    def start(self) -> None:
        if self.fail is not None:
            raise self.fail
        self.recording = True

    def stop(self, on_done: Callable[[bytes, str], None]) -> None:
        self.recording = False
        self.on_done = on_done
        self.discarded += 1

    def write(self, data: bytes = b"RIFF", error: str = "") -> None:
        assert self.on_done is not None
        self.on_done(data, error)


class _Listener:
    def __init__(self, fail: Optional[Exception] = None) -> None:
        self.fail = fail
        self.on_event: Optional[Callable[[TurnEvent], None]] = None
        self.on_error: Optional[Callable[[Exception], None]] = None
        self.received_ms = 100
        self.stops = 0

    def start(self, _endpointing: Any, on_event: Any, on_error: Any) -> None:
        if self.fail is not None:
            raise self.fail
        self.on_event, self.on_error = on_event, on_error

    def stop(self) -> None:
        self.stops += 1

    def hear(self, kind: str) -> None:
        assert self.on_event is not None
        self.on_event(TurnEvent(kind, 0))


class _Provider:
    def __init__(self, text: str = "what does auto flip do", pending: str = "") -> None:
        self.text = text
        self.pending = pending
        self.calls: list[dict[str, Any]] = []

    def pending_download(self) -> str:
        return self.pending

    def transcribe(self, data: bytes, *, mime: str, language: str) -> Any:
        self.calls.append({"data": data, "mime": mime, "language": language})
        return SimpleNamespace(text=self.text)


class _Rig:
    def __init__(
        self,
        *,
        recorder: Optional[_Recorder] = None,
        listener: Optional[_Listener] = None,
        provider: Optional[_Provider] = None,
        defer: bool = False,
        **options: Any,
    ) -> None:
        self.recorder = recorder or _Recorder()
        self.listener = listener or _Listener()
        self.provider = provider or _Provider()
        self.timers: list[tuple[int, Callable[[], None]]] = []
        self.labels: list[Any] = []
        self.deferred: list[Callable[[], None]] = []
        self.updates: list[TurnUpdate] = []
        self.defer = defer
        self.turn = DictationPipeline(
            recorder=self.recorder,
            listener=self.listener,
            transcriber=lambda: self.provider,
            background=self._background,
            timer=lambda ms, fn: self.timers.append((ms, fn)),
            language=lambda: "en",
            **options,
        )

    def _background(self, op: Any, on_done: Any, on_failed: Any, label: Any) -> None:
        self.labels.append(label)

        def run() -> None:
            try:
                result = op()
            except Exception as exc:  # the fake's own failure, as a QueryOp reports it
                on_failed(exc)
                return
            on_done(result)

        if self.defer:
            self.deferred.append(run)
        else:
            run()

    def press(self) -> None:
        self.turn.press(self.updates.append)

    def fire_timers(self, at_least: int = 0) -> None:
        for ms, fn in list(self.timers):
            if ms >= at_least:
                fn()

    @property
    def phases(self) -> list[str]:
        return [update.phase for update in self.updates]

    @property
    def last(self) -> TurnUpdate:
        return self.updates[-1]


class TestAHandsFreeTurn:
    def test_a_turn_listens_records_and_ends_with_its_text_on_a_pause(self):
        rig = _Rig()

        rig.press()
        rig.listener.hear(SPEECH_STARTED)
        rig.listener.hear(TURN_ENDED)
        rig.recorder.write(b"WAV")

        assert rig.phases == [LISTENING, RECORDING, TRANSCRIBING, IDLE]
        assert rig.last == TurnUpdate(IDLE, text="what does auto flip do", done=True)
        assert rig.provider.calls == [
            {"data": b"WAV", "mime": "audio/wav", "language": "en"}
        ]
        assert rig.turn.phase == IDLE

    def test_a_press_while_speaking_ends_the_turn_early(self):
        rig = _Rig()

        rig.press()
        rig.listener.hear(SPEECH_STARTED)
        rig.press()
        rig.recorder.write()

        assert rig.last.text == "what does auto flip do"
        assert rig.listener.stops >= 1

    def test_nothing_said_in_time_ends_empty_and_sends_nothing(self):
        rig = _Rig()

        rig.press()
        rig.listener.hear(NO_SPEECH)

        assert rig.last.done and rig.last.text == "" and not rig.last.error
        assert rig.last.note
        assert rig.provider.calls == []
        assert not rig.recorder.recording

    def test_a_microphone_that_sends_nothing_becomes_press_to_talk(self):
        rig = _Rig()
        rig.press()
        rig.listener.received_ms = 0

        rig.fire_timers()

        assert rig.turn.phase == RECORDING and rig.recorder.recording
        assert "press the microphone again" in rig.last.note and not rig.last.error

    def test_a_checked_input_finds_the_silence_out_early(self):
        minutes = Endpointing(start_timeout_ms=180_000)
        rig = _Rig(check_input=True, endpointing=minutes)
        rig.press()
        rig.listener.received_ms = 0

        [early] = [fn for ms, fn in rig.timers if ms == NO_AUDIO_MS]
        early()

        assert rig.turn.phase == RECORDING and rig.recorder.recording

    def test_input_lost_while_listening_becomes_press_to_talk(self):
        from omnia.core.intelligence.speech.listening import InputLost

        rig = _Rig()
        rig.press()

        rig.listener.on_error(InputLost("the microphone stopped (IOError)"))

        assert rig.turn.phase == RECORDING and rig.recorder.recording
        assert rig.listener.stops >= 1
        # A late event of the lost listen is ignored; the press ends the turn.
        rig.listener.hear(TURN_ENDED)
        assert rig.turn.phase == RECORDING
        rig.press()
        rig.recorder.write(b"WAV")
        assert rig.last.text == "what does auto flip do"

    def test_the_transcript_is_one_line_of_words(self):
        rig = _Rig(provider=_Provider(text="  what\n does   it do  "))

        rig.press()
        rig.listener.hear(TURN_ENDED)
        rig.recorder.write()

        assert rig.last.text == "what does it do"


class TestAsARecording:
    def test_the_turn_ends_with_the_recording_and_nobody_hears_it(self):
        rig = _Rig(as_audio=True)
        rig.press()
        rig.listener.hear(SPEECH_STARTED)
        rig.listener.hear(TURN_ENDED)
        rig.recorder.write(b"RIFFvoice")

        assert rig.last == TurnUpdate(IDLE, done=True, audio=b"RIFFvoice")
        assert rig.labels == [] and "voice" not in repr(rig.last)
        assert rig.turn.phase == IDLE


class TestPressToTalk:
    def test_without_live_listening_the_second_press_ends_the_turn(self):
        rig = _Rig(listener=_Listener(fail=OSError("held by another app")))

        rig.press()
        assert rig.turn.phase == RECORDING and rig.last.note
        rig.press()
        rig.recorder.write()

        assert rig.last.text == "what does auto flip do"

    def test_a_forgotten_recording_stops_itself(self):
        rig = _Rig(listener=_Listener(fail=OSError("no live input")))
        rig.press()

        rig.fire_timers(at_least=MAX_RECORDING_MS)
        rig.recorder.write()

        assert rig.last.text == "what does auto flip do"


class TestFailures:
    def test_a_microphone_that_will_not_open_is_an_error(self):
        rig = _Rig(recorder=_Recorder(fail=PermissionError("denied")))

        rig.press()

        assert rig.last.done and "denied" in rig.last.error
        assert rig.turn.phase == IDLE

    def test_a_failed_transcription_is_an_error(self):
        class _Broken(_Provider):
            def transcribe(self, data: bytes, *, mime: str, language: str) -> Any:
                raise RuntimeError("model crashed")

        rig = _Rig(provider=_Broken())
        rig.press()
        rig.listener.hear(TURN_ENDED)
        rig.recorder.write()

        assert rig.last.done and "model crashed" in rig.last.error

    def test_a_recording_that_was_never_written_is_an_error(self):
        rig = _Rig()
        rig.press()
        rig.listener.hear(TURN_ENDED)

        rig.fire_timers()

        assert rig.last.done and rig.last.error

    def test_a_first_use_download_is_named_on_the_progress(self):
        rig = _Rig(provider=_Provider(pending="the speech model (~480 MB)"))
        rig.press()
        rig.listener.hear(TURN_ENDED)
        rig.recorder.write()

        assert "480 MB" in str(rig.labels[-1])


class TestCancel:
    def test_a_cancelled_turn_reports_nothing_late(self):
        rig = _Rig(defer=True)
        rig.press()
        rig.listener.hear(TURN_ENDED)
        rig.recorder.write()

        rig.turn.cancel()
        for run in rig.deferred:
            run()

        assert rig.last == TurnUpdate(IDLE)
        assert not any(update.done for update in rig.updates)

    @pytest.mark.parametrize("phase_events", [[], [SPEECH_STARTED]])
    def test_cancel_discards_the_recording(self, phase_events):
        rig = _Rig()
        rig.press()
        for kind in phase_events:
            rig.listener.hear(kind)

        rig.turn.cancel()

        assert not rig.recorder.recording and rig.turn.phase == IDLE

    def test_cancel_when_idle_does_nothing(self):
        rig = _Rig()

        rig.turn.cancel()

        assert rig.updates == []
