"""The usage recorders, and the process-wide default one.

:class:`JsonUsageRecorder` folds each call straight into its :class:`~.store.UsageStore` under a
lock; :class:`BufferedUsageRecorder` folds calls in memory and flushes them on the Qt main
thread, coalesced. :func:`_fold_call` is the one row-default + increment helper both share.
"""

from __future__ import annotations

import contextlib
import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Callable

from omnia.core.intelligence.providers.hub.usage.store import UsageStore


def _fold_call(
    rows: dict[str, dict],
    *,
    kind: str,
    provider: str,
    model: str,
    in_chars: int,
    out_chars: int,
    in_tokens: int,
    out_tokens: int,
    now: float,
    voice: str = "",
) -> None:
    """Fold one call into ``rows`` in place (default the row, then increment its counters).

    The single aggregation helper shared by both recorders so their arithmetic can't drift.
    ``now`` is passed explicitly — :class:`JsonUsageRecorder` uses its injected ``time_fn`` and
    :class:`BufferedUsageRecorder` uses ``time.time()`` — so the helper stays clock-agnostic.
    A sound row also has its ``voice``, in the row and in its key: a row without one is how an
    older build's is told apart (:class:`~.old_rows.OldRows`).
    """
    key = f"{kind}|{provider}|{model}"
    spoken: dict[str, str] = {}
    if kind == "sound":
        key = f"{key}|{voice}"
        spoken = {"voice": voice}
    row = rows.get(
        key,
        {
            "kind": kind,
            "provider": provider,
            "model": model,
            **spoken,
            "calls": 0,
            "in_chars": 0,
            "out_chars": 0,
            "in_tokens": 0,
            "out_tokens": 0,
            "last_used_ts": None,
        },
    )
    row["calls"] += 1
    row["in_chars"] += in_chars
    row["out_chars"] += out_chars
    row["in_tokens"] = row.get("in_tokens", 0) + in_tokens
    row["out_tokens"] = row.get("out_tokens", 0) + out_tokens
    row["last_used_ts"] = now
    rows[key] = row


class UsageRecorder(ABC):
    """Records one provider call (kind + configured provider + model + rough char/token counts)."""

    @abstractmethod
    def record(
        self,
        *,
        kind: str,
        provider: str,
        model: str,
        in_chars: int,
        out_chars: int,
        in_tokens: int = 0,
        out_tokens: int = 0,
        voice: str = "",
    ) -> None:
        """Record one call. Must be cheap and must NOT raise into the caller.

        ``in_tokens``/``out_tokens`` are the EXACT token counts from the provider's response
        when it reports them (every LLM does); they stay 0 for providers/responses without
        usage (TTS, google_translate), where the char counts are the only signal. ``out_chars``
        of a picture or a sound is its size in bytes. ``voice`` is a sound's (``""``: the
        provider's default); every other kind leaves it out.
        """

    @abstractmethod
    def snapshot(self) -> list[dict]:
        """Return the recorded rows (``[]`` when nothing is recorded/persisted)."""


class NullUsageRecorder(UsageRecorder):
    """The default recorder: records nothing (no file, no state)."""

    def record(
        self,
        *,
        kind: str,
        provider: str,
        model: str,
        in_chars: int,
        out_chars: int,
        in_tokens: int = 0,
        out_tokens: int = 0,
        voice: str = "",
    ) -> None:
        return None

    def snapshot(self) -> list[dict]:
        return []


def _default_schedule_main(callback: Callable[[], None]) -> None:
    """Schedule ``callback`` on the Qt main thread (lazy import keeps this module headless)."""
    from omnia.core.system import anki_compat

    anki_compat.run_on_main(callback)


class JsonUsageRecorder(UsageRecorder):
    """Thread-safe recorder that folds each call straight into its :class:`UsageStore`.

    :meth:`record` does a read-modify-write under a lock (via :func:`_fold_call`), so concurrent
    background generation threads can't lose an increment when the store is the file-backed
    :class:`JsonUsageStore` (whose write is atomic). ``time_fn`` is injected for testability.
    """

    def __init__(
        self, store: UsageStore, *, time_fn: Callable[[], float] = time.time
    ) -> None:
        self._store = store
        self._time_fn = time_fn
        self._lock = threading.Lock()

    def record(
        self,
        *,
        kind: str,
        provider: str,
        model: str,
        in_chars: int,
        out_chars: int,
        in_tokens: int = 0,
        out_tokens: int = 0,
        voice: str = "",
    ) -> None:
        with self._lock:
            data = self._store.load()
            _fold_call(
                data,
                kind=kind,
                provider=provider,
                model=model,
                in_chars=in_chars,
                out_chars=out_chars,
                in_tokens=in_tokens,
                out_tokens=out_tokens,
                now=self._time_fn(),
                voice=voice,
            )
            self._store.save(data)

    def snapshot(self) -> list[dict]:
        """Return the persisted rows (``[]`` if the store is absent or corrupt)."""
        with self._lock:
            return list(self._store.load().values())


class BufferedUsageRecorder(UsageRecorder):
    """Recorder that aggregates in memory and flushes to its store on the main thread.

    :meth:`record` (called from background generation threads) folds each call into a
    thread-safe in-memory rows dict — same keying/fields as :class:`JsonUsageRecorder` — then
    schedules a COALESCED flush on the Qt main thread (only one flush pending at a time, so N
    rapid records cause one save, not N). This keeps a store that is unsafe to touch off-thread
    (the collection, ``col.set_config``) written only on the main thread. ``schedule_main`` is
    injected for tests (a
    synchronous stand-in runs the flush inline); the default defers to
    :func:`_default_schedule_main`.
    """

    def __init__(
        self,
        store: UsageStore,
        *,
        schedule_main: Callable[[Callable[[], None]], None] = _default_schedule_main,
    ) -> None:
        self._store = store
        self._schedule_main = schedule_main
        self._lock = threading.Lock()
        self._rows: dict[str, dict] = {
            key: dict(row) for key, row in store.load().items()
        }
        self._flush_pending = False

    def record(
        self,
        *,
        kind: str,
        provider: str,
        model: str,
        in_chars: int,
        out_chars: int,
        in_tokens: int = 0,
        out_tokens: int = 0,
        voice: str = "",
    ) -> None:
        with self._lock:
            _fold_call(
                self._rows,
                kind=kind,
                provider=provider,
                model=model,
                in_chars=in_chars,
                out_chars=out_chars,
                in_tokens=in_tokens,
                out_tokens=out_tokens,
                now=time.time(),
                voice=voice,
            )
            if self._flush_pending:
                return  # a flush is already scheduled; coalesce into it
            self._flush_pending = True
        try:
            self._schedule_main(self._flush)
        except Exception:
            # Scheduling can fail (e.g. no main window during teardown). Clear the pending flag
            # so a later record() re-schedules instead of the recorder wedging into never
            # flushing again. Best-effort boundary: recording must not raise into the caller.
            with self._lock:
                self._flush_pending = False

    def snapshot(self) -> list[dict]:
        """Return the in-memory rows (matches :meth:`JsonUsageRecorder.snapshot`)."""
        with self._lock:
            return [dict(row) for row in self._rows.values()]

    def flush_now(self) -> None:
        """Flush the buffered aggregate to the store synchronously, on the CALLING thread.

        Called at teardown (profile close) on the Qt main thread. It writes the store inline, so
        with a ``CollectionUsageStore`` (``col.set_config``) it is ONLY safe on the main thread —
        off-thread it is safe only with the file-backed :class:`JsonUsageStore`. Never raises (the
        save is best-effort, suppressed in :meth:`_flush`).
        """
        self._flush()

    def _flush(self) -> None:
        # Best-effort: a failing store must never surface into a generation or teardown.
        with self._lock:
            self._flush_pending = False
            data = {key: dict(row) for key, row in self._rows.items()}
        with contextlib.suppress(Exception):
            self._store.save(data)


_default: UsageRecorder = NullUsageRecorder()


def set_default_recorder(recorder: UsageRecorder) -> None:
    """Set the process-wide default usage recorder (called once at bootstrap)."""
    global _default
    _default = recorder


def default_recorder() -> UsageRecorder:
    """Return the process-wide default usage recorder."""
    return _default


def flush_default_recorder() -> None:
    """Flush the default recorder if it buffers (called at profile close before teardown)."""
    flush = getattr(_default, "flush_now", None)
    if callable(flush):
        flush()
