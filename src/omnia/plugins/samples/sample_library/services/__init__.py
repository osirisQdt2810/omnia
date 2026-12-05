"""What the library DOES with a sample: install it, remember it, export one (headless-testable).

* :mod:`.library` — :class:`SampleLibrary`, the facade the dialog drives;
* :mod:`.installer` — the collection half: plan, then apply as ONE undo step;
* :mod:`.tools` — copying user tools without clobbering an edited one;
* :mod:`.ledger` — the install record, and what is handed to Word Mastery and Voice Answer,
  via config;
* :mod:`.exporter` — the developer aid that refreshes a sample from a real collection;
* :mod:`.guide_shelf` — :class:`SampleGuideShelf`, the study guides offered to the Assistant.

Modules:

- ``exporter``: Writing an existing note type out as a sample folder — a developer aid, not a UI
  feature.
- ``guide_shelf``: The samples' study guides, offered to readers outside the library (ADR-019).
- ``installer``: Installing a sample's note type and Smart Notes entry into the open collection.
- ``ledger``: What the library remembers, and what it hands to other features — both through
  config.
- ``library``: The sample library as the dialog sees it: one object owning the catalog and every
  writer.
- ``tools``: Copying a sample's user tools into ``user_files/tools/`` without clobbering the
  user's.
"""

from __future__ import annotations

from omnia.plugins.samples.sample_library.services.exporter import (
    ExportError,
    SampleExporter,
)
from omnia.plugins.samples.sample_library.services.guide_shelf import SampleGuideShelf
from omnia.plugins.samples.sample_library.services.installer import (
    InstallError,
    InstallMode,
    InstallPlan,
    SampleInstaller,
)
from omnia.plugins.samples.sample_library.services.ledger import (
    ConfigSections,
    InstallLedger,
    NoteTypeEntryLink,
    SampleStatus,
)
from omnia.plugins.samples.sample_library.services.library import (
    InstallReport,
    SampleLibrary,
)
from omnia.plugins.samples.sample_library.services.tools import (
    ToolAction,
    ToolChange,
    UserToolFolder,
)

__all__ = [
    "ConfigSections",
    "ExportError",
    "InstallError",
    "InstallLedger",
    "InstallMode",
    "InstallPlan",
    "InstallReport",
    "NoteTypeEntryLink",
    "SampleExporter",
    "SampleGuideShelf",
    "SampleInstaller",
    "SampleLibrary",
    "SampleStatus",
    "ToolAction",
    "ToolChange",
    "UserToolFolder",
]
