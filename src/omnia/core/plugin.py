"""The feature-plugin contract: :class:`FeaturePlugin`, :class:`PluginContext`, and the
:class:`ConfigField` descriptor the settings GUI renders generically.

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
    from omnia.core.providers import ProviderHub
    from omnia.core.providers.presets import AIChoice, AINeed
    from omnia.core.reviewer.bottom_bar import BottomBar
    from omnia.core.reviewer.ease_pipeline import EasePipeline
    from omnia.core.reviewer.voice_input import VoiceInput
    from omnia.core.reviewer.web_injector import WebInjector


# Supported config-field kinds the settings GUI knows how to render. The first seven follow
# from a field's type; the rest say what a value MEANS, declared with
# ``Field(..., renders_as=<kind>)`` (ADR-042) — a key combination is stored as text, but is
# recorded by pressing it; a deck, a note type or a field is stored by name, but picked from
# the collection's. ``note_field`` (one field of the note type being configured) and
# ``field_map`` (``{source field: target field}``) are Note Maintenance's ``OptionKind`` values,
# spelt the same so its declarations keep working. ``note_fields`` is several fields of that
# note type, in order, stored comma-joined. ``note_type_map`` is a ``{note type: entry}`` table
# whose entries are drawn from :attr:`ConfigField.entry_fields`, one note type at a time.
# ``model_source`` is a model choice: Builtin (a provider Omnia runs on this computer, and one of
# its models) or Remote (a cloud provider or an endpoint, and the model it names), drawn by the
# shared two-source control (``gui/web/model-source.js``). Its field stores the model id; the
# provider id is stored under :attr:`ConfigField.provider_key`, a ``str`` field of its own.
FIELD_KINDS = (
    "bool",
    "int",
    "float",
    "text",
    "secret",
    "choice",
    "color",
    "shortcut",
    "deck",
    "note_type",
    "note_field",
    "field_map",
    "note_fields",
    "note_type_map",
    "model_source",
)

#: The kinds of model a ``model_source`` field chooses (:attr:`ConfigField.model_kind`): the AI
#: preset kinds (``core/providers/presets.AI_KINDS``) and ``tts``, each offering its own providers.
MODEL_SOURCE_KINDS = ("text", "image", "stt", "tts")

#: How a number reads on screen, when not as itself (``ConfigField.format``): ``"percent"``, a
#: 0..1 fraction shown as 70%; ``"multiplier"``, a ratio shown as 0.8×.
NUMBER_FORMATS = ("percent", "multiplier")


@dataclass(frozen=True)
class Band:
    """One segment of a :class:`Bands` track: a toggle field that is either ``on`` or ``off``.

    The segment's MEANING is fixed by where it sits on the track; the only thing a user decides
    about it is whether it acts at all. That is why a band is a two-valued toggle and not a
    free choice: a free choice per band lets one segment say what its neighbour says, and the
    picture of the track then stops being the rule.

    Every string here is shown, so it is a :class:`~omnia.core.i18n.Text` pair.

    Attributes:
        key: The toggle field this segment reads and writes, e.g. ``"fail_ease"``.
        label: Drawn on the segment while it is on, e.g. ``"Hard"``.
        on: The value stored while on, e.g. ``"hard"``.
        off: The value stored while off. The segment then reads :attr:`Bands.off_label`.
        tone: A presentation hint for the segment's colour while on — ``"danger"``,
            ``"warning"``, ``"success"`` or ``"info"`` — or ``""`` for the page's default.
            Bands that look alike can only be told apart by their labels, and a narrow band
            has no room for one; a colour says which band it is at any width.
    """

    key: str
    label: str
    on: str
    off: str = "no"
    tone: str = ""


@dataclass(frozen=True)
class Bands:
    """N cutoffs on one bounded axis, splitting it into N+1 bands, low to high.

    Several numbers that cut the same axis are one decision. Drawn as separate sliders, the
    relationship between them — which band starts where, and which ones are switched off — has
    to be reconstructed by the reader every time; drawn as one track it is the picture.

    Declared on ONE of the cutoff fields (the lead, whose row the track takes); every other
    cutoff and every band's toggle is then drawn on that track rather than as a row of its own.
    The settings page falls back to one row per field if the declaration does not resolve
    against the model, so a mistake here costs a nicer control, never an option.

    ``title`` and ``off_label`` are shown, so they are :class:`~omnia.core.i18n.Text` pairs.

    Attributes:
        title: The row's label.
        cutoffs: Numeric field keys, low to high. The declaring field must be one of them.
        bands: One per gap between cutoffs, low to high: ``len(cutoffs) + 1``.
        off_label: What a switched-off segment reads.
        top_closed: The stored value of the LAST cutoff that means "the top band is closed"
            (for a model whose top band is optional), or ``None`` when it is always open.
    """

    title: str
    cutoffs: tuple[str, ...]
    bands: tuple[Band, ...]
    off_label: str = "No"
    top_closed: Optional[float] = None

    def __post_init__(self) -> None:
        if not self.cutoffs:
            raise ValueError("Bands needs at least one cutoff")
        if len(self.bands) != len(self.cutoffs) + 1:
            raise ValueError(
                f"Bands needs {len(self.cutoffs) + 1} bands for "
                f"{len(self.cutoffs)} cutoffs, got {len(self.bands)}"
            )
        keys = [*self.cutoffs, *(band.key for band in self.bands)]
        if len(set(keys)) != len(keys):
            raise ValueError(f"Bands names a field twice: {keys}")


@dataclass(frozen=True)
class ConfigField:
    """Declarative description of one configurable option, rendered by the settings GUI.

    ``label``, ``help`` and the ``choice_labels`` values are shown, so they are
    :class:`~omnia.core.i18n.Text` pairs (``Field(title=Text(...), description=Text(...))``);
    the renderers resolve them with ``tr()``.

    Attributes:
        key: The settings key (also the JSON key under the plugin's namespace).
        label: Human-readable label.
        kind: One of :data:`FIELD_KINDS`.
        default: Default value if the key is absent.
        help: Optional one-line explanation shown under the control.
        choices: Allowed values when ``kind == "choice"``.
        minimum / maximum: Bounds for numeric kinds.
        bands: Set on the one numeric field that leads a :class:`Bands` track; the other fields
            it names are drawn on that track instead of in rows of their own.
        choice_labels: What a stored choice reads as on screen (``{"semi_auto": Text(...)}``),
            for a choice whose stored value is not words. A choice without one shows as itself.
            The stored value never changes — only what the control says.
        step: How far one nudge of a numeric control moves, when the kind's own step (one
            for an int, a tenth for a float, a twentieth for a 0..1 fraction) cannot reach a
            value the setting needs — 0.95 on a 0.3..0.95 scale, say. ``None``: the kind's.
        section: The heading of the group this field is drawn in (a ``Text`` pair). Fields
            that follow one another with the same section form one group; ``""`` is none.
        requires: The key of a ``bool`` field in the same form that this one only acts under,
            or ``"<key>=<value>"`` for a ``choice`` field and the one value it acts under
            (``"mode=auto"``). While that switch is off (or another value is chosen), this
            field is drawn greyed with the reason; its value is kept and saved as it is.
            ``""``: it always acts.
        allow_new: For a ``deck`` or ``note_type``: a name the collection does not have yet may
            be typed, because the feature creates it the first time it is used. Without it,
            only an existing one can be picked (a stored name that has gone is still kept).
        blank_label: For a field picker: what an empty value MEANS, as the picker offers it
            ("(none)", "Detect from the card"). ``""``: no blank entry is offered (a stored
            blank is still kept). Inside a ``note_type_map`` entry it also decides what a
            blank is stored as: dropped from the entry when blank is the field's default too
            (the key's absence then reads the same), kept as ``""`` when it is not.
        entry_fields: For a ``note_type_map``: the schema of ONE entry, drawn for each note
            type in the map with that note type's fields offered to its pickers.
        unit: For a number: what it counts, drawn inside its control ("s", "days"; a ``Text``
            pair), so the label can say what the number IS ("Answer shown for") rather than
            carry its unit ("Delay answer seconds"). ``""``: none.
        format: For a number: how it reads, one of :data:`NUMBER_FORMATS` (``"percent"``:
            0.7 reads 70%; ``"multiplier"``: 0.8 reads 0.8×), or ``""`` for as itself. The
            stored value never changes; only what the control shows and takes.
        choice_help: For a choice: one line per stored value saying what picking it does
            (``{"semi_auto": Text(...)}``). A choice that has them is drawn as cards — each
            option with its sentence — rather than as bare words.
        off_label: For a number whose 0 means "never": what that reads as ("Never"; a
            ``Text`` pair). The control is then a switch, with the number beside it while on;
            switching it off stores 0, exactly as typing 0 did.
        model_kind: For a ``model_source``: which kind of model it chooses, one of
            :data:`MODEL_SOURCE_KINDS` (what the control offers is that kind's providers).
        provider_key: For a ``model_source``: the settings key the chosen provider id is
            stored under, beside the model id this field stores. The two are one choice and
            are saved together; the provider's own field is not drawn as a row.
        offers_default: For a ``model_source``: whether "Omnia's default" is offered, stored
            as a blank provider and model, and shown with what it resolves to now. Without it,
            only an explicit model can be chosen.
    """

    key: str
    label: str
    kind: str
    default: Any = None
    help: str = ""
    choices: tuple[str, ...] = ()
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    bands: Optional[Bands] = None
    choice_labels: Optional[Mapping[str, str]] = None
    step: Optional[float] = None
    section: str = ""
    requires: str = ""
    allow_new: bool = False
    blank_label: str = ""
    entry_fields: tuple[ConfigField, ...] = ()
    unit: str = ""
    format: str = ""
    choice_help: Optional[Mapping[str, str]] = None
    off_label: str = ""
    model_kind: str = ""
    provider_key: str = ""
    offers_default: bool = False

    def __post_init__(self) -> None:
        if self.kind not in FIELD_KINDS:
            raise ValueError(f"Unknown config field kind: {self.kind!r}")
        # A model choice with no kind offers nothing, and one with nowhere to store its provider
        # saves half a pair: our own source is wrong.
        if self.kind == "model_source" and (
            self.model_kind not in MODEL_SOURCE_KINDS or not self.provider_key
        ):
            raise ValueError(
                f"A model_source needs a model_kind and a provider_key: {self.key!r}"
            )
        # A map with no entry schema has nothing to draw for a note type: our own source is wrong.
        if self.kind == "note_type_map" and not self.entry_fields:
            raise ValueError(f"A note_type_map needs entry fields: {self.key!r}")
        # The schema deriver already drops one; this says it once for a hand-written field.
        if self.step is not None and not self.step > 0:
            raise ValueError(f"A config field's step must be above zero: {self.step!r}")
        if self.format and self.format not in NUMBER_FORMATS:
            raise ValueError(f"Unknown number format: {self.format!r}")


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
