"""The feature-plugin contract: :class:`FeaturePlugin` and the :class:`PluginContext` it is handed.

The settings-form descriptors a plugin's schema is made of (:class:`ConfigField` and co.) live in
``core/config/fields``.

Import-light by design: no ``aqt``/``anki`` at runtime. Seam types are referenced only
under ``TYPE_CHECKING`` so feature logic stays unit-testable headless.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Optional

if TYPE_CHECKING:
    import logging

    from pydantic import BaseModel

    from omnia.core.config import ConfigRepository
    from omnia.core.config.fields import ConfigField
    from omnia.core.providers import ProviderHub
    from omnia.core.providers.presets import AIChoice, AINeed
    from omnia.core.reviewer.bottom_bar import BottomBar
    from omnia.core.reviewer.ease_pipeline import EasePipeline
    from omnia.core.reviewer.voice_input import VoiceInput
    from omnia.core.reviewer.web_injector import WebInjector


@dataclass
class AddonPaths:
    """Filesystem locations the add-on uses at runtime."""

    addon_dir: Path
    web_dir: Path
    user_files_dir: Path


@dataclass(frozen=True)
class FeatureTarget:
    """A deck or a note type the Assistant asks a feature about (``describe_target``).

    Attributes:
        deck_id: The deck's id, or None when the question is about a note type.
        deck: The deck's full name (``"Spanish::Verbs"``); ``""`` with no deck.
        note_type: The note type's name; ``""`` with none.
        typing_templates: The note type's card templates whose front asks to type the answer
            (``{{type:…}}``), in order: read from the collection by the caller, because
            :meth:`FeaturePlugin.describe_target` reads config only.
    """

    deck_id: Optional[int] = None
    deck: str = ""
    note_type: str = ""
    typing_templates: tuple[str, ...] = ()


#: The entry value kinds :meth:`FeaturePlugin.describe_target` repeats: what a learner set by
#: picking, never text they wrote (a prompt) or a key.
_TARGET_KINDS = frozenset(
    {"bool", "int", "float", "choice", "shortcut", "color", "note_field", "note_fields"}
)


@dataclass(frozen=True)
class PluginContext:
    """Everything a plugin needs, injected on enable. No globals; no reaching into ``mw``.

    A plugin uses the shared seams here (``ease``, ``web``, ``bar``, ``voice``, ``providers``)
    instead of patching Anki directly, and reads its typed ``settings`` model. Frozen so a plugin
    can't swap a seam reference; per-feature runtime state lives on the plugin instance
    (``self``), not here. ``settings`` is a snapshot taken at enable time — the manager
    rebuilds the context (via ``reload``) when config changes.
    """

    plugin_id: str
    settings: Optional[BaseModel]
    log: logging.Logger
    ease: EasePipeline
    web: WebInjector
    # Buttons in Anki's bottom bar, after Edit, and their popovers (ADR-038).
    bar: BottomBar
    # Spoken answers to the card on screen: what its question expects, and what was said.
    voice: VoiceInput
    providers: ProviderHub
    paths: AddonPaths
    # The config facade + a "reload me" callback, so a plugin can persist user choices made in
    # its OWN in-Anki UI (e.g. a deck-options menu) and re-apply itself with the new settings.
    config: ConfigRepository
    reload_self: Callable[[], None]


class FeaturePlugin:
    """Base class for every Omnia feature.

    Subclasses set :attr:`name`/:attr:`description` (``id`` is stamped by ``@register``),
    implement :meth:`on_enable` / :meth:`on_disable`, and may declare options via
    :meth:`config_schema`. A plugin MUST fully tear down in :meth:`on_disable` — remove its
    ease transformers, web assets, pycmd handlers, hooks, and timers — so toggling it off at
    runtime leaves no trace.
    """

    id: str = ""
    # The plugin's name stays English in every language (a protected term). Everything below
    # that is shown — description, tooltip, usage — is a ``Text(en, vi)`` pair (core/i18n).
    name: str = ""
    description: str = ""
    # Which settings-UI section this feature belongs to (e.g. "Reviewing", "Grading", "AI").
    group: str = "General"
    # The settings card's (i) popover; none when empty (``description`` is already on the card).
    # A plain string in a tiny markdown subset (``gui.settings.html.render_tip``): a line that is
    # only ``**Heading**``, ``- `` bullets, and paragraphs. Every plugin uses the same sections —
    # **What it is**, **What it does…**, **Example**, then optionally **Tips** and **Terms** —
    # which a test pins, so the popovers read alike.
    tooltip: str = ""
    # ONE plain-text sentence, imperative, saying how to start using the feature ("Turn it on,
    # then type the answer on the front of a card."). Shown in the card's (i) popover under
    # "How to use", above Details →; nothing is shown when empty. Plain text, escaped — not the tooltip markup.
    usage: str = ""
    # The folder of this feature's user guide under ``docs/guidance`` (shipped as ``guidance/``
    # beside the package), e.g. ``"typed-accuracy"``. Its ``README.md`` is the English guide and
    # ``README.vi.md`` the translation. Empty, or a folder that is not shipped, means the card
    # offers no Details button.
    guide: str = ""
    # Lower sorts earlier in the settings list (within its group).
    order: int = 100
    # Runs whenever Anki does, and never appears in the settings grid.
    #
    # For a feature that is not a CHOICE: something another program depends on, which nobody
    # would deliberately switch off and which is confusing to find switched off. A card for one
    # of these is a switch whose only effect is to break something else — and the grid reads as
    # "the features you can turn on", so anything in it that is not one dilutes the rest.
    #
    # It costs the user the ability to stop it, so it is only right where stopping it has no
    # purpose: `word_lookup` serves the clippers over loopback, reads nothing on its own and
    # writes nothing a page can reach.
    always_on: bool = False
    # For an :attr:`always_on` plugin that USED to be a card with a switch: the bool field of its
    # ``config_model`` that took the switch's place (Grading Status' ``show_label``). Until that
    # field is stored, it starts from the old stored ``enabled`` flag, so whoever had switched
    # the plugin off finds it off still; with no stored flag the model's own default applies.
    # The old flag is only ever read: a device still running a build with the switch keeps
    # reading and writing it (ADR-010).
    switch_setting: str = ""
    # For an :attr:`always_on` plugin that is a SETTING rather than a feature (ADR-041): it has
    # no card, and its settings are a tab of the settings window its :attr:`group`'s "Settings"
    # button opens, beside the other such plugins of that group. Grading Status and Display
    # Interval are the first. Such a plugin applies to every note type, like any plugin.
    settings_section: bool = False
    # Enabled until the user switches it off, for a feature that is passive UI (it acts only
    # when the user opens it), so a new user finds it without first hunting for a switch.
    #
    # Only the DEFAULT: a stored toggle always wins, including ``enabled = false``. It has to
    # live here rather than in ``omnia.example.toml``, because the default collection-backed
    # config never reads that template — a plugin with no stored toggle is simply off.
    enabled_by_default: bool = False
    # The plugin's own Pydantic settings model (co-located in ``plugins/<plugin>/config.py``).
    # The default :meth:`config_schema` derives the generic settings form from it, so a plugin
    # declares its model once instead of re-listing every field. Typed under TYPE_CHECKING to
    # keep this base free of a hard ``pydantic`` import.
    config_model: ClassVar[Optional[type[BaseModel]]] = None
    # The kinds of AI work this feature does, each with what it does with it (ADR-034). A
    # feature that declares one gets a model choice for that kind in its own pane, beside the
    # setting that uses it (``AINeed.after`` / ``requires``), where the learner can give it its
    # own provider and model; ``ctx.providers`` then builds those for any call that pins
    # neither. Empty for a feature that uses no AI.
    ai_needs: ClassVar[tuple[AINeed, ...]] = ()

    @classmethod
    def config_sections(cls) -> tuple[str, ...]:
        """The config sections this plugin owns: its own ``[<id>]``, and any it hosts.

        What Sync offers as "this feature's settings" is read from here, so a section a plugin
        writes under another name (the Sample Library hosts each sample feature's) travels too.
        """
        return (cls.id,)

    @classmethod
    def legacy_ai_choices(
        cls, section: Mapping[str, Any], active: Mapping[str, str]
    ) -> dict[str, AIChoice]:
        """This feature's own older provider/model setting, as preset choices (ADR-024).

        For a feature whose settings named a provider or a model before presets existed: the
        old value is TRANSLATED on every read and never written back. The older field stays
        where it is, for an older build that still reads it, and a choice stored under Per
        feature — Omnia's default included — outranks it.

        Args:
            section: The feature's raw ``features.toml`` section, unvalidated.
            active: Omnia's default provider per kind on this machine (``"text"``,
                ``"image"``, ``"stt"``), for an old setting that left the provider to it.

        Returns:
            ``{kind: AIChoice}`` for each kind the old setting decided; ``{}`` by default.
        """
        return {}

    def on_enable(self, ctx: PluginContext) -> None:
        """Activate the feature. Register seams/hooks here. Called when ticked or at startup."""
        raise NotImplementedError

    def on_disable(self, ctx: PluginContext) -> None:
        """Fully deactivate the feature, removing everything :meth:`on_enable` added."""
        raise NotImplementedError

    def config_schema(self, repo: Any = None) -> list[ConfigField]:
        """Return the configurable options for the settings GUI.

        Derived from :attr:`config_model` (the plugin's Pydantic settings class) — each scalar
        field becomes a :class:`ConfigField`; complex fields (lists/dicts/nested models) are
        skipped for the bespoke dialogs. Returns ``[]`` when the plugin declares no model.

        Args:
            repo: The :class:`~omnia.core.config.repository.ConfigRepository`, when the caller
                has one. Optional, and ignored by this default — it exists for a plugin whose
                OPTIONS depend on current settings rather than only on its own model, such as a
                model picker that can only list what the configured provider serves.

                Passed in rather than read off the activation context on purpose: Configure is
                offered for any plugin that declares a schema, enabled or not, so a plugin that
                sourced this from ``on_enable`` would answer differently depending on whether
                the feature happened to be switched on — and silently, since the fallback is a
                plain text box rather than an error.
        """
        if self.config_model is None:
            return []
        # Imported lazily so this base module stays free of a hard config/pydantic dependency
        # (it is referenced only under TYPE_CHECKING above).
        from omnia.core.config.schema import schema_from_model

        return schema_from_model(self.config_model)

    def describe_target(self, repo: Any, target: FeatureTarget) -> str:
        """How this feature acts on one deck or note type, in one line, for the Assistant.

        "When I study my Spanish deck with Auto Flip on, what happens?" is answered from facts:
        the Assistant asks every switched-on feature about the deck or note type the question
        names (ADR-058). The line is English, because a model reads it and a learner never does
        (ADR-032), and it is sent only while the learner shares their collection.

        Must be pure and cheap, and read config only (``repo``), never the collection: what the
        collection says about the target is already in ``target``. A value the learner typed
        (a prompt, a key) is never repeated; names of decks, note types, fields and templates
        may be.

        The default reads every ``note_type_map`` the schema declares: the note type's own
        entry, with its values of a kind picked rather than typed, or that it has none. A
        feature with another per-deck or per-note-type shape overrides this.

        Returns:
            One line, or ``""`` when the feature acts there with its feature-wide settings.
        """
        if not target.note_type:
            return ""
        section = repo.raw_section(self.id)
        parts = []
        for field in self.config_schema(repo):
            if field.kind != "note_type_map":
                continue
            stored = section.get(field.key)
            entry = stored.get(target.note_type) if isinstance(stored, dict) else None
            if not isinstance(entry, dict):
                parts.append(
                    f"{field.key}: no entry for this note type (defaults apply)"
                )
                continue
            values = [
                f"{inner.key}={str(entry[inner.key])[:60]}"
                for inner in field.entry_fields
                if inner.kind in _TARGET_KINDS and inner.key in entry
            ]
            parts.append(
                f"{field.key}: its own entry for this note type"
                + (f" ({'; '.join(values)})" if values else "")
            )
        return "; ".join(parts)

    def form_values(
        self, values: dict[str, Any], providers: Optional[ProviderHub] = None
    ) -> dict[str, Any]:
        """The stored values as this plugin's settings form starts from them.

        For a value an older build stored with a meaning the form no longer offers: it is
        translated here, on read, into one the form can show (ADR-024), and is written back
        only when the learner saves the form. The default returns ``values`` unchanged.

        Args:
            values: The stored settings (``gui.settings.config_panel.stored_values``), which
                may be a raw section another build wrote.
            providers: This plugin's view of the provider hub, for a translation that depends
                on what this computer is set up with; ``None`` when the host has none.
        """
        return values

    def custom_config_dialog(
        self, repo: ConfigRepository, parent: Any
    ) -> Optional[Any]:
        """Return a bespoke settings ``QDialog`` for this plugin, or None for the generic form.

        Override when the plugin's config can't be expressed as flat :class:`ConfigField`s (e.g.
        a list of rules). The dialog reads/writes via ``repo`` and persists on accept; the
        settings dialog reloads the plugin afterwards. ``parent`` is the Qt parent. Returns
        ``Any``/None so this base stays free of ``aqt`` imports (the override imports Qt lazily).
        """
        return None

    def has_custom_config_dialog(self) -> bool:
        """True if this plugin overrides :meth:`custom_config_dialog` (cheap, no Qt build)."""
        return type(self).custom_config_dialog is not FeaturePlugin.custom_config_dialog

    def status_summary(
        self,
        values: Mapping[str, Any],
        *,
        describe_shortcut: Callable[[str], str] = str,
    ) -> str:
        """How this feature is set up, in one line, for the settings overview.

        "Question 3 s, answer 3 s · waits for audio" says more on the overview than the
        description does, and saves opening the feature's page to find out. It sits here, next
        to the model it reads, so a renamed setting cannot leave its line behind.

        Must be pure and cheap: it is asked for every feature each time the settings page is
        drawn, and again after each save. A value it cannot read may raise ``TypeError`` or
        ``ValueError`` (a pydantic ``ValidationError`` is one); the page then shows the
        description instead.

        Args:
            values: The feature's stored settings, which may be a raw section another build
                wrote (``gui.settings.config_panel.stored_values``).
            describe_shortcut: How a stored key combination reads on this platform (⇧⌘R on
                macOS), supplied by the page, which has Qt.

        Returns:
            One line (a ``Text`` pair, or plain text), or ``""`` to show the description.
        """
        return ""

    def settings_preview(
        self, values: Mapping[str, Any], example: Mapping[str, Any]
    ) -> dict[str, Any]:
        """What this feature's live preview on its settings page draws, from its own rules.

        The page draws a preview of each feature that has one (``gui/settings/previews``),
        from the values on screen as they change. Most draw from those values alone; one whose
        picture depends on a rule — the grade a late card gets, the words a label says — asks
        for it here (the ``preview`` op), so the preview shows what the reviewer will, and can
        never drift from it.

        Must be pure: it runs on every change on the page, before anything is saved. The
        values may be a half-made edit; one this cannot read may raise ``TypeError`` or
        ``ValueError``, and the page then draws from the values alone.

        Args:
            values: The settings as they are on screen, unsaved.
            example: The example the preview offers the learner to vary (an interval, a grade
                pressed); ``{}`` when it has none.

        Returns:
            A JSON-ready dict in the interface language, or ``{}`` (the default) for nothing.
        """
        return {}
