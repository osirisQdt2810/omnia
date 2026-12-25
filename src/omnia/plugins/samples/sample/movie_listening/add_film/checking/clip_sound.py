"""The finished clip's own sound against its lines (:class:`ClipSound`). Pure.

Read from the clip as it will be played, not from the film: a wrong track, a failed encoding or a
cut in the wrong place all show here. It can only tell where there is sound; whether that sound is
the line is :mod:`.comparison`'s to say.
"""

from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.audio_codec.film import SoundLevels
from omnia.plugins.samples.sample.movie_listening.add_film.checking.report import (
    Finding,
    SceneReport,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing import SpeechMap
from omnia.plugins.samples.sample.movie_listening.add_film.scenes import Scene

#: A clip whose loudest twentieth is under this cannot be heard (dBFS).
_AUDIBLE = -50
#: A line has sound under it when this share of its time does.
_UNDER_LINE = 0.15
#: A clip shorter or longer than its scene by more than this was not cut right, in seconds.
_LENGTH_OFF = 1.5

NO_SOUND = Text("no sound in the clip", "đoạn phim không có tiếng")
TOO_QUIET = Text("almost silent", "gần như không nghe được gì")
WRONG_LENGTH = Text(
    "the clip is {clip} s long instead of {scene} s",
    "đoạn phim dài {clip} giây thay vì {scene} giây",
)
MOSTLY_SILENT = Text(
    "silent under {silent} of its {all} lines: the times or the sound track may be wrong",
    "không có tiếng ở {silent} trên {all} câu: có thể sai mốc giờ hoặc sai track âm thanh",
)
SILENT_LINE = Text("no sound under this line", "không có tiếng ở câu này")


class ClipSound:
    """Checks a clip's sound."""

    def check(self, scene: Scene, levels: SoundLevels) -> SceneReport:
        """What is wrong with the sound of ``scene``'s clip, given its levels."""
        if not levels.whole:
            return SceneReport((Finding(NO_SOUND, fails=True),))
        loudest = sorted(levels.whole)[int(len(levels.whole) * 0.95)]
        if loudest < _AUDIBLE:
            return SceneReport((Finding(TOO_QUIET, fails=True),))
        findings = []
        length = len(levels.whole) * levels.step
        if abs(length - scene.length) > _LENGTH_OFF:
            findings.append(
                Finding(
                    WRONG_LENGTH.format(clip=round(length), scene=round(scene.length)),
                    fails=True,
                )
            )
        speech = SpeechMap(levels)
        silent = [
            index
            for index, line in enumerate(scene.lines)
            if speech.share(line.start - scene.start, line.end - scene.start)
            < _UNDER_LINE
        ]
        if len(silent) * 2 > len(scene.lines):
            findings.append(
                Finding(
                    MOSTLY_SILENT.format(silent=len(silent), all=len(scene.lines)),
                    fails=True,
                )
            )
        findings += [Finding(SILENT_LINE, line=index) for index in silent]
        return SceneReport(tuple(findings))
