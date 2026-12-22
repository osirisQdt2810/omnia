"""Study Path per bundle: a path per group of note types sharing settings (:class:`StudyPaths`).

Pure: no ``aqt``/``anki`` import.

A bundle that declares Study Path settings of its own (ADR-128) runs its own PATH: its note
types with its thresholds, daily caps, stage decks, day counter and map pane. Every other note
type Study Path is on runs on the default path (id ``""``): the section's own settings, and the
map under Interview Prep's pane, as before bundles had settings. Paths never share a note type,
so a topic tag two paths both use is counted by each over its own cards.

A path is three-stage (learn → practice → mock) when any of its note types, or a card template
of one, plays practice; otherwise it is two-stage (learn → mock) and its Mock cards wait for the
lessons themselves (:attr:`StudyPath.mock_waits_on`). A learner who later gives a note type of a
two-stage path the practice role makes it three-stage: its Mock cards then wait for practice
where their topic has practice cards, and still for the lessons where it has none (a bundle's
path only, ``mock_falls_back_to_lessons``: one practice card must not let every other topic's
Mock cards through with no lesson secure).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

from omnia.plugins.samples.sample.interview_prep.study_path.config import (
    StudyPathSettings,
)
from omnia.plugins.samples.sample.interview_prep.study_path.rules import Role

if TYPE_CHECKING:
    from omnia.core.components.config.base import PersistedModel
    from omnia.plugins.samples.sample.scope import FeatureScope

#: The default path's id: the note types no bundle with settings of its own claims.
DEFAULT_PATH = ""
#: Where the default path's map is drawn: Interview Prep's pane in the settings window.
DEFAULT_PANE = "sample:interview-prep"
#: A sample's pane id is this and its id (the settings window's, restated: plugins import no
#: GUI code).
_PANE_PREFIX = "sample:"

#: Per note type: its role and its card templates' own roles, as stored.
Entries = Mapping[str, tuple[Any, Mapping[str, Any]]]


@dataclass(frozen=True)
class StudyPath:
    """One path: the note types that share one set of Study Path settings.

    Attributes:
        id: The bundle whose settings it runs with; ``""`` for the default path.
        settings: Its settings.
        entries: Each note type Study Path is on here: its role and its card templates' roles.
    """

    id: str
    settings: StudyPathSettings
    entries: Entries = field(default_factory=dict)

    @property
    def mock_waits_on(self) -> Role:
        """What a Mock card waits for: practice when any card here practices, else the
        lessons (a two-stage path)."""
        for role, card_roles in self.entries.values():
            roles = [role, *dict(card_roles or {}).values()]
            if any(Role.read(value) is Role.PRACTICE for value in roles):
                return Role.PRACTICE
        return Role.LEARN

    @property
    def pane(self) -> str:
        """The settings pane its map is drawn in: its bundle's, or Interview Prep's."""
        return _PANE_PREFIX + self.id if self.id else DEFAULT_PANE


class StudyPaths:
    """Every path Study Path runs, the default one first.

    Args:
        paths: The paths, the default one first; one id each.
    """

    def __init__(self, paths: tuple[StudyPath, ...]) -> None:
        self._paths = {path.id: path for path in paths}

    @classmethod
    def of(cls, scope: FeatureScope) -> StudyPaths:
        """The paths of ``scope``: the default one, then one per bundle with settings of its
        own (in the scope's order), each with the note types it is on there.

        A bundle path is there even while none of its note types is on, so its pane says so
        instead of waiting for a map.
        """
        grouped: dict[str, dict[str, tuple[Any, dict[str, Any]]]] = {
            DEFAULT_PATH: {},
            **{bundle: {} for bundle in scope.bundles},
        }
        for name, entry in scope.entries.items():
            bundle = scope.bundle_of.get(name, DEFAULT_PATH)
            grouped.setdefault(bundle, {})[name] = (
                getattr(entry, "role", Role.NONE.value),
                dict(getattr(entry, "card_roles", {}) or {}),
            )
        return cls(
            tuple(
                StudyPath(path_id, _settings(scope, path_id), entries)
                for path_id, entries in grouped.items()
            )
        )

    def __iter__(self) -> Iterator[StudyPath]:
        """The paths, the default one first."""
        return iter(self._paths.values())

    def get(self, path_id: str) -> Optional[StudyPath]:
        """The path ``path_id``, or None when Study Path runs none of that id."""
        return self._paths.get(path_id)

    @property
    def default(self) -> StudyPath:
        """The default path (always there)."""
        return self._paths[DEFAULT_PATH]

    def entries(self) -> dict[str, tuple[Any, Mapping[str, Any]]]:
        """Every path's note types together, with their roles (they never overlap)."""
        return {name: entry for path in self for name, entry in path.entries.items()}


def _settings(scope: FeatureScope, path_id: str) -> StudyPathSettings:
    """The settings path ``path_id`` runs with; the model's defaults for another model."""
    found: PersistedModel = (
        scope.bundles.get(path_id, scope.settings) if path_id else scope.settings
    )
    return found if isinstance(found, StudyPathSettings) else StudyPathSettings()
