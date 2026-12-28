"""Each sample's pane: its item, its state and buttons, its features, its guide (item 11)."""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Optional

import pytest

from omnia.core.language.guides import GuideCatalog
from omnia.gui.samples.library.leads import CardFronts
from omnia.gui.samples.library.pane import TONES, SamplePanes
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
from omnia.plugins.samples.library.catalog import Sample, SampleCatalog
from omnia.plugins.samples.library.install.ledger import SampleStatus
from omnia.plugins.samples.library.install.note_type import NoteTypeNames
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.library_fakes import FakeRepo, write_member

_INTERVIEW = "Interview Speaking"
_HEADING = re.compile(r"^## (.+)$", re.MULTILINE)


class _Reader:
    """The collection, as a test says it is."""

    def __init__(
        self, names: tuple[str, ...] = (), same: Optional[NoteTypeNames] = None
    ) -> None:
        self.names = list(names)
        self.same = same

    def note_types(self) -> list[str]:
        return list(self.names)

    def same_name(self, _sample: Sample, _names: list[str]) -> Optional[NoteTypeNames]:
        return self.same

    def fronts(self, name):
        return CardFronts()

    def names_of(self, _name: str) -> Optional[NoteTypeNames]:
        return self.same


@pytest.fixture(scope="module")
def catalog() -> SampleCatalog:
    return SampleCatalog(REPO_ROOT / "docs" / "samples")


def _panes(
    catalog: SampleCatalog,
    tmp_path: Path,
    repo: Optional[FakeRepo] = None,
    reader: Optional[_Reader] = None,
) -> SamplePanes:
    return SamplePanes(
        repo or FakeRepo(),
        GuideCatalog(REPO_ROOT / "docs" / "guidance"),
        catalog=catalog,
        tools_dir=tmp_path / "tools",
        reader=reader or _Reader(),
    )


#: The collection the features' forms list: the sample's note type, and Basic.
_CHOICES = CollectionChoices(
    note_types=(_INTERVIEW, "Basic"),
    fields_by_note_type={_INTERVIEW: ("Prompt", "Answer"), "Basic": ("Front", "Back")},
)


def _ops(payload: dict) -> list[tuple[str, bool, bool]]:
    return [(a["op"], a["enabled"], a["primary"]) for a in payload["actions"]]


def _installed(sample: Sample, version: str = "") -> FakeRepo:
    return FakeRepo(
        {
            "sample_library": {
                "installed": {
                    sample.id: {
                        "version": version or sample.manifest.version,
                        "note_type": sample.note_type.name,
                        "tools": {},
                    }
                }
            }
        }
    )


class TestTheList:
    def test_every_listed_sample_is_an_item_with_its_status(self, catalog, tmp_path):
        models = _panes(catalog, tmp_path).models()

        # A sample still being prepared would be hidden: none ships that way.
        assert not any(m.hidden for m in models)
        assert [m.id for m in models] == [s.id for s in catalog.samples()]
        assert all(m.status == SampleStatus.NOT_INSTALLED.label for m in models)
        assert all(m.tone == "indigo" and m.has_guide for m in models)
        assert all(m.pane_id == "sample:" + m.id for m in models)

    def test_each_carries_the_button_its_status_points_at(self, catalog, tmp_path):
        models = {m.id: m for m in _panes(catalog, tmp_path).models()}

        assert models["ankivocabulary"].action.op == "install"
        assert models["ankivocabulary"].action.label == "Install"

    def test_an_installed_sample_has_no_button_to_press(self, catalog, tmp_path):
        sample = catalog.get("learning-quiz")
        panes = _panes(
            catalog,
            tmp_path,
            repo=_installed(sample),
            reader=_Reader((sample.note_type.name,)),
        )

        models = {m.id: m for m in panes.models()}

        assert models["learning-quiz"].action is None

    def test_every_status_has_a_tone_from_the_token_table(self):
        from omnia.gui.shell.kit import assets

        tokens = assets.read_asset(assets.__file__, "web", "tokens.css")
        assert set(TONES) == set(SampleStatus)
        for tone in TONES.values():
            assert f'[data-hue="{tone}"]' in tokens, tone

    def test_a_sample_being_prepared_has_its_pane_and_says_it_is_hidden(self, tmp_path):
        root = tmp_path / "samples"
        shutil.copytree(
            REPO_ROOT / "docs" / "samples" / "interview-speaking", root / "draft"
        )
        document = root / "draft" / "sample.md"
        manifest = document.read_text(encoding="utf-8")
        assert '"hidden": false' in manifest
        document.write_text(
            manifest.replace('"hidden": false', '"hidden": true', 1).replace(
                '"id": "interview-speaking"', '"id": "draft"', 1
            ),
            encoding="utf-8",
        )
        panes = _panes(SampleCatalog(root), tmp_path)

        (model,) = panes.models()

        assert (model.id, model.hidden) == ("draft", True)
        assert panes.sample_of_pane("sample:draft").id == "draft"
        assert panes.feature("thread_view").id == "thread_view"

    def test_a_pane_id_names_its_sample(self, catalog, tmp_path):
        panes = _panes(catalog, tmp_path)

        assert panes.sample_of_pane("sample:interview-speaking").title == _INTERVIEW
        assert panes.sample_of_pane("interview-speaking") is None
        assert panes.sample_of_pane("sample:nope") is None


_VOCAB = "AnkiVocabulary"


class TestTheButtons:
    def test_not_installed_offers_install_only(self, catalog, tmp_path):
        panes = _panes(catalog, tmp_path)
        payload = panes.payload(catalog.get("ankivocabulary"))

        assert payload["status"]["tone"] == "indigo"
        assert _ops(payload) == [("install", True, True)]

    def test_name_taken_offers_install_only(self, catalog, tmp_path):
        sample = catalog.get("ankivocabulary")
        same = NoteTypeNames(fields=(), templates=())
        panes = _panes(catalog, tmp_path, reader=_Reader((_VOCAB,), same))
        payload = panes.payload(sample)

        assert payload["status"]["label"] == "Another note type uses this name"
        assert _ops(payload) == [("install", True, True)]

    def test_already_in_the_collection_offers_mark_and_update(self, catalog, tmp_path):
        sample = catalog.get("ankivocabulary")
        same = NoteTypeNames(
            fields=tuple(sample.note_type.fields),
            templates=tuple(t.name for t in sample.note_type.templates),
        )
        panes = _panes(catalog, tmp_path, reader=_Reader((_VOCAB,), same))
        payload = panes.payload(sample)

        assert payload["status"]["label"] == "In your collection"
        assert payload["status"]["explanation"]
        assert _ops(payload) == [("mark", True, False), ("update", True, False)]
        assert "“AnkiVocabulary”" in payload["actions"][1]["tip"]

    def test_tools_missing_here_offers_only_the_tools(self, catalog, tmp_path):
        sample = next(s for s in catalog.samples() if s.tools)
        panes = _panes(
            catalog,
            tmp_path,
            repo=_installed(sample),
            reader=_Reader((sample.note_type.name,)),
        )
        payload = panes.payload(sample)

        assert _ops(payload) == [("tools", True, True)]
        assert payload["actions"][0]["label"] == "Install tools"

    def test_installed_offers_nothing(self, catalog, tmp_path):
        sample = catalog.get("ankivocabulary")
        (tmp_path / "tools").mkdir()
        for slug, text in sample.tools.items():
            (tmp_path / "tools" / f"{slug}.py").write_text(text, encoding="utf-8")
        panes = _panes(
            catalog,
            tmp_path,
            repo=_installed(sample),
            reader=_Reader((sample.note_type.name,)),
        )
        payload = panes.payload(sample)

        assert payload["status"]["tone"] == "green"
        assert _ops(payload) == []
        assert payload["version"] == f"version {sample.manifest.version}"

    def test_outdated_offers_update_only(self, catalog, tmp_path):
        sample = catalog.get("ankivocabulary")
        panes = _panes(
            catalog,
            tmp_path,
            repo=_installed(sample, "1.1.0"),
            reader=_Reader((sample.note_type.name,)),
        )
        payload = panes.payload(sample)

        assert payload["status"]["label"] == "Update available"
        assert _ops(payload) == [("update", True, True)]


class TestABundle:
    """ADR-107: Interview Prep is one pane for Learning Quiz and Interview Speaking."""

    def test_its_pane_lists_its_members_and_installs_them(self, catalog, tmp_path):
        payload = _panes(catalog, tmp_path).payload(catalog.get("interview-prep"))

        assert [m["id"] for m in payload["members"]] == [
            "learning-quiz",
            "interview-speaking",
        ]
        assert payload["members"][0]["pane"] == "sample:learning-quiz"
        assert _ops(payload) == [("install", True, True)]
        assert payload["partOf"] is None
        assert [f["id"] for f in payload["features"]] == ["study_path"]

    def test_a_member_has_no_buttons_and_points_to_its_bundle(self, catalog, tmp_path):
        payload = _panes(catalog, tmp_path).payload(catalog.get("interview-speaking"))

        assert _ops(payload) == []
        assert payload["partOf"] == {"id": "interview-prep", "title": "Interview Prep"}
        assert "Interview Prep" in payload["status"]["explanation"]
        assert payload["members"] == []

    def test_members_installed_alone_are_offered_the_update_that_adopts_them(
        self, catalog, tmp_path
    ):
        quiz, speaking = catalog.get("learning-quiz"), catalog.get("interview-speaking")
        repo = _installed(quiz)
        repo.sections["sample_library"]["installed"][speaking.id] = {
            "version": "1.9.1",
            "note_type": speaking.note_type.name,
            "tools": {},
        }
        reader = _Reader((quiz.note_type.name, speaking.note_type.name))
        panes = _panes(catalog, tmp_path, repo=repo, reader=reader)

        payload = panes.payload(catalog.get("interview-prep"))

        assert payload["status"]["label"] == "Update available"
        assert _ops(payload) == [("update", True, True)]
        # Before its first Update, every change of the bundle is news (the newest three).
        assert [e["version"] for e in payload["whatsNew"]["entries"]] == [
            "Version 1.8.2",
            "Version 1.8.1",
            "Version 1.8.0",
        ]

    def test_the_list_shows_the_bundle_not_its_members(self, catalog, tmp_path):
        models = {m.id: m for m in _panes(catalog, tmp_path).models()}

        assert models["interview-speaking"].part_of == "Interview Prep"
        assert models["learning-quiz"].part_of == "Interview Prep"
        assert models["interview-prep"].part_of == ""
        assert models["interview-prep"].framed and not models["ankivocabulary"].framed


def _bundle_installed(catalog: SampleCatalog) -> tuple[FakeRepo, _Reader]:
    """Interview Prep installed: its record and both members', both note types here."""
    quiz, speaking = catalog.get("learning-quiz"), catalog.get("interview-speaking")
    prep = catalog.get("interview-prep")
    record = {
        sample.id: {
            "version": sample.manifest.version,
            "note_type": sample.note_type.name if sample.note_type else "",
            "tools": {},
        }
        for sample in (quiz, speaking, prep)
    }
    repo = FakeRepo({"sample_library": {"installed": record}})
    return repo, _Reader((quiz.note_type.name, speaking.note_type.name, "Basic"))


class TestABundlesPane:
    """The bundle's pane names what each member is for, and its features by member."""

    def test_each_member_has_a_role_its_help_and_its_note_type(self, catalog, tmp_path):
        payload = _panes(catalog, tmp_path).payload(catalog.get("interview-prep"))

        quiz, speaking = payload["members"]
        assert (quiz["role"], quiz["noteType"]) == ("Learning", "Learning Quiz")
        assert (speaking["role"], speaking["noteType"]) == (
            "Interview practice",
            _INTERVIEW,
        )
        assert "example" in quiz["roleHelp"].lower()

    def test_the_roles_speak_vietnamese(self, catalog, tmp_path):
        from omnia.core.language import i18n

        i18n.set_language("vi")
        try:
            payload = _panes(catalog, tmp_path).payload(catalog.get("interview-prep"))
        finally:
            i18n.set_language("en")

        assert payload["members"][0]["role"] == "Học"

    def test_study_path_shows_one_switch_per_member_and_no_note_type_list(
        self, catalog, tmp_path
    ):
        repo, reader = _bundle_installed(catalog)
        panes = _panes(catalog, tmp_path, repo=repo, reader=reader)

        (feature,) = panes.payload(catalog.get("interview-prep"), choices=_CHOICES)[
            "features"
        ]

        controls = [f["control"] for f in feature["fields"]]
        assert "note_type_map" not in controls
        first, second = feature["fields"][:2]
        assert (first["label"], first["value"]) == ("Learning: Learning Quiz", True)
        assert second["label"] == f"Interview practice: {_INTERVIEW}"
        assert "role" not in {f["key"] for f in feature["fields"]}

    def test_a_member_switch_saves_that_note_types_entry_only(self, catalog, tmp_path):
        repo, reader = _bundle_installed(catalog)
        panes = _panes(catalog, tmp_path, repo=repo, reader=reader)

        error = panes.save_feature(
            panes.feature("study_path"),
            {"note_types:Learning Quiz": False, "daily_mock_unlocks": 1},
        )

        assert error == ""
        assert repo.sections["study_path"]["note_types"] == {
            "Learning Quiz": {"enabled": False}
        }

    def test_every_row_of_every_sample_feature_form_has_its_help(
        self, catalog, tmp_path
    ):
        """Every setting row a sample's pane draws has an ⓘ: help that says more than a line."""
        repo, reader = _bundle_installed(catalog)
        panes = _panes(catalog, tmp_path, repo=repo, reader=reader)
        missing = []
        for sample_id in ("interview-prep", "ielts", "ankivocabulary"):
            for feature in panes.payload(catalog.get(sample_id), choices=_CHOICES)[
                "features"
            ]:
                for row in feature["fields"]:
                    for drawn in [row] + [
                        f for n in row.get("noteTypes", ()) for f in n["fields"]
                    ]:
                        if drawn["control"] != "note_type_map" and not drawn["info"]:
                            missing.append(
                                f"{sample_id}/{feature['id']}/{drawn['key']}"
                            )

        assert missing == []


class TestWhatAnUpdateBrings:
    """With an update available, the pane and the row say what changed since the install."""

    _OLD = "1.1.0"

    def _outdated(self, catalog, tmp_path, same: Optional[NoteTypeNames] = None):
        sample = catalog.get("learning-quiz")
        panes = _panes(
            catalog,
            tmp_path,
            repo=_installed(sample, self._OLD),
            reader=_Reader((sample.note_type.name,), same),
        )
        return sample, panes

    @staticmethod
    def _shape(sample: Sample, *, drop_field: bool = False) -> NoteTypeNames:
        fields = tuple(sample.note_type.fields)
        return NoteTypeNames(
            fields=fields[:-1] if drop_field else fields,
            templates=tuple(t.name for t in sample.note_type.templates),
        )

    def test_the_pane_lists_the_versions_after_the_installed_one(
        self, catalog, tmp_path
    ):
        sample = catalog.get("learning-quiz")
        _sample, panes = self._outdated(catalog, tmp_path, self._shape(sample))

        payload = panes.payload(sample)

        newer = sample.manifest.changes.newer_than(self._OLD)
        assert payload["status"]["label"] == "Update available"
        assert newer and newer[0].version == sample.manifest.version
        assert [e["version"] for e in payload["whatsNew"]["entries"]] == [
            f"Version {c.version}" for c in newer[:3]
        ]
        assert payload["whatsNew"]["entries"][0]["notes"] == list(newer[0].notes)
        # The note type already has every field and card type: no full-sync line.
        assert len(payload["whatsNew"]["reassure"]) == 1
        assert payload["news"] == f"New in {newer[0].version}: {newer[0].notes[0]}"

    def test_an_update_adding_a_field_says_the_full_sync(self, catalog, tmp_path):
        sample = catalog.get("learning-quiz")
        _sample, panes = self._outdated(
            catalog, tmp_path, self._shape(sample, drop_field=True)
        )

        reassure = panes.payload(sample)["whatsNew"]["reassure"]

        assert len(reassure) == 2 and "one-way (full) sync" in reassure[1]

    def test_the_samples_row_carries_the_newest_change(self, catalog, tmp_path):
        sample, panes = self._outdated(catalog, tmp_path)

        models = {m.id: m for m in panes.models()}

        newest = sample.manifest.changes.newer_than(self._OLD)[0]
        assert models["learning-quiz"].news == (
            f"New in {newest.version}: {newest.notes[0]}"
        )
        assert models["ankivocabulary"].news == ""

    def test_an_up_to_date_sample_says_nothing_new(self, catalog, tmp_path):
        sample = catalog.get("learning-quiz")
        panes = _panes(
            catalog,
            tmp_path,
            repo=_installed(sample),
            reader=_Reader((sample.note_type.name,)),
        )

        payload = panes.payload(sample)

        assert (payload["whatsNew"], payload["news"]) == (None, "")
        assert {m.id: m for m in panes.models()}["learning-quiz"].news == ""

    def test_a_sample_never_installed_has_no_notes(self, catalog, tmp_path):
        panes = _panes(catalog, tmp_path)

        assert panes.update_notes(catalog.get("learning-quiz")) is None


class TestItsFeatures:
    def test_a_sample_with_none_says_so(self, tmp_path):
        write_member(tmp_path / "samples", "plain", "Plain")
        catalog = SampleCatalog(tmp_path / "samples")

        payload = _panes(catalog, tmp_path).payload(catalog.get("plain"))

        assert payload["features"] == []
        assert payload["featuresNote"].startswith(
            "This sample brings no note type features."
        )

    def test_its_own_feature_is_its_entry_then_the_settings(self, catalog, tmp_path):
        film = "Movie Listening"
        panes = _panes(catalog, tmp_path, reader=_Reader((film, "Basic")))
        choices = CollectionChoices(
            note_types=(film, "Basic"), fields_by_note_type={film: (), "Basic": ()}
        )

        payload = panes.payload(catalog.get("movie-listening"), choices=choices)
        own, player, *_others = payload["features"]
        assert player["id"] == "scene_player"
        assert payload["used"][0]["target"]["pane"] == "sample:movie-listening"
        walk = payload["used"][-1]["target"]

        assert (own["id"], own["name"], own["guide"]) == (
            "add_film",
            "Add a Film",
            True,
        )
        rows, *shared = own["fields"]
        assert (rows["key"], rows["control"]) == ("note_types", "note_type_map")
        assert rows["fixed"] is True
        assert [n["name"] for n in rows["noteTypes"]] == [film]
        assert {s["section"] for s in shared} == {""}
        # IELTS uses Idea by Idea too: its settings are on the Features pane.
        assert (walk["tab"], walk["pane"]) == ("lesson_walk", "samples:features")

    def test_a_bundle_holds_the_feature_its_members_alone_use(self, catalog, tmp_path):
        writing, speaking = "IELTS Writing", "IELTS Speaking"
        names = ("IELTS Listening", writing, speaking, "Basic")
        panes = _panes(catalog, tmp_path, reader=_Reader(names))
        choices = CollectionChoices(
            note_types=names, fields_by_note_type={name: () for name in names}
        )

        path, band, target = panes.payload(catalog.get("ielts"), choices=choices)[
            "features"
        ]

        assert (path["id"], band["id"]) == ("study_path", "band_estimate")
        # One band for all, then each skill's own.
        shared, own = target["fields"]
        assert (shared["key"], shared["value"]) == ("target", "7.5")
        assert {n["name"] for n in own["noteTypes"]} == set(names[:3])
        *_settings, rows = band["fields"]
        assert rows["fixed"] is True
        skills = {
            row["name"]: {f["key"]: f["value"] for f in row["fields"]}["skill"]
            for row in rows["noteTypes"]
        }
        # The members that declare it, each with its own skill; no other note type.
        assert skills == {writing: "writing", speaking: "speaking"}

    def test_a_members_page_has_no_form_of_a_feature_drawn_elsewhere(
        self, catalog, tmp_path
    ):
        payload = _panes(catalog, tmp_path).payload(catalog.get("ielts-speaking"))

        assert payload["features"] == []
        assert payload["used"] and payload["featuresNote"] == ""

    def test_the_path_a_bundle_gives_its_member_is_on_the_bundles_page(
        self, catalog, tmp_path
    ):
        repo, reader = _bundle_installed(catalog)
        panes = _panes(catalog, tmp_path, repo=repo, reader=reader)

        rows = panes.payload(catalog.get("learning-quiz"))["used"]

        assert [(r["target"]["tab"], r["target"]["pane"]) for r in rows] == [
            ("lesson_walk", "samples:features"),
            ("teacher_note", "samples:features"),
            ("study_path", "sample:interview-prep"),
        ]

    def test_search_finds_a_feature_on_the_page_that_draws_it(self, catalog, tmp_path):
        models = {m.id: m for m in _panes(catalog, tmp_path).models()}

        assert models["ielts"].features == (
            ("study_path", "Study Path"),
            ("band_estimate", "Band Estimate"),
            ("target_band", "Target Band"),
        )
        assert models["movie-listening"].features == (
            ("add_film", "Add a Film"),
            ("scene_player", "Scene Player"),
            ("scene_shadowing", "Shadowing"),
            ("scene_quiz", "Scene Quiz"),
            ("scene_chat", "Scene Chat"),
        )
        assert models["ielts-speaking"].features == ()
        assert models["ielts-reading"].features == ()
        assert models["ielts-speaking"].bundle_pane == "sample:ielts"
        assert models["ielts"].bundle_pane == ""

    def test_only_a_feature_a_listed_sample_brings_is_found(self, catalog, tmp_path):
        panes = _panes(catalog, tmp_path)

        assert panes.feature("thread_view").id == "thread_view"
        assert panes.feature("auto_flip") is None


class TestSavingAFeature:
    def test_a_save_writes_and_undo_puts_back_what_it_replaced(self, catalog, tmp_path):
        repo = FakeRepo({"thread_view": {"thread_prefix": "mine::"}})
        panes = _panes(catalog, tmp_path, repo=repo, reader=_Reader((_INTERVIEW,)))
        feature = panes.feature("thread_view")

        error = panes.save_feature(
            feature, {"thread_prefix": "talk::", "position": "bottom_left"}
        )

        assert error == ""
        assert repo.sections["thread_view"]["thread_prefix"] == "talk::"
        assert panes.undo_feature() == "thread_view"
        # The stored value comes back; a key that was not stored gets its default.
        assert repo.sections["thread_view"]["thread_prefix"] == "mine::"
        assert (
            repo.sections["thread_view"]["position"] == feature.config_model().position
        )
        assert panes.undo_feature() is None

    def test_a_note_type_edit_arrives_as_the_maps_edit(self, catalog, tmp_path):
        repo = FakeRepo()
        panes = _panes(catalog, tmp_path, repo=repo, reader=_Reader((_INTERVIEW,)))
        entry = {
            "enabled": False,
            "question_field": "Prompt",
            "answer_field": "Answer",
            "fallback_field": "Back",
        }

        panes.save_feature(
            panes.feature("thread_view"),
            {"note_types": {"entries": {_INTERVIEW: entry}, "removed": []}},
        )

        assert repo.sections["thread_view"]["note_types"] == {
            _INTERVIEW: {"enabled": False}
        }

    def test_a_refused_save_writes_nothing_and_leaves_nothing_to_undo(
        self, catalog, tmp_path
    ):
        repo = FakeRepo()
        panes = _panes(catalog, tmp_path, repo=repo)

        error = panes.save_feature(
            panes.feature("thread_view"), {"show_later_turns": {"no": 1}}
        )

        assert "show_later_turns" in error
        assert repo.writes == [] and panes.undo_feature() is None


class TestItsGuide:
    """A sample's study guide is its own tabs, one per section: nothing is added to it."""

    @pytest.mark.parametrize(
        "sample_id", ["ankivocabulary", "interview-speaking", "learning-quiz"]
    )
    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_one_tab_per_section_of_its_guide_and_nothing_else(
        self, catalog, tmp_path, sample_id, language
    ):
        sample = catalog.get(sample_id)
        guide = _panes(catalog, tmp_path).guide(sample, language)
        headings = _HEADING.findall(sample.guide_in(language))

        assert [tab["title"] for tab in guide["tabs"]] == headings
        assert len(headings) == 4
        assert (guide["id"], guide["name"]) == ("sample:" + sample_id, sample.title)

    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_the_recommended_setup_is_not_appended(self, catalog, tmp_path, language):
        # The guide's first step is the one place the setup is written for the learner;
        # the manifest's table is not added after it, as a tab or inside one.
        sample = catalog.get("ankivocabulary")
        assert sample.manifest.recommended, "the manifest still carries its record"
        guide = _panes(catalog, tmp_path).guide(sample, language)
        text = " ".join(tab["html"] for tab in guide["tabs"])

        assert "Recommended setup" not in text and "Thiết lập khuyên dùng" not in text
        assert "| Card | Feature |" not in text

    @pytest.mark.parametrize(
        ("member", "tab"),
        [
            ("ielts-listening", 0),
            ("ielts-reading", 1),
            ("ielts-writing", 2),
            ("ielts-speaking", 3),
        ],
    )
    def test_a_member_with_none_reads_its_bundles_on_its_own_tab(
        self, catalog, tmp_path, member, tab
    ):
        # ADR-130: a course bundle's guide has one tab per member, in their order.
        panes = _panes(catalog, tmp_path)
        bundle = catalog.get("ielts")

        guide = panes.guide(catalog.get(member), "en")

        assert not catalog.get(member).guides
        assert (guide["id"], guide["name"]) == ("sample:" + member, bundle.title)
        assert guide["path"] == "ielts/guide.md"
        # The tab's own title, so a section put before the members' is caught here too.
        opened = guide["tabs"][guide["initialTab"]]["title"]
        assert guide["initialTab"] == tab and opened == member.split("-")[1].title()
        assert guide["tabs"] == panes.guide(bundle, "en")["tabs"]
        models = {m.id: m for m in panes.models()}
        assert models[member].has_guide and not models[member].hidden

    def test_a_sample_without_a_guide_has_none(self, catalog, tmp_path):
        sample = catalog.get("ankivocabulary")
        bare = Sample(
            manifest=sample.manifest,
            directory=sample.directory,
            note_type=sample.note_type,
            smart_notes_entry=None,
            tools={},
            guides={},
        )

        assert _panes(catalog, tmp_path).guide(bare, "en") == {}


class TestUndoThatFails:
    def test_a_write_that_fails_keeps_the_undo(self, catalog, tmp_path):
        repo = FakeRepo({"thread_view": {"thread_prefix": "mine::"}})
        panes = _panes(catalog, tmp_path, repo=repo, reader=_Reader((_INTERVIEW,)))
        panes.save_feature(panes.feature("thread_view"), {"thread_prefix": "talk::"})
        written = repo.update_section

        def fail(_section, _values):
            raise OSError("disk full")

        repo.update_section = fail
        with pytest.raises(OSError):
            panes.undo_feature()
        repo.update_section = written

        assert panes.undo_feature() == "thread_view"
        assert repo.sections["thread_view"]["thread_prefix"] == "mine::"


class TestItsFeatureLookup:
    def test_every_registered_sample_feature_has_a_form(self, catalog, tmp_path):
        from omnia.plugins.samples.sample import (
            ConversationViewFeature,
        )

        panes = _panes(catalog, tmp_path)

        assert panes.feature("thread_view") is ConversationViewFeature
        assert panes.feature("auto_flip") is None


@pytest.fixture
def course(tmp_path) -> SampleCatalog:
    """A bundle with Study Path settings of its own (ADR-128) and one member."""
    from tests.plugins.samples.library.library_fakes import (
        write_bundle,
        write_member,
    )

    root = tmp_path / "samples"
    write_member(root, "vocab", "Vocab")
    features = {
        "study_path": {
            "defaults": {"learned_share": 0.8},
            "members": {"vocab": {"role": "learn"}},
        }
    }
    write_bundle(root, "course", ("vocab",), manifest={"features": features})
    write_member(root, "words", "Words")
    write_bundle(
        root,
        "plain",
        ("words",),
        manifest={"title": "Plain", "features": {"study_path": {"members": {}}}},
    )
    catalog = SampleCatalog(root)
    assert catalog.get("plain").is_bundle and catalog.get("course").is_bundle
    return catalog


class TestABundlesOwnSettings:
    def test_interview_prep_declares_none_its_path_is_the_default(self, catalog):
        from omnia.plugins.samples.sample import FeatureDeclarations, StudyPathFeature

        prep = catalog.get("interview-prep")

        assert FeatureDeclarations.settings_owner(StudyPathFeature, prep) == ""

    def test_its_pane_draws_them(self, course, tmp_path):
        payload = _panes(course, tmp_path).payload(course.get("course"))

        (feature,) = payload["features"]
        share = next(f for f in feature["fields"] if f["key"] == "learned_share")
        assert share["value"] == 0.8

    def test_a_save_on_its_pane_lands_in_its_block_and_undo_takes_it_back(
        self, course, tmp_path
    ):
        repo = FakeRepo({"study_path": {"bundles": {"course": {"later": 1}}}})
        panes = _panes(course, tmp_path, repo=repo)

        error = panes.save_feature(
            panes.feature("study_path"),
            {"daily_mock_unlocks": 3},
            pane="sample:course",
        )

        assert error == ""
        assert repo.sections["study_path"] == {
            "bundles": {"course": {"later": 1, "daily_mock_unlocks": 3}}
        }
        assert panes.undo_feature() == "study_path"
        assert repo.sections["study_path"] == {"bundles": {"course": {"later": 1}}}

    def test_undo_of_a_save_keeps_the_days_count_a_sweep_kept_since(
        self, course, tmp_path
    ):
        import logging
        import types

        from omnia.plugins.samples.sample.scope import FeatureScope
        from omnia.plugins.samples.sample.shared_features.study_path import (
            StudyPathService,
        )
        from omnia.plugins.samples.sample.shared_features.study_path.config import (
            StudyPathNoteType,
            StudyPathSettings,
        )
        from omnia.plugins.samples.sample.shared_features.study_path.report import (
            PathReport,
        )
        from omnia.plugins.samples.sample.shared_features.study_path.rules import (
            DailyBudget,
            PathPlan,
            Role,
        )

        repo = FakeRepo()
        panes = _panes(course, tmp_path, repo=repo)
        service = StudyPathService(
            types.SimpleNamespace(log=logging.getLogger("omnia.test"), config=repo),
            FeatureScope(
                StudyPathSettings(),
                {},
                StudyPathNoteType(),
                bundles={"course": StudyPathSettings()},
            ),
        )
        swept = types.SimpleNamespace(
            plan=PathPlan(released_notes={Role.MOCK: [7]}),
            budgets={Role.MOCK: DailyBudget(1, 200, 1)},
            report=PathReport({"state": "live"}),
            news=[],
        )

        panes.save_feature(
            panes.feature("study_path"), {"daily_mock_unlocks": 3}, pane="sample:course"
        )
        service._on_swept(swept, "course")
        panes.undo_feature()

        path = service._paths.get("course")
        assert service._counters(path) == {"mock": {"day": 200, "count": 1}}
        assert repo.sections["study_path"]["bundles"] == {}

    def test_a_save_elsewhere_lands_in_the_shared_settings(self, course, tmp_path):
        repo = FakeRepo()
        panes = _panes(course, tmp_path, repo=repo)

        panes.save_feature(
            panes.feature("study_path"), {"daily_mock_unlocks": 3}, pane="sample:plain"
        )

        assert repo.sections["study_path"] == {"daily_mock_unlocks": 3}


class TestTheButtonOfAFeature:
    """A feature may bring one button to its sample's pane (Add a Film's)."""

    def test_it_is_there_once_the_sample_is_installed(self, catalog, tmp_path):
        sample = catalog.get("movie-listening")
        reader = _Reader((sample.note_type.name,))
        before = _panes(catalog, tmp_path).payload(sample)
        after = _panes(catalog, tmp_path, repo=_installed(sample), reader=reader)

        assert _ops(before) == [("install", True, True)]
        buttons = after.payload(sample)["actions"]
        assert [(button["op"], button["label"]) for button in buttons] == [
            ("feature:add_film", "Add a film…"),
            ("second:add_film", "My films…"),
            ("feature:scene_quiz", "Complete older scenes…"),
        ]
        assert all(button["tip"] and not button["primary"] for button in buttons)
