"""The shared service context handed to every AI settings controller.

:class:`AiSettingsContext` is the bundle of collaborators the provider-level controllers
(usage + keys, native runtimes) need: the page push (``eval_js``), the provider/secrets config
repo, the native-runtime manager and the fetched-voice cache — plus the small shared helpers
(build the provider hub, friendly error messages, the result→payload conversion and the
replayable last clip).

None of it knows about a feature. Smart Notes' own context
(:class:`~omnia.gui.intelligence.smart_notes.context.SmartNotesContext`) extends this one with its
rules store, because its Preview runs through the same hub and the same result conversion.
Only loaded inside Anki; pure-logic imports stay lazy so the tests can stub it.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers import ProviderError, ProviderHub
from omnia.core.language.i18n import message_of, t, tr

if TYPE_CHECKING:
    from omnia.core.components.config import ConfigRepository
    from omnia.core.intelligence.providers.tts.voice_cache import VoiceCache
    from omnia.core.system.native_runtimes.venvs import VenvManager
    from omnia.plugins.intelligence.smart_notes.engine import GenerationResult


class AiSettingsContext:
    """Shared collaborators + helpers for the AI settings controllers.

    Args:
        eval_js: Pushes a JS snippet into the hosted webview (a page hook). Resolved at call
            time so the shell can build the context before ``super().__init__`` has wired the
            webview (``eval_js`` is only ever invoked from off-thread success/failure callbacks,
            long after construction).
        parent_widget: Returns the dialog widget to parent a modal file picker on (resolved at
            call time, same timing concern as ``eval_js``).
        repo: The provider/secrets config repository (llm/tts settings live here).
        native_manager: The native-runtime sidecar manager (ADR-005), shared so install state +
            tracked servers persist across the native-runtime ops.
        voice_cache: The fetched-voice cache backend (the synced collection config), read by
            the catalog and written by the Refresh action (on the main thread).
    """

    #: The logger the shared helpers write to. A subclass serving one feature names it, so a
    #: failure logged from a shared helper is filed under the window it happened in.
    log_name = "ai_settings"
    #: The plugin whose AI preset :meth:`build_hub`'s calls follow, or "" for none (ADR-034).
    #: This window's playground tests Omnia's default, so it follows none; a feature's own
    #: window names itself, so its previews reach what its generations reach.
    hub_scope = ""

    def __init__(
        self,
        *,
        eval_js: Callable[[str], None],
        parent_widget: Callable[[], Any],
        repo: ConfigRepository,
        native_manager: VenvManager,
        voice_cache: VoiceCache,
    ) -> None:
        self.eval_js = eval_js
        self.parent_widget = parent_widget
        self.repo = repo
        self.native_manager = native_manager
        self._voice_cache = voice_cache
        # The temp clip of the last sound test, replayed by the playground's "Play again". Lives
        # here because result_payload writes it and the replay op reads it. Smart Notes' Preview
        # goes through the same result_payload and simply has no replay button to read it.
        self.last_audio_path = ""

    def build_hub(self) -> Optional[ProviderHub]:
        """Build a :class:`ProviderHub` from the saved llm/tts settings, or ``None`` on error.

        Scoped to :attr:`hub_scope` when it names a plugin: that hub reads the repository
        itself, which is where the plugin's preset lives.
        """
        try:
            if self.hub_scope:
                return ProviderHub(config=self.repo, scope=self.hub_scope)
            return ProviderHub(self.repo.llm_settings(), self.repo.tts_settings())
        except Exception:  # boundary: a bad provider config must not crash the dialog
            get_logger(self.log_name).exception(
                "%s: could not build the provider hub", self.log_name
            )
            return None

    def friendly(self, exc: Exception, prefix: str) -> str:
        """A short user-facing message for ``exc`` (ProviderError verbatim; else log + generic).

        In Omnia's current language: ``prefix`` may be a :class:`~omnia.core.language.i18n.Text` (or an
        already-resolved string), and a ProviderError raised with a ``Text`` shows its own
        Vietnamese.
        """
        if isinstance(exc, ProviderError):
            return f"{tr(prefix)}: {message_of(exc)}"
        get_logger(self.log_name).exception("%s: %s raised", self.log_name, prefix)
        return t("{prefix} — see logs.", "{prefix} — xem log.", prefix=tr(prefix))

    def voice_cache(self) -> VoiceCache:
        """The fetched-voice cache backend (synced collection), injected at construction."""
        return self._voice_cache

    def cached_fetched_voices(self) -> dict[str, Any]:
        """The cached Refresh result merged into the baked catalog (``{}`` when absent).

        Offline-safe: when no cache exists the Auto-detect dropdowns fall back to the curated
        seed. Provider-agnostic — whatever providers were fetched + cached are merged.
        """
        return self.voice_cache().load()

    def result_payload(self, result: GenerationResult) -> dict[str, Any]:
        """Convert a generation result to the page payload (shared by preview + account test).

        Text carries the rendered HTML; an image is returned as a ``data:`` URI so the page can
        actually show it; audio is played here, remembered for replay (``last_audio_path``), and
        reported as a note. Nothing is inserted into a note — this is only a preview/test.
        """
        from omnia.core.system import anki_compat

        if result.kind == "text":
            return {"kind": "text", "text": result.text or ""}
        if result.kind == "image":
            import base64

            b64 = base64.b64encode(result.data or b"").decode("ascii")
            ext = result.ext or "png"
            return {
                "kind": "image",
                "image": f"data:image/{ext};base64,{b64}",
                "message": t("Image generated.", "Đã tạo ảnh."),
            }
        self.last_audio_path = anki_compat.play_audio(result.data or b"", result.ext)
        return {
            "kind": "tts",
            "message": t("Audio preview played.", "Đã phát bản nghe thử."),
            "can_replay": True,
        }


def save_failed_message() -> str:
    """The sentence for a write that failed (the caller logged why), shared by the controllers."""
    return t("Could not save — see logs.", "Không lưu được — xem log.")
