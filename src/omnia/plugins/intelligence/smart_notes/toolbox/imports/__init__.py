"""Rewriting the imports of user tools written against the old module paths (ADR-078).

* :mod:`.table` — ``LEGACY_PATHS``: which paths moved, and where to;
* :mod:`.rewriter` — :class:`ImportRewriter`, which rewrites only a tool's import statements;
* :mod:`.migration` — :class:`ToolImportMigration`, the one-time rewrite of the tools already
  saved on this computer, run at profile open with a backup of each file it changes.

Sample tools and the tool author's example are rewritten with the same rewriter, and a transfer
bundle's tools are rewritten as they are imported, so a tool from an older Omnia still loads.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.toolbox.imports.migration import (
    MigrationReport,
    ToolImportMigration,
)
from omnia.plugins.intelligence.smart_notes.toolbox.imports.rewriter import (
    ImportRewriter,
    Rewrite,
)
from omnia.plugins.intelligence.smart_notes.toolbox.imports.table import (
    LEGACY_PATHS,
    RENAMED_NAMES,
)

__all__ = [
    "LEGACY_PATHS",
    "RENAMED_NAMES",
    "ImportRewriter",
    "MigrationReport",
    "Rewrite",
    "ToolImportMigration",
]
