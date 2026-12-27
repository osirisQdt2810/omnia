"""Where in a sound somebody may be speaking (:class:`SpeechMap`). Pure.

A step counts when the band speech lives in stands clear of the quiet around it. The quiet is
measured over the seconds around each step, not over the whole film: a street scene's hush is
louder than a bedroom's talk.

It hears level and nothing else: loud music in that band looks like a voice. What it does tell for
sure is where nobody can be speaking, which is what a cut and the sound check need.
"""

from __future__ import annotations

from omnia.core.system.native_runtimes.audio_codec.film import SoundLevels

#: The quiet is the level a tenth of the steps around are under.
_QUIET_SHARE = 0.1
#: How far around a step its quiet is looked for, in seconds.
_AROUND = 15.0
#: A voice stands this far over its quiet (dB).
_CLEAR = 9
#: Under this nothing can be made out, however quiet the rest is (dBFS).
_LEAST = -55


class SpeechMap:
    """The steps of a sound that may hold speech.

    Args:
        levels: The sound's levels.
    """

    def __init__(self, levels: SoundLevels) -> None:
        self.step = levels.step
        speech = levels.speech
        block = max(1, round(1.0 / levels.step))
        # One quiet level a second, over the seconds around it: exact enough, and a film has
        # hundreds of thousands of steps.
        around = round(_AROUND)
        seconds = [speech[i : i + block] for i in range(0, len(speech), block)]
        # Digital silence between scenes says nothing of the quiet of a scene.
        quiets = [self._quiet([v for v in one if v > -85]) for one in seconds]
        floors = []
        for number in range(len(seconds)):
            near = [
                q
                for q in quiets[max(0, number - around) : number + around + 1]
                if q is not None
            ]
            floors.append(self._quiet(sorted(near)) if near else -90)
        self.loud: tuple[bool, ...] = tuple(
            level >= max(_LEAST, (floors[index // block] or -90) + _CLEAR)
            for index, level in enumerate(speech)
        )

    @staticmethod
    def _quiet(levels: list[int]) -> int | None:
        if not levels:
            return None
        return sorted(levels)[int(len(levels) * _QUIET_SHARE)]

    @property
    def length(self) -> float:
        """The sound's length in seconds."""
        return len(self.loud) * self.step

    def share(self, start: float, end: float) -> float:
        """How much of ``start``..``end`` may hold speech, 0 to 1."""
        steps = self.loud[
            max(0, int(start / self.step)) : max(0, int(end / self.step) + 1)
        ]
        return sum(steps) / len(steps) if steps else 0.0
