"""Anki's Add window, with a note typed in but not added (:class:`AddWindowSurface`).

The window is Anki's own, opened as Add opens it, on the note type and deck of one of the list's
notes, its fields filled in as if typed. Omnia's editor buttons (Smart Notes' ✨) are clicked in
the editor page with a ``click`` step; ``wait_filled`` waits until a field the generation writes
has its text. The note is never added: the window closes without asking to discard it.
"""

from __future__ import annotations

import time
from typing import Any

from scripts.dev.guide_shots.driver.camera import Framing
from scripts.dev.guide_shots.driver.page import PageScript, pump
from scripts.dev.guide_shots.driver.surfaces.steps import StepRunner
from scripts.dev.guide_shots.shot_list import PAGE, Crop, NoteSpec, Region, Step

#: The Add window's size, pinned for every picture (no wider than a picture may be).
WINDOW_SIZE = (900, 640)


class AddWindowSurface:
    """Opens the Add window on a note, runs its steps, and frames it."""

    def __init__(self, mw: Any) -> None:
        self._mw = mw
        self._window: Any = None
        self._editor: PageScript | None = None

    def open(self, spec: NoteSpec, deck_id: int) -> None:
        """Open Add on ``spec``'s note type and deck ``deck_id``, its fields typed in."""
        import aqt

        col = self._mw.col
        note = col.new_note(col.models.by_name(spec.note_type))
        for name, value in spec.fields.items():
            note[name] = value
        note.tags = list(spec.tags)
        window = self._window = aqt.dialogs.open("AddCards", self._mw)
        window.resize(*WINDOW_SIZE)
        window.set_note(note, deck_id)
        self._editor = PageScript(window.editor.web)
        self._editor.wait_for("document.readyState === 'complete'")
        pump(1500)

    def steps(self) -> StepRunner:
        """The runner for the editor page's steps, and ``wait_filled``."""
        assert self._editor is not None
        return StepRunner({PAGE: self._editor}, {"wait_filled": self._wait_filled})

    def framing(self, crop: Crop) -> Framing:
        """The whole window, or one element of the editor."""
        assert self._editor is not None
        pages = [self._editor]
        if crop.region is Region.SELECTOR:
            rect = self._editor.rect_in(self._window, crop.selector, crop.pad)
            return Framing(widget=self._window, rect=rect, pages=pages)
        return Framing(widget=self._window, pages=pages, widgets=[self._window])

    def close(self) -> None:
        """Close the window without adding the note or asking to discard it."""
        if self._window is not None:
            # Anki's own clean-up, minus the "discard what you typed?" question.
            self._window._close()
            pump(300)
        self._window = self._editor = None

    def _wait_filled(self, step: Step) -> None:
        """Wait until the open note's ``field`` has text (a generation has written it)."""
        field = str(step.arg("field"))
        deadline = time.monotonic() + int(step.arg("timeout_ms", 15000)) / 1000
        while not str(self._window.editor.note[field]).strip():
            if time.monotonic() > deadline:
                raise TimeoutError(f"the field {field!r} is still empty")
            pump(200)
        pump(1000)
