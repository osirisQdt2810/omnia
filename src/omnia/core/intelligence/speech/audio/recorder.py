"""The microphone, through Anki's OWN recorder — no new native dependency.

Anki already ships a recorder per platform (the one Shift+V uses in the reviewer) and picks
between them the way this does (``aqt.sound.RecordDialog._start_recording``): the native macOS
helper on Apple Silicon, Qt's audio input everywhere else. Both write a WAV file;
:class:`MicRecorder` hands the bytes over and removes the file.

Not re-exported from :mod:`omnia.core.intelligence.speech.audio` (whose modules are stdlib-only): ``aqt``/``anki``
are imported lazily inside the methods, so this module still imports headless.
"""

from __future__ import annotations

import contextlib
import os
import uuid
from collections.abc import Callable
from typing import Any

from omnia.core.system import anki_compat


class MicRecorder:
    """Records the default microphone with Anki's OWN recorder — the one Shift+V uses.

    No new native dependency: Anki already ships a recorder per platform, and picks between
    them the same way this does (``aqt.sound.RecordDialog._start_recording``) — the native
    macOS helper on Apple Silicon, Qt's audio input everywhere else. Both write a WAV file;
    :meth:`stop` reads it back, deletes it, and hands over the bytes.

    Main thread only (Qt audio objects). One recording at a time per instance.
    """

    def __init__(self) -> None:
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
        import platform

        from anki.utils import namedtmp
        from aqt import sound

        # A fresh name per recording: a short take writes no file at all (Anki drops the first
        # 0.3 s), and a fixed name would hand the previous take's file to this one. Two
        # recorders (or a take stopping while the next starts) can never share one either.
        path = namedtmp(f"omnia-voice-{uuid.uuid4().hex}.wav")
        # The same choice Anki makes; ``getattr`` because a build without the macOS helper
        # (Windows, Linux, an older Anki) has neither name.
        native: Any = getattr(sound, "NativeMacRecorder", None)
        recorder: Any
        if (
            native is not None
            and getattr(sound, "macos_helper", None)
            and platform.machine() == "arm64"
        ):
            recorder = native(path)
        else:
            window = anki_compat.main_window()
            recorder = sound.QtAudioInputRecorder(path, window, window)
        recorder.start(lambda: None)
        self._recorder, self._path = recorder, path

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

        def finished(written: str) -> None:
            error = str(getattr(recorder, "_error", "") or "")
            data = b""
            try:
                with open(written or path, "rb") as handle:
                    data = handle.read()
            except OSError:
                error = error or "Nothing was recorded — speak for at least a second."
            with contextlib.suppress(OSError):
                os.unlink(written or path)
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
