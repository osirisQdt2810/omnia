"""The Word Mastery settings dialog's pure parts: help coverage, unit conversions, language.

The dialog itself needs Qt; what it shows is decided here, headless: every setting it draws has
a full explanation in every language, every term those explanations link to is defined, the
units the learner sees convert back to exactly what is stored, and the EN / VI choice is kept.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path
from typing import Any

import pytest

from omnia.core.config.schema import schema_from_model
from omnia.gui.word_mastery.fields import (
    NOT_IN_SECTIONS,
    NOTE_TYPE_SETTINGS,
    SECTIONS,
    ShownValue,
    Unit,
)
from omnia.gui.word_mastery.help_content import (
    DEFAULT_LANGUAGE,
    LANGUAGES,
    SETTING_SCHEME,
    TERM_SCHEME,
    HelpBook,
    HelpLanguage,
)
from omnia.plugins.word_mastery.config import NoteTypeMap, WordMasterySettings

_BOOK = HelpBook.shipped()
_DRAWN = [key for section in SECTIONS for key in section.keys]
# Every setting with a help page: the flat ones and the per-note-type ones.
_HELPED = [*_DRAWN, *NOTE_TYPE_SETTINGS]
_FIELDS = {field.key: field for field in schema_from_model(WordMasterySettings)}


def _all_markdown(language: str) -> dict[str, str]:
    """Every authored text of ``language``, by a name that says where it came from."""
    text = _BOOK.text(language)
    found = {}
    for key, help_ in text.settings.items():
        for part, body in zip(
            ("what", "effect", "example"), help_.sections(), strict=True
        ):
            found[f"setting {key} {part}"] = body
    for term, entry in text.glossary.items():
        found[f"term {term}"] = entry.definition + "\n" + entry.more
    for key, value in text.ui.items():
        found[f"ui {key}"] = value
    return found


def _dialog_module() -> Any:
    """Import the dialog module against the shared Qt stubs (there is no Qt to build it)."""
    # load the shared Qt stubs by path: "tests" is not a package and tests/gui is only on
    # sys.path when that folder happens to be collected first
    stubs = Path(__file__).resolve().parents[2] / "gui" / "aqt_stubs.py"
    spec = importlib.util.spec_from_file_location("aqt_stubs", stubs)
    aqt_stubs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(aqt_stubs)
    aqt_stubs.install_gui_stubs()
    from omnia.gui.word_mastery import dialog

    return dialog


class _Repo:
    """Just the two config calls :class:`HelpLanguage` makes."""

    def __init__(self, sections: dict[str, dict[str, Any]] | None = None) -> None:
        self.sections = sections or {}
        self.writes: list[tuple[str, dict[str, Any]]] = []

    def raw_section(self, section: str) -> dict[str, Any]:
        return dict(self.sections.get(section, {}))

    def update_section(self, section: str, values: dict[str, Any]) -> None:
        self.writes.append((section, dict(values)))
        self.sections.setdefault(section, {}).update(values)


class TestSections:
    def test_every_flat_setting_is_drawn_exactly_once(self):
        # A field added to the model without a row would silently never be editable.
        assert len(_DRAWN) == len(set(_DRAWN))
        assert set(_DRAWN) == set(_FIELDS) - NOT_IN_SECTIONS

    def test_units_match_the_stored_types(self):
        for section in SECTIONS:
            for row in section.rows:
                field = _FIELDS[row.key]
                if row.unit in (Unit.PERCENT, Unit.POINTS):
                    assert field.kind == "float" and field.maximum <= 1.0, row.key
                elif row.unit is Unit.SWITCH:
                    assert field.kind == "bool", row.key
                elif row.unit in (Unit.SECONDS, Unit.WORDS):
                    assert field.kind == "int", row.key
                else:
                    assert field.kind == "float", row.key


class TestHelpCoverage:
    @pytest.mark.parametrize("language", LANGUAGES)
    def test_every_drawn_setting_has_all_four_sections(self, language):
        text = _BOOK.text(language)
        assert text.code == language
        assert set(text.settings) == set(_HELPED)
        for key in _HELPED:
            help_ = text.settings[key]
            assert help_.label.strip(), key
            assert all(part.strip() for part in help_.sections()), key
            # The fourth section, "Terms used", is read off the text: it must not be empty.
            assert _BOOK.terms_used(key, language), key

    @pytest.mark.parametrize("language", LANGUAGES)
    def test_a_setting_page_has_every_heading_and_term(self, language):
        ui = _BOOK.text(language).ui
        for key in _HELPED:
            page = _BOOK.setting_markdown(key, language, facts="Now: 85 %")
            for heading in ("what", "effect", "example", "terms"):
                assert f"### {ui[heading]}" in page, (key, heading)
            assert "*Now: 85 %*" in page
            for term in _BOOK.terms_used(key, language):
                assert f"](term:{term})**" in page

    @pytest.mark.parametrize("language", LANGUAGES)
    def test_every_linked_term_and_setting_exists(self, language):
        text = _BOOK.text(language)
        for where, body in _all_markdown(language).items():
            for scheme, target in HelpBook.links(body):
                if scheme == TERM_SCHEME:
                    assert target in text.glossary, (where, target)
                else:
                    assert scheme == SETTING_SCHEME
                    assert target in text.settings, (where, target)

    def test_every_language_covers_the_same_terms_and_strings(self):
        english = _BOOK.text("en")
        for language in LANGUAGES:
            text = _BOOK.text(language)
            assert list(text.glossary) == list(english.glossary), language
            assert set(text.ui) == set(english.ui), language
            assert set(text.sections) == {s.id for s in SECTIONS}, language
            assert set(text.units) == {unit.value for unit in Unit}, language
            for term, entry in text.glossary.items():
                assert entry.title.strip() and entry.definition.strip(), term

    @pytest.mark.parametrize("language", LANGUAGES)
    def test_the_formats_row_has_its_label_and_its_glossary_entry(self, language):
        # The dialog links the per-note-type formats row to this term by name.
        text = _BOOK.text(language)
        assert text.ui["formats_label"].strip()
        entry = text.glossary["supported_formats"]
        assert "format_wanted" in entry.more

    def test_vietnamese_is_not_a_copy_of_english(self):
        english, vietnamese = _BOOK.text("en"), _BOOK.text("vi")
        for key in _HELPED:
            assert vietnamese.settings[key].what != english.settings[key].what, key

    def test_the_facts_line_takes_every_placeholder(self):
        for language in LANGUAGES:
            line = (
                _BOOK.text(language)
                .ui["facts"]
                .format(current="85 %", default="80 %", key="k", stored="0.85")
            )
            assert "85 %" in line and "0.85" in line

    def test_terms_used_follow_first_mention_without_repeats(self):
        terms = _BOOK.terms_used("transfer_retrievability", "en")
        assert terms == ["retrievability", "stage", "desired_retention"]

    def test_a_term_page_links_related_terms_but_not_itself(self):
        page = _BOOK.term_markdown("retrievability", "en")
        assert "## Retrievability" in page
        assert "(term:stability)" in page
        assert "(term:retrievability)" not in page

    def test_the_glossary_links_every_term(self):
        for language in LANGUAGES:
            page = _BOOK.glossary_markdown(language)
            for term in _BOOK.text(language).glossary:
                assert f"](term:{term})" in page, (language, term)

    def test_an_unknown_language_reads_as_english(self):
        assert _BOOK.text("fr") is _BOOK.text(DEFAULT_LANGUAGE)


class TestUnits:
    def test_percentages_round_trip_every_stored_permille(self):
        for permille in range(1001):
            stored = permille / 1000
            for unit in (Unit.PERCENT, Unit.POINTS):
                assert unit.stored(unit.shown(stored)) == stored, (unit, stored)

    def test_every_shown_percentage_round_trips(self):
        for tenths in range(1001):
            shown = tenths / 10
            assert Unit.PERCENT.shown(Unit.PERCENT.stored(shown)) == shown

    def test_the_shipped_defaults_show_as_learners_read_them(self):
        assert Unit.PERCENT.shown(0.85) == 85.0
        assert Unit.POINTS.shown(0.03) == 3.0
        assert Unit.SECONDS.shown(12000) == 12.0
        assert Unit.DAYS.shown(21.0) == 21.0

    def test_seconds_round_trip_to_whole_milliseconds(self):
        for ms in range(0, 600_001, 100):
            stored = Unit.SECONDS.stored(Unit.SECONDS.shown(ms))
            assert stored == ms and isinstance(stored, int)
        assert Unit.SECONDS.stored(12.5) == 12500

    def test_days_and_words_round_trip(self):
        for tenths in range(0, 5001):
            days = tenths / 10
            assert Unit.DAYS.stored(Unit.DAYS.shown(days)) == days
        assert Unit.WORDS.stored(Unit.WORDS.shown(10)) == 10
        assert isinstance(Unit.WORDS.stored(10.0), int)

    def test_numbers_use_a_dot_and_no_padding(self):
        assert Unit.PERCENT.text(85.0, " %") == "85 %"
        assert Unit.PERCENT.text(85.5, " %") == "85.5 %"
        assert Unit.DAYS.text(4.0, " days") == "4 days"
        assert Unit.WORDS.text(10, " words") == "10 words"
        assert Unit.POINTS.text(0.0) == "0"
        assert Unit.DAYS.text(-0.0) == "0"


class TestShownValue:
    def test_an_untouched_value_is_stored_back_exactly(self):
        # More precision than the box shows: rounding it would rewrite it on every Save.
        value = ShownValue.of(Unit.PERCENT, 0.8555, 0.8)
        assert value.to_store(value.shown) == 0.8555

    def test_a_changed_value_is_converted(self):
        value = ShownValue.of(Unit.PERCENT, 0.85, 0.8)
        assert value.to_store(90.0) == 0.9
        assert ShownValue.of(Unit.SECONDS, 12000, 12000).to_store(15.0) == 15000

    def test_a_value_that_is_not_a_number_shows_the_default(self):
        for junk in ("0.85", None, True, [1], math.nan, math.inf):
            assert ShownValue.of(Unit.PERCENT, junk, 0.8).original == 0.8, junk

    def test_an_int_stored_for_a_float_setting_is_read(self):
        assert ShownValue.of(Unit.DAYS, 4, 4.0).shown == 4.0

    def test_a_switch_keeps_a_bool_and_falls_back_otherwise(self):
        assert ShownValue.of(Unit.SWITCH, False, True).original is False
        assert ShownValue.of(Unit.SWITCH, "no", True).original is True


class TestHelpLanguage:
    def test_english_until_one_is_chosen(self):
        assert HelpLanguage(_Repo()).get() == "en"

    def test_a_stored_choice_is_read(self):
        repo = _Repo({"word_mastery": {"help_language": "vi"}})
        assert HelpLanguage(repo).get() == "vi"

    def test_an_unreadable_value_reads_as_english(self):
        for junk in (3, "fr", "", None, ["vi"]):
            repo = _Repo({"word_mastery": {"help_language": junk}})
            assert HelpLanguage(repo).get() == "en", junk

    def test_a_choice_round_trips_and_writes_once(self):
        repo = _Repo({"word_mastery": {"hold_below": 0.7}})
        store = HelpLanguage(repo)

        store.set("vi")
        store.set("vi")

        assert store.get() == "vi"
        assert repo.writes == [("word_mastery", {"help_language": "vi"})]
        assert (
            repo.sections["word_mastery"]["hold_below"] == 0.7
        )  # merged, not replaced

    def test_an_unoffered_language_is_refused(self):
        repo = _Repo()
        with pytest.raises(ValueError):
            HelpLanguage(repo).set("fr")
        assert repo.writes == []

    def test_the_key_is_a_field_of_the_plugins_own_model(self):
        # HelpLanguage restates the section and key; the model must agree, or the value is
        # dropped as unknown on the next round trip through the settings model.
        assert HelpLanguage.SECTION == "word_mastery"
        assert HelpLanguage.KEY in WordMasterySettings.__fields__
        assert WordMasterySettings.parse_obj({}).help_language == DEFAULT_LANGUAGE
        stored = WordMasterySettings.parse_obj({"help_language": "vi"})
        assert stored.help_language == "vi"


class TestTheDialogModule:
    def test_imports_against_the_qt_stubs(self):
        dialog = _dialog_module()

        assert dialog.WordMasteryDialog.__name__ == "WordMasteryDialog"
        drawn = [section_id for column in dialog._COLUMNS for section_id in column]
        assert sorted(drawn) == sorted(section.id for section in SECTIONS)


class _FakeEditor:
    """A roles editor the user did not change (only what the save asks of it)."""

    is_touched = False


def _mastery_dialog(stored: dict[str, Any], collection: list[str]) -> Any:
    """The dialog with its Qt half faked out, loaded as the real constructor loads it.

    ``__new__`` skips ``QDialog.__init__``; the note-type picker is stood in for by the
    selection model it draws, which answers the same ``chosen()`` the save reads.
    """
    from omnia.gui.note_type_selection import NoteTypeSelection

    module = _dialog_module()
    dialog = module.WordMasteryDialog.__new__(module.WordMasteryDialog)
    dialog._section = {"note_types": stored}
    dialog._map = NoteTypeMap(stored)
    dialog._editors = {}
    dialog._overlay_editors = {}
    dialog._in_collection = list(collection)
    dialog._names = dialog._in_collection + [
        n for n in dialog._map.names() if n not in dialog._in_collection
    ]
    dialog._picker = NoteTypeSelection(collection, dialog._chosen_on_open())
    return dialog


@pytest.fixture
def templates(monkeypatch):
    """Every note type in the fake collection has a typed card and a relation card."""
    from omnia.core import anki_compat

    monkeypatch.setattr(
        anki_compat, "note_type_template_names", lambda _name: ["Typing", "Synonyms"]
    )
    monkeypatch.setattr(
        anki_compat, "note_type_typed_template_names", lambda _name: ["Typing"]
    )


class TestNoteTypeList:
    """The picker replaced the tick-list; the saved map must not notice."""

    _ROLES = {
        "enabled": True,
        "core_templates": ["Typing"],
        "relation_templates": ["Synonyms"],
        "truth_templates": ["Typing"],
        "a_future_key": 1,
    }

    def test_enabled_entries_are_listed_and_disabled_ones_offered(self):
        stored = {"Vocab": dict(self._ROLES), "Verbs": {"enabled": False}}

        dialog = _mastery_dialog(stored, ["Vocab", "Verbs", "Basic"])

        assert dialog._picker.chosen() == ["Vocab"]
        assert dialog._picker.addable() == ["Verbs", "Basic"]

    def test_an_untouched_save_writes_the_map_back_exactly(self):
        stored = {"Vocab": dict(self._ROLES), "Gone": {"enabled": True}}
        dialog = _mastery_dialog(stored, ["Vocab", "Basic"])
        dialog._editors["Vocab"] = _FakeEditor()  # selected on open, not changed

        assert dialog._note_types_to_save() == stored

    def test_removing_a_note_type_disables_it_and_keeps_its_roles(self):
        # The old untick: the entry stays, ``enabled`` flips, every other key is kept.
        stored = {"Vocab": dict(self._ROLES)}
        dialog = _mastery_dialog(stored, ["Vocab"])

        dialog._picker.remove("Vocab")

        assert dialog._note_types_to_save() == {
            "Vocab": {**self._ROLES, "enabled": False}
        }

    def test_adding_a_disabled_note_type_back_only_re_enables_it(self):
        stored = {"Vocab": {**self._ROLES, "enabled": False}}
        dialog = _mastery_dialog(stored, ["Vocab"])

        dialog._picker.add("vocab")

        assert dialog._note_types_to_save() == {"Vocab": dict(self._ROLES)}

    def test_adding_a_new_note_type_writes_its_offered_roles(self, templates):
        dialog = _mastery_dialog({}, ["Vocab", "Basic"])

        dialog._picker.add("Basic")

        assert dialog._note_types_to_save() == {
            "Basic": {
                "enabled": True,
                "core_templates": ["Typing", "Synonyms"],
                "relation_templates": [],
                "truth_templates": ["Typing"],
            }
        }

    def test_a_note_type_never_added_gets_no_entry(self):
        dialog = _mastery_dialog({}, ["Vocab", "Basic"])

        assert dialog._note_types_to_save() == {}

    def test_a_missing_note_type_stays_listed_and_is_saved_as_stored(self):
        stored = {"Gone": dict(self._ROLES)}
        dialog = _mastery_dialog(stored, ["Vocab"])

        assert dialog._picker.chosen() == ["Gone"]
        assert dialog._picker.is_missing("Gone")
        assert dialog._note_types_to_save() == stored


class TestSaveCheck:
    """Save stops only for note types added or changed in this dialog session."""

    _ENTRY = {"enabled": True, "core_templates": ["Typing"], "truth_templates": []}

    def _dialog(self, monkeypatch, found: dict[str, list[str]]):
        from omnia.plugins.word_mastery.setup_checks import SetupWarning

        dialog = _mastery_dialog(
            {"Vocab": dict(self._ENTRY), "Verbs": dict(self._ENTRY)},
            ["Vocab", "Verbs", "Basic"],
        )
        monkeypatch.setattr(
            dialog,
            "_checks_of",
            lambda name: [SetupWarning.of(code) for code in found.get(name, [])],
        )
        return dialog

    def test_problems_of_untouched_note_types_do_not_stop_the_save(self, monkeypatch):
        dialog = self._dialog(monkeypatch, {"Vocab": ["no_main"]})
        assert dialog._edited_names() == set()
        assert dialog._setup_confirmed() is True  # no box: nothing was changed

    def test_an_added_note_type_counts_as_edited(self, monkeypatch, templates):
        dialog = self._dialog(monkeypatch, {})
        dialog._picker.add("Basic")
        assert dialog._edited_names() == {"Basic"}

    def test_a_touched_editor_counts_as_edited(self, monkeypatch):
        dialog = self._dialog(monkeypatch, {})
        touched = _FakeEditor()
        touched.is_touched = True
        dialog._editors["Verbs"] = touched
        dialog._editors["Vocab"] = _FakeEditor()
        assert dialog._edited_names() == {"Verbs"}
