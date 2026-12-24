"""Collection reads and writes (``core/system/anki_compat/collection``)."""

from __future__ import annotations

import types

from omnia.core.system.anki_compat import (
    card_note_fields,
    escape_search_term,
    find_note_ids,
    note_field_rows,
    note_stamps,
    note_type_field_values,
    note_type_is_cloze,
    note_type_template_deck_ids,
    note_type_template_sources,
    note_type_templates,
    random_note_of_type,
    reviewer_reveal_answer,
)


class _FakeCollection:
    """A collection reduced to the two calls ``random_note_of_type`` makes."""

    def __init__(self, note_ids: list[int]) -> None:
        self._note_ids = list(note_ids)
        self.queries: list[str] = []

    def find_notes(self, query: str) -> list[int]:
        self.queries.append(query)
        return list(self._note_ids)

    def get_note(self, note_id: int) -> str:
        return f"note-{note_id}"


class TestEscapeSearchTerm:
    """L15: names with ``"`` / ``\\`` must not break an interpolated quoted search term."""

    def test_plain_name_unchanged(self):
        assert escape_search_term("Basic") == "Basic"

    def test_escapes_double_quote(self):
        assert escape_search_term('Basic "Q"') == 'Basic \\"Q\\"'

    def test_escapes_backslash(self):
        # A lone backslash is doubled (so it stays literal, not an escape of the next char).
        assert escape_search_term("a\\b") == "a\\\\b"

    def test_escapes_backslash_before_quote(self):
        # Backslash is escaped FIRST, so the quote's own escape backslash isn't re-doubled.
        assert escape_search_term('a\\"b') == 'a\\\\\\"b'


class TestFindNoteIds:
    """A search is a string, or a ``SearchNode`` Anki writes out itself (so Anki escapes it)."""

    def test_a_search_string_is_run_as_it_is(self):
        col = _FakeCollection([3, 1])

        assert find_note_ids('note:"Basic"', col=col) == [3, 1]
        assert col.queries == ['note:"Basic"']

    def test_a_search_node_is_written_out_by_anki_first(self):
        col = _FakeCollection([3])
        col.build_search_string = lambda node: f"written {node.literal_text}"
        node = types.SimpleNamespace(literal_text='say "hi"')

        assert find_note_ids(node, col=col) == [3]
        assert col.queries == ['written say "hi"']


class TestRandomNoteOfType:
    """The preview must sample the collection, not keep showing the same card.

    ``note_ids[0]`` made every preview of a note type return one identical note, so a prompt
    that happened to suit it looked correct and a rule that only broke on other notes looked
    fine — the exact failure a preview exists to prevent.
    """

    def test_it_picks_from_the_whole_result_set(self, monkeypatch):
        seen = {}

        def fake_choice(population):
            seen["population"] = list(population)
            return population[-1]

        monkeypatch.setattr(
            "omnia.core.system.anki_compat.collection.random.choice", fake_choice
        )
        col = _FakeCollection([11, 22, 33])

        note = random_note_of_type("Basic", col=col)

        # EVERY id is offered — not a slice, and not the first one taken directly.
        assert seen["population"] == [11, 22, 33]
        assert note == "note-33"

    def test_no_notes_gives_none_rather_than_an_empty_choice(self, monkeypatch):
        # `random.choice([])` raises IndexError; a note type with no notes is ordinary.
        def explode(_population):
            raise AssertionError("random.choice must not be called for an empty result")

        monkeypatch.setattr(
            "omnia.core.system.anki_compat.collection.random.choice", explode
        )

        assert random_note_of_type("Basic", col=_FakeCollection([])) is None

    def test_the_note_type_is_escaped_into_the_query(self):
        col = _FakeCollection([1])

        random_note_of_type('Basic "Q"', col=col)

        assert col.queries == ['note:"Basic \\"Q\\""']


class TestNoteTypeId:
    def test_exact_name_only(self):
        import types

        model = {"id": 77, "name": "Vocab_EN"}
        col = types.SimpleNamespace(
            models=types.SimpleNamespace(
                by_name=lambda name: model if name == "Vocab_EN" else None
            )
        )
        from omnia.core.system.anki_compat import note_type_id

        assert note_type_id("Vocab_EN", col) == 77
        assert note_type_id("Vocab EN", col) is None


class TestTemplateNames:
    def _col(self):
        import types

        model = {
            "tmpls": [
                {"name": "Word->Mean", "qfmt": "{{Front}}"},
                {"name": "Mean->Word", "qfmt": "{{Back}} {{type:Front}}"},
            ]
        }
        return types.SimpleNamespace(
            models=types.SimpleNamespace(
                by_name=lambda name: model if name == "Vocab" else None
            )
        )

    def test_template_names(self):
        from omnia.core.system.anki_compat import note_type_template_names

        assert note_type_template_names("Vocab", self._col()) == [
            "Word->Mean",
            "Mean->Word",
        ]
        assert note_type_template_names("Nope", self._col()) == []

    def test_typed_templates_ask_to_type_on_the_front(self):
        from omnia.core.system.anki_compat import note_type_typed_template_names

        assert note_type_typed_template_names("Vocab", self._col()) == ["Mean->Word"]


class _ModelCollection:
    """A collection with one note type and a notes/cards table answered by ``db.all``."""

    def __init__(self, *, cloze: bool = False) -> None:
        self.model = {
            "id": 77,
            "name": "Phrasal Verbs",
            "type": 1 if cloze else 0,
            "flds": [
                {"name": "Phrasal", "ord": 0},
                {"name": "Meaning", "ord": 1},
                {"name": "Family", "ord": 2},
            ],
            "tmpls": [
                {"name": "Typed", "ord": 0, "qfmt": "{{type:Phrasal}}", "afmt": "A"},
                {"name": "Listen", "ord": 1, "qfmt": "{{Meaning}}"},
            ],
        }
        self.models = types.SimpleNamespace(
            by_name=lambda name: self.model if name == "Phrasal Verbs" else None,
            all=lambda: [self.model],
        )
        self.queries: list[tuple] = []
        self.rows: list[tuple] = []
        self.db = types.SimpleNamespace(all=self._all)

    def _all(self, sql: str, *args):
        self.queries.append((sql, args))
        return list(self.rows)


class TestTheAssistantsIndexReads:
    """ADR-069: templates, the notes changed last, and only the changed notes' fields."""

    def test_templates_and_styling_of_every_note_type(self):
        col = _ModelCollection()
        col.model["css"] = ".card { color: teal; }"

        [row] = note_type_templates(col=col)

        assert row["name"] == "Phrasal Verbs" and row["css"] == ".card { color: teal; }"
        assert row["fields"] == ["Phrasal", "Meaning", "Family"]
        assert row["templates"][0] == {
            "name": "Typed",
            "ord": 0,
            "front": "{{type:Phrasal}}",
            "back": "A",
        }
        assert row["templates"][1]["back"] == ""

    def test_stamps_are_the_last_changed_newest_first(self):
        col = _ModelCollection()
        col.rows = [(5, 300), (4, 200)]

        assert note_stamps(2, col=col) == [(5, 300), (4, 200)]
        [(sql, args)] = col.queries
        assert "order by mod desc limit ?" in sql and args == (2,)

    def test_field_rows_split_the_fields_and_name_them(self):
        col = _ModelCollection()
        col.rows = [(5, 77, 300, "give up\x1fstop\x1fgive")]

        assert note_field_rows([5], col=col) == [
            {
                "id": 5,
                "note_type": "Phrasal Verbs",
                "mod": 300,
                "fields": {"Phrasal": "give up", "Meaning": "stop", "Family": "give"},
            }
        ]
        [(sql, args)] = col.queries
        assert "where id in (?)" in sql and args == (5,)

    def test_field_rows_read_in_batches_of_500(self):
        col = _ModelCollection()

        note_field_rows(list(range(1200)), col=col)

        assert [len(args) for _sql, args in col.queries] == [500, 500, 200]


class TestNoteTypeReads:
    def test_field_values_cut_only_the_wanted_fields_in_sql(self):
        col = _ModelCollection()
        col.rows = [(1, "give up", "give in"), (2, "take up", None)]

        rows = note_type_field_values(
            "Phrasal Verbs", ["Phrasal", "Family", "Nope"], col=col
        )

        assert rows == [
            (1, {"Phrasal": "give up", "Family": "give in"}),
            (2, {"Phrasal": "take up", "Family": ""}),
        ]
        [(sql, args)] = col.queries
        # The backend's own field_at_index: the rest of each note never reaches Python.
        assert sql.count("field_at_index(flds, ?)") == 2
        assert args == (0, 2, 77) and "limit" not in sql

    def test_field_values_can_sample(self):
        col = _ModelCollection()
        note_type_field_values("Phrasal Verbs", ["Phrasal"], limit=5, col=col)
        [(sql, args)] = col.queries
        assert "order by random() limit ?" in sql and args == (0, 77, 5)

    def test_no_known_field_reads_nothing(self):
        col = _ModelCollection()
        assert note_type_field_values("Phrasal Verbs", ["Nope"], col=col) == []
        assert col.queries == []

    def test_an_unknown_note_type_reads_nothing(self):
        col = _ModelCollection()
        assert note_type_field_values("Other", ["Phrasal"], col=col) == []
        assert note_type_template_sources("Other", col=col) == []
        assert note_type_is_cloze("Other", col=col) is False
        assert note_type_template_deck_ids("Other", col=col) == {}

    def test_template_sources_in_order(self):
        assert note_type_template_sources("Phrasal Verbs", col=_ModelCollection()) == [
            ("Typed", "{{type:Phrasal}}", "A"),
            ("Listen", "{{Meaning}}", ""),
        ]

    def test_cloze_note_types_are_told_apart(self):
        assert note_type_is_cloze("Phrasal Verbs", col=_ModelCollection(cloze=True))
        assert not note_type_is_cloze("Phrasal Verbs", col=_ModelCollection())

    def test_deck_ids_per_template(self):
        col = _ModelCollection()
        col.rows = [(0, 10), (0, 11), (1, 10), (5, 99)]
        assert note_type_template_deck_ids("Phrasal Verbs", col=col) == {
            "Typed": {10, 11},
            "Listen": {10},
        }
        [(sql, _args)] = col.queries
        assert "odid" in sql  # a card in a filtered deck counts for its home deck

    def test_a_cloze_note_types_cards_all_count_for_its_template(self):
        col = _ModelCollection(cloze=True)
        col.rows = [(0, 10), (3, 12)]
        assert note_type_template_deck_ids("Phrasal Verbs", col=col)["Typed"] == {
            10,
            12,
        }

    def test_revealing_the_answer_reads_the_typing_box_first(self, monkeypatch):
        import omnia.core.system.anki_compat as compat

        calls: list[str] = []
        reviewer = types.SimpleNamespace(
            _getTypedAnswer=lambda: calls.append("typed"),
            _showAnswer=lambda: calls.append("show"),
        )
        monkeypatch.setattr(
            compat, "main_window", lambda: types.SimpleNamespace(reviewer=reviewer)
        )
        reviewer_reveal_answer()
        del reviewer._getTypedAnswer
        reviewer_reveal_answer()
        assert calls == ["typed", "show"]

    def test_card_note_fields(self):
        note = types.SimpleNamespace(items=lambda: [("Phrasal", "give up")])
        card = types.SimpleNamespace(note=lambda: note)
        assert card_note_fields(card) == {"Phrasal": "give up"}


class TestBackupCollection:
    def _mw(self, monkeypatch, create_backup):
        import aqt

        col = types.SimpleNamespace(create_backup=create_backup)
        pm = types.SimpleNamespace(backupFolder=lambda: "/backups")
        monkeypatch.setattr(aqt, "mw", types.SimpleNamespace(col=col, pm=pm))

    def test_it_forces_a_backup_into_anki_s_folder_and_waits(self, monkeypatch):
        from omnia.core.system.anki_compat import backup_collection

        calls = []
        self._mw(monkeypatch, lambda **kw: calls.append(kw))

        assert backup_collection("before a test") is True
        assert calls == [
            {"backup_folder": "/backups", "force": True, "wait_for_completion": True}
        ]

    def test_a_failure_is_reported_not_raised(self, monkeypatch):
        from omnia.core.system.anki_compat import backup_collection

        def boom(**_kw):
            raise OSError("disk full")

        self._mw(monkeypatch, boom)

        assert backup_collection("before a test") is False


class _DeckCollection:
    """Decks by name, ``set_deck`` and the undo calls, all recorded."""

    def __init__(self, decks: dict[str, int]) -> None:
        self.calls: list[tuple] = []
        self._decks = dict(decks)
        self.decks = types.SimpleNamespace(id=self._deck_id)

    def _deck_id(self, name: str, create: bool = False) -> int:
        if name not in self._decks:
            assert create
            self.calls.append(("create", name))
            self._decks[name] = 900 + len(self._decks)
        return self._decks[name]

    def add_custom_undo_entry(self, label: str) -> int:
        self.calls.append(("undo_entry", label))
        return 5

    def set_deck(self, ids: list[int], deck_id: int) -> None:
        self.calls.append(("set_deck", ids, deck_id))

    def merge_undo_entries(self, entry: int) -> str:
        self.calls.append(("merge", entry))
        return "changes"


class TestCreateDeck:
    def test_makes_the_deck_and_answers_its_stored_name(self):
        from omnia.core.system.anki_compat import create_deck

        col = _DeckCollection({"Default": 1})
        col.decks.name = lambda deck_id: {901: "Reading::Fixes"}[deck_id]

        assert create_deck("Reading::Fixes", col) == "Reading::Fixes"
        assert col.calls == [("create", "Reading::Fixes")]

    def test_a_deck_already_there_is_left_as_it_is(self):
        from omnia.core.system.anki_compat import create_deck

        col = _DeckCollection({"Default": 1})
        col.decks.name = lambda deck_id: "Default"

        assert create_deck("Default", col) == "Default"
        assert col.calls == []


class TestMoveCardsToDecks:
    def test_moves_into_one_undo_step_creating_a_missing_deck(self):
        from omnia.core.system.anki_compat import move_cards_to_decks

        col = _DeckCollection({"Prep::Track::1 Learn": 11})

        result = move_cards_to_decks(
            col,
            {"Prep::Track::1 Learn": [1, 2], "Prep::Track::3 Mock": [3]},
            undo_label="Omnia: organise",
        )

        assert result == "changes"
        assert col.calls == [
            ("undo_entry", "Omnia: organise"),
            ("set_deck", [1, 2], 11),
            ("create", "Prep::Track::3 Mock"),
            ("set_deck", [3], 901),
            ("merge", 5),
        ]

    def test_nothing_to_move_opens_no_entry(self, monkeypatch):
        import sys

        from omnia.core.system.anki_compat import move_cards_to_decks

        anki_collection = types.ModuleType("anki.collection")
        anki_collection.OpChanges = lambda: "empty"
        monkeypatch.setitem(sys.modules, "anki.collection", anki_collection)
        col = _DeckCollection({})

        assert move_cards_to_decks(col, {"X": []}, undo_label="x") == "empty"
        assert col.calls == []


class TestSetTemplateBacks:
    @staticmethod
    def _col(saved: list):
        model = {
            "name": "Vocab",
            "tmpls": [
                {"name": "a", "qfmt": "qa", "afmt": "A"},
                {"name": "b", "qfmt": "qb", "afmt": "B"},
            ],
        }

        def update_dict(changed):
            saved.append(changed)
            return "changes"

        models = types.SimpleNamespace(
            by_name=lambda name: model if name == "Vocab" else None,
            update_dict=update_dict,
        )
        return types.SimpleNamespace(models=models), model

    def test_only_the_named_backs_change_in_one_save_of_a_copy(self):
        from omnia.core.system.anki_compat import set_template_backs

        saved: list = []
        col, model = self._col(saved)

        assert set_template_backs(col, "Vocab", {"b": "B2", "gone": "x"}) == "changes"
        [written] = saved
        assert written["tmpls"] == [
            {"name": "a", "qfmt": "qa", "afmt": "A"},
            {"name": "b", "qfmt": "qb", "afmt": "B2"},
        ]
        assert model["tmpls"][1]["afmt"] == "B"

    def test_nothing_different_saves_nothing(self, monkeypatch):
        import sys

        from omnia.core.system.anki_compat import set_template_backs

        anki_collection = types.ModuleType("anki.collection")
        anki_collection.OpChanges = lambda: "empty"
        monkeypatch.setitem(sys.modules, "anki.collection", anki_collection)
        saved: list = []
        col, _ = self._col(saved)

        assert set_template_backs(col, "Vocab", {"a": "A"}) == "empty"
        assert set_template_backs(col, "Vocab", {}) == "empty"
        assert set_template_backs(col, "Gone", {"a": "A2"}) == "empty"
        assert saved == []
