"""The one-time rewrite of the user tools saved on this computer (ADR-078).

When the module paths a user tool may import moved, the tools in ``user_files/tools/`` kept the
old ones. :class:`ToolImportMigration` rewrites them once, at profile open and before any
component starts, so Smart Notes loads them as they were and the Sample Library sees an untouched
sample tool as exactly the text it now ships.

Each file it changes is first copied to ``<slug>.py.bak-imports`` (a name the tool loader, which
reads ``*.py``, never picks up), then replaced in one step. A marker under
``user_files/migrations/`` records what it did and is written last: while it is missing the step
runs again, and a file already rewritten is left alone because the rewriter is idempotent. A tool
that does not parse is left as it is, logged and recorded; it fails to load as it would have.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from omnia.core.components.logs import get_logger
from omnia.plugins.intelligence.smart_notes.toolbox.imports.rewriter import (
    ImportRewriter,
)

logger = get_logger("smart_notes")


@dataclass
class MigrationReport:
    """What one run did.

    Attributes:
        rewritten: ``{slug: {"before": digest, "after": digest}}`` of every file it changed.
        skipped: ``{slug: reason}`` of every file it could not read or parse.
        failed: ``{slug: reason}`` of every file it could not write; the step runs again.
    """

    rewritten: dict[str, dict[str, str]] = field(default_factory=dict)
    skipped: dict[str, str] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)


class ToolImportMigration:
    """Rewrites the imports of every tool in a folder once, keeping a backup of each.

    Args:
        tools_dir: The user tools folder (``user_files/tools``).
        marker_dir: Where the marker is kept (``user_files/migrations``).
        rewriter: The rewriter; the one built on ``LEGACY_PATHS`` by default.
    """

    #: The marker's file name; a new move of the surface, or a rewriter rule fix that changes
    #: what an already-marked tool was given, gets a new marker so that tool is tried again.
    MARKER = "tool_imports_v4.json"
    #: Appended to a rewritten tool's name for the copy of its original text.
    BACKUP_SUFFIX = ".bak-imports"

    def __init__(
        self,
        tools_dir: Path,
        marker_dir: Path,
        rewriter: Optional[ImportRewriter] = None,
    ) -> None:
        self._tools = Path(tools_dir)
        self._marker = Path(marker_dir) / self.MARKER
        self._rewriter = rewriter or ImportRewriter()

    @property
    def done(self) -> bool:
        """Whether the rewrite has run to the end on this computer."""
        return self._marker.is_file()

    def run(self) -> Optional[MigrationReport]:
        """Rewrite every tool once; None when an earlier run already finished.

        The marker is written only when every file that needed it was rewritten, so a file
        Windows held locked is tried again at the next start.
        """
        if self.done:
            return None
        report = MigrationReport()
        paths = sorted(self._tools.glob("*.py")) if self._tools.is_dir() else []
        for path in paths:
            self._migrate(path, report)
        for slug, reason in report.skipped.items():
            logger.warning(
                "smart_notes: left the user tool %r as it is: %s", slug, reason
            )
        if report.failed:
            logger.warning(
                "smart_notes: could not rewrite the user tools %s; trying again next start",
                sorted(report.failed),
            )
            return report
        self._write_marker(report)
        if report.rewritten:
            logger.info(
                "smart_notes: moved the imports of %d user tool(s) to the new paths",
                len(report.rewritten),
            )
        return report

    def _migrate(self, path: Path, report: MigrationReport) -> None:
        slug = path.stem
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            report.skipped[slug] = str(exc)
            return
        result = self._rewriter.rewrite(text)
        if result.error:
            report.skipped[slug] = result.error
            return
        if not result.changed:
            return
        try:
            self._backup_path(path).write_bytes(path.read_bytes())
            temp = path.with_name(f".{path.name}.rewrite")
            temp.write_text(result.text, encoding="utf-8")
            os.replace(temp, path)
        except OSError as exc:
            report.failed[slug] = str(exc)
            return
        report.rewritten[slug] = {
            "before": _digest(text),
            "after": _digest(result.text),
        }

    def _backup_path(self, path: Path) -> Path:
        """The first free ``<slug>.py.bak-imports[N]``: an older backup is never overwritten."""
        target = path.with_name(path.name + self.BACKUP_SUFFIX)
        number = 2
        while target.exists():
            target = path.with_name(f"{path.name}{self.BACKUP_SUFFIX}{number}")
            number += 1
        return target

    def _write_marker(self, report: MigrationReport) -> None:
        self._marker.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "rewritten": report.rewritten,
            "skipped": report.skipped,
        }
        temp = self._marker.with_name(self._marker.name + ".part")
        temp.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(temp, self._marker)


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
