"""Anki's main window and hook modules, and the guarded hook (un)subscription."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import Any

from omnia.core.system import anki_compat


def main_window() -> Any:
    """Return Anki's main window ``mw`` (raises if Anki isn't loaded)."""
    from aqt import mw

    return mw


def profile_name() -> str:
    """The open Anki profile's name, or ``""`` (no main window, or none open: a shutdown)."""
    try:
        return str(main_window().pm.name or "")
    except Exception:
        return ""


def gui_hooks() -> Any:
    """Return the ``aqt.gui_hooks`` module."""
    from aqt import gui_hooks

    return gui_hooks


def anki_ui_language() -> str:
    """Anki's own interface language (``"vi_VN"``, ``"en"``…), or ``""`` when unknown.

    Read at call time: ``anki.lang.current_lang`` is rebound whenever the user changes Anki's
    language, so importing the name once would freeze the first value.
    """
    try:
        from anki.lang import current_lang
    # Headless, or a build that moved it: Omnia falls back to English.
    except ImportError:
        return ""
    return str(current_lang or "")


# --- hook subscription (so features stay free of direct gui_hooks access) --------------
# EVERY hook callback — filter and notify alike — is wrapped in ONE logging guard so a single
# feature's bug logs to omnia.log instead of crashing Anki. On an exception the guard re-returns
# its first positional arg: for a FILTER hook that is the value threaded through the chain, so the
# chain stays intact (grading / pycmd routing keep working); NOTIFY hooks ignore the return, so
# they are unaffected. One guard for all hooks means no return-critical hook is left unprotected.
# Each (hook_name, callback) maps to the LIST of wrappers registered for it: a re-subscribe after a
# failed teardown does not orphan the earlier wrapper — unsubscribe removes every wrapper for the
# callback, so no ghost wrapper is left firing.
_GUARDED: dict[tuple[str, Any], list[Callable[..., Any]]] = {}


def _guard(hook_name: str, callback: Callable[..., Any]) -> Callable[..., Any]:
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        # A hook bug must not break Anki — log it and pass the threaded value through.
        try:
            return callback(*args, **kwargs)
        except Exception:
            from omnia.core.components.logs import get_logger

            get_logger().exception("hook %s callback failed", hook_name)
            # Re-return the pass-through arg so a filter chain keeps its threaded value; a notify
            # hook ignores the return, so returning the first arg (or None) is harmless there.
            return args[0] if args else None

    return wrapper


def _register_guarded(hook: Any, hook_name: str, callback: Callable[..., Any]) -> None:
    """Append a guarded wrapper for ``callback`` to ``hook`` and track it for clean removal."""
    wrapper = _guard(hook_name, callback)
    _GUARDED.setdefault((hook_name, callback), []).append(wrapper)
    hook.append(wrapper)


def _unregister_guarded(
    hook: Any, hook_name: str, callback: Callable[..., Any]
) -> None:
    """Remove EVERY guarded wrapper registered for ``callback`` from ``hook`` (safe if gone)."""

    for wrapper in _GUARDED.pop((hook_name, callback), []):
        with contextlib.suppress(ValueError):
            hook.remove(wrapper)


def subscribe_hook(hook_name: str, callback: Callable[..., Any]) -> None:
    """Append ``callback`` to ``aqt.gui_hooks.<hook_name>`` behind the shared logging guard."""
    _register_guarded(getattr(anki_compat.gui_hooks(), hook_name), hook_name, callback)


def unsubscribe_hook(hook_name: str, callback: Callable[..., Any]) -> None:
    """Remove ``callback`` from ``aqt.gui_hooks.<hook_name>`` (safe if already gone)."""
    _unregister_guarded(
        getattr(anki_compat.gui_hooks(), hook_name), hook_name, callback
    )


def anki_hooks() -> Any:
    """Return the ``anki.hooks`` module (backend hooks, distinct from ``aqt.gui_hooks``)."""
    from anki import hooks

    return hooks


def subscribe_anki_hook(hook_name: str, callback: Callable[..., Any]) -> None:
    """Append ``callback`` to ``anki.hooks.<hook_name>`` behind the shared logging guard.

    Backend (``anki.hooks``) hooks fire from the collection during note adds/edits, off the
    ``aqt.gui_hooks`` surface (e.g. ``note_will_be_added``). They share the same guard + removal
    bookkeeping as the GUI hooks — an exception in a feature callback must never break a note add.
    """
    _register_guarded(getattr(anki_compat.anki_hooks(), hook_name), hook_name, callback)


def unsubscribe_anki_hook(hook_name: str, callback: Callable[..., Any]) -> None:
    """Remove ``callback`` from ``anki.hooks.<hook_name>`` (safe if already gone)."""
    _unregister_guarded(
        getattr(anki_compat.anki_hooks(), hook_name), hook_name, callback
    )
