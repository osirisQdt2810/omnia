"""The providers a hub has built, shared by every per-plugin view of it (:class:`ProviderCache`)."""

from __future__ import annotations

import threading
from collections.abc import Callable, Hashable
from typing import Any, TypeVar, cast

#: What :meth:`ProviderCache.get_or_build` returns: whatever its ``build`` makes.
_Built = TypeVar("_Built")


class ProviderCache:
    """The providers a hub has built, shared by the hub and every per-plugin view of it.

    Building a provider is not always free (a gemini_vertex or google_cloud rebuild mints a
    token source with an EMPTY cache: an RS256 sign plus an OAuth round trip), which is why the
    hub caches what it builds. A view scoped to one plugin (:meth:`ProviderHub.for_plugin`)
    resolves which provider and model to ask for differently, but the instance it ends up with
    is the same one any other view would build for that request — so all of them share this
    one cache instead of each warming its own.

    Per kind (``"llm"``, ``"tts"``), the entries remember the settings object they were built
    against: a config reload yields a NEW settings object, so a mismatch means every entry of
    that kind is stale and is dropped. The two kinds reload independently, so a voice edit does
    not throw away LLM providers whose token sources are still warm, and vice versa.
    """

    def __init__(self) -> None:
        # ``llm()``/``tts()`` run on background generation threads (QueryOp), so every read and
        # write of the entries and their refs holds this. ONE lock for both kinds: construction
        # is short, the two are never held nested, and two locks would be two things to reason
        # about for no measurable gain.
        self._lock = threading.Lock()
        self._entries: dict[str, dict[Hashable, Any]] = {}
        self._refs: dict[str, object] = {}

    def get_or_build(
        self,
        kind: str,
        settings_ref: object,
        key: Hashable,
        build: Callable[[], _Built],
    ) -> _Built:
        """The provider cached under ``(kind, key)``, built and kept on first use.

        The lock is held across invalidate + get + build + set, so two workers asking for the
        same provider at once build it once.

        Args:
            kind: Which family of entries (``"llm"`` / ``"tts"``).
            settings_ref: The settings object the caller resolved ``key`` against. When it is
                not the one this kind's entries were built against, they are all dropped first.
            key: What identifies one built provider within the kind.
            build: Makes the provider when there is no entry yet. Must be pure construction
                (ADR-014): it runs under the lock.
        """
        with self._lock:
            entries = self._entries.setdefault(kind, {})
            if kind not in self._refs or self._refs[kind] is not settings_ref:
                entries.clear()
                self._refs[kind] = settings_ref
            cached = entries.get(key)
            if cached is None:
                cached = build()
                entries[key] = cached
            return cast("_Built", cached)
