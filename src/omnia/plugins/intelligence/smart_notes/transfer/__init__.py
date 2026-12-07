"""Moving one note type's Smart Notes setup between collections (export / import).

Smart Notes settings live in the collection config and therefore sync — but only within ONE
AnkiWeb account, and only as a whole. Carrying a single note type's setup to another machine,
another profile, or another person had no route at all: the note type, the per-field rules with
their prompts and tool chains, the dependency graph and the user-authored tools each live
somewhere different, and copying any one of them alone produces a configuration that loads and
does not work.

* :mod:`.bundle` — the portable JSON format (note type schema + config + user tools + deck
  names) and its version gate.
* :mod:`.remap` — rewriting a configuration onto different field names, consistently across
  every place a field name is written down.
* :mod:`.target` — :class:`TransferTarget`, the collection a bundle comes from or goes into
  (the only module that reads and writes its Smart Notes settings);
* :mod:`.exporter` — :class:`BundleExporter`, a note type's setup read out as a bundle;
* :mod:`.import_planner` — :class:`ImportPlanner`, what an import WOULD do, for review first;
* :mod:`.importer` — :class:`BundleImporter`, a reviewed plan carried out.

Applying a bundle is deliberately a two-step: the planner decides what would happen and returns
it for the user to look at, and the importer carries out a plan. An import can rewrite prompts,
drop rules and run tool code the file carried — none of which should first become visible after
the fact.

Modules:

- ``bundle``: The on-disk format for moving ONE note type's Smart Notes setup between
  collections.
- ``exporter``: A note type's Smart Notes setup read out of a collection as a bundle
  (:class:`BundleExporter`).
- ``import_planner``: What importing a bundle would do, worked out before anything is written
  (:class:`ImportPlanner`).
- ``importer``: A reviewed import plan carried out: tools, note type, then configuration
  (:class:`BundleImporter`).
- ``remap``: Rewriting a note type's Smart Notes config onto DIFFERENT field names.
- ``target``: The collection a bundle is exported from or imported into
  (:class:`TransferTarget`).
"""

from omnia.plugins.intelligence.smart_notes.transfer.bundle import (
    BUNDLE_VERSION,
    BundleError,
    BundleSource,
    NoteTypeBundle,
    parse_bundle,
)
from omnia.plugins.intelligence.smart_notes.transfer.exporter import BundleExporter
from omnia.plugins.intelligence.smart_notes.transfer.import_planner import (
    MODE_CLONE,
    MODE_CREATE,
    MODE_OVERWRITE,
    ImportPlan,
    ImportPlanner,
)
from omnia.plugins.intelligence.smart_notes.transfer.importer import (
    BundleImporter,
    ImportResult,
)
from omnia.plugins.intelligence.smart_notes.transfer.remap import (
    RemapReport,
    remap_note_type_config,
    suggest_renames,
)
from omnia.plugins.intelligence.smart_notes.transfer.target import (
    SMART_NOTES_KEY,
    TransferError,
    TransferTarget,
)

__all__ = [
    "BUNDLE_VERSION",
    "MODE_CLONE",
    "MODE_CREATE",
    "MODE_OVERWRITE",
    "SMART_NOTES_KEY",
    "BundleError",
    "BundleExporter",
    "BundleImporter",
    "BundleSource",
    "ImportPlan",
    "ImportPlanner",
    "ImportResult",
    "NoteTypeBundle",
    "RemapReport",
    "TransferError",
    "TransferTarget",
    "parse_bundle",
    "remap_note_type_config",
    "suggest_renames",
]
