"""The exporter: a real collection's note type back out as a sample folder.

Its job is refreshing a shipped sample, so the property that matters is the round trip —
install a sample, export it again, and get the SAME bytes. That is pinned against every real
``samples/<id>`` folder: if the exporter's output drifted from what ships, every refresh would
be a noisy diff and a reviewer could not see what actually changed.
"""

from __future__ import annotations

import dataclasses
import json
import shutil

import pytest

from omnia.plugins.samples.sample_library.domain.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.domain.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from omnia.plugins.samples.sample_library.domain.smart_notes_entry import (
    SMART_NOTES_CONFIG_KEY,
)
from omnia.plugins.samples.sample_library.services.exporter import (
    SMART_NOTES_FILE,
    ExportError,
    SampleExporter,
)
from omnia.plugins.samples.sample_library.services.installer import InstallMode
from omnia.plugins.samples.sample_library.services.library import SampleLibrary
from omnia.plugins.samples.sample_library.services.tools import UserToolFolder
from tests.conftest import REPO_ROOT
from tests.plugins.samples.sample_library.library_fakes import (
    FakeCollection,
    FakeRepo,
    write_sample,
)

SHIPPED = REPO_ROOT / "docs" / "samples"


def _install(catalog, sample_id, col, tools):
    library = SampleLibrary.build(FakeRepo(), catalog, tools)
    sample = catalog.get(sample_id)
    installer = library.installer(sample)
    plan = installer.plan(col, InstallMode.CREATE)
    installer.apply(col, plan)
    library.finish(sample, plan, library.tool_plan(sample))
    return sample


class TestRoundTrip:
    @pytest.mark.parametrize("sample_id", ["ankivocabulary", "interview-speaking"])
    def test_a_shipped_sample_exports_back_byte_for_byte(self, tmp_path, sample_id):
        col = FakeCollection()
        tools = UserToolFolder(tmp_path / "tools")
        sample = _install(SampleCatalog(SHIPPED), sample_id, col, tools)
        destination = tmp_path / sample_id
        destination.mkdir()
        shutil.copy(SHIPPED / sample_id / DOCUMENT_FILE, destination)

        SampleExporter(col, tools).export(sample.note_type.name, destination)

        source = SHIPPED / sample_id
        shipped = [
            n for n in (DOCUMENT_FILE, SMART_NOTES_FILE) if (source / n).is_file()
        ]
        assert sorted(p.name for p in destination.iterdir()) == sorted(shipped)
        for name in shipped:
            assert (destination / name).read_bytes() == (
                source / name
            ).read_bytes(), name

    def test_an_export_installs_into_another_collection_unchanged(self, tmp_path):
        write_sample(tmp_path / "in")
        first = FakeCollection()
        tools = UserToolFolder(tmp_path / "tools")
        sample = _install(SampleCatalog(tmp_path / "in"), "vocab", first, tools)
        SampleExporter(first, tools).export("Vocab", tmp_path / "out" / "vocab")
        path = tmp_path / "out" / "vocab" / DOCUMENT_FILE
        exported = SampleDocument.read(path)
        manifest = {**exported.manifest, "hidden": False}
        dataclasses.replace(exported, manifest=manifest).write(path)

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

        document = SampleDocument.read(tmp_path / "mine" / DOCUMENT_FILE)
        assert result.tools == ("tidy",)
        assert (
            document.manifest["hidden"] is True
        )  # never offered before it is finished
        assert document.manifest["id"] == "mine"
        assert document.manifest["smart_notes"] == SMART_NOTES_FILE
        assert document.tools == {"tidy": "TIDY = 1\n"}
        assert document.note_type["templates"] == [
            {"name": "Card 1", "front": "old Card 1 front", "back": "old Card 1 back"}
        ]

    def test_deck_ids_are_not_exported(self, col, tools, tmp_path):
        SampleExporter(col, tools).export("Mine", tmp_path / "mine")

        entry = json.loads((tmp_path / "mine" / "smart_notes.json").read_text())
        assert entry["decks"] == []

    def test_a_tool_no_longer_used_is_dropped_from_the_document(
        self, col, tools, tmp_path
    ):
        folder = tmp_path / "mine"
        folder.mkdir()
        SampleDocument({"id": "mine"}, tools={"gone": "OLD = 1\n"}).write(
            folder / DOCUMENT_FILE
        )

        SampleExporter(col, tools).export("Mine", folder)

        assert SampleDocument.read(folder / DOCUMENT_FILE).tools == {
            "tidy": "TIDY = 1\n"
        }

    def test_the_humans_manifest_fields_are_kept(self, col, tools, tmp_path):
        folder = tmp_path / "mine"
        folder.mkdir()
        manifest = {"id": "mine", "title": "My title", "version": "2.0", "new": [1]}
        SampleDocument(manifest).write(folder / DOCUMENT_FILE)

        SampleExporter(col, tools).export("Mine", folder)

        document = SampleDocument.read(folder / DOCUMENT_FILE)
        assert document.manifest == {**manifest, "smart_notes": SMART_NOTES_FILE}
        assert document.manifest_data()["tools"] == ["tidy"]

    def test_an_unreadable_sample_document_is_refused_and_left_alone(
        self, col, tools, tmp_path
    ):
        folder = tmp_path / "mine"
        folder.mkdir()
        (folder / DOCUMENT_FILE).write_text("A title someone typed\n", encoding="utf-8")

        with pytest.raises(ExportError, match=r"sample\.md cannot be read: line 1"):
            SampleExporter(col, tools).export("Mine", folder)

        assert (folder / DOCUMENT_FILE).read_text() == "A title someone typed\n"
        assert not (folder / SMART_NOTES_FILE).exists()

    def test_a_template_the_document_cannot_hold_is_refused(self, col, tools, tmp_path):
        model = col.models.by_name("Mine")
        model["tmpls"][0]["qfmt"] = "front\r\nwith a Windows line end"
        col.models.update_dict(model)

        with pytest.raises(ExportError, match="carriage return"):
            SampleExporter(col, tools).export("Mine", tmp_path / "mine")

        assert not (tmp_path / "mine" / DOCUMENT_FILE).exists()

    def test_a_note_type_without_smart_notes_exports_its_shape_only(
        self, tools, tmp_path
    ):
        col = FakeCollection()
        col.models.add_existing("Plain", ["A"], ["Card 1"])

        result = SampleExporter(col, tools).export("Plain", tmp_path / "plain")

        assert not result.has_smart_notes
        assert not (tmp_path / "plain" / SMART_NOTES_FILE).exists()
        document = SampleDocument.read(tmp_path / "plain" / DOCUMENT_FILE)
        assert document.manifest["smart_notes"] == ""
        assert document.tools == {}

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
