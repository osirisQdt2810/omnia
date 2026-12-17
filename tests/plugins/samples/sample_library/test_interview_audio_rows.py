"""Interview Speaking 1.11.0: Smart Notes reads the question and the answer aloud.

The sample ships two tts rows: **Prompt audio** from **Prompt** (the interviewer's question)
and **Answer audio** from **Answer** (what the Shadow card masks and plays). They speak in
English on the learner's own speech provider (no provider or voice pinned), and write Anki's
``[sound:]`` tag: the cards show Anki's own play button, they carry no player of their own.
The Shadow card is still made only once **Answer audio** is filled.
"""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample_library.catalog import SampleCatalog
from omnia.plugins.samples.sample_library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.sample_library.learning_quiz_page import CardTemplate

_SAMPLES = REPO_ROOT / "docs" / "samples"
_QUESTION = {"Prompt": "Tell me about a deadline.", "Answer": "I planned the week."}


@pytest.fixture(scope="module")
def entry() -> dict:
    sample = SampleCatalog(_SAMPLES).get("interview-speaking")
    assert sample is not None and sample.smart_notes_entry is not None
    return sample.smart_notes_entry


@pytest.fixture(scope="module")
def rows(entry) -> dict[str, dict]:
    return {row["field"]: row for row in entry["fields"]}


class TestTheRows:
    @pytest.mark.parametrize(
        ("field", "source"),
        [("Prompt audio", "Prompt"), ("Answer audio", "Answer")],
    )
    def test_each_audio_field_speaks_its_source(self, rows, field, source):
        row = rows[field]

        assert row["type"] == "tts" and row["enabled"]
        assert row["prompt"] == "{{" + source + "}}" and row["prompt_locked"]
        assert [d["field"] for d in row["depends_on"]] == [source]
        assert row["language"] == "en"

    def test_the_voice_is_the_learners_own_provider(self, rows):
        for row in rows.values():
            assert row["provider"] == "" and row["voice"] == "", row["field"]

    def test_they_write_anki_sound_tags_the_cards_play(self, rows):
        # The templates style Anki's .replay-button and have no <audio> player of their own.
        for row in rows.values():
            assert row.get("audio_tag", "") == "", row["field"]

    def test_only_the_audio_fields_have_rows(self, entry, rows):
        assert set(rows) == {"Prompt audio", "Answer audio"}
        assert entry["base_field"] == "Prompt"
        assert entry["note_type"] == "Interview Speaking"

    def test_the_entry_parses_with_smart_notes_own_model(self, entry):
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesNoteTypeConfig,
        )

        config = SmartNotesNoteTypeConfig.parse_obj(entry)

        assert {f.field for f in config.generatable_fields()} == {
            "Prompt audio",
            "Answer audio",
        }


class TestTheShadowCard:
    @pytest.fixture(scope="class")
    def shadow(self) -> CardTemplate:
        sample = SampleDocument.read(_SAMPLES / "interview-speaking" / DOCUMENT_FILE)
        assert sample.note_type is not None
        (front,) = [
            t["front"] for t in sample.note_type["templates"] if t["name"] == "Shadow"
        ]
        return CardTemplate(front)

    def test_it_waits_for_the_answer_audio(self, shadow):
        assert not shadow.makes_card(_QUESTION)

    def test_the_answer_audio_makes_it(self, shadow):
        assert shadow.makes_card({**_QUESTION, "Answer audio": "[sound:a.mp3]"})
