"""A sound without a sound, playing in the reviewer's page, so a Bluetooth headset never stops
between two cards (:class:`QuietSound`). Pure.

The page's web engine closes its output some ten seconds after its last sound, or as the next one
starts. With nothing else playing, macOS then suspends the headset's stream; a clip that starts
within a few hundredths of a second of that waits for the headset to come back: four seconds of
silence as the back shows, measured with a template's own ``<audio>``. While anything plays, the
output stays open and the clip starts at once.

A review left open does not hold the headset for ever: with no new side for :data:`AWAY_MS` the
sound rests, and the next side wakes it.

It is a Web Audio source at volume zero, not an ``<audio>`` element: the page's media watcher
follows those, and a card whose audio never ends would never move on. It opens no microphone, so
the headset stays in its music profile.
"""

from __future__ import annotations

#: How long after the last new side the sound rests, in milliseconds.
AWAY_MS = 120_000

_START = """
(function () {
  var W = window, C = W.AudioContext || W.webkitAudioContext;
  if (!C) { return; }
  try {
    var c = W.__omniaQuietSound;
    if (!c) {
      c = W.__omniaQuietSound = new C();
      var source = c.createConstantSource(), volume = c.createGain();
      volume.gain.value = 0;
      source.connect(volume);
      volume.connect(c.destination);
      source.start();
    }
    if (c.state === "suspended") { c.resume().catch(function () {}); }
    clearTimeout(W.__omniaQuietRest);
    W.__omniaQuietRest = setTimeout(function () { c.suspend().catch(function () {}); }, __AWAY_MS__);
  } catch (e) { /* no output to keep open */ }
})();
""".strip()

_STOP = """
(function () {
  var c = window.__omniaQuietSound;
  clearTimeout(window.__omniaQuietRest);
  window.__omniaQuietSound = null;
  if (c) { c.close().catch(function () {}); }
})();
""".strip()


class QuietSound:
    """The scripts that start and stop the page's silent sound."""

    @staticmethod
    def start() -> str:
        """Plays it, once per page: run on every side, it wakes one that rests and puts its next
        rest off."""
        return _START.replace("__AWAY_MS__", str(AWAY_MS))

    @staticmethod
    def stop() -> str:
        """Stops it, when it plays."""
        return _STOP
