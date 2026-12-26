"""``feedback/verdict/clips``: the bundled clips, picked at random without a repeat, and the pause."""

from __future__ import annotations

import itertools
import random
import wave
from pathlib import Path

import pytest

import omnia.gui.reviewing.voice_answer as gui
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
    VERDICTS,
    VerdictClips,
)

_FOLDER = Path(gui.__file__).parent / "web" / "verdict"


class TestTheBundledClips:
    def test_every_clip_ships_and_is_small(self):
        for verdict in VERDICTS:
            for name, _words in VerdictClips.WORDS[verdict]:
                clip = _FOLDER / name
                assert clip.is_file(), name
                assert 1_000 < clip.stat().st_size < 30_000, name

    def test_every_verdict_has_varied_words(self):
        assert len(VerdictClips.WORDS[INCORRECT]) == 6
        assert len(VerdictClips.WORDS[NO_ANSWER]) == 2

    def test_no_stray_file_in_the_folder(self):
        named = {name for v in VERDICTS for name, _w in VerdictClips.WORDS[v]}
        named |= set(VerdictClips.TONES.values())
        assert {path.name for path in _FOLDER.iterdir()} == named


class TestThePick:
    def test_a_pick_never_repeats_the_last_one(self, tmp_path):
        clips = VerdictClips(_FOLDER, tmp_path, random.Random(7))
        picks = [clips.pick(INCORRECT).name for _ in range(200)]
        assert all(a != b for a, b in itertools.pairwise(picks))
        assert len(set(picks)) == 6

    def test_two_clips_alternate(self, tmp_path):
        clips = VerdictClips(_FOLDER, tmp_path, random.Random(1))
        picks = [clips.pick(NO_ANSWER).name for _ in range(6)]
        assert picks[0::2] == [picks[0]] * 3 and picks[1::2] == [picks[1]] * 3


class TestTheTones:
    def test_right_and_wrong_have_one_each_and_no_answer_has_none(self, tmp_path):
        clips = VerdictClips(_FOLDER, tmp_path)

        assert clips.tone(CORRECT).name == "correct-tone.wav"
        assert clips.tone(INCORRECT).name == "incorrect-tone.wav"
        with pytest.raises(KeyError):
            clips.tone(NO_ANSWER)


class TestThePause:
    def test_the_silence_lasts_as_long_as_asked_and_is_written_once(self, tmp_path):
        clips = VerdictClips(_FOLDER, tmp_path / "cache")
        path = clips.silence(1.0)
        with wave.open(str(path)) as audio:
            assert audio.getnframes() / audio.getframerate() == 1.0
        stamp = path.stat().st_mtime_ns
        assert clips.silence(1.0) == path and path.stat().st_mtime_ns == stamp
        assert clips.silence(0.3).name == "silence-300ms.wav"
