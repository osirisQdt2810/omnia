"""The ``note-type`` op over a real repository: list, open, save, remove and Undo.

The dialog is a subclass that sets the fields Qt would, as in ``test_config_guards``: there is
no display here, and nothing under test touches Qt.
"""

from __future__ import annotations

import types

import pytest

import omnia.plugins  # noqa: F401 — registers plugins so config_model resolves
from omnia.core.components.config.note_types import OVERRIDES_KEY
from omnia.core.registry import get_registered
from omnia.core.system import anki_compat

_ID = "answer_grading"


class _Manager:
    def __init__(self, repo, plugin) -> None:
        self.config = repo
        self._plugin = plugin
        self.reloaded: list[str] = []

    def component(self, component_id: str):
        return self._plugin if self._plugin.id == component_id else None

    def reload(self, plugin_id: str) -> None:
        self.reloaded.append(plugin_id)

    def provider_view(self, _plugin_id: str) -> None:
        return None


@pytest.fixture
def window(config_repo, monkeypatch):
    from tests.gui.aqt_stubs import install_gui_stubs

    install_gui_stubs()
    from omnia.gui.shell.settings.dialog import SettingsDialog
    from omnia.gui.shell.settings.form.undo import SettingsUndo

    monkeypatch.setattr(
        anki_compat, "note_type_id_names", lambda: [(42, "Basic"), (7, "Vocab")]
    )
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

    monkeypatch.setattr(
        CollectionChoices,
        "read",
        classmethod(
            lambda cls: cls(
                note_types=("Basic", "Vocab"),
                templates_by_note_type={
                    "Basic": ("Card 1",),
                    "Vocab": ("word2mean", "mean2word"),
                },
            )
        ),
    )
    manager = _Manager(config_repo, get_registered()[_ID]())

    class _Dialog(SettingsDialog):
        def __init__(self) -> None:  # deliberately NOT SettingsDialog's
            self._manager = manager
            self._undo = SettingsUndo()
            self._frames = types.SimpleNamespace(has=lambda _id: False)
            self.pushed: list[str] = []

        def _push_card_state(self, plugin_id: str) -> None:
            self.pushed.append(plugin_id)

    return _Dialog()


def _send(window, action: str, **data):
    return window._on_note_type({"id": _ID, "action": action, **data})


def _stored(window) -> dict:
    return window._manager.config.raw_section(_ID).get(OVERRIDES_KEY, {})


class TestListAndOpen:
    def test_list_offers_the_collections_note_types(self, window):
        listing = _send(window, "list")
        assert listing["count"] == 0
        assert [item["label"] for item in listing["addable"]] == [
            "Basic",
            "Vocab",
            "Vocab › word2mean",
            "Vocab › mean2word",
        ]

    def test_open_draws_the_default_pages_rows_from_the_features_values(self, window):
        payload = _send(window, "open", noteType="42")
        page = window._config_ops.panel_payload(window._manager.component(_ID))
        assert [f["key"] for f in payload["fields"]] == [
            f["key"] for f in page["fields"]
        ]
        assert [f["key"] for f in payload["fields"] if f["overridable"]] == [
            "threshold",
            "case_sensitive",
            "choice_hard_from",
            "choice_slow_seconds",
            "choice_slow_penalty",
        ]
        assert payload["noteType"] == {
            "id": "42",
            "card": "",
            "name": "Basic",
            "label": "Basic",
            "parent": False,
            "enabled": True,
        }
        assert payload["stored"] is False and payload["changed"] == []
        assert payload["defaults"]["threshold"] == 0.7

    def test_render_draws_the_working_values(self, window):
        payload = _send(window, "render", noteType="42", values={"threshold": 0.9})
        assert payload["changed"] == ["threshold"]

    def test_no_note_type_is_an_error(self, window):
        assert "error" in _send(window, "open", noteType="")

    def test_an_unknown_feature_is_an_error(self, window):
        assert "error" in window._on_note_type({"id": "nope", "action": "list"})


def _full(window, **values) -> dict:
    """What a save keeps: every per-note-type value, the defaults under ``values``."""
    from omnia.gui.shell.settings.note_types import NoteTypeOps

    panel = NoteTypeOps(window)._panel(window._manager.component(_ID), {})
    return panel.full(values)


class TestVoiceAnswersFieldPickers:
    """A scope's field settings pick among that note type's own fields."""

    def test_the_key_phrases_field_offers_the_note_types_fields(
        self, window, monkeypatch
    ):
        from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

        monkeypatch.setattr(
            CollectionChoices,
            "read",
            classmethod(
                lambda cls: cls(
                    note_types=("Basic", "Vocab"),
                    fields_by_note_type={
                        "Basic": ("Front", "Back"),
                        "Vocab": ("Word", "Definition"),
                    },
                    templates_by_note_type={"Vocab": ("word2mean", "mean2word")},
                )
            ),
        )
        window._manager._plugin = get_registered()["voice_answer"]()

        page = window._on_note_type(
            {"id": "voice_answer", "action": "open", "noteType": "7"}
        )
        rows = {row["key"]: row for row in page["fields"]}

        # "None" first after Detect: the note type has no key phrases at all.
        assert [o["value"] for o in rows["key_phrases_field"]["options"]] == [
            "",
            "{none}",
            "Word",
            "Definition",
        ]
        assert rows["key_phrases_field"]["options"][1]["label"] == "None"
        assert rows["key_phrases_field"]["overridable"] is True
        assert rows["shortcut"]["overridable"] is False

    def test_hint_strength_is_greyed_by_the_scope_s_own_speech_model(self, window):
        window._manager._plugin = get_registered()["voice_answer"]()

        def unavailable(values):
            page = window._on_note_type(
                {
                    "id": "voice_answer",
                    "action": "render",
                    "noteType": "7",
                    "values": values,
                }
            )
            row = next(r for r in page["fields"] if r["key"] == "hint_strength")
            why = row.get("choiceUnavailable") or [""] * len(row["choices"])
            return dict(zip(row["choices"], why, strict=True))

        own = unavailable(
            {
                "own_speech_provider": "custom:home",
                "own_speech_model": "parakeet-tdt-0.6b-v2",
            }
        )
        assert "parakeet-tdt-0.6b-v2" in own["full"]
        assert not unavailable({}).get("full")


class TestSave:
    def test_a_full_copy_is_stored_and_the_feature_reloads(self, window):
        answer = _send(window, "save", noteType="42", values={"threshold": 0.9})

        assert answer == {"count": 1, "stored": True, "saved": "Basic"}
        assert _stored(window) == {
            "42": {"name": "Basic", "values": _full(window, threshold=0.9)}
        }
        assert window._manager.reloaded == [_ID] and window.pushed == [_ID]

    def test_saving_with_no_change_pins_the_defaults(self, window):
        answer = _send(window, "save", noteType="42", values={})

        assert answer["stored"] is True and answer["count"] == 1
        assert _stored(window)["42"]["values"] == _full(window)

    def test_a_later_default_change_does_not_reach_a_saved_copy(self, window):
        _send(window, "save", noteType="42", values={})
        window._manager.config.update_section(_ID, {"threshold": 0.5})

        assert _stored(window)["42"]["values"]["threshold"] == 0.7

    def test_a_shared_setting_is_never_written(self, window):
        before = window._manager.config.raw_section(_ID).get("show_stats")

        _send(
            window,
            "save",
            noteType="42",
            values={"threshold": 0.9, "show_stats": not before},
        )

        assert window._manager.config.raw_section(_ID).get("show_stats") == before
        assert "show_stats" not in _stored(window)["42"]["values"]

    def test_it_merges_onto_the_stored_map(self, window):
        window._manager.config.update_section(
            _ID, {OVERRIDES_KEY: {"999": {"name": "Other", "values": {"x": 1}}}}
        )

        _send(window, "save", noteType="42", values={"threshold": 0.9})

        assert set(_stored(window)) == {"999", "42"}

    def test_a_value_the_model_refuses_writes_nothing(self, window):
        answer = _send(window, "save", noteType="42", values={"threshold": 7.0})

        assert answer["error"].startswith("Not saved")
        assert _stored(window) == {} and window._manager.reloaded == []

    def test_undo_restores_the_empty_map_after_the_first_save(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})

        window._on_undo_config({})

        assert _stored(window) == {}


class TestCopy:
    def test_targets_are_every_other_note_type_and_card(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})

        targets = _send(window, "targets", noteType="42")["targets"]

        assert [(t["label"], t["stored"]) for t in targets] == [
            ("Vocab", False),
            ("Vocab › word2mean", False),
            ("Vocab › mean2word", False),
        ]

    def test_a_copy_stores_the_sources_values_on_the_target(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})

        answer = _send(
            window, "copy", noteType="42", to={"noteType": "7", "card": "word2mean"}
        )

        assert answer["copied"] == "Vocab › word2mean" and answer["count"] == 2
        stored = _stored(window)["7"]["cards"]["word2mean"]["values"]
        assert stored == _stored(window)["42"]["values"]

    def test_a_target_with_its_own_settings_is_asked_about_first(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})
        _send(window, "save", noteType="7", values={"threshold": 0.5})

        asked = _send(window, "copy", noteType="42", to={"noteType": "7"})
        assert asked == {"exists": "Vocab"}
        assert _stored(window)["7"]["values"]["threshold"] == 0.5

        _send(window, "copy", noteType="42", to={"noteType": "7"}, replace=True)
        assert _stored(window)["7"]["values"]["threshold"] == 0.9

    def test_a_source_with_nothing_of_its_own_is_refused(self, window):
        answer = _send(window, "copy", noteType="42", to={"noteType": "7"})

        assert answer["error"].startswith("Save Basic first")
        assert _stored(window) == {}

    def test_a_scope_is_not_copied_onto_itself_nor_to_a_missing_card(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})

        before = _stored(window)

        assert "error" in _send(window, "copy", noteType="42", to={"noteType": "42"})
        assert "error" in _send(
            window, "copy", noteType="42", to={"noteType": "7", "card": "nope"}
        )
        assert "error" in _send(window, "copy", noteType="42", to="7")
        assert (
            _stored(window)
            == before
            == {"42": {"name": "Basic", "values": _full(window, threshold=0.9)}}
        )

    def test_undo_takes_the_copy_back(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})
        _send(window, "copy", noteType="42", to={"noteType": "7"})

        window._on_undo_config({})

        assert set(_stored(window)) == {"42"}


class TestCards:
    def test_a_new_card_opens_from_its_note_types_copy(self, window):
        _send(window, "save", noteType="7", values={"threshold": 0.9})

        payload = _send(window, "open", noteType="7", card="word2mean")

        assert payload["stored"] is False
        assert payload["noteType"]["parent"] is True
        assert payload["noteType"]["label"] == "Vocab › word2mean"
        assert payload["changed"] == ["threshold"]

    def test_a_card_save_keeps_the_note_type_and_answers_its_label(self, window):
        _send(window, "save", noteType="7", values={"threshold": 0.9})

        answer = _send(
            window, "save", noteType="7", card="word2mean", values={"threshold": 0.5}
        )

        assert answer == {"count": 2, "stored": True, "saved": "Vocab › word2mean"}
        entry = _stored(window)["7"]
        assert entry["values"]["threshold"] == 0.9
        assert entry["cards"]["word2mean"]["values"] == _full(window, threshold=0.5)

    def test_a_card_not_in_the_note_type_is_refused_for_open_and_save(self, window):
        assert "error" in _send(window, "open", noteType="7", card="nope")
        answer = _send(window, "save", noteType="7", card="nope", values={})
        assert "error" in answer and _stored(window) == {}

    def test_a_card_save_onto_unreadable_cards_is_refused_and_keeps_them(self, window):
        stored = {"7": {"name": "Vocab", "values": {}, "cards": ["unreadable"]}}
        window._manager.config.update_section(_ID, {OVERRIDES_KEY: stored})

        answer = _send(window, "save", noteType="7", card="word2mean", values={})

        assert "error" in answer and _stored(window) == stored

    def test_a_card_name_that_is_not_text_or_too_long_is_refused(self, window):
        assert "error" in _send(window, "open", noteType="7", card=["x"])
        assert "error" in _send(window, "open", noteType="7", card="x" * 201)

    def test_a_card_not_in_the_note_type_can_still_be_removed(self, window):
        window._manager.config.update_section(
            _ID,
            {OVERRIDES_KEY: {"7": {"name": "Vocab", "cards": {"old": {"values": {}}}}}},
        )

        answer = _send(window, "remove", noteType="7", card="old")

        assert answer["removed"] == "Vocab › old" and _stored(window) == {}

    def test_removing_the_note_type_removes_its_cards(self, window):
        _send(window, "save", noteType="7", values={})
        _send(window, "save", noteType="7", card="word2mean", values={})

        answer = _send(window, "remove", noteType="7")

        assert answer["count"] == 0 and _stored(window) == {}


class TestRemove:
    def test_it_drops_the_entry_and_answers_the_listing(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})

        answer = _send(window, "remove", noteType="42")

        assert answer["removed"] == "Basic" and answer["count"] == 0
        assert _stored(window) == {}

    def test_undo_brings_it_back(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})
        _send(window, "remove", noteType="42")

        window._on_undo_config({})

        assert _stored(window)["42"]["values"]["threshold"] == 0.9


class TestEnable:
    def test_off_keeps_the_settings_and_answers_the_listing(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})

        answer = _send(window, "enable", noteType="42", on=False)

        assert answer["switched"] == "Answer Grading is off for Basic"
        assert answer["rows"][0]["enabled"] is False and answer["count"] == 1
        assert _stored(window)["42"]["enabled"] is False
        assert _stored(window)["42"]["values"]["threshold"] == 0.9

    def test_on_again_drops_the_key(self, window):
        _send(window, "save", noteType="42", values={})
        _send(window, "enable", noteType="42", on=False)

        answer = _send(window, "enable", noteType="42", on=True)

        assert answer["switched"] == "Answer Grading is on for Basic"
        assert "enabled" not in _stored(window)["42"]

    def test_a_card_switches_on_its_own(self, window):
        _send(window, "save", noteType="7", card="word2mean", values={})

        _send(window, "enable", noteType="7", card="word2mean", on=False)

        assert _stored(window)["7"]["cards"]["word2mean"]["enabled"] is False

    def test_undo_switches_it_back(self, window):
        _send(window, "save", noteType="42", values={})
        _send(window, "enable", noteType="42", on=False)

        window._on_undo_config({})

        assert "enabled" not in _stored(window)["42"]

    def test_the_open_payload_carries_the_switch(self, window):
        _send(window, "save", noteType="7", values={})
        _send(window, "enable", noteType="7", on=False)

        assert _send(window, "open", noteType="7")["noteType"]["enabled"] is False
        # A card not stored follows its note type.
        card = _send(window, "open", noteType="7", card="word2mean")
        assert card["noteType"]["enabled"] is False

    def test_a_scope_not_stored_has_no_switch(self, window):
        answer = _send(window, "enable", noteType="42", on=False)

        assert answer == {
            "error": "Save Basic first: it has no settings of its own to switch."
        }
        assert _stored(window) == {} and window._manager.reloaded == []

    @pytest.mark.parametrize("on", [None, "false", 0])
    def test_a_switch_that_is_not_a_bool_is_refused(self, window, on):
        _send(window, "save", noteType="42", values={})
        before = _stored(window)

        assert "error" in _send(window, "enable", noteType="42", on=on)
        assert _stored(window) == before


class TestATakenCard:
    """A card another component asks itself is not opened for this feature (ADR-124)."""

    @staticmethod
    def _take() -> None:
        from omnia.core.components.services import TakenCard, TakenCards

        TakenCards.declare(
            "wordweb_voice",
            [TakenCard("wordweb_voice", _ID, "Vocab", "mean2word", "Taken by voice.")],
        )

    @pytest.fixture
    def taken(self):
        from omnia.core.components.services import TakenCards

        self._take()
        yield
        TakenCards.withdraw("wordweb_voice")

    def test_picking_it_says_why_and_opens_nothing(self, window, taken):
        assert _send(window, "open", noteType="7", card="mean2word") == {
            "error": "Taken by voice."
        }
        assert "error" in _send(
            window, "save", noteType="7", card="mean2word", values={}
        )
        assert _stored(window) == {}

    def test_its_note_type_and_other_cards_still_open(self, window, taken):
        assert "error" not in _send(window, "open", noteType="7")
        assert "error" not in _send(window, "open", noteType="7", card="word2mean")

    def test_its_own_switch_is_refused(self, window, taken):
        assert _send(window, "enable", noteType="7", card="mean2word", on=True) == {
            "error": "Taken by voice."
        }

    def test_switching_it_off_is_allowed(self, window):
        from omnia.core.components.services import TakenCards

        # Saved (and on) before the card was taken: switching it off frees nothing.
        _send(window, "save", noteType="7", card="mean2word", values={})
        self._take()
        try:
            answer = _send(window, "enable", noteType="7", card="mean2word", on=False)
        finally:
            TakenCards.withdraw("wordweb_voice")

        assert "error" not in answer
        assert _stored(window)["7"]["cards"]["mean2word"]["enabled"] is False

    @staticmethod
    def _vocab_off(window) -> dict:
        """Vocab stored and switched off: its taken card, with no switch of its own, is off."""
        window._manager.config.update_section(
            _ID,
            {OVERRIDES_KEY: {"7": {"name": "Vocab", "values": {}, "enabled": False}}},
        )
        window._manager.reloaded.clear()
        return _stored(window)

    def test_switching_its_note_type_on_is_refused_and_writes_nothing(
        self, window, taken
    ):
        before = self._vocab_off(window)

        answer = _send(window, "enable", noteType="7", on=True)

        assert answer == {"error": "Taken by voice."}
        assert _stored(window) == before and window._manager.reloaded == []

    def test_its_note_type_switches_on_when_the_card_keeps_its_own_off(
        self, window, taken
    ):
        before = self._vocab_off(window)
        before["7"]["cards"] = {"mean2word": {"values": {}, "enabled": False}}
        window._manager.config.update_section(_ID, {OVERRIDES_KEY: before})

        assert "error" not in _send(window, "enable", noteType="7", on=True)
        assert _stored(window)["7"]["cards"]["mean2word"]["enabled"] is False

    def test_removing_its_note_type_is_refused_and_writes_nothing(self, window, taken):
        before = self._vocab_off(window)

        assert _send(window, "remove", noteType="7") == {"error": "Taken by voice."}
        assert _stored(window) == before and window._manager.reloaded == []

    def test_undo_that_turns_it_back_on_is_refused_and_writes_nothing(self, window):
        from omnia.core.components.services import TakenCards

        # Vocab saved and switched off before the card was taken; Undo would turn it on.
        _send(window, "save", noteType="7", values={})
        _send(window, "enable", noteType="7", on=False)
        before = _stored(window)
        window._manager.reloaded.clear()
        self._take()
        try:
            answer = window._on_undo_config({})
        finally:
            TakenCards.withdraw("wordweb_voice")

        assert answer == {"error": "Not undone — Taken by voice."}
        assert _stored(window) == before and window._manager.reloaded == []

    def test_undo_that_leaves_it_off_still_works(self, window, taken):
        _send(window, "save", noteType="7", values={})
        _send(window, "enable", noteType="7", on=False)
        _send(window, "save", noteType="7", values={"threshold": 0.9})

        assert "error" not in window._on_undo_config({})
        assert _stored(window)["7"]["enabled"] is False

    def test_switching_its_note_type_off_and_removing_an_on_one_are_allowed(
        self, window, taken
    ):
        _send(window, "save", noteType="7", values={})
        assert "error" not in _send(window, "remove", noteType="7")

        _send(window, "save", noteType="7", values={})
        assert "error" not in _send(window, "enable", noteType="7", on=False)


@pytest.fixture
def sources_plugin(window, monkeypatch):
    """A feature with a list of item sources, its note types' fields known to the pickers."""
    from pydantic import Field

    from omnia.core.components.config.base import PersistedModel
    from omnia.core.plugin import FeaturePlugin
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

    class _Settings(PersistedModel):
        move_on: list = Field(
            default_factory=list,
            title="Move on",
            renders_as="item_sources",
            rules_folder="move_rules",
            per_note_type=True,
        )
        hide_with: dict = Field(
            default_factory=dict,
            title="Hide with them",
            renders_as="template_blocks",
            blocks_of="move_on",
            per_note_type=True,
        )
        word_field: str = Field(
            "", title="Word field", renders_as="note_field", per_note_type=True
        )
        threshold: float = Field(0.5, title="Threshold")

    class _Sources(FeaturePlugin):
        id = "item_sources_probe"
        name = "Item sources probe"
        config_model = _Settings

        def on_enable(self, ctx) -> None:
            pass

        def on_disable(self, ctx) -> None:
            pass

    monkeypatch.setattr(
        CollectionChoices,
        "read",
        classmethod(
            lambda cls: cls(
                note_types=("Basic", "Vocab"),
                fields_by_note_type={
                    "Basic": ("Front", "Back"),
                    "Vocab": ("Word", "Synonyms"),
                },
                templates_by_note_type={
                    "Basic": ("Card 1",),
                    "Vocab": ("word2mean", "mean2word"),
                },
            )
        ),
    )
    plugin = _Sources()
    window._manager._plugin = plugin
    return plugin


def _ops(window, tmp_path, notes=None):
    from omnia.gui.shell.settings.note_types import ItemSourceOps, NoteTypeOps

    found = notes or {"Vocab": [{"Word": "rally", "Synonyms": "recover; bounce back"}]}
    return NoteTypeOps(
        window, ItemSourceOps(lambda: tmp_path, notes=lambda name: found.get(name, []))
    )


def _ask(window, tmp_path, action: str, **data):
    return _ops(window, tmp_path).answer(
        {"id": "item_sources_probe", "action": action, "noteType": "7", **data}
    )


class TestItemSources:
    def test_open_decorates_the_item_sources_row(
        self, window, sources_plugin, tmp_path
    ):
        page = _ask(window, tmp_path, "open", card="word2mean")
        row = next(r for r in page["fields"] if r["key"] == "move_on")

        assert row["control"] == "item_sources"
        assert row["options"] == ["Word", "Synonyms"]
        assert row["value"] == [] and row["ruleSources"] == []
        assert row["scope"] == {
            "id": "item_sources_probe",
            "noteType": "7",
            "card": "word2mean",
        }
        assert "items" in row["skeletons"]

    def test_item_rule_checks_on_the_note_types_notes(
        self, window, sources_plugin, tmp_path
    ):
        out = _ask(
            window,
            tmp_path,
            "item-rule",
            key="move_on",
            field="Synonyms",
            kind="items",
            rule={"mode": "regex", "pattern": "[^;]+"},
        )

        assert out["ok"] is True and out["samples"]

    def test_item_preview_reads_each_source(self, window, sources_plugin, tmp_path):
        out = _ask(
            window,
            tmp_path,
            "item-preview",
            key="move_on",
            sources=[{"field": "Synonyms"}],
        )

        assert out == {
            "sources": [
                {"field": "Synonyms", "count": 2, "items": ["recover", "bounce back"]}
            ]
        }

    @pytest.fixture
    def templates(self, monkeypatch):
        """Vocab's templates: a script shows Synonyms, beside a block that says the card."""
        monkeypatch.setattr(
            anki_compat,
            "note_type_template_sources",
            lambda name, col=None: [
                (
                    card,
                    "",
                    f"<script>'{{{{Synonyms}}}}'</script>{{{{Word}}}}<b>{card}</b>",
                )
                for card in ("word2mean", "mean2word")
            ],
        )

    def test_item_marks_looks_at_the_scopes_cards(
        self, window, sources_plugin, tmp_path, templates
    ):
        def cards(**scope):
            out = _ask(
                window,
                tmp_path,
                "item-marks",
                key="move_on",
                fields=["Synonyms", 3],
                **scope,
            )
            return out["cards"], out["fields"][0]["cards"]

        assert cards(card="mean2word") == (1, ["mean2word"])
        assert cards() == (2, ["word2mean", "mean2word"])

        # A card with settings of its own does not follow its note type's.
        _ask(window, tmp_path, "save", card="mean2word", values={})
        assert cards() == (1, ["word2mean"])

    def test_item_blocks_reads_the_scopes_cards(
        self, window, sources_plugin, tmp_path, templates
    ):
        out = _ask(
            window,
            tmp_path,
            "item-blocks",
            key="move_on",
            fields=["Word"],
            card="word2mean",
        )

        assert out == {
            "fields": [
                {"field": "Word", "blocks": [{"key": "b", "label": "word2mean"}]}
            ]
        }

    def test_open_gives_the_blocks_row_its_scope(
        self, window, sources_plugin, tmp_path
    ):
        page = _ask(window, tmp_path, "open", card="word2mean")
        row = next(r for r in page["fields"] if r["key"] == "hide_with")

        assert row["control"] == "template_blocks" and row["blocksOf"] == "move_on"
        assert row["scope"] == {
            "id": "item_sources_probe",
            "noteType": "7",
            "card": "word2mean",
        }

    def test_an_unknown_key_or_one_of_another_kind_is_refused(
        self, window, sources_plugin, tmp_path
    ):
        assert "error" in _ask(window, tmp_path, "item-preview", key="nope")
        assert "error" in _ask(window, tmp_path, "item-rule", key="word_field")

    def test_a_taken_card_is_refused(self, window, sources_plugin, tmp_path):
        from omnia.core.components.services import TakenCard, TakenCards

        TakenCards.declare(
            "probe_taker",
            [
                TakenCard(
                    "probe_taker", "item_sources_probe", "Vocab", "mean2word", "Taken."
                )
            ],
        )
        try:
            out = _ask(
                window,
                tmp_path,
                "item-preview",
                card="mean2word",
                key="move_on",
                sources=[{"field": "Synonyms"}],
            )
        finally:
            TakenCards.withdraw("probe_taker")

        assert out == {"error": "Taken."}

    def test_a_copy_names_the_sources_the_target_lacks(
        self, window, sources_plugin, tmp_path
    ):
        ops = _ops(window, tmp_path)
        values = {
            "move_on": [{"field": "Synonyms"}, {"field": "Antonyms"}],
            "word_field": "Word",
        }

        assert ops._missing_fields(sources_plugin, values, "Vocab") == ["Move on"]
        assert ops._missing_fields(sources_plugin, values, "Basic") == [
            "Move on",
            "Word field",
        ]
        assert ops._missing_fields(sources_plugin, values, "Unknown") == []

    def test_a_source_whose_field_differs_only_in_case_is_named(
        self, window, sources_plugin, tmp_path
    ):
        # A note's items are read by the field's exact name: "synonyms" reads nothing.
        ops = _ops(window, tmp_path)

        assert ops._missing_fields(
            sources_plugin, {"move_on": [{"field": "synonyms"}]}, "Vocab"
        ) == ["Move on"]

    def test_the_copy_answer_names_the_fields_the_target_lacks(
        self, window, sources_plugin, tmp_path
    ):
        saved = _ask(
            window,
            tmp_path,
            "save",
            values={"move_on": [{"field": "Synonyms"}], "word_field": "Word"},
        )
        assert saved.get("stored") is True, saved

        answer = _ask(window, tmp_path, "copy", to={"noteType": "42"})

        assert answer["copied"] == "Basic"
        assert answer["missingFields"] == ["Move on", "Word field"]

    def test_a_pickers_fixed_entry_names_no_field(self, window, tmp_path, monkeypatch):
        """Voice Answer's "None" key phrases is a choice of the picker, not a field."""
        from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

        plugin = get_registered()["voice_answer"]()
        ops = _ops(window, tmp_path)
        monkeypatch.setattr(
            CollectionChoices,
            "read",
            classmethod(
                lambda cls: cls(
                    note_types=("Vocab",), fields_by_note_type={"Vocab": ("Word",)}
                )
            ),
        )

        assert (
            ops._missing_fields(plugin, {"key_phrases_field": "{none}"}, "Vocab") == []
        )
        assert ops._missing_fields(plugin, {"key_phrases_field": "Gone"}, "Vocab") == [
            "Key phrases field"
        ]


class TestUnlisted:
    """``unlisted``: whether the feature runs on the note types it stores nothing for."""

    def test_off_is_stored_and_answers_the_listing(self, window):
        assert _send(window, "list")["runUnlisted"] is True

        answer = _send(window, "unlisted", on=False)

        assert answer["runUnlisted"] is False
        assert answer["switched"] == (
            "Answer Grading runs only on the note types listed"
        )
        assert window._manager.config.raw_section(_ID)["run_unlisted"] is False
        assert window._manager.reloaded == [_ID]
        # An unlisted note type's form says it is off.
        assert _send(window, "open", noteType="42")["noteType"]["enabled"] is False

    def test_a_switch_already_as_asked_writes_nothing_and_offers_no_undo(self, window):
        answer = _send(window, "unlisted", on=True)

        assert "switched" not in answer and answer["runUnlisted"] is True
        assert "run_unlisted" not in window._manager.config.raw_section(_ID)
        assert window._manager.reloaded == []

    def test_undo_puts_it_back(self, window):
        _send(window, "unlisted", on=False)

        assert "error" not in window._on_undo_config({})

        assert window._manager.config.raw_section(_ID)["run_unlisted"] is True

    @pytest.mark.parametrize("on", [None, "false", 0])
    def test_a_value_that_is_not_a_bool_is_refused(self, window, on):
        assert "error" in _send(window, "unlisted", on=on)
        assert "run_unlisted" not in window._manager.config.raw_section(_ID)

    def test_turning_it_on_over_a_taken_card_is_refused(self, window):
        from omnia.core.components.services import TakenCards

        _send(window, "unlisted", on=False)
        window._manager.reloaded.clear()
        TestATakenCard._take()
        try:
            answer = _send(window, "unlisted", on=True)
            undo = window._on_undo_config({})
        finally:
            TakenCards.withdraw("wordweb_voice")

        assert answer == {"error": "Taken by voice."}
        assert undo == {"error": "Not undone — Taken by voice."}
        assert window._manager.config.raw_section(_ID)["run_unlisted"] is False
        assert window._manager.reloaded == []

    def test_turning_it_on_is_allowed_when_the_taken_card_stays_off(self, window):
        from omnia.core.components.services import TakenCards

        stored = {"7": {"name": "Vocab", "values": {}, "enabled": False}}
        window._manager.config.update_section(
            _ID, {OVERRIDES_KEY: stored, "run_unlisted": False}
        )
        TestATakenCard._take()
        try:
            answer = _send(window, "unlisted", on=True)
        finally:
            TakenCards.withdraw("wordweb_voice")

        assert answer["runUnlisted"] is True
