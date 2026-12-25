from __future__ import annotations

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.movie_listening.add_film.checking import (
    Finding,
    SceneReport,
)

BAD, ODD, LOOK = Text("bad", "tệ"), Text("odd", "lạ"), Text("look", "xem")


class TestReport:
    def test_what_fails_comes_first(self):
        report = SceneReport((Finding(ODD), Finding(BAD, fails=True), Finding(LOOK, 2)))

        assert report.failed and report.reasons == [BAD, ODD]

    def test_a_lines_findings_are_one_text_in_both_languages(self):
        said = SceneReport((Finding(ODD, 1), Finding(LOOK, 1))).by_line()[1]

        assert said == "odd; look" and said.vi == "lạ; xem"

    def test_a_line_heard_after_all_is_cleared(self):
        report = SceneReport((Finding(ODD, 1), Finding(LOOK, 2), Finding(BAD)))

        assert report.without_lines({1}).findings == (Finding(LOOK, 2), Finding(BAD))
