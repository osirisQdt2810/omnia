"""A generated list loses the head word, its repeats and its excluded words — nothing else.

The words are generic (a word and a few synonyms or antonyms), never anyone's study material.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.lists import ListSanitiser


def _ul(*items: str) -> str:
    return "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


class TestTheHeadWord:
    def test_the_head_word_itself_is_dropped(self):
        cleaned = ListSanitiser("glad").clean(_ul("glad (ɡlæd)", "cheerful (ˈtʃɪrfəl)"))

        assert cleaned == _ul("cheerful (ˈtʃɪrfəl)")

    def test_a_simple_variant_of_it_is_dropped(self):
        cleaned = ListSanitiser("scatter").clean(
            _ul("disperse", "scattered", "Scatters", "spread")
        )

        assert cleaned == _ul("disperse", "spread")

    def test_a_phrase_built_on_it_is_dropped(self):
        cleaned = ListSanitiser("daytime").clean(
            _ul("day", "daytime hours", "daylight")
        )

        assert cleaned == _ul("day", "daylight")

    def test_a_morphological_opposite_is_not_the_word(self):
        assert ListSanitiser("formal").clean(_ul("informal")) == _ul("informal")

    def test_markup_around_the_head_word_does_not_hide_it(self):
        cleaned = ListSanitiser("<b>glad</b>&nbsp;").clean(_ul("<i>glad</i>", "happy"))

        assert cleaned == _ul("happy")


class TestRepeats:
    def test_a_word_listed_twice_counts_once_in_any_case(self):
        cleaned = ListSanitiser("glad").clean(_ul("happy (ˈhæpi)", "HAPPY", "joyful"))

        assert cleaned == _ul("happy (ˈhæpi)", "joyful")

    def test_a_variant_of_an_earlier_word_is_a_repeat(self):
        assert ListSanitiser("x").clean(_ul("cheer", "cheers")) == _ul("cheer")


class TestTheExcludedList:
    def test_an_antonym_that_is_also_a_synonym_is_dropped(self):
        synonyms = _ul("cost (kɔst)", "value (ˈvælju)")

        cleaned = ListSanitiser("price", synonyms).clean(
            _ul("value (ˈvælju)", "discount (ˈdɪskaʊnt)", "costs")
        )

        assert cleaned == _ul("discount (ˈdɪskaʊnt)")

    def test_a_list_that_loses_every_item_comes_back_empty(self):
        assert ListSanitiser("price", _ul("cost")).clean(_ul("cost", "price")) == ""


class TestWhatIsKept:
    def test_a_value_with_no_list_is_returned_unchanged(self):
        assert ListSanitiser("glad").clean("glad, happy") == "glad, happy"

    def test_text_around_the_list_and_its_attributes_are_kept(self):
        value = '<p>Synonyms</p><ul class="x"><li>glad</li><li>happy</li></ul>'

        assert ListSanitiser("glad").clean(value) == (
            '<p>Synonyms</p><ul class="x"><li>happy</li></ul>'
        )

    def test_order_and_item_markup_are_kept(self):
        value = _ul("<b>joyful</b> (ˈdʒɔɪfəl)", "happy", "content")

        assert ListSanitiser("glad").clean(value) == value


class TestPlaceholders:
    def test_a_plain_placeholder_becomes_empty(self):
        assert ListSanitiser("glad").clean("No antonyms found.") == ""

    def test_a_list_holding_only_a_placeholder_becomes_empty(self):
        for placeholder in ("N/A", "none", "-", "No true antonym in this sense"):
            assert ListSanitiser("glad").clean(_ul(placeholder)) == "", placeholder

    def test_case_does_not_matter(self):
        assert ListSanitiser("glad").clean(_ul("NONE", "n/a")) == ""

    def test_an_explained_placeholder_is_dropped_too(self):
        cleaned = ListSanitiser("glad").clean(
            _ul("No synonyms found: nothing fits", "happy (ˈhæpi) (vui): plainer")
        )

        assert cleaned == _ul("happy (ˈhæpi) (vui): plainer")

    def test_the_word_no_is_not_a_placeholder(self):
        value = _ul("no (noʊ) (không): the opposite answer")

        assert ListSanitiser("yes").clean(value) == value


class TestTheLength:
    def test_seven_items_are_cut_to_the_first_five(self):
        words = ["happy", "cheerful", "joyful", "merry", "jolly", "elated", "content"]

        assert ListSanitiser("glad").clean(_ul(*words)) == _ul(*words[:5])

    def test_a_two_item_list_is_kept(self):
        value = _ul("happy (ˈhæpi)", "cheerful (ˈtʃɪrfəl)")

        assert ListSanitiser("glad").clean(value) == value

    def test_the_cap_counts_only_kept_items(self):
        words = [
            "glad",
            "happy",
            "happy",
            "cheerful",
            "joyful",
            "merry",
            "jolly",
            "elated",
        ]

        assert ListSanitiser("glad").clean(_ul(*words)) == _ul(
            "happy", "cheerful", "joyful", "merry", "jolly"
        )


class TestTheExplainedFormat:
    def test_the_head_word_is_removed_from_an_explained_list(self):
        cleaned = ListSanitiser("scared").clean(
            _ul(
                "scared (skɛrd) (sợ hãi): the word itself",
                "afraid (əˈfreɪd) (sợ): more formal than scared",
            )
        )

        assert cleaned == _ul("afraid (əˈfreɪd) (sợ): more formal than scared")

    def test_an_explanation_naming_the_head_word_does_not_drop_the_item(self):
        value = _ul("cheerful: brighter than glad")

        assert ListSanitiser("glad").clean(value) == value
