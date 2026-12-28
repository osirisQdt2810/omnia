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
#: The windows that make notes a ``maker`` shot can open: Add a film, Add tapes.
MAKERS = ("add_film", "add_tapes")
#: The films a ``film`` step can have at hand (``driver/fixtures/media/making``).
FILMS = ("film", "episode")
#: The settings window's overview (every feature's switch), as a settings shot's ``pane``.
OVERVIEW = "overview"
#: The screens of Anki's main window a ``main`` shot can show: the deck list, a deck's study
#: screen (the first being the default).
SCREENS = ("decks", "overview")
#: What a list may fake about Tailscale on this computer (the Sync pane's row).
TAILSCALE_STATES = ("not_installed", "not_connected", "connected")
#: The omnia-infer row's states a list may fake (its ``SetupState`` values).
OMNIA_INFER_STATES = ("not_installed", "idle", "running", "stopped")
#: The journey preview's buttons a ``journey`` step presses (``omnia-journey-<press>``).
JOURNEY_PRESSES = (
    "next",
    "flip",
    "back",
    "undo",
    "again",
    "hard",
    "good",
    "easy",
)
#: What a canned omnia-infer server's job is doing (a download under its card's model rows, or
#: a runtime preparing in Local models → Models).
SERVER_JOBS = ("idle", "fetching", "done", "preparing")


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
    #: A window that makes notes, whose page the steps drive (``dialog`` = one of
    #: :data:`MAKERS`; ``cards`` = the notes dealt into the deck it starts from).
    MAKER = "maker"
    #: Anki's main window on the deck list or the shot's deck (``screen``, one of
    #: :data:`SCREENS`; ``cards`` = the notes dealt into the deck, optional).
    MAIN = "main"
    #: Anki's Add window, its note type and fields typed in from one note (``note`` = its key;
    #: the note itself is not added).
    ADD = "add"
    #: Anki's Browser on the shot's deck (``cards`` = the notes dealt and listed).
    BROWSER = "browser"


class Region(str, Enum):
    """What of the surface ends up in the picture."""

    #: The whole window: Anki's main window (menu bar included), or the dialog.
    WINDOW = "window"
    #: The settings window's open pane, without the sidebar.
    PANE = "pane"
    #: Anki's main area: its toolbar, the card and the bottom bar, no menu bar.
    REVIEWER = "reviewer"
    #: The main window's area, as for :attr:`REVIEWER`, on the deck list or a study screen.
    AREA = "area"
    #: The card webview only.
    CARD = "card"
    #: The reviewer's bottom bar only.
    BAR = "bar"
    #: The box of the first element a CSS selector matches (``selector`` / ``within``).
    SELECTOR = "selector"
    #: The window a step opened last, whole: a dialog (shown, never run modally), a menu, or a
    #: new window such as the Browser.
    OPENED = "opened"


#: Where a script, a click or a selector runs: the surface's own page (the settings page, the
#: card, the deck list, the editor), the page drawn in the open settings pane's frame (AI
#: settings, Sync, Smart Notes…), the reviewer's bottom bar, or the main window's toolbar.
PAGE, FRAME, BAR, TOOLBAR = "page", "frame", "bar", "toolbar"
#: The pages each surface has, the first being the default.
SURFACE_PAGES: Mapping[Surface, tuple[str, ...]] = {
    Surface.SETTINGS: (PAGE, FRAME),
    Surface.GUIDE: (PAGE,),
    Surface.REVIEWER: (PAGE, BAR),
    Surface.DIALOG: (),
    Surface.MAKER: (PAGE,),
    Surface.MAIN: (PAGE, TOOLBAR),
    Surface.ADD: (PAGE,),
    Surface.BROWSER: (PAGE,),
}
#: The regions each surface can be cropped to, the first being the default.
SURFACE_REGIONS: Mapping[Surface, tuple[Region, ...]] = {
    Surface.SETTINGS: (Region.PANE, Region.WINDOW, Region.SELECTOR, Region.OPENED),
    Surface.GUIDE: (Region.PANE, Region.WINDOW, Region.SELECTOR),
    Surface.REVIEWER: (
        Region.REVIEWER,
        Region.CARD,
        Region.BAR,
        Region.WINDOW,
        Region.SELECTOR,
        Region.OPENED,
    ),
    Surface.DIALOG: (Region.WINDOW,),
    Surface.MAKER: (Region.WINDOW,),
    Surface.MAIN: (Region.AREA, Region.WINDOW, Region.SELECTOR, Region.OPENED),
    Surface.ADD: (Region.WINDOW, Region.SELECTOR, Region.OPENED),
    Surface.BROWSER: (Region.WINDOW, Region.SELECTOR, Region.OPENED),
}
#: What each surface must name, and what it may name, of its targets (``pane``, ``dialog``,
#: ``cards``, ``note``, ``screen``).
SURFACE_TARGETS: Mapping[Surface, tuple[frozenset[str], frozenset[str]]] = {
    Surface.SETTINGS: (frozenset({"pane"}), frozenset({"pane", "cards"})),
    Surface.GUIDE: (frozenset({"pane"}), frozenset({"pane"})),
    Surface.REVIEWER: (frozenset({"cards"}), frozenset({"cards"})),
    Surface.DIALOG: (frozenset({"dialog"}), frozenset({"dialog"})),
    Surface.MAKER: (frozenset({"dialog"}), frozenset({"dialog", "cards"})),
    Surface.MAIN: (frozenset(), frozenset({"cards", "screen"})),
    Surface.ADD: (frozenset({"note"}), frozenset({"note"})),
    Surface.BROWSER: (frozenset({"cards"}), frozenset({"cards"})),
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
_SETTINGS = (Surface.SETTINGS,)
#: Every step a list may use. The reviewer's go through Anki's own reviewer calls and the
#: features' own entry points; ``js`` and ``click`` are the escape hatch for a state no named step
#: reaches (a subtab of a framed page, a guide link).
STEP_SPECS: Mapping[str, StepSpec] = {
    "wait": _spec(("ms",)),
    # Add a film finds the film at hand (:data:`FILMS`), as if it was dropped on it.
    "film": _spec(("name",), surfaces=(Surface.MAKER,)),
    "js": _spec(("code",), ("in",)),
    "wait_for": _spec(("js",), ("in", "timeout_ms")),
    "click": _spec(("selector",), ("in", "index")),
    # What the canned text model writes for a prompt that contains ``match`` (for any prompt
    # without one); the steps add up and the first match wins.
    "llm_reply": _spec(("text",), ("match",)),
    # What the canned speech models hear in a take from now on; ``recheck`` / ``voice``: what a
    # stronger model hears in it, and what the model hears in the synthetic voice
    # (``{transcript, words}``), each defaulting to the take's; ``fit``: how well the take fits
    # a candidate the Scoring model weighs (``{"pounce": 0.63}``, a share of what was heard).
    "heard": _spec(("transcript",), ("words", "recheck", "voice", "fit")),
    "show_answer": _spec(surfaces=_REVIEWER),
    "type": _spec(("text",), surfaces=_REVIEWER),
    "enter": _spec(surfaces=_REVIEWER),
    "answer": _spec(("ease",), surfaces=_REVIEWER),
    "menu": _spec(("action",), surfaces=_REVIEWER),
    "record": _spec(surfaces=_REVIEWER),
    # A take of the shot's answer: ``heard``'s arguments, then the record shortcut twice.
    "speak": _spec(("transcript",), ("words", "recheck", "voice", "fit"), _REVIEWER),
    # ↻ Try again in the Pronunciation check: a new take (``heard``'s arguments), recorded
    # and stopped from the panel, then heard and weighed.
    "retake": _spec(("transcript",), ("words", "fit"), _REVIEWER),
    "pronunciation": _spec(surfaces=_REVIEWER),
    "recheck": _spec(optional=("provider", "model"), surfaces=_REVIEWER),
    "probe": _spec(surfaces=_REVIEWER),
    "say": _spec(optional=("text",), surfaces=_REVIEWER),
    # The card drawn at ``percent`` of its size, as Anki's own zoom does: a card taller than the
    # window is in the picture whole.
    "zoom": _spec(("percent",), surfaces=_REVIEWER),
    "freeze_countdown": _spec(("seconds",), surfaces=_REVIEWER),
    "ask": _spec(
        ("question",), ("reply", "send", "pause_after", "provider", "model"), _SETTINGS
    ),
    "sync_connect": _spec(optional=("inventory", "check"), surfaces=_SETTINGS),
    # Memory Stages' journey preview, covering the window: press one of its buttons
    # (``JOURNEY_PRESSES``), ``times`` times (once by default).
    "journey": _spec(("press",), ("times",), _SETTINGS),
    "select": _spec(optional=("cards", "current"), surfaces=(Surface.BROWSER,)),
    "table_width": _spec(("px",), surfaces=(Surface.BROWSER,)),
    "context_menu": _spec(optional=("action",), surfaces=(Surface.BROWSER,)),
    "wait_filled": _spec(("field",), ("timeout_ms",), (Surface.ADD,)),
    # A script in the page of the window a step opened (Anki's Card Info, Deck Options): it
    # scrolls that page to the part a picture shows, once ``wait_for`` holds there.
    "opened_js": _spec(("code",), ("wait_for", "timeout_ms")),
}


@dataclass(frozen=True)
class Step:
    """One action that drives the surface towards the state a shot shows."""

    action: str
    args: Mapping[str, Any] = field(default_factory=dict)

    def arg(self, name: str, default: Any = None) -> Any:
        """The argument ``name``, or ``default`` when the list leaves it out."""
        return self.args.get(name, default)

    def in_language(self, lang: str) -> Step:
        """This step with each ``{"en": …, "vi": …}`` argument read in ``lang`` (in English
        when the pair has no ``lang``): a question, a reply or a transcript per picture.
        """

        def read(value: Any) -> Any:
            if isinstance(value, Mapping) and value and set(value) <= set(LANGS):
                return value.get(lang, value.get(LANGS[0]))
            return value

        return Step(
            self.action, {name: read(value) for name, value in self.args.items()}
        )


@dataclass(frozen=True)
class Crop:
    """The part of the surface kept in the picture.

    Attributes:
        region: What to keep.
        selector: For :attr:`Region.SELECTOR`, the CSS selector of the element to keep.
        within: For :attr:`Region.SELECTOR`, the page the selector is looked up in.
        pad: Pixels kept around the selected element (or the region), on every side.
        height: Keep at most this many pixels, from the top (0: all of it): a long pane's
            first screenful.
    """

    region: Region
    selector: str = ""
    within: str = PAGE
    pad: int = 0
    height: int = 0


@dataclass(frozen=True)
class Fakes:
    """What a shot pretends about the world outside Anki; ``None``: left as the default.

    Attributes:
        runtimes: Local models the AI settings show as installed (their registry names,
            ``audio``…); nothing is installed.
        omnia_infer: The omnia-infer row's state (:data:`OMNIA_INFER_STATES`).
        tailscale: Tailscale on this computer, as the Sync pane's row finds it
            (:data:`TAILSCALE_STATES`; ``not_installed`` by default).
        sharing: Whether the Sync pane opens with sharing on (no socket is opened).
        server_job: What every omnia-infer endpoint's (canned) setup job is doing
            (:data:`SERVER_JOBS`; ``idle`` by default).
    """

    runtimes: tuple[str, ...] | None = None
    omnia_infer: str | None = None
    tailscale: str | None = None
    sharing: bool | None = None
    server_job: str | None = None

    def merged(self, other: Fakes) -> Fakes:
        """These fakes with every one ``other`` sets laid over them."""
        return Fakes(
            runtimes=other.runtimes if other.runtimes is not None else self.runtimes,
            omnia_infer=(
                other.omnia_infer if other.omnia_infer is not None else self.omnia_infer
            ),
            tailscale=(
                other.tailscale if other.tailscale is not None else self.tailscale
            ),
            sharing=other.sharing if other.sharing is not None else self.sharing,
            server_job=(
                other.server_job if other.server_job is not None else self.server_job
            ),
        )


@dataclass(frozen=True)
class Shot:
    """One picture of a guide, taken once per language and theme it lists.

    Attributes:
        id: The picture's name without suffixes (``"05-result"``).
        surface: The surface photographed.
        pane: For settings and guide shots, the pane id (``"voice_answer"``,
            ``"settings:AI"``, ``"sample:learning-quiz"``, ``"omnia:assistant"``).
        tab: For guide shots, the tab to show (0 = the first).
        dialog: For dialog and maker shots, which one (:data:`DIALOGS`, :data:`MAKERS`).
        cards: For reviewer, browser and main shots, the keys of the notes dealt into the
            deck (and studied, or listed), in order.
        note: For add shots, the key of the note typed into the Add window.
        screen: For main shots, the screen shown (:data:`SCREENS`).
        steps: What is done, in order, before the picture is taken.
        crop: The part of the surface kept.
        langs: The languages it is taken in (``("en",)`` when no Omnia text shows).
        themes: The themes it is taken in.
        mask: ``(selector, text)``: elements whose text is replaced before the picture.
        enable: Features switched on for this shot on top of the list's.
        config: Settings sections written for this shot on top of the list's.
        fakes: What it pretends on top of the list's.
        seed: What Omnia's random draws are seeded with (the shot's own id when empty):
            pictures sharing one follow the same note through Memory Stages' journey.
        width: How wide a maker window is made (0: as it opens); ``crop``'s height cuts it.
        colours: The most colours the picture is drawn with (0: all it has), for one that holds
            photographs.
    """

    id: str
    surface: Surface
    pane: str = ""
    tab: int = 0
    dialog: str = ""
    cards: tuple[str, ...] = ()
    note: str = ""
    screen: str = SCREENS[0]
    steps: tuple[Step, ...] = ()
    crop: Crop = Crop(Region.WINDOW)
    langs: tuple[str, ...] = LANGS
    themes: tuple[str, ...] = THEMES
    mask: tuple[tuple[str, str], ...] = ()
    enable: tuple[str, ...] = ()
    config: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    fakes: Fakes = Fakes()
    seed: str = ""
    width: int = 0
    colours: int = 0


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
class MemorySpec:
    """An FSRS memory state forged onto a note's cards (FSRS is on for the list's shots).

    Attributes:
        stability: FSRS stability ``S``, in days.
        recall: The probability of recalling the card now (0 < R < 1); the last review is
            dated so the forgetting curve gives it, and the card is due today.
        difficulty: FSRS difficulty (1-10).
    """

    stability: float
    recall: float
    difficulty: float = 5.0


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
        memory: An FSRS memory state to make its cards a review due today with that
            recall, or None.
        suspended: Its cards are suspended: in the collection (a choice's wrong options are
            drawn from the note type's notes), never studied.
        templates: The card templates whose cards are studied; the note's other cards are
            suspended, so a shot opens on the card it pictures whatever order Anki deals them
            in. Empty: every card.
    """

    key: str
    note_type: str
    fields: Mapping[str, str]
    tags: tuple[str, ...] = ()
    overdue: tuple[int, int] | None = None
    memory: MemorySpec | None = None
    suspended: bool = False
    templates: tuple[str, ...] = ()


@dataclass(frozen=True)
class DeckSpec:
    """The deck a list's notes are dealt into.

    Attributes:
        name: Its full name (``Python::01 Lists``); ``""``: ``Omnia demo::<guide>``.
        description: Its description, as the study screen shows it (HTML allowed).
    """

    name: str = ""
    description: str = ""


@dataclass(frozen=True)
class ShotList:
    """Every picture of one guide, and the synthetic world they are taken in.

    Attributes:
        guide: The guide's slug under ``docs/guidance`` (``"voice-answer"``), ``"index"`` for
            the guides' own index, or ``"samples/<id>"`` for a sample's study guide.
        note_types: Note types the notes need that no sample brings.
        samples: Samples installed through the Sample Library's own installer first.
        samples_at: The commit they are read at (a full hash), for a guide on cards their sample
            no longer ships but collections keep; empty: as they are now.
        media: Files the notes reference, written into the collection's media: the one of that name in
            ``driver/fixtures/media``, else a short tone.
        notes: The notes, by key.
        deck: The deck they are dealt into.
        collection_config: Keys written into the collection's own config before the shots
            (Smart Notes' rules live there: ``omnia:smart_notes``), removed after them.
        enable: Features switched on for every shot (every other feature is off).
        config: Settings sections written for every shot, by section name.
        fakes: What every shot pretends about the world outside Anki.
        shots: The pictures, in order.
    """

    guide: str
    shots: tuple[Shot, ...]
    note_types: tuple[NoteTypeSpec, ...] = ()
    samples: tuple[str, ...] = ()
    samples_at: str = ""
    media: tuple[str, ...] = ()
    notes: tuple[NoteSpec, ...] = ()
    deck: DeckSpec = DeckSpec()
    collection_config: Mapping[str, Any] = field(default_factory=dict)
    enable: tuple[str, ...] = ()
    config: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    fakes: Fakes = Fakes()

    def note(self, key: str) -> NoteSpec:
        """The note called ``key``.

        Raises:
            KeyError: The list has no such note.
        """
        for note in self.notes:
            if note.key == key:
                return note
        raise KeyError(key)
