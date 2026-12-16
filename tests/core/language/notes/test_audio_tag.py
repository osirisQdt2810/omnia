"""``AudioTag``: the HTML5 ``<audio>`` form written, read back, and converted from ``[sound:]``."""

from __future__ import annotations

import pytest

from omnia.core.language.notes import AudioTag


class TestHtml5:
    def test_it_is_the_exact_element(self):
        assert (
            AudioTag.html5("word.mp3")
            == '<audio src="word.mp3" preload="none"></audio>'
        )

    def test_the_name_is_html_escaped_never_percent_encoded(self):
        assert AudioTag.html5('a b&"<>.mp3') == (
            '<audio src="a b&amp;&quot;&lt;&gt;.mp3" preload="none"></audio>'
        )


class TestSources:
    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ('<audio src="a.mp3"></audio>', ("a.mp3",)),
            ("<audio src='b.mp3' preload=none></audio>", ("b.mp3",)),
            ("<audio preload=none src=c.mp3></audio>", ("c.mp3",)),
            ('<audio controls><source src="d.ogg"></audio>', ("d.ogg",)),
            ('<AUDIO SRC="e.mp3"></AUDIO>', ("e.mp3",)),
            ('<audio src="x&amp;y.mp3"></audio>', ("x&y.mp3",)),
            ("<audio preload=none></audio>", ()),
            ('<audio src=""></audio>', ()),
            ('<img src="a.png">', ()),
            ("", ()),
        ],
    )
    def test_it_reads_every_form(self, value, expected):
        assert AudioTag.sources(value) == expected

    def test_it_round_trips_html5(self):
        assert AudioTag.sources(AudioTag.html5("a b&c.mp3")) == ("a b&c.mp3",)


class TestFromSoundTags:
    def test_one_tag(self):
        assert AudioTag.from_sound_tags("[sound:w.mp3]") == AudioTag.html5("w.mp3")

    def test_each_tag_and_the_text_beside_it_stays(self):
        value = "say [sound:a.mp3]<br>then [sound:b.mp3]"
        assert AudioTag.from_sound_tags(value) == (
            f"say {AudioTag.html5('a.mp3')}<br>then {AudioTag.html5('b.mp3')}"
        )

    def test_an_escaped_name_is_not_escaped_twice(self):
        assert AudioTag.from_sound_tags("[sound:x&amp;y.mp3]") == AudioTag.html5(
            "x&y.mp3"
        )

    def test_it_is_idempotent(self):
        once = AudioTag.from_sound_tags("[sound:w.mp3] ok")
        assert AudioTag.from_sound_tags(once) == once
