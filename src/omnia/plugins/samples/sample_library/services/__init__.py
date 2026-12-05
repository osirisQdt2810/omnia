"""What the library DOES with a sample: install it, remember it, export one (headless-testable).

* :mod:`.library` — :class:`SampleLibrary`, the facade the dialog drives;
* :mod:`.installer` — the collection half: plan, then apply as ONE undo step;
* :mod:`.tools` — copying user tools without clobbering an edited one;
* :mod:`.ledger` — the install record, and what is handed to Word Mastery and Voice Answer,
  via config;
* :mod:`.exporter` — the developer aid that refreshes a sample from a real collection;
* :mod:`.guide_shelf` — :class:`SampleGuideShelf`, the study guides offered to the Assistant.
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
