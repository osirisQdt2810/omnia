"""The built-in sample library: what ships under ``samples/<id>/`` and how it is read.

A sample is a folder of DATA next to the add-on package (like ``models/`` and ``config/``,
assembled in by ``scripts/packaging/install_addon.py`` / ``scripts/packaging/build_addon.py``)::

    samples/<id>/
        sample.md         the sample as one document (see :mod:`.document`): its manifest —
                          what it is, and which of the files below it uses — the note type's
                          shape (see :mod:`..install.note_type`), its card templates and styling, and
                          the user tools its Smart Notes chains name (``user:<slug>``)
        smart_notes.json  ONE Smart Notes ``note_types[]`` entry for it
        guide.md          the study guide shown in the library
        guide.<lang>.md   the same guide in another language (listed in ``guides``)

A sample is validated as a whole when the catalog is read, and a broken one is left out of the
list with a log line rather than offered: an install that fails half-way through is worse than
a sample that is not there. In particular a Smart Notes chain naming a ``user:`` tool the
sample does not ship would install cleanly and then fail every generation that reaches it.

Every rule here unit-tests headless.

Modules:

- ``validation``: the manifest's version, the shapes its values must have, and the readers
  every part uses (:class:`ManifestError`).
- ``declarations``: what a sample declares for Omnia's features — recommended settings, Memory
  Stages roles, its own sample features.
- ``presets`` (a package): what a sample presets in the features that read settings per note
  type or card (:class:`FeaturePresets`).
- ``changes``: :class:`ChangeLog`, what each version changed, in the learner's words.
- ``manifest``: :class:`SampleManifest`, the manifest read and checked as a whole.
- ``folder``: :class:`Sample`, one sample folder, its files checked against its manifest.
- ``listing``: :class:`SampleCatalog`, every sample under ``samples/``, the broken ones left out.
- ``document``: ``sample.md``, one sample as one readable document (:class:`SampleDocument`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.plugins.samples.library.catalog.changes import (
    ChangeLog,
    SampleChange,
)
from omnia.plugins.samples.library.catalog.declarations import (
    ENTRY_KEYS,
    TEMPLATE_FIELD_KEYS,
    TEMPLATE_KEYS,
    TEMPLATE_TEXT_KEYS,
    FieldRenameSeed,
    RecommendedSetting,
    SampleFeatureDecl,
    WordMasteryEntry,
)
from omnia.plugins.samples.library.catalog.folder import (
    Sample,
)
from omnia.plugins.samples.library.catalog.listing import (
    SampleCatalog,
)
from omnia.plugins.samples.library.catalog.manifest import (
    SampleManifest,
)
from omnia.plugins.samples.library.catalog.presets import (
    PRESET_KEYS,
    FeaturePresets,
    ScopedPreset,
)
from omnia.plugins.samples.library.catalog.validation import (
    DEFAULT_LANGUAGE,
    MANIFEST_VERSION,
    ManifestError,
    parse_version,
)

__all__ = [
    "DEFAULT_LANGUAGE",
    "ENTRY_KEYS",
    "MANIFEST_VERSION",
    "PRESET_KEYS",
    "TEMPLATE_FIELD_KEYS",
    "TEMPLATE_KEYS",
    "TEMPLATE_TEXT_KEYS",
    "ChangeLog",
    "FeaturePresets",
    "FieldRenameSeed",
    "ManifestError",
    "RecommendedSetting",
    "Sample",
    "SampleCatalog",
    "SampleChange",
    "SampleFeatureDecl",
    "SampleManifest",
    "ScopedPreset",
    "WordMasteryEntry",
    "parse_version",
]
