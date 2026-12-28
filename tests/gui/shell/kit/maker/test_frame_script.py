"""The frame's script: steps drawn and brought up to date, the foot, Enter, the work, a clip."""

from __future__ import annotations

import pytest

from tests.gui.shell.kit.maker.shown import BROWSER

from omnia.gui.shell.kit.assets import with_i18n, with_sender  # isort: skip
from omnia.gui.shell.kit.maker.document import maker_script  # isort: skip

_VIEWS = """
const log = [];
class Plain {
  constructor(maker) { this.maker = maker; }
  mount(body) { log.push("mount " + this.maker.state.step); body.appendChild(omniaEl("h1", {"data-first": true})); }
  update(state) {
    log.push("update " + (state.n || 0));
    this.maker.setFoot({said: ["said " + (state.n || 0)], buttons: [
      {name: "go", text: "Go", main: true, off: !!state.off, press: () => this.maker.send("go", {n: state.n})}]});
  }
  heard(topic, what) { log.push(topic + " " + what); }
  leave() { log.push("leave"); }
}
const omniaMaker = new OmniaMaker("test", {
  a: (maker) => new Plain(maker),
  b: (maker) => new Plain(maker),
  work: (maker) => new OmniaWork(maker, {element: null}),
});
"""
_WORK = (
    "{step: 'work', meanwhile: 'Go on', stopping: '%s', work: {said: 'Cutting', share: 0.5, "
    "moving: %s, steps: [{name: 'Lines', state: 'done'}, {name: 'Clips', state: 'now'}]}}"
)


@pytest.fixture
def page(run_in_page):
    script = with_i18n(with_sender(maker_script(_VIEWS)))
    return lambda *steps: run_in_page(BROWSER, script, *steps)


class TestSteps:
    def test_a_new_step_is_drawn_once_and_then_brought_up_to_date(self, page):
        assert page(
            "omniaMaker.show({step: 'a', n: 1}); omniaMaker.show({step: 'a', n: 2});"
            "omniaMaker.tell('still', 7); omniaMaker.show({step: 'b', n: 3}); out.push(log);"
        ) == [
            [
                "mount a",
                "update 1",
                "update 2",
                "still 7",
                "leave",
                "mount b",
                "update 3",
            ]
        ]

    def test_the_keyboard_starts_at_the_steps_heading(self, page):
        assert page(
            "omniaMaker.show({step: 'a'}); out.push(document.activeElement.tagName);"
        ) == ["H1"]


class TestTheFoot:
    def test_its_words_follow_the_state_and_an_unchanged_button_stays(self, page):
        assert page(
            "omniaMaker.show({step: 'a', n: 1}); const first = $('.mk-go');"
            "omniaMaker.show({step: 'a', n: 1}); out.push($('.mk-go') === first);"
            "omniaMaker.show({step: 'a', n: 2}); out.push(words('.mk-foot-said'));"
        ) == [True, ["said 2"]]

    def test_enter_goes_on_unless_something_takes_it(self, page):
        assert page(
            "omniaMaker.show({step: 'a', n: 4}); const box = make(document.body, 'input');"
            "fire($('h1'), 'keydown', {key: 'Enter'}); fire(box, 'keydown', {key: 'Enter'});"
            "fire(box, 'keydown', {key: 'Enter', ctrlKey: true}); out.push(sent());"
            "omniaMaker.show({step: 'a', n: 5, off: true});"
            "fire($('h1'), 'keydown', {key: 'Enter'}); out.push(sent());"
        ) == [[["go", {"n": 4}], ["go", {"n": 4}]], []]


class TestWords:
    def test_what_is_put_in_is_never_markup(self, page):
        assert page(
            "omniaPut(document.body, omniaEl('p', {}, omniaBold('In {deck}.', {deck: '<b>A</b>'})));"
            "out.push($('p').textContent, words('b'));"
        ) == ["In <b>A</b>.", ["<b>A</b>"]]


class TestTheWork:
    def test_the_bar_the_steps_and_stop(self, page):
        assert page(
            f"omniaMaker.show({_WORK % ('', 'false')});"
            "const bar = $('.mk-bar'); out.push(words('h1'), bar.getAttribute('aria-valuenow'),"
            " $$('li').map((step) => [step.className, step.getAttribute('aria-current')]));"
            "$('.mk-other').click(); out.push(sent());"
        ) == [
            ["Cutting"],
            "50",
            [["mk-done", None], ["mk-now", "step"]],
            [["stop", {}]],
        ]

    def test_what_cannot_be_measured_has_no_value_and_stop_is_asked_once(self, page):
        assert page(
            f"omniaMaker.show({_WORK % ('Stopping', 'true')});"
            "out.push($('.mk-bar').hasAttribute('aria-valuenow'), $('.mk-other').disabled,"
            " words('.mk-foot-said'));"
        ) == [False, True, ["Stopping"]]


_FILES = """
const media = [];
function fetch(src) { return {then(a) { const blob = a({blob: () => src}); return {then(b) { b(blob); }}; }}; }
const URL = {createObjectURL: (blob) => "blob:" + blob.length, revokeObjectURL: (url) => media.push("free " + url)};
Node.prototype.play = function () { media.push("play " + this.src); return null; };
Node.prototype.pause = function () { media.push("pause"); };
"""


class TestAClip:
    def test_it_plays_from_a_line_and_is_let_go_of(self, page):
        assert page(
            _FILES,
            "const clip = new OmniaClip(() => media.push('broken'));"
            "const video = clip.take('data:video/webm;base64,AA', {controls: true});"
            "clip.from(3.5); out.push(video.tagName, video.currentTime); clip.drop();"
            "fire(video, 'error'); out.push(media);",
        ) == ["VIDEO", 3.5, ["play blob:25", "play blob:25", "pause", "free blob:25"]]

    def test_one_that_cannot_be_played_says_so(self, page):
        assert page(
            _FILES,
            "const clip = new OmniaClip(() => media.push('broken'));"
            "const sound = clip.take('data:audio/mpeg;base64,AA', {}); media.length = 0;"
            "fire(sound, 'error'); out.push(sound.tagName, media);",
        ) == ["AUDIO", ["broken"]]
