"""A microphone as a live stream of raw PCM chunks, through Qt's audio input.

:class:`~omnia.core.intelligence.speech.audio.recorder.MicRecorder` hands over a recording only once it has
stopped, so nothing can listen to it while it runs. Hands-free listening needs the sound AS IT
ARRIVES to tell when an answer starts and ends, so this opens a second reader of the same
microphone with Qt's ``QAudioSource``. That stream is only ever measured; the recorder opens one
of its own where it does not use Anki's recorder (a named microphone, and Apple Silicon).

It opens the device's own format (its preferred rate and channels, 16-bit when the device
offers that), the way Anki's own Qt recorder does, and never asks for a rate the device may not
serve: a CoreAudio input asked for 16 kHz can deliver silent buffers, or nothing, without an
error (ADR-099). A stream Qt reports stopped with an error (a Bluetooth headset switching
profile as the microphone opens) is said through ``on_stopped``, so it is never mistaken for a
quiet room.

The microphone is the system default unless one is named (:class:`~.devices.Microphones`, read
each time a stream opens, so a setting changed since applies at once).

Qt delivers the bytes on the main thread (``readyRead``); this only copies them out and hands
them on, so whatever measures them can run on its own thread. Not re-exported from
:mod:`omnia.core.intelligence.speech.audio` (whose modules are stdlib-only): Qt is imported inside the methods, so
this module still imports headless.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import Any

from omnia.core.intelligence.speech.audio.pcm_format import (
    FLOAT32,
    INT16,
    INT32,
    UINT8,
    PcmFormat,
)
from omnia.core.system import anki_compat

#: How much sound waits while the main thread is busy drawing a card. Qt keeps a quarter of a
#: second by default, and drops what does not fit: a hole in the middle of a take.
BUFFER_SECONDS = 2

#: Qt's sample formats, by enum name, as :class:`PcmFormat` encodings.
_ENCODINGS = {"UInt8": UINT8, "Int16": INT16, "Int32": INT32, "Float": FLOAT32}


def pcm_format_of(qt_format: Any) -> PcmFormat:
    """The :class:`PcmFormat` a ``QAudioFormat`` describes.

    Raises:
        ValueError: A sample format with no encoding here (Qt's ``Unknown``).
    """
    name = getattr(qt_format.sampleFormat(), "name", "")
    if name not in _ENCODINGS:
        raise ValueError(f"the microphone opened with an unusable format ({name!r})")
    return PcmFormat(
        int(qt_format.sampleRate()), int(qt_format.channelCount()), _ENCODINGS[name]
    )


class LiveMicInput:
    """Streams a microphone, chunk by chunk, to a callback. Main thread only.

    One stream at a time per instance; :meth:`start` while streaming restarts it.

    Args:
        device: The chosen microphone's name, read at each start (``""``: the system default).
        on_close: Called once an open stream is closed by :meth:`stop` (a Bluetooth headset
            then switches back to its stereo profile).
    """

    def __init__(
        self,
        device: Callable[[], str] = lambda: "",
        on_close: Callable[[], None] = lambda: None,
    ) -> None:
        self._device = device
        self._on_close = on_close
        self._source: Any = None
        self._stream: Any = None
        #: The name of the microphone the last stream opened (``""`` before one opens).
        self.device_name = ""

    @property
    def active(self) -> bool:
        """Whether a stream is open."""
        return self._source is not None

    def start(
        self,
        on_chunk: Callable[[bytes], None],
        on_stopped: Callable[[str], None] = lambda _why: None,
    ) -> PcmFormat:
        """Open the microphone and call ``on_chunk(bytes)`` as audio arrives.

        Args:
            on_chunk: Called with each chunk, on the main thread.
            on_stopped: Called on the main thread with Qt's error name when the stream stops
                on its own with an error (never for :meth:`stop`).

        Returns:
            The format the chunks are in: the device's own (:meth:`wanted_format`).

        Raises:
            OSError: There is no microphone.
            Exception: Whatever Qt raises opening it; the caller shows it.
        """
        from PyQt6.QtMultimedia import QAudio, QAudioFormat, QAudioSource, QMediaDevices

        from omnia.core.intelligence.speech.audio.devices import Microphones

        self.stop()
        device = Microphones.find(self._device())
        if device is None:
            device = QMediaDevices.defaultAudioInput()
        if device.isNull():
            raise OSError("no microphone is connected")
        self.device_name = str(device.description())
        wanted = self.wanted_format(device, QAudioFormat)
        source = QAudioSource(device, wanted, anki_compat.main_window())
        # Kept before anything else can fail, so a failure below still releases the device.
        self._source = source
        try:
            pcm = pcm_format_of(source.format())
            source.setBufferSize(
                pcm.sample_rate * pcm.channels * pcm.bytes_per_sample * BUFFER_SECONDS
            )
            stream = source.start()
        except Exception:
            self.stop()
            raise

        def read() -> None:
            # Qt may still deliver a readyRead queued before stop(): by then the stream is
            # deleted with its source, and reading it would crash Anki (a native segfault).
            if self._source is not source:
                return
            data = stream.readAll().data()
            if data:
                on_chunk(data)

        def state_changed(state: Any) -> None:
            # Our own stop() has already let go of the source: only a stop Qt made counts.
            if self._source is not source or state != QAudio.State.StoppedState:
                return
            error = source.error()
            if error != QAudio.Error.NoError:
                on_stopped(str(getattr(error, "name", error)))

        stream.readyRead.connect(read)
        source.stateChanged.connect(state_changed)
        self._stream = stream
        return pcm

    @staticmethod
    def wanted_format(device: Any, format_cls: Any) -> Any:
        """The format to open ``device`` with: its own, 16-bit when it supports that.

        Never a forced rate or channel count: the device's preferred format is what it can
        serve (Anki's own Qt recorder makes the same choice). ``format_cls`` is
        ``QAudioFormat``, handed in so this reads headless.
        """
        wanted = device.preferredFormat()
        wanted.setSampleFormat(format_cls.SampleFormat.Int16)
        if device.isFormatSupported(wanted):
            return wanted
        return device.preferredFormat()

    def stop(self) -> None:
        """Close the stream (nothing more is delivered). Safe when none is open."""
        source, self._source = self._source, None
        stream, self._stream = self._stream, None
        if source is None:
            return
        if stream is not None:
            # No slot may run on the stream once its source is going away.
            with contextlib.suppress(TypeError, RuntimeError):
                stream.readyRead.disconnect()
        with contextlib.suppress(TypeError, RuntimeError):
            source.stateChanged.disconnect()
        try:
            source.stop()
        finally:
            source.deleteLater()
        self._on_close()
