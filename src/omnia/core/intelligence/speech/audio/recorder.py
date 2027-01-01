"""The microphone, through Anki's OWN recorder — no new native dependency.

Anki ships a recorder on Qt's audio input (the one Shift+V uses in the reviewer). It writes a WAV
file; :class:`MicRecorder` hands the bytes over and removes the file. The file goes to a private
folder of its own, never to Anki's temp folder (``anki.utils.tmpdir``): every Anki on the
computer shares that one and deletes it whole as it closes, so a second Anki closing would take
the answer being said in this one.

Two takes are recorded in memory instead (:class:`_DeviceRecording`, the stream
:class:`~.live_input.LiveMicInput` opens, written as WAV):

- **A chosen microphone** (Voice Answer's "Microphone", :class:`~.devices.Microphones`), on every
  platform: Anki's recorder opens only the system default.
- **Any microphone on Apple Silicon** (ADR-177). Anki's recorder there is a macOS helper that waits,
  on the main thread, for the first sound: a USB microphone that gave none froze Anki for 15 s.

Not re-exported from :mod:`omnia.core.intelligence.speech.audio` (whose modules are stdlib-only): ``aqt``/``anki``
are imported lazily inside the methods, so this module still imports headless.
"""

from __future__ import annotations

import io
import shutil
import tempfile
import time
import wave
from array import array
from collections.abc import Callable
from pathlib import Path
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.audio.pcm_format import (
    FLOAT32,
    INT32,
    PcmFormat,
)
from omnia.core.system import anki_compat

logger = get_logger("speech_input")


class MicRecorder:
    """Records a microphone with Anki's own Qt recorder, or in memory where that will not do
    (the module's two cases), and hands over the WAV bytes.

    Main thread only (Qt audio objects). One recording at a time per instance.

    Args:
        device: The chosen microphone's name, read at each start (``""``: the system default,
            as is one that is not connected).
        on_close: Called once a recording in progress is stopped (the microphone closes, and a
            Bluetooth headset switches back to its stereo profile).
    """

    def __init__(
        self,
        device: Callable[[], str] = lambda: "",
        on_close: Callable[[], None] = lambda: None,
    ) -> None:
        self._device = device
        self._on_close = on_close
        self._recorder: Any = None
        self._path = ""

    @property
    def recording(self) -> bool:
        """Whether a recording is in progress."""
        return self._recorder is not None

    def start(self) -> None:
        """Start recording.

        Raises:
            Exception: Whatever Anki's recorder raises when the microphone cannot be opened
                (no device, permission denied); the caller shows it.
        """
        from aqt import sound

        from omnia.core.intelligence.speech.audio.devices import Microphones

        name = self._device()
        named = bool(name) and Microphones.find(name) is not None
        if named or self._anki_waits_for_sound(sound):
            recording = _DeviceRecording(name if named else "")
            recording.start()
            self._recorder, self._path = recording, ""
            return

        # A fresh folder per recording (this user's alone: it holds a voice): a short take
        # writes no file at all (Anki drops the first 0.3 s), and a fixed name would hand the
        # previous take's file to this one. Two recorders (or a take stopping while the next
        # starts) can never share one either.
        path = str(Path(tempfile.mkdtemp(prefix="omnia-voice-")) / "take.wav")
        window = anki_compat.main_window()
        recorder: Any = sound.QtAudioInputRecorder(path, window, window)
        try:
            recorder.start(lambda: None)
        except Exception:
            shutil.rmtree(Path(path).parent, ignore_errors=True)
            raise
        self._recorder, self._path = recorder, path

    @staticmethod
    def _anki_waits_for_sound(sound: Any) -> bool:
        """Whether Anki would record here through its macOS helper, which blocks the main thread
        until the microphone gives sound (``aqt.sound.RecordDialog._start_recording``'s rule).
        """
        import platform

        return bool(
            getattr(sound, "macos_helper", None) and platform.machine() == "arm64"
        )

    def stop(self, on_done: Callable[[bytes, str], None]) -> None:
        """Stop and call ``on_done(audio_bytes, error)`` once the file is written.

        ``audio_bytes`` is empty (and ``error`` says why) when nothing usable was recorded.
        Qt's recorder writes the file on a background thread after a short delay; ``on_done``
        runs when it has. If Qt's recorder fails it shows Anki's own warning and never calls
        back — the caller must not wait for ever.
        """
        recorder, path = self._recorder, self._path
        self._recorder, self._path = None, ""
        if recorder is None:
            on_done(b"", "Not recording.")
            return
        # Said before the take is handed on, so whatever it sets off knows the microphone closed.
        self._on_close()
        if isinstance(recorder, _DeviceRecording):
            recorder.stop(on_done)
            return

        def finished(written: str) -> None:
            error = str(getattr(recorder, "_error", "") or "")
            data = b""
            try:
                data = Path(written or path).read_bytes()
            except OSError as exc:
                logger.warning("speech_input: no recording to read: %r", exc)
                error = error or "Nothing was recorded — speak for at least a second."
            shutil.rmtree(Path(path).parent, ignore_errors=True)
            on_done(b"" if error else data, error)

        recorder.stop(finished)

    def duration(self) -> float:
        """Seconds since the recording started (0 when not recording)."""
        if self._recorder is None:
            return 0.0
        try:
            return float(self._recorder.duration())
        except (AttributeError, TypeError, ValueError):
            return 0.0


class _DeviceRecording:
    """A take recorded through Qt's audio input, kept in memory.

    Args:
        device: The microphone's name (connected: :class:`MicRecorder` checked), or ``""`` for
            the system default.
    """

    def __init__(self, device: str) -> None:
        from omnia.core.intelligence.speech.audio.live_input import LiveMicInput

        self._input = LiveMicInput(lambda: device)
        self._buffer = bytearray()
        self._pcm = PcmFormat(16000, 1)
        self._error = ""
        self._started = 0.0

    def start(self) -> None:
        """Open the microphone and keep everything it sends.

        Raises:
            Exception: Whatever opening it raises; the caller shows it.
        """
        self._pcm = self._input.start(self._buffer.extend, self._stopped)
        self._started = time.monotonic()

    def stop(self, on_done: Callable[[bytes, str], None]) -> None:
        """Close the microphone and call ``on_done(wav_bytes, error)`` at once."""
        self._input.stop()
        if self._error:
            on_done(b"", self._error)
        elif not self._buffer:
            on_done(b"", "Nothing was recorded — speak for at least a second.")
        else:
            on_done(self.wav(bytes(self._buffer), self._pcm), "")

    def duration(self) -> float:
        """Seconds since the recording started."""
        return time.monotonic() - self._started if self._started else 0.0

    def _stopped(self, why: str) -> None:
        self._error = f"The microphone stopped ({why})."

    @staticmethod
    def wav(data: bytes, pcm: PcmFormat) -> bytes:
        """``data`` in ``pcm``'s format as a 16-bit WAV file (8-bit stays 8-bit)."""
        width = 1 if pcm.bytes_per_sample == 1 else 2
        if pcm.encoding == FLOAT32:
            data = array(
                "h", (int(max(-1.0, min(1.0, v)) * 32767) for v in array("f", data))
            ).tobytes()
        elif pcm.encoding == INT32:
            data = array("h", (v >> 16 for v in array("i", data))).tobytes()
        out = io.BytesIO()
        with wave.open(out, "wb") as handle:
            handle.setnchannels(pcm.channels)
            handle.setsampwidth(width)
            handle.setframerate(pcm.sample_rate)
            handle.writeframes(data)
        return out.getvalue()
