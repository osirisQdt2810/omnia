"""The shot lists: one JSON file per guide naming its screenshots, and how they are read.

Pure (stdlib only), so the CI suite checks every list without an Anki.

- ``schema``: the frozen value objects a list becomes (``ShotList``, ``Shot``, ``Step``…).
- ``parser``: :class:`ShotListParser`, the strict JSON-to-schema reader.
- ``loader``: :class:`ShotListLoader`, which finds a guide's list in ``lists/``.
- ``naming``: :class:`ShotFile`, a picture's file name and published folder.
"""

from __future__ import annotations

from scripts.dev.guide_shots.shot_list.loader import (
    EXAMPLES_DIR,
    LISTS_DIR,
    ShotListLoader,
)
from scripts.dev.guide_shots.shot_list.naming import ShotFile
from scripts.dev.guide_shots.shot_list.parser import ShotListError, ShotListParser
from scripts.dev.guide_shots.shot_list.schema import (
    BAR,
    DIALOGS,
    FRAME,
    LANGS,
    OMNIA_INFER_STATES,
    OVERVIEW,
    PAGE,
    SCREENS,
    SERVER_JOBS,
    TAILSCALE_STATES,
    THEMES,
    TOOLBAR,
    Crop,
    DeckSpec,
    Fakes,
    MemorySpec,
    NoteSpec,
    NoteTypeSpec,
    Region,
    Shot,
    ShotList,
    Step,
    Surface,
    TemplateSpec,
)

__all__ = [
    "BAR",
    "DIALOGS",
    "EXAMPLES_DIR",
    "FRAME",
    "LANGS",
    "LISTS_DIR",
    "OMNIA_INFER_STATES",
    "OVERVIEW",
    "PAGE",
    "SCREENS",
    "SERVER_JOBS",
    "TAILSCALE_STATES",
    "THEMES",
    "TOOLBAR",
    "Crop",
    "DeckSpec",
    "Fakes",
    "MemorySpec",
    "NoteSpec",
    "NoteTypeSpec",
    "Region",
    "Shot",
    "ShotFile",
    "ShotList",
    "ShotListError",
    "ShotListLoader",
    "ShotListParser",
    "Step",
    "Surface",
    "TemplateSpec",
]
