"""AnkiVocabulary's ≈ / ≠ relations: picked closest first, never the word itself, kept up to date.

The picker is the sample's own ``pick-relation`` tool, compiled the way Smart Notes compiles it;
the notes are generic (a word, a few synonyms), never anyone's study material.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.components import services
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    NotApplicable,
    Produced,
    ToolRequest,
)
from omnia.plugins.samples.sample_library.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.install.coordinator import SampleLibrary
from omnia.plugins.samples.sample_library.install.installer import (
    InstallMode,
    InstallPlan,
)
from omnia.plugins.samples.sample_library.install.smart_notes_entry import (
    DERIVED_REFRESH_SERVICE,
)
from tests.conftest import REPO_ROOT

SHIPPED = REPO_ROOT / "docs" / "samples"


@pytest.fixture(scope="module")
def sample():
    return SampleCatalog(SHIPPED).get("ankivocabulary")


@pytest.fixture(scope="module")
def picker(sample, tmp_path_factory):
    from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
        UserToolLoader,
    )
    from omnia.plugins.intelligence.smart_notes.toolbox.user.source import (
        UserToolSource,
    )
    from omnia.plugins.intelligence.smart_notes.toolbox.user.store import (
        UserToolStore,
    )

    loader = UserToolLoader(UserToolStore(tmp_path_factory.mktemp("tools")))
    tool_cls = loader.compile_tool(
        UserToolSource.parse("pick-relation", sample.tools["pick-relation"])
    )
    return tool_cls()


def _rows(sample):
    return {row["field"]: row for row in sample.smart_notes_entry["fields"]}


def _pick(picker, sample, field, **fields):
    params = _rows(sample)[field]["tools"][0]["params"]
    return picker.run(ToolRequest(rule=None, fields=fields, params=params), None)


def _ul(*items):
    return "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


class TestThePicker:
    def test_the_closest_synonym_is_the_first_word_that_is_not_the_word(
        self, picker, sample
    ):
        outcome = _pick(
            picker,
            sample,
            "Relation (synonym)",
            Word="glad",
            Synonyms=_ul("glad (ɡlæd)", "cheerful (ˈtʃɪrfəl)", "happy"),
        )

        assert isinstance(outcome, Produced)
        assert outcome.result.text == "cheerful"

    def test_its_gloss_is_the_picked_words(self, picker, sample):
        outcome = _pick(
            picker,
            sample,
            "Relation (synonym, vi)",
            Word="glad",
            Synonyms=_ul("glad", "cheerful", "happy"),
            **{
                "Synonyms (explained)": _ul(
                    "glad (ɡlæd) (vui): the word",
                    "cheerful (ˈtʃɪrfəl) (vui vẻ): brighter",
                )
            },
        )

        assert outcome.result.text == "vui vẻ"

    def test_the_closest_antonym_comes_first_too(self, picker, sample):
        outcome = _pick(
            picker,
            sample,
            "Relation (antonym)",
            Word="glad",
            Antonyms=_ul("sad", "upset"),
        )

        assert outcome.result.text == "sad"

    def test_a_word_listed_twice_counts_once_and_case_does_not_matter(
        self, picker, sample
    ):
        outcome = _pick(
            picker,
            sample,
            "Relation (synonym)",
            Word="Glad",
            Synonyms=_ul("glad", "GLAD", "cheerful"),
        )

        assert outcome.result.text == "cheerful"

    def test_a_list_of_only_the_word_yields_nothing(self, picker, sample):
        outcome = _pick(
            picker, sample, "Relation (synonym)", Word="glad", Synonyms=_ul("glad")
        )

        assert isinstance(outcome, NotApplicable)


class TestTheSmartNotesEntry:
    def test_the_cheap_derived_rows_follow_their_sources(self, sample):
        for name, row in _rows(sample).items():
            tools = {tool["tool"] for tool in row["tools"]}
            if tools & {"user:pick-relation", "user:extract-audio-file-name"}:
                assert row["depends_on"], name
                assert all(dep.get("recompute") for dep in row["depends_on"]), name

    def test_the_relation_voices_follow_their_relation(self, sample):
        rows = _rows(sample)
        for kind in ("synonym", "antonym", "family"):
            row = rows[f"Relation ({kind} audio)"]
            assert row["depends_on"] == [
                {
                    "auto": False,
                    "field": f"Relation ({kind})",
                    "kind": "hard",
                    "recompute": True,
                }
            ]

    def test_the_ai_rows_never_follow(self, sample):
        # Following an AI row would spend an LLM request on every change of its source.
        for name in ("Word (quiz)", "Synonyms (explained)", "Antonyms (explained)"):
            assert not any(
                dep.get("recompute") for dep in _rows(sample)[name]["depends_on"]
            )

    def test_both_relations_are_picked_from_the_front_of_their_lists(self, sample):
        rows = _rows(sample)
        for name in (
            "Relation (synonym)",
            "Relation (synonym, vi)",
            "Relation (antonym)",
            "Relation (antonym, vi)",
        ):
            assert rows[name]["tools"][0]["params"]["which"] == "first", name

    def test_the_lists_never_hold_the_word_and_rank_by_fit_closest_first(self, sample):
        rows = _rows(sample)
        for name in ("Synonyms", "Antonyms"):
            prompt = rows[name]["prompt"]
            assert "Never list {{Word}} itself" in prompt, name
            assert "in place of {{Word}}" in prompt, name
            assert "comes first" in prompt, name
        for name in ("Synonyms (explained)", "Antonyms (explained)"):
            prompt = rows[name]["prompt"]
            assert "exactly the order given above" in prompt, name
            assert "leave it out" in prompt, name
        assert "Closest antonym" in rows["Word (quiz)"]["prompt"]
        assert "opposite antonym" not in rows["Word (quiz)"]["prompt"]

    def test_the_lists_ask_for_the_sense_the_part_of_speech_and_true_relations(
        self, sample
    ):
        rows = _rows(sample)
        for name in ("Synonyms", "Antonyms"):
            prompt = rows[name]["prompt"]
            assert "Same part of speech" in prompt, name
            assert "This sense only" in prompt, name
            assert "inflection or spelling variant" in prompt, name
        assert "True synonyms only" in rows["Synonyms"]["prompt"]
        antonyms = rows["Antonyms"]["prompt"]
        assert "True opposites only" in antonyms
        assert "output nothing at all" in antonyms
        assert "{{Synonyms}}" in antonyms
        assert "direct opposite formed from it" in antonyms

    def test_the_lists_are_cleaned_and_antonyms_wait_for_the_synonyms(self, sample):
        rows = _rows(sample)
        assert rows["Synonyms"]["list_cleanup"] == {
            "exclude_field": "",
            "head_field": "",
        }
        assert rows["Antonyms"]["list_cleanup"]["exclude_field"] == "Synonyms"
        assert {"auto": False, "field": "Synonyms", "kind": "soft"} in rows["Antonyms"][
            "depends_on"
        ]

    def test_installed_copies_are_offered_this_update(self, sample):
        assert sample.manifest.is_newer_than("1.6.0")
        assert sample.manifest.changes.get(sample.manifest.version) is not None

    def test_the_cards_walk_both_lists_from_the_front(self, sample):
        for template in sample.note_type.templates:
            for side in (template.front, template.back):
                assert 'entries(".rlAnt").reverse()' not in side


class TestTheUpdateRefreshesExistingNotes:
    @pytest.fixture
    def refresher(self):
        asked: list[str] = []
        published = SimpleNamespace(
            refresh_note_type=lambda name: asked.append(name) or True
        )
        services.provide(DERIVED_REFRESH_SERVICE, published)
        yield asked
        services.revoke(DERIVED_REFRESH_SERVICE)

    @staticmethod
    def _plan(mode):
        return InstallPlan(
            "ankivocabulary", mode, "My Vocab", diff=None, smart_notes=None
        )

    def test_an_update_asks_smart_notes_to_refresh_its_note_type(
        self, sample, refresher
    ):
        assert SampleLibrary.refresh_derived_fields(
            sample, self._plan(InstallMode.UPDATE)
        )
        assert refresher == ["My Vocab"]

    def test_a_fresh_install_has_no_notes_to_refresh(self, sample, refresher):
        assert not SampleLibrary.refresh_derived_fields(
            sample, self._plan(InstallMode.CREATE)
        )
        assert refresher == []

    def test_nothing_happens_while_smart_notes_is_off(self, sample):
        assert not SampleLibrary.refresh_derived_fields(
            sample, self._plan(InstallMode.UPDATE)
        )

    def test_the_service_name_is_smart_notes_own(self):
        from omnia.plugins.intelligence.smart_notes.generation.derived import (
            DERIVED_REFRESH_SERVICE as SMART_NOTES_NAME,
        )

        assert DERIVED_REFRESH_SERVICE == SMART_NOTES_NAME
