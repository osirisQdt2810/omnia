"""Smart Notes feature: generate note fields (text/image) and audio via an AI provider.

Config is PER NOTE TYPE: each note type designates one BASE (input) field that is never
generated, and every other field has a per-field generation config (type + prompt template
referencing the base and other fields). Entry points share one generation core — a Browser
context-menu action, a deck/note-type sidebar batch, an editor ✨ button, a per-field
right-click menu, and optional review-time pre-generation — all running through
:meth:`GenerationService.generate_note` so chained fields, skip rules, and Markdown conversion
apply uniformly. Network runs off the Qt main thread via the threading seam; results are
written back to notes + media on the main thread. The pure logic lives in the ``engine`` /
``authoring`` subpackages and the tools in ``toolbox``; the Anki glue is this module,
``generation`` (every entry point, and what a run writes onto notes), ``clippers`` and
``transfer``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import (
    AUTO_VOICES,
    AIChoice,
    AINeed,
    ModelPlace,
)
from omnia.core.language.i18n import Text
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.progress import progress_service
from omnia.plugins.intelligence.smart_notes.clippers.gateway import IntegrationGateway
from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings
from omnia.plugins.intelligence.smart_notes.engine import GenerationService
from omnia.plugins.intelligence.smart_notes.engine.models import ModelPins
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    UserToolLoader,
    UserToolStore,
)
from omnia.plugins.intelligence.smart_notes.generation import (
    ReviewEditRefresher,
    ReviewTimeEvaluator,
)
from omnia.plugins.intelligence.smart_notes.generation.batch import flush_pending_writes
from omnia.plugins.intelligence.smart_notes.generation.browser_batch import (
    BATCH_PROGRESS,
    BrowserBatch,
)
from omnia.plugins.intelligence.smart_notes.generation.derived import (
    DERIVED_REFRESH_SERVICE,
    DerivedFieldRefresher,
)
from omnia.plugins.intelligence.smart_notes.generation.editor import (
    EditorGeneration,
)
from omnia.plugins.intelligence.smart_notes.generation.records import SmartNotesStore
from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    NoteLocks,
)
from omnia.plugins.intelligence.smart_notes.generation.regen import (
    REGENERATION_SERVICE,
    RegenerationService,
)
from omnia.plugins.intelligence.smart_notes.generation.rerun import (
    RerunJobRunner,
    RerunJobStore,
    RerunMenu,
)

logger = get_logger("smart_notes")

# How long after Smart Notes starts a regeneration job a restart interrupted is picked up again:
# long enough for the profile, the main window and the sync-on-open to settle first.
_RESUME_MS = 15_000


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
    # What a field left on "(inherit)" reaches, chosen in its page's Model section
    # (ADR-034). A field that pins its own provider keeps it. A sound field left on "(inherit)"
    # with no voice of its own speaks with the Sound choice, which may be the per-language
    # Auto-detect map (and is, until the learner picks: :meth:`legacy_ai_choices`).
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
        AINeed(
            "tts",
            Text(
                "Speaks the sound fields left on “(inherit)” with no voice of their own.",
                "Đọc các field âm thanh để ở “(kế thừa)” và không có giọng riêng.",
            ),
        ),
    )

    @classmethod
    def legacy_ai_choices(
        cls, section: Mapping[str, Any], active: Mapping[str, str]
    ) -> dict[str, AIChoice]:
        """Sound: Omnia's default with the Auto-detect voice, what a sound field on "(inherit)"
        spoke with before it had a choice.

        Translated on read, never written (ADR-024): a Sound choice the learner stores, Omnia's
        default included, outranks it.
        """
        return {"tts": AIChoice(voice=AUTO_VOICES)}

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        self._service: Optional[GenerationService] = None
        self._review: Optional[ReviewTimeEvaluator] = None
        self._gateway: Optional[IntegrationGateway] = None
        self._store: Optional[SmartNotesStore] = None
        self._user_tools: Optional[UserToolLoader] = None
        self._regen: Optional[RegenerationService] = None
        self._refresher: Optional[ReviewEditRefresher] = None
        self._derived: Optional[DerivedFieldRefresher] = None
        self._rerun: Optional[RerunJobRunner] = None
        self._rerun_menu: Optional[RerunMenu] = None
        # The Browser's batch and the editor's in-place generation, reading this enable's
        # service and the settings as they are when they run.
        self._browser = BrowserBatch(lambda: self._service, lambda: self._settings())
        self._editor = EditorGeneration(
            lambda: self._service, lambda: self._settings(), lambda: self._ctx
        )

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
        services.provide(progress_service(self.id), BATCH_PROGRESS)
        # Asked for by name after a sample update (the Sample Library), to work the derived
        # fields of the notes already there out again.
        self._derived = DerivedFieldRefresher(
            self._settings, self._service, BATCH_PROGRESS
        )
        services.provide(DERIVED_REFRESH_SERVICE, self._derived)
        # The resumable "Regenerate fields…" job: its own Browser actions, and a resume of a
        # job a restart interrupted, once the profile has settled.
        from omnia import addon_user_files_dir

        self._rerun = RerunJobRunner(
            lambda: self._service,
            self._settings,
            RerunJobStore(addon_user_files_dir() / "smart_notes"),
            BATCH_PROGRESS,
        )
        self._rerun_menu = RerunMenu(self._rerun, self._settings)
        anki_compat.subscribe_hook(_BROWSER_HOOK, self._rerun_menu.on_browser_menu)
        anki_compat.subscribe_hook(_SIDEBAR_HOOK, self._rerun_menu.on_sidebar_menu)
        anki_compat.single_shot(_RESUME_MS, self._rerun.resume)
        anki_compat.subscribe_hook(_BROWSER_HOOK, self._browser.on_browser_menu)
        anki_compat.subscribe_hook(_SIDEBAR_HOOK, self._browser.on_sidebar_menu)
        anki_compat.subscribe_hook(_EDITOR_HOOK, self._editor.on_editor_buttons)
        anki_compat.subscribe_hook(
            _EDITOR_MENU_HOOK, self._editor.on_editor_context_menu
        )
        anki_compat.subscribe_hook(_REVIEW_HOOK, self._on_review_question)
        anki_compat.subscribe_hook(_ANSWER_HOOK, self._refresher.on_card_answered)
        anki_compat.subscribe_hook(_REVIEW_END_HOOK, self._refresher.on_review_end)
        anki_compat.subscribe_anki_hook(
            _NOTE_ADD_HOOK, self._gateway.on_note_will_be_added
        )

    def on_disable(self, ctx: PluginContext) -> None:
        # FIRST of all: a background batch (``batch_in_background``) is invisible — no modal
        # dialog, nothing polling Anki's own want_cancel — so with no cancel of its own it runs
        # every remaining cohort to the end, each one a provider round trip. Anki does not
        # unload the collection until every op on its no-collection executor has returned
        # (`AnkiQt.unloadProfile` outlives this hook; ``concurrent.futures.thread`` joins that
        # executor's workers at interpreter exit), so a clip-triggered batch left running can
        # hold Anki open for as long as the provider takes, not just this cohort. Cancelling
        # only ASKS: the cohort already in flight still runs to its end (see
        # ``BatchGenerator._generate``) and whatever it committed is kept; only the cohorts not
        # yet started are dropped — the same bound a user's own Cancel click gets.
        BATCH_PROGRESS.cancel()
        # A batch whose write-back is waiting for the reviewer to close is holding generated
        # fields that cost real provider money, and this runs on profile close — which Anki
        # fires BEFORE it closes the collection (`AnkiQt.unloadProfile`), so there is still
        # somewhere to put them. Waiting for a reviewer is a courtesy; throwing the work away
        # because the user quit is not.
        flush_pending_writes()
        services.revoke(REGENERATION_SERVICE)
        services.revoke(progress_service(self.id))
        services.revoke(DERIVED_REFRESH_SERVICE)
        if self._derived is not None:
            self._derived.teardown()
        if self._rerun is not None:
            self._rerun.teardown()
        if self._rerun_menu is not None:
            anki_compat.unsubscribe_hook(
                _BROWSER_HOOK, self._rerun_menu.on_browser_menu
            )
            anki_compat.unsubscribe_hook(
                _SIDEBAR_HOOK, self._rerun_menu.on_sidebar_menu
            )
        anki_compat.unsubscribe_hook(_BROWSER_HOOK, self._browser.on_browser_menu)
        anki_compat.unsubscribe_hook(_SIDEBAR_HOOK, self._browser.on_sidebar_menu)
        anki_compat.unsubscribe_hook(_EDITOR_HOOK, self._editor.on_editor_buttons)
        anki_compat.unsubscribe_hook(
            _EDITOR_MENU_HOOK, self._editor.on_editor_context_menu
        )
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
        :mod:`omnia.plugins.intelligence.smart_notes.toolbox.user` for what that means and why it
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
        from omnia.gui.intelligence.smart_notes.dialog import SmartNotesDialog

        return SmartNotesDialog(repo, parent)

    # --- the models its fields pin ----------------------------------------------------
    def model_places(self, repo: Any) -> list[ModelPlace]:
        """Its fields that pin a provider's model (``ModelPins``): kept in the collection,
        not in its config section, so the default reading finds none of them."""
        return ModelPins(SmartNotesStore().load(), self.id).places()

    def without_model(self, repo: Any, place: ModelPlace) -> None:
        """Clear ``place``'s pin in the collection: the field follows Smart Notes' choice."""
        store = SmartNotesStore()
        store.save(ModelPins(store.load(), self.id).without(place))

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
