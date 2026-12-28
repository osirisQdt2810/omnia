"""The small cinema's page: what it asks, and what it asks Python for."""

from __future__ import annotations

import json

import pytest

from tests.gui.shell.kit.maker.shown import BROWSER

from omnia.gui.samples.sample.movie_listening.quiz.completing import (  # isort: skip
    completing_look,
)
from omnia.gui.samples.sample.movie_listening.quiz.form import (  # isort: skip
    CompletingForm,
)
from omnia.gui.shell.kit.assets import with_i18n, with_sender  # isort: skip
from omnia.gui.shell.kit.maker.document import maker_script  # isort: skip
from tests.plugins.samples.sample.movie_listening.quiz.completing.test_job import (  # isort: skip
    scene,
)


@pytest.fixture
def page(run_in_page):
    script = with_i18n(with_sender(maker_script(completing_look().js)))
    return lambda state, *steps: run_in_page(
        BROWSER,
        script,
        f"const state = {json.dumps(state)}; omniaMaker.show(state);",
        *steps,
    )


def _ask(form: CompletingForm) -> dict:
    return {"step": "ask", **form.payload()}


class TestAsking:
    def test_a_tick_start_and_close(self, page):
        assert page(
            _ask(CompletingForm([scene(1)])),
            "const ipa = $('.ticket input'); ipa.checked = false; fire(ipa, 'change');"
            "$('.mk-go').click(); $('.mk-other').click(); out.push(sent());",
        ) == [[["tick", {"name": "ipa", "on": False}], ["start", {}], ["close", {}]]]

    def test_a_tick_keeps_its_place_when_the_state_comes_back(self, page):
        form = CompletingForm([scene(1)])
        form.tick("ipa", False)
        form.tick("questions", False)
        assert page(
            _ask(CompletingForm([scene(1)])),
            "const ipa = $('.ticket input');"
            f"omniaMaker.show({json.dumps(_ask(form))});"
            "out.push($('.ticket input') === ipa, ipa.checked, $('.mk-go').disabled);",
        ) == [True, False, True]

    def test_nothing_to_do_can_only_be_closed(self, page):
        assert page(
            _ask(CompletingForm([])), "out.push(!!$('.mk-go'), words('.mk-other'));"
        ) == [False, ["Close"]]

    def test_no_model_is_said(self, page):
        assert page(
            _ask(CompletingForm([scene(1)], "Add a key first.")),
            "out.push(words('.mk-say'), $$('.ticket input')[1].disabled);",
        ) == [["Add a key first."], True]


class TestHowItWent:
    def test_the_outcome_then_the_rest(self, page):
        assert page(
            {"step": "done", "said": ["Scenes completed: 2.", "3 got none."]},
            "out.push(words('h1'), words('.mk-say'));",
        ) == [["Scenes completed: 2."], ["3 got none."]]
