"""What a sample declares for Omnia's features: recommended settings, roles, fields, its own features."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.plugins.samples.sample_library.catalog.validation import (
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
    "cue_phrases_field",
    "group_field",
    "distinct_field",
)


TEMPLATE_TEXT_KEYS = (*TEMPLATE_FIELD_KEYS, "answer_mode", "cue_style", "unlocks_after")

#: The swap lists: each a list of ``{"from": field, "to": field}`` (ADR-093).
TEMPLATE_SWAP_KEYS = ("front_swaps", "back_audio_swaps")


#: Every key of a template's table: the text ones, the swap lists, the swaps' share and mask.
TEMPLATE_KEYS = (*TEMPLATE_TEXT_KEYS, *TEMPLATE_SWAP_KEYS, "swap_share", "swap_mask")


@dataclass(frozen=True)
class WordMasteryEntry:
    """The sample's Memory Stages entry: a table of settings per card template.

    The shape is that plugin's ``note_types`` entry's ``templates`` map (ADR-091); see
    :class:`~omnia.plugins.samples.sample_library.install.ledger.NoteTypeEntryLink` for how it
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
                    names.update((pair["from"], pair["to"]))
        return names

    def merged_into(self, stored: Any) -> dict[str, Any]:
        """Return ``stored`` (one stored entry) with only what it LACKS filled in.

        A template key the learner already has is their decision and is kept, as is everything
        else in the entry (``enabled``, thresholds, keys a newer Omnia added). A stored
        template table that is not a table is left alone. A brand-new entry is enabled.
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
                if key not in merged:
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
    if "swap_mask" in table:
        if not isinstance(table["swap_mask"], bool):
            raise ManifestError(
                f"word_mastery template {name!r}: swap_mask must be true or false"
            )
        keys["swap_mask"] = table["swap_mask"]
    for key in TEMPLATE_SWAP_KEYS:
        if key in table:
            keys[key] = _swap_pairs(name, key, table[key])
    return keys


def _swap_pairs(name: str, key: str, value: Any) -> list[dict[str, str]]:
    """A swap list of a manifest's template table, type-checked."""
    if not isinstance(value, list):
        raise ManifestError(f"word_mastery template {name!r}: {key} must be a list")
    pairs = []
    for pair in value:
        if (
            not isinstance(pair, Mapping)
            or set(pair) != {"from", "to"}
            or not all(isinstance(pair[side], str) and pair[side] for side in pair)
            or pair["from"] == pair["to"]
        ):
            raise ManifestError(
                f"word_mastery template {name!r}: each {key} entry must be "
                '{"from": field, "to": another field}'
            )
        pairs.append({"from": pair["from"], "to": pair["to"]})
    return pairs


#: Voice Answer's per-note-type keys a sample may preset, restated from its ``NoteTypeFields``
#: (never imported, ADR-019; pinned by a test, ADR-027). ``answer_fields`` names fields of the
#: sample's note type comma-joined, in order; ``key_phrases_field`` names one.
VOICE_ANSWER_KEYS = ("answer_fields", "key_phrases_field")


@dataclass(frozen=True)
class VoiceAnswerFields:
    """The sample's Voice Answer entry: which of its fields a spoken answer is compared with.

    Voice Answer reads a card's model answer and key phrases from fields; which ones is a
    property of the note type, so the sample presets them for its own (the manifest's
    ``voice_answer`` object). The learner can still change them in Voice Answer's settings: an
    install only fills in what the stored entry lacks.

    Attributes:
        values: ``{key: value}`` for the keys of :data:`VOICE_ANSWER_KEYS` the manifest sets.
    """

    values: Mapping[str, str] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """True when the sample presets nothing for Voice Answer."""
        return not self.values

    def field_names(self) -> set[str]:
        """Every field the preset names."""
        names = {
            name.strip()
            for name in self.values.get("answer_fields", "").split(",")
            if name.strip()
        }
        key_phrases = self.values.get("key_phrases_field", "")
        return names | ({key_phrases} if key_phrases else set())

    def merged_into(self, stored: Any) -> dict[str, Any]:
        """Return ``stored`` (one stored entry) with only the keys it LACKS filled in.

        A key the entry already has is the learner's decision, an empty one included
        ("(none)" is a choice), and so is every key this build does not know. An entry that is
        not a table is read by Voice Answer as none, so it is replaced by the preset.
        """
        entry = dict(stored) if isinstance(stored, Mapping) else {}
        for key, value in self.values.items():
            entry.setdefault(key, value)
        return entry

    @classmethod
    def from_dict(cls, data: Any) -> VoiceAnswerFields:
        """Parse the manifest's ``voice_answer`` object (absent → nothing to preset)."""
        if data is None:
            return cls()
        if not isinstance(data, Mapping):
            raise ManifestError("'voice_answer' must be an object")
        unknown = sorted(set(data) - set(VOICE_ANSWER_KEYS))
        if unknown:
            raise ManifestError(f"voice_answer has unknown keys: {unknown}")
        return cls({key: string_value(data, key, required=False) for key in data})


@dataclass(frozen=True)
class SampleFeatureDecl:
    """One sample feature the sample's note type is meant to run with (ADR-040).

    Read from the manifest's ``features`` object, ``{feature id: {default_on, note_type}}``.
    Only the SHAPE is checked here: whether the id names a feature this build has, and whether
    the field names name the sample's fields, is the library's to check (an unknown feature is
    left unoffered, never a reason to refuse the sample). A key a newer Omnia adds inside one
    declaration is ignored.

    Attributes:
        feature_id: The sample feature's id.
        default_on: Whether the feature runs on the sample's installed note type until the
            learner decides otherwise.
        note_type: The defaults of the feature's per-note-type entry for the sample's note type
            (which of its fields to read), as written.
    """

    feature_id: str
    default_on: bool = True
    note_type: Mapping[str, Any] = field(default_factory=dict)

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
            declared.append(cls(feature_id, default_on, dict(note_type)))
        return tuple(declared)
