"""The shelf's page: the posters, and what a press asks Python for."""

from __future__ import annotations

import json

import pytest

from tests.gui.shell.kit.maker.shown import BROWSER

from omnia.gui.samples.sample.movie_listening.add_film.shelf.window import (  # isort: skip
    shelf_look,
)
from omnia.gui.shell.kit.assets import with_i18n, with_sender  # isort: skip
from omnia.gui.shell.kit.maker.document import maker_script  # isort: skip

_FILM = {
    "name": "A Film",
    "deck": "Films::A",
    "size": "24 scenes · 25 min",
    "share": 0.25,
    "studied": "6 of 24 studied",
}


@pytest.fixture
def page(run_in_page):
    script = with_i18n(with_sender(maker_script(shelf_look().js)))

    def show(*steps, films=(_FILM,), waiting=()):
        state = {"step": "shelf", "say": "", "films": films, "waiting": waiting}
        return run_in_page(
            BROWSER,
            script,
            f"const state = {json.dumps(state)}; omniaMaker.show(state);",
            *steps,
        )

    return show


class TestThePage:
    def test_a_poster_leads_to_its_film(self, page):
        assert page(
            "out.push(words('.poster-letter'), words('b')); $('.poster-open').click();"
            "out.push(sent());"
        ) == [["A"], ["A Film"], [["open", {"name": "A Film"}]]]

    def test_its_picture_takes_the_letters_place_and_stays(self, page):
        assert page(
            "omniaMaker.tell('cover', {name: 'A Film', src: 'data:x'});"
            "omniaMaker.show(state);"
            "out.push($$('.poster-letter').length, $('img').getAttribute('src'));"
            "omniaMaker.tell('cover', {name: 'A Film', wave: [1, 50]});"
            "out.push($$('.poster-wave i').length);"
        ) == [0, "data:x", 2]

    def test_one_not_added_goes_on_or_is_thrown_away(self, page):
        assert page(
            "$('.poster-waits').querySelector('.poster-open').click();"
            "$('.mk-link').click(); out.push(sent());",
            waiting=[{"name": "B", "said": "2 scenes, not added yet"}],
        ) == [[["go_on", {"name": "B"}], ["drop", {"name": "B"}]]]

    def test_an_empty_shelf_offers_to_add_one(self, page):
        assert page(
            "$('.mk-go').click(); out.push(words('h1'), sent());", films=()
        ) == [["No film yet"], [["add", {}]]]
