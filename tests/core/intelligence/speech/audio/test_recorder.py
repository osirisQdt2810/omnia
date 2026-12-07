"""``MicRecorder``: Anki's own recorders behind one start/stop, bytes out."""

from __future__ import annotations

import sys
import types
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


class _Native(_FakeAnkiRecorder):
    pass


@pytest.fixture
def sound(monkeypatch, tmp_path):
    _FakeAnkiRecorder.instances = []
    utils = types.ModuleType("anki.utils")
    utils.namedtmp = lambda name: str(tmp_path / name)
    monkeypatch.setitem(sys.modules, "anki.utils", utils)
    import aqt.sound as fake_sound

    monkeypatch.setattr(fake_sound, "QtAudioInputRecorder", _Qt, raising=False)
    monkeypatch.setattr(fake_sound, "NativeMacRecorder", _Native, raising=False)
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

    def test_uses_the_native_recorder_on_apple_silicon_like_anki(
        self, sound, monkeypatch
    ):
        monkeypatch.setattr(sound, "macos_helper", object())
        monkeypatch.setattr("platform.machine", lambda: "arm64")
        MicRecorder().start()
        assert isinstance(_FakeAnkiRecorder.instances[0], _Native)

    def test_a_recording_too_short_to_write_is_reported(self, sound):
        recorder = MicRecorder()
        recorder.start()
        _FakeAnkiRecorder.instances[0].payload = None
        out: list = []
        recorder.stop(lambda data, error: out.append((data, error)))
        assert out[0][0] == b""
        assert "Nothing was recorded" in out[0][1]

    def test_every_recording_gets_its_own_file(self, sound):
        first, second = MicRecorder(), MicRecorder()
        first.start()
        second.start()
        paths = [made.path for made in _FakeAnkiRecorder.instances]
        assert len(set(paths)) == 2
        assert all(Path(p).name.startswith("omnia-voice-") for p in paths)

    def test_a_native_recorder_error_is_passed_on(self, sound):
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
