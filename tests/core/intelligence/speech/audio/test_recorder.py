"""``MicRecorder``: Anki's own recorders behind one start/stop, bytes out."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from omnia.core.intelligence.speech.audio.recorder import MicRecorder
from omnia.core.system import anki_compat


class _FakeAnkiRecorder:
    """Mimics ``aqt.sound.Recorder``: writes the file on stop, then calls back with its path."""

    instances: list = []

    def __init__(self, path, *_args) -> None:
        self.path = path
        self.args = _args
        self._error = None
        self.payload = b"RIFF-recorded"
        type(self).instances.append(self)

    def start(self, on_done) -> None:
        on_done()

    def stop(self, on_done) -> None:
        if self.payload is not None:
            with open(self.path, "wb") as handle:
                handle.write(self.payload)
        on_done(self.path)

    def duration(self) -> float:
        return 2.5


class _Qt(_FakeAnkiRecorder):
    pass


@pytest.fixture
def sound(monkeypatch, tmp_path):
    _FakeAnkiRecorder.instances = []
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    import aqt.sound as fake_sound

    monkeypatch.setattr(fake_sound, "QtAudioInputRecorder", _Qt, raising=False)
    monkeypatch.setattr(fake_sound, "macos_helper", None, raising=False)
    monkeypatch.setattr(anki_compat, "main_window", lambda: "mw")
    return fake_sound


class TestMicRecorder:
    def test_records_with_qt_and_hands_back_the_bytes_then_deletes_the_file(
        self, sound, tmp_path
    ):
        recorder = MicRecorder()
        recorder.start()
        assert recorder.recording
        (made,) = _FakeAnkiRecorder.instances
        assert isinstance(made, _Qt) and made.args == ("mw", "mw")
        assert recorder.duration() == 2.5

        out: list = []
        recorder.stop(lambda data, error: out.append((data, error)))

        assert out == [(b"RIFF-recorded", "")]
        assert not recorder.recording
        assert list(tmp_path.iterdir()) == []

    def test_a_recording_too_short_to_write_is_reported(self, sound):
        recorder = MicRecorder()
        recorder.start()
        _FakeAnkiRecorder.instances[0].payload = None
        out: list = []
        recorder.stop(lambda data, error: out.append((data, error)))
        assert out[0][0] == b""
        assert "Nothing was recorded" in out[0][1]

    def test_another_anki_closing_takes_nothing_with_it(self, sound, tmp_path):
        """Every Anki on the computer shares ``anki_temp`` and deletes it whole on exit."""
        shared = tmp_path / "anki_temp"
        shared.mkdir()
        recorder = MicRecorder()
        recorder.start()
        (made,) = _FakeAnkiRecorder.instances
        made.payload = None
        Path(made.path).write_bytes(b"RIFF-recorded")  # written as it records
        shutil.rmtree(shared)

        out: list = []
        recorder.stop(lambda data, error: out.append((data, error)))

        assert out == [(b"RIFF-recorded", "")]

    def test_the_recording_is_in_a_folder_only_this_user_reads(self, sound):
        MicRecorder().start()
        folder = Path(_FakeAnkiRecorder.instances[0].path).parent
        assert os.name == "nt" or folder.stat().st_mode & 0o077 == 0

    def test_a_recorder_that_cannot_open_leaves_no_folder(
        self, sound, monkeypatch, tmp_path
    ):
        def refused(_self, _on_done) -> None:
            raise OSError("no microphone")

        monkeypatch.setattr(_Qt, "start", refused)
        with pytest.raises(OSError, match="no microphone"):
            MicRecorder().start()
        assert list(tmp_path.iterdir()) == []

    def test_every_recording_gets_its_own_file(self, sound):
        first, second = MicRecorder(), MicRecorder()
        first.start()
        second.start()
        paths = [made.path for made in _FakeAnkiRecorder.instances]
        assert len(set(paths)) == 2
        assert all(Path(p).parent.name.startswith("omnia-voice-") for p in paths)

    def test_a_recorders_own_error_is_passed_on(self, sound):
        recorder = MicRecorder()
        recorder.start()
        _FakeAnkiRecorder.instances[0]._error = "permission denied"
        out: list = []
        recorder.stop(lambda data, error: out.append((data, error)))
        assert out == [(b"", "permission denied")]

    def test_stop_without_start_says_so(self, sound):
        out: list = []
        MicRecorder().stop(lambda data, error: out.append((data, error)))
        assert out == [(b"", "Not recording.")]


class TestTheMicrophoneClosing:
    """``on_close``: told once a recording stops, before the take is handed on (a Bluetooth
    headset then switches back, and what the take sets off must know)."""

    def test_stopping_a_recording_says_the_microphone_closed_first(self, sound):
        order: list = []
        recorder = MicRecorder(on_close=lambda: order.append("closed"))
        recorder.start()

        recorder.stop(lambda _data, _error: order.append("handed on"))

        assert order == ["closed", "handed on"]

    def test_nothing_is_said_without_a_recording(self, sound):
        closed: list = []
        MicRecorder(on_close=lambda: closed.append(1)).stop(lambda *_a: None)

        assert closed == []


class _LiveInput:
    """The live input a chosen microphone is recorded through."""

    def __init__(self, pcm, chunks, stopped_with: str = "") -> None:
        self.pcm, self.chunks, self.stopped_with = pcm, chunks, stopped_with
        self.closed = False

    def start(self, on_chunk, on_stopped):
        for chunk in self.chunks:
            on_chunk(chunk)
        if self.stopped_with:
            on_stopped(self.stopped_with)
        return self.pcm

    def stop(self) -> None:
        self.closed = True


class TestAChosenMicrophone:
    @pytest.fixture
    def chosen(self, sound, monkeypatch):
        from omnia.core.intelligence.speech.audio import live_input
        from omnia.core.intelligence.speech.audio.devices import Microphones
        from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat

        live = _LiveInput(PcmFormat(16000, 1), [b"\x01\x00" * 800])
        monkeypatch.setattr(
            Microphones, "find", staticmethod(lambda name: name == "USB" or None)
        )
        monkeypatch.setattr(live_input, "LiveMicInput", lambda _device: live)
        return live

    def test_it_is_recorded_through_qt_not_ankis_recorder(self, chosen):
        import io
        import wave

        recorder = MicRecorder(device=lambda: "USB")
        recorder.start()
        got: list = []
        recorder.stop(lambda data, error: got.append((data, error)))

        ((data, error),) = got
        assert error == "" and chosen.closed and _FakeAnkiRecorder.instances == []
        with wave.open(io.BytesIO(data)) as clip:
            assert (clip.getframerate(), clip.getnchannels(), clip.getnframes()) == (
                16000,
                1,
                800,
            )

    def test_one_not_connected_records_with_ankis_own(self, chosen):
        recorder = MicRecorder(device=lambda: "Unplugged")
        recorder.start()

        assert len(_FakeAnkiRecorder.instances) == 1

    def test_its_microphone_closing_is_said_too(self, chosen):
        closed: list = []
        recorder = MicRecorder(device=lambda: "USB", on_close=lambda: closed.append(1))
        recorder.start()

        recorder.stop(lambda *_a: None)

        assert closed == [1] and chosen.closed

    def test_a_microphone_that_stopped_is_an_error(self, chosen):
        chosen.stopped_with = "IOError"
        recorder = MicRecorder(device=lambda: "USB")
        recorder.start()
        got: list = []
        recorder.stop(lambda data, error: got.append((data, error)))

        assert got == [(b"", "The microphone stopped (IOError).")]


class TestAppleSilicon:
    """Anki's macOS helper waits on the main thread for the first sound: never used (ADR-177)."""

    @pytest.fixture
    def opened(self, sound, monkeypatch):
        from omnia.core.intelligence.speech.audio import live_input
        from omnia.core.intelligence.speech.audio.devices import Microphones
        from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat

        names: list = []

        def live(device):
            names.append(device())
            return _LiveInput(PcmFormat(48000, 2), [b"\x01\x00" * 800])

        monkeypatch.setattr(sound, "macos_helper", object())
        monkeypatch.setattr("platform.machine", lambda: "arm64")
        monkeypatch.setattr(
            Microphones, "find", staticmethod(lambda name: name == "USB" or None)
        )
        monkeypatch.setattr(live_input, "LiveMicInput", live)
        return names

    @pytest.mark.parametrize(
        "chosen, opens", [("", ""), ("Unplugged", ""), ("USB", "USB")]
    )
    def test_every_take_is_recorded_through_qt(self, opened, chosen, opens):
        recorder = MicRecorder(device=lambda: chosen)
        recorder.start()
        got: list = []
        recorder.stop(lambda data, error: got.append((data[:4], error)))

        assert opened == [opens]
        assert got == [(b"RIFF", "")] and _FakeAnkiRecorder.instances == []


class TestTheWav:
    def test_float_audio_is_written_as_sixteen_bit(self):
        import io
        import wave
        from array import array

        from omnia.core.intelligence.speech.audio.pcm_format import FLOAT32, PcmFormat
        from omnia.core.intelligence.speech.audio.recorder import _DeviceRecording

        data = array("f", [0.5, -0.5] * 10).tobytes()

        clip = _DeviceRecording.wav(data, PcmFormat(48000, 2, FLOAT32))

        with wave.open(io.BytesIO(clip)) as handle:
            assert handle.getsampwidth() == 2 and handle.getnframes() == 10
