"""The search a lookup hands Anki (``sources/collection``): Anki escapes what was selected.

A selection holding a ``"`` broke the lookup with ``SearchError`` (the search string was built by
hand), and ``a:b`` quietly searched a field called ``a``. The reader now hands Anki a
``SearchNode`` tree and lets Anki write it. These tests run it against a stub collection that
records what it was asked to write and search.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.general.word_lookup.config import WEB_CLIPPER, WordLookupSettings
from omnia.plugins.general.word_lookup.search import LookupQuery
from omnia.plugins.general.word_lookup.sources import CollectionReader

# Every character Anki's search reads as syntax.
_SYNTAX = ['"', "*", "_", ":", "(", ")", "-", "\\"]


class _Collection:
    """The stub collection: keeps the node it is asked to write out and the search it runs."""

    def __init__(self) -> None:
        self.nodes: list[Any] = []
        self.searches: list[str] = []

    def build_search_string(self, node: Any) -> str:
        self.nodes.append(node)
        return f"<search {len(self.nodes)}>"

    def find_notes(self, search: str) -> list[int]:
        self.searches.append(search)
        return []


@pytest.fixture
def col(monkeypatch: pytest.MonkeyPatch) -> _Collection:
    collection = _Collection()
    monkeypatch.setattr(
        anki_compat, "main_window", lambda: SimpleNamespace(col=collection)
    )
    return collection


def _look_up(word: str, **profile: Any) -> None:
    settings = WordLookupSettings.parse_obj({"clients": {WEB_CLIPPER: profile}})
    CollectionReader(lambda: settings, lambda: None).lookup(word, WEB_CLIPPER)


def _parts(node: Any) -> list[tuple[str, Any]]:
    """A group's nodes as ``(kind, value)``."""
    assert node.kind == "group"
    return [(part.kind, part.value) for part in node.value.nodes]


class TestTheSearchAnkiIsHanded:
    @pytest.mark.parametrize("char", _SYNTAX)
    def test_a_word_alone_goes_to_anki_as_selected(self, col, char):
        _look_up(f"a{char}b")

        (node,) = col.nodes
        assert (node.kind, node.value) == ("literal_text", f"a{char}b")
        assert col.searches == ["<search 1>"]  # searched as Anki wrote it

    @pytest.mark.parametrize("char", _SYNTAX)
    def test_a_note_type_scope_leaves_the_word_to_anki_too(self, col, char):
        _look_up(f"a{char}b", note_types=[f"Vo{char}cab"])

        (node,) = col.nodes
        assert node.value.joiner == "AND"
        assert _parts(node) == [("note", f"Vo{char}cab"), ("literal_text", f"a{char}b")]

    @pytest.mark.parametrize("char", _SYNTAX)
    def test_a_field_scope_hands_anki_the_field_clause(self, col, char):
        word = f"a{char}b"

        _look_up(word, note_types=["Vocab"], search_fields={"Vocab": ["Word"]})

        (node,) = col.nodes
        query = LookupQuery.build(word, ["Vocab"], {"Vocab": ["Word"]})
        assert query is not None
        assert _parts(node) == [
            ("note", "Vocab"),
            ("parsable_text", query.field_clause("Word")),
        ]

    def test_several_note_types_and_fields_are_ored(self, col):
        _look_up(
            'say "hi"',
            note_types=["Vocab", "Basic"],
            search_fields={"Vocab": ["Word", "Meaning"]},
        )

        (node,) = col.nodes
        assert node.value.joiner == "OR"
        vocab, basic = node.value.nodes
        fields = vocab.value.nodes[1]
        assert (fields.kind, fields.value.joiner) == ("group", "OR")
        assert [part.kind for part in fields.value.nodes] == ["parsable_text"] * 2
        assert _parts(basic) == [("note", "Basic"), ("literal_text", 'say "hi"')]

    def test_a_blank_selection_searches_nothing(self, col):
        _look_up("   ")

        assert col.nodes == [] and col.searches == []
