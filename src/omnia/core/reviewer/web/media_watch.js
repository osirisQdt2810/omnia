/**
 * The HTML5 media watcher (core/reviewer/media_watch.py): one per card webview, shared by every
 * plugin that waits for a card's own audio (Auto Flip's countdown, Voice Answer's hands-free
 * listening).
 *
 * Card templates increasingly play audio through their own JS on an HTML5 <audio>/<video>
 * element (a hidden `<audio id="dynPlayer">` fed by a play button or an autoplay script, or a
 * detached `new Audio(...)`) instead of Anki `[sound:...]` AV tags. Anki's av_player never sees
 * those, so a plugin waiting for the card's audio would act mid-playback.
 *
 * This watcher tracks every playing media element and tells each plugin that asked, in that
 * plugin's own pycmd namespace (omnia:<plugin>:<op>):
 *   - "media_busy"  — some <audio>/<video> started playing;
 *   - "media_idle"  — everything stopped.
 *
 * Mechanics:
 *   - Installed ONCE per webview (window.__omniaMediaWatch guard); each plugin's per-side
 *     statement calls listen(plugin), which adds the plugin and re-syncs it alone (drops the
 *     previous card's players, re-reports the current state to that plugin).
 *   - TWO detection paths feeding one tracker, because neither alone covers everything:
 *       1. `HTMLMediaElement.prototype.play` is wrapped to track the element BEFORE playback —
 *          this catches DETACHED elements (`new Audio(...)`) whose events never reach document
 *          listeners.
 *       2. Capture-phase `document` listeners ("play" doesn't bubble, but capturing listeners
 *          still see it for any element in the tree) — this catches in-DOM playback that never
 *          goes through JS `play()` (e.g. the `autoplay` attribute).
 *     track() attaches per-element start/stop listeners exactly once, so both paths converge.
 *   - Idle is debounced (350ms): templates chain clips (word ends -> play definition), and the
 *     gap between `ended` and the next `play` must not flap busy->idle->busy.
 *   - A plugin's re-sync forces a re-report to it: the Python side resets its busy flag on
 *     every new side, so a still-playing element must re-assert busy and a clean side must not
 *     inherit a stale one.
 *   - The hold (MediaWatch.hold_script): while window.__omniaHoldMedia is set, a play() the
 *     template asks for is deferred, in order, until every holder has called release(who)
 *     (or its hold's own safety timeout), so something Anki's player says first (Voice
 *     Answer's spoken verdict and its pause) is not talked over by the card's own audio. An
 *     element that starts by itself (`autoplay`) is paused at once and queued the same way. A
 *     deferred play counts as busy: the card still has it to play, so whoever waits for the
 *     card's audio waits for it too, and never speaks as the hold ends. cancel() (a new side
 *     is about to be drawn, or the reviewer closes) drops what is held without playing it.
 */
(function (plugin) {
  "use strict";
  var W = window.__omniaMediaWatch;
  if (!W) {
    W = window.__omniaMediaWatch = {
      playing: [],
      plugins: [],
      idleTimer: null,
      busySent: false,
    };

    function send(name, op) {
      try {
        pycmd("omnia:" + JSON.stringify({plugin: name, op: op, data: {}}));
      } catch (e) {
        /* bridge not ready — nothing to hold yet */
      }
    }

    function report(op) {
      W.plugins.forEach(function (name) {
        send(name, op);
      });
    }

    function isMedia(el) {
      return !!el && (el.tagName === "AUDIO" || el.tagName === "VIDEO");
    }

    function prune() {
      // Anything paused/ended is done. Attachment is NOT checked: a detached-but-playing
      // element (new Audio(), or a card swap detaching a live player) is still audible and
      // its per-element listeners still fire, so it keeps holding until it really stops.
      W.playing = W.playing.filter(function (el) {
        return !el.paused && !el.ended;
      });
    }

    // Something plays, or is held and will.
    function sounding() {
      return W.playing.length > 0 || W.deferred.length > 0;
    }

    function defer(held) {
      W.deferred.push(held);
      update();
    }

    // A held play starts: busy until it ends, or at once when it cannot play.
    function begin(el, args) {
      track(el);
      var played = Promise.resolve(origPlay.apply(el, args));
      addPlaying(el);
      played.catch(update);
      return played;
    }

    function update() {
      prune();
      if (sounding()) {
        if (W.idleTimer) {
          clearTimeout(W.idleTimer);
          W.idleTimer = null;
        }
        if (!W.busySent) {
          W.busySent = true;
          report("media_busy");
        }
      } else if (W.busySent && !W.idleTimer) {
        W.idleTimer = setTimeout(function () {
          W.idleTimer = null;
          prune();
          if (!sounding() && W.busySent) {
            W.busySent = false;
            report("media_idle");
          }
        }, 350);
      }
    }

    function addPlaying(el) {
      if (W.playing.indexOf(el) === -1) {
        W.playing.push(el);
      }
      update();
    }

    function removePlaying(el) {
      var i = W.playing.indexOf(el);
      if (i !== -1) {
        W.playing.splice(i, 1);
      }
      update();
    }

    // Attach per-element listeners once: they fire even for detached elements.
    function track(el) {
      if (!isMedia(el) || el.__omniaMediaTracked) {
        return;
      }
      el.__omniaMediaTracked = true;
      ["play", "playing"].forEach(function (name) {
        el.addEventListener(name, function () {
          addPlaying(el);
        });
      });
      ["ended", "pause", "error", "emptied"].forEach(function (name) {
        el.addEventListener(name, function () {
          removePlaying(el);
        });
      });
    }

    // Path 1: wrap play() so detached elements (new Audio()) are tracked before they start.
    var origPlay = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      var el = this, args = arguments;
      if (window.__omniaHoldMedia) {
        // Held: this play waits for release(), and keeps its place after the earlier ones;
        // dropped by cancel(), it fails as a play the page interrupted does.
        return new Promise(function (resolve, reject) {
          defer({
            start: function () {
              begin(el, args).then(resolve, reject);
            },
            drop: function () {
              // As a browser's own interrupted play() fails: a DOMException named AbortError.
              var msg = "The play() request was interrupted";
              reject(
                typeof DOMException === "function"
                  ? new DOMException(msg, "AbortError")
                  : new Error(msg)
              );
            },
          });
        });
      }
      track(this);
      return origPlay.apply(this, arguments);
    };
    W.deferred = [];
    // Who holds the template's plays, by name ("" when unnamed), each for at most its own
    // `until` (the safety: a card never stays silent). The plays go once every holder has let
    // go, so two holders (a spoken verdict, a headset switching back) never cut each other
    // short; and one holder's hold that would end sooner than its running one leaves it as it is.
    W.holds = {};
    W.hold = function (ms, who) {
      who = who || "";
      window.__omniaHoldMedia = true;
      var until = Date.now() + ms;
      var held = W.holds[who];
      if (held && until <= held.until) {
        return;
      }
      if (held) {
        clearTimeout(held.timer);
      }
      W.holds[who] = {
        until: until,
        timer: setTimeout(function () {
          W.release(who);
        }, ms),
      };
    };
    // End every hold; what was held is handed over, in the order it was asked for.
    function unhold() {
      window.__omniaHoldMedia = false;
      Object.keys(W.holds).forEach(function (who) {
        clearTimeout(W.holds[who].timer);
      });
      W.holds = {};
      return W.deferred.splice(0, W.deferred.length);
    }
    // `who` lets go; once no holder is left, the held plays go, in the order they were asked.
    W.release = function (who) {
      who = who || "";
      if (W.holds[who]) {
        clearTimeout(W.holds[who].timer);
        delete W.holds[who];
      }
      if (Object.keys(W.holds).length) {
        return;
      }
      unhold().forEach(function (held) {
        held.start();
      });
    };
    // A new side is about to be drawn, or the reviewer is closing: what was held never starts.
    // Asked before the new side is drawn, so none of that side's own plays is among them.
    W.cancel = function () {
      unhold().forEach(function (held) {
        held.drop();
      });
      update();
    };

    // Path 2: capture-phase document listener for in-DOM playback that bypasses JS play()
    // (autoplay attribute). addPlaying immediately — the per-element listener attached this
    // tick may miss the very event that's mid-flight.
    // While held, such an element is paused at once and waits its turn like a held play().
    document.addEventListener(
      "play",
      function (e) {
        var el = e.target;
        if (!isMedia(el)) {
          return;
        }
        if (window.__omniaHoldMedia) {
          el.pause();
          defer({
            start: function () {
              begin(el, []);
            },
            drop: function () {},
          });
          return;
        }
        track(el);
        addPlaying(el);
      },
      true
    );

    W.listen = function (name) {
      if (W.plugins.indexOf(name) === -1) {
        W.plugins.push(name);
      }
      // New side: force a state re-report to this plugin — Python reset its busy flag, so a
      // still-playing element must re-assert busy (and a genuinely idle watcher must not
      // resend idle, nor send the previous side's pending idle late).
      if (W.idleTimer) {
        clearTimeout(W.idleTimer);
        W.idleTimer = null;
      }
      W.busySent = false;
      prune();
      if (sounding()) {
        W.busySent = true;
        send(name, "media_busy");
      }
    };
  }
  if (plugin) {
    W.listen(plugin);
  }
})(__PLUGIN__);
