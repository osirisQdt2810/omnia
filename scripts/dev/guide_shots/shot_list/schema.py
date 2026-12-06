"""The shape of a shot list: what a guide's screenshots are, as frozen value objects.

A shot list is one JSON file per guide (``lists/<guide>.json``). It names the synthetic data the
guide's cards are made of, the features switched on, and each picture: which surface of the real
Anki it shows, how that surface is driven into the state the guide describes, and how it is
cropped. :class:`~scripts.dev.guide_shots.shot_list.parser.ShotListParser` builds these objects
from the JSON and refuses anything this module does not describe, so a typo in a list fails on
the host before an Anki is ever launched.

Pure: stdlib only, no Anki, so the schema is checked by the CI suite.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

#: Omnia's two interface languages, and the two Anki themes, in the order a run takes them.
LANGS = ("en", "vi")
THEMES = ("light", "dark")
#: The Qt dialogs a ``dialog`` shot can open, by the name a list uses.
DIALOGS = ("auto_flip_deck",)
#: The settings window's overview (every feature's switch), as a settings shot's ``pane``.
OVERVIEW = "overview"


class Surface(str, Enum):
    """The part of the real Anki a shot photographs."""

    #: A pane of Omnia's settings window: a feature, a category's settings, a sample, the
    #: Assistant, Sync (``pane`` = the pane id the window's sidebar uses), or the overview
    #: (:data:`OVERVIEW`).
    SETTINGS = "settings"
    #: A guide, read in its pane of the settings window (``pane`` = the plugin or sample pane).
    GUIDE = "guide"
    #: Anki's reviewer on one of the list's synthetic cards (``cards`` = the notes to study).
    REVIEWER = "reviewer"
    #: A Qt dialog of Omnia's (``dialog`` = one of :data:`DIALOGS`).
    DIALOG = "dialog"


class Region(str, Enum):
    """What of the surface ends up in the picture."""

    #: The whole window: Anki's main window (menu bar included), or the dialog.
    WINDOW = "window"
    #: The settings window's open pane, without the sidebar.
    PANE = "pane"
    #: Anki's main area: its toolbar, the card and the bottom bar, no menu bar.
    REVIEWER = "reviewer"
    #: The card webview only.
    CARD = "card"
    #: The reviewer's bottom bar only.
    BAR = "bar"
    #: The box of the first element a CSS selector matches (``selector`` / ``within``).
    SELECTOR = "selector"


#: Where a script, a click or a selector runs: the surface's own page (the settings page, the
#: card), the page drawn in the open settings pane's frame (AI settings, Sync, Smart Notes…), or
#: the reviewer's bottom bar.
PAGE, FRAME, BAR = "page", "frame", "bar"
#: The pages each surface has, the first being the default.
SURFACE_PAGES: Mapping[Surface, tuple[str, ...]] = {
    Surface.SETTINGS: (PAGE, FRAME),
    Surface.GUIDE: (PAGE,),
    Surface.REVIEWER: (PAGE, BAR),
    Surface.DIALOG: (),
}
#: The regions each surface can be cropped to, the first being the default.
SURFACE_REGIONS: Mapping[Surface, tuple[Region, ...]] = {
    Surface.SETTINGS: (Region.PANE, Region.WINDOW, Region.SELECTOR),
    Surface.GUIDE: (Region.PANE, Region.WINDOW, Region.SELECTOR),
    Surface.REVIEWER: (
        Region.REVIEWER,
        Region.CARD,
        Region.BAR,
        Region.WINDOW,
        Region.SELECTOR,
    ),
    Surface.DIALOG: (Region.WINDOW,),
}


@dataclass(frozen=True)
class StepSpec:
    """What one step action takes: its required and optional arguments."""

    required: frozenset[str] = frozenset()
    optional: frozenset[str] = frozenset()
    #: The surfaces it applies to (empty: every surface that has a page).
    surfaces: frozenset[Surface] = frozenset()


def _spec(
    required: tuple[str, ...] = (),
    optional: tuple[str, ...] = (),
    surfaces: tuple[Surface, ...] = (),
) -> StepSpec:
    return StepSpec(frozenset(required), frozenset(optional), frozenset(surfaces))


_REVIEWER = (Surface.REVIEWER,)
#: Every step a list may use. The reviewer's go through Anki's own reviewer calls and the
#: features' own entry points; ``js`` and ``click`` are the escape hatch for a state no named step
#: reaches (a subtab of a framed page, a guide link).
STEP_SPECS: Mapping[str, StepSpec] = {
    "wait": _spec(("ms",)),
    "js": _spec(("code",), ("in",)),
    "wait_for": _spec(("js",), ("in", "timeout_ms")),
    "click": _spec(("selector",), ("in", "index")),
    "show_answer": _spec(surfaces=_REVIEWER),
    "type": _spec(("text",), surfaces=_REVIEWER),
    "enter": _spec(surfaces=_REVIEWER),
    "answer": _spec(("ease",), surfaces=_REVIEWER),
    "menu": _spec(("action",), surfaces=_REVIEWER),
    "record": _spec(surfaces=_REVIEWER),
    "speak": _spec(("transcript",), ("words",), surfaces=_REVIEWER),
    "pronunciation": _spec(surfaces=_REVIEWER),
    "freeze_countdown": _spec(("seconds",), surfaces=_REVIEWER),
}


@dataclass(frozen=True)
class Step:
    """One action that drives the surface towards the state a shot shows."""

    action: str
    args: Mapping[str, Any] = field(default_factory=dict)

    def arg(self, name: str, default: Any = None) -> Any:
        """The argument ``name``, or ``default`` when the list leaves it out."""
        return self.args.get(name, default)


@dataclass(frozen=True)
class Crop:
    """The part of the surface kept in the picture.

    Attributes:
        region: What to keep.
        selector: For :attr:`Region.SELECTOR`, the CSS selector of the element to keep.
        within: For :attr:`Region.SELECTOR`, the page the selector is looked up in.
        pad: Pixels kept around the selected element (or the region), on every side.
    """

    region: Region
    selector: str = ""
    within: str = PAGE
    pad: int = 0


@dataclass(frozen=True)
class Shot:
    """One picture of a guide, taken once per language and theme it lists.

    Attributes:
        id: The picture's name without suffixes (``"05-result"``).
        surface: The surface photographed.
        pane: For settings and guide shots, the pane id (``"voice_answer"``,
            ``"settings:AI"``, ``"sample:learning-quiz"``, ``"omnia:assistant"``).
        tab: For guide shots, the tab to show (0 = the first).
        dialog: For dialog shots, which one (:data:`DIALOGS`).
        cards: For reviewer shots, the keys of the notes whose cards are studied, in order.
        steps: What is done, in order, before the picture is taken.
        crop: The part of the surface kept.
        langs: The languages it is taken in (``("en",)`` when no Omnia text shows).
        themes: The themes it is taken in.
        mask: ``(selector, text)``: elements whose text is replaced before the picture.
        enable: Features switched on for this shot on top of the list's.
        config: Settings sections written for this shot on top of the list's.
    """

    id: str
    surface: Surface
    pane: str = ""
    tab: int = 0
    dialog: str = ""
    cards: tuple[str, ...] = ()
    steps: tuple[Step, ...] = ()
    crop: Crop = Crop(Region.WINDOW)
    langs: tuple[str, ...] = LANGS
    themes: tuple[str, ...] = THEMES
    mask: tuple[tuple[str, str], ...] = ()
    enable: tuple[str, ...] = ()
    config: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class TemplateSpec:
    """One card template of a synthetic note type."""

    name: str
    front: str
    back: str


@dataclass(frozen=True)
class NoteTypeSpec:
    """A synthetic note type, created in the throwaway collection when it is missing."""

    name: str
    fields: tuple[str, ...]
    templates: tuple[TemplateSpec, ...]
    css: str = ""


@dataclass(frozen=True)
class NoteSpec:
    """A synthetic note, added fresh before every shot that studies it.

    Attributes:
        key: The name shots refer to it by.
        note_type: A note type of the list's, or one an installed sample brings.
        fields: Field name -> content (synthetic only; never a real deck's).
        tags: Its tags.
        overdue: ``(interval days, days late)`` to make its cards an overdue review, or None
            for new cards.
    """

    key: str
    note_type: str
    fields: Mapping[str, str]
    tags: tuple[str, ...] = ()
    overdue: tuple[int, int] | None = None


@dataclass(frozen=True)
class ShotList:
    """Every picture of one guide, and the synthetic world they are taken in.

    Attributes:
        guide: The guide's slug under ``docs/guidance`` (``"voice-answer"``), ``"index"`` for
            the guides' own index, or ``"samples/<id>"`` for a sample's study guide.
        note_types: Note types the notes need that no sample brings.
        samples: Samples installed through the Sample Library's own installer first.
        media: Files the notes reference, written into the collection's media as a short tone.
        notes: The notes, by key.
        enable: Features switched on for every shot (every other feature is off).
        config: Settings sections written for every shot, by section name.
        shots: The pictures, in order.
    """

    guide: str
    shots: tuple[Shot, ...]
    note_types: tuple[NoteTypeSpec, ...] = ()
    samples: tuple[str, ...] = ()
    media: tuple[str, ...] = ()
    notes: tuple[NoteSpec, ...] = ()
    enable: tuple[str, ...] = ()
    config: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)

    def note(self, key: str) -> NoteSpec:
        """The note called ``key``.

        Raises:
            KeyError: The list has no such note.
        """
        for note in self.notes:
            if note.key == key:
                return note
        raise KeyError(key)
