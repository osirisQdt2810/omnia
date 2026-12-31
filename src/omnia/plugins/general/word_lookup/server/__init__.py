"""The loopback lookup service: how the desktop clipper asks Anki about a word.

Why a service at all
--------------------
The companion desktop clipper is a *separate process* floating over whatever app the user is
reading. It can reach Anki through AnkiConnect, but AnkiConnect only returns raw notes — the
part worth owning centrally (which note types are searchable, which of a 35-field note type to
show, how hits are ranked) lives here in :mod:`~omnia.plugins.general.word_lookup.search`. So omnia
exposes ONE read-only endpoint and the clipper stays a thin renderer.

Three hard constraints shape this module:

* **Loopback only.** The socket binds ``127.0.0.1``; it is never reachable off the machine.
* **Anki's collection is main-thread-only.** The HTTP handler runs on a worker thread, so it
  must NOT touch ``mw.col`` directly (doing so corrupts state / crashes Qt). Every request
  marshals its collection read onto the Qt main thread via
  :func:`~omnia.core.system.anki_compat.run_on_main` and waits for the answer with a timeout, so a
  wedged main thread degrades to an error response instead of hanging the clipper.
* **One endpoint WRITES.** ``POST /generate`` re-generates note fields through smart_notes:
  it overwrites the user's note content and spends their LLM/TTS credits. The reads
  (``/lookup``, ``/media``, ``/features``) stay open; the write path is guarded twice, and both guards matter.

Guarding the write path
-----------------------
There used to be two guards. The token is gone — removed at the owner's instruction after it
produced a steady stream of 401s and nothing else: it had to be copied by hand from a config
dialog into each clipper's options, it silently invalidated every clipper when rotated, and the
clippers reported a mistyped one as "Omnia rejected the access token" with no way to tell that
from a service that was simply not running.

What that costs, stated plainly: any process on this machine can now ask for a field to be
regenerated, which rewrites a note and spends LLM credits — and, since ``/check/save``, can also
CREATE: a note, and on first use the note type and deck to hold it. That is a wider blast radius
than regeneration, and it is a considered outcome rather than a drift: what a local process can
do here is bounded by what the clippers legitimately need, and the guard the token was actually
carrying is the next one, which still stands. What it does not cost is the thing the token was
mostly protecting against, because the remaining guard covers it:

**No request a web page started.** A ``POST`` whose ``Origin`` is a web origin
   (``http://…``/``https://…``) is refused outright. This service
   sends no CORS headers, so a page cannot READ an answer — but ``fetch(url, {mode:
   "no-cors"})`` still performs the SIDE EFFECT, and here the side effect rewrites note fields
   and spends money.

   The rule judges the VALUE, not the presence, because a browser extension's request carries
   an ``Origin`` too:

   * the Fetch spec appends ``Origin`` to every request whose method is not GET/HEAD, so a
     ``POST`` from the web clipper's service worker always has one;
   * ``host_permissions`` waives Chrome's check on the RESPONSE; it does not strip the header
     from the request (which is why the same worker needs the extension's origin in
     AnkiConnect's ``webCorsOriginList``, while the desktop clipper's ``urllib`` — sending no
     ``Origin`` at all — needs no such setting);
   * ``Origin`` is a forbidden header name: page JS can neither set nor remove it, and the
     browser fills in the page's own origin, so a page cannot disguise itself as an extension.

So: absent (a native client) or ``chrome-extension://…`` (an extension) is allowed; anything else
is a page and is refused — including ``http://127.0.0.1``, since a page served from localhost is
still a page. The allowance is by SCHEME, not by extension id: the id differs between an unpacked
dev load and a Web Store install, and pinning a value we do not control would break the clipper
for no gain.

The socket is loopback-only, so "any process on this machine" is the whole of the exposure, and
no web page can reach it however it is coaxed.

- ``listener``: :class:`LookupService`, the socket and the main-thread hop.
- ``handler``: :class:`LookupRequestHandler`, the routes, guards and replies.
- ``payloads``: :class:`LookupPayloads`, the JSON a clipper is answered with.
- ``errors``: why a request could not be served, one error per HTTP answer.
- ``port_control``: :class:`PortControl`, the port as the Lookup dialog changes it, live.
"""

from omnia.plugins.general.word_lookup.server.errors import (
    CheckFailedError,
    PhraseCheckUnavailableError,
    RegenerationDisabledError,
    RegenerationUnavailableError,
    TranslateFailedError,
    TranslateUnavailableError,
)
from omnia.plugins.general.word_lookup.server.handler import (
    MAX_PHRASE_CHARS,
    MAX_TRANSLATE_CHARS,
    LookupRequestHandler,
    is_page_origin,
)
from omnia.plugins.general.word_lookup.server.listener import LookupService
from omnia.plugins.general.word_lookup.server.payloads import LookupPayloads
from omnia.plugins.general.word_lookup.server.port_control import (
    CAPABILITY as PORT_CAPABILITY,
)
from omnia.plugins.general.word_lookup.server.port_control import (
    PortControl,
)

__all__ = [
    "MAX_PHRASE_CHARS",
    "MAX_TRANSLATE_CHARS",
    "PORT_CAPABILITY",
    "CheckFailedError",
    "LookupPayloads",
    "LookupRequestHandler",
    "LookupService",
    "PhraseCheckUnavailableError",
    "PortControl",
    "RegenerationDisabledError",
    "RegenerationUnavailableError",
    "TranslateFailedError",
    "TranslateUnavailableError",
    "is_page_origin",
]
