"""What is said before each blank: the bundled clip of its kind and letter, the note's own word
family sentence, and nothing when the prompts are off."""

from __future__ import annotations

from pathlib import Path

from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking import (
    FAMILY,
    OPPOSITE,
    SYNONYM,
    Blank,
    PromptClips,
)
from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking.prompts import (
    FAMILY_CLIP,
)


def _clips(tmp_path: Path) -> PromptClips:
    folder = tmp_path / "prompts"
    folder.mkdir()
    for name in ("synonym-s.mp3", "opposite-f.mp3", FAMILY_CLIP):
        (folder / name).write_bytes(b"mp3")
    return PromptClips(folder)


class TestEachBlanksPrompt:
    def test_synonym_and_opposite_say_their_first_letter(self, tmp_path):
        clips = _clips(tmp_path)
        media = tmp_path / "media"

        syn = clips.for_blank(
            Blank(SYNONYM, "Sturdy"), say=True, family_field="", media=media
        )
        ant = clips.for_blank(
            Blank(OPPOSITE, "fragile"), say=True, family_field="", media=media
        )

        assert [Path(p).name for p in (*syn, *ant)] == [
            "synonym-s.mp3",
            "opposite-f.mp3",
        ]

    def test_an_accented_first_letter_says_its_plain_letter(self, tmp_path):
        clips = _clips(tmp_path)
        (clips.folder / "synonym-e.mp3").write_bytes(b"mp3")

        said = clips.for_blank(
            Blank(SYNONYM, "élan"), say=True, family_field="", media=tmp_path
        )
        none = clips.for_blank(
            Blank(OPPOSITE, "øre"), say=True, family_field="", media=tmp_path
        )

        assert [Path(p).name for p in said] == ["synonym-e.mp3"]
        assert none == ()

    def test_off_nothing_is_said_before_them(self, tmp_path):
        clips = _clips(tmp_path)

        assert (
            clips.for_blank(
                Blank(SYNONYM, "sturdy"), say=False, family_field="", media=tmp_path
            )
            == ()
        )

    def test_the_word_family_plays_the_notes_own_sentence(self, tmp_path):
        clips = _clips(tmp_path)
        media = tmp_path / "media"
        media.mkdir()
        (media / "fam-robust.mp3").write_bytes(b"mp3")

        said = clips.for_blank(
            Blank(FAMILY, "robustness"),
            say=False,
            family_field='<audio controls src="fam-robust.mp3"></audio>',
            media=media,
        )

        assert said == (str(media / "fam-robust.mp3"),)

    def test_a_sentence_file_missing_from_media_plays_the_bundled_clip(self, tmp_path):
        clips = _clips(tmp_path)
        media = tmp_path / "media"
        media.mkdir()

        said = clips.for_blank(
            Blank(FAMILY, "robustness"),
            say=True,
            family_field="[sound:gone.mp3]",
            media=media,
        )

        assert [Path(p).name for p in said] == [FAMILY_CLIP]

    def test_without_it_the_bundled_word_family_clip(self, tmp_path):
        clips = _clips(tmp_path)

        said = clips.for_blank(
            Blank(FAMILY, "robustness"), say=True, family_field="", media=tmp_path
        )

        assert [Path(p).name for p in said] == [FAMILY_CLIP]


class TestTheFieldsAudio:
    def test_a_player_and_a_sound_tag_name_their_file(self):
        assert PromptClips.audio_file('<audio src="a.mp3"></audio>') == "a.mp3"
        assert PromptClips.audio_file("[sound:b.mp3]") == "b.mp3"

    def test_a_path_or_a_url_is_not_one_of_the_notes_files(self):
        assert PromptClips.audio_file('<audio src="../x.mp3">') == ""
        assert PromptClips.audio_file('<audio src="https://x/y.mp3">') == ""
        assert PromptClips.audio_file("") == ""


class TestTheBundledClips:
    def test_every_letter_of_both_kinds_ships_with_the_sample(self):
        folder = PromptClips.bundled().folder
        names = {p.name for p in folder.glob("*.mp3")}

        letters = "abcdefghijklmnopqrstuvwxyz"
        assert {f"synonym-{c}.mp3" for c in letters} <= names
        assert {f"opposite-{c}.mp3" for c in letters} <= names
        assert FAMILY_CLIP in names
