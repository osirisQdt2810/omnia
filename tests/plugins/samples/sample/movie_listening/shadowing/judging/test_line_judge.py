from __future__ import annotations

from omnia.plugins.samples.sample.movie_listening.shadowing.judging import LineJudge


class TestJudge:
    def test_words_keep_the_lines_own_writing(self):
        verdict = LineJudge().judge("Look, Celia: we go!", "look celia we go")

        assert [word.text for word in verdict.words] == ["Look,", "Celia:", "we", "go!"]
        assert verdict.percent == 100

    def test_a_word_heard_as_another_says_which(self):
        verdict = LineJudge().judge("follow our passions", "follow our passion")

        assert [word.ok for word in verdict.words] == [True, True, False]
        assert verdict.words[2].heard == "passion" and verdict.percent == 67

    def test_a_word_not_said_and_a_dash(self):
        verdict = LineJudge().judge("no - never again", "no again")

        assert [word.ok for word in verdict.words] == [True, True, False, True]
        assert verdict.words[2].heard == ""

    def test_numbers_match_however_they_are_written(self):
        assert LineJudge().judge("two minutes", "2 minutes").percent == 100

    def test_nothing_to_judge(self):
        assert LineJudge().judge("", "x").percent == 0
