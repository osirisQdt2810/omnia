"""The kept take: one file per holder, in the temp folder, gone when let go (pure)."""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

import pytest

from omnia.core.intelligence.speech.pronunciation import TakeFile


class TestTakeFile:
    def test_keep_writes_the_audio_and_remembers_its_owner(self, tmp_path):
        take = TakeFile("omnia-take-x-", tmp_path)
        path = take.keep(b"RIFF", owner=7)
        assert Path(path).read_bytes() == b"RIFF"
        assert take.holds(7) and not take.holds(8)
        assert take.mime == "audio/wav"

    def test_a_new_take_replaces_the_old_file(self, tmp_path):
        take = TakeFile("omnia-take-x-", tmp_path)
        first = take.keep(b"one", owner=1)
        second = take.keep(b"two", ext="mp3", owner=2)
        assert not Path(first).exists() and Path(second).exists()
        assert take.mime == "audio/mpeg"

    def test_discard_deletes_the_file(self, tmp_path):
        take = TakeFile("omnia-take-x-", tmp_path)
        path = take.keep(b"one", owner=1)
        take.discard()
        assert not Path(path).exists()
        assert take.audio == b"" and take.path == "" and take.owner is None

    def test_a_crash_leftover_of_its_own_prefix_is_swept_another_is_not(self, tmp_path):
        (tmp_path / "omnia-take-x-old.wav").write_bytes(b"old")
        (tmp_path / "omnia-take-y-other.wav").write_bytes(b"other")
        TakeFile("omnia-take-x-", tmp_path).keep(b"new")
        assert not (tmp_path / "omnia-take-x-old.wav").exists()
        assert (tmp_path / "omnia-take-y-other.wav").exists()

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX permission bits")
    def test_only_its_user_may_read_the_take(self, tmp_path):
        path = TakeFile("omnia-take-x-", tmp_path).keep(b"voice")
        assert stat.S_IMODE(os.stat(path).st_mode) == 0o600

    def test_the_audio_is_written_byte_for_byte(self, tmp_path):
        audio = bytes(range(256)) * 4  # every byte, newlines included
        path = TakeFile("omnia-take-x-", tmp_path).keep(audio)
        assert Path(path).read_bytes() == audio
