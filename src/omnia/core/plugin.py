"""The hosted contract: :class:`Component`, the :class:`FeaturePlugin` kind, and the
:class:`PluginContext` every component is handed.

The settings-form descriptors a plugin's schema is made of (:class:`ConfigField` and co.) live in
``core/components/config/fields``.

Import-light by design: no ``aqt``/``anki`` at runtime. Seam types are referenced only
under ``TYPE_CHECKING`` so feature logic stays unit-testable headless.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.reviewer.reading_pause import ReadingPause

if TYPE_CHECKING:
    import logging

    from pydantic import BaseModel

    from omnia.core.components.config import ConfigRepository
    from omnia.core.components.config.fields import ConfigField
    from omnia.core.intelligence.providers import ProviderHub
    from omnia.core.intelligence.providers.presets import AIChoice, AINeed, ModelPlace
    from omnia.core.reviewer.answer_events import AnswerEvents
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
        deck_note_types: The names of the note types the deck holds cards of, as far as the
            caller read them; empty with no deck.
        typing_templates: The note type's card templates whose front asks to type the answer
            (``{{type:…}}``), in order: read from the collection by the caller, because
            :meth:`Component.describe_target` reads config only.
    """

    deck_id: Optional[int] = None
    deck: str = ""
    note_type: str = ""
    typing_templates: tuple[str, ...] = ()
    deck_note_types: tuple[str, ...] = ()


#: The entry value kinds :meth:`Component.describe_target` repeats: what a learner set by
#: picking, never text they wrote (a prompt) or a key.
_TARGET_KINDS = frozenset(
    {"bool", "int", "float", "choice", "shortcut", "color", "note_field", "note_fields"}
)


@dataclass(frozen=True)
class PluginContext:
    """Everything a plugin needs, injected on enable. No globals; no reaching into ``mw``.

    A plugin uses the shared seams here (``ease``, ``web``, ``bar``, ``voice``, ``answers``,
    ``reading``, ``providers``)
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
    # Answers given on the card on screen (a choice picked, a template's quiz), as events.
    answers: AnswerEvents
    providers: ProviderHub
    paths: AddonPaths
    # The config facade + a "reload me" callback, so a plugin can persist user choices made in
    # its OWN in-Anki UI (e.g. a deck-options menu) and re-apply itself with the new settings.
    config: ConfigRepository
    reload_self: Callable[[], None]
    # The learner reads something over the card: what acts on the card by itself waits. The
    # manager hands every component the same one.
    reading: ReadingPause = dataclass_field(default_factory=ReadingPause)


class Component:
    """Something Omnia hosts with a :class:`PluginContext`: one id, one config section, one lifecycle.

    The :class:`~omnia.core.manager.PluginManager` builds one instance of every registered
    component and calls :meth:`on_enable` when :meth:`starts_on` says so, :meth:`on_disable` at
    teardown. Three kinds exist (ADR-063): :class:`FeaturePlugin`, the feature a learner
    switches on; and, in ``core/components/sections``, ``SectionSetting`` (always on, a tab of its
    section's settings window) and ``SectionFacility`` (always on, no switch and no tab: a
    section's library or service).

    Subclasses set :attr:`name`/:attr:`description` (``id`` is stamped by ``@register``),
    implement :meth:`on_enable` / :meth:`on_disable`, and may declare options via
    :meth:`config_schema`. A component MUST fully tear down in :meth:`on_disable` — remove its
    ease transformers, web assets, pycmd handlers, hooks, and timers — so stopping it at
    runtime leaves no trace.
    """

    id: str = ""
    # The name stays English in every language (a protected term). Everything below that is
    # shown — description, usage, and a feature's tooltip — is a ``Text(en, vi)`` pair
    # (core/language/i18n).
    name: str = ""
    description: str = ""
    # Which settings-UI section this belongs to (e.g. "Reviewing", "Grading", "AI"); the folder
    # it sits in under ``plugins/`` says the same (a test keeps the two in step).
    group: str = "General"
    # ONE plain-text sentence, imperative, saying how to start using it ("Turn it on, then type
    # the answer on the front of a card."). Shown in a feature card's (i) popover under "How to
    # use", above Details →, and at the top of the guide window; nothing is shown when empty.
    # Plain text, escaped — not the tooltip markup.
    usage: str = ""
    # The folder of this component's user guide under ``docs/guidance`` (shipped as
    # ``guidance/`` beside the package), e.g. ``"answer-grading"``. Its ``README.md`` is the
    # English guide and ``README.vi.md`` the translation. Empty, or a folder that is not
    # shipped, means no Details button is offered.
    guide: str = ""
    # Lower sorts earlier in the settings list (within its group).
    order: int = 100
    # The component's own Pydantic settings model (co-located in its ``config.py``). The
    # default :meth:`config_schema` derives the generic settings form from it, so a component
    # declares its model once instead of re-listing every field. Typed under TYPE_CHECKING to
    # keep this base free of a hard ``pydantic`` import.
    config_model: ClassVar[Optional[type[BaseModel]]] = None
    # Whether the learner turns it on and off (a card with a switch, an entry in the enable
    # map). Only :class:`FeaturePlugin` is; the manager never writes an enable flag for the rest.
    switchable: ClassVar[bool] = False
    # The ids it had before a rename, oldest first (ADR-094). What is stored under them (its
    # section and its switch) is moved to :attr:`id` once, before any component is built, so a
    # renamed component starts with the learner's settings. Empty for one never renamed.
    former_ids: ClassVar[tuple[str, ...]] = ()
    # A retired bool setting a note type or card once had of its own to say "not here" (a key
    # of a scope's ``values``). It is moved into the scopes' own on/off switch once, before any
    # component is built (``ScopeSwitchAdoption``). Empty for a component that never had one.
    former_scope_switch: ClassVar[str] = ""

    @classmethod
    def config_sections(cls) -> tuple[str, ...]:
        """The config sections this component owns: its own ``[<id>]``, and any it hosts.

        What Sync offers as "this feature's settings" is read from here, so a section a
        component writes under another name (the Sample Library hosts each sample feature's)
        travels too.
        """
        return (cls.id,)

    @classmethod
    def starts_on(cls, config: ConfigRepository) -> bool:
        """Whether the manager starts it with Anki. Always, unless the kind says otherwise.

        A component that is not a feature runs whenever Anki does: there is no card to set it
        from, so a stale ``[plugins.<id>] enabled = false`` an older build left must not stop
        something the reviewer or the clippers depend on (ADR-010: it is kept, never written).
        """
        return True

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
            repo: The :class:`~omnia.core.components.config.repository.ConfigRepository`, when the caller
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
        from omnia.core.components.config.schema import schema_from_model

        return schema_from_model(self.config_model)

    def scope_schema(self, repo: Any, values: Mapping[str, Any]) -> list[ConfigField]:
        """The options a note type's or card's form draws (ADR-090, ADR-098).

        The default is :meth:`config_schema`: the same rows as the feature's own page. A
        plugin whose options depend on a value a scope may have its own of (a note type's own
        model, ADR-115) reads it from ``values``.

        Args:
            repo: The :class:`~omnia.core.components.config.repository.ConfigRepository`.
            values: The scope's own values as the form holds them (stored, or on screen).
        """
        return self.config_schema(repo)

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
            values = self._entry_values(field, entry)
            parts.append(
                f"{field.key}: its own entry for this note type"
                + (f" ({'; '.join(values)})" if values else "")
            )
        return "; ".join(parts)

    @staticmethod
    def _entry_values(field: ConfigField, entry: Mapping[str, Any]) -> list[str]:
        """``key=value`` for the picked (never typed) values of one map entry."""
        return [
            f"{inner.key}={str(entry[inner.key])[:60]}"
            for inner in field.entry_fields
            if inner.kind in _TARGET_KINDS and inner.key in entry
        ]

    def form_values(
        self, values: dict[str, Any], providers: Optional[ProviderHub] = None
    ) -> dict[str, Any]:
        """The stored values as this plugin's settings form starts from them.

        For a value an older build stored with a meaning the form no longer offers: it is
        translated here, on read, into one the form can show (ADR-024), and is written back
        only when the learner saves the form. The default returns ``values`` unchanged.

        Args:
            values: The stored settings (``gui.shell.settings.form.stored_values``), which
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
        return type(self).custom_config_dialog is not Component.custom_config_dialog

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
                wrote (``gui.shell.settings.form.stored_values``).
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

        The page draws a preview of each feature that has one (``gui/shell/settings/form/previews``),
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

    def field_action(
        self, key: str, value: Any, parent: Any = None, repo: Any = None
    ) -> None:
        """The button under one of its fields was pressed (``Field(action_label=...)``).

        Called on the main thread, from the settings window (``parent``), with the field's
        value on screen, unsaved; it may open a window of its own (Voice Answer's microphone
        check). ``repo`` is the settings, for a component that is switched off and has no
        context yet. Nothing by default.
        """
        del key, value, parent, repo

    def model_places(self, repo: ConfigRepository) -> list[ModelPlace]:
        """Every model this component's own settings name, for removing a model (🔑 Keys → 🗑).

        Core asks each component without knowing which features exist (as it asks
        :meth:`describe_target`), so the confirm can list every place a removed model is used
        and :meth:`without_model` can fall each one back. The default reads each
        ``model_source`` field of :meth:`config_schema` from the component's raw section: its
        provider, model and mode, labelled "<name> · <field>". A component that keeps model
        choices elsewhere (Smart Notes' per-field pins, in the collection) overrides both.

        Must be cheap and read config only; runs on the main thread.
        """
        from omnia.core.intelligence.providers.presets import AIChoice, ModelPlace
        from omnia.core.language.i18n import Text

        section = repo.raw_section(self.id)
        places = []
        for field in self.config_schema(repo):
            if field.kind != "model_source":
                continue
            model = str(section.get(field.key, "") or "")
            provider = str(section.get(field.provider_key, "") or "")
            if not model or not provider:
                continue
            mode = str(section.get(field.mode_key, "") or "") if field.mode_key else ""
            voice = (
                str(section.get(field.voice_key, "") or "") if field.voice_key else ""
            )
            places.append(
                ModelPlace(
                    source="component",
                    owner=self.id,
                    key=field.key,
                    kind=field.model_kind,
                    choice=AIChoice(provider, model, mode, voice),
                    label=Text("{feature} · {setting}", "{feature} · {setting}").format(
                        feature=self.name, setting=field.label
                    ),
                    after=(
                        ModelPlace.TO_DEFAULT
                        if field.offers_default
                        else ModelPlace.TO_NOT_SET
                    ),
                )
            )
        return places

    def without_model(self, repo: ConfigRepository, place: ModelPlace) -> None:
        """Fall ``place`` (one of :meth:`model_places`) back: its model is being removed.

        The default blanks the ``model_source`` field's provider, model and mode, merged onto
        the stored section (``update_section``), so every other key survives: a field that
        offers Omnia's default now follows it, any other names no model.
        """
        for field in self.config_schema(repo):
            if field.kind == "model_source" and field.key == place.key:
                blank = dict.fromkeys((field.key, *field.halves), "")
                repo.update_section(self.id, blank)
                return


class FeaturePlugin(Component):
    """A feature the learner switches on: a card, a pane and an entry in the enable map.

    Everything a card shows lives here — its popover (:attr:`tooltip`), its default switch
    (:attr:`enabled_by_default`) and the AI work it does (:attr:`ai_needs`) — so the kinds that
    have no card carry none of it.
    """

    switchable: ClassVar[bool] = True
    # The settings card's (i) popover; none when empty (``description`` is already on the card).
    # A plain string in a tiny markdown subset (``gui.shell.settings.page.render_tip``): a line that is
    # only ``**Heading**``, ``- `` bullets, and paragraphs. Every plugin uses the same sections —
    # **What it is**, **What it does…**, **Example**, then optionally **Tips** and **Terms** —
    # which a test pins, so the popovers read alike.
    tooltip: str = ""
    # Enabled until the user switches it off, for a feature that is passive UI (it acts only
    # when the user opens it), so a new user finds it without first hunting for a switch.
    #
    # Only the DEFAULT: a stored toggle always wins, including ``enabled = false``. It has to
    # live here rather than in ``omnia.example.toml``, because the default collection-backed
    # config never reads that template — a plugin with no stored toggle is simply off.
    enabled_by_default: bool = False
    # The kinds of AI work this feature does, each with what it does with it (ADR-034). A
    # feature that declares one gets a model choice for that kind in its own pane, beside the
    # setting that uses it (``AINeed.after`` / ``requires``), where the learner can give it its
    # own provider and model; ``ctx.providers`` then builds those for any call that pins
    # neither. Empty for a feature that uses no AI.
    ai_needs: ClassVar[tuple[AINeed, ...]] = ()
    # Whether the feature keeps its per-note-type settings on a page of its own, drawn in its
    # pane's frame (Memory Stages), rather than through the shared override map (ADR-090). Its
    # header then has no Note types button (that page lists them), and the page wins over any
    # field flagged ``per_note_type``.
    own_note_type_page: ClassVar[bool] = False

    @classmethod
    def starts_on(cls, config: ConfigRepository) -> bool:
        """Whether its switch is on (the stored ``enabled``, else :attr:`enabled_by_default`)."""
        return config.is_enabled(cls.id)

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
