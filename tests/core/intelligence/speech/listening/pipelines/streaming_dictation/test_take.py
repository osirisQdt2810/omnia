"""One live spoken turn, headless (ADR-120): a fake live listener (it hands over audio), a fake
live provider (partials, final, error, endpoint), a fake offline provider and clock."""

from __future__ import annotations

import struct
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any, Optional

from omnia.core.intelligence.providers.stt import Transcript
from omnia.core.intelligence.speech.audio import PcmFormat
from omnia.core.intelligence.speech.listening import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
    StreamingDictationPipeline,
    TurnEvent,
    TurnUpdate,
)
from omnia.core.intelligence.speech.listening.pipelines.dictation import (
    IDLE,
    LISTENING,
    RECORDING,
    TRANSCRIBING,
)
from omnia.core.intelligence.speech.listening.pipelines.streaming_dictation import (
    FINAL_WATCHDOG_MS,
)

#: The microphone's own format: 48 kHz stereo 16-bit.
STEREO = PcmFormat(48000, 2)


class _Listener:
    def __init__(self, fail: Optional[Exception] = None) -> None:
        self.fail = fail
        self.on_event: Optional[Callable[[TurnEvent], None]] = None
        self.on_error: Optional[Callable[[Exception], None]] = None
        self.on_audio: Optional[Callable[[bytes, PcmFormat], None]] = None
        self.received_ms = 100
        self.stops = 0

    def start(
        self, _endpointing: Any, on_event: Any, on_error: Any, on_audio=None
    ) -> None:
        if self.fail is not None:
            raise self.fail
        self.on_event, self.on_error, self.on_audio = on_event, on_error, on_audio

    def stop(self) -> None:
        self.stops += 1

    def hear(self, kind: str) -> None:
        assert self.on_event is not None
        self.on_event(TurnEvent(kind, 0))

    def audio(self, frames: int = 4800, value: int = 1000) -> None:
        assert self.on_audio is not None
        self.on_audio(struct.pack(f"<{frames * 2}h", *([value] * frames * 2)), STEREO)


class _Live:
    """A fake live provider: it records what it is given; the test speaks for the server."""

    def __init__(self) -> None:
        self.started: list[tuple[int, str]] = []
        self.listener: Any = None
        self.fed = b""
        self.finished = 0
        self.cancelled = 0

    def start(self, sample_rate: int, language: str, listener: Any) -> None:
        self.started.append((sample_rate, language))
        self.listener = listener

    def feed(self, pcm16: bytes) -> None:
        self.fed += pcm16

    def finish(self) -> None:
        self.finished += 1

    def cancel(self) -> None:
        self.cancelled += 1


class _Offline:
    def __init__(self, text: str = "how does the scheduler work") -> None:
        self.text = text
        self.calls: list[dict[str, Any]] = []

    def pending_download(self) -> str:
        return ""

    def transcribe(self, data: bytes, *, mime: str, language: str) -> Any:
        self.calls.append({"data": data, "mime": mime, "language": language})
        return SimpleNamespace(text=self.text)


class _Rig:
    def __init__(
        self, *, listener: Optional[_Listener] = None, live: Any = "fake"
    ) -> None:
        self.listener = listener or _Listener()
        self.live = _Live() if live == "fake" else live
        self.offline = _Offline()
        self.timers: list[tuple[int, Callable[[], None]]] = []
        self.updates: list[TurnUpdate] = []
        self.turn = StreamingDictationPipeline(
            listener=self.listener,
            streamer=lambda: self.live,
            transcriber=lambda: self.offline,
            background=lambda op, done, failed, label: done(op()),
            timer=lambda ms, fn: self.timers.append((ms, fn)),
            post=lambda fn: fn(),
            language=lambda: "en",
        )

    def press(self) -> None:
        self.turn.press(self.updates.append)

    def fire(self, ms: int) -> None:
        for at, fn in list(self.timers):
            if at == ms:
                fn()

    @property
    def phases(self) -> list[str]:
        return [update.phase for update in self.updates]

    @property
    def last(self) -> TurnUpdate:
        return self.updates[-1]


class TestALiveTurn:
    def test_words_appear_while_spoken_and_the_final_replaces_them(self):
        rig = _Rig()
        rig.press()
        rig.listener.audio()
        rig.listener.hear(SPEECH_STARTED)
        rig.live.listener.on_partial("how does")
        rig.live.listener.on_partial("how does the sched")
        rig.listener.hear(TURN_ENDED)
        rig.live.listener.on_final(Transcript("How does the scheduler work?"))

        assert rig.live.started == [(48000, "en")]
        assert len(rig.live.fed) == 4800 * 2  # stereo averaged to mono 16-bit
        partials = [u for u in rig.updates if u.tentative]
        assert [u.text for u in partials][:2] == ["how does", "how does the sched"]
        assert rig.live.finished == 1 and rig.listener.stops >= 1
        assert rig.last == TurnUpdate(
            IDLE, text="How does the scheduler work?", done=True
        )
        assert LISTENING in rig.phases and RECORDING in rig.phases
        assert TRANSCRIBING in rig.phases and rig.turn.phase == IDLE

    def test_the_server_s_endpoint_ends_the_turn_too(self):
        rig = _Rig()
        rig.press()
        rig.listener.audio()
        rig.live.listener.on_partial("hello")
        rig.live.listener.on_endpoint()
        assert rig.turn.phase == TRANSCRIBING and rig.live.finished == 1

    def test_a_second_press_and_stop_end_the_turn_and_keep_its_words(self):
        for end in ("press", "stop"):
            rig = _Rig()
            rig.press()
            rig.listener.audio()
            rig.live.listener.on_partial("how do i")
            if end == "press":
                rig.press()
            else:
                rig.turn.stop()
            assert rig.turn.phase == TRANSCRIBING and rig.live.finished == 1
            rig.live.listener.on_final(Transcript(""))
            assert rig.last.text == "how do i" and rig.last.done

    def test_a_failed_live_utterance_is_transcribed_whole_when_the_turn_ends(self):
        rig = _Rig()
        rig.press()
        rig.listener.audio()
        rig.live.listener.on_error(RuntimeError("language_unsupported"))

        assert "Live transcription stopped" in rig.last.note
        rig.listener.audio()
        rig.listener.hear(TURN_ENDED)

        (call,) = rig.offline.calls
        assert call["mime"] == "audio/wav" and call["data"][:4] == b"RIFF"
        assert rig.last == TurnUpdate(
            IDLE, text="how does the scheduler work", done=True
        )
        assert rig.live.cancelled == 1

    def test_a_final_that_never_comes_is_replaced_by_the_whole_recording(self):
        rig = _Rig()
        rig.press()
        rig.listener.audio()
        rig.listener.hear(TURN_ENDED)

        rig.fire(FINAL_WATCHDOG_MS)

        assert rig.offline.calls and rig.last.text == "how does the scheduler work"

    def test_a_late_final_after_the_watchdog_is_ignored(self):
        rig = _Rig()
        rig.press()
        rig.listener.audio()
        rig.listener.hear(TURN_ENDED)
        rig.fire(FINAL_WATCHDOG_MS)
        count = len(rig.updates)

        rig.live.listener.on_final(Transcript("late"))

        assert len(rig.updates) == count

    def test_no_live_provider_records_and_transcribes_whole(self):
        rig = _Rig(live=None)
        rig.press()
        rig.listener.audio()
        rig.listener.hear(TURN_ENDED)
        assert rig.offline.calls and rig.last.done

    def test_nothing_said_ends_empty_and_drops_the_utterance(self):
        rig = _Rig()
        rig.press()
        rig.listener.audio()
        rig.listener.hear(NO_SPEECH)
        assert (
            rig.last.done and not rig.last.text and "Nothing was heard" in rig.last.note
        )
        assert rig.live.cancelled == 1

    def test_an_end_with_no_audio_at_all_is_nothing_heard(self):
        rig = _Rig()
        rig.press()
        rig.press()
        assert rig.last.done and not rig.last.text and rig.live.finished == 0

    def test_cancel_drops_everything_and_late_results_are_ignored(self):
        rig = _Rig()
        rig.press()
        rig.listener.audio()
        listener = rig.live.listener
        rig.turn.cancel()
        count = len(rig.updates)

        listener.on_partial("late")
        listener.on_final(Transcript("late"))

        assert rig.last == TurnUpdate(IDLE) and rig.live.cancelled == 1
        assert len(rig.updates) == count


class TestNoLiveInput:
    def test_a_live_input_that_cannot_open_ends_the_turn_saying_so(self):
        rig = _Rig(listener=_Listener(fail=OSError("busy")))
        rig.press()
        assert rig.last.live_lost and rig.last.error and rig.turn.phase == IDLE

    def test_a_listen_lost_before_speech_ends_the_turn_saying_so(self):
        rig = _Rig()
        rig.press()
        assert rig.listener.on_error is not None
        rig.listener.on_error(RuntimeError("silent"))
        assert rig.last.live_lost and rig.turn.phase == IDLE

    def test_a_speech_choice_that_cannot_be_built_is_a_message(self):
        rig = _Rig()

        def broken() -> Any:
            raise RuntimeError("no speech model")

        rig.turn._streamer = broken
        rig.press()
        assert rig.last.error == "no speech model" and rig.turn.phase == IDLE
