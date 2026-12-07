"""The note-type picker's decisions, headless: what it offers, adds, lists and marks missing.

:class:`~omnia.gui.shell.kit.note_type_picker.NoteTypePicker` only draws what
:class:`~omnia.gui.shell.kit.note_type_selection.NoteTypeSelection` decides, so these pin the picker's
behaviour without Qt.
"""

from __future__ import annotations

from omnia.gui.shell.kit.note_type_selection import NoteTypeSelection, PickerTexts

_COLLECTION = ["Basic", "AnkiVocabulary", "Phrasal Verbs", "Basic (and reversed card)"]


class TestSearch:
    def test_a_blank_query_offers_every_unchosen_note_type_in_collection_order(self):
        selection = NoteTypeSelection(_COLLECTION, ["Phrasal Verbs"])

        assert selection.addable() == [
            "Basic",
            "AnkiVocabulary",
            "Basic (and reversed card)",
        ]

    def test_the_query_matches_anywhere_in_the_name_ignoring_case(self):
        selection = NoteTypeSelection(_COLLECTION, [])

        assert selection.addable("VERB") == ["Phrasal Verbs"]
        assert selection.addable("basic") == ["Basic", "Basic (and reversed card)"]
        assert selection.addable("  vocab ") == ["AnkiVocabulary"]

    def test_a_chosen_note_type_is_not_offered_in_any_spelling(self):
        selection = NoteTypeSelection(_COLLECTION, ["  ankivocabulary "])

        assert "AnkiVocabulary" not in selection.addable()

    def test_a_query_matching_nothing_offers_nothing(self):
        assert NoteTypeSelection(_COLLECTION, []).addable("cloze") == []


class TestResolve:
    def test_an_exact_name_in_any_case_wins_over_longer_matches(self):
        selection = NoteTypeSelection(_COLLECTION, [])

        assert selection.resolve("basic") == "Basic"

    def test_a_fragment_matching_one_note_type_picks_it(self):
        assert NoteTypeSelection(_COLLECTION, []).resolve("phras") == "Phrasal Verbs"

    def test_an_ambiguous_fragment_picks_nothing(self):
        assert NoteTypeSelection(_COLLECTION, []).resolve("as") is None

    def test_blank_or_unknown_text_picks_nothing(self):
        selection = NoteTypeSelection(_COLLECTION, [])

        assert selection.resolve("   ") is None
        assert selection.resolve("Cloze") is None

    def test_an_already_chosen_name_does_not_resolve(self):
        # Several Qt signals deliver one pick; the repeat must be a no-op — not a fragment
        # match on "Basic (and reversed card)".
        assert NoteTypeSelection(_COLLECTION, ["Basic"]).resolve("Basic") is None
        assert NoteTypeSelection(_COLLECTION, ["Basic"]).resolve(" basic") is None


class TestAddRemove:
    def test_add_chooses_the_resolved_name_and_returns_it(self):
        selection = NoteTypeSelection(_COLLECTION, [])

        assert selection.add("vocab") == "AnkiVocabulary"
        assert selection.chosen() == ["AnkiVocabulary"]
        assert selection.is_chosen("ankivocabulary")

    def test_adding_twice_is_a_no_op(self):
        selection = NoteTypeSelection(_COLLECTION, [])
        selection.add("Basic")

        assert selection.add("Basic") is None
        assert selection.chosen() == ["Basic"]

    def test_a_name_outside_the_collection_cannot_be_added(self):
        selection = NoteTypeSelection(_COLLECTION, [])

        assert selection.add("Made Up") is None
        assert selection.chosen() == []

    def test_remove_in_any_spelling_and_report_whether_it_was_chosen(self):
        selection = NoteTypeSelection(_COLLECTION, ["Basic"])

        assert selection.remove(" BASIC ") is True
        assert selection.remove("Basic") is False
        assert selection.chosen() == []
        assert "Basic" in selection.addable()


class TestOrder:
    def test_chosen_follows_collection_order_not_order_of_adding(self):
        # A save lists them exactly as the old tick-list did, whatever order they were added in.
        selection = NoteTypeSelection(_COLLECTION, [])
        for name in ("Phrasal Verbs", "Basic", "AnkiVocabulary"):
            selection.add(name)

        assert selection.chosen() == ["Basic", "AnkiVocabulary", "Phrasal Verbs"]

    def test_a_chosen_name_keeps_the_spelling_it_was_given(self):
        # A dialog storing settings under "vocab" must read "vocab" back, not a rewrite.
        selection = NoteTypeSelection(["Vocab"], ["vocab"])

        assert selection.chosen() == ["vocab"]
        assert not selection.is_missing("vocab")

    def test_repeats_and_blanks_in_the_starting_choice_are_ignored(self):
        selection = NoteTypeSelection(_COLLECTION, ["Basic", "basic", " ", ""])

        assert selection.chosen() == ["Basic"]


class TestMissing:
    def test_a_chosen_name_the_collection_lacks_stays_listed_after_the_present_ones(
        self,
    ):
        selection = NoteTypeSelection(_COLLECTION, ["Gone", "Basic", "Old Vocab"])

        assert selection.chosen() == ["Basic", "Gone", "Old Vocab"]
        assert selection.is_missing("Gone") and selection.is_missing("Old Vocab")
        assert not selection.is_missing("Basic")

    def test_a_missing_name_is_never_offered_and_can_be_removed(self):
        selection = NoteTypeSelection(_COLLECTION, ["Gone"])

        assert "Gone" not in selection.addable()
        assert selection.remove("Gone")
        assert selection.add("Gone") is None

    def test_the_row_label_marks_only_missing_names(self):
        selection = NoteTypeSelection(_COLLECTION, ["Gone", "Basic"])
        texts = PickerTexts(missing_suffix=" (gone)")

        assert selection.label("Gone", texts) == "Gone (gone)"
        assert selection.label("Basic", texts) == "Basic"
