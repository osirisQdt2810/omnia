"""The learner's own card for a word, out of what Word Lookup found."""

from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.player.looking import (
    ENGLISH,
    VIETNAMESE,
    MyCard,
)


def _card(title: str, note_type: str = "Words", **fields: str) -> dict:
    return {
        "note_id": 5,
        "note_type": note_type,
        "title": title,
        "fields": [
            {"name": name.replace("_", " "), "text": text, "kind": "text"}
            for name, text in fields.items()
        ],
    }


class TestMyCard:
    def test_it_is_the_card_about_the_word_not_one_that_mentions_it(self):
        found = {
            "cards": [
                _card("surf", Meaning="lướt", Example="He took a plunge."),
                _card("plunge", Meaning="lao xuống"),
            ]
        }

        card = MyCard.of(found, "plunge", VIETNAMESE)

        assert card is not None
        assert card.payload() == {
            "word": "plunge",
            "meaning": "lao xuống",
            "source": "Words",
        }

    def test_a_form_of_the_word_is_the_word(self):
        found = {"cards": [_card("7", Word="carry", Definition="to hold and take")]}

        card = MyCard.of(found, "carrying", VIETNAMESE)

        assert card is not None and card.word == "carry"

    def test_the_language_asked_for_comes_first(self):
        found = {"cards": [_card("bag", Meaning="a sack", Vietnamese="cái túi")]}

        assert [
            MyCard.of(found, "bag", language).meaning
            for language in (VIETNAMESE, ENGLISH)
        ] == ["cái túi", "a sack"]

    def test_a_card_that_says_no_meaning_is_none(self):
        assert MyCard.of({"cards": [_card("bag", Image="x")]}, "bag", ENGLISH) is None
        assert MyCard.of({}, "bag", ENGLISH) is None
