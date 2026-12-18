"""Level 2's live preview: one note's items per target, and their sounds (ItemPreview)."""

from __future__ import annotations

from omnia.gui.reviewing.word_mastery.level_two import ItemPreview
from omnia.plugins.reviewing.word_mastery.extraction import ItemReader
from omnia.plugins.reviewing.word_mastery.stages.levels.level_two import LevelTwoSpec

_SPEC = LevelTwoSpec.of(
    {
        "targets": [
            {
                "id": "a",
                "label": "Synonym",
                "field": "Synonyms",
                "sound_field": "Audio",
                "no_clip": "tts",
            },
            {"id": "b", "label": "Antonym", "field": "Antonyms", "no_clip": "none"},
        ]
    }
)
_NOTES = [
    (1, {"Synonyms": "", "Antonyms": ""}),
    (
        2,
        {
            "Synonyms": "tough; rally",
            "Antonyms": "fragile",
            "Audio": "[sound:tough.mp3]",
        },
    ),
]


class _Speech:
    def __init__(self) -> None:
        self.played: list[str] = []
        self.made: list[str] = []

    def cached(self, text: str) -> str:
        return "spoken.mp3" if text == "ready" else ""

    def prepare(self, text, then=None) -> None:
        self.made.append(text)

    def play(self, name: str) -> None:
        self.played.append(name)


class TestANote:
    def test_a_note_filling_a_target_with_each_items_sound(self):
        out = ItemPreview(ItemReader()).note(_SPEC, _NOTES)

        assert out["note"] == 2
        synonyms, antonyms = out["targets"]
        assert [(i["answer"], i["sound"]) for i in synonyms["items"]] == [
            ("tough", "clip"),
            ("rally", "tts"),
        ]
        assert synonyms["count"] == 2 and synonyms["sound"] is True
        assert antonyms["items"][0]["sound"] == "none" and antonyms["sound"] is False

    def test_no_note_fills_any_target(self):
        out = ItemPreview(ItemReader()).note(_SPEC, _NOTES[:1])

        assert out["note"] == 0
        assert [t["count"] for t in out["targets"]] == [0, 0]

    def test_another_note_is_shown_when_there_is_one(self):
        notes = [*_NOTES, (3, {"Synonyms": "hardy"})]

        seen = {
            ItemPreview(ItemReader()).note(_SPEC, notes, avoid=2)["note"]
            for _ in range(5)
        }

        assert seen == {3}


class TestPlaying:
    def test_a_clip_is_played_from_the_media_folder(self):
        speech = _Speech()

        assert ItemPreview(ItemReader(), speech).play(clip="tough.mp3") == {"ok": True}
        assert speech.played == ["tough.mp3"]

    def test_a_spoken_item_plays_its_copy_or_is_made_first(self):
        speech = _Speech()
        preview = ItemPreview(ItemReader(), speech)

        preview.play(text="ready")
        preview.play(text="rally")

        assert speech.played == ["spoken.mp3"] and speech.made == ["rally"]

    def test_nothing_plays_without_speech(self):
        assert ItemPreview(ItemReader()).play(clip="tough.mp3") == {"ok": False}
