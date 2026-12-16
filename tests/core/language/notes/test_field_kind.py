"""What a field holds, read from its stored value (shared by Word Lookup and Memory Stages)."""

from __future__ import annotations

from omnia.core.language.notes import FieldKind
from omnia.core.language.notes.field_kind import KIND_AUDIO, KIND_IMAGE, KIND_TEXT


class TestOf:
    def test_words_are_text_even_beside_their_sound(self):
        assert FieldKind.of("resilient") == KIND_TEXT
        assert FieldKind.of("She was <b>resilient</b> [sound:a.mp3]") == KIND_TEXT

    def test_a_sound_tag_or_a_bare_audio_file_is_audio(self):
        assert FieldKind.of("[sound:resilient.mp3]") == KIND_AUDIO
        assert FieldKind.of("resilient_def.mp3") == KIND_AUDIO

    def test_an_image_element_or_a_bare_image_file_is_an_image(self):
        assert FieldKind.of('<img src="cat.png">') == KIND_IMAGE
        assert FieldKind.of("cat.jpg") == KIND_IMAGE

    def test_empty_is_none(self):
        assert FieldKind.of("") is None
        assert FieldKind.of("   ") is None
        assert FieldKind.of("<br>") is None


class TestMedia:
    def test_reads_sound_and_image_names(self):
        assert FieldKind.media('[sound:a.mp3] <img src="b.png">') == (
            ("a.mp3",),
            ("b.png",),
        )
        assert FieldKind.media("") == ((), ())


class TestDominant:
    def test_the_kind_most_values_hold(self):
        values = ["[sound:a.mp3]", "b.mp3", "", "a word"]
        assert FieldKind.dominant(values) == KIND_AUDIO

    def test_a_tie_goes_to_text_and_all_empty_is_none(self):
        assert FieldKind.dominant(["a.mp3", "a word"]) == KIND_TEXT
        assert FieldKind.dominant(["", " "]) is None


class TestHtml5Audio:
    """A field holding an HTML5 ``<audio>`` element (ADR-102) is audio, like ``[sound:]``."""

    def test_it_is_audio(self):
        from omnia.core.language.notes import AudioTag

        assert FieldKind.of(AudioTag.html5("w.mp3")) == "audio"

    def test_media_names_the_file(self):
        assert FieldKind.media('<audio src="w.mp3" preload="none"></audio>') == (
            ("w.mp3",),
            (),
        )

    def test_words_beside_it_make_it_text(self):
        assert FieldKind.of('hello <audio src="w.mp3"></audio>') == "text"
