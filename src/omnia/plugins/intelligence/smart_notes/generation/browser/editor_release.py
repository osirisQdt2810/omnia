"""Letting go of the Browser's open note before a background run writes (:func:`release_browser_editor`).

Both of the Browser's menus start the run through this; why it is needed is the function's
docstring.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.components.logs import get_logger

logger = get_logger("smart_notes")


def release_browser_editor(browser: Any, then: Callable[[], None]) -> None:
    """Save and let go of the note the Browser's editor is holding, then run ``then``.

    Without this, a batch started from the Browser makes Anki open a modal "Processing…" window
    over and over — one per write — and each one blocks every other window. The loop is entirely
    Anki's, and entirely reasonable at each step; it is only a problem because we write in the
    background while the Browser has a note open:

    1. the batch writes notes, so ``operation_did_execute`` fires with no handler;
    2. ``Browser.on_operation_did_execute`` sees ``handler is not self.editor`` and RELOADS the
       editor's note (``aqt/browser/browser.py``);
    3. loading it runs the editor's JS, which posts a ``blur``/``key`` bridge command;
    4. ``Editor.onBridgeCmd`` answers it with ``_save_current_note()``, which is a
       ``CollectionOp`` — and every ``CollectionOp`` goes through
       ``taskman.with_progress(op, on_done)`` with **no label**, which
       ``ProgressManager.start`` renders as "Processing…", ApplicationModal.

    With no note in the editor, step 2 has nothing to reload and the whole chain never starts.
    This is what Anki's own bulk operations do (``Browser.begin_reset`` clears the editor the
    same way), and the save-first ordering is the reason its comment says the caller must have
    saved the editor beforehand — dropping the note without saving would discard edits the user
    had typed and not yet committed.

    Anything missing or unexpected here is not a reason to refuse the batch: ``then`` runs
    either way. The cost of being wrong is the old behaviour, not a lost generation.
    """
    editor = getattr(browser, "editor", None) if browser is not None else None
    if editor is None or getattr(editor, "note", None) is None:
        then()
        return

    def cleared(*_args: Any) -> None:
        try:
            # hide=False keeps the splitter where it is, so the pane does not jump; Anki
            # restores the note itself the next time a row is selected.
            editor.set_note(None, hide=False)
        except Exception:  # pragma: no cover - defensive
            logger.exception("smart_notes: could not release the browser editor")
        then()

    try:
        # Saves whatever is typed and not yet committed, THEN calls back. Asynchronous (it
        # round-trips through the editor's webview), which is why the batch is started from
        # the callback rather than after this returns.
        editor.call_after_note_saved(cleared)
    except Exception:  # pragma: no cover - older Anki without this API
        logger.exception("smart_notes: could not save the browser editor")
        cleared()
