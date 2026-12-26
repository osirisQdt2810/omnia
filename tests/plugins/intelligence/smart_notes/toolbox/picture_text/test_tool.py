"""The ``picture_text`` tool: its contract, its text, its failures, and a batch through it."""

from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.infer.ocr import NO_MODEL, InferPageReader
from omnia.core.language import i18n
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.config import (
    FieldDep,
    FieldToolConfig,
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.engine import (
    GenerationService,
    compile_field_rule,
)
from omnia.plugins.intelligence.smart_notes.engine.rules import rule_prerequisites
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    ToolContext,
    tools_catalog,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import chain_is_free
from omnia.plugins.intelligence.smart_notes.generation.batch import BatchGenerator
from omnia.plugins.intelligence.smart_notes.transfer.remap import (
    remap_note_type_config,
)
from tests.plugins.intelligence.smart_notes.generation.batch.fakes import (
    FakeCompat,
    FakeNote,
    patch_compat,
    text_of,
)

PNG = b"\x89PNG\r\n\x1a\n"


class _Reader:
    """Reads a picture as the text after its PNG signature, and records what it was asked."""

    model = "pp-ocrv6-small"

    def __init__(self, error: ProviderError | None = None) -> None:
        self.asked: list[tuple[str, str]] = []
        self._error = error

    def read(self, data: bytes, *, language: str = "en"):
        if self._error is not None:
            raise self._error
        text = data[len(PNG) :].decode()
        self.asked.append((text, language))
        return SimpleNamespace(text=text)


class _Hub:
    """A provider hub with nothing but a page reader: any other provider asked is an error."""

    def __init__(self, reader) -> None:
        self._reader = reader

    def page_reader(self):
        return self._reader


@pytest.fixture
def media(tmp_path, monkeypatch):
    """The collection's media folder, with a two-line menu in it."""
    monkeypatch.setattr(anki_compat, "media_dir", lambda: str(tmp_path))
    (tmp_path / "menu.png").write_bytes(PNG + b"Fish & chips <5\nTea")
    return tmp_path


def _row(params=None, **kwargs) -> SmartNotesFieldConfig:
    return SmartNotesFieldConfig(
        field="Text",
        enabled=True,
        type="text",
        tools=[
            FieldToolConfig(
                tool="picture_text",
                params={"picture_field": "Picture", **(params or {})},
            )
        ],
        **kwargs,
    )


def _config(row=None) -> SmartNotesNoteTypeConfig:
    return SmartNotesNoteTypeConfig(
        note_type="Basic", base_field="Word", fields=[row or _row()]
    )


def _generate(reader, fields, row=None, **kwargs):
    """One note through the real engine: ``(results, blocked, failed)``."""
    return GenerationService(_Hub(reader)).generate_note(
        _config(row), {"Word": "menu", "Text": "", **fields}, **kwargs
    )


def _text(reader, picture: str, params=None) -> str:
    results, blocked, failed = _generate(reader, {"Picture": picture}, _row(params))
    assert (blocked, failed) == ([], [])
    return results[0][1].text


class TestWhatThePickerAndTheGraphRead:
    def test_the_field_waits_for_the_picture_not_for_its_old_prompt(self):
        rule = compile_field_rule(_row(prompt="about {{Word}}"), "Word")

        assert rule_prerequisites(rule) == [("Picture", "hard")]

    def test_a_note_without_the_picture_blocks_the_field(self, media):
        results, blocked, failed = _generate(_Reader(), {"Picture": ""})

        assert (results, failed) == ([], [])
        assert [(b.target_field, list(b.missing)) for b in blocked] == [
            ("Text", ["Picture"])
        ]

    def test_an_import_renames_the_picture_field(self):
        remapped, _ = remap_note_type_config(
            _config(), {"Word": "Word", "Text": "Text", "Picture": "Photo"}
        )

        assert remapped.fields[0].tools[0].params["picture_field"] == "Photo"

    def test_a_run_never_reads_again_just_to_check(self):
        assert chain_is_free(compile_field_rule(_row(), "Word").tools) is False

    @pytest.mark.parametrize(
        ("reader", "advice"),
        [(_Reader(), None), (InferPageReader({}), str(NO_MODEL))],
    )
    def test_the_catalog(self, reader, advice):
        ctx = ToolContext(
            providers=_Hub(reader), detector=None, logger=logging.getLogger("t")
        )
        entry = {e["name"]: e for e in tools_catalog(ctx)}["picture_text"]

        assert (entry["kinds"], entry["uses_provider"]) == (["text"], False)
        assert entry["required_params"] == ["picture_field"]
        assert entry["params_schema"]["properties"]["language"]["enum"] == ["en", "vi"]
        assert entry["unavailable_reason"] == advice


class TestTheText:
    def test_it_is_escaped_and_keeps_its_lines(self, media):
        assert (
            _text(_Reader(), '<img src="menu.png">') == "Fish &amp; chips &lt;5<br>Tea"
        )

    def test_several_pictures_are_joined_in_order(self, media):
        (media / "blank.png").write_bytes(PNG + b" \n")
        (media / "two.png").write_bytes(PNG + b"Soup\r\nCake\n")

        value = '<img src="two.png"><img src="blank.png"><img src="menu.png">'

        assert _text(_Reader(), value) == (
            "Soup<br>Cake<br><br>Fish &amp; chips &lt;5<br>Tea"
        )

    @pytest.mark.parametrize(
        ("params", "language"), [({}, "en"), ({"language": "vi"}, "vi")]
    )
    def test_the_language_asked_for(self, media, params, language):
        reader = _Reader()
        _text(reader, '<img src="menu.png">', params)

        assert reader.asked[0][1] == language


class TestFailures:
    @pytest.mark.parametrize(
        "picture",
        [
            "no picture here",
            '<img src="gone.png">',
            '<img src="https://example.com/a.png">',
            '<img src="menu.png"><img src="gone.png">',
        ],
    )
    def test_the_field_keeps_its_text_even_when_it_follows_the_picture(
        self, media, picture
    ):
        # A follower whose tool DECLINES is cleared by the run; this one must fail instead.
        row = _row(
            overwrite=True,
            depends_on=[FieldDep(field="Picture", kind="hard", recompute=True)],
        )
        reader = _Reader()

        results, _, failed = _generate(
            reader, {"Picture": picture, "Text": "mine"}, row
        )

        assert results == []
        assert [(f.field, f.kind) for f in failed] == [("Text", "error")]
        assert reader.asked == []  # nothing is sent before every picture is open

    def test_no_words_on_the_picture(self, media):
        (media / "blank.png").write_bytes(PNG)

        results, _, failed = _generate(_Reader(), {"Picture": '<img src="blank.png">'})

        assert results == []
        assert "no words were found" in failed[0].error

    def test_the_readers_own_message_is_shown(self, media):
        i18n.set_language("vi")

        _, _, failed = _generate(
            InferPageReader({}), {"Picture": '<img src="menu.png">'}
        )

        assert str(NO_MODEL) in failed[0].error
        assert NO_MODEL.vi in i18n.tr(failed[0].error)


class TestABatch:
    def test_each_note_gets_its_own_text_and_a_bad_one_is_left_alone(
        self, media, monkeypatch
    ):
        notes = {}
        for nid in range(1, 5):
            (media / f"p{nid}.png").write_bytes(PNG + f"page {nid}".encode())
            notes[nid] = FakeNote(
                nid,
                "Basic",
                {"Word": "w", "Picture": f'<img src="p{nid}.png">', "Text": ""},
            )
        notes[5] = FakeNote(
            5, "Basic", {"Word": "w", "Picture": '<img src="x.png">', "Text": "mine"}
        )
        fake = FakeCompat(notes)
        patch_compat(monkeypatch, fake)
        settings = SmartNotesSettings(
            note_types=[_config()], regenerate_when_batching=True
        )
        summaries: list = []

        BatchGenerator(GenerationService(_Hub(_Reader())), settings).run(
            list(notes), summaries.append
        )

        assert [text_of(notes[n], "Text") for n in range(1, 5)] == [
            f"page {n}" for n in range(1, 5)
        ]
        assert text_of(notes[5], "Text") == "mine"
        assert "x.png is not in Anki's media folder" in summaries[0].message()
        assert fake.uses_collection is False  # off the Qt thread, Anki stays usable
