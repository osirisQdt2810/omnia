"""The features a sample's page lists: every one it uses, worked out from the declarations."""

from __future__ import annotations

import pytest

import omnia.plugins  # noqa: F401  (runs every @register)
from omnia.core.language.guides import GuideCatalog
from omnia.gui.samples.library.leads import CardFronts
from omnia.gui.samples.library.leads.features import BRIEFS
from omnia.gui.samples.library.pane import SamplePanes
from omnia.plugins.samples.library.catalog import SampleCatalog
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.library_fakes import FakeRepo

_CATALOG = SampleCatalog(REPO_ROOT / "docs" / "samples")
_SAMPLES = _CATALOG.samples(include_hidden=True)


class _Reader:
    def __init__(self, names) -> None:
        self._names = list(names)

    def note_types(self):
        return self._names

    def same_name(self, _sample, _names):
        return None

    def names_of(self, _name):
        return None

    def fronts(self, name):
        sample = next(s for s in _SAMPLES if s.note_type and s.note_type.name == name)
        cards = {card.name: card.front for card in sample.note_type.templates}
        return CardFronts(self._names.index(name) + 1, cards)


def _payload(sample, tmp_path, *, installed=True, sections=None):
    names = [s.note_type.name for s in _SAMPLES if s.note_type] if installed else []
    record = {
        s.id: {
            "version": s.manifest.version,
            "note_type": s.note_type.name if s.note_type else "",
            "tools": {},
        }
        for s in _SAMPLES
    }
    repo = FakeRepo(
        {
            "sample_library": {"installed": record if installed else {}},
            **(sections or {}),
        }
    )
    panes = SamplePanes(
        repo,
        GuideCatalog(REPO_ROOT / "docs" / "guidance"),
        catalog=_CATALOG,
        tools_dir=tmp_path,
        reader=_Reader(names),
    )
    return panes.payload(sample)


def _uses(sample) -> set[str]:
    """What the manifests say ``sample`` uses: its own, its bundle's on it, its members'."""
    used = {d.feature_id for d in sample.manifest.features}
    for other in _SAMPLES:
        if other.is_bundle and sample.id in other.manifest.members:
            used |= {
                d.feature_id for d in other.manifest.features if sample.id in d.members
            }
    return used


class TestTheList:
    @pytest.mark.parametrize("installed", [True, False])
    @pytest.mark.parametrize("sample", _SAMPLES, ids=[s.id for s in _SAMPLES])
    def test_every_feature_a_sample_uses_is_on_its_page(
        self, sample, installed, tmp_path
    ):
        rows = _payload(sample, tmp_path, installed=installed)["used"]

        shown = {row["target"]["tab"] for row in rows}
        assert _uses(sample) <= shown, "its page does not show a feature it uses"
        for row in rows:
            assert row["name"] and row["line"] and row["icon"] and row["hue"]
            assert row["target"]["pane"] and not row["owner"] and not row["values"]
            assert (row["on"] is None) is not installed

    def test_each_leads_to_the_place_it_is_set_with_the_note_type(self, tmp_path):
        rows = _payload(_CATALOG.get("ielts-speaking"), tmp_path)["used"]

        assert [
            (r["target"]["tab"], r["target"]["pane"], r["target"]["note_type"])
            for r in rows
        ] == [
            ("lesson_walk", "samples:features", "IELTS Speaking"),
            ("teacher_note", "samples:features", "IELTS Speaking"),
            ("thread_view", "samples:features", "IELTS Speaking"),
            ("step_through", "samples:features", "IELTS Speaking"),
            ("band_estimate", "sample:ielts", "IELTS Speaking"),
            ("target_band", "sample:ielts", "IELTS Speaking"),
            ("study_path", "sample:ielts", "IELTS Speaking"),
        ]

    def test_switched_off_for_the_note_type_it_says_off(self, tmp_path):
        off = {"teacher_note": {"note_types": {"Learning Quiz": {"enabled": False}}}}
        rows = _payload(_CATALOG.get("learning-quiz"), tmp_path, sections=off)["used"]

        said = {row["target"]["tab"]: row["on"] for row in rows}
        assert said["teacher_note"] is False and said["lesson_walk"] is True


class TestWhatItSetsUp:
    @pytest.mark.parametrize("sample", _SAMPLES, ids=[s.id for s in _SAMPLES])
    def test_every_feature_its_manifest_presets_is_listed(self, sample, tmp_path):
        manifest = sample.manifest
        presets = set(manifest.settings.by_section)
        presets |= set() if manifest.memory_stage.is_empty else {"memory_stage"}
        presets |= {"smart_notes"} if manifest.smart_notes_file else set()

        rows = _payload(sample, tmp_path)["setUp"]

        assert {row["target"]["pane"] for row in rows} == presets
        assert presets <= set(BRIEFS), "its row has the paragraph of its page"
        assert all(len(row["line"]) <= 50 for row in rows)
