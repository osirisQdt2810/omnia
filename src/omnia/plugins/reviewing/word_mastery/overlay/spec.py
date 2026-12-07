"""One note type's answer-overlay settings: the stored keys and how they are read.

Pure: no ``aqt``/``anki`` imports, kept small on purpose. The config model, the settings
dialog and the reviewer glue all read these keys, and none of them should have to load the
overlay's question logic or its web assets to do so.

Stored keys in a ``word_mastery.note_types`` entry, all optional (ADR-010: absent means the
default, an unreadable value reads as the default and is kept in storage):
``answer_field``, ``cue_field``, ``choices_field``, ``cue_phrases_field``, ``group_field``,
``distinct_field`` (field names), ``answer_mode`` (``"type"``, the default, or ``"say"``),
``overlay`` (bool; absent: on whenever an answer field is named) and ``overlay_templates``
(``{card type: bool}``; absent: the role decides, see :data:`OVERLAY_DEFAULT_ROLES`).

An ``answer_mode`` this version does not know reads as ``"type"`` and is kept in storage as
written (ADR-010: a newer Omnia's mode survives an older device).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.plugins.reviewing.word_mastery.stages.roles import NoteTypeRoles

ANSWER_FIELD = "answer_field"
CUE_FIELD = "cue_field"
CHOICES_FIELD = "choices_field"
CUE_PHRASES_FIELD = "cue_phrases_field"
GROUP_FIELD = "group_field"
DISTINCT_FIELD = "distinct_field"
ANSWER_MODE = "answer_mode"
OVERLAY = "overlay"
OVERLAY_TEMPLATES = "overlay_templates"
#: Every overlay key, in the order the dialog draws their help pages.
OVERLAY_KEYS = (
    ANSWER_FIELD,
    ANSWER_MODE,
    CUE_FIELD,
    CUE_PHRASES_FIELD,
    CHOICES_FIELD,
    GROUP_FIELD,
    DISTINCT_FIELD,
    OVERLAY,
    OVERLAY_TEMPLATES,
)

#: ``answer_mode`` values: the produce format asks to type the answer, or to say it aloud.
MODE_TYPE = "type"
MODE_SAY = "say"
ANSWER_MODES = (MODE_TYPE, MODE_SAY)

#: Role keys (:func:`role_key`) whose card types get the overlay unless switched: the card
#: types that measure the note. The dialog's per-card-type default reads the same set.
OVERLAY_DEFAULT_ROLES = frozenset({"core", "truth"})


def role_key(template: str, roles: NoteTypeRoles) -> str:
    """``"relation"``, ``"truth"``, ``"core"`` or ``"unused"``: what ``template`` is for."""
    if roles.is_relation(template):
        return "relation"
    if roles.is_truth(template):
        return "truth"
    if roles.is_core(template):
        return "core"
    return "unused"


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mode(value: Any) -> str:
    """A known ``answer_mode``; anything else (absent, a newer mode) reads as typing."""
    text = _text(value)
    return text if text in ANSWER_MODES else MODE_TYPE


@dataclass(frozen=True)
class OverlaySpec:
    """One note type's overlay settings, read leniently from its stored entry.

    Attributes:
        answer_field: The field holding what the learner must recall; empty: no overlay.
        cue_field: A field holding a hint; empty: the answer's first letters.
        choices_field: A field holding wrong options; empty: other notes' answers.
        cue_phrases_field: A field listing the answer's key phrases; a cued card hides them
            in the answer. Empty: the cue field (or the first letters) is the hint.
        group_field: A field whose value groups notes (a section): wrong options come from
            the same group first.
        distinct_field: A field whose value no wrong option may share (a topic): notes with
            the same value often have answers that are also right.
        answer_mode: ``"type"`` or ``"say"``: how a produce card is answered, and whether a
            cued card is marked by the learner (see :attr:`spoken`).
        switched_on: The stored ``overlay`` flag, or None when it is not stored.
        templates: Card type -> overlay on/off, for the card types the user set explicitly.
    """

    answer_field: str = ""
    cue_field: str = ""
    choices_field: str = ""
    cue_phrases_field: str = ""
    group_field: str = ""
    distinct_field: str = ""
    answer_mode: str = MODE_TYPE
    switched_on: Optional[bool] = None
    templates: Mapping[str, bool] = field(default_factory=dict)

    @classmethod
    def of(cls, entry: Any) -> OverlaySpec:
        """Read a stored note-type entry; anything unreadable is the default."""
        if not isinstance(entry, Mapping):
            return cls()
        flag = entry.get(OVERLAY)
        stored = entry.get(OVERLAY_TEMPLATES)
        templates = (
            {k: v for k, v in stored.items() if isinstance(v, bool)}
            if isinstance(stored, Mapping)
            else {}
        )
        return cls(
            answer_field=_text(entry.get(ANSWER_FIELD)),
            cue_field=_text(entry.get(CUE_FIELD)),
            choices_field=_text(entry.get(CHOICES_FIELD)),
            cue_phrases_field=_text(entry.get(CUE_PHRASES_FIELD)),
            group_field=_text(entry.get(GROUP_FIELD)),
            distinct_field=_text(entry.get(DISTINCT_FIELD)),
            answer_mode=_mode(entry.get(ANSWER_MODE)),
            switched_on=flag if isinstance(flag, bool) else None,
            templates=templates,
        )

    @property
    def spoken(self) -> bool:
        """Answers are said aloud: produce asks to say it, a cued card is self-marked."""
        return self.answer_mode == MODE_SAY

    @property
    def active(self) -> bool:
        """An answer field is named and the overlay is not switched off."""
        return bool(self.answer_field) and self.switched_on is not False

    @staticmethod
    def default_for(template: str, roles: NoteTypeRoles) -> bool:
        """Whether ``template``'s role is one of :data:`OVERLAY_DEFAULT_ROLES`."""
        return role_key(template, roles) in OVERLAY_DEFAULT_ROLES

    def applies_to(self, template: str, roles: NoteTypeRoles) -> bool:
        """The overlay is drawn on ``template``'s cards."""
        if not self.active:
            return False
        explicit = self.templates.get(template)
        return explicit if explicit is not None else self.default_for(template, roles)

    def pool_fields(self) -> tuple[str, str, str]:
        """The fields the distractor pool reads per note: answer, group, distinct."""
        return (self.answer_field, self.group_field, self.distinct_field)

    def fields(self) -> list[str]:
        """The field names the overlay reads, the answer first (empty ones left out)."""
        named = (
            self.answer_field,
            self.cue_field,
            self.choices_field,
            self.cue_phrases_field,
            self.group_field,
            self.distinct_field,
        )
        return list(dict.fromkeys(name for name in named if name))
