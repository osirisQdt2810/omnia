"""The loopback service's HTTP surface: routes, guards and replies (:class:`LookupRequestHandler`).

A ``POST`` (``/generate``, ``/check``, ``/check/save``, ``/translate``) is refused whenever a web page started
it (:func:`is_page_origin`), and every body is drained and size-checked before anything is
decided. The module docstring of :mod:`~omnia.plugins.general.word_lookup.server` says why.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Optional
from urllib.parse import parse_qs, urlparse

from omnia.core.components.logs import get_logger
from omnia.plugins.general.word_lookup.server.errors import (
    CheckFailedError,
    PhraseCheckUnavailableError,
    RegenerationDisabledError,
    RegenerationUnavailableError,
    TranslateFailedError,
    TranslateUnavailableError,
)

if TYPE_CHECKING:
    from omnia.plugins.general.word_lookup.server.listener import LookupService

logger = get_logger("word_lookup")

_LOOKUP_PATH = "/lookup"

_MEDIA_PATH = "/media"

#: Which of its buttons a clipper shows (``?client=``). A read, open like ``/lookup``.
_FEATURES_PATH = "/features"

_GENERATE_PATH = "/generate"

#: Corrects a phrase. A POST because the phrase is a paragraph, not a query parameter, and
#: because it spends LLM credits — so it sits behind the same page-origin refusal as /generate.
_CHECK_PATH = "/check"

#: Saves a checked phrase as a note. Its own path rather than a flag on /check, because it does
#: a different thing with a different consequence: /check spends money and touches nothing,
#: this writes to the collection and spends nothing.
_SAVE_PATH = "/check/save"

#: Translates a selection: a paragraph, and LLM credits, like ``/check``.
_TRANSLATE_PATH = "/translate"

#: The most a clipper may ask to have corrected in one request.
#:
#: The HTTP contract, checked here so that too much text is a 400 — the request being wrong —
#: rather than a 502 dressed as a provider failure, which would send the user to check an API
#: key over a selection that was merely too big. ``phrase_check`` keeps its own, independent
#: guard for direct callers; this one is what a clipper is held to, and the two are allowed to
#: differ (the stricter always wins, and that is the whole interaction between them).
MAX_PHRASE_CHARS = 2000

#: The most a clipper may ask to have translated in one request, a 400 past it for the same
#: reason as :data:`MAX_PHRASE_CHARS`. Translate keeps its own guard for direct callers.
MAX_TRANSLATE_CHARS = 5000

# The one non-empty Origin the write path accepts. By SCHEME, never by extension id: the id
# differs between an unpacked dev load and a Web Store install.
# ponytail: Chrome only -- a Firefox/Safari port of the clipper would send moz-extension:// or
# safari-web-extension://, and each is a one-line addition here when that port exists.
_EXTENSION_ORIGIN_SCHEME = "chrome-extension://"

# A generate request is a small JSON object (a note id and a few field names). The cap is what
# an unauthenticated caller may make this process buffer, so it is checked BEFORE reading.
_MAX_BODY_BYTES = 64 * 1024

# Enough to let a browser or Qt identify the bytes; anything else is served as octet-stream,
# which QPixmap sniffs perfectly well.
_MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".bmp": "image/bmp",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
}


def is_page_origin(origin: Optional[str]) -> bool:
    """Whether ``origin`` says a WEB PAGE started this request, which may not write.

    Judged by value, not by presence: a browser extension's ``POST`` carries an ``Origin`` too
    (the Fetch spec appends one to every non-GET/HEAD request), so refusing the header outright
    would refuse the web clipper. See the module docstring for why a page cannot forge this.

    Args:
        origin: The request's ``Origin`` header, or ``None``/``""`` when it sent none — which is
            what a native client such as the desktop clipper's ``urllib`` does.

    Returns:
        True for a web origin (``https://a-page.example``, and ``http://127.0.0.1`` too: a page
        served from localhost is still a page). False for no origin and for an extension's.
    """
    if not origin:
        return False
    return not origin.strip().lower().startswith(_EXTENSION_ORIGIN_SCHEME)


class _BadRequestError(ValueError):
    """A request this service refuses to interpret; its message becomes the ``400`` body."""


def _json_object(raw: bytes) -> dict[str, Any]:
    """One request body as a JSON object.

    Raises:
        _BadRequestError: When it is not one. Shared by both POST endpoints rather than written
            twice — the same two mistakes (not JSON, JSON but not an object) deserve the same two
            sentences wherever they are made.
    """
    try:
        body = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise _BadRequestError("body must be JSON") from exc
    if not isinstance(body, dict):
        raise _BadRequestError("body must be a JSON object")
    return body


class LookupRequestHandler(BaseHTTPRequestHandler):
    """Answers one HTTP request on the loopback socket, for the service it is bound to.

    The server builds one per connection; :meth:`bound_to` makes the subclass that carries its
    :class:`~omnia.plugins.general.word_lookup.server.listener.LookupService`. Nothing may
    escape a handler: socketserver prints an unhandled exception to stderr, and Anki turns stderr
    into its error dialog.
    """

    #: The service this handler class answers for (set by :meth:`bound_to`).
    service: ClassVar[LookupService]

    @classmethod
    def bound_to(cls, service: LookupService) -> type[LookupRequestHandler]:
        """A handler class bound to ``service``, for the HTTP server to instantiate."""
        return type("BoundLookupRequestHandler", (cls,), {"service": service})

    # A socket that opens and then says nothing would otherwise park a thread for ever
    # inside readline(); the server is threaded, so a handful of those is a slow leak
    # any local process can start. Five seconds is far longer than a loopback client
    # needs to finish a request line, and it bounds nothing a real one does — the
    # generation itself happens after the request is fully read.
    timeout = 5

    # Quiet: BaseHTTPRequestHandler logs every request to stderr, and writing to Anki's
    # stderr pops its error dialog.
    def log_message(self, *_args: Any) -> None:
        return

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path.rstrip("/")
        if route == _MEDIA_PATH:
            self._serve_media(parse_qs(parsed.query))
            return
        if route == _FEATURES_PATH:
            self._serve_features(parse_qs(parsed.query))
            return
        if route != _LOOKUP_PATH:
            self._respond(404, {"error": "unknown endpoint"})
            return
        params = parse_qs(parsed.query)
        word = (params.get("word") or [""])[0].strip()
        if not word:
            self._respond(400, {"error": "missing 'word'"})
            return
        # An older clipper sends no client; that resolves to the fallback profile, so
        # it keeps being served exactly what it was served before profiles existed.
        client = (params.get("client") or [""])[0].strip()
        try:
            payload = self.service.lookup_on_main(word, client)
        except TimeoutError as exc:
            self._respond(503, {"error": str(exc)})
        except Exception:
            logger.exception("word_lookup: lookup failed for %r", word)
            self._respond(500, {"error": "lookup failed"})
        else:
            self._respond(200, payload)

    def do_POST(self) -> None:
        # Nothing may escape, for the same reason do_GET catches broadly: socketserver
        # prints an unhandled handler exception to stderr, and Anki turns stderr into
        # its error dialog -- mid-review, from a request the user never saw.
        try:
            self._serve_generate()
        except Exception:
            # One handler serves every POST route, so this says neither word: a
            # clipper surfacing "generate failed" over a correction is telling the user
            # about a feature they did not use.
            logger.exception("word_lookup: a POST failed")
            self._respond(500, {"error": "the request failed"})

    def _serve_generate(self) -> None:
        """Answer a POST: regenerate a note's fields, check a phrase, or translate a selection.

        One handler for all because everything up to the last step is identical — the
        same body limit, the same drain-before-deciding, the same refusal for anything a
        web page started. Splitting it would mean two copies of the guards, and a guard
        that exists twice is one that will eventually differ.
        """
        route = urlparse(self.path).path.rstrip("/")
        if route not in (_GENERATE_PATH, _CHECK_PATH, _SAVE_PATH, _TRANSLATE_PATH):
            self._respond(404, {"error": "unknown endpoint"})
            return
        try:
            # Read (and so drain) the body BEFORE deciding anything, so a refused
            # client still gets its answer instead of a connection reset while it was
            # mid-write -- and so a rejected request's leftover bytes can never be
            # parsed as the next request should this handler ever speak HTTP/1.1
            # (BaseHTTPRequestHandler defaults to 1.0, which closes after every reply).
            # It is only PARSED once the guards below pass: an unauthenticated caller
            # learns nothing about how its JSON was read.
            raw = self._body_bytes()
        except _BadRequestError as exc:
            self._respond(400, {"error": str(exc)})
            return
        if is_page_origin(self.headers.get("Origin")):
            # A page's fetch, not a clipper's. See the module docstring: no-cors still
            # performs the side effect, and this side effect costs money.
            # Named for EVERY route rather than reworded for the newest one: /generate
            # rewrites notes as well as spending credits, and a message that mentioned
            # only the money would be a quiet downgrade of what it says about writes.
            self._respond(
                403,
                {
                    "error": "requests from a web page are refused; "
                    "this endpoint spends your provider credits and "
                    "may change your notes"
                },
            )
            return
        if route == _CHECK_PATH:
            self._serve_check(raw)
            return
        if route == _SAVE_PATH:
            self._serve_save(raw)
            return
        if route == _TRANSLATE_PATH:
            self._serve_translate(raw)
            return
        try:
            payload = self._parse_generate(raw)
        except _BadRequestError as exc:
            self._respond(400, {"error": str(exc)})
            return
        client, note_id, fields = payload
        try:
            result = self.service.regenerate(client, note_id, fields)
        except RegenerationDisabledError as exc:
            self._respond(409, {"error": str(exc)})
        except (RegenerationUnavailableError, TimeoutError) as exc:
            self._respond(503, {"error": str(exc)})
        except Exception:
            logger.exception("word_lookup: generating note %s failed", note_id)
            self._respond(500, {"error": "generate failed"})
        else:
            self._respond(200, result)

    def _serve_save(self, raw: bytes) -> None:
        """Answer ``POST /check/save``: keep a correction as a note."""
        try:
            body = _json_object(raw)
        except _BadRequestError as exc:
            self._respond(400, {"error": str(exc)})
            return
        text = str(body.get("text") or "").strip()
        if not text:
            self._respond(400, {"error": "there is nothing to save"})
            return
        try:
            # Which clipper saves decides where the note goes; an older one names none and
            # saves where Phrase Check says, as before.
            result = self.service.save_phrase(
                text, str(body.get("mode") or ""), str(body.get("client") or "").strip()
            )
        except PhraseCheckUnavailableError as exc:
            self._respond(503, {"error": str(exc)})
        except CheckFailedError as exc:
            self._respond(502, {"error": str(exc)})
        except TimeoutError:
            # The main thread never got round to the write. Anki is busy, not broken,
            # and nothing was saved — so this is "try again", not "it failed".
            self._respond(
                503, {"error": "Anki was busy — nothing was saved. Try again."}
            )
        except Exception:
            logger.exception("word_lookup: saving a phrase failed")
            self._respond(500, {"error": "the save failed"})
        else:
            self._respond(200, result)

    def _serve_check(self, raw: bytes) -> None:
        """Answer ``POST /check``: correct a phrase through phrase_check."""
        try:
            body = _json_object(raw)
        except _BadRequestError as exc:
            self._respond(400, {"error": str(exc)})
            return
        text = str(body.get("text") or "").strip()
        if not text:
            self._respond(400, {"error": "there is nothing to check"})
            return
        if len(text) > MAX_PHRASE_CHARS:
            self._respond(
                400,
                {
                    "error": (
                        f"That is too long to check at once — {len(text):,} "
                        f"characters, and the limit is {MAX_PHRASE_CHARS:,}. "
                        f"Select a sentence or two."
                    )
                },
            )
            return
        try:
            result = self.service.check_phrase(
                text,
                str(body.get("mode") or ""),
                bool(body.get("refresh")),
            )
        except PhraseCheckUnavailableError as exc:
            # Phrase Check is off, or this build has none. A 503 the clipper renders as
            # "switch it on", the same shape /generate uses for smart_notes.
            self._respond(503, {"error": str(exc)})
        except CheckFailedError as exc:
            # The model could not be reached, or answered something unreadable. Its own
            # sentence, because it names the thing only the user can fix.
            self._respond(502, {"error": str(exc)})
        except Exception:
            logger.exception("word_lookup: checking a phrase failed")
            self._respond(500, {"error": "the check failed"})
        else:
            self._respond(200, result)

    def _serve_translate(self, raw: bytes) -> None:
        """Answer ``POST /translate``: a selection in another language, through Translate."""
        try:
            body = _json_object(raw)
        except _BadRequestError as exc:
            self._respond(400, {"error": str(exc)})
            return
        text = str(body.get("text") or "").strip()
        if not text:
            self._respond(400, {"error": "there is nothing to translate"})
            return
        if len(text) > MAX_TRANSLATE_CHARS:
            self._respond(
                400,
                {
                    "error": (
                        f"That is too long to translate at once — {len(text):,} "
                        f"characters, and the limit is {MAX_TRANSLATE_CHARS:,}. "
                        f"Select a shorter part."
                    )
                },
            )
            return
        try:
            result = self.service.translate(
                text, str(body.get("target") or "").strip(), bool(body.get("refresh"))
            )
        except TranslateUnavailableError as exc:
            self._respond(503, {"error": str(exc)})
        except TranslateFailedError as exc:
            self._respond(502, {"error": str(exc)})
        except Exception:
            logger.exception("word_lookup: translating a selection failed")
            self._respond(500, {"error": "the translation failed"})
        else:
            self._respond(200, result)

    def _body_bytes(self) -> bytes:
        """Return the request body, refusing one too big to buffer.

        Raises:
            _BadRequestError: The length is unusable or over :data:`_MAX_BODY_BYTES`.
        """
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError as exc:
            raise _BadRequestError("invalid Content-Length") from exc
        if length < 0:
            raise _BadRequestError("invalid Content-Length")
        if length > _MAX_BODY_BYTES:
            # Refused unread, so what is left on the socket is not a request: this
            # connection cannot be reused.
            self.close_connection = True
            raise _BadRequestError("request body too large")
        return self.rfile.read(length) if length else b""

    @staticmethod
    def _parse_generate(raw: bytes) -> tuple[str, int, Optional[list[str]]]:
        """Validate the request body into ``(client, note_id, fields)``.

        Raises:
            _BadRequestError: Anything about the body this service will not act on.
        """
        body = _json_object(raw)
        note_id = body.get("note_id")
        # ``bool`` is an ``int`` in Python, and ``True`` is not a note id.
        if isinstance(note_id, bool) or not isinstance(note_id, (int, str)):
            raise _BadRequestError("missing 'note_id'")
        try:
            parsed_id = int(note_id)
        except ValueError as exc:
            raise _BadRequestError("missing 'note_id'") from exc
        fields = body.get("fields")
        if fields is not None and (
            not isinstance(fields, list)
            or not all(isinstance(name, str) for name in fields)
        ):
            raise _BadRequestError("'fields' must be a list of field names or null")
        client = body.get("client")
        return (
            str(client or "").strip(),
            parsed_id,
            list(fields) if fields is not None else None,
        )

    def _serve_features(self, params: dict[str, list[str]]) -> None:
        """Answer ``GET /features?client=…``: which buttons that clipper shows.

        An unknown or missing client is answered with every button on, which is what a clipper
        shows when it cannot ask at all (an older Omnia has no such route).
        """
        client = (params.get("client") or [""])[0].strip()
        try:
            payload = self.service.features(client)
        except Exception:
            # Same rule as /lookup: nothing may reach stderr, which Anki turns into a dialog.
            logger.exception("word_lookup: features failed for %r", client)
            self._respond(500, {"error": "features failed"})
            return
        self._respond(200, payload)

    def _serve_media(self, params: dict[str, list[str]]) -> None:
        """Answer ``GET /media?file=…`` with the raw bytes, or a JSON error."""
        filename = (params.get("file") or [""])[0].strip()
        if not filename:
            self._respond(400, {"error": "missing 'file'"})
            return
        # No main-thread hop: this is file IO plus one cached attribute read
        # (MediaManager.dir() returns a value set in __init__, with no backend call),
        # not a collection query. Marshalling it would queue behind whatever the user
        # is doing in Anki for no reason.
        #
        # Nothing may escape this method. Anki turns anything on stderr into its error
        # dialog, and socketserver prints an unhandled handler exception there -- so a
        # single bad request would pop a dialog mid-review, from any page that can do
        # <img src="http://127.0.0.1:.../media?file=...">. The /lookup branch above has
        # always caught broadly for this reason; this one now matches it.
        try:
            data = self.service.media_bytes(filename)
        except Exception:
            logger.exception("word_lookup: media failed for %r", filename)
            self._respond(500, {"error": "media failed"})
            return
        if data is None:
            self._respond(404, {"error": "no such media file"})
            return
        self._respond_bytes(
            data,
            _MEDIA_TYPES.get(Path(filename).suffix.lower(), "application/octet-stream"),
        )

    def _respond_bytes(self, body: bytes, content_type: str) -> None:
        try:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError as exc:
            logger.debug("word_lookup: client disconnected mid-media (%s)", exc)

    def _respond(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError as exc:
            # The client hung up before we finished writing — an ordinary event for a
            # floating clipper the user closes or that times out mid-lookup. Left to
            # propagate it reaches socketserver's handle_error, which prints the
            # traceback to stderr, and Anki turns anything on stderr into its ERROR
            # DIALOG: a normal disconnect would interrupt the user's review. Same
            # reason ``log_message`` above is silenced; this is the write path.
            logger.debug("word_lookup: client disconnected mid-response (%s)", exc)
