"""An item's clip: whole words of a file's name, the tightest match winning."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.extraction.sound import ClipMatcher

_FIELD = (
    "[sound:noted.mp3][sound:bounce-back_2.mp3]"
    '<audio src="bounce_back_quickly.ogg"></audio> note.m4a [sound:image.png]'
)


class TestTheFiles:
    def test_every_audio_file_once(self):
        assert ClipMatcher.files(_FIELD) == [
            "noted.mp3",
            "bounce-back_2.mp3",
            "bounce_back_quickly.ogg",
            "note.m4a",
        ]


class TestWholeWords:
    def test_note_is_not_noted(self):
        assert ClipMatcher().match("note", _FIELD) == "note.m4a"

    def test_space_matches_dash_and_underscore_and_the_tightest_wins(self):
        assert ClipMatcher().match("Bounce back", _FIELD) == "bounce-back_2.mp3"

    def test_no_match_is_none(self):
        assert ClipMatcher().match("rally", _FIELD) == ""
        assert ClipMatcher().match("", _FIELD) == ""
