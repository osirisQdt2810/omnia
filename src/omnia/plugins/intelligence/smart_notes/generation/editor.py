"""Generating one note in place: the editor's ✨ button, and a field's "Generate this field".

The button is registered on the ``editor_did_init_buttons`` hook with a stable id + the
``Ctrl+Shift+G`` shortcut (mirroring the reference add-on); clicking it hands the current editor
to :class:`EditorGeneration`, which builds the plan and runs generation off-thread. While a
background run is in flight the button is greyed out via the editor webview, then re-enabled
on success or failure.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.language.i18n import ShortcutLabel, Text, t, tr
from omnia.core.plugin import PluginContext
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.pool import pooled_dispatch
from omnia.plugins.intelligence.smart_notes.engine import (
    GenerationResult,
    GenerationService,
)
from omnia.plugins.intelligence.smart_notes.generation.batch import note_materializer
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    GenerationStatus,
    StatusRecorder,
    judges_whole_note,
)
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    GeneratedNoteWriter,
    note_type_name,
)
from omnia.plugins.intelligence.smart_notes.generation.records.replaced_media import (
    ReplacedMedia,
)

_BUTTON_LABEL = "✨"
_BUTTON_TIP = Text(
    "[Omnia] Generate Smart Fields — Ctrl+Shift+G",
    "[Omnia] Tạo field thông minh — Ctrl+Shift+G",
)
_BUTTON_CMD = "omnia_smart_notes"
# Stable DOM id so the in-flight greying JS can target exactly this button.
_BUTTON_ID = "generate_smart_fields"
_SHORTCUT = "Ctrl+Shift+G"


def add_generate_button(
    buttons: list[Any], editor: Any, on_click: Callable[[Any], None]
) -> None:
    """Append the ✨ generate-fields button to the editor's button row.

    Args:
        buttons: The editor's button HTML list to append to (from the hook).
        editor: The Anki ``Editor`` whose note the button operates on.
        on_click: Called with the ``editor`` when the button is clicked; Anki has already
            saved the open note by then (``addButton`` wraps the handler in
            ``call_after_note_saved``), so ``editor.note`` is current.
    """
    button = editor.addButton(
        icon=None,
        cmd=_BUTTON_CMD,
        func=lambda ed: on_click(ed),
        tip=ShortcutLabel().in_text(tr(_BUTTON_TIP)),
        label=_BUTTON_LABEL,
        id=_BUTTON_ID,
        keys=_SHORTCUT,
    )
    buttons.append(button)


def set_button_enabled(editor: Any, enabled: bool) -> None:
    """Grey out (or restore) the ✨ button in the editor webview during a background run.

    Anki exposes no Python API to toggle a top editor button, so — like the reference add-on —
    we imperatively set the DOM element's ``disabled``/``opacity`` by its id. Safe no-op if the
    editor's webview is gone (the note was closed mid-generation).
    """
    web = getattr(editor, "web", None)
    if web is None:
        return
    opacity = "1.0" if enabled else "0.25"
    disabled = "false" if enabled else "true"
    web.eval(f"""
        (() => {{
            const button = document.querySelector("#{_BUTTON_ID}");
            if (button) {{
                button.disabled = {disabled};
                button.style.opacity = {opacity};
            }}
        }})()
        """)


class EditorGeneration:
    """Generates the open note's fields off the main thread, then writes and reloads the editor.

    Args:
        service: The generation service now (None while the feature is off).
        settings: The Smart Notes settings, read fresh (None while the feature is off).
        context: The plugin's live context, for the field menu's custom-prompt dialog.
    """

    def __init__(
        self,
        service: Callable[[], Optional[GenerationService]],
        settings: Callable[[], Any],
        context: Callable[[], Optional[PluginContext]],
    ) -> None:
        self._service = service
        self._settings = settings
        self._context = context

    # --- the ✨ button ------------------------------------------------------------------
    def on_editor_buttons(self, buttons: list[Any], editor: Any) -> None:
        """Add the ✨ button to an editor."""
        add_generate_button(buttons, editor, self.generate_for_editor)

    def generate_for_editor(self, editor: Any) -> None:
        """Generate every generatable field of the editor's note."""
        from aqt.utils import tooltip

        note = getattr(editor, "note", None)
        config = self.config_for_note(note)
        if note is None or config is None or not config.generatable_fields():
            tooltip(
                t(
                    "Omnia: open a note with smart_notes configured (Tools → Omnia).",
                    "Omnia: hãy mở một note đã thiết lập smart_notes (Tools → Omnia).",
                )
            )
            return
        set_button_enabled(editor, False)
        self.generate_into_note(editor, note, config)

    # --- a field's right-click menu -------------------------------------------------------
    def on_editor_context_menu(self, editor_webview: Any, menu: Any) -> None:
        """Add "Generate this field" (and its custom-prompt variant) to a field's menu."""
        from omnia.plugins.intelligence.smart_notes.generation.field_menu import (
            build_field_menu,
        )

        editor = getattr(editor_webview, "editor", editor_webview)
        build_field_menu(self._context(), editor, menu, self.generate_field)

    def generate_field(self, editor: Any, field: str) -> None:
        """Generate just ``field`` for the editor's note, on demand (even if disabled)."""
        from aqt.utils import tooltip

        from omnia.plugins.intelligence.smart_notes.generation.field_menu import (
            single_field_config,
        )

        note = getattr(editor, "note", None)
        config = self.config_for_note(note)
        one = single_field_config(config, field) if config else None
        if one is None:
            tooltip(
                t(
                    "Omnia: no smart_notes config targets this field.",
                    "Omnia: không có thiết lập smart_notes nào cho field này.",
                )
            )
            return
        self.generate_into_note(editor, note, one)

    # --- the shared path ------------------------------------------------------------------
    def generate_into_note(self, editor: Any, note: Any, config: Any) -> None:
        """Generate ``config``'s fields for ``note`` off-thread, then write + reload the editor."""
        service = self._service()
        assert service is not None
        settings = self._settings()
        fields = {name: note[name] for name in note.keys()}  # noqa: SIM118
        nid = int(getattr(note, "id", 0))
        # A single-field request ("Generate this field") judges only that field, so it may add
        # status tags but never clear them while another field is still empty and failed.
        full = self.config_for_note(note) or config
        complete = judges_whole_note(
            full, [row.field for row in config.generatable_fields()], fields
        )
        writer = GeneratedNoteWriter(StatusRecorder.for_settings(settings))

        # Shared by the generation chain and the write below, so a field's media is written
        # once and the name the chain handed downstream is the name the note ends up with.
        materialize_once = note_materializer(nid)

        def op() -> tuple[list[tuple[Any, GenerationResult]], GenerationStatus]:
            # Blocked fields stay empty (their hard prerequisites are missing); they and the
            # failed ones are recorded on the note as its generation status.
            # One note, but its independent fields still overlap — a 17-field note type is 5
            # dependency levels, not 17 round trips. The pool is created and torn down inside
            # op() so nothing outlives the QueryOp.
            with pooled_dispatch(settings.workers()) as dispatch:
                results, blocked, failed = service.generate_note(
                    config,
                    fields,
                    allow_empty_fields=settings.allow_empty_fields,
                    materialize=materialize_once,
                    note_id=nid,
                    dispatch=dispatch,
                )
            return results, GenerationStatus.of(blocked, failed, complete=complete)

        anki_compat.run_in_background(
            op,
            on_success=lambda outcome: self._apply(
                editor, note, outcome[0], materialize_once, writer, outcome[1]
            ),
            on_failure=lambda exc: self._on_error(editor, exc),
            label=t("Omnia: generating…", "Omnia: đang tạo…"),
        )

    def config_for_note(self, note: Any) -> Any:
        """Return the note's note-type smart-notes config, or None."""
        settings = self._settings()
        if note is None or settings is None:
            return None
        return settings.note_type_config(note_type_name(note))

    def _apply(
        self,
        editor: Any,
        note: Any,
        results: list[tuple[Any, GenerationResult]],
        materialize_once: Callable[[Any, GenerationResult], str],
        writer: GeneratedNoteWriter,
        status: GenerationStatus,
    ) -> None:
        """Write generated content + generation status into the editor's note, refresh it."""
        from aqt.utils import showWarning, tooltip

        set_button_enabled(editor, True)
        nid = int(getattr(note, "id", 0))
        applied = writer.apply(note, nid, results, materialize_once, status)
        written = len(applied.written)
        if written or applied.marked:
            # A brand-new note in the Add window has id==0 (not yet in the collection), and
            # col.update_note would raise NotFoundError on it. Persist only a saved note; the
            # editor reload renders the freshly generated fields (and tags) on the in-memory
            # note either way, and the Add window saves them with the note.
            if nid:
                anki_compat.update_note(note)
            self._reload_editor(editor)
            if nid:
                ReplacedMedia.trash(applied.superseded)
        if written:
            tooltip(
                t(
                    "Omnia: generated {count} field(s).",
                    "Omnia: đã tạo {count} field.",
                    count=written,
                )
            )
        elif results:
            showWarning(
                t(
                    "Omnia: generation succeeded but no fields could be written — see logs.",
                    "Omnia: đã tạo xong nhưng không ghi được field nào — xem log.",
                )
            )

    @staticmethod
    def _on_error(editor: Any, exc: Exception) -> None:
        from aqt.utils import showWarning

        set_button_enabled(editor, True)
        showWarning(
            t(
                "Omnia smart_notes generation failed:\n{error}",
                "Omnia: smart_notes tạo không thành công:\n{error}",
                error=exc,
            )
        )

    @staticmethod
    def _reload_editor(editor: Any) -> None:
        """Refresh the editor view across Anki versions (``loadNoteKeepingFocus`` / ``loadNote``)."""
        for attr in ("loadNoteKeepingFocus", "loadNote"):
            reload_view = getattr(editor, attr, None)
            if callable(reload_view):
                reload_view()
                return
