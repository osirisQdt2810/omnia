"""The read port over Anki, through ``anki_compat``, on a collection reduced to its reads."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.intelligence.assistant.collection import (
    AnkiCollectionView,
    DeckRow,
    TemplateRow,
)
from omnia.core.system import anki_compat


def _node(deck_id, name, new=0, learn=0, review=0, total=0, children=(), dyn=False):
    return SimpleNamespace(
        deck_id=deck_id,
        name=name,
        new_count=new,
        learn_count=learn,
        review_count=review,
        total_including_children=total,
        filtered=dyn,
        children=list(children),
    )


class _Note(dict):
    pass


class _FakeCol:
    """What the Assistant's reads touch: the deck tree, presets, models, three queries."""

    def __init__(self) -> None:
        unit = _node(11, "Unit 1", 5, 1, 20, 300)
        root = _node(
            0,
            "",
            children=[
                _node(1, "Default"),
                _node(10, "Longman", 10, 3, 45, 1200, [unit]),
                _node(30, "Cram", 0, 0, 4, 4, dyn=True),
            ],
        )
        self.sched = SimpleNamespace(deck_due_tree=lambda: root)
        self.decks = SimpleNamespace(
            all_names_and_ids=lambda: [
                SimpleNamespace(id=1, name="Default"),
                SimpleNamespace(id=10, name="Longman"),
            ],
            config_dict_for_deck_id=self._conf,
            get_current_id=lambda: 10,
            name_if_exists=lambda did: {10: "Longman", 11: "Longman::Unit 1"}.get(did),
        )
        self.model = {
            "id": 77,
            "name": "Picture",
            "type": 0,
            "flds": [{"name": "Word"}, {"name": "Meaning"}],
            "tmpls": [
                {"name": "Recognise", "qfmt": "{{Word}}"},
                {"name": "Spell", "qfmt": "{{type:Word}}"},
            ],
        }
        self.models = SimpleNamespace(
            all=lambda: [self.model],
            get=lambda mid: self.model if mid == 77 else None,
            by_name=lambda name: self.model if name == "Picture" else None,
        )
        self.queries: list[str] = []
        self.db = SimpleNamespace(all=self._all)
        self.config = {"fsrs": True}

    @staticmethod
    def _conf(deck_id):
        if deck_id == 30:
            return {"dyn": True, "name": "Cram"}
        return {
            "dyn": False,
            "name": "Longman",
            "new": {"perDay": 20, "delays": [1.0, 10.0]},
            "rev": {"perDay": 200, "maxIvl": 36500},
            "lapse": {"delays": [10.0]},
            "desiredRetention": 0.9,
        }

    def _all(self, sql, *args):
        self.queries.append(sql)
        if sql.startswith("select queue, type"):
            return [(0, 0, 500), (1, 1, 3), (2, 2, 690), (-1, 2, 7), (-2, 2, 1)]
        if sql.startswith("select n.mid"):
            return [(77, 1193), (99, 4)]
        if sql.startswith("select mid, count()"):
            return [(77, 600)]
        raise AssertionError(f"unexpected query: {sql}")

    def get_config(self, key, default=None):
        return self.config.get(key, default)

    def find_notes(self, query):
        return [501]

    def get_note(self, note_id):
        return _Note(Word="cat", Meaning="con mèo")


@pytest.fixture
def view():
    return AnkiCollectionView(_FakeCol())


class TestDecks:
    def test_the_tree_is_flattened_with_full_names_parents_first(self, view):
        rows = view.decks()

        assert [r.name for r in rows] == [
            "Default",
            "Longman",
            "Longman::Unit 1",
            "Cram",
        ]
        assert rows[1] == DeckRow(10, "Longman", 10, 3, 45, 1200, False)
        assert rows[3].filtered

    def test_a_preset_and_a_filtered_deck(self, view):
        options = view.deck_options(10)

        assert (options.preset, options.new_per_day, options.reviews_per_day) == (
            "Longman",
            20,
            200,
        )
        assert (
            options.learning_steps == (1.0, 10.0) and options.desired_retention == 0.9
        )
        assert view.deck_options(30).filtered

    def test_cards_by_state_are_aggregate_counts(self, view):
        assert view.card_states([10, 11]) == {
            "new": 500,
            "learning": 3,
            "review": 690,
            "relearning": 0,
            "suspended": 7,
            "buried": 1,
        }

    def test_the_note_types_of_a_deck_most_used_first(self, view):
        assert view.deck_note_types([10, 11]) == ["Picture"]

    def test_no_deck_no_query(self, view):
        assert view.card_states([]) == dict.fromkeys(
            ("new", "learning", "review", "relearning", "suspended", "buried"), 0
        )
        assert view.deck_note_types([]) == []


class TestNoteTypes:
    def test_fields_templates_typing_and_counts(self, view):
        [row] = view.note_types()

        assert row.fields == ("Word", "Meaning") and row.notes == 600
        assert row.templates == (TemplateRow("Recognise"), TemplateRow("Spell", True))
        assert row.typing_templates == ("Spell",)


class TestTheRest:
    def test_names_fsrs_and_the_selected_deck(self, view):
        names = view.names()

        assert names.decks == ("Default", "Longman") and names.note_types == (
            "Picture",
        )
        assert view.fsrs() is True and view.selected_deck_id() == 10

    def test_no_card_when_not_reviewing(self, view, monkeypatch):
        monkeypatch.setattr(
            anki_compat, "main_window", lambda: SimpleNamespace(state="deckBrowser")
        )

        assert view.current_card() is None

    def test_the_card_under_review(self, view, monkeypatch):
        card = SimpleNamespace(
            nid=501,
            did=30,
            odid=11,
            type=2,
            ivl=12,
            reps=8,
            lapses=1,
            note_type=lambda: {"name": "Picture"},
            template=lambda: {"name": "Spell"},
        )
        window = SimpleNamespace(state="review", reviewer=SimpleNamespace(card=card))
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)

        row = view.current_card()

        assert (row.deck_id, row.deck, row.template, row.state) == (
            11,
            "Longman::Unit 1",
            "Spell",
            "review",
        )
        assert (row.interval_days, row.reviews, row.lapses) == (12, 8, 1)

    def test_an_example_note(self, view):
        assert view.example_note("Picture", None) == {
            "Word": "cat",
            "Meaning": "con mèo",
        }
