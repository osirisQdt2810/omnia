"""The samples that actually ship under ``samples/``.

The catalog SKIPS a broken sample with a log line — right for a user, silent for a developer.
So the shipped folder is held to the stricter standard here: nothing in it may be broken, the
Smart Notes entry must parse with Smart Notes' OWN model (the library carries it as raw JSON
and cannot check that itself), and every shipped tool must compile with Smart Notes' own
loader — a tool that fails there installs cleanly and then fails every generation.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omnia.plugins.sample_library.catalog import SampleCatalog

SHIPPED = Path(__file__).resolve().parents[3] / "samples"


@pytest.fixture(scope="module")
def catalog():
    return SampleCatalog(SHIPPED)


class TestTheShippedLibrary:
    def test_nothing_shipped_is_broken(self, catalog):
        assert catalog.broken == {}

    def test_ankivocabulary_is_listed_and_installable(self, catalog):
        [visible] = catalog.samples()

        assert visible.id == "ankivocabulary"
        assert visible.installable
        assert visible.note_type.name == "AnkiVocabulary"
        assert [t.name for t in visible.note_type.templates] == [
            "Word -> Mean",
            "Mean->Word",
            "Word web",
        ]

    def test_interview_speaking_is_hidden_and_not_installable(self, catalog):
        speaking = catalog.get("interview-speaking")

        assert speaking.manifest.hidden
        assert not speaking.installable
        assert "coming soon" in speaking.guide.lower()

    def test_the_guide_covers_every_card_and_marks_speaking_as_coming(self, catalog):
        guide = catalog.get("ankivocabulary").guide

        for heading in (
            "Word -> Mean",
            "Mean->Word",
            "Word web",
            "Speaking (coming soon)",
        ):
            assert heading in guide

    def test_the_roles_match_word_masterys_vocabulary(self, catalog):
        roles = catalog.get("ankivocabulary").manifest.word_mastery

        assert roles.core_templates == ("Word -> Mean", "Mean->Word")
        assert roles.truth_templates == ("Mean->Word",)
        assert roles.relation_templates == ("Word web",)


class TestTheVocabularyNoteTypeWorksInAnki:
    def test_the_first_field_is_the_word(self, catalog):
        # Anki refuses a note whose FIRST field is empty, and checks duplicates on it; with an
        # empty "Note ID" first, the Add dialog would refuse every new word.
        sample = catalog.get("ankivocabulary")

        assert sample.note_type.fields[0] == "Word"
        assert sample.note_type.sort_field == "Word"
        assert sample.smart_notes_entry["base_field"] == "Word"
        assert "Note ID" in sample.note_type.fields


class TestNothingPrivateShips:
    """A sample goes to strangers: no one's own endpoint, prompt URL, layout or decks."""

    @pytest.fixture(scope="class")
    def public(self):
        from omnia.plugins.sample_library.exporter import public_provider_names

        return public_provider_names()

    @pytest.mark.parametrize("sample_id", ["ankivocabulary"])
    def test_every_row_uses_the_default_or_a_public_provider(
        self, catalog, public, sample_id
    ):
        for row in catalog.get(sample_id).smart_notes_entry["fields"]:
            provider = row.get("provider", "")
            assert provider == "" or provider in public, row["field"]
            assert not provider.startswith("custom:"), row["field"]
            assert "http" not in row.get("prompt", ""), row["field"]

    @pytest.mark.parametrize("sample_id", ["ankivocabulary"])
    def test_no_layout_and_no_decks(self, catalog, sample_id):
        entry = catalog.get(sample_id).smart_notes_entry

        assert entry.get("node_positions", {}) == {}
        assert entry.get("decks", []) == []


class TestAgainstSmartNotes:
    def test_the_entry_parses_with_smart_notes_own_model(self, catalog):
        from omnia.plugins.smart_notes.config import SmartNotesNoteTypeConfig

        entry = catalog.get("ankivocabulary").smart_notes_entry
        config = SmartNotesNoteTypeConfig.parse_obj(entry)

        assert config.note_type == "AnkiVocabulary"
        assert config.base_field == "Word"

    @pytest.mark.parametrize(
        "slug",
        [
            "extract-audio-file-name",
            "extract-primary-meaning",
            "format-primary-meaning",
            "pick-relation",
        ],
    )
    def test_each_tool_compiles_with_smart_notes_own_loader(
        self, catalog, slug, tmp_path
    ):
        from omnia.plugins.smart_notes.engine.tools.user_tools import (
            UserToolLoader,
            UserToolSource,
            UserToolStore,
        )

        text = catalog.get("ankivocabulary").tools[slug]
        loader = UserToolLoader(UserToolStore(tmp_path))

        tool_cls = loader.compile_tool(UserToolSource.parse(slug, text))

        assert tool_cls is not None


class TestTheRolesParseWithWordMasterysOwnModel:
    """ADR-027: the library writes Word Mastery's ``note_types`` as raw JSON, so the result is
    pinned by parsing it with Word Mastery's own settings model."""

    def test_written_roles_read_back_as_the_shipped_card_types(self, catalog):
        from library_fakes import FakeRepo

        from omnia.plugins.sample_library.ledger import WordMasteryRolesLink
        from omnia.plugins.word_mastery.config import WordMasterySettings

        [sample] = catalog.samples()
        repo = FakeRepo()
        assert WordMasteryRolesLink(repo).write(
            sample.note_type.name, sample.manifest.word_mastery
        )

        settings = WordMasterySettings(**repo.raw_section("word_mastery"))
        roles = settings.note_type_map().roles(sample.note_type.name)

        assert roles is not None
        assert set(roles.relation_templates) == {"Word web"}
        assert set(roles.truth_templates) == {"Mean->Word"}
        assert set(roles.core_templates) == {"Word -> Mean", "Mean->Word"}
