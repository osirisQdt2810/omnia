"""The shape of raw PCM audio as a capture device delivers it (pure, stdlib only).

A live microphone stream arrives as bytes with no header: what those bytes mean (how many
samples per second, how many channels, how each sample is stored) travels beside them as a
:class:`PcmFormat`. The capture glue (:mod:`omnia.core.intelligence.speech.audio.live_input`) describes what the
device opened with; a reader of the stream (Voice Answer's voice activity detector) decodes
with it.
"""

from __future__ import annotations

from dataclasses import dataclass

#: The sample encodings a capture device can open with: unsigned 8-bit, signed 16- and 32-bit
#: integers, and 32-bit floats in -1..1 (Qt's ``QAudioFormat.SampleFormat`` values).
UINT8 = "uint8"
INT16 = "int16"
INT32 = "int32"
FLOAT32 = "float32"
#: Bytes per sample, by encoding.
SAMPLE_BYTES = {UINT8: 1, INT16: 2, INT32: 4, FLOAT32: 4}
_MS_PER_SECOND = 1000


@dataclass(frozen=True)
class PcmFormat:
    """How a stream of interleaved, native-endian PCM bytes is laid out.

    Attributes:
        sample_rate: Samples per second per channel (e.g. ``16000``, ``48000``).
        channels: Interleaved channels (1 = mono).
        encoding: One of :data:`SAMPLE_BYTES`' keys.
    """

    sample_rate: int
    channels: int
    encoding: str = INT16

    def __post_init__(self) -> None:
        """Refuse a format no capture device opens with, so a reader can trust it.

        Raises:
            ValueError: A non-positive rate or channel count, or an unknown encoding.
        """
        if self.sample_rate <= 0 or self.channels <= 0:
            raise ValueError(
                f"a PCM format needs a positive rate and channel count, got "
                f"{self.sample_rate} Hz x {self.channels}"
            )
        if self.encoding not in SAMPLE_BYTES:
            raise ValueError(f"unknown PCM encoding {self.encoding!r}")

    @property
    def bytes_per_sample(self) -> int:
        """Bytes one sample of one channel takes."""
        return SAMPLE_BYTES[self.encoding]

    @property
    def bytes_per_frame(self) -> int:
        """Bytes one instant takes across every channel."""
        return self.bytes_per_sample * self.channels

    def bytes_for(self, milliseconds: int) -> int:
        """Bytes ``milliseconds`` of audio take (whole instants, at least one)."""
        instants = max(1, self.sample_rate * milliseconds // _MS_PER_SECOND)
        return instants * self.bytes_per_frame
