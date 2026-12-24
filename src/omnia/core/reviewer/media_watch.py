"""The card's own HTML5 audio, watched once for every plugin that waits for it (pure).

A plugin that must not act while the card is still speaking (Auto Flip's countdown, Voice
Answer's hands-free listening) hears Anki's ``[sound:]`` tags through ``av_player``'s hooks, but
a template that plays audio with its own ``<audio>`` element is invisible there.
``web/media_watch.js`` watches those elements and reports ``media_busy`` / ``media_idle`` to
every plugin that asked, each in its own ``omnia:<plugin>:<op>`` namespace, so each plugin
registers the two handlers it needs and tears them down with the rest of its own.

One watcher per page whatever the number of plugins: it wraps ``HTMLMediaElement.play`` once,
and each plugin's per-side statement only adds the plugin and re-syncs it.

The same wrap can **hold** the template's plays (:meth:`MediaWatch.hold_script`): while
something Anki's player says goes first (Voice Answer's spoken verdict and its pause, put in
front of the side's sounds), a ``play()`` the template asks for, or an element that starts by
itself (``autoplay``), waits, in order, until :meth:`MediaWatch.release_script` (or the hold's
own timeout, so a card never stays silent); :meth:`MediaWatch.cancel_script` drops what is held
when a new side is about to show. A held play is reported busy, as one that plays: the card still
has it to play. Anki's own ``[sound:]`` tags never pass through it. Each
holder holds by its own name, and the plays wait until every holder has let go, so two holds
never cut each other short.
"""

from __future__ import annotations

import json
from pathlib import Path

#: The ops the watcher sends to each plugin.
MEDIA_BUSY = "media_busy"
MEDIA_IDLE = "media_idle"

_SCRIPT = (Path(__file__).resolve().parent / "web" / "media_watch.js").read_text(
    encoding="utf-8"
)


class MediaWatch:
    """Builds the watcher statement a plugin injects on the sides it waits on."""

    @staticmethod
    def script(plugin_id: str) -> str:
        """The watcher (installed once per page), told to report to ``plugin_id`` too."""
        return _SCRIPT.replace("__PLUGIN__", json.dumps(plugin_id)).strip()

    @staticmethod
    def hold_script(seconds: float, holder: str = "") -> str:
        """The watcher (installed once per page), holding the template's plays for at most
        ``seconds``, as ``holder``."""
        watcher = _SCRIPT.replace("__PLUGIN__", "null").strip()
        ms = max(0, round(seconds * 1000))
        named = f", {json.dumps(holder)}" if holder else ""
        return f"{watcher}\nwindow.__omniaMediaWatch.hold({ms}{named});"

    @staticmethod
    def release_script(holder: str = "") -> str:
        """``holder`` lets go; the held plays go, in order, once no holder is left."""
        named = json.dumps(holder) if holder else ""
        return f"if (window.__omniaMediaWatch) {{ window.__omniaMediaWatch.release({named}); }}"

    @staticmethod
    def cancel_script() -> str:
        """End the hold and drop the held plays unplayed (a new side about to be drawn, or the
        reviewer closing)."""
        return "if (window.__omniaMediaWatch) { window.__omniaMediaWatch.cancel(); }"
