"""The loopback lookup service (:class:`LookupService`): the socket, and the main-thread hop.

See :mod:`~omnia.plugins.general.word_lookup.server` for what may reach it and why.
"""

from __future__ import annotations

import inspect
import os
import threading
from collections.abc import Callable
from http.server import ThreadingHTTPServer
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Optional, TypeVar

from omnia.core.components.logs import get_logger
from omnia.plugins.general.word_lookup.server.errors import (
    CheckFailedError,
    PhraseCheckUnavailableError,
    RegenerationUnavailableError,
    TranslateFailedError,
    TranslateUnavailableError,
)
from omnia.plugins.general.word_lookup.server.handler import (
    LookupRequestHandler,
)

logger = get_logger("word_lookup")

_T = TypeVar("_T")

# A request that cannot get the Qt main thread within this long is reported as an error rather
# than left hanging (the clipper shows "Anki is busy" instead of a spinner that never resolves).
_MAIN_THREAD_TIMEOUT_SECONDS = 5.0

#: The buttons a clipper asks about (``GET /features``): its wire format.
_FEATURE_KEYS = ("lookup", "add_note", "regenerate", "fix_phrase", "translate")


def _accepts_abandon(work: Callable[..., Any]) -> bool:
    """Whether ``work`` wants the "stopped waiting" event passed to it.

    By signature rather than by a flag at the call site, so a caller that gains a reason to care
    gains it by adding the parameter — nothing has to be threaded through the two hops in
    between, and every existing zero-argument reader keeps working untouched.

    A callable whose signature cannot be read (a builtin, a C extension) is treated as not
    wanting it: calling it with an argument it does not take would turn a working read into a
    ``TypeError``, and the event is only ever an optimisation over "assume the worst".
    """
    try:
        return bool(inspect.signature(work).parameters)
    except (TypeError, ValueError):
        return False


class _ExclusiveBindHTTPServer(ThreadingHTTPServer):
    """A ThreadingHTTPServer whose bind honors "port taken -> fail" on every platform.

    The stdlib default ``allow_reuse_address = 1`` sets SO_REUSEADDR, which on Windows
    lets a second socket bind a port that is already being served — a conflict would
    silently double-bind instead of reporting False. POSIX keeps the reuse flag (there
    it only relaxes TIME_WAIT, never an active listener).
    """

    allow_reuse_address = os.name != "nt"


def _is_bare_file_name(name: str) -> bool:
    """Is ``name`` a plain file name, the only shape an Anki media reference takes?

    Anything carrying a separator, a drive or a parent reference is not one, and honouring it
    would turn a loopback lookup service into a file reader for the whole disk. Both flavours
    of path are asked, because the name arrives over HTTP from a client that may not run on
    this OS: a backslash means nothing to POSIX but everything to Windows.

    Asked this way rather than by searching for ".." as a SUBSTRING, which also refuses a
    legitimately-named ``diagram..png`` sitting in the media folder.
    """
    if name in {".", ".."}:
        return False
    return PurePosixPath(name).name == name and PureWindowsPath(name).name == name


class LookupService:
    """Serves ``GET /lookup``, ``/media``, ``/features`` and the POSTs on loopback.

    Every collaborator is injected, so the whole service tests without Anki: pass any
    ``(word, client) -> dict``.

    ``/media`` exists because the panel this serves shows a note's images, and the bytes have
    to come from somewhere. They used to come from AnkiConnect, a SEPARATE add-on the user may
    simply not have -- and on a machine without it every preview reported "Image unavailable"
    while the lookup itself worked perfectly, because the lookup is this service and the image
    was not. This service already runs inside Anki with the collection open; serving the file
    is a few lines, and it removes a dependency the feature never needed.
    """

    def __init__(
        self,
        lookup: Callable[[str, str], dict[str, Any]],
        *,
        media_dir: Optional[Callable[[], str]] = None,
        generate: Optional[
            Callable[[str, int, Optional[list[str]]], dict[str, Any]]
        ] = None,
        check: Optional[Callable[[str, str, bool], dict[str, Any]]] = None,
        save: Optional[Callable[[str, str, str], dict[str, Any]]] = None,
        translate: Optional[Callable[[str, str, bool], dict[str, Any]]] = None,
        features: Optional[Callable[[str], dict[str, bool]]] = None,
        port: int = 8766,
        host: str = "127.0.0.1",
        run_on_main: Optional[Callable[[Callable[[], None]], None]] = None,
    ) -> None:
        """Initialise the service (does not bind until :meth:`start`).

        Args:
            lookup: Performs one lookup for ``(word, client)`` and returns the JSON-able
                payload. Called on the Qt main thread when ``run_on_main`` is supplied.
            media_dir: Returns the collection's media folder. ``None`` disables ``/media``,
                which is what a headless test wants -- and what the panel reads as "no image
                fetcher", so it shows a badge instead of a broken button.
            generate: Regenerates fields for ``(client, note_id, fields)`` and returns the
                JSON-able payload; ``fields=None`` means every field. Called on the HTTP worker
                thread, NOT marshalled: generation talks to LLM/TTS providers for far longer
                than the main thread may be held, so it does its own marshalling for the parts
                that need the collection. ``None`` leaves ``POST /generate`` answering 503.
            check: Corrects a phrase for ``(text, mode, refresh)``. Called on the HTTP worker
                thread and never marshalled — it talks to an LLM, which the Qt thread may not be
                held for, and it touches no collection at all. ``None`` leaves ``POST /check``
                answering 503, which is what a build without Phrase Check looks like.
            save: Saves a checked phrase as a note for ``(text, mode, client)``, on the worker
                thread (see :meth:`save_phrase`).
            translate: Translates a selection for ``(text, target, refresh)``, on the worker
                thread like ``check``. ``None`` leaves ``POST /translate`` answering 503.
            features: Says which buttons a clipper shows, for ``client``. Called on the HTTP
                worker thread: it reads only the settings, never the collection. ``None``
                answers every button on.
            port: Loopback port to listen on.
            host: Interface to bind. Anything but a loopback address is refused by
                :meth:`start` — this service must never be exposed to a network.
            run_on_main: Marshals a callable onto the Qt main thread. ``None`` runs the lookup
                inline (tests / headless), which is only safe when there is no live collection.
        """
        self._lookup = lookup
        self._media_dir = media_dir
        self._generate = generate
        self._check = check
        self._save = save
        self._translate = translate
        self._features = features
        self._port = port
        self._host = host
        self._run_on_main = run_on_main
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    @property
    def running(self) -> bool:
        """Whether the socket is currently bound and serving."""
        return self._server is not None

    @property
    def port(self) -> int:
        """The port it serves on, or was asked to."""
        return self._port

    def start(self) -> bool:
        """Bind and serve in a daemon thread. Returns whether the service came up.

        A failure to bind (port already taken, sandbox) is logged and reported, never raised:
        the lookup feature degrading to "unavailable" must not break enabling the plugin.
        """
        if self._server is not None:
            return True
        if not self._is_loopback(self._host):
            logger.error(
                "word_lookup: refusing to bind non-loopback host %r", self._host
            )
            return False
        try:
            self._server = _ExclusiveBindHTTPServer(
                (self._host, self._port), LookupRequestHandler.bound_to(self)
            )
        except OSError as exc:
            # A port another program holds is an ordinary state, not a crash: one line, a
            # warning, and the facility tells the learner where to pick another.
            logger.warning(
                "word_lookup: port %s on %s is in use or not allowed (%s)",
                self._port,
                self._host,
                exc.strerror or exc,
            )
            self._server = None
            return False
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="omnia-word-lookup",
            daemon=True,  # never keeps Anki alive at quit
        )
        self._thread.start()
        logger.info("word_lookup: serving on %s:%s", self._host, self._port)
        return True

    def stop(self) -> None:
        """Shut the socket down and join the serving thread (safe to call when not running)."""
        server, thread = self._server, self._thread
        self._server, self._thread = None, None
        if server is None:
            return
        try:
            server.shutdown()
            server.server_close()
        except Exception:
            logger.exception("word_lookup: error shutting the service down")
        if thread is not None:
            thread.join(timeout=2.0)

    @staticmethod
    def _is_loopback(host: str) -> bool:
        """Whether ``host`` is a loopback address (the only thing this service may bind)."""
        return host in {"127.0.0.1", "::1", "localhost"}

    def media_bytes(self, filename: str) -> Optional[bytes]:
        """Return a collection-media file's bytes, or ``None``.

        The name is checked BEFORE the folder is consulted: an Anki media name is a bare file
        name, so anything with a separator or a parent reference is not one, and honouring it
        would turn a loopback lookup service into a reader for the whole disk. The resolved
        path is then required to sit inside the media folder, which catches whatever the name
        check did not.
        """
        if self._media_dir is None or not filename:
            return None
        if not _is_bare_file_name(filename):
            return None
        try:
            # The RESULT decides, not the callable. The plugin returns "" when there is no
            # collection -- and every failure inside it funnels into that same "" -- while
            # Path("").resolve() is the process's working directory. Checking only that the
            # callable exists therefore turned "no media folder" into "serve Anki's CWD",
            # which is a real loopback file reader over a directory nobody chose.
            folder_name = self._media_dir()
            if not folder_name:
                return None
            folder = Path(folder_name).resolve()
            target = (folder / filename).resolve()
            if folder not in target.parents:
                return None
            return target.read_bytes()
        except (OSError, ValueError):
            # ValueError is the stdlib's signal for a path string it cannot use at all --
            # "embedded null byte" from resolve()/read_bytes(). It is NOT an OSError, and a
            # name that is nothing but a NUL passes the bare-name check, so it is the one
            # rejected shape that reaches the filesystem call instead of being refused
            # before it. Escaping here would print a traceback to stderr, which Anki turns
            # into an error dialog.
            return None

    def call_on_main(self, work: Callable[[], _T]) -> _T:
        """Run ``work`` on the Qt main thread and return its result.

        Anki's collection may only be touched from the main thread, while everything here runs
        on an HTTP worker thread — so the call is handed over and awaited. A main thread that
        never gets round to it raises, which the handlers turn into a 503.

        Public because the collection read that follows a regeneration needs exactly this, and
        one implementation of "hop to the main thread and wait" is the point: a second copy
        would be a second timeout policy to keep in step with this one.

        **Giving up does not cancel the queued work**, and it cannot: the closure is already on
        Qt's event queue and there is no way to take it back. Timing out therefore means "I no
        longer know what happened", not "it did not happen" — which was harmless while every
        caller was a READ, and is not once one of them writes to the collection. A write that
        landed after the wait was abandoned answered "nothing was saved" and then existed, so the
        retry the message invites produced a second note.

        ``work`` is therefore passed an ``abandoned`` event when it accepts one. It is set the
        moment this stops waiting, and a writer that checks it before touching ``col`` makes the
        503 true again. Optional because a read has nothing to check it for.

        Raises:
            TimeoutError: The main thread did not run the work in time.
        """
        if self._run_on_main is None:
            return work()  # headless/tests: no Qt loop to marshal onto
        box: dict[str, Any] = {}
        done = threading.Event()
        abandoned = threading.Event()
        wants_event = _accepts_abandon(work)

        def runner() -> None:
            try:
                box["value"] = work(abandoned) if wants_event else work()
            except Exception as exc:  # carried back to the requesting thread
                box["error"] = exc
            finally:
                done.set()

        self._run_on_main(runner)
        if not done.wait(_MAIN_THREAD_TIMEOUT_SECONDS):
            # BEFORE raising, so a writer that has not yet reached `col` sees it and declines.
            # One that is already past that point is unaffected — this is cooperative, and the
            # honest name for what it buys is "a much smaller window", not "no window".
            abandoned.set()
            raise TimeoutError("Anki's main thread did not answer in time")
        if "error" in box:
            raise box["error"]
        return box["value"]  # type: ignore[no-any-return]

    def lookup_on_main(self, word: str, client: str) -> dict[str, Any]:
        """Run the injected lookup for ``client`` on the Qt main thread and return its payload."""
        return self.call_on_main(lambda: self._lookup(word, client))

    def regenerate(
        self, client: str, note_id: int, fields: Optional[list[str]]
    ) -> dict[str, Any]:
        """Run the injected generate callable ON THIS (worker) THREAD and return its payload.

        Deliberately not marshalled: a generation calls LLM/TTS providers, which is orders of
        magnitude longer than the Qt main thread may be held, and the 5 s budget the reads use
        would expire long before an answer. The callable marshals the parts that touch the
        collection itself. Blocking here only blocks THIS request — the server threads each
        connection, so a lookup arriving mid-generation is answered straight away.

        Raises:
            RegenerationUnavailableError: No generate callable was injected.
        """
        if self._generate is None:
            raise RegenerationUnavailableError("this service cannot regenerate fields")
        return self._generate(client, note_id, fields)

    def features(self, client: str) -> dict[str, bool]:
        """Which buttons ``client`` shows, through whatever was injected (by default every one
        this service can answer).

        Not marshalled: it reads the settings, which the config repository answers from memory,
        and a clipper asks each time its pill opens — it should not queue behind Anki's work.
        """
        if self._features is None:
            return {
                **dict.fromkeys(_FEATURE_KEYS, True),
                "translate": self._translate is not None,
            }
        return dict(self._features(client))

    def save_phrase(self, text: str, mode: str, client: str = "") -> dict[str, Any]:
        """Save one checked phrase through whatever was injected.

        Runs on the WORKER thread, like :meth:`regenerate` and :meth:`check_phrase`, and for
        the same reason: a save resolves the correction first, and on a cache miss that is a
        synchronous call to an LLM. Marshalling the whole operation froze Anki for the length of
        that call — and worse, ``call_on_main`` gave up after five seconds and answered "nothing
        was saved" while the main thread went on to add the note anyway, so pressing Save again
        added a second one.

        The hop moved to where the writes actually start: the callable is handed
        :meth:`call_on_main` and marshals the collection work itself, which is the same division
        ``_stored_fields`` already uses.

        Raises:
            PhraseCheckUnavailableError: When nothing is wired.
            CheckFailedError: When the save was attempted and could not finish.
            TimeoutError: The main thread never ran the write, so nothing was saved.
        """
        if self._save is None:
            raise PhraseCheckUnavailableError(
                "Phrase Check is switched off in Omnia — turn it on to save a correction"
            )
        try:
            return self._save(text, mode, client)
        except (PhraseCheckUnavailableError, CheckFailedError, TimeoutError):
            raise
        except Exception as exc:
            # Same rule as the check: only a message the plugin MARKED as written for a person
            # is passed on. Anything else is an internal detail and becomes a flat 500.
            if not getattr(exc, "user_facing", False):
                raise
            # English, like every loopback reply: the clipper speaks its own language.
            raise CheckFailedError(str(exc) or "the save could not finish") from exc

    def check_phrase(self, text: str, mode: str, refresh: bool) -> dict[str, Any]:
        """Correct one phrase through whatever was injected.

        Raises:
            PhraseCheckUnavailableError: When nothing is wired — Phrase Check is switched off, or
                this build has none. Answered by switching a feature on, which is a different
                sentence from a check that was attempted and failed.
            CheckFailedError: When the check ran and could not finish.
        """
        if self._check is None:
            raise PhraseCheckUnavailableError(
                "Phrase Check is switched off in Omnia — turn it on to correct a phrase"
            )
        try:
            return self._check(text, mode, refresh)
        except (PhraseCheckUnavailableError, CheckFailedError):
            raise
        except Exception as exc:
            # Only a message the plugin MARKED as written for a person is passed on; it is
            # re-labelled rather than re-worded, so the reason the provider gave survives to
            # the panel. Everything else is an internal detail — an AttributeError, a repr
            # carrying a request URL with a key in it — and goes out as a flat 500, the same
            # way /generate treats a failure it did not expect.
            #
            # By ATTRIBUTE, not by type: word_lookup may not import phrase_check (ADR-019).
            if not getattr(exc, "user_facing", False):
                raise
            # English, like every loopback reply: the clipper speaks its own language.
            raise CheckFailedError(str(exc) or "the check could not finish") from exc

    def translate(self, text: str, target: str, refresh: bool) -> dict[str, Any]:
        """Translate one selection through whatever was injected.

        Raises:
            TranslateUnavailableError: When nothing is wired: Translate is switched off.
            TranslateFailedError: When the translation was attempted and could not finish.
        """
        if self._translate is None:
            raise TranslateUnavailableError(
                "Translate is switched off in Omnia — turn it on to translate a selection"
            )
        try:
            return self._translate(text, target, refresh)
        except (TranslateUnavailableError, TranslateFailedError):
            raise
        except Exception as exc:
            # Same rule as the check: only a message marked as written for a person goes out.
            if not getattr(exc, "user_facing", False):
                raise
            raise TranslateFailedError(
                str(exc) or "the translation could not finish"
            ) from exc
