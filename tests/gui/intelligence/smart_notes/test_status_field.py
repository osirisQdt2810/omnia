"""The "Record generation status in a field" option: when the field gets created, and when not.

Adding a field is a schema change that forces a one-way full sync, so the settings save may
only offer it right after the user ticks the option, and may only add it with their yes. The
controller runs headless over a fake store; the collection seams and the Yes/No question are
replaced with recorders.
"""

from __future__ import annotations

import types

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.intelligence.smart_notes.controllers import (  # noqa: E402
    config as config_controller,
)
from omnia.gui.intelligence.smart_notes.controllers.config import (  # noqa: E402
    ConfigController,
)
from omnia.plugins.intelligence.smart_notes.config import (  # noqa: E402
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (  # noqa: E402
    STATUS_FIELD,
)


class _Store:
    def __init__(self, settings: SmartNotesSettings) -> None:
        self.settings = settings

    def load(self) -> SmartNotesSettings:
        return self.settings

    def save(self, updated: SmartNotesSettings) -> None:
        self.settings = updated


class _Harness:
    """Runs ``on_save`` with the option posted, recording every question and field added."""

    def __init__(self, monkeypatch, *, stored_on=False, answer=True, fields=None):
        from omnia.core.components.config.models import LLMSettings

        def configured(name: str) -> SmartNotesNoteTypeConfig:
            return SmartNotesNoteTypeConfig(
                note_type=name,
                base_field="Word",
                fields=[SmartNotesFieldConfig(field="Definition", enabled=True)],
            )

        self.store = _Store(
            SmartNotesSettings(
                note_types=[configured("Vocab"), configured("Later")],
                gen_status_field=stored_on,
            )
        )
        self.fields = (
            fields
            if fields is not None
            else {"Vocab": ["Word", "Definition"], "Later": ["Word", "Definition"]}
        )
        self.questions: list[str] = []
        self.added: list[tuple[list[str], str]] = []
        compat = config_controller.anki_compat
        monkeypatch.setattr(compat, "single_shot", lambda _ms, callback: callback())
        monkeypatch.setattr(
            compat,
            "note_type_field_names",
            lambda name: list(self.fields.get(name, [])),
        )

        def add(names, field, *, on_done=None):
            self.added.append((list(names), field))

        monkeypatch.setattr(compat, "add_field_to_note_types", add)

        def confirm(question: str) -> bool:
            self.questions.append(question)
            return answer

        monkeypatch.setattr(ConfigController, "_confirm", staticmethod(confirm))
        ctx = types.SimpleNamespace(
            store=self.store,
            settings=self.store.load,
            repo=types.SimpleNamespace(llm_settings=lambda: LLMSettings()),
        )
        self.controller = ConfigController(ctx, reject=lambda _note_type: None)

    def save(self, ticked: bool, note_type: str = "Vocab") -> dict:
        return self.controller.on_save(
            {
                "note_type": note_type,
                "base_field": "Word",
                "rows": [
                    {
                        "field": "Definition",
                        "prompt": "",
                        "depends_on": [],
                        "enabled": True,
                    }
                ],
                "decks": [],
                "options": {"gen_status_field": ticked},
            }
        )


class TestCreatingTheStatusField:
    def test_ticking_and_confirming_adds_the_field_everywhere_it_is_missing(
        self, monkeypatch
    ):
        harness = _Harness(monkeypatch, answer=True)

        assert harness.save(ticked=True) == {"ok": True}

        assert harness.store.settings.gen_status_field is True
        assert len(harness.questions) == 1
        assert "full sync" in harness.questions[0]
        ((names, field),) = harness.added
        assert sorted(names) == ["Later", "Vocab"] and field == STATUS_FIELD

    def test_declining_keeps_the_option_but_adds_nothing(self, monkeypatch):
        harness = _Harness(monkeypatch, answer=False)

        harness.save(ticked=True)

        assert harness.store.settings.gen_status_field is True
        assert len(harness.questions) == 1
        assert harness.added == []

    def test_saving_with_the_option_off_asks_nothing(self, monkeypatch):
        harness = _Harness(monkeypatch)

        harness.save(ticked=False)

        assert harness.questions == []
        assert harness.added == []

    def test_a_note_type_configured_after_opting_in_is_offered_it_alone(
        self, monkeypatch
    ):
        harness = _Harness(
            monkeypatch,
            stored_on=True,
            fields={
                "Vocab": ["Word", "Definition", STATUS_FIELD],
                "Later": ["Word", "Definition"],
            },
        )

        harness.save(ticked=True, note_type="Later")

        assert len(harness.questions) == 1
        assert "Later" in harness.questions[0] and "Vocab" not in harness.questions[0]
        assert harness.added == [(["Later"], STATUS_FIELD)]

    def test_saving_a_note_type_that_has_it_asks_nothing(self, monkeypatch):
        harness = _Harness(
            monkeypatch,
            stored_on=True,
            fields={"Vocab": ["Word", STATUS_FIELD.lower()], "Later": ["Word"]},
        )

        harness.save(ticked=True, note_type="Vocab")

        assert harness.questions == []
        assert harness.added == []

    def test_unticking_never_removes_the_field(self, monkeypatch):
        harness = _Harness(monkeypatch, stored_on=True)

        harness.save(ticked=False)

        assert harness.store.settings.gen_status_field is False
        assert harness.added == [] and harness.questions == []


class TestTheTableNeverOffersTheStatusField:
    def test_it_is_hidden_from_the_field_list(self, monkeypatch):
        from omnia.gui.intelligence.smart_notes.context import smart_note_type_fields

        monkeypatch.setattr(
            config_controller.anki_compat,
            "note_type_field_names",
            lambda _name: ["Word", STATUS_FIELD, "Definition"],
        )

        assert smart_note_type_fields("Vocab") == ["Word", "Definition"]
