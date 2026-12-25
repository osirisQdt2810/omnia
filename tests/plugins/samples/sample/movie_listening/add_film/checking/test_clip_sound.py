from __future__ import annotations

from omnia.core.system.native_runtimes.audio_codec.film import SoundLevels
from omnia.plugins.samples.sample.movie_listening.add_film.checking import ClipSound
from omnia.plugins.samples.sample.movie_listening.add_film.scenes import Scene
from tests.plugins.samples.sample.movie_listening.add_film.fakes import levels, line

SCENE = Scene(
    100, 120, (line(101, 103, "a b"), line(106, 108, "c d"), line(112, 114, "e f"))
)


def _check(sound):
    return ClipSound().check(SCENE, sound)


class TestCheck:
    def test_sound_under_every_line_passes(self):
        assert not _check(levels(20, [(1, 3), (6, 8), (12, 14)])).flagged

    def test_a_clip_with_no_sound_track_fails(self):
        assert _check(SoundLevels()).failed

    def test_a_silent_clip_fails(self):
        assert _check(SoundLevels(0.02, (-90,) * 1000, (-90,) * 1000)).failed

    def test_silence_under_most_lines_fails(self):
        report = _check(levels(20, [(16, 19)]))

        assert report.failed and set(report.by_line()) == {0, 1, 2}

    def test_one_silent_line_is_only_flagged(self):
        report = _check(levels(20, [(1, 3), (6, 8)]))

        assert not report.failed and set(report.by_line()) == {2}

    def test_a_clip_cut_short_fails(self):
        assert _check(levels(12, [(1, 3), (6, 8)])).failed
