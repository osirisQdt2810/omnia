"""Auto Flip's HTML5 media watcher: the shared one (``core/reviewer/media_watch.py``).

Card templates that play audio through their own JS on an HTML5 ``<audio>``/``<video>``
element (instead of Anki ``[sound:...]`` AV tags) are invisible to ``av_player`` — so the
wait-for-audio arming would fire mid-playback. The watcher JS reports ``media_busy`` /
``media_idle`` over the ``pycmd`` bridge (routed by the web injector as
``omnia:auto_flip:<op>``); the plugin holds / re-arms its countdown off those events. The
watcher is a core seam because Voice Answer's hands-free listening waits on the same signal.
"""

from __future__ import annotations

from omnia.core.reviewer.media_watch import MediaWatch


def build_media_watch_js() -> str:
    """Return the media-watcher JS to inject on both reviewer sides (idempotent script)."""
    return MediaWatch.script("auto_flip")
