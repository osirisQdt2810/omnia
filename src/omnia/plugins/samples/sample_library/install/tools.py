"""Copying a sample's user tools into ``user_files/tools/`` without clobbering the user's.

A user tool is a plain ``<slug>.py`` file that Smart Notes loads (and that the user may have
opened and edited — that is what the Tools tab is for). Copying a sample over it would throw
that work away, so every file is classified first and only the unambiguous cases are written
without asking:

* **new** — no such file here: written;
* **same** — the file already holds exactly the sample's text: left alone;
* **update** — the file differs, but it is byte-for-byte what THIS library installed last time
  (its fingerprint is in the install record), so the user never touched it: replaced;
* **conflict** — the file differs from the sample AND from anything the library installed: the
  user changed it, or wrote their own tool with that name. Replaced only when the user says so,
  and then the old file is kept beside it as ``<slug>.py.bak`` (a name Smart Notes' loader,
  which reads ``*.py``, never picks up).

Sample tools ship inside the add-on itself, so installing one is the add-on installing its own
code — the same trust as every other file in it. This is NOT the path for a tool from someone
else's machine; that goes through Smart Notes' read-and-run review (ADR-013).

Pure logic over an injected directory — no ``aqt``/``anki``.
"""

from __future__ import annotations

import enum
import hashlib
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from omnia.plugins.samples.sample_library.install.smart_notes_entry import TOOL_SLUG_RE


def fingerprint(text: str) -> str:
    """A stable digest of a tool's text (what the install record remembers)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class ToolChange(enum.Enum):
    """How one sample tool relates to the file already in the tools folder."""

    NEW = "new"
    SAME = "same"
    UPDATE = "update"
    CONFLICT = "conflict"


@dataclass(frozen=True)
class ToolAction:
    """One tool's planned copy."""

    slug: str
    change: ToolChange


@dataclass
class ToolCopyResult:
    """What a copy did.

    Attributes:
        written: Slugs whose file now holds the sample's text (new, updated, or replaced).
        unchanged: Slugs that already held it.
        kept: Conflicting slugs left as the user had them.
        backups: ``{slug: backup file}`` for every replaced conflict.
        failed: ``{slug: reason}`` for a file that could not be written.
    """

    written: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)
    backups: dict[str, Path] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)

    def installed_fingerprints(self, sources: Mapping[str, str]) -> dict[str, str]:
        """``{slug: fingerprint}`` of the sample text now on disk (for the install record).

        A kept conflict is left out on purpose: the file there is the user's, and recording
        the sample's fingerprint for it would make the NEXT update treat it as untouched and
        overwrite it without asking.
        """
        return {
            slug: fingerprint(sources[slug])
            for slug in [*self.written, *self.unchanged]
        }


class UserToolFolder:
    """The user tools folder (``user_files/tools/``), injected so tests use ``tmp_path``."""

    def __init__(self, directory: Path) -> None:
        self._directory = Path(directory)

    @property
    def directory(self) -> Path:
        """The folder the tools live in."""
        return self._directory

    def path_for(self, slug: str) -> Path:
        """``<slug>.py`` in the folder; the slug is validated, so it cannot escape it."""
        if not TOOL_SLUG_RE.match(slug):
            raise ValueError(f"{slug!r} is not a usable tool name")
        return self._directory / f"{slug}.py"

    def read(self, slug: str) -> str | None:
        """The tool's current text, or None when there is no such file."""
        path = self.path_for(slug)
        # ``replace``: a file that is not valid UTF-8 is still the user's, and only has to
        # compare as DIFFERENT from the sample's text — which it does — to be protected.
        return (
            path.read_text(encoding="utf-8", errors="replace")
            if path.is_file()
            else None
        )

    def plan(
        self, sources: Mapping[str, str], installed: Mapping[str, str]
    ) -> list[ToolAction]:
        """Classify each sample tool against the folder (see the module docstring).

        Args:
            sources: ``{slug: text}`` the sample ships.
            installed: ``{slug: fingerprint}`` the library recorded at its last install.
        """
        actions = []
        for slug, text in sources.items():
            current = self.read(slug)
            if current is None:
                change = ToolChange.NEW
            elif current == text:
                change = ToolChange.SAME
            elif installed.get(slug) == fingerprint(current):
                change = ToolChange.UPDATE
            else:
                change = ToolChange.CONFLICT
            actions.append(ToolAction(slug, change))
        return actions

    def apply(
        self,
        actions: list[ToolAction],
        sources: Mapping[str, str],
        *,
        replace: Collection[str] = (),
    ) -> ToolCopyResult:
        """Carry out ``actions``.

        Args:
            actions: From :meth:`plan`.
            sources: ``{slug: text}`` the sample ships.
            replace: The conflicting slugs the user agreed to replace (each is backed up).
        """
        result = ToolCopyResult()
        for action in actions:
            slug = action.slug
            if action.change is ToolChange.SAME:
                result.unchanged.append(slug)
                continue
            if action.change is ToolChange.CONFLICT and slug not in replace:
                result.kept.append(slug)
                continue
            try:
                if action.change is ToolChange.CONFLICT:
                    result.backups[slug] = self._back_up(slug)
                self._directory.mkdir(parents=True, exist_ok=True)
                self.path_for(slug).write_text(sources[slug], encoding="utf-8")
            except OSError as exc:
                result.failed[slug] = str(exc)
                continue
            result.written.append(slug)
        return result

    def _back_up(self, slug: str) -> Path:
        """Copy the current file to the first free ``<slug>.py.bak[N]`` and return it.

        A free name rather than a fixed one: an older ``.bak`` may be the only copy left of an
        even earlier edit.
        """
        source = self.path_for(slug)
        target = source.with_name(f"{source.name}.bak")
        number = 2
        while target.exists():
            target = source.with_name(f"{source.name}.bak{number}")
            number += 1
        target.write_bytes(source.read_bytes())
        return target
