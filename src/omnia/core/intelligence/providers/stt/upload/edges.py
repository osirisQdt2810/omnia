"""Where the speech of a take starts and ends (:class:`SpeechEdges`, pure).

A take is recorded from the moment the microphone opens until a pause long enough to end it:
before the first word there is the wait for the learner to speak, and after the last there is
the whole end-of-speech silence (three seconds on some backs). Neither carries a word, and both
are uploaded. :class:`SpeechEdges` finds the first and last 10 ms frame that is clearly louder
than the take's own noise floor and keeps a margin around them, so a soft first or last sound
(the "f" of "surf") is kept whole. Nothing between them is ever cut.

Loudness alone is fooled by a click while the learner still thinks: the wait after it is then
sent too, and a speech model given seconds of room noise writes words for it. Whoever listened to
the take and knows when speech began says so (``begins``), and the wait before it goes.

Pure: stdlib only, no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Optional

#: The frame loudness is measured on, in seconds.
FRAME_SECONDS = 0.01
#: Kept before the first loud frame and after the last one, in seconds. Whisper heard
#: "Begrudge" and "Astound" right with 0.6 s before them and "The Grudge" and "is downed" with
#: 0.3 s or 1 s: the margins are measured, not round numbers.
LEAD_MARGIN = 0.6
TAIL_MARGIN = 0.5
#: A frame is speech when its peak is this many times the take's noise floor (+12 dB)...
OVER_FLOOR = 4.0
#: ... and at least this share of the take's loudest peak (-26 dB).
UNDER_PEAK = 0.05
#: The noise floor: this quantile of the frames' peaks.
FLOOR_QUANTILE = 0.2
#: Below this peak (about -60 dBFS) a take has nothing clearly spoken: it is kept whole.
QUIET_PEAK = 32
#: Edges that would cut less than this, in seconds, are not worth a cut.
MIN_SAVING = 0.25


@dataclass(frozen=True)
class Span:
    """The part of a take that is kept: samples ``start`` to ``end`` (end excluded)."""

    start: int
    end: int


class SpeechEdges:
    """Finds the span of a take worth uploading.

    Args:
        sample_rate: The samples' rate in Hz.
    """

    def __init__(self, sample_rate: int) -> None:
        self.sample_rate = sample_rate
        self._frame = max(1, int(sample_rate * FRAME_SECONDS))

    def span(self, samples: Sequence[int], begins: Optional[float] = None) -> Span:
        """The kept span of ``samples``: all of it when nothing stands out from the floor or
        the cut would save too little.

        Args:
            samples: The take, mono.
            begins: When speech began, in seconds, as the listen heard it (None: not known).
        """
        found = self._loud_span(samples)
        margin = int(LEAD_MARGIN * self.sample_rate)
        start = int((begins or 0.0) * self.sample_rate) - margin
        if start <= found.start or found.end - start <= margin:
            return found
        return Span(start, found.end)

    def _loud_span(self, samples: Sequence[int]) -> Span:
        whole = Span(0, len(samples))
        frame = self._frame
        peaks = [
            max(max(chunk), -min(chunk))
            for chunk in (
                samples[start : start + frame]
                for start in range(0, len(samples), frame)
            )
        ]
        if not peaks or max(peaks) < QUIET_PEAK:
            return whole
        floor = sorted(peaks)[int(len(peaks) * FLOOR_QUANTILE)]
        threshold = max(floor * OVER_FLOOR, max(peaks) * UNDER_PEAK, 1)
        loud = [index for index, peak in enumerate(peaks) if peak >= threshold]
        if not loud:
            return whole
        start = max(0, loud[0] * frame - int(LEAD_MARGIN * self.sample_rate))
        end = min(
            len(samples), (loud[-1] + 1) * frame + int(TAIL_MARGIN * self.sample_rate)
        )
        if (len(samples) - (end - start)) < MIN_SAVING * self.sample_rate:
            return whole
        return Span(start, end)
