"""The shared service context handed to every Smart Notes controller.

:class:`SmartNotesContext` is the single bundle of collaborators each responsibility-grouped
controller (config table, dependency graph, authoring, tools, transfer) needs. The
provider-level half — the page push (``eval_js``), the provider/secrets config repo, the
native-runtime manager, the voice cache, the hub/friendly/result helpers — is inherited from
:class:`~omnia.gui.intelligence.settings.context.AiSettingsContext`, which the AI settings window uses on
its own; this adds the synced per-note-type rules store and the settings/deck reads.

Built ONCE by the thin :class:`~omnia.gui.intelligence.smart_notes.dialog.SmartNotesDialog` shell and passed
to each controller's constructor, so the controllers stay decoupled from Qt and from each other
(the one cross-controller wire — authoring → graph — is an explicit constructor arg, not via this
context). Only loaded inside Anki; pure-logic imports stay lazy so the deps tests can stub it.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any

from omnia.gui.intelligence.settings.context import AiSettingsContext
from omnia.gui.shell.settings.form.controls.feature_models import FeatureModels
from omnia.plugins.intelligence.smart_notes import SmartNotesPlugin
from omnia.plugins.intelligence.smart_notes.generation.records.gen_status import (
    smart_field_names,
)

if TYPE_CHECKING:
    from omnia.core.components.config import ConfigRepository
    from omnia.core.intelligence.providers.tts.voice_cache import VoiceCache
    from omnia.core.system.native_runtimes.venvs import VenvManager
    from omnia.plugins.intelligence.smart_notes.generation.records import (
        SmartNotesStore,
    )


def smart_note_type_fields(note_type: str) -> list[str]:
    """``note_type``'s field names as Smart Notes may use them — never its status field.

    The one list every controller offers (rows, base field, ``{{ref}}`` choices, the graph's
    known fields, the prompt helpers), so Omnia's bookkeeping field cannot become an input or
    a target through any of them.
    """
    from omnia.core.system import anki_compat

    return smart_field_names(anki_compat.note_type_field_names(note_type))


class SmartNotesContext(AiSettingsContext):
    """Shared collaborators + helpers for the Smart Notes controllers.

    Args:
        store: The synced per-note-type rules store (the global option flags ride along).

    Every other argument is :class:`~omnia.gui.intelligence.settings.context.AiSettingsContext`'s.
    """

    log_name = "smart_notes"
    # Its previews, ✨ Auto-prompt and ✦ Improve reach the provider Smart Notes' own choice
    # names, as its generations do.
    hub_scope = SmartNotesPlugin.id

    def __init__(
        self,
        *,
        eval_js: Callable[[str], None],
        parent_widget: Callable[[], Any],
        repo: ConfigRepository,
        store: SmartNotesStore,
        native_manager: VenvManager,
        voice_cache: VoiceCache,
    ) -> None:
        super().__init__(
            eval_js=eval_js,
            parent_widget=parent_widget,
            repo=repo,
            native_manager=native_manager,
            voice_cache=voice_cache,
        )
        self.store = store

    def settings(self) -> Any:
        """The current Smart Notes settings (per-note-type rules + global flags).

        Per-note-type rules persist in the collection (synced), not in the TOML config.
        """
        return self.store.load()

    def catalog(self) -> dict[str, object]:
        """The provider catalog this page bakes, plus Smart Notes' "Random voice" options.

        One reader for the two moments it is needed — when the dialog opens, and when the AI
        settings window it opened closes — so the pickers cannot be rebuilt from a different
        answer than the one they were drawn from. It carries Smart Notes' Model section too
        (``ai_models``), whose "Omnia's default" names what the AI settings now say.
        """
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs
        from omnia.gui.intelligence.smart_notes.payload import PagePayload

        fetched = self.cached_fetched_voices()
        return {
            **PagePayload.smart_notes_catalog(
                CatalogInputs.read(self).catalog(fetched), fetched
            ),
            "in_use": self.models_in_use(),
            "ai_models": self.model_section().payload(self.repo),
        }

    @staticmethod
    def model_section() -> FeatureModels:
        """Smart Notes' Model section: its text, image and sound model (``[ai_presets]``,
        ADR-034)."""
        return FeatureModels(SmartNotesPlugin.id, SmartNotesPlugin.ai_needs)

    def models_in_use(self) -> dict[str, dict[str, Any]]:
        """What each kind of Smart Notes work reaches when a field's row names nothing.

        Smart Notes' own choice in its Model section (ADR-034), else Omnia's default. Sound's
        voice may be Auto-detect (each note in the voice ``[tts.auto_voices]`` maps its
        language to, ``ProviderHub.sound_choice``), only while that map gives a language a
        voice. Shown at the top of the window, and refreshed with the catalog when the AI
        settings window it opened closes.

        Returns:
            ``{"text" | "image" | "sound": {"provider", "model", "mode", "own"}}`` — ``own``
            when it is Smart Notes' own choice rather than Omnia's default; ``model`` the one
            the provider uses, its configured one read when the choice names none (``""`` only
            when it has none either). Sound also has its ``voice`` (Provider → Model → Voice);
            with the Auto-detect voice, also ``"auto": True`` and ``"langs"``, the languages
            that have a voice.
        """
        from omnia.core.intelligence.providers.hub.views.accounts import default_models

        repo = self.repo
        llm = repo.llm_settings()
        defaults = default_models(llm, repo.tts_settings(), repo.stt_settings())
        preset = repo.ai_preset(SmartNotesPlugin.id)
        in_use: dict[str, dict[str, Any]] = {}
        for kind in ("text", "image"):
            choice = preset.choice(kind)
            if choice.provider:
                used = {
                    "provider": choice.provider,
                    "model": choice.model,
                    "mode": choice.mode,
                    "own": True,
                }
            else:
                used = {**defaults[kind], "own": False}
            in_use[kind] = self._with_model(llm, kind, used)
        in_use["sound"] = self._sound_in_use(
            preset.choice("tts"), defaults["sound"], repo.tts_settings().auto_voices
        )
        return in_use

    @staticmethod
    def _sound_in_use(
        choice: Any, default: Mapping[str, str], mapping: Mapping[str, str]
    ) -> dict[str, Any]:
        """The Sound tile's entry (:meth:`models_in_use`) for Smart Notes' sound ``choice``.

        Its provider and model, else Omnia's default's; its voice, else (on Omnia's default)
        the one Omnia's default speaks in. Auto-detect with no language mapped speaks in the
        model's own voice, as ``ProviderHub.sound_choice`` does.
        """
        from omnia.core.intelligence.providers.hub.auto_voice import AutoVoiceMap
        from omnia.core.intelligence.providers.presets import AUTO_VOICES

        if choice.provider:
            used: dict[str, Any] = {
                "provider": choice.provider,
                "model": choice.model,
                "mode": choice.mode if choice.model else "",
                "voice": choice.voice,
                "own": True,
            }
        else:
            used = {**default, "own": False}
            if choice.auto_voice:
                used["voice"] = AUTO_VOICES
        if used.get("voice") == AUTO_VOICES:
            langs = AutoVoiceMap(mapping).languages()
            if langs:
                used.update(auto=True, langs=langs)
            else:
                used["voice"] = ""
        return used

    @staticmethod
    def _with_model(llm: Any, kind: str, used: dict[str, Any]) -> dict[str, Any]:
        """``used`` naming the model its provider runs when it names none: the provider's
        configured ``<kind>_model`` (an endpoint's card row, a cloud provider's setting), and
        where that runs (``<kind>_mode``), so the window never says "its default model".
        """
        if used.get("model") or not used.get("provider"):
            return used
        sub = llm.subsection(str(used["provider"]))
        model = str(getattr(sub, f"{kind}_model", "") or "")
        mode = str(used.get("mode") or getattr(sub, f"{kind}_mode", "") or "")
        return {**used, "model": model, "mode": mode if model else ""}

    @staticmethod
    def all_decks() -> list[dict[str, Any]]:
        """The full deck list for the picker as ``[{id, name}, ...]`` objects for the JS."""
        from omnia.core.system import anki_compat

        return [
            {"id": deck_id, "name": name} for deck_id, name in anki_compat.deck_names()
        ]
