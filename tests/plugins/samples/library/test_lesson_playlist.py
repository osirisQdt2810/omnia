"""What every lesson plays with: clips and silences one after another (``playing/playlist.js``).

The block runs in node on the shared fake page with a lesson that only writes down what it is
told. What each skill plays is in its own test file. Skips without node.
"""

from __future__ import annotations

from scripts.dev.sample_blocks import SampleBlocks
from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)

#: A page with a player and a list on it; ``told`` is what the lesson and the skill hear.
_PAGE = """
var qa = make(document.body, "div", {id: "qa"});
var root = make(qa, "div", {id: "lc"});
make(root, "div", {"class": "lc-problems"}).className = "lc-problems";
make(qa, "audio", {id: "dynPlayer"});
document.getElementById("dynPlayer").duration = 4;
"""
_LIST = """
var told = [], ended = 0;
var lesson = {
  introducing: function (on) { told.push(on ? "intro" : "own"); },
  sounding: function () { told.push("sounds"); },
  progress: function (share, who) { bar = [Math.round(share * 100), who]; },
};
var bar = null;
var list = window.LessonPlaylist.of({root: root, lesson: function () { return lesson; }, told: false,
  started: function (item) { told.push("start " + item.name); },
  said: function (item, line, how) { if (line) told.push(line.who + " " + how); },
  counting: function (n) { told.push(n); }, stopped: function () { told.push("stop"); }});
function clip(name, more) {
  return Object.assign({name: name, who: "Ann", clip: {file: name, url: name, start: null, end: null}}, more);
}
function wait(n) { return {name: "wait", wait: n, who: "Ann", intro: true}; }
function run(items, how) { list.play(items, function () { ended += 1; }, how || ""); }
"""


def _run(steps: str) -> list:
    blocks = SampleBlocks().blocks()
    scripts = (
        IeltsSample("ielts-listening").block("ielts-audio"),
        *(blocks[name] for name in ("lesson-text", "lesson-core", "lesson-playlist")),
    )
    return run_page(LESSON_PAGE, _PAGE, *scripts, _LIST, steps)


class TestOneAfterAnother:
    def test_clips_then_a_silence_counted_down_then_the_rest(self):
        early, seconds, late, ended = _run(
            """run([clip("a", {intro: true}), clip("b", {intro: true}), wait(2), clip("c")]);
            hear(); out.push(clips()); pass(1000); out.push(told.filter(function (t) { return t > 0; }));
            pass(1000); hear(); out.push(clips()); out.push(ended);"""
        )

        assert early == ["a", "b"] and seconds == [2, 1]
        assert late == ["a", "b", "c"] and ended == 1

    def test_another_list_takes_the_place_of_this_one(self):
        played, ended = _run(
            """run([clip("a", {intro: true}), wait(3), clip("b")]); hear(); pass(1000);
            run([clip("c")]); hear(); pass(9000); hear(); out.push(clips()); out.push(ended);"""
        )

        assert played == ["a", "c"] and ended == 1

    def test_nothing_to_play_is_over_at_once(self):
        (ended,) = _run("run([]); out.push([ended, clips()]);")

        assert ended == [1, []]


class TestWhatIsReadOutFirst:
    def test_it_is_told_apart_and_skipped_as_one(self):
        before, played, after = _run(
            """run([clip("a", {intro: true}), clip("b", {intro: true}), wait(3), clip("c")]);
            out.push(list.told()); list.player(function () { return []; }).skip(); hear();
            out.push(clips()); out.push(list.told());"""
        )

        assert before is False and played[-1] == "c" and "b" not in played
        assert after is True

    def test_a_list_of_nothing_else_was_heard_once_it_is_over(self):
        (told,) = _run(
            """run([clip("a", {intro: true}), wait(1)]); hear(); pass(1000); out.push(list.told());"""
        )

        assert told is True


class TestAPause:
    def test_in_a_silence_the_seconds_wait_too(self):
        still, after = _run(
            """run([clip("a", {intro: true}), wait(3), clip("b")]); hear(); pass(1000);
            var player = list.player(function () { return []; }); player.pause(); pass(9000);
            out.push(clips()); player.resume(); pass(2000); hear(); out.push(clips());"""
        )

        assert still == ["a"] and after == ["a", "b"]


class TestWhereTheSoundIs:
    def test_the_line_being_said_and_the_bar(self):
        said, bar = _run(
            """var p = document.getElementById("dynPlayer");
            var two = clip("a", {}); two.clip.lines = [{at: 0, line: {who: "Ann"}}, {at: 2, line: {who: "Bob"}}];
            run([two, clip("b")], "on"); if (p.onended && clips().length === 0) p.onended();
            told = []; p.currentTime = 2.5; fire(p, "timeupdate"); out.push(told); out.push(bar);"""
        )

        assert said == ["Bob on"]
        assert bar == [31, "Bob"], "2.5 of 4 seconds, in the first of two clips"

    def test_a_clip_that_cannot_be_played_is_named_once_and_the_rest_is_heard(self):
        problems, played = _run(
            """var p = document.getElementById("dynPlayer"), again = function () {
              run([clip("a"), clip("b")]); if (p.onended && clips().slice(-1)[0] !== "a") p.onended();
              p.onerror(); p.onerror(); hear(); };
            again(); again(); out.push(all(".lc-problems p")); out.push(clips().slice(-1)[0]);"""
        )

        assert problems == ["This audio cannot be played: a"] and played == "b"
