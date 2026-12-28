from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import shortcut_label
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.add_film import AddFilmFeature
from omnia.plugins.samples.sample.movie_listening.add_film.config import (
    AddFilmNoteType,
    AddFilmSettings,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making import service
from omnia.plugins.samples.sample.movie_listening.add_film.making.notes import FIELDS
from omnia.plugins.samples.sample.scope import FeatureScope

AddFilmService = service.AddFilmService


class _Hub:
    def __init__(self):
        self.asked = []

    def stt(self, **choice):
        self.asked.append(choice)
        raise ProviderError("choose a speech model")

    def llm(self, **choice):
        return SimpleNamespace(**choice)


@pytest.fixture
def menu(monkeypatch):
    shown = []
    monkeypatch.setattr(
        anki_compat,
        "add_tools_menu_action",
        lambda label, run, shortcut: shown.append((label, label.vi, shortcut))
        or shown[-1],
    )
    monkeypatch.setattr(
        anki_compat, "remove_tools_menu_action", lambda action: shown.remove(action)
    )
    return shown


def _scope(**settings):
    return FeatureScope(
        AddFilmSettings(**settings),
        {
            "Other": AddFilmNoteType(enabled=True),
            "Films": AddFilmNoteType(enabled=True),
        },
    )


class TestLifecycle:
    def test_on_it_is_in_the_menu_and_off_it_is_gone(self, menu):
        ctx = SimpleNamespace(providers=_Hub())
        feature = AddFilmFeature()

        feature.attach(ctx, _scope())
        keys = shortcut_label("Ctrl+Shift+F")
        assert menu == [
            (
                f"Omnia · Add a film ({keys})",
                f"Omnia · Thêm phim ({keys})",
                "Ctrl+Shift+F",
            )
        ]
        assert AddFilmService.running() is not None

        feature.detach(ctx)
        assert menu == [] and AddFilmService.running() is None
        feature.detach(ctx)  # harmless

    def test_the_panes_button_closes_the_settings_and_opens_the_window(
        self, menu, monkeypatch
    ):
        done = []
        settings = SimpleNamespace(close=lambda: done.append("closed"))
        monkeypatch.setattr(anki_compat, "single_shot", lambda _ms, run: run())
        monkeypatch.setattr(AddFilmService, "open", lambda _s: done.append("opened"))
        assert AddFilmFeature.press(settings) is False and done == []

        AddFilmFeature().attach(SimpleNamespace(providers=_Hub()), _scope())
        assert AddFilmFeature.press(settings) is True
        assert done == ["closed", "opened"]
        AddFilmFeature().detach(SimpleNamespace())

    def test_a_profile_that_closes_stops_the_work(self):
        running = AddFilmService(SimpleNamespace(providers=_Hub()), _scope())
        stopped = []
        running._window = SimpleNamespace(abandon=lambda: stopped.append(True))

        running._abandon()
        running._closed()
        running._abandon()

        assert stopped == [True]


class TestWhatItUses:
    def test_the_first_note_type_that_holds_a_scene(self, monkeypatch):
        fields = {"Other": ["Front"], "Films": [*FIELDS, "Notes"]}
        monkeypatch.setattr(anki_compat, "note_type_field_names", fields.__getitem__)

        found = AddFilmService(SimpleNamespace(providers=_Hub()), _scope()).note_type

        assert found == "Films"

    def test_the_deck_the_settings_name(self, monkeypatch):
        running = AddFilmService(
            SimpleNamespace(providers=_Hub()), _scope(parent_deck="English::Films")
        )
        monkeypatch.setattr(anki_compat, "find_note_ids", lambda _query, _col: [])
        fields = {"Other": [], "Films": []}
        monkeypatch.setattr(anki_compat, "note_type_field_names", fields.__getitem__)
        assert running.deck("Alien") == "English::Films::Alien"

        fields["Films"] = FIELDS
        assert running.deck("Alien") == "English::Films::Alien"

    def test_scenes_are_added_where_the_settings_say(self, monkeypatch):
        running = AddFilmService(
            SimpleNamespace(providers=_Hub()), _scope(parent_deck="English::Films")
        )
        written = []
        monkeypatch.setattr(anki_compat, "note_type_field_names", lambda _name: FIELDS)
        monkeypatch.setattr(
            service.FilmNotes, "write", lambda self, *_: written.append(self._parent)
        )
        monkeypatch.setattr(
            anki_compat,
            "run_collection_op",
            lambda op, on_success, on_failure: on_success(op(None)),
        )
        counts = []

        running.add(None, [], counts.append, counts.append)

        assert written == ["English::Films"] and counts == [0]

    def test_the_models_the_settings_name_or_why_there_is_none(self):
        hub = _Hub()
        running = AddFilmService(
            SimpleNamespace(providers=hub),
            _scope(speech_model="w", speech_provider="p", text_model="t"),
        )

        assert running.speech_model() == (None, "choose a speech model")
        assert hub.asked == [{"provider": "p", "model": "w", "mode": ""}]
        assert running.text_model()[0].model == "t"

    def test_an_unknown_picture_is_the_small_video(self):
        assert AddFilmSettings.picture_of("new") == AddFilmSettings.picture_of("small")
        assert AddFilmSettings.picture_of("sound") is None
