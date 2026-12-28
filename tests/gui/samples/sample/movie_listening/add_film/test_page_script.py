"""The window's page: what each step shows, and what it asks Python for."""

from __future__ import annotations

import json

import pytest

from tests.gui.samples.sample.movie_listening.add_film.stand_ins import (
    Service,
    draft,
    film,
    made,
)
from tests.gui.shell.kit.maker.shown import BROWSER

from omnia.core.language.i18n import Text, set_language  # isort: skip
from omnia.gui.samples.sample.movie_listening.add_film.form import (  # isort: skip
    FilmForm,
)
from omnia.gui.samples.sample.movie_listening.add_film.sheet import (  # isort: skip
    SceneSheet,
)
from omnia.gui.samples.sample.movie_listening.add_film.window import (  # isort: skip
    add_film_look,
)
from omnia.gui.shell.kit.assets import with_i18n, with_sender  # isort: skip
from omnia.gui.shell.kit.maker.document import maker_script  # isort: skip
from omnia.plugins.samples.sample.movie_listening.add_film.checking.report import (  # isort: skip
    Finding,
)

_FILES = """
const fetched = [];
function fetch(src) { fetched.push(src); return {then() { return {then() {}}; }}; }
const URL = {createObjectURL() { return "blob:1"; }, revokeObjectURL() {}};
"""
_OPEN = {
    "step": "open",
    "asked": "",
    "reading": False,
    "codec": "",
    "codec_said": "",
    "say": "",
    "kinds": "mp4",
}


@pytest.fixture
def page(run_in_page):
    def run(state: dict, *steps: str) -> list:
        script = with_i18n(with_sender(maker_script(add_film_look().js)))
        show = f"const state = {json.dumps(state)}; omniaMaker.show(state);"
        return run_in_page(BROWSER, _FILES, script, show, *steps)

    return run


def _choose(form: FilmForm | None = None) -> dict:
    form = form or FilmForm(Service(), film(), "A Film")
    return {"step": "choose", "say": "", **form.payload()}


@pytest.fixture
def review(tmp_path) -> dict:
    against = Finding(Text("no sound under this line", "không có âm thanh"), line=1)
    failed = Finding(Text("there is no sound", "không có âm thanh"), fails=True)
    sheet = SceneSheet(
        draft(
            tmp_path,
            made(1, tmp_path, title="At the gate"),
            made(2, tmp_path, against, title="<i>The harbour</i>"),
            made(3, tmp_path, failed, title="Dark"),
        )
    )
    return {"step": "review", "say": "", **sheet.payload()}


class TestOpening:
    def test_a_film_is_chosen_from_the_screen(self, page):
        assert page(_OPEN, "$('.mk-go').click(); out.push(words('h1'), sent());") == [
            ["Drop a film or a podcast here"],
            [["pick_film", {}]],
        ]

    def test_the_screen_lights_up_under_a_film(self, page):
        assert page(
            _OPEN,
            "const lit = () => $('.screen').classList.contains('over');"
            "omniaMaker.tell('over', true); out.push(lit());"
            "omniaMaker.tell('over', false); out.push(lit());",
        ) == [True, False]

    def test_the_codec_is_offered_with_its_button(self, page):
        state = {
            **_OPEN,
            "codec": "needed",
            "codec_said": "Needs it.",
            "asked": "a.mkv",
        }
        assert page(
            state,
            "out.push(words('h1'), words('.codec p')); $('.mk-go').click(); out.push(sent());",
        ) == [["a.mkv"], ["Needs it."], [["install", {}]]]

    def test_while_a_film_is_read_nothing_else_is_chosen(self, page):
        assert page(
            {**_OPEN, "asked": "a.mkv", "reading": True},
            "out.push(words('h1'), $('.mk-link').disabled, !!$('.mk-bar'));",
        ) == [["Reading a.mkv…"], True, True]

    def test_in_vietnamese(self, page):
        set_language("vi")
        try:
            assert page(_OPEN, "out.push(words('h1'), words('.mk-go'));") == [
                ["Thả phim hoặc podcast vào đây"],
                ["Chọn file"],
            ]
        finally:
            set_language("en")


class TestChoosing:
    def test_a_choice_a_file_and_the_settings(self, page):
        assert page(
            _choose(),
            "const clear = $('[data-at=\"picture-clear\"]'); fire(clear, 'change');"
            "$('[data-at=\"vietnamese-pick\"]').click(); $('.rows-models').click();"
            "out.push($('.choice.on').textContent, sent());",
        ) == [
            "A model listensears-1",
            [
                ["choose", {"row": "picture", "key": "clear"}],
                ["pick_lines", {"row": "vietnamese"}],
                ["settings", {}],
            ],
        ]

    def test_a_name_being_typed_is_not_written_over(self, page):
        assert page(
            _choose(),
            "const name = $('.name'); name.focus(); name.value = 'A Fil'; fire(name, 'input');"
            "omniaMaker.show(state); out.push(name.value, sent());"
            "document.activeElement = null; omniaMaker.show(state); out.push(name.value);",
        ) == ["A Fil", [["name", {"name": "A Fil"}]], "A Film"]

    def test_the_focus_stays_on_a_choice_that_is_drawn_again(self, page):
        after = FilmForm(Service(), film(), "A Film")
        after.choose("picture", "clear")
        assert page(
            _choose(),
            "$('[data-at=\"picture-clear\"]').focus(); const before = document.activeElement;"
            f"omniaMaker.show({json.dumps(_choose(after))});"
            "const now = document.activeElement;"
            "out.push(now !== before, now.getAttribute('data-at'), now.checked);",
        ) == [True, "picture-clear", True]

    def test_what_stands_in_the_way_is_said_in_its_row_with_what_helps(self, page):
        service = Service()
        service.speech = None
        state = _choose(FilmForm(service, film(), "A Film"))
        assert page(
            state,
            "const said = $('.row .mk-say'); out.push(said.getAttribute('role'),"
            " $('.mk-go').disabled); $('[data-at=\"english-help\"]').click(); out.push(sent());",
        ) == ["alert", True, [["settings", {}]]]

    def test_the_foot_says_how_many_and_where(self, page):
        assert page(
            _choose(),
            "out.push(words('.mk-foot-said b')); $('.mk-go').click();"
            "$('.mk-other').click(); out.push(sent());",
        ) == [["Movie Listening::A Film"], [["make", {}], ["another", {}]]]


class TestThePart:
    _STRIP = "const strip = $('.strip'); strip._width = 1200; strip._left = 100;"

    def test_a_handle_follows_the_pointer_and_stays_before_the_other(self, page):
        assert page(
            _choose(),
            self._STRIP,
            "const to = $('.strip-to'), from = $('.strip-from');"
            "fire(to, 'pointermove', {clientX: 200}); out.push(sent());"
            "fire(to, 'pointerdown', {pointerId: 1}); fire(to, 'pointermove', {clientX: 400});"
            "fire(to, 'pointerup'); out.push(sent(), to.style.left);"
            "fire(from, 'pointerdown', {pointerId: 1}); fire(from, 'pointermove', {clientX: 900});"
            "out.push(sent());",
        ) == [
            [],
            [["part", {"end": "to", "at": 300}]],
            "25%",
            [["part", {"end": "from", "at": 299}]],
        ]

    def test_the_keyboard_moves_it(self, page):
        assert page(
            _choose(),
            "const from = $('.strip-from'); fire(from, 'keydown', {key: 'ArrowRight'});"
            "fire(from, 'keydown', {key: 'ArrowRight', shiftKey: true});"
            "fire(from, 'keydown', {key: 'Home'}); fire(from, 'keydown', {key: 'a'});"
            "out.push(sent().map((said) => said[1].at), from.getAttribute('role'));",
        ) == [[10, 70, 0], "slider"]

    def test_a_time_is_typed_and_a_wrong_one_shows(self, page):
        form = FilmForm(Service(), film(), "A Film")
        form.part.type("from", "soon")
        assert page(
            _choose(form),
            "const [from, to] = $$('.part-time'); out.push(from.value,"
            " from.getAttribute('aria-invalid'), words('.part-problem').length);"
            "to.value = '17:30'; fire(to, 'change'); out.push(sent());",
        ) == ["soon", "true", 1, [["part", {"end": "to", "typed": "17:30"}]]]

    def test_five_minutes_to_try_then_all_of_it(self, page):
        form = FilmForm(Service(), film(), "A Film")
        form.part.try_first()
        assert page(
            _choose(),
            "const other = $('.part-row .mk-link'); other.click(); out.push(other.textContent);"
            f"omniaMaker.show({json.dumps(_choose(form))}); other.click();"
            "out.push(other.textContent, sent());",
        ) == [
            "Try 5 minutes first",
            "Take all of it",
            [["part", {"what": "try"}], ["part", {"what": "all"}]],
        ]


class TestWhatThereIsToSee:
    def test_stills_come_one_by_one_and_another_film_begins_without(self, page):
        assert page(
            _choose(),
            "omniaMaker.tell('still', {number: 2, src: 'data:2'}); omniaMaker.tell('large', 'data:L');"
            "const seen = () => $$('img').map((image) => image.getAttribute('src'));"
            "out.push(seen()); omniaMaker.tell('film', null); out.push(seen());",
        ) == [["data:L", "data:2"], []]

    def test_they_are_still_there_when_the_learner_comes_back(self, page):
        assert page(
            _choose(),
            "omniaMaker.tell('large', 'data:L');"
            f"omniaMaker.show({json.dumps(_OPEN)}); omniaMaker.show(state);"
            "out.push($('.hero img').getAttribute('src'));",
        ) == ["data:L"]


class TestTheSheet:
    def test_each_scene_with_its_tick_and_what_to_look_at(self, page, review):
        assert page(
            review,
            "out.push(words('.cell-open b'), words('.tick'), words('.cell-why'),"
            " $$('.tick').map((tick) => tick.getAttribute('aria-checked')));",
        ) == [
            ["At the gate", "<i>The harbour</i>", "Dark"],
            ["✓", "!", ""],
            ["1 line to look at", "there is no sound"],
            ["true", "true", "false"],
        ]

    def test_a_tick_asks_and_the_answer_is_drawn(self, page, review):
        assert page(
            review,
            "$$('.tick')[2].click(); out.push(sent());"
            "omniaMaker.tell('ticks', {kept: [], add: 'Add 0 scenes'});"
            "out.push($$('.cell-out').length, $('.mk-go').textContent, $('.mk-go').disabled);",
        ) == [[["tick", {"number": 3, "on": True}]], 3, "Add 0 scenes", True]

    def test_only_those_to_look_at(self, page, review):
        assert page(
            review,
            "$('.filter').children[1].click();"
            "out.push($$('.cell').map((cell) => !!cell.hidden),"
            " $('.filter').children[1].getAttribute('aria-pressed'));",
        ) == [[True, False, False], "true"]

    def test_the_stills_come_after_it(self, page, review):
        assert page(
            review,
            "omniaMaker.tell('scenes', {stills: {1: 'data:1'}});"
            "out.push($$('.cell-picture img').length, $$('.cell-picture .wave').length);",
        ) == [1, 2]

    def test_while_they_are_added_nothing_can_be_pressed(self, page, review):
        assert page(
            review,
            "$('.mk-go').click(); omniaMaker.tell('adding', {on: true, say: ''});"
            "out.push(sent(), $('.mk-go').disabled, $('.mk-other').disabled);"
            "omniaMaker.tell('adding', {on: false, say: 'Disk full'});"
            "out.push($('.mk-go').disabled, words('#mk-foot .mk-say'));",
        ) == [[["add", {}]], True, True, False, ["Disk full"]]


class TestOneScene:
    _OPEN = "$$('.cell-open')[1].click();"

    def test_it_asks_for_its_clip_and_marks_the_line(self, page, review):
        assert page(
            review,
            self._OPEN,
            "out.push(sent(), $('.sheet-page').hidden, words('.line-look .line-why'));"
            "omniaMaker.tell('clip', {number: 1, src: 'data:video/webm;base64,AA'});"
            "out.push(fetched.length);"
            "omniaMaker.tell('clip', {number: 2, src: 'data:video/webm;base64,AA'});"
            "out.push(fetched.length, !!$('.scene-screen video'));",
        ) == [
            [["clip", {"number": 2}]],
            True,
            ["no sound under this line"],
            0,
            1,
            True,
        ]

    def test_a_line_plays_from_where_it_begins(self, page, review):
        assert page(
            review,
            self._OPEN,
            "omniaMaker.tell('clip', {number: 2, src: 'data:video/webm;base64,AA'});"
            "$$('.lines button')[1].click(); out.push($('.scene-screen video').currentTime);",
        ) == [4]

    def test_what_cannot_be_played_here_is_offered_to_the_computers_player(
        self, page, review
    ):
        assert page(
            review,
            self._OPEN,
            "sent(); omniaMaker.tell('clip', {number: 2, src: ''});"
            "$('.scene-screen .mk-link').click(); out.push(sent());",
        ) == [[["play_outside", {"number": 2}]]]

    def test_its_tick_is_the_sheets(self, page, review):
        assert page(
            review,
            self._OPEN,
            "sent(); const keep = $('.keep input'); out.push(keep.checked);"
            "fire(keep, 'change'); out.push(sent());"
            "omniaMaker.tell('ticks', {kept: [1], add: 'Add 1'}); out.push(keep.checked);",
        ) == [True, [["tick", {"number": 2, "on": False}]], False]

    def test_the_way_back_from_it_is_the_sheet_and_nothing_is_thrown_away(
        self, page, review
    ):
        assert page(
            review,
            self._OPEN,
            "sent(); $('.mk-other[data-act=\"sheet\"]').click();"
            "out.push(sent(), $('.sheet-page').hidden, words('.mk-foot-said').length);",
        ) == [[], False, 1]

    def test_the_next_the_one_before_and_back_to_the_sheet(self, page, review):
        assert page(
            review,
            "$$('.cell-open')[0].click(); out.push($$('.step')[0].disabled);"
            "$$('.step')[1].click(); out.push(words('.scene h1'));"
            "const pressed = {key: 'Escape', target: null, stopped: 0,"
            " preventDefault() { this.stopped += 1; }, stopPropagation() { this.stopped += 1; }};"
            "windowListeners.filter((one) => one.type === 'keydown')[0].fn(pressed);"
            "out.push(pressed.stopped, $('.sheet-page').hidden, $('.scene').hidden);"
            "out.push(document.activeElement === $$('.cell-open')[1]);",
        ) == [True, ["<i>The harbour</i>"], 2, False, True, True]
