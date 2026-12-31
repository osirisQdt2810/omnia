"""Phrase Check: what is wrong with this sentence, and what a fluent speaker would write.

The clippers already answer "is this word in my collection?". This answers the question that comes
just before it — the user is reading or writing something and is not sure the sentence is right.

What comes back is a LIST of small fixes, each with its own reason behind a button, and then the
whole phrase rewritten with the changes marked. That shape is the feature: "your sentence should
be X" teaches nothing, and one paragraph explaining six unrelated problems is read by nobody.

Two registers, because the same sentence is wrong in different ways depending on whether it is
being said or written — "I ain't got none" is a mistake in an essay and ordinary in conversation,
and a corrector with one standard is wrong half the time with total confidence.

Answers are remembered, because the panel is transient by design: click away and it is gone, and
without a cache coming back costs another request, another wait, and can come back DIFFERENT,
which reads as the tool being unreliable rather than as sampling.

**It has no reviewer surface of its own.** It is reached four ways, all through the one checker
it builds per call (:meth:`PhraseCheckPlugin._checker`: the settings, the model and the cache),
so a sentence gets the same answer wherever it was asked:

* from a selection in a browser or on the desktop, through the same loopback service
  ``word_lookup`` already runs — one socket, one place a clipper has to be told about;
* from the test panel in its own pane;
* on note types: rules (note type · source field → dest field) that the Browser's
  "Fix phrases…" runs on the selected notes;
* as Smart Notes' "Phrase fix" tool, while "Use as a Smart Notes tool" is on.

Its parts: :mod:`.checking` (the checker and its cache), :mod:`.wording` (pure: the prompt, the
correction read back, the payload a clipper renders), :mod:`.saving` (the saved card, pure, and
putting it into the collection), :mod:`.fixing` (pure: the rules, what a rule writes, the Smart
Notes tool), :mod:`.batch` (the Browser's "Fix phrases…"), :mod:`.config` (the settings model).
This module is the plugin and the services it publishes.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

# Aliased: ``services`` alone would read as a part of this plugin.
from omnia.core.components import services as core_services
from omnia.core.components.config.fields import ConfigField
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.answers import AnswerCache, AnswerFile
from omnia.core.intelligence.providers.presets import AIChoice, AINeed
from omnia.core.language.i18n import Text
from omnia.core.language.names import LANGUAGE_NAMES
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.plugins.intelligence.phrase_check.batch import (
    FixPhrasesAction,
    FixPhrasesMenu,
    FixRun,
)
from omnia.plugins.intelligence.phrase_check.checking.cache import STORE_FILENAME
from omnia.plugins.intelligence.phrase_check.checking.checker import (
    PhraseChecker,
    PhraseCheckError,
)
from omnia.plugins.intelligence.phrase_check.config import PhraseCheckSettings
from omnia.plugins.intelligence.phrase_check.fixing import (
    TOOL_SERVICE,
    PhraseFixTool,
    RuleBook,
)
from omnia.plugins.intelligence.phrase_check.saving import library
from omnia.plugins.intelligence.phrase_check.wording.correction import (
    DEFAULT_FIXES_SHOWN,
    MAX_FIXES_SHOWN,
    MODES,
    WRITTEN,
    Correction,
)
from omnia.plugins.intelligence.phrase_check.wording.payload import as_payload

logger = get_logger("phrase_check")

#: The name the core service registry publishes this under. A clipper reaches it through
#: ``word_lookup``'s socket, and ``word_lookup`` finds it here by NAME rather than by importing
#: this module — plugins never import each other (ADR-019).
CHECK_SERVICE = "phrase_check.check"

#: Saving one as a note. A second name rather than a flag on the first: they are different
#: operations with different failure modes — one spends money and touches nothing, the other
#: spends nothing and writes to the collection — and a clipper that can do one is not thereby
#: entitled to do the other.
SAVE_SERVICE = "phrase_check.save"

# Its line on the settings overview (``status_summary``).
_SUMMARY_CORRECTS = Text(
    "Corrects into {target}, explains in {explain}",
    "Sửa sang {target}, giải thích bằng {explain}",
)

#: Settings its pane no longer offers. ``model`` is chosen in the "Model" row; the deck and the
#: note type a fixed phrase is saved to are each clipper's own now, on the Clippers page. All
#: three stay on the model, so an older build still finds them, and the two save settings are
#: still read: as where a clipper whose own are empty saves (an older one names none).
_NOT_ON_THE_PANE = frozenset({"model", "save_deck", "save_note_type"})


@register("phrase_check")
class PhraseCheckPlugin(FeaturePlugin):
    """Corrects a phrase a clipper sent, and explains every change."""

    name = "Phrase Check"
    description = Text(
        "Check a phrase for grammar, word choice and how natural it sounds.",
        "Kiểm tra một cụm từ về ngữ pháp, cách chọn từ và độ tự nhiên.",
    )
    group = "AI"
    tooltip = Text(
        "**What it is**\n"
        "- A grammar and naturalness check for a phrase you select in a browser or "
        "on the desktop, through the Omnia clippers, and for the sentences in your "
        "notes.\n"
        "\n"
        "**What it does**\n"
        "- Select a phrase and press the green wand: each change is its own card, "
        "with its reason behind **Why?**; **Copy** takes the corrected phrase.\n"
        "- Rules on note types: in the Browser, **Fix phrases…** writes each "
        "selected note's fixed sentence into another field. It can also be a Smart "
        "Notes tool.\n"
        "- Spoken or written: you choose, because a sentence can be fine in one and "
        "wrong in the other.\n"
        "- Flags sentences that are grammatical but that no fluent speaker would "
        "say. Answers are remembered.\n"
        "\n"
        "**Example**\n"
        "- “I ain't got none” is a mistake in an essay but ordinary in "
        "conversation.\n"
        "\n"
        "**Tips**\n"
        "- Uses Omnia's LLM provider. Checking a phrase changes nothing; **Save to "
        "Anki** adds a note to the deck set for that clipper on the Clippers page, "
        "creating that deck and its note type the first time.",
        "**Đây là gì**\n"
        "- Kiểm tra ngữ pháp và độ tự nhiên của một cụm từ bạn chọn trên trình duyệt "
        "hoặc trên máy tính, qua các clipper của Omnia, và của các câu trong note.\n"
        "\n"
        "**Tác dụng**\n"
        "- Chọn một cụm từ rồi bấm cây đũa phép màu xanh: mỗi chỗ sửa là một thẻ riêng, "
        "lý do nằm sau nút **Why?**; **Copy** sao chép cụm từ đã sửa.\n"
        "- Quy tắc theo note type: trong Browser, **Fix phrases…** ghi câu đã sửa của "
        "mỗi note đang chọn vào một field khác. Nó cũng có thể là một công cụ của Smart "
        "Notes.\n"
        "- Văn nói hay văn viết: bạn chọn, vì một câu có thể ổn ở kiểu này mà sai ở kiểu "
        "kia.\n"
        "- Đánh dấu những câu đúng ngữ pháp nhưng người bản ngữ không ai nói vậy. Kết quả "
        "được ghi nhớ.\n"
        "\n"
        "**Ví dụ**\n"
        "- “I ain't got none” là lỗi trong bài luận nhưng bình thường khi nói chuyện.\n"
        "\n"
        "**Mẹo**\n"
        "- Dùng nhà cung cấp LLM của Omnia. Kiểm tra một cụm từ không thay đổi gì; "
        "**Save to Anki** thêm một note vào deck đặt cho clipper đó trên trang Clipper, "
        "tạo deck và note type đó ở lần đầu.",
    )
    usage = Text(
        "Set up a text model in AI → Settings, then select a phrase and click a "
        "clipper's green wand to check it.",
        "Thiết lập model văn bản trong AI → Cài đặt, rồi bôi đen một cụm từ và nhấn cây "
        "đũa thần xanh của clipper.",
    )
    guide = "phrase-check"
    order = 60
    config_model = PhraseCheckSettings
    # Its provider and model are chosen on its form, as its "Model" row after the two
    # languages (ADR-034). A correction is short and frequent, which is why a learner may want
    # a cheaper or stronger model here than the rest of Omnia uses.
    ai_needs = (
        AINeed(
            "text",
            Text(
                "Corrects the phrase and explains each fix.",
                "Sửa cụm từ và giải thích từng chỗ sửa.",
            ),
            after="language",
        ),
    )

    def __init__(self) -> None:
        self._ctx: Optional[PluginContext] = None
        self._menu = FixPhrasesMenu(self._fix_phrases)

    @classmethod
    def legacy_ai_choices(
        cls, section: Mapping[str, Any], active: Mapping[str, str]
    ) -> dict[str, AIChoice]:
        """Its own ``model`` setting, from before presets: that model on Omnia's provider.

        It always meant "this model id, on whichever provider Omnia is set to", so that is
        what it translates to; empty meant Omnia's model, which is no choice at all.
        """
        model = str(section.get("model") or "").strip()
        return {"text": AIChoice(str(active.get("text", "")), model)} if model else {}

    def config_schema(self, repo: Any = None) -> list[ConfigField]:
        """The declared fields, without those set elsewhere now (``_NOT_ON_THE_PANE``).

        ``model`` stays on the settings model, so an older build still finds it, and is read as
        this feature's first text choice (:meth:`legacy_ai_choices`); the save deck and note
        type are each clipper's own, on the Clippers page. Offering any of them here too would
        be two controls for one decision, free to disagree.
        """
        return [
            field
            for field in super().config_schema(repo)
            if field.key not in _NOT_ON_THE_PANE
        ]

    def status_summary(
        self,
        values: Mapping[str, Any],
        *,
        describe_shortcut: Callable[[str], str] = str,
    ) -> str:
        """Its two languages, on the settings overview (each clipper saves where it is set to)."""
        settings = PhraseCheckSettings.parse_obj(values)
        return _SUMMARY_CORRECTS.format(
            target=settings.target_language, explain=settings.language
        )

    def on_enable(self, ctx: PluginContext) -> None:
        self._ctx = ctx
        # Published by NAME through the core registry rather than imported (ADR-019): word_lookup
        # serves the clippers and calls this, and two plugins that import each other cannot be
        # switched off independently.
        core_services.provide(CHECK_SERVICE, self._check)
        core_services.provide(SAVE_SERVICE, self._save)
        self._menu.install()
        # Offered to Smart Notes only while its switch is on; a save of the switch re-applies
        # the plugin, which comes back through here.
        if getattr(self._settings(), "smart_notes_tool", False) is True:
            core_services.provide(
                TOOL_SERVICE, PhraseFixTool(self.correct, self._rules)
            )
        logger.info("phrase_check: ready")

    def on_disable(self, _ctx: PluginContext) -> None:
        core_services.revoke(CHECK_SERVICE)
        core_services.revoke(SAVE_SERVICE)
        core_services.revoke(TOOL_SERVICE)
        self._menu.uninstall()
        self._ctx = None

    def correct(self, text: str, mode: str = "", refresh: bool = False) -> Correction:
        """Check ``text`` with the settings as they are now: the clippers' checker.

        The same checker, settings and cache :meth:`_check` answers the clippers with (the test
        panel calls that service itself), for the Browser's "Fix phrases…" and the Smart Notes
        tool: one sentence gets one answer wherever it was asked.

        Args:
            text: The sentence or phrase.
            mode: ``spoken`` or ``written``; anything else is the configured "Check as".
            refresh: Ask the model again even when the answer is remembered.

        Raises:
            PhraseCheckError: With a sentence a person can act on.
        """
        settings = self._settings()
        return self._checker(settings).check(
            text, mode=self._mode(mode, settings), refresh=bool(refresh)
        )

    # --- what a clipper reaches ------------------------------------------------------------
    def _check(
        self, text: str, mode: str = "", refresh: bool = False
    ) -> dict[str, Any]:
        """Correct ``text`` and return it JSON-ready.

        The shape a clipper renders, built here rather than in the caller: the panel, the
        Explanation buttons and the bolded rewrite all read the same thing, and two of them
        deriving it separately is how they come to disagree.

        Raises:
            PhraseCheckError: With a sentence the clipper shows as-is.
        """
        settings = self._settings()
        checker = self._checker(settings)
        correction = checker.check(
            text, mode=self._mode(mode, settings), refresh=bool(refresh)
        )
        return as_payload(correction, shown=self._fixes_shown(settings))

    def _save(
        self,
        text: str,
        mode: str = "",
        col: Any = None,
        on_main: Optional[Callable[[Callable[[], Any]], Any]] = None,
        *,
        deck: str = "",
        note_type: str = "",
    ) -> dict[str, Any]:
        """Save the correction for ``text`` as a note, and say where it went.

        Two phases on two threads, and the split is the point.

        **Resolving** the correction happens on the calling (worker) thread, because it is
        usually a cache hit but NOT always — a changed model or language is a guaranteed miss,
        and so is an entry that aged out — and a miss is a synchronous call to an LLM. Doing
        that on the Qt main thread froze Anki for the length of it, and then `call_on_main`'s
        five-second patience expired and answered "nothing was saved" while the main thread went
        on to add the note regardless, so a second press added a duplicate.

        **Writing** happens through ``on_main``, because ``col`` may not be touched from a
        worker at all.

        The correction is looked up again rather than taken from the caller: the alternative is
        letting a clipper post whatever it likes into the collection, which is a different
        feature with a different risk.

        Args:
            text: The phrase, as it was checked.
            mode: The register it was checked in.
            col: The collection, when the caller has one. ``None`` reads it inside the write,
                on the thread that is about to use it — which is also what stops a stale handle
                surviving a profile switch.
            on_main: Marshals a callable onto the Qt main thread and waits. ``None`` writes
                inline, which is right headless and in tests.
            deck: The deck the clipper that asked saves to. Empty: this feature's own
                ``save_deck``, the setting from before each clipper had its own.
            note_type: The note type it saves as. Empty: this feature's ``save_note_type``.

        Raises:
            PhraseCheckError: With a sentence the clipper shows as-is.
        """
        settings = self._settings()
        checker = self._checker(settings)
        # Worker thread. May call the model.
        correction = checker.check(text, mode=self._mode(mode, settings), refresh=False)

        def write(abandoned: Any = None) -> Any:
            # `abandoned` is set when the caller stopped waiting for this closure. It cannot be
            # taken off Qt's queue, so it runs anyway — and writing THEN means the 503 the
            # caller already sent ("nothing was saved") becomes a lie about a note that exists,
            # which is what made the retry it invites produce a duplicate. Checked as late as
            # possible, immediately before the first write, so the window where it is true and
            # the note is still added is as small as this design allows.
            if abandoned is not None and abandoned.is_set():
                raise library.SaveError(
                    Text(
                        "Anki was busy for too long — nothing was saved. Try again.",
                        "Anki bận quá lâu — chưa lưu gì cả. Hãy thử lại.",
                    )
                )
            target = col
            if target is None:
                from omnia.core.system import anki_compat

                target = anki_compat.main_window().col
            return library.save_correction(
                target,
                correction,
                deck=deck
                or str(getattr(settings, "save_deck", library.DEFAULT_DECK) or ""),
                note_type=note_type
                or str(getattr(settings, "save_note_type", "") or ""),
            )

        try:
            saved = on_main(write) if on_main is not None else write()
        except library.SaveError as exc:
            # The pair travels on; the clipper's loopback reply reads its English (``str``).
            raise PhraseCheckError(*(exc.args or (str(exc),))) from exc
        return {
            "note_id": saved.note_id,
            "deck": saved.deck,
            "note_type": saved.note_type,
            "renamed": saved.renamed,
            "summary": saved.summary(),
        }

    # --- what the Browser reaches -------------------------------------------------------
    def _fix_phrases(self, browser: Any) -> None:
        """Run the rules on the Browser's selected notes ("Fix phrases…")."""
        FixPhrasesAction(FixRun(self._rules(), self.correct)).start(browser)

    def _rules(self) -> RuleBook:
        """The rules as stored now, read per call like every other setting."""
        return RuleBook(getattr(self._settings(), "rules", None))

    def _checker(self, settings: PhraseCheckSettings) -> PhraseChecker:
        ctx = self._ctx
        if ctx is None:
            raise PhraseCheckError(
                Text("Phrase Check is not running.", "Phrase Check chưa chạy.")
            )
        # A file under user_files/, NOT the config: a check runs on the HTTP worker thread and
        # col.db must not be written from one, the config blob is also rewritten by the settings
        # dialog, and the feature domain SYNCS -- five hundred cached corrections have no
        # business riding to AnkiWeb. See core/intelligence/answers/store.py.
        store = AnswerFile(ctx.paths.user_files_dir / STORE_FILENAME)
        return PhraseChecker(
            ctx.providers,
            AnswerCache(store.read, store.write),
            language=LANGUAGE_NAMES.name_of(getattr(settings, "language", "")),
            target_language=LANGUAGE_NAMES.name_of(
                getattr(settings, "target_language", "")
            ),
            # Read per request like the settings, so a choice changed in its "Model" row
            # applies to the next check.
            choice=ctx.providers.preset_choice("text"),
        )

    def _settings(self) -> PhraseCheckSettings:
        """Read settings PER REQUEST, so changing a language takes effect on the next check."""
        ctx = self._ctx
        if ctx is None:
            raise PhraseCheckError(
                Text("Phrase Check is not running.", "Phrase Check chưa chạy.")
            )
        try:
            current = ctx.config.feature_settings(self.id)
        except Exception:
            logger.exception("phrase_check: could not read the settings")
            current = None
        return (
            current
            if isinstance(current, PhraseCheckSettings)
            else PhraseCheckSettings()
        )

    @staticmethod
    def _fixes_shown(settings: PhraseCheckSettings) -> int:
        """How many fixes the panel should list, read defensively.

        ``getattr`` and a clamp, because this is read per request from a settings object that may
        have been stored by a build without the field (``PersistedModel`` is ``extra="allow"``), or
        hand-edited to something that is not a number. A panel showing five is a far better answer
        than a correction that fails.
        """
        try:
            value = int(getattr(settings, "fixes_shown", DEFAULT_FIXES_SHOWN))
        except (TypeError, ValueError):
            return DEFAULT_FIXES_SHOWN
        return max(1, min(value, MAX_FIXES_SHOWN))

    @staticmethod
    def _mode(requested: str, settings: PhraseCheckSettings) -> str:
        """The register to use: what the panel asked for, else the configured default."""
        if requested in MODES:
            return requested
        configured = str(getattr(settings, "default_mode", WRITTEN) or WRITTEN)
        return configured if configured in MODES else WRITTEN
