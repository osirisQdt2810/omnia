"""The context window an OpenAI-compatible server serves a model with (:class:`ServedWindow`).

Every server of the family lists its models at ``GET <base_url>/models``, and several say the
window there, each under its own name:

* omnia-infer 0.8.2+: ``context_tokens`` (what ONE request may hold: llama.cpp's context divided
  by its parallel slots) and ``max_output_tokens`` (0: no limit beyond the window). Older
  servers leave both out;
* vLLM: ``max_model_len``;
* OpenRouter: ``context_length``, and ``max_completion_tokens`` under ``top_provider``.

A llama.cpp server lists no window; its ``GET /props`` (beside ``/v1``, at the server's root)
says ``n_ctx`` under ``default_generation_settings``, one slot's context. Anything else (OpenAI itself)
says nothing, and the provider falls back to the published table.

The fields are read from the raw JSON with ``.get``: no client schema is assumed, so an older
server reads as "unknown" rather than failing.

Pure: no ``aqt``/``anki``; the HTTP client is injected.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.intelligence.providers.llm.window_cache import WindowCache


class _UnreachableError(Exception):
    """A read did not reach the server (no HTTP status came back)."""


class ServedWindow:
    """Reads a model's window from an OpenAI-compatible server (see the module docstring).

    Args:
        http: The provider's HTTP client (each read is bounded to a short timeout).
        base_url: The API's base URL (``…/v1``).
        headers: The provider's request headers (the key, omnia-infer's mode).
    """

    def __init__(self, http: Any, base_url: str, headers: Mapping[str, str]) -> None:
        self._http = WindowCache.bounded(http)
        self._base_url = base_url.rstrip("/")
        self._headers = dict(headers)

    def read(self, model: str) -> Optional[ContextWindow]:
        """``model``'s window: its listing's entry, else llama.cpp's ``/props``.

        Returns:
            The window (``ContextWindow()`` when the server does not say it), or None when
            the server could not be reached: the caller asks again later.
        """
        try:
            window = self.listed(self._get(f"{self._base_url}/models"), model)
            if window.known:
                return window
            return self.props(self._get(f"{self._root()}/props"))
        except _UnreachableError:
            return None

    @staticmethod
    def listed(payload: Mapping[str, Any], model: str) -> ContextWindow:
        """The window ``GET /models`` gives the entry whose id is ``model``."""
        data = payload.get("data")
        for entry in data if isinstance(data, list) else ():
            if not isinstance(entry, dict) or entry.get("id") != model:
                continue
            top = entry.get("top_provider")
            top = top if isinstance(top, dict) else {}
            return ContextWindow.of(
                entry.get("context_tokens")
                or entry.get("max_model_len")
                or entry.get("context_length"),
                entry.get("max_output_tokens") or top.get("max_completion_tokens"),
            )
        return ContextWindow()

    @staticmethod
    def props(payload: Mapping[str, Any]) -> ContextWindow:
        """The window llama.cpp's ``GET /props`` gives: one slot's ``n_ctx``.

        A server that says only the whole context (``n_ctx`` at the top) has it shared by its
        ``total_slots``, so one request gets a slot's share.
        """
        settings = payload.get("default_generation_settings")
        if isinstance(settings, dict):
            slot = ContextWindow.of(settings.get("n_ctx"))
            if slot.known:
                return slot
        whole = ContextWindow.of(payload.get("n_ctx")).context_tokens
        slots = payload.get("total_slots")
        share = slots if isinstance(slots, int) and slots > 1 else 1
        return ContextWindow(whole // share)

    def _get(self, url: str) -> Mapping[str, Any]:
        """``url``'s JSON object; ``{}`` when the server answered with an error status.

        Raises:
            _UnreachableError: No status came back (refused, timed out, not JSON).
        """
        try:
            payload = self._http.get_json(url, headers=self._headers)
        except ProviderError as exc:
            if exc.status_code is None:
                raise _UnreachableError() from exc
            return {}
        return payload if isinstance(payload, dict) else {}

    def _root(self) -> str:
        """The server's root: the base URL without its ``/v1``."""
        return self._base_url.removesuffix("/v1")
