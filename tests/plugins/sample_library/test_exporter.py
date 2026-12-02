"""The exporter: a real collection's note type back out as a sample folder.

Its job is refreshing a shipped sample, so the property that matters is the round trip —
install a sample, export it again, and get the SAME bytes. That is pinned against the real
``samples/ankivocabulary`` folder: if the exporter's output drifted from what ships, every
refresh would be a noisy diff and a reviewer could not see what actually changed.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from library_fakes import FakeCollection, FakeRepo, write_sample

from omnia.plugins.sample_library.catalog import SampleCatalog
from omnia.plugins.sample_library.exporter import ExportError, SampleExporter
from omnia.plugins.sample_library.installer import InstallMode
from omnia.plugins.sample_library.library import SampleLibrary
from omnia.plugins.sample_library.smart_notes_entry import SMART_NOTES_CONFIG_KEY
from omnia.plugins.sample_library.tools import UserToolFolder

SHIPPED = Path(__file__).resolve().parents[3] / "samples"


def _install(catalog, sample_id, col, tools):
    library = SampleLibrary.build(FakeRepo(), catalog, tools)
    sample = catalog.get(sample_id)
    installer = library.installer(sample)
    plan = installer.plan(col, InstallMode.CREATE)
    installer.apply(col, plan)
    library.finish(sample, plan, library.tool_plan(sample))
    return sample


class TestRoundTrip:
    def test_the_shipped_sample_exports_back_byte_for_byte(self, tmp_path):
        col = FakeCollection()
        tools = UserToolFolder(tmp_path / "tools")
        sample = _install(SampleCatalog(SHIPPED), "ankivocabulary", col, tools)
        destination = tmp_path / "ankivocabulary"
        destination.mkdir()
        shutil.copy(SHIPPED / "ankivocabulary" / "manifest.json", destination)

        SampleExporter(col, tools).export(sample.note_type.name, destination)

        source = SHIPPED / "ankivocabulary"
        for name in ("note_type.json", "smart_notes.json", "manifest.json"):
            assert (destination / name).read_bytes() == (
                source / name
            ).read_bytes(), name
        for tool in (source / "tools").glob("*.py"):
            assert (destination / "tools" / tool.name).read_bytes() == tool.read_bytes()

    def test_an_export_installs_into_another_collection_unchanged(self, tmp_path):
        write_sample(tmp_path / "in")
        first = FakeCollection()
        tools = UserToolFolder(tmp_path / "tools")
        sample = _install(SampleCatalog(tmp_path / "in"), "vocab", first, tools)
        SampleExporter(first, tools).export("Vocab", tmp_path / "out" / "vocab")
        manifest = json.loads(
            (tmp_path / "out" / "vocab" / "manifest.json").read_text()
        )
        manifest["hidden"] = False
        (tmp_path / "out" / "vocab" / "manifest.json").write_text(json.dumps(manifest))

        exported = SampleCatalog(tmp_path / "out").get("vocab")

        assert exported is not None
        assert exported.note_type == sample.note_type
        assert exported.tools == sample.tools
        assert (
            exported.smart_notes_entry["fields"] == sample.smart_notes_entry["fields"]
        )


class TestExport:
    @pytest.fixture()
    def col(self, tmp_path):
        col = FakeCollection()
        col.models.add_existing("Mine", ["Front", "Back"], ["Card 1"], css="c")
        col.config[SMART_NOTES_CONFIG_KEY] = {
            "note_types": [
                {
                    "note_type": "Mine",
                    "decks": [99],
                    "fields": [{"field": "Back", "tools": [{"tool": "user:tidy"}]}],
                }
            ]
        }
        return col

    @pytest.fixture()
    def tools(self, tmp_path):
        folder = UserToolFolder(tmp_path / "tools")
        folder.directory.mkdir()
        folder.path_for("tidy").write_text("TIDY = 1\n", encoding="utf-8")
        return folder

    def test_a_new_folder_gets_a_hidden_manifest_skeleton(self, col, tools, tmp_path):
        result = SampleExporter(col, tools).export("Mine", tmp_path / "mine")

        manifest = json.loads((tmp_path / "mine" / "manifest.json").read_text())
        assert result.tools == ("tidy",)
        assert manifest["hidden"] is True  # never offered before a human finishes it
        assert manifest["id"] == "mine"
        assert manifest["tools"] == ["tidy"]
        assert (tmp_path / "mine" / "tools" / "tidy.py").read_text() == "TIDY = 1\n"

    def test_deck_ids_are_not_exported(self, col, tools, tmp_path):
        SampleExporter(col, tools).export("Mine", tmp_path / "mine")

        entry = json.loads((tmp_path / "mine" / "smart_notes.json").read_text())
        assert entry["decks"] == []

    def test_a_tool_no_longer_used_is_removed_from_the_folder(
        self, col, tools, tmp_path
    ):
        stale = tmp_path / "mine" / "tools" / "gone.py"
        stale.parent.mkdir(parents=True)
        stale.write_text("OLD")

        SampleExporter(col, tools).export("Mine", tmp_path / "mine")

        assert not stale.exists()

    def test_the_humans_manifest_fields_are_kept(self, col, tools, tmp_path):
        folder = tmp_path / "mine"
        folder.mkdir()
        (folder / "manifest.json").write_text(
            json.dumps(
                {"id": "mine", "title": "My title", "version": "2.0", "tools": []}
            )
        )

        SampleExporter(col, tools).export("Mine", folder)

        manifest = json.loads((folder / "manifest.json").read_text())
        assert manifest["title"] == "My title"
        assert manifest["version"] == "2.0"
        assert manifest["tools"] == ["tidy"]

    def test_a_note_type_without_smart_notes_exports_its_shape_only(
        self, tools, tmp_path
    ):
        col = FakeCollection()
        col.models.add_existing("Plain", ["A"], ["Card 1"])

        result = SampleExporter(col, tools).export("Plain", tmp_path / "plain")

        assert not result.has_smart_notes
        assert not (tmp_path / "plain" / "smart_notes.json").exists()

    def test_an_unknown_note_type_is_refused(self, col, tools, tmp_path):
        with pytest.raises(ExportError, match="no note type"):
            SampleExporter(col, tools).export("Nope", tmp_path / "x")

    def test_a_tool_missing_on_this_machine_is_refused(self, col, tmp_path):
        with pytest.raises(ExportError, match="not on this machine"):
            SampleExporter(col, UserToolFolder(tmp_path / "empty")).export(
                "Mine", tmp_path / "x"
            )
        assert not (tmp_path / "x").exists()  # refused before writing anything


class TestNothingPrivateShips:
    @pytest.fixture()
    def col(self):
        col = FakeCollection()
        col.models.add_existing("Mine", ["Front", "Back", "Audio"], ["Card 1"])
        col.config[SMART_NOTES_CONFIG_KEY] = {
            "note_types": [
                {
                    "note_type": "Mine",
                    "decks": [4],
                    "node_positions": {"Back": [1.0, 2.0]},
                    "fields": [
                        {"field": "Back", "provider": "custom:home-gpu", "model": "m7"},
                        {"field": "Audio", "provider": "edge_tts", "voice": "en-US-A"},
                        {
                            "field": "Front",
                            "provider": "openai_compatible",
                            "model": "x",
                        },
                    ],
                }
            ]
        }
        return col

    def _exported(self, col, tmp_path, **kwargs):
        SampleExporter(col, UserToolFolder(tmp_path / "t"), **kwargs).export(
            "Mine", tmp_path / "mine"
        )
        return json.loads((tmp_path / "mine" / "smart_notes.json").read_text())

    def test_a_private_provider_is_blanked_with_its_model_and_voice(
        self, col, tmp_path
    ):
        rows = {r["field"]: r for r in self._exported(col, tmp_path)["fields"]}

        assert (rows["Back"]["provider"], rows["Back"]["model"]) == ("", "")
        assert (
            rows["Front"]["provider"] == ""
        )  # the self-hosted slot is someone's server
        assert (rows["Audio"]["provider"], rows["Audio"]["voice"]) == (
            "edge_tts",
            "en-US-A",
        )

    def test_layout_and_decks_never_ship(self, col, tmp_path):
        entry = self._exported(col, tmp_path)

        assert entry["node_positions"] == {}
        assert entry["decks"] == []

    def test_a_cloze_note_type_is_refused(self, tmp_path):
        col = FakeCollection()
        model = col.models.add_existing("Cloze", ["Text"], ["Cloze"])
        model["type"] = 1
        col.models.update_dict(model)

        with pytest.raises(ExportError, match="cloze"):
            SampleExporter(col, UserToolFolder(tmp_path / "t")).export(
                "Cloze", tmp_path / "c"
            )
