"""What a sample declares for Omnia's features: recommended settings, roles, fields, its own features."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from omnia.plugins.samples.sample_library.catalog.validation import (
    FEATURE_ID_RE,
    ManifestError,
    name_list,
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


_ROLE_KEYS = ("core_templates", "truth_templates", "relation_templates")


#: The answer-overlay keys a sample may set on its Word Mastery entry: the entry shape before
#: ADR-091, which Memory Stages translates on read. Restated from its
#: ``stages/legacy_entry.py`` (never imported, ADR-019; pinned by a test, ADR-027). The ``*_field`` keys name fields of the sample's note type.
OVERLAY_FIELD_KEYS = (
    "answer_field",
    "cue_field",
    "cue_phrases_field",
    "choices_field",
    "group_field",
    "distinct_field",
)


OVERLAY_TEXT_KEYS = (*OVERLAY_FIELD_KEYS, "answer_mode")


OVERLAY_SWITCH_KEY = "overlay"


OVERLAY_TEMPLATES_KEY = "overlay_templates"


@dataclass(frozen=True)
class WordMasteryRoles:
    """The sample's Word Mastery entry: its card templates' roles, and its answer overlay.

    The shape is that plugin's ``note_types`` entry (``core_templates`` /
    ``truth_templates`` / ``relation_templates``, plus the optional overlay keys
    :data:`OVERLAY_TEXT_KEYS`, ``overlay`` and ``overlay_templates``); see
    :class:`~omnia.plugins.samples.sample_library.install.ledger.NoteTypeEntryLink` for how it gets
    there without importing that plugin.

    Attributes:
        overlay: The overlay keys the manifest sets, as stored (strings, a bool, a
            ``{card type: bool}`` map).
    """

    core_templates: tuple[str, ...] = ()
    truth_templates: tuple[str, ...] = ()
    relation_templates: tuple[str, ...] = ()
    overlay: Mapping[str, Any] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        """True when the sample declares no roles and no overlay key at all."""
        return not (
            self.core_templates
            or self.truth_templates
            or self.relation_templates
            or self.overlay
        )

    def template_names(self) -> set[str]:
        """Every template the roles and the overlay switches name."""
        switches = self.overlay.get(OVERLAY_TEMPLATES_KEY, {})
        return {
            *self.core_templates,
            *self.truth_templates,
            *self.relation_templates,
            *switches,
        }

    def field_names(self) -> set[str]:
        """Every field the overlay keys name."""
        return {
            value
            for key, value in self.overlay.items()
            if key in OVERLAY_FIELD_KEYS and value
        }

    def merged_into(self, stored: Any) -> dict[str, Any]:
        """Return ``stored`` (one stored entry) with only what it LACKS filled in.

        A role list the user already has, an overlay key already stored (even an empty field
        name: "(none)" is a choice) and a card type's stored overlay switch are their decisions
        and are kept, as is everything else in the entry (``enabled``, keys a newer Omnia
        added). A stored ``overlay_templates`` that is not a map is left alone. A brand-new
        entry is enabled.
        """
        entry = dict(stored) if isinstance(stored, Mapping) else {"enabled": True}
        for key, names in zip(
            _ROLE_KEYS,
            (self.core_templates, self.truth_templates, self.relation_templates),
            strict=True,
        ):
            if names and not entry.get(key):
                entry[key] = list(names)
        for key, value in self.overlay.items():
            if key == OVERLAY_TEMPLATES_KEY and key in entry:
                switches = entry[key]
                if isinstance(switches, Mapping):
                    entry[key] = {**value, **switches}
            elif key not in entry:
                entry[key] = dict(value) if isinstance(value, Mapping) else value
        return entry

    @classmethod
    def from_dict(cls, data: Any) -> WordMasteryRoles:
        """Parse the manifest's ``word_mastery`` object (absent → nothing to set up)."""
        if data is None:
            return cls()
        if not isinstance(data, Mapping):
            raise ManifestError("'word_mastery' must be an object")
        known = {*_ROLE_KEYS, *OVERLAY_TEXT_KEYS, OVERLAY_SWITCH_KEY}
        unknown = sorted(set(data) - known - {OVERLAY_TEMPLATES_KEY})
        if unknown:
            raise ManifestError(f"word_mastery has unknown keys: {unknown}")
        return cls(
            core_templates=name_list(data, "core_templates"),
            truth_templates=name_list(data, "truth_templates"),
            relation_templates=name_list(data, "relation_templates"),
            overlay=_overlay_keys(data),
        )


def _overlay_keys(data: Mapping[str, Any]) -> dict[str, Any]:
    """The overlay keys of a manifest's ``word_mastery`` object, type-checked."""
    overlay: dict[str, Any] = {}
    for key in OVERLAY_TEXT_KEYS:
        if key in data:
            overlay[key] = string_value(data, key)
    if OVERLAY_SWITCH_KEY in data:
        if not isinstance(data[OVERLAY_SWITCH_KEY], bool):
            raise ManifestError("word_mastery 'overlay' must be true or false")
        overlay[OVERLAY_SWITCH_KEY] = data[OVERLAY_SWITCH_KEY]
    if OVERLAY_TEMPLATES_KEY in data:
        switches = data[OVERLAY_TEMPLATES_KEY]
        if not isinstance(switches, Mapping) or not all(
            isinstance(k, str) and isinstance(v, bool) for k, v in switches.items()
        ):
            raise ManifestError(
                "word_mastery 'overlay_templates' must map card types to true or false"
            )
        overlay[OVERLAY_TEMPLATES_KEY] = dict(switches)
    return overlay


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
