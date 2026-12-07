"""A sample's changelog: what each version changed, in the learner's words (:class:`ChangeLog`).

The manifest's optional ``changes`` list holds one entry per version::

    {"version": "1.1.2", "en": ["…", "…"], "vi": ["…", "…"]}

Each bullet says what the learner will notice on their cards, never how it was built. The
Vietnamese list pairs with the English one bullet for bullet; a bullet with no Vietnamese reads
English in both languages. The library shows the entries newer than the installed version
before the learner presses Update.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample_library.domain.catalog.validation import (
    ManifestError,
    parse_version,
    string_value,
)


@dataclass(frozen=True)
class SampleChange:
    """One version's entry: its version and its bullets (each a ``Text`` pair)."""

    version: str
    notes: tuple[Text, ...]

    @classmethod
    def from_dict(cls, data: Any) -> SampleChange:
        """Parse one ``changes`` entry.

        Raises:
            ManifestError: Not an object, a bad version, or no English bullet.
        """
        if not isinstance(data, Mapping):
            raise ManifestError("each 'changes' entry must be an object")
        version = string_value(data, "version")
        parse_version(version)
        english = _bullets(data, "en")
        if not english:
            raise ManifestError(f"'changes' {version} needs at least one 'en' bullet")
        vietnamese = _bullets(data, "vi")
        return cls(
            version=version,
            notes=tuple(
                Text(en, vietnamese[i] if i < len(vietnamese) else en)  # i18n: keep
                for i, en in enumerate(english)
            ),
        )


@dataclass(frozen=True)
class ChangeLog:
    """Every version's entry, newest first."""

    entries: tuple[SampleChange, ...] = ()

    @classmethod
    def from_value(cls, value: Any) -> ChangeLog:
        """Parse the manifest's ``changes`` (absent: an empty log).

        Raises:
            ManifestError: Not a list, a bad entry, or one version listed twice.
        """
        if value is None:
            return cls()
        if not isinstance(value, list):
            raise ManifestError("'changes' must be a list of objects")
        entries = [SampleChange.from_dict(item) for item in value]
        versions = [parse_version(entry.version) for entry in entries]
        if len(set(versions)) != len(versions):
            raise ManifestError("'changes' lists a version twice")
        return cls(
            tuple(
                sorted(
                    entries,
                    key=lambda entry: parse_version(entry.version),
                    reverse=True,
                )
            )
        )

    def get(self, version: str) -> Optional[SampleChange]:
        """The entry of ``version`` (``1.1`` and ``1.1.0`` are one version), or None."""
        try:
            wanted = parse_version(version)
        except ManifestError:
            return None
        return next(
            (e for e in self.entries if parse_version(e.version) == wanted), None
        )

    def newer_than(self, version: str) -> tuple[SampleChange, ...]:
        """The entries newer than ``version``, newest first (an unparsable one: every entry)."""
        try:
            installed = parse_version(version)
        except ManifestError:
            return self.entries
        return tuple(e for e in self.entries if parse_version(e.version) > installed)


def _bullets(data: Mapping[str, Any], key: str) -> list[str]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(
        isinstance(v, str) and v.strip() for v in value
    ):
        raise ManifestError(f"'changes' {key!r} must be a list of non-empty strings")
    return value
