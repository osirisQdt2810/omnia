"""The generated ``sample.md`` of each shipped sample holds exactly what its old files held.

Transitional: the old ``manifest.json`` / ``note_type.json`` / ``tools/*.py`` still sit beside
the document, so this pins that the conversion changed no byte of content — every template,
the stylesheet, every tool, every manifest key and the raw ``word_mastery`` block (ADR-027).
The commit that switches the catalog to the document deletes the old files and this test.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from omnia.plugins.sample_library.document import DOCUMENT_FILE, SampleDocument

SHIPPED = Path(__file__).resolve().parents[3] / "samples"


def _json(path: Path):
    return json.loads(path.read_bytes().decode("utf-8"))


@pytest.mark.parametrize("sample_id", ["ankivocabulary", "interview-speaking"])
class TestTheDocumentHoldsTheOldFiles:
    def test_the_manifest_is_the_old_manifest(self, sample_id):
        old = _json(SHIPPED / sample_id / "manifest.json")
        document = SampleDocument.read(SHIPPED / sample_id / DOCUMENT_FILE)

        assert document.manifest_data() == {
            key: value for key, value in old.items() if key != "note_type"
        }
        assert list(document.manifest) == [
            key for key in old if key not in SampleDocument.DERIVED_KEYS
        ]
        assert (document.note_type is not None) == bool(old["note_type"])

    def test_the_note_type_is_the_old_note_type(self, sample_id):
        old = _json(SHIPPED / sample_id / "note_type.json")

        document = SampleDocument.read(SHIPPED / sample_id / DOCUMENT_FILE)

        assert document.note_type == old

    def test_the_tools_are_the_old_tool_files(self, sample_id):
        folder = SHIPPED / sample_id / "tools"
        old = {
            path.stem: path.read_bytes().decode("utf-8")
            for path in sorted(folder.glob("*.py"))
        }

        document = SampleDocument.read(SHIPPED / sample_id / DOCUMENT_FILE)

        assert document.tools == old

    def test_the_file_is_what_the_writer_writes(self, sample_id):
        path = SHIPPED / sample_id / DOCUMENT_FILE

        assert SampleDocument.read(path).render().encode("utf-8") == path.read_bytes()
