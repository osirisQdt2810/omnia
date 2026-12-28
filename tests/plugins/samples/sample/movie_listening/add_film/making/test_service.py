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
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    TRACK,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.add_film.shelf import ShelfService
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
        lambda label, run, shortcut="": shown.append((label, label.vi, shortcut))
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
            ),
            ("Omnia · My films", "Omnia · Phim của tôi", ""),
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
        assert AddFilmFeature.press_second(settings) is False

        AddFilmFeature().attach(SimpleNamespace(providers=_Hub()), _scope())
        assert AddFilmFeature.press(settings) is True
        assert done == ["closed", "opened"]

        monkeypatch.setattr(ShelfService, "open", lambda _s: done.append("shelf"))
        assert AddFilmFeature.press_second(settings) is True
        assert done[2:] == ["closed", "shelf"]
        AddFilmFeature().detach(SimpleNamespace())

    def test_a_profile_that_closes_stops_the_work(self, monkeypatch):
        running = AddFilmService(SimpleNamespace(providers=_Hub()), _scope())
        stopped = []
        window = SimpleNamespace(abandon=lambda: stopped.append(True))
        monkeypatch.setattr(AddFilmService, "_window", window)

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


class _Tool:
    """Has two stills, a wave and a subtitle, unless it ``fails``."""

    fails = False

    def _made(self, what):
        if self.fails:
            raise ProviderError("the file could not be read")
        return what

    def stills(self, _film, _count, on_still):
        on_still(0, b"0")
        on_still(1, b"1")
        return self._made(b"large")

    def waves(self, sounds, bars):
        return self._made([(bars,)] * len(sounds))

    def subtitle(self, _film, track):
        return self._made([(1.0, 2.0, f"Track {track}.")])


class TestWhatThereIsToSee:
    @pytest.fixture
    def queue(self, monkeypatch):
        """What was started and has not run yet."""
        waiting: list = []

        def background(op, *, on_success, on_failure, uses_collection):
            assert uses_collection is False

            def run():
                try:
                    found = op()
                except ProviderError as exc:
                    on_failure(exc)
                else:
                    on_success(found)

            waiting.append(run)

        monkeypatch.setattr(anki_compat, "run_in_background", background)
        monkeypatch.setattr(anki_compat, "run_on_main", lambda run: run())
        return waiting

    @pytest.fixture
    def start(self):
        """Start all three, telling ``told``."""
        told: list = []
        tool = _Tool()
        running = AddFilmService(
            SimpleNamespace(providers=_Hub()), _scope(), lambda _cancelled: tool
        )

        def go():
            return [
                running.stills(
                    None,
                    2,
                    on_still=lambda *still: told.append(still),
                    on_large=told.append,
                ),
                running.waves(["a.mp3"], 5, told.append),
                running.lines(
                    "x.mkv",
                    LineSource(TRACK, track=3),
                    lambda lines: told.append([line.text for line in lines]),
                ),
            ]

        return go, told, tool

    def test_each_is_told_when_it_is_there(self, queue, start):
        go, told, _tool = start
        go()
        for run in queue:
            run()

        assert told == [(0, b"0"), (1, b"1"), b"large", [(5,)], ["Track 3."]]

    def test_what_was_stopped_tells_nothing(self, queue, start):
        go, told, _tool = start
        for stop in go():
            stop.set()
        for run in queue:
            run()

        assert told == []

    def test_what_cannot_be_made_is_missed_by_nobody(self, queue, start):
        go, told, tool = start
        tool.fails = True
        go()
        for run in queue:
            run()

        assert told == [(0, b"0"), (1, b"1")]


class TestASettingChangedMeanwhile:
    def test_the_window_asks_the_service_there_is_now(self, menu):
        old = AddFilmService(SimpleNamespace(providers=_Hub()), _scope())
        assert old.current() is old

        new = AddFilmService(SimpleNamespace(providers=_Hub()), _scope())
        new.start()
        try:
            assert old.current() is new
        finally:
            new.stop()
