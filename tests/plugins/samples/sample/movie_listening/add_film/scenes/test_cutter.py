from __future__ import annotations

import itertools
from dataclasses import replace

import pytest

from omnia.plugins.samples.sample.movie_listening.add_film.scenes import SceneCutter
from tests.plugins.samples.sample.movie_listening.add_film.fakes import line


def _talk(start, count, each=4.0):
    """``count`` lines, two seconds of speech every ``each`` seconds."""
    return [
        line(start + n * each, start + n * each + 2, "some words said here")
        for n in range(count)
    ]


class TestCut:
    def test_a_long_quiet_ends_a_scene_and_is_in_none(self):
        scenes = SceneCutter().cut([*_talk(10, 6), *_talk(120, 6)], 200)

        assert len(scenes) == 2
        assert scenes[0].end < 40 and scenes[1].start > 118

    def test_no_scene_is_over_the_longest(self):
        scenes = SceneCutter().cut(_talk(0, 100, each=2.5), 300)

        assert len(scenes) > 2
        assert all(scene.length <= 92 for scene in scenes)
        assert sum(len(scene.lines) for scene in scenes) == 100

    def test_a_short_exchange_joins_its_nearer_neighbour(self):
        lines = [*_talk(0, 8), *_talk(40, 1), *_talk(70, 8)]

        scenes = SceneCutter().cut(lines, 200)

        assert [len(scene.lines) for scene in scenes] == [9, 8]

    def test_far_from_everyone_it_stands_alone_and_says_little(self):
        scenes = SceneCutter().cut([line(100, 101, "Go now")], 200)

        assert len(scenes) == 1 and scenes[0].too_little

    def test_the_margins_never_hold_a_neighbours_words(self):
        lines = _talk(0, 30, each=3.6)

        scenes = SceneCutter().cut(lines, 200)

        for before, after in itertools.pairwise(scenes):
            assert before.end <= after.lines[0].start
            assert after.start >= before.lines[-1].end

    def test_the_clip_stays_in_the_film(self):
        (only,) = SceneCutter().cut([line(0.2, 9.9, "from end to end here")], 10)

        assert only.start == 0 and only.end == 10

    def test_no_lines_no_scenes(self):
        assert SceneCutter().cut([], 100) == []


class TestAPodcast:
    @staticmethod
    def _speech(count, *, ends=5):
        """People who talk on: three seconds a line, a breath between, a sentence every ``ends``."""
        return [
            line(
                n * 3.4,
                n * 3.4 + 3,
                "so many words said" + ("." if ends and n % ends == 4 else ","),
            )
            for n in range(count)
        ]

    def test_a_part_ends_with_a_sentence_at_the_first_breath_once_it_is_long_enough(
        self,
    ):
        parts = SceneCutter.of_talk().cut(self._speech(60), 300)

        assert all(part.lines[-1].text.endswith(".") for part in parts)
        assert all(35 <= part.length <= 78 for part in parts[:-1])

    def test_a_film_waits_for_a_real_pause(self):
        assert len(SceneCutter().cut(self._speech(26), 300)) == 1

    def test_a_sentence_with_no_end_is_still_cut(self):
        parts = SceneCutter.of_talk().cut(self._speech(60, ends=0), 300)

        assert len(parts) > 2 and all(part.length <= 78 for part in parts)

    @pytest.mark.parametrize("end", ['."', "?”", "!)", "…"])
    def test_a_sentence_may_end_in_a_quote_or_an_ellipsis(self, end):
        lines = [
            replace(one, text=one.text.replace(".", end)) for one in self._speech(60)
        ]

        parts = SceneCutter.of_talk().cut(lines, 300)

        assert all(part.lines[-1].text.endswith(end) for part in parts)
