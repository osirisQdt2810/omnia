"""Smart Notes feature: generate note fields (text/image) and audio via an AI provider.

Config is PER NOTE TYPE: each note type designates one BASE (input) field that is never
generated, and every other field has a per-field generation config (type + prompt template
referencing the base and other fields). Entry points share one generation core — a Browser
context-menu action, a deck/note-type sidebar batch, an editor ✨ button, a per-field
right-click menu, and optional review-time pre-generation — all running through
:meth:`GenerationService.generate_note` so chained fields, skip rules, and Markdown conversion
apply uniformly. Network runs off the Qt main thread via the threading seam; results are
written back to notes + media on the main thread. The pure logic lives in the ``engine`` /
``authoring`` subpackages; this module + the ``integration`` subpackage are the Anki glue.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core import anki_compat, services
from omnia.core.ai_presets import AINeed
from omnia.core.concurrency.pool import pooled_dispatch
from omnia.core.concurrency.progress import JobTracker, progress_service
from omnia.core.i18n import Text, message_of, t, tr
from omnia.core.logging import get_logger
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.plugins.smart_notes.config import SmartNotesSettings
from omnia.plugins.smart_notes.engine import (
    GenerationResult,
    GenerationService,
)
from omnia.plugins.smart_notes.engine.tools import UserToolLoader, UserToolStore
from omnia.plugins.smart_notes.gen_status import (
    GenerationStatus,
    StatusRecorder,
    judges_whole_note,
)
from omnia.plugins.smart_notes.integration import (
    BatchGenerator,
    BatchSummary,
    IntegrationGateway,
    ReviewEditRefresher,
    ReviewTimeEvaluator,
    SmartNotesStore,
    add_generate_button,
    materialize,
    note_materializer,
    set_button_enabled,
)
from omnia.plugins.smart_notes.integration.generation.batch import flush_pending_writes
from omnia.plugins.smart_notes.integration.generation.progress import surface_for
from omnia.plugins.smart_notes.integration.generation.regen import (
    REGENERATION_SERVICE,
    RegenerationService,
)
from omnia.plugins.smart_notes.integration.notes import GeneratedNoteWriter, NoteLocks

logger = get_logger("smart_notes")


def _release_browser_editor(browser: Any, then: Callable[[], None]) -> None:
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


#: How far a background batch has got, for anyone drawing it.
#:
#: Module-level rather than per-instance, and that is the point rather than convenience.
#: ``PluginManager.reload`` rebuilds the plugin object — saving a setting is enough to do it —
#: and a tracker owned by the instance would be replaced mid-batch by an empty one, so a running
#: generation would appear to have stopped. A batch outlives the object that started it, so what
#: reports on it has to as well.
_BATCH_PROGRESS = JobTracker(Text("Generating", "Đang tạo"))

_BROWSER_HOOK = "browser_will_show_context_menu"
_SIDEBAR_HOOK = "browser_sidebar_will_show_context_menu"
_EDITOR_HOOK = "editor_did_init_buttons"
_EDITOR_MENU_HOOK = "editor_will_show_context_menu"
_REVIEW_HOOK = "reviewer_did_show_question"
# Fired from Reviewer._after_answering once the answer op has succeeded, and on leaving the
# reviewer: the two ends of the review-edit refresh (diff the shown note / forget it).
_ANSWER_HOOK = "reviewer_did_answer_card"
_REVIEW_END_HOOK = "reviewer_will_end"
# Backend (anki.hooks) hook — fires on EVERY col.add_note, incl. AnkiConnect's addNote — that
# lets the integration gateway auto-generate externally-clipped cards (Feature B).
_NOTE_ADD_HOOK = "note_will_be_added"

# Omnia-branded label + hover tip shared by every "generate" entry point (browser / sidebar
# context menus) so the action is unmistakably this add-on's, not another's generic "generate".
_GEN_LABEL = Text("✨ Omnia · Generate Smart Fields", "✨ Omnia · Tạo field thông minh")
_GEN_TIP = Text(
    "[Omnia] Generate AI fields (text · image · audio) for the selected notes",
    "[Omnia] Tạo field AI (văn bản · hình ảnh · âm thanh) cho các note đã chọn",
)


def _branded_gen_action(menu: Any, label: str = _GEN_LABEL, tip: str = _GEN_TIP) -> Any:
    """A QAction carrying the Omnia label + a hover tooltip, with menu tooltips made visible."""
    from aqt.qt import QAction

    action = QAction(tr(label), menu)
    action.setToolTip(tr(tip))
    action.setStatusTip(tr(tip))
    menu.setToolTipsVisible(True)  # QMenu hides action tooltips unless this is on
    return action


@register("smart_notes")
class SmartNotesPlugin(FeaturePlugin):
    """AI generation of note fields + audio, driven from the Browser, sidebar, and editor."""

    name = "Smart Notes"
    description = Text(
        "Generate note fields (text/image) and audio (TTS) with an AI provider.",
        "Tạo nội dung field của note (văn bản/hình ảnh) và âm thanh (TTS) bằng một nhà "
        "cung cấp AI.",
    )
    group = "AI"
    tooltip = Text(
        "**What it is**\n"
        "- AI that fills in your notes: you add the word, it writes the rest, using "
        "the AI provider you set up.\n"
        "\n"
        "**What it does on your cards**\n"
        "- Per note type, a base field is the input; every other field gets its own "
        "prompt and type: text, image or audio.\n"
        "- A field that already holds text is skipped unless it is set to "
        "Overwrite.\n"
        "- Run it from the editor's ✨ button, a field's right-click menu, or the "
        "Browser (right-click, or a deck or note type in its sidebar).\n"
        "\n"
        "**Example**\n"
        "- Add a note with Word = “meticulous”: Smart Notes writes its Meaning, an "
        "Example sentence and an Audio clip of the word.\n"
        "\n"
        "**Tips**\n"
        "- Each generation is a request to your provider and may cost money.",
        "**Đây là gì**\n"
        "- AI điền note giúp bạn: bạn thêm từ, nó viết phần còn lại, dùng nhà cung cấp AI "
        "bạn đã thiết lập.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Với mỗi note type, một field gốc là đầu vào; mỗi field còn lại có prompt và kiểu "
        "riêng: văn bản, hình ảnh hoặc âm thanh.\n"
        "- Field đã có nội dung sẽ được bỏ qua, trừ khi bật Ghi đè cho field đó.\n"
        "- Chạy từ nút ✨ trong trình soạn thảo, menu chuột phải của một field, hoặc trong "
        "Browser (chuột phải, hoặc chọn một deck hay note type ở thanh bên).\n"
        "\n"
        "**Ví dụ**\n"
        "- Thêm một note có Word = “meticulous”: Smart Notes viết Meaning, một câu Example "
        "và một đoạn Audio đọc từ đó.\n"
        "\n"
        "**Mẹo**\n"
        "- Mỗi lần tạo là một yêu cầu gửi tới nhà cung cấp của bạn và có thể tốn tiền.",
    )
    usage = Text(
        "In its window, pick a note type and give each field a prompt; then press ✨ in "
        "the editor or batch from Browse.",
        "Trong cửa sổ của nó, chọn note type và đặt prompt cho từng field; rồi nhấn ✨ "
        "trong trình soạn thảo hoặc chạy từ Browse.",
    )
    guide = "smart-notes"
    order = 50
    config_model = SmartNotesSettings
    # What a field left on "(inherit)" reaches, chosen under AI settings → Per feature
    # (ADR-034). A field that pins its own provider keeps it. Sound has no entry: an inherited
    # voice is the per-language Auto-detect map.
    ai_needs = (
        AINeed(
            "text",
            Text(
                "Writes the text fields left on “(inherit)”, and runs language detection, "
                "✨ Auto-prompt and ✦ Improve.",
                "Viết các field văn bản để ở “(kế thừa)”, và chạy nhận diện ngôn ngữ, "
                "✨ Auto-prompt và ✦ Improve.",
            ),
        ),
        AINeed(
            "image",
            Text(
                "Draws the image fields left on “(inherit)”.",
                "Vẽ các field hình ảnh để ở “(kế thừa)”.",
            ),
        ),
    )

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        self._service: Optional[GenerationService] = None
        self._review: Optional[ReviewTimeEvaluator] = None
        self._gateway: Optional[IntegrationGateway] = None
        self._store: Optional[SmartNotesStore] = None
        self._user_tools: Optional[UserToolLoader] = None
        self._regen: Optional[RegenerationService] = None
        self._refresher: Optional[ReviewEditRefresher] = None

    def on_enable(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        self._load_user_tools()
        self._service = GenerationService(ctx.providers)
        # Rules persist in the collection (synced), read fresh each card via self._settings.
        self._store = SmartNotesStore()
        # ONE set of per-note locks, shared by the two review-time writers, so pre-generation
        # and the review-edit refresh never generate the same note at once.
        locks = NoteLocks()
        self._review = ReviewTimeEvaluator(self._service, self._settings, locks)
        self._gateway = IntegrationGateway(self._service, self._settings)
        # Offer regeneration to whoever asks for it BY NAME (the clippers, via word_lookup).
        # Publishing it here and revoking it in on_disable is the whole mechanism behind
        # "turning Smart Notes off leaves search working but makes generation unavailable":
        # a consumer holds no import of this plugin, only a name that stops resolving.
        self._regen = RegenerationService(self._settings, self._service)
        services.provide(REGENERATION_SERVICE, self._regen)
        self._refresher = ReviewEditRefresher(self._regen, self._settings, locks)
        # Published for as long as the feature is on, not just while a batch runs: a reader
        # polls it, and one that has to cope with the name appearing and disappearing under it
        # would need to re-look-up on every tick. An idle tracker answers "nothing running",
        # which is the same thing said without the race.
        services.provide(progress_service(self.id), _BATCH_PROGRESS)
        anki_compat.subscribe_hook(_BROWSER_HOOK, self._on_browser_menu)
        anki_compat.subscribe_hook(_SIDEBAR_HOOK, self._on_sidebar_menu)
        anki_compat.subscribe_hook(_EDITOR_HOOK, self._on_editor_buttons)
        anki_compat.subscribe_hook(_EDITOR_MENU_HOOK, self._on_editor_context_menu)
        anki_compat.subscribe_hook(_REVIEW_HOOK, self._on_review_question)
        anki_compat.subscribe_hook(_ANSWER_HOOK, self._refresher.on_card_answered)
        anki_compat.subscribe_hook(_REVIEW_END_HOOK, self._refresher.on_review_end)
        anki_compat.subscribe_anki_hook(
            _NOTE_ADD_HOOK, self._gateway.on_note_will_be_added
        )

    def on_disable(self, ctx: PluginContext) -> None:
        # FIRST, before anything is torn down. A batch whose write-back is waiting for the
        # reviewer to close is holding generated fields that cost real provider money, and this
        # runs on profile close — which Anki fires BEFORE it closes the collection
        # (`AnkiQt.unloadProfile`), so there is still somewhere to put them. Waiting for a
        # reviewer is a courtesy; throwing the work away because the user quit is not.
        flush_pending_writes()
        services.revoke(REGENERATION_SERVICE)
        services.revoke(progress_service(self.id))
        anki_compat.unsubscribe_hook(_BROWSER_HOOK, self._on_browser_menu)
        anki_compat.unsubscribe_hook(_SIDEBAR_HOOK, self._on_sidebar_menu)
        anki_compat.unsubscribe_hook(_EDITOR_HOOK, self._on_editor_buttons)
        anki_compat.unsubscribe_hook(_EDITOR_MENU_HOOK, self._on_editor_context_menu)
        anki_compat.unsubscribe_hook(_REVIEW_HOOK, self._on_review_question)
        if self._refresher is not None:
            anki_compat.unsubscribe_hook(_ANSWER_HOOK, self._refresher.on_card_answered)
            anki_compat.unsubscribe_hook(
                _REVIEW_END_HOOK, self._refresher.on_review_end
            )
            # Disarms the settle/retry timers and any follow-up already armed this session.
            self._refresher.teardown()
        if self._gateway is not None:
            # Neutralize any QTimer.singleShot closures armed before disable so a leftover batch
            # queued this session can't fire after a disable → re-enable.
            self._gateway.teardown()
            anki_compat.unsubscribe_anki_hook(
                _NOTE_ADD_HOOK, self._gateway.on_note_will_be_added
            )
        if self._user_tools is not None:
            # A disabled feature must leave no trace: its user-authored tools stop being
            # offered by the picker and stop resolving in a chain (the pipeline degrades the
            # name to `unknown_tool`, exactly as on a device that never had the file).
            self._user_tools.unload_all()
        self._ctx = None
        self._service = None
        self._review = None
        self._gateway = None
        self._store = None
        self._user_tools = None
        self._regen = None
        self._refresher = None

    def _load_user_tools(self) -> None:
        """Import every ``user_files/tools/*.py`` so its ``@register_tool`` runs.

        Real Python the user authored through the Tools tab (see
        :mod:`omnia.plugins.smart_notes.engine.tools.user_tools` for what that means and why it
        is acceptable). The loader isolates each file, so a broken one is logged and skipped;
        this guard is the outer belt — nothing about optional user tools may stop the feature
        from enabling.
        """
        from omnia import addon_user_files_dir

        try:
            self._user_tools = UserToolLoader(
                UserToolStore(addon_user_files_dir() / "tools")
            )
            loads = self._user_tools.load_all()
        except Exception:  # boundary: never block enabling on the tools folder
            logger.exception("smart_notes: could not load user-authored tools")
            return
        if not loads:
            return  # the common case: no user tools, nothing worth a line in the log
        failed = [load.slug for load in loads if not load.ok]
        logger.info(
            "smart_notes: loaded %d user tool(s)%s",
            sum(1 for load in loads if load.ok),
            f", skipped {failed}" if failed else "",
        )

    # --- bespoke settings dialog -----------------------------------------------------
    def custom_config_dialog(self, repo: Any, parent: Any) -> Optional[Any]:
        # The per-note-type field table (base field + per-field generation config + ✨ auto-smart).
        from omnia.gui.smart_notes.dialogs import SmartNotesDialog

        return SmartNotesDialog(repo, parent)

    # --- Browser selection batch -----------------------------------------------------
    def _on_browser_menu(self, browser: Any, menu: Any) -> None:
        action = _branded_gen_action(menu)
        action.triggered.connect(lambda: self._generate_for_browser(browser))
        menu.addSeparator()
        menu.addAction(action)

    def _generate_for_browser(self, browser: Any) -> None:
        from aqt.utils import tooltip

        if not self._settings().note_types:
            tooltip(
                t(
                    "Omnia: configure smart_notes for a note type first (Tools → Omnia).",
                    "Omnia: hãy thiết lập smart_notes cho một note type trước (Tools → Omnia).",
                )
            )
            return
        _release_browser_editor(
            browser, lambda: self._run_batch(list(browser.selectedNotes()))
        )

    # --- deck / note-type sidebar batch ----------------------------------------------
    def _on_sidebar_menu(
        self, _tree_view: Any, menu: Any, sidebar_item: Any, *_a: Any
    ) -> None:
        # Anki fires this hook as (tree_view, menu, sidebar_item, index); accept the trailing
        # args defensively so a signature tweak across versions can't break the menu.
        note_ids = _sidebar_note_ids(sidebar_item)
        if note_ids is None:
            return  # not a deck/note-type node
        action = _branded_gen_action(menu)
        browser = getattr(_tree_view, "browser", None)
        action.triggered.connect(
            lambda: _release_browser_editor(browser, lambda: self._run_batch(note_ids))
        )
        menu.addSeparator()
        menu.addAction(action)

    def _run_batch(self, note_ids: list[int]) -> None:
        from aqt.utils import tooltip

        service = self._service
        settings = self._settings()
        if service is None or not settings.note_types or not note_ids:
            tooltip(
                t(
                    "Omnia: no smart_notes config for the selection.",
                    "Omnia: không có thiết lập smart_notes cho phần đã chọn.",
                )
            )
            return
        if _BATCH_PROGRESS.active:
            # One at a time. Two batches would share one tracker, so the bar would report
            # whichever started last while both spent the provider budget.
            tooltip(
                t(
                    "Omnia: a batch is already running.",
                    "Omnia: đang có một lượt chạy hàng loạt.",
                )
            )
            return
        BatchGenerator(service, settings).run(
            [int(nid) for nid in note_ids],
            self._on_batch_done,
            surface=surface_for(
                background=settings.batch_in_background, tracker=_BATCH_PROGRESS
            ),
        )

    @staticmethod
    def _on_batch_done(summary: BatchSummary) -> None:
        from aqt.utils import tooltip

        tooltip(f"Omnia: {summary.message()}")

    # --- editor button ---------------------------------------------------------------
    def _on_editor_buttons(self, buttons: list[Any], editor: Any) -> None:
        add_generate_button(buttons, editor, self._generate_for_editor)

    def _generate_for_editor(self, editor: Any) -> None:
        from aqt.utils import tooltip

        note = getattr(editor, "note", None)
        config = self._config_for_note(note)
        if note is None or config is None or not config.generatable_fields():
            tooltip(
                t(
                    "Omnia: open a note with smart_notes configured (Tools → Omnia).",
                    "Omnia: hãy mở một note đã thiết lập smart_notes (Tools → Omnia).",
                )
            )
            return
        set_button_enabled(editor, False)
        self._generate_into_note(editor, note, config)

    def _generate_into_note(self, editor: Any, note: Any, config: Any) -> None:
        """Generate ``config``'s fields for ``note`` off-thread, then write + reload the editor."""
        service = self._service
        assert service is not None
        settings = self._settings()
        fields = {name: note[name] for name in note.keys()}  # noqa: SIM118
        nid = int(getattr(note, "id", 0))
        # A single-field request ("Generate this field") judges only that field, so it may add
        # status tags but never clear them while another field is still empty and failed.
        full = self._config_for_note(note) or config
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
            on_success=lambda outcome: self._apply_to_editor(
                editor, note, outcome[0], materialize_once, writer, outcome[1]
            ),
            on_failure=lambda exc: self._on_editor_error(editor, exc),
            label=t("Omnia: generating…", "Omnia: đang tạo…"),
        )

    def _apply_to_editor(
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

    def _on_editor_error(self, editor: Any, exc: Exception) -> None:
        from aqt.utils import showWarning

        set_button_enabled(editor, True)
        showWarning(
            t(
                "Omnia smart_notes generation failed:\n{error}",
                "Omnia: smart_notes tạo không thành công:\n{error}",
                error=exc,
            )
        )

    # --- editor field right-click menu -----------------------------------------------
    def _on_editor_context_menu(self, editor_webview: Any, menu: Any) -> None:
        from omnia.plugins.smart_notes.integration.editing.field_menu import (
            build_field_menu,
        )

        editor = getattr(editor_webview, "editor", editor_webview)
        build_field_menu(self._ctx, editor, menu, self._generate_field)

    def _generate_field(self, editor: Any, field: str) -> None:
        """Generate just ``field`` for the editor's note, on demand (even if disabled)."""
        from aqt.utils import tooltip

        from omnia.plugins.smart_notes.integration.editing.field_menu import (
            single_field_config,
        )

        note = getattr(editor, "note", None)
        config = self._config_for_note(note)
        one = single_field_config(config, field) if config else None
        if one is None:
            tooltip(
                t(
                    "Omnia: no smart_notes config targets this field.",
                    "Omnia: không có thiết lập smart_notes nào cho field này.",
                )
            )
            return
        self._generate_into_note(editor, note, one)

    # --- review-time pre-generation --------------------------------------------------
    def _on_review_question(self, card: Any) -> None:
        # Read ONCE for both features: each read parses the whole synced settings blob, and
        # this runs on every card shown.
        settings = self._settings()
        # The refresher snapshots FIRST, so the note it records is the one the user sees —
        # never one review pre-generation has already started changing.
        if self._refresher is not None:
            self._refresher.on_question_shown(card, settings)
        if self._review is not None:
            self._review.on_card_shown(card, settings)

    # --- shared helpers --------------------------------------------------------------
    def _settings(self) -> Any:
        # Per-note-type rules live in the collection (synced); read fresh on each access.
        return self._store.load() if self._store else None

    def _config_for_note(self, note: Any) -> Any:
        """Return the note's note-type smart-notes config, or None."""
        settings = self._settings()
        if note is None or settings is None:
            return None
        return settings.note_type_config(_note_type_name(note))

    @staticmethod
    def _reload_editor(editor: Any) -> None:
        """Refresh the editor view across Anki versions (``loadNote`` / ``loadNoteKeepingFocus``)."""
        for attr in ("loadNoteKeepingFocus", "loadNote"):
            reload_view = getattr(editor, attr, None)
            if callable(reload_view):
                reload_view()
                return


def _sidebar_note_ids(sidebar_item: Any) -> Optional[list[int]]:
    """Return the note ids under a deck/note-type sidebar node, or None for other nodes.

    Anki's ``browser_sidebar_will_show_context_menu`` passes the clicked ``SidebarItem``; a
    deck node carries a ``full_name`` (search by ``deck:``) and a note-type node a ``name``
    (search by ``note:``). Any other node type isn't a batch target.
    """
    item_type = getattr(sidebar_item, "item_type", None)
    name = str(getattr(item_type, "name", "")).upper()
    if "NOTETYPE" in name:
        term = anki_compat.escape_search_term(str(getattr(sidebar_item, "name", "")))
        query = f'note:"{term}"'
    elif "DECK" in name:
        deck_name = getattr(
            sidebar_item, "full_name", getattr(sidebar_item, "name", "")
        )
        query = f'deck:"{anki_compat.escape_search_term(str(deck_name))}"'
    else:
        return None
    return anki_compat.find_card_note_ids(query)


def _note_type_name(note: Any) -> str:
    """Return the note's note-type name across Anki versions (``note_type`` / ``model``)."""
    for attr in ("note_type", "model"):
        getter = getattr(note, attr, None)
        if callable(getter):
            data = getter()
            if isinstance(data, dict):
                return str(data.get("name", ""))
    return ""
