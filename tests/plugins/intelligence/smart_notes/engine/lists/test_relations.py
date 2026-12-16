"""One parser for a synonym / antonym list: word, IPA, Vietnamese gloss and explanation.

The words are generic (a word and a few synonyms), never anyone's study material.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.lists import RelationList


def _ul(*items: str) -> str:
    return "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


class TestAnItem:
    def test_a_full_item_has_every_part(self):
        (item,) = RelationList(_ul("scared (skɛrd) (sợ hãi): more informal")).items

        assert (item.word, item.ipa, item.vi, item.explanation) == (
            "scared",
            "skɛrd",
            "sợ hãi",
            "more informal",
        )

    def test_without_the_gloss_the_lone_parentheses_are_the_ipa(self):
        (item,) = RelationList(_ul("scared (skɛrd)")).items

        assert (item.word, item.ipa, item.vi) == ("scared", "skɛrd", "")

    def test_without_the_ipa_the_lone_parentheses_are_the_gloss(self):
        (item,) = RelationList(_ul("scared (sợ hãi): more informal")).items

        assert (item.word, item.ipa, item.vi, item.explanation) == (
            "scared",
            "",
            "sợ hãi",
            "more informal",
        )

    def test_a_bare_word_and_a_word_with_only_an_explanation(self):
        bare, explained = RelationList(_ul("scared", "afraid: more formal")).items

        assert (bare.word, bare.explanation) == ("scared", "")
        assert (explained.word, explained.explanation) == ("afraid", "more formal")

    def test_markup_and_entities_are_read_as_text(self):
        (item,) = RelationList(_ul("<b>scared</b>&nbsp;(skɛrd)")).items

        assert item.word == "scared"
        assert item.html == "<li><b>scared</b>&nbsp;(skɛrd)</li>"


class TestAList:
    def test_an_empty_value_has_no_items(self):
        assert RelationList("").items == ()
        assert RelationList("<ul></ul>").items == ()
        assert RelationList(_ul(" ", "<br>")).items == ()

    def test_a_placeholder_is_read_as_written(self):
        assert RelationList("No antonyms found").words() == []
        assert RelationList(_ul("N/A")).words() == ["N/A"]

    def test_words_keep_the_order_and_count_a_repeat_once(self):
        value = _ul("happy (ˈhæpi)", "HAPPY", "cheerful (ˈtʃɪrfəl) (vui vẻ): brighter")

        assert RelationList(value).words() == ["happy", "cheerful"]

    def test_find_is_case_insensitive(self):
        found = RelationList(_ul("Cheerful (ˈtʃɪrfəl) (vui vẻ): brighter")).find(
            "cheerful"
        )

        assert found is not None and found.vi == "vui vẻ"
        assert RelationList(_ul("happy")).find("sad") is None
