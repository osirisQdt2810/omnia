from __future__ import annotations

import json

from omnia.plugins.samples.sample.movie_listening.add_film.translating import (
    LineTranslator,
)
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line


class _Model:
    def __init__(self, skip=()):
        self.skip, self.prompts = set(skip), []

    def generate_text(self, prompt, *, system):
        self.prompts.append(prompt)
        asked = json.loads(prompt[prompt.rindex("{") :])
        reply = {k: f"vi {v}" for k, v in asked.items() if k not in self.skip}
        return "Here:\n```json\n" + json.dumps(reply, ensure_ascii=False) + "\n```"


class TestTranslate:
    def test_every_line_gets_its_own_by_number(self):
        lines = [line(n, n + 1, f"line {n}") for n in range(90)]
        model, done = _Model(), []

        out = LineTranslator(model, "A film").translate(
            lines, lambda *at: done.append(at)
        )

        assert [one.vi for one in out] == [f"vi line {n}" for n in range(90)]
        assert len(model.prompts) == 3 and done[-1] == (90, 90)
        assert "Film: A film" in model.prompts[0]
        assert "line 39" in model.prompts[1].split("Translate")[0]

    def test_a_line_skipped_twice_stays_without_and_moves_no_other(self):
        lines = [line(n, n + 1, f"line {n}") for n in range(3)]
        model = _Model(skip={"2"})

        out = LineTranslator(model).translate(lines)

        assert [one.vi for one in out] == ["vi line 0", "", "vi line 2"]
        assert len(model.prompts) == 2

    def test_a_line_the_film_translated_already_is_not_asked_for(self):
        model = _Model()

        out = LineTranslator(model).translate([line(0, 1, "a", vi="có sẵn")])

        assert out[0].vi == "có sẵn" and model.prompts == []


class TestRead:
    def test_what_does_not_read_is_nothing(self):
        assert LineTranslator.read("sorry", [0]) == {}
        assert LineTranslator.read('{"1": }', [0]) == {}
        assert LineTranslator.read('{"9": "x", "1": 3}', [0]) == {}
