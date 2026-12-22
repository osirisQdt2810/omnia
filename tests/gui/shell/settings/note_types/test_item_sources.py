"""An ``item_sources`` row on a scope's form: decorated, its rules checked and previewed."""

from __future__ import annotations

from omnia.core.components.config.fields import ConfigField
from omnia.core.language.notes.items.custom_rules import CodeStore
from omnia.gui.shell.settings.form.controls.item_rules import SKELETONS
from omnia.gui.shell.settings.note_types import ItemSourceOps

_FIELD = ConfigField("move_on", "Move on", "item_sources", rules_folder="move_rules")
_NOTES = {
    "Vocab": [
        {"Word": "tough", "Synonyms": "", "Antonyms": "weak"},
        {"Word": "rally", "Synonyms": "recover; bounce back", "Antonyms": ""},
    ]
}
_SPLIT_ON_SLASH = (
    "from omnia.core.language.notes.items.splitting import ItemSplitter\n\n\n"
    "class Slashes(ItemSplitter):\n"
    "    def split(self, field: str) -> list[str]:\n"
    '        return [part.strip() for part in field.split("/")]\n'
)


def _ops(tmp_path) -> ItemSourceOps:
    return ItemSourceOps(lambda: tmp_path, notes=lambda name: _NOTES.get(name, []))


class TestDecorate:
    def test_it_says_where_to_send_checks_and_what_a_rule_starts_with(self, tmp_path):
        row = {"key": "move_on", "value": []}

        _ops(tmp_path).decorate(row, _FIELD, {"id": "f", "noteType": "7", "card": ""})

        assert row["scope"] == {"id": "f", "noteType": "7", "card": ""}
        assert row["skeletons"] == SKELETONS
        assert row["ruleSources"] == []

    def test_each_python_rule_carries_its_code_index_for_index(self, tmp_path):
        slug = CodeStore(tmp_path / "move_rules").write("items", _SPLIT_ON_SLASH)
        row = {
            "value": [
                {"field": "Synonyms"},
                {
                    "field": "Antonyms",
                    "items": {"mode": "python", "code": slug},
                    "answer_part": {
                        "mode": "python",
                        "code": "answer-0000000000000000",
                    },
                },
            ]
        }

        _ops(tmp_path).decorate(row, _FIELD, {})

        auto = {"source": "", "missing": False}
        assert row["ruleSources"] == [
            {"items": auto, "answer_part": auto},
            {
                "items": {"source": _SPLIT_ON_SLASH, "missing": False},
                "answer_part": {"source": "", "missing": True},
            },
        ]


class TestCheck:
    def test_a_regex_runs_on_the_notes_that_fill_the_field(self, tmp_path):
        out = _ops(tmp_path).check(
            _FIELD,
            "Vocab",
            {
                "field": "Synonyms",
                "kind": "items",
                "rule": {"mode": "regex", "pattern": "[^;]+"},
            },
        )

        assert out["ok"] is True
        assert out["rule"] == {"mode": "regex", "pattern": "[^;]+"}
        assert out["samples"] == [
            {"input": "recover; bounce back", "output": ["recover", "bounce back"]}
        ]

    def test_a_bad_regex_is_refused(self, tmp_path):
        out = _ops(tmp_path).check(
            _FIELD,
            "Vocab",
            {
                "field": "Synonyms",
                "kind": "items",
                "rule": {"mode": "regex", "pattern": "("},
            },
        )

        assert out["ok"] is False and out["rule"] is None

    def test_a_python_rule_is_stored_under_the_fields_folder(self, tmp_path):
        out = _ops(tmp_path).check(
            _FIELD,
            "Vocab",
            {
                "field": "Synonyms",
                "kind": "items",
                "rule": {"mode": "python", "source": SKELETONS["items"]},
            },
        )

        assert out["ok"] is True and out["rule"]["mode"] == "python"
        assert (tmp_path / "move_rules" / f"{out['rule']['code']}.py").is_file()


class TestPreview:
    def test_each_source_reads_the_first_note_that_has_items(self, tmp_path):
        out = _ops(tmp_path).preview(
            _FIELD,
            "Vocab",
            {"sources": [{"field": "Synonyms"}, {"field": "Antonyms"}]},
        )

        assert out == {
            "sources": [
                {"field": "Synonyms", "count": 2, "items": ["recover", "bounce back"]},
                {"field": "Antonyms", "count": 1, "items": ["weak"]},
            ]
        }

    def test_a_python_rule_is_read_from_the_fields_folder(self, tmp_path):
        slug = CodeStore(tmp_path / "move_rules").write("items", _SPLIT_ON_SLASH)
        notes = {"Vocab": [{"Synonyms": "a/b; c"}]}
        ops = ItemSourceOps(lambda: tmp_path, notes=lambda name: notes[name])

        out = ops.preview(
            _FIELD,
            "Vocab",
            {
                "sources": [
                    {"field": "Synonyms", "items": {"mode": "python", "code": slug}}
                ]
            },
        )

        assert out["sources"][0]["items"] == ["a", "b; c"]

    def test_a_source_with_no_field_or_no_items_counts_none(self, tmp_path):
        out = _ops(tmp_path).preview(
            _FIELD, "Vocab", {"sources": [{"field": ""}, {"field": "Missing"}, "x"]}
        )

        assert [s["count"] for s in out["sources"]] == [0, 0, 0]
        assert [s["field"] for s in out["sources"]] == ["", "Missing", ""]

    def test_no_sources_previews_nothing(self, tmp_path):
        assert _ops(tmp_path).preview(_FIELD, "Vocab", {}) == {"sources": []}
