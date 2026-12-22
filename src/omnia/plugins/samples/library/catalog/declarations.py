"""What a sample declares for Omnia's features: recommended settings, roles, fields, its own features."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.core.language.notes.items import ItemSource
from omnia.plugins.samples.library.catalog.validation import (
    FEATURE_ID_RE,
    ManifestError,
    string_value,
)


@dataclass(frozen=True)
class RecommendedSetting:
    """One line of a sample's recommended setup (never applied).

    Kept as the manifest's record of it; what the learner reads is the guide's first
    How-to-use step, the one place the setup is written for them.
    """

    card: str
    feature: str
    setting: str
    why: str = ""


#: The keys a sample may set in one card template's table of its Memory Stages entry, restated
#: from that plugin's ``stages/template_spec.py`` (never imported, ADR-019; pinned by a test,
#: ADR-027). The ``*_field`` text keys and both sides of each swap pair name fields of the
#: sample's note type; ``unlocks_after`` names one of its card templates.
TEMPLATE_FIELD_KEYS = (
    "answer_field",
    "choices_field",
    "group_field",
    "distinct_field",
)


TEMPLATE_TEXT_KEYS = (*TEMPLATE_FIELD_KEYS, "cue_style", "unlocks_after")

#: The swap lists: each a list of groups ``{"from": field, "to": field, "both": bool,
#: "with": [{"from", "to", "both"}, …]}`` (ADR-093; ``both`` and ``with`` optional).
TEMPLATE_SWAP_KEYS = ("front_swaps", "back_swaps")
#: The older names a learner may hold a template key under (read while the key is absent):
#: a sample never fills a key they already set this way.
_STORED_AS: Mapping[str, tuple[str, ...]] = {
    "back_swaps": ("back_audio_swaps", "back_audio"),
    "front_swaps": ("swap_from", "swap_to"),
}


#: The forms a card template ticks (``{"choice": bool, "cue": bool, "type": bool}``).
TEMPLATE_FORMS_KEY = "forms"
#: A card template's Level 2: thresholds, the ladder and its targets, each naming a field and
#: a Sound field of the sample's note type. A sample ships no code: its targets read their items
#: the Auto or the Regex way.
TEMPLATE_LEVEL_TWO_KEY = "level_two"
_FORMS = frozenset({"choice", "cue", "type"})
_LEVEL_TWO = frozenset(
    {
        "entry_stability_days",
        "entry_retrievability",
        "targets",
        "move_up_after",
        "move_down_after",
        "forms",
    }
)
_TARGET = frozenset(
    {"id", "label", "field", "items", "answer_part", "sound_field", "no_clip"}
)
_TARGET_FIELDS = ("field", "sound_field")
_SAMPLE_RULES = frozenset({"auto", "regex"})


#: When the swaps start, if not at the type level (``swap_by_type`` false): S in days, R 0..1.
TEMPLATE_SWAP_THRESHOLDS = {"swap_stability_days": 36_500.0, "swap_retrievability": 1.0}
#: Every key of a template's table: the text ones, the swap lists, the swaps' share, mask and
#: thresholds, the forms and Level 2.
TEMPLATE_KEYS = (
    *TEMPLATE_TEXT_KEYS,
    *TEMPLATE_SWAP_KEYS,
    "swap_share",
    "swap_mask",
    "swap_by_type",
    *TEMPLATE_SWAP_THRESHOLDS,
    TEMPLATE_FORMS_KEY,
    TEMPLATE_LEVEL_TWO_KEY,
)


@dataclass(frozen=True)
class WordMasteryEntry:
    """The sample's Memory Stages entry: a table of settings per card template.

    The shape is that plugin's ``note_types`` entry's ``templates`` map (ADR-091); see
    :class:`~omnia.plugins.samples.library.install.ledger.NoteTypeEntryLink` for how it
    gets there without importing that plugin.

    Attributes:
        templates: Card template -> its keys (:data:`TEMPLATE_KEYS`), as stored.
    """

    templates: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """True when the sample sets nothing up."""
        return not self.templates

    def template_names(self) -> set[str]:
        """Every card template the entry names: its tables and what they open after."""
        named = set(self.templates)
        for table in self.templates.values():
            after = table.get("unlocks_after")
            if after:
                named.add(after)
        return named

    def field_names(self) -> set[str]:
        """Every field the entry names."""
        names: set[str] = set()
        for table in self.templates.values():
            names.update(
                value
                for key, value in table.items()
                if key in TEMPLATE_FIELD_KEYS and value
            )
            for key in TEMPLATE_SWAP_KEYS:
                for pair in table.get(key, ()):
                    for row in (pair, *pair.get("with", ())):
                        names.update((row["from"], row["to"]))
            for target in table.get(TEMPLATE_LEVEL_TWO_KEY, {}).get("targets", ()):
                names.update(target[k] for k in _TARGET_FIELDS if target.get(k))
        return names

    def merged_into(self, stored: Any) -> dict[str, Any]:
        """Return ``stored`` (one stored entry) with only what it LACKS filled in.

        A template key the learner already has is their decision and is kept, as is everything
        else in the entry (``enabled``, thresholds, keys a newer Omnia added); so is a key they
        hold under its older name (:data:`_STORED_AS`: ``back_audio_swaps`` for ``back_swaps``),
        which is what Memory Stages reads while the new one is absent. A stored template table
        that is not a table is left alone. A brand-new entry is enabled.
        """
        entry = dict(stored) if isinstance(stored, Mapping) else {"enabled": True}
        if not self.templates:
            return entry
        current = entry.get("templates")
        if current is not None and not isinstance(current, Mapping):
            return entry
        tables = dict(current or {})
        for name, keys in self.templates.items():
            table = tables.get(name)
            if table is not None and not isinstance(table, Mapping):
                continue
            merged = dict(table or {})
            for key, value in keys.items():
                held = (key, *_STORED_AS.get(key, ()))
                if not any(name in merged for name in held):
                    merged[key] = (
                        [dict(v) if isinstance(v, Mapping) else v for v in value]
                        if isinstance(value, (list, tuple))
                        else value
                    )
            tables[name] = merged
        entry["templates"] = tables
        return entry

    @classmethod
    def from_dict(cls, data: Any) -> WordMasteryEntry:
        """Parse the manifest's ``word_mastery`` object (absent → nothing to set up)."""
        if data is None:
            return cls()
        if not isinstance(data, Mapping):
            raise ManifestError("'word_mastery' must be an object")
        unknown = sorted(set(data) - {"templates"})
        if unknown:
            raise ManifestError(f"word_mastery has unknown keys: {unknown}")
        tables = data.get("templates", {})
        if not isinstance(tables, Mapping):
            raise ManifestError("word_mastery 'templates' must be an object")
        return cls(
            {str(name): _template_keys(name, table) for name, table in tables.items()}
        )


class FieldRenameSeed:
    """Renames the fields a sample retired inside a stored Memory Stages entry (ADR-102).

    A learner's entry may name a field an update removes or renames (a back audio swap
    ``Definition (audio filename) -> Example 1 (audio filename)`` copied from an older version
    of the sample). Left alone it would name fields that are gone, and the sample's own
    swaps would never be filled in over it (``merged_into`` keeps what the learner has). Each
    ``*_field`` value and each side of each swap (the older ``swap_from``/``swap_to`` and
    ``back_audio`` slots too) is renamed to its successor; every other key is kept as stored. Written with ``NoteTypeEntryLink`` only when an entry exists.
    """

    def __init__(self, renames: Mapping[str, str]) -> None:
        """``renames``: ``{retired field: the field that now holds its content}``."""
        self._renames = dict(renames)

    @property
    def is_empty(self) -> bool:
        """True when nothing is renamed."""
        return not self._renames

    def merged_into(self, stored: Any) -> dict[str, Any]:
        """``stored`` with every retired field name replaced (a non-map entry: unchanged)."""
        entry = dict(stored) if isinstance(stored, Mapping) else {}
        tables = entry.get("templates")
        if not isinstance(tables, Mapping):
            return entry
        entry["templates"] = {
            name: self._renamed(table) if isinstance(table, Mapping) else table
            for name, table in tables.items()
        }
        return entry

    def _renamed(self, table: Mapping[str, Any]) -> dict[str, Any]:
        out = dict(table)
        for key in TEMPLATE_FIELD_KEYS:
            value = out.get(key)
            if isinstance(value, str) and value in self._renames:
                out[key] = self._renames[value]
        # The swap lists under today's names and the older one a learner may still hold.
        for key in (*TEMPLATE_SWAP_KEYS, "back_audio_swaps"):
            pairs = out.get(key)
            if isinstance(pairs, list):
                out[key] = [self._pair(pair) for pair in pairs]
        # The swaps before ADR-093: a front pair as two names, the back as three slots.
        for key in ("swap_from", "swap_to"):
            value = out.get(key)
            if isinstance(value, str) and value in self._renames:
                out[key] = self._renames[value]
        slots = out.get("back_audio")
        if isinstance(slots, list):
            out["back_audio"] = [
                self._renames.get(slot, slot) if isinstance(slot, str) else slot
                for slot in slots
            ]
        level_two = out.get(TEMPLATE_LEVEL_TWO_KEY)
        if isinstance(level_two, Mapping) and isinstance(
            level_two.get("targets"), list
        ):
            out[TEMPLATE_LEVEL_TWO_KEY] = {
                **level_two,
                "targets": [self._target(t) for t in level_two["targets"]],
            }
        return out

    def _target(self, target: Any) -> Any:
        if not isinstance(target, Mapping):
            return target
        renamed = dict(target)
        for key in _TARGET_FIELDS:
            value = renamed.get(key)
            if isinstance(value, str) and value in self._renames:
                renamed[key] = self._renames[value]
        return renamed

    def _pair(self, pair: Any) -> Any:
        if not isinstance(pair, Mapping):
            return pair
        renamed = dict(pair)
        for side in ("from", "to"):
            value = renamed.get(side)
            if isinstance(value, str) and value in self._renames:
                renamed[side] = self._renames[value]
        links = renamed.get("with")
        if isinstance(links, list):
            renamed["with"] = [self._pair(link) for link in links]
        return renamed


def _template_keys(name: str, table: Any) -> dict[str, Any]:
    """One template's table of a manifest's ``word_mastery`` object, type-checked."""
    if not isinstance(table, Mapping):
        raise ManifestError(f"word_mastery template {name!r} must be an object")
    unknown = sorted(set(table) - set(TEMPLATE_KEYS))
    if unknown:
        raise ManifestError(
            f"word_mastery template {name!r} has unknown keys: {unknown}"
        )
    keys: dict[str, Any] = {}
    for key in TEMPLATE_TEXT_KEYS:
        if key in table:
            keys[key] = string_value(table, key)
    if "swap_share" in table:
        share = table["swap_share"]
        if (
            isinstance(share, bool)
            or not isinstance(share, (int, float))
            or not 0 <= share <= 1
        ):
            raise ManifestError(
                f"word_mastery template {name!r}: swap_share must be 0..1"
            )
        keys["swap_share"] = float(share)
    for flag in ("swap_mask", "swap_by_type"):
        if flag in table:
            if not isinstance(table[flag], bool):
                raise ManifestError(
                    f"word_mastery template {name!r}: {flag} must be true or false"
                )
            keys[flag] = table[flag]
    for key, top in TEMPLATE_SWAP_THRESHOLDS.items():
        if key in table:
            value = table[key]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 <= value <= top
            ):
                raise ManifestError(
                    f"word_mastery template {name!r}: {key} must be 0..{top:g}"
                )
            keys[key] = float(value)
    for key in TEMPLATE_SWAP_KEYS:
        if key in table:
            keys[key] = _swap_pairs(name, key, table[key])
    if TEMPLATE_FORMS_KEY in table:
        keys[TEMPLATE_FORMS_KEY] = _forms(name, table[TEMPLATE_FORMS_KEY])
    if TEMPLATE_LEVEL_TWO_KEY in table:
        keys[TEMPLATE_LEVEL_TWO_KEY] = _level_two(name, table[TEMPLATE_LEVEL_TWO_KEY])
    return keys


def _forms(name: str, value: Any) -> dict[str, bool]:
    """A template's form ticks, type-checked."""
    if (
        not isinstance(value, Mapping)
        or not set(value) <= _FORMS
        or not all(isinstance(v, bool) for v in value.values())
    ):
        raise ManifestError(
            f"word_mastery template {name!r}: forms must be an object of "
            "choice/cue/type set to true or false"
        )
    return dict(value)


def _level_two(name: str, value: Any) -> dict[str, Any]:
    """A template's Level 2, type-checked: its keys known, each target naming a field."""
    if not isinstance(value, Mapping) or not set(value) <= _LEVEL_TWO:
        raise ManifestError(
            f"word_mastery template {name!r}: level_two has unknown keys or is not an "
            "object"
        )
    targets = value.get("targets", [])
    if not isinstance(targets, list):
        raise ManifestError(f"word_mastery template {name!r}: targets must be a list")
    for target in targets:
        rules = (
            [target.get(k) for k in ("items", "answer_part")]
            if isinstance(target, Mapping)
            else []
        )
        if (
            not isinstance(target, Mapping)
            or not set(target) <= _TARGET
            or not isinstance(target.get("field"), str)
            or not target["field"]
            or any(
                rule is not None
                and (
                    not isinstance(rule, Mapping)
                    or rule.get("mode") not in _SAMPLE_RULES
                )
                for rule in rules
            )
        ):
            raise ManifestError(
                f"word_mastery template {name!r}: each Level 2 target names its field, "
                "and reads it the auto or the regex way"
            )
    out = {**value, "targets": [dict(target) for target in targets]}
    if "forms" in value:
        out["forms"] = _forms(name, value["forms"])
    return out


def _swap_pairs(name: str, key: str, value: Any) -> list[dict[str, Any]]:
    """A swap list of a manifest's template table, type-checked: its groups, written out."""
    if not isinstance(value, list):
        raise ManifestError(f"word_mastery template {name!r}: {key} must be a list")
    groups = []
    for pair in value:
        head = _swap_row(name, key, pair, {"from", "to", "both", "with"})
        links = pair.get("with", [])
        if not isinstance(links, list):
            raise ManifestError(
                f"word_mastery template {name!r}: a {key} group's with must be a list"
            )
        head["with"] = [
            _swap_row(name, key, link, {"from", "to", "both"}) for link in links
        ]
        groups.append(head)
    return groups


def _swap_row(name: str, key: str, row: Any, allowed: set[str]) -> dict[str, Any]:
    """One pair of a swap group (``{from, to, both}``), type-checked."""
    if (
        not isinstance(row, Mapping)
        or not {"from", "to"} <= set(row) <= allowed
        or not all(isinstance(row[side], str) and row[side] for side in ("from", "to"))
        or row["from"] == row["to"]
        or not isinstance(row.get("both", False), bool)
    ):
        raise ManifestError(
            f"word_mastery template {name!r}: each {key} entry must be "
            '{"from": field, "to": another field} (optionally "both" and "with")'
        )
    out: dict[str, Any] = {"from": row["from"], "to": row["to"]}
    if row.get("both"):
        out["both"] = True
    return out


#: Voice Answer's settings a sample may preset for its note type, restated from its settings
#: model (never imported, ADR-019; pinned by a test, ADR-027). ``answer_fields`` names fields of
#: the sample's note type comma-joined, in order; ``key_phrases_field`` names one. A preset
#: written this way is for every card of the note type.
VOICE_ANSWER_KEYS = ("answer_fields", "key_phrases_field")
#: What a preset may set for one card instead (``cards``: ``{card template or "*": {…}}``, "*"
#: being every card, ADR-095): the keys above plus the language, the mode, stemming, and
#: moving on from the back by voice: "Say a word to move on" and the fields whose items move on
#: (``done_items``: ``[{"field", "items", "answer_part"}]``, :class:`ItemSource` tables).
VOICE_CARD_KEYS = (
    *VOICE_ANSWER_KEYS,
    "language",
    "mode",
    "stem",
    "done_enabled",
    "done_items",
)
#: The per-card keys that take true or false, and the one that lists item sources.
_SWITCH_KEYS = ("stem", "done_enabled")
_DONE_ITEMS = "done_items"
#: The manifest's key for per-card presets, and its "every card" preset.
_CARDS = "cards"
_ALL_CARDS = "*"


@dataclass(frozen=True)
class VoiceAnswerFields:
    """The sample's Voice Answer preset: which cards it runs on, and what each is compared with.

    Voice Answer reads a card's model answer and key phrases from fields; which ones is a
    setting its note type, or one card of it, may have its own of (Note types / cards), so the
    sample presets them for its own (the manifest's ``voice_answer`` object): either the keys
    alone, for every card, or ``cards``, one preset per card template it answers by voice
    (``"*"``: every card). :meth:`scopes` says what each scope gets, and :meth:`switches`
    which of them Voice Answer runs on. The learner can still change them in Voice Answer's
    settings: an install only fills in what a scope lacks.

    Attributes:
        values: ``{key: value}`` for the keys of :data:`VOICE_ANSWER_KEYS` the manifest sets.
        cards: ``{card template or "*": {key: value}}`` (keys of :data:`VOICE_CARD_KEYS`).
    """

    values: Mapping[str, str] = field(default_factory=dict)
    cards: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """True when the sample presets nothing for Voice Answer."""
        return not self.values and not self.cards

    def field_names(self) -> set[str]:
        """Every field the preset names."""
        names: set[str] = set()
        for setup in (self.values, *self.cards.values()):
            names |= {
                name.strip()
                for name in str(setup.get("answer_fields", "")).split(",")
                if name.strip()
            }
            key_phrases = setup.get("key_phrases_field", "")
            names |= {key_phrases} if key_phrases else set()
            names |= {source["field"] for source in setup.get(_DONE_ITEMS, ())}
        return names

    def template_names(self) -> set[str]:
        """Every card template the preset ticks by name ("*", every card, is none)."""
        return {name for name in self.cards if name != _ALL_CARDS}

    def scopes(self) -> dict[str, dict[str, Any]]:
        """``{scope: values}``: ``""`` for the note type, else a card template's name.

        The keys alone, or ``"*"``, are the note type's. Naming cards gives the note type a
        scope of its own too (nothing preset in it), so it can be switched off
        (:meth:`switches`).
        """
        if not self.cards:
            return {"": dict(self.values)} if self.values else {}
        if _ALL_CARDS in self.cards:
            return {"": dict(self.cards[_ALL_CARDS])}
        scopes: dict[str, dict[str, Any]] = {"": {}}
        for name, preset in self.cards.items():
            scopes[name] = dict(preset)
        return scopes

    def switches(self) -> dict[str, bool]:
        """``{scope: on}``: whether Voice Answer runs on each scope of :meth:`scopes`.

        Naming cards answers only those by voice: the note type is switched off, and each named
        card on. Otherwise every card is answered (``{}``: no switch).
        """
        if not self.cards or _ALL_CARDS in self.cards:
            return {}
        return {"": False, **{name: True for name in self.cards}}

    @classmethod
    def from_dict(cls, data: Any) -> VoiceAnswerFields:
        """Parse the manifest's ``voice_answer`` object (absent → nothing to preset)."""
        if data is None:
            return cls()
        if not isinstance(data, Mapping):
            raise ManifestError("'voice_answer' must be an object")
        unknown = sorted(set(data) - {*VOICE_ANSWER_KEYS, _CARDS})
        if unknown:
            raise ManifestError(f"voice_answer has unknown keys: {unknown}")
        if _CARDS in data and set(data) != {_CARDS}:
            raise ManifestError("voice_answer: 'cards' stands alone")
        values = {
            key: string_value(data, key, required=False)
            for key in data
            if key != _CARDS
        }
        return cls(values, _cards(data.get(_CARDS)))


def _cards(value: Any) -> dict[str, dict[str, Any]]:
    """The manifest's per-card setups, type-checked (absent: none)."""
    if value is None:
        return {}
    if not isinstance(value, Mapping) or not value:
        raise ManifestError("voice_answer: 'cards' must map card templates to objects")
    cards: dict[str, dict[str, Any]] = {}
    for name, setup in value.items():
        if not isinstance(setup, Mapping):
            raise ManifestError(f"voice_answer card {name!r} must be an object")
        unknown = sorted(set(setup) - set(VOICE_CARD_KEYS))
        if unknown:
            raise ManifestError(
                f"voice_answer card {name!r} has unknown keys: {unknown}"
            )
        cards[str(name)] = {key: _card_value(name, key, setup) for key in setup}
    if _ALL_CARDS in cards and len(cards) > 1:
        raise ManifestError("voice_answer: '*' (every card) stands alone in 'cards'")
    return cards


def _card_value(name: str, key: str, setup: Mapping[str, Any]) -> Any:
    """One per-card value, type-checked: a switch, the item sources, else a string."""
    value = setup[key]
    if key in _SWITCH_KEYS:
        if not isinstance(value, bool):
            raise ManifestError(
                f"voice_answer card {name!r}: {key!r} must be true or false"
            )
        return value
    if key == _DONE_ITEMS:
        sources = (
            [ItemSource.of(entry) for entry in value] if isinstance(value, list) else []
        )
        if not isinstance(value, list) or not all(sources):
            raise ManifestError(
                f"voice_answer card {name!r}: {key!r} must list objects that name a field"
            )
        return [source.stored() for source in sources if source]
    return string_value(setup, key, required=False)


@dataclass(frozen=True)
class SampleFeatureDecl:
    """One sample feature the sample's note type is meant to run with (ADR-040).

    Read from the manifest's ``features`` object, ``{feature id: {default_on, note_type}}``.
    Only the SHAPE is checked here: whether the id names a feature this build has, and whether
    the field names name the sample's fields, is the library's to check (an unknown feature is
    left unoffered, never a reason to refuse the sample). A key a newer Omnia adds inside one
    declaration is ignored.

    A bundle (ADR-107) declares a feature for its members' note types instead:
    ``{default_on, members: {member id: entry defaults}, defaults: {...}}``, each member's
    installed note type then getting its own entry (:meth:`for_member`). A bundle that names
    ``defaults`` runs the feature on its members with settings of its own (ADR-128): those
    defaults, under what the learner stored for that bundle. Only a bundle may name them
    (:class:`~.manifest.SampleManifest` refuses them elsewhere).

    Attributes:
        feature_id: The sample feature's id.
        default_on: Whether the feature runs on the sample's installed note type until the
            learner decides otherwise.
        note_type: The defaults of the feature's per-note-type entry for the sample's note type
            (which of its fields to read), as written.
        members: A bundle's entry defaults, by member sample id.
        defaults: A bundle's own feature-wide defaults, as written (a key this build does not
            know rides along, ADR-010); empty: its members share the feature's settings.
    """

    feature_id: str
    default_on: bool = True
    note_type: Mapping[str, Any] = field(default_factory=dict)
    members: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    defaults: Mapping[str, Any] = field(default_factory=dict)

    def for_member(self, member_id: str) -> SampleFeatureDecl:
        """The declaration as it reads on member ``member_id``'s note type."""
        return SampleFeatureDecl(
            self.feature_id, self.default_on, dict(self.members.get(member_id, {}))
        )

    @classmethod
    def all_from(cls, data: Any) -> tuple[SampleFeatureDecl, ...]:
        """Parse the manifest's ``features`` object (absent → the sample declares none)."""
        if data is None:
            return ()
        if not isinstance(data, Mapping):
            raise ManifestError("'features' must map a feature id to an object")
        declared = []
        for feature_id, body in data.items():
            if not isinstance(feature_id, str) or not FEATURE_ID_RE.match(feature_id):
                raise ManifestError(
                    f"'features' key {feature_id!r} is not a feature id"
                )
            if not isinstance(body, Mapping):
                raise ManifestError(f"feature {feature_id!r} must be an object")
            default_on = body.get("default_on", True)
            if not isinstance(default_on, bool):
                raise ManifestError(
                    f"feature {feature_id!r}: 'default_on' must be true or false"
                )
            note_type = body.get("note_type", {})
            if not isinstance(note_type, Mapping):
                raise ManifestError(
                    f"feature {feature_id!r}: 'note_type' must be an object"
                )
            members = body.get("members", {})
            if not isinstance(members, Mapping) or not all(
                isinstance(entry, Mapping) for entry in members.values()
            ):
                raise ManifestError(
                    f"feature {feature_id!r}: 'members' must map a sample id to an object"
                )
            defaults = body.get("defaults", {})
            if not isinstance(defaults, Mapping):
                raise ManifestError(
                    f"feature {feature_id!r}: 'defaults' must be an object"
                )
            declared.append(
                cls(
                    feature_id,
                    default_on,
                    dict(note_type),
                    {str(k): dict(v) for k, v in members.items()},
                    dict(defaults),
                )
            )
        return tuple(declared)
