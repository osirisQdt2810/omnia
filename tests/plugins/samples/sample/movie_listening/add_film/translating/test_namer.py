from __future__ import annotations

import json

from omnia.plugins.samples.sample.movie_listening.add_film.scenes import Scene
from omnia.plugins.samples.sample.movie_listening.add_film.translating import SceneNamer
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line


class _Model:
    def __init__(self, skip=()):
        self.skip, self.prompts = set(skip), []

    def generate_text(self, prompt, *, system):
        self.prompts.append(prompt)
        asked = json.loads(prompt[prompt.rindex("{") :])
        names = {
            k: {"title": f"Scene of {v}", "about": f"They say {v}."}
            for k, v in asked.items()
            if k not in self.skip
        }
        return "```json\n" + json.dumps(names) + "\n```"


def _scenes(count):
    return [Scene(n, n + 1, (line(n, n + 1, f"line{n}"),)) for n in range(count)]


class TestNaming:
    def test_every_scene_gets_its_own_by_number(self):
        model, done = _Model(), []

        out = SceneNamer(model, "A film").name(_scenes(15), lambda *at: done.append(at))

        assert [s.title for s in out] == [f"Scene of line{n}" for n in range(15)]
        assert out[14].about == "They say line14."
        assert len(model.prompts) == 2 and done == [(12, 15), (15, 15)]
        assert "Film: A film" in model.prompts[0]

    def test_a_scene_skipped_keeps_its_number_only(self):
        out = SceneNamer(_Model(skip={"2"})).name(_scenes(3))

        assert [bool(s.title) for s in out] == [True, False, True]


class TestReading:
    def test_what_does_not_read_is_left_out(self):
        assert SceneNamer.read("no json") == {}
        assert SceneNamer.read("{broken") == {}
        assert SceneNamer.read('{"1": "a title", "2": {"title": 5}}') == {"2": ("", "")}

    def test_a_bar_would_part_the_field_and_a_long_text_would_fill_the_card(self):
        reply = json.dumps({"1": {"title": "A | B", "about": "x" * 400}})

        assert SceneNamer.read(reply) == {"1": ("A / B", "")}
