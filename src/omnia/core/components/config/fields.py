"""The settings-form descriptors: what a plugin's settings form is made of.

:class:`ConfigField` describes one option the settings GUI renders generically (its kind is one
of :data:`FIELD_KINDS`), and :class:`Bands` / :class:`Band` several cutoffs on one axis drawn as
one track, and :class:`Views` a switch between sets of rows that is not a setting (a view split
further into :class:`SubTab` tabs).
``core/components/config/schema`` derives them from a plugin's settings model; a plugin may also
declare them by hand. Pure: dataclasses only.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Optional

# Supported config-field kinds the settings GUI knows how to render. The first seven follow
# from a field's type; the rest say what a value MEANS, declared with
# ``Field(..., renders_as=<kind>)`` (ADR-042) — a key combination is stored as text, but is
# recorded by pressing it; a deck, a note type or a field is stored by name, but picked from
# the collection's: a ``deck`` by its full name (``Parent::Child``), a ``subdeck`` by its own
# name alone (``1 Learn``: a sub-deck every parent of some kind has, as Study Path's stage
# decks are), picked from the leaf names of the collection's decks. ``note_field`` (one field of the note type being configured) and
# ``field_map`` (``{source field: target field}``) are Note Maintenance's ``OptionKind`` values,
# spelt the same so its declarations keep working. ``note_fields`` is several fields of that
# note type, in order, stored comma-joined. ``note_type_map`` is a ``{note type: entry}`` table
# whose entries are drawn from :attr:`ConfigField.entry_fields`, one note type at a time.
# ``card_map`` is the same inside one of those entries, by card template: ``{card: entry}``.
# ``model_source`` is a model choice: a provider (a cloud service or one of the learner's own
# endpoints, one ordered list) and one of its models, drawn by the shared model control
# (``gui/shell/kit/web/model-source.js``). Its field stores the model id; the
# provider id is stored under :attr:`ConfigField.provider_key`, a ``str`` field of its own.
# ``item_sources`` is a list of fields of the note type being configured whose items count, each
# with its rules (``{field, items, answer_part}``, ``core/language/notes/items.ItemSource``); a
# Python rule's code is kept in the ``user_files`` folder :attr:`ConfigField.rules_folder` names.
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
    "subdeck",
    "note_type",
    "note_field",
    "field_map",
    "note_fields",
    "note_type_map",
    "card_map",
    "model_source",
    "item_sources",
)

#: The kinds of model a ``model_source`` field chooses (:attr:`ConfigField.model_kind`): the AI
#: preset kinds (``core/intelligence/providers/presets.AI_KINDS``), each offering its own providers,
#: ``phonemes``, a sounds model (ADR-101), ``vad``, a voice-activity model (ADR-109), and
#: ``score``, a model that scores candidate transcripts (a Whisper model on omnia-infer 1.3):
#: never preset kinds, offered on endpoints only.
MODEL_SOURCE_KINDS = ("text", "image", "stt", "tts", "phonemes", "vad", "score")

#: How a number reads on screen, when not as itself (``ConfigField.format``): ``"percent"``, a
#: 0..1 fraction shown as 70%; ``"multiplier"``, a ratio shown as 0.8×.
NUMBER_FORMATS = ("percent", "multiplier")

#: What a ``rules_folder`` may be: one plain folder name under ``user_files``.
_RULES_FOLDER = re.compile(r"[a-z][a-z0-9_]*")


@dataclass(frozen=True)
class Band:
    """One segment of a :class:`Bands` track: a toggle field that is either ``on`` or ``off``.

    The segment's MEANING is fixed by where it sits on the track; the only thing a user decides
    about it is whether it acts at all. That is why a band is a two-valued toggle and not a
    free choice: a free choice per band lets one segment say what its neighbour says, and the
    picture of the track then stops being the rule.

    A band with no ``key`` is FIXED: it always acts, has no toggle field, and its segment is
    drawn without a switch (``on`` and ``off`` are then unused). A track whose bands are all
    fixed is cutoffs only, for a grader where every band always grades.

    Every string here is shown, so it is a :class:`~omnia.core.language.i18n.Text` pair.

    Attributes:
        key: The toggle field this segment reads and writes, e.g. ``"fail_ease"``; ``""``
            for a fixed band.
        label: Drawn on the segment while it is on, e.g. ``"Hard"``.
        on: The value stored while on, e.g. ``"hard"``. Required unless the band is fixed.
        off: The value stored while off. The segment then reads :attr:`Bands.off_label`.
        tone: A presentation hint for the segment's colour while on — ``"danger"``,
            ``"warning"``, ``"success"`` or ``"info"`` — or ``""`` for the page's default.
            Bands that look alike can only be told apart by their labels, and a narrow band
            has no room for one; a colour says which band it is at any width.
    """

    key: str
    label: str
    on: str = ""
    off: str = "no"
    tone: str = ""

    def __post_init__(self) -> None:
        if self.key and not self.on:
            raise ValueError(f"A toggled band needs an on value: {self.key!r}")

    @property
    def fixed(self) -> bool:
        """Whether the band always acts: no toggle field, nothing to switch."""
        return not self.key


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

    ``title`` and ``off_label`` are shown, so they are :class:`~omnia.core.language.i18n.Text` pairs.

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
        keys = [*self.cutoffs, *(band.key for band in self.bands if not band.fixed)]
        if len(set(keys)) != len(keys):
            raise ValueError(f"Bands names a field twice: {keys}")


@dataclass(frozen=True)
class SubTab:
    """One sub-tab of a view (:attr:`Views.subtabs`): a named part of that view's rows, drawn
    as a tab under the view switch, one tab's rows at a time.

    The label is shown, so it is a :class:`~omnia.core.language.i18n.Text` pair.

    Attributes:
        label: The tab's words.
        switch: The key of the ``bool`` field of the same form whose rows this tab is about
            (Voice Answer's "Round 1" is "Say a word to move on"): while it is off the
            tab is drawn dimmed, still open to click. ``""``: never dimmed.
        hides: While ``switch`` (a row of another tab) is off, one line naming it stands for
            the tab's rows, instead of every row greyed with its own reason.
    """

    label: str
    switch: str = ""
    hides: bool = False


@dataclass(frozen=True)
class Views:
    """A view switch on a field's row: which of a few sets of rows below it are shown.

    A way of looking at the form, never a setting: nothing is stored, and the form opens on the
    first view each time. Declared on the field whose row carries the switch (the lead); a field
    shown in one view names it with ``ConfigField.view`` (``"<lead key>=<view>"``), and the
    lead's own control belongs to the first view. Voice Answer's Mode row switches between
    listening on the question and on the answer.

    A view may split its rows into sub-tabs (``subtabs``), drawn as a second row of tabs under
    the switch while that view is shown: a field of the view names its own with
    ``ConfigField.subtab``, and one that names none is on the view's first. The tab picked is
    remembered by the page that draws it (never stored in the settings).

    The labels are shown, so they are :class:`~omnia.core.language.i18n.Text` pairs.

    Attributes:
        options: ``{view: label}``, in the order drawn; the first is the lead's own.
        subtabs: ``{view: {sub-tab: SubTab}}``, each view's sub-tabs in the order drawn (at
            least two); a view not named here has none. ``None``: no view has any.
    """

    options: Mapping[str, str]
    subtabs: Optional[Mapping[str, Mapping[str, SubTab]]] = None

    def __post_init__(self) -> None:
        if len(self.options) < 2:
            raise ValueError("Views needs at least two views")
        for view, tabs in (self.subtabs or {}).items():
            if view not in self.options or len(tabs) < 2:
                raise ValueError(
                    f"Sub-tabs need a view of the switch and at least two tabs: {view!r}"
                )

    @property
    def first(self) -> str:
        """The view the form opens on, which holds the lead's own control."""
        return next(iter(self.options))


@dataclass(frozen=True)
class Group:
    """A section heading that says more than its words: ``Field(..., section=Group(...))``.

    A plain ``Text`` section is an always-open group. A ``Group`` with ``collapsible`` is drawn
    as a toggle header ("Advanced ›"): collapsed until clicked, its open state remembered by the
    page that draws it. Every field of the run names the same group. With ``within``, the group
    is drawn inside the section of that heading when it directly follows it (Voice Answer's
    "Advanced ›" inside After answering); otherwise it stands on its own. ``description`` is one line
    under the heading: the group's role on the page; ``info`` is the whole explanation behind an
    ⓘ at that line's end. With ``requires`` (a switch's key, as :attr:`ConfigField.requires`
    names one) the whole group is that switch's child: drawn one level under it, its rows one
    level deeper again, and hidden with every row while the switch is off (TODO 52).

    Attributes:
        title: The heading (a ``Text`` pair).
        collapsible: Whether the group folds away behind its header, closed by default.
        within: The heading of the section it sits inside (a ``Text`` pair), or ``""``.
        description: One line under the heading (a ``Text`` pair), or ``""``.
        info: The explanation behind the group's ⓘ (a ``Text`` pair), or ``""``.
        requires: The switch the whole group acts under, or ``""``.
    """

    title: str
    collapsible: bool = False
    within: str = ""
    description: str = ""
    info: str = ""
    requires: str = ""


@dataclass(frozen=True)
class ConfigField:
    """Declarative description of one configurable option, rendered by the settings GUI.

    ``label``, ``help`` and the ``choice_labels`` values are shown, so they are
    :class:`~omnia.core.language.i18n.Text` pairs (``Field(title=Text(...), description=Text(...))``);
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
        collapsible: Whether that group folds away behind its header (a :class:`Group`
            declared with ``collapsible=True``), collapsed until the learner opens it.
        within: The heading of the section that group is drawn inside (:attr:`Group.within`),
            or ``""``.
        section_help: The line under that group's heading (:attr:`Group.description`), or ``""``.
        section_info: The explanation behind that group's ⓘ (:attr:`Group.info`), or ``""``.
        section_requires: The switch that group acts under (:attr:`Group.requires`), or ``""``.
        requires: The key of a ``bool`` field (or a number, off at 0) in the same form that
            this one only acts under,
            or ``"<key>=<value>"`` for a ``choice`` field and the one value it acts under
            (``"mode=auto"``; several: ``"mode=auto|manual"``), or ``"<key>!=<value>"`` for every value but that one. While that
            switch is off (or another value is chosen), this
            field is hidden, never greyed: a toggle's child rows disappear (TODO 52), and the
            page indents each one a level deeper than the row it depends on. Its value is kept
            and saved as it is. ``""``: it always acts.
        allow_new: For a ``note_type``: a name the collection does not have yet may be typed,
            because the feature creates it the first time it is used. Without it, only an
            existing one can be picked (a stored name that has gone is still kept). A ``deck``
            or ``subdeck`` never takes typed text: its picker's **Add deck…** asks for the name.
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
        off_label: For a shortcut that stands for a key of Anki's own while none is recorded:
            what that reads as ("Default"). For a number whose 0 means "never": what that reads as ("Never"; a
            ``Text`` pair). The control is then a switch, with the number beside it while on;
            switching it off stores 0, exactly as typing 0 did.
        on_value: For such a number: the value it takes when switched on from 0, or None for
            its default (one step when the default is 0). A field off by default whose smallest
            value would be a trap (Force Again at 1 day) names a sensible one here.
        model_kind: For a ``model_source``: which kind of model it chooses, one of
            :data:`MODEL_SOURCE_KINDS` (what the control offers is that kind's providers).
        provider_key: For a ``model_source``: the settings key the chosen provider id is
            stored under, beside the model id this field stores. The two are one choice and
            are saved together; the provider's own field is not drawn as a row.
        mode_key: For a ``model_source``: the settings key where an endpoint runs the chosen
            model is stored under (``cpu`` / ``gpu``, ADR-067), the choice's third half; ``""``
            stores no mode. Not drawn as a row either.
        offers_default: For a ``model_source``: whether "Omnia's default" is offered, stored
            as a blank provider and model, and shown with what it resolves to now. Without it,
            only an explicit model can be chosen.
        per_note_type: Whether a note type may have its own value (ADR-090): the feature reads
            it per card, through ``core/components/config/note_types``, so the settings page
            offers it when editing for a note type. Opt-in: a field read once at enable (a
            shortcut, a model, a hook) would do nothing there.
        scoped_only: For a :attr:`per_note_type` field: it has no feature-wide value, only a
            note type's or a card's own (a field of THAT note type, say). Its section value is
            never read (``core/components/config/note_types.NoteTypeSettings`` reads the field's
            default instead), and the feature's own page shows a line pointing to the Note types
            / cards editor in place of its control.
        per_machine: Whether the value belongs to this computer (``machine.toml``, never
            synced): the same on every note type, and set from a note type's page as well,
            which writes this computer's value.
        required: For a field of a map entry: a blank value leaves the entry incomplete, which
            the page marks (the value is still saved; the feature says what it skips).
        guide: The guide heading the field's ⓘ links to ("See how →"), as
            ``<guide>/README.md#<anchor>`` (the English page; the reader's language follows);
            ``""``: none.
        guide_label: The words of that link (a ``Text`` pair, "Which models? →"), for a link
            that answers one question rather than explains the setting; ``""``: "See how →".
        voice_key: For a ``model_source`` of sound (``tts``): the settings key the chosen
            model's voice is stored under (``""``: it offers no voices).
        stands_in_for: For a :attr:`scoped_only` field: the key of the feature-wide row it takes
            the place of on a note type's or card's form (``"scoring_model"``, or a feature's
            own model row ``"ai_presets.stt"``), where that row would only be shown read-only.
            Its blank value reads that row's, so a scope that never picks one follows the
            feature-wide choice. The feature's own page does not draw it. ``""``: none.
        inline_with: For a number or a switch: the key of a number field of the same form
            drawn on THIS row, after this one's input and :attr:`inline_joiner` ("Grace: [2] s
            + [0.5] s per extra key phrase"); that field gets no row of its own, and this one's
            ⓘ explains both. Both are drawn as typed numbers. That field may name a third the
            same way, and so on: one row of numbers ("Hesitation: [5]% per hesitation, at most
            [15]%, a pause over [1.2] s counts"). On a switch, the number is drawn BEFORE the
            switch, which keeps its place at the row's end ("Ask for an item aloud: then wait
            [0.3] s [on]"); a number whose :attr:`requires` is that switch is hidden while it
            is off. ``""``: none.
        inline_joiner: The words before the joined input of an :attr:`inline_with` row ("+"; a
            ``Text`` pair).
        companion: For a switch: the key of one ``bool`` field of the same form drawn on THIS
            row as a tick box just before the switch, with its own title and ⓘ, and only while
            the switch is on ("Say it again when it was wrong: [✓] while the audio plays ⓘ
            [on]"); that field gets no row of its own and is saved under its own key. An
            ``item_sources`` row draws it on its title's line, shown while the row is
            ("Fields whose items move on [✓] Hide [3] s to recall them ⓘ"). A tick
            with a number of its own (:attr:`inline_with`) draws it after its words, as a small
            spinner shown while it is ticked. Its
            :attr:`status_from` line, when it has one, says why the box cannot act on this
            computer now: the box is drawn greyed with that line (and can still be ticked: the
            value is kept for where it can). ``""``: none.
        views: A view switch drawn on this field's row (:class:`Views`); its own control is
            shown in the first view only. ``None``: none.
        view: ``"<lead key>=<view>"``: this field is drawn only while that field's
            :attr:`views` switch shows that view (and, as ever, while its :attr:`requires`
            holds). ``""``: in every view.
        subtab: For a field of a view with sub-tabs (:attr:`Views.subtabs`): the sub-tab it
            is drawn on, by name; ``""`` or a name the view does not have: its first. A
            :attr:`requires` switch on another sub-tab of the same view does not hide the row:
            it is drawn greyed while that switch is off, with a line naming it.
        choice_unavailable: For a choice: ``{value: why}`` of the options that cannot be picked
            on this computer now; drawn greyed with that line. ``None``: every one can.
        listed: For a choice: its options were read from this computer when the form was drawn
            (its microphones), so it is always a dropdown, however few there are.
        segmented: For a choice of more than three: drawn as one segmented control anyway (an
            ordered scale read left to right, Voice Answer's Bias recognition), each option
            greyed with its reason when it cannot be picked. ``False``: a dropdown past three.
            With :attr:`choice_help`, of any length: tabs rather than cards, the picked one's
            line under them (Voice Answer's two ways of comparing sounds), and the rows only
            one of them has name it in :attr:`requires`. A stored value that is none of them (a
            newer build's) shows the default's tab: the feature must read it so too.
        action_label: A button drawn under the control (a ``Text`` pair, "Check level…"):
            pressing it asks the feature's :meth:`~omnia.core.plugin.Component.field_action`
            with the value on screen (Voice Answer's microphone check). ``""``: none.
        shared_note: For a field whose :attr:`requires` names a :attr:`scoped_only` field:
            the line its row carries on the feature's own page, where that switch has no
            value, so the row is shown with it rather than hidden (a ``Text`` pair, "Only for
            note types with key phrases"). ``""``: none.
        rules_folder: For an ``item_sources``: the ``user_files`` subfolder its Python rules
            are stored in (``voice_answer``), one plain folder name.
        status_from: Reads what is true on this computer now, for a muted line under the row
            (a ``Text`` pair, or ``""`` for none): called with the values the form is drawn
            with, each time it is drawn (Voice Answer's "Your microphone and speakers are the
            same Bluetooth headset"). On a switch, the line says why it cannot act on this
            computer now: the switch is drawn greyed with it (and can still be switched: the
            value is kept for where it can). Never stored. ``None``: no line.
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
    collapsible: bool = False
    within: str = ""
    section_help: str = ""
    section_info: str = ""
    section_requires: str = ""
    requires: str = ""
    allow_new: bool = False
    blank_label: str = ""
    entry_fields: tuple[ConfigField, ...] = ()
    unit: str = ""
    format: str = ""
    choice_help: Optional[Mapping[str, str]] = None
    off_label: str = ""
    on_value: Optional[float] = None
    model_kind: str = ""
    provider_key: str = ""
    mode_key: str = ""
    voice_key: str = ""
    offers_default: bool = False
    per_note_type: bool = False
    scoped_only: bool = False
    per_machine: bool = False
    required: bool = False
    guide: str = ""
    guide_label: str = ""
    stands_in_for: str = ""
    inline_with: str = ""
    inline_joiner: str = ""
    companion: str = ""
    views: Optional[Views] = None
    view: str = ""
    subtab: str = ""
    choice_unavailable: Optional[Mapping[str, str]] = None
    listed: bool = False
    segmented: bool = False
    action_label: str = ""
    shared_note: str = ""
    rules_folder: str = ""
    status_from: Optional[Callable[[Mapping[str, Any]], str]] = None

    @property
    def halves(self) -> tuple[str, ...]:
        """A model choice's other settings keys: its provider, and its mode and voice when it
        keeps them. Drawn and saved with it, never rows of their own."""
        return tuple(
            key for key in (self.provider_key, self.mode_key, self.voice_key) if key
        )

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
        if self.kind in ("note_type_map", "card_map") and not self.entry_fields:
            raise ValueError(f"A {self.kind} needs entry fields: {self.key!r}")
        # Python rules with nowhere to be kept, or kept outside ``user_files``: our own source.
        if self.kind == "item_sources" and not _RULES_FOLDER.fullmatch(
            self.rules_folder
        ):
            raise ValueError(
                f"An item_sources needs a rules_folder like 'voice_answer': {self.key!r}"
            )
        # The schema deriver already drops one; this says it once for a hand-written field.
        if self.step is not None and not self.step > 0:
            raise ValueError(f"A config field's step must be above zero: {self.step!r}")
        if self.format and self.format not in NUMBER_FORMATS:
            raise ValueError(f"Unknown number format: {self.format!r}")
        # A stand-in has no feature-wide value of its own: the row it replaces holds that one.
        if self.stands_in_for and not self.scoped_only:
            raise ValueError(f"A stand-in row must be scoped_only: {self.key!r}")
