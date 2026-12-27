"""One stretch of a sound played, for any card (``docs/samples/shared/playing/stretch.js``)."""

from __future__ import annotations

from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import LESSON_PAGE, run_page

_SOURCE = (REPO_ROOT / "docs/samples/shared/playing/stretch.js").read_text("utf-8")
_MEDIA = """
var refused = null, media = {currentTime: 0, paused: true, ended: false,
  play: function () { this.paused = false; return refused && {catch: function (f) { f(refused); }}; },
  pause: function () { this.paused = true; }};
function to(t) { media.currentTime = t; clip.beat(); }
var done = 0, blocked = 0;
var clip = SampleStretch(media, {tail: 0.1, blocked: function () { blocked++; }});
function stretch() { clip.stretch(2, 4, function () { done++; }); }
"""


def _run(*chunks: str) -> list:
    return run_page(LESSON_PAGE, _SOURCE, _MEDIA, *chunks)


class TestAStretch:
    def test_it_plays_from_its_start_to_a_little_past_its_end(self):
        assert (
            _run(
                """stretch(); out.push(media.currentTime, clip.ending()); to(4); out.push(done, media.paused);
               to(4.1); out.push(done, media.paused, clip.ending());"""
            )
            == [2, True, 0, False, 1, True, False]
        )

    def test_it_ends_where_the_sound_does(self):
        assert _run("stretch(); media.ended = true; to(3.9); out.push(done);") == [1]

    def test_played_from_somewhere_else_it_is_forgotten(self):
        assert _run(
            "stretch(); clip.play(7); to(9); out.push(done, media.paused);"
        ) == [
            0,
            False,
        ]

    def test_with_nothing_to_hear_it_is_over_at_once(self):
        assert _run(
            """clip = SampleStretch(null, {}); stretch(); pass(0); out.push(done, clip.on(), clip.now());"""
        ) == [1, False, 0]


class TestRepeating:
    def test_so_many_times_then_done(self):
        assert (
            _run(
                """clip.repeat(2); stretch(); to(4.1); out.push(done); pass(450);
               out.push(media.currentTime, media.paused); to(4.1); pass(450); out.push(done, clip.repeats());"""
            )
            == [0, 2, False, 1, 0]
        )

    def test_until_it_is_told_to_stop(self):
        assert (
            _run(
                """clip.repeat(-1); stretch(); for (var n = 0; n < 5; n++) { to(4.1); pass(450); }
               out.push(done); clip.repeat(0); to(4.1); out.push(done);"""
            )
            == [0, 1]
        )

    def test_held_it_starts_over_without_a_rest(self):
        assert (
            _run(
                """clip.hold({start: 2, end: 4}); clip.play(2); to(4.2); out.push(media.currentTime, media.paused);
               clip.hold(null); to(4.2); out.push(media.currentTime);"""
            )
            == [2, False, 4.2]
        )


class TestSpeed:
    def test_it_is_kept_and_given_to_the_sound_as_it_plays(self):
        assert (
            _run(
                """clip.rate(0.75); media.playbackRate = 1; clip.start(); out.push(media.playbackRate, clip.rate());
               to(10); clip.back(3); out.push(media.currentTime); clip.back(20); out.push(media.currentTime);"""
            )
            == [0.75, 0.75, 7, 0]
        )


class TestAnAppThatWaitsForATap:
    def test_the_card_is_told(self):
        assert (
            _run(
                """refused = {name: "AbortError"}; clip.play(1); refused = {name: "NotAllowedError"}; clip.play(1);
               out.push(blocked);"""
            )
            == [1]
        )
