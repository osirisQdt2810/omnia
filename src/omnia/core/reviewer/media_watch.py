"""The card's own HTML5 audio, watched once for every plugin that waits for it (pure).

A plugin that must not act while the card is still speaking (Auto Flip's countdown, Voice
Answer's hands-free listening) hears Anki's ``[sound:]`` tags through ``av_player``'s hooks, but
a template that plays audio with its own ``<audio>`` element is invisible there.
``web/media_watch.js`` watches those elements and reports ``media_busy`` / ``media_idle`` to
every plugin that asked, each in its own ``omnia:<plugin>:<op>`` namespace, so each plugin
registers the two handlers it needs and tears them down with the rest of its own.

One watcher per page whatever the number of plugins: it wraps ``HTMLMediaElement.play`` once,
and each plugin's per-side statement only adds the plugin and re-syncs it.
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
