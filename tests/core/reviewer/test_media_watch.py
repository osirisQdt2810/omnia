"""The shared HTML5 media watcher: one per page, heard by every plugin that asked."""

from __future__ import annotations

from omnia.core.reviewer.media_watch import MEDIA_BUSY, MEDIA_IDLE, MediaWatch

#: A media element the watcher can wrap, timers a test runs by hand, and what was sent where.
_MEDIA = """
var timers = [];
setTimeout = function (cb) { timers.push(cb); return timers.length; };
clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function tick() {
  var due = timers.splice(0, timers.length);
  due.forEach(function (cb) { if (cb) { cb(); } });
}
function HTMLMediaElement() {}
HTMLMediaElement.prototype.play = function () {
  this.paused = false;
  fire(this, "play");
  return null;
};
function audio() {
  var el = make(document.body, "audio", {});
  el.paused = true;
  el.ended = false;
  el.play = function () { return HTMLMediaElement.prototype.play.apply(this, arguments); };
  return el;
}
function stop(el) { el.paused = true; fire(el, "pause"); }
function sent() {
  return calls.splice(0, calls.length).map(function (m) {
    var o = JSON.parse(m.slice("omnia:".length));
    return o.plugin + ":" + o.op;
  });
}
"""


class TestTheScript:
    def test_it_reports_to_the_plugin_it_was_built_for(self):
        js = MediaWatch.script("voice_answer")

        assert '"voice_answer"' in js
        assert "__PLUGIN__" not in js
        assert MEDIA_BUSY in js and MEDIA_IDLE in js


class TestOneWatcherManyPlugins:
    def test_every_plugin_that_asked_hears_busy_then_idle(self, run_in_page):
        (heard,) = run_in_page(
            _MEDIA,
            MediaWatch.script("auto_flip"),
            MediaWatch.script("voice_answer"),
            "var a = audio(); a.play(); var busy = sent();"
            "stop(a); tick(); out.push([busy, sent()]);",
        )

        assert heard == [
            ["auto_flip:media_busy", "voice_answer:media_busy"],
            ["auto_flip:media_idle", "voice_answer:media_idle"],
        ]

    def test_play_is_wrapped_once_however_many_plugins_listen(self, run_in_page):
        (heard,) = run_in_page(
            _MEDIA,
            MediaWatch.script("auto_flip"),
            MediaWatch.script("voice_answer"),
            MediaWatch.script("auto_flip"),
            "var a = audio(); a.play(); out.push(sent());",
        )

        assert heard == ["auto_flip:media_busy", "voice_answer:media_busy"]

    def test_a_new_side_re_reports_busy_to_the_plugin_that_re_syncs(self, run_in_page):
        (heard,) = run_in_page(
            _MEDIA,
            MediaWatch.script("auto_flip"),
            MediaWatch.script("voice_answer"),
            "var a = audio(); a.play(); sent();",
            MediaWatch.script("voice_answer"),
            "out.push(sent());",
        )

        assert heard == ["voice_answer:media_busy"]

    def test_a_re_sync_drops_the_previous_sides_pending_idle(self, run_in_page):
        # Auto Flip resets its busy flag on every new side; a late idle from the side before
        # would arm its countdown while the new side's own audio still plays.
        (heard,) = run_in_page(
            _MEDIA,
            MediaWatch.script("auto_flip"),
            "var a = audio(); a.play(); stop(a); sent();",
            MediaWatch.script("auto_flip"),
            "tick(); out.push(sent());",
        )

        assert heard == []


#: Which element each real play() reached, in order.
_PLAYED = """
var started = [];
var realPlay = HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play = function () {
  started.push(this.id);
  return realPlay.apply(this, arguments);
};
function named(id) { var el = audio(); el.id = id; return el; }
"""


class TestTheHold:
    """While Anki's player says something first, the template's own plays wait their turn."""

    def test_held_plays_wait_then_start_in_order_on_release(self, run_in_page):
        held, released, heard = run_in_page(
            _MEDIA,
            _PLAYED,
            MediaWatch.script("auto_flip"),
            MediaWatch.hold_script(3.5),
            "named('definition').play(); named('meaning').play();"
            "out.push(started.slice()); sent();",
            MediaWatch.release_script(),
            "out.push(started.slice());",
            "out.push(sent());",
        )

        assert held == []
        assert released == ["definition", "meaning"]
        # Busy only once something really plays: the watcher counts what is heard.
        assert heard == ["auto_flip:media_busy"]

    def test_its_own_timeout_lets_them_go(self, run_in_page):
        before, after = run_in_page(
            _MEDIA,
            _PLAYED,
            MediaWatch.hold_script(3.5),
            "named('definition').play(); out.push(started.slice());",
            "tick(); out.push(started.slice());",
        )

        assert (before, after) == ([], ["definition"])

    def test_without_a_hold_a_play_starts_at_once(self, run_in_page):
        (played,) = run_in_page(
            _MEDIA,
            _PLAYED,
            MediaWatch.script("voice_answer"),
            "named('definition').play(); out.push(started.slice());",
        )

        assert played == ["definition"]

    def test_a_release_with_nothing_held_does_nothing(self, run_in_page):
        (played,) = run_in_page(
            _MEDIA,
            _PLAYED,
            MediaWatch.release_script(),
            MediaWatch.script("voice_answer"),
            MediaWatch.release_script(),
            "out.push(started.slice());",
        )

        assert played == []

    def test_a_hold_alone_reports_to_no_plugin(self, run_in_page):
        (heard,) = run_in_page(
            _MEDIA,
            _PLAYED,
            MediaWatch.hold_script(1),
            "named('a').play();",
            MediaWatch.release_script(),
            "out.push(sent());",
        )

        assert heard == []

    def test_its_limit_is_in_milliseconds(self):
        assert MediaWatch.hold_script(3.25).endswith("hold(3250);")
