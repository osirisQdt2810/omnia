"""What the settings page lists: features, samples, the categories they sit in, and Omnia's panes.

The view-models the sidebar, the overview and the panes are drawn from, resolved from the
plugins and the manager's state by the dialog, so the page builder itself stays pure. Words are
``Text`` pairs, resolved where they are drawn.

A category's settings (``SettingsPane``) are a pane of their own, opened from a small button on
the category's heading rather than an item among its features (the sidebar lists features and
samples only): the settings sections of Grading, one tab each (ADR-041), and the AI settings, a
page of their own drawn in the pane (ADR-030). The Samples category lists ONE item, **Samples**
(``SAMPLES_PANE``), whose pane lists every sample; each sample (ADR-040) has a pane of its own
(``SampleModel``): its status and install buttons, its note type features and its guide.

Two categories carry a **Features** button on their heading. The Samples one opens
``SAMPLE_FEATURES_PANE``: the features samples share, one tab each (``SectionTab``). The AI one opens
``AI_FEATURES_PANE``: what Omnia's AI offers that has no switch, one page each
(``FeaturePage``): the Clippers page (``CLIPPERS``).

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Optional

from omnia.core.language.i18n import Text, t, tr
from omnia.gui.shell.settings.categories import (
    CategoryStyle,
    FeatureStyle,
    category_style,
    feature_style,
)


@dataclass(frozen=True)
class FeatureModel:
    """One feature as the page shows it, resolved from a plugin and the manager's state.

    ``description``, ``tooltip``, ``usage`` and ``status_line`` are ``Text`` pairs (or plain
    text), resolved when drawn, so one model renders in either language.
    """

    id: str
    name: str
    description: str
    tooltip: str
    enabled: bool
    active: bool
    #: Whether it has settings at all — declared fields, or a window of its own.
    configurable: bool
    #: The plugin's one-line "How to use" (plain text); no line when empty.
    usage: str = ""
    #: Whether the plugin's guide ships, so its pane offers a Guide button.
    has_guide: bool = False
    #: Whether its settings are a window of its own (Smart Notes, Note Maintenance…) rather
    #: than fields its pane draws.
    custom: bool = False
    #: Whether that window's page is drawn in its pane instead, in a frame (Cultivation).
    embedded: bool = False
    #: Whether a page of its own is drawn in a frame UNDER its form (Phrase Check's test panel
    #: and rules): the form is drawn as for any feature, the frame after it.
    page_below: bool = False
    #: How it is set up now, in one line ("" shows the description instead).
    status_line: str = ""
    style: FeatureStyle = field(default_factory=lambda: feature_style("", ""))
    #: How many note types have settings of their own (its header's Note types badge), or
    #: None when it has no button: it offers none per note type (ADR-090), or keeps them on a
    #: page of its own (Memory Stages), which lists them.
    note_type_count: Optional[int] = None
    #: The drawing at the head of its pane, TRUSTED SVG (``faces``); ``""`` for none.
    face: str = ""

    @property
    def failed(self) -> bool:
        """Switched on, but it could not start."""
        return self.enabled and not self.active


_SLIDERS = "M4 21v-7 M4 10V3 M12 21v-9 M12 8V3 M20 21v-5 M20 12V3 M1.5 14h5 M9.5 8h5 M17.5 16h5"


@dataclass(frozen=True)
class PaneLook:
    """How a pane that is not a feature presents itself: its blurb, icon and hue.

    Attributes:
        blurb: One line under its title (a ``Text`` pair).
        icon: SVG path data, a TRUSTED constant like a category's.
        hue: A name from the hue table in ``gui/shell/kit/web/tokens.css``.
        guide: The guide its header's Guide button reads (``docs/guidance/<guide>``), or ""
            for none.
        title: Its own name (a ``Text`` pair), for a page named for what it holds (a
            ``FeaturePage``: Clippers); "" for a pane named otherwise.
        terms: Other names search finds it by (``Text`` pairs): what it holds that a reader
            may look for by name (Word Lookup, the port).
    """

    blurb: str
    icon: str
    hue: str
    guide: str = ""
    title: str = ""
    terms: tuple[str, ...] = ()


#: The AI settings (ADR-030): providers, keys, usage and local engines shared by every AI
#: feature, so they stay reachable with all of them switched off. A page of their own, drawn in
#: the AI category's settings pane.
AI_SETTINGS = PaneLook(
    blurb=Text(
        "Providers, keys, usage and local engines for every AI feature.",
        "Nhà cung cấp, key, mức dùng và engine chạy trên máy cho mọi tính năng AI.",
    ),
    icon=_SLIDERS,
    hue="grey",
    guide="ai-settings",
)

#: A category's settings sections (ADR-041), one tab each: the Grading settings.
SECTIONS = PaneLook(
    blurb=Text(
        "Settings that apply to every card, each on its own tab.",
        "Các cài đặt áp dụng cho mọi thẻ, mỗi cài đặt một tab.",
    ),
    icon=(
        "M12 4v16 M8 20h8 M5 7h14 M5 7l-3 7a3 3 0 0 0 6 0z M19 7l-3 7a3 3 0 0 0 6 0z"
    ),
    hue="slate",
)

#: The categories whose settings are a page of their own rather than settings sections.
EMBEDDED_SETTINGS: dict[str, PaneLook] = {"AI": AI_SETTINGS}

#: What a settings pane's id starts with. A plugin id is snake_case and never holds a colon,
#: so a settings pane can never be taken for a feature's.
SETTINGS_PANE_PREFIX = "settings:"


@dataclass(frozen=True)
class SectionTab:
    """One tab of a category's settings pane: a plugin that is a setting, not a feature.

    Also one tab of the Features pane: a sample feature, which saves under its id
    (``save-sample-feature``).

    Attributes:
        id: The plugin id; its tab saves under it (``save-sections``).
        name: Its name on the tab.
        description: One line at the top of the tab (a ``Text`` pair).
        style: Its icon and hue.
        has_guide: Whether its guide ships, so the tab offers it.
        page_below: Whether a page of its own follows its form, in a frame (Grading
            Status' Grading order).
        face: The drawing at the head of its tab, TRUSTED SVG; ``""`` for none.
        note_type_count: How many note types and cards have settings of their own; None: it
            offers none (no Note types button).
    """

    id: str
    name: str
    description: str
    style: FeatureStyle
    has_guide: bool = False
    page_below: bool = False
    face: str = ""
    note_type_count: Optional[int] = None


@dataclass(frozen=True)
class SettingsPane:
    """A category's settings, drawn as a pane of their own.

    Attributes:
        category: The group name it belongs to.
        look: Its blurb, icon and hue.
        tabs: Its settings sections, in tab order (Grading); none for an embedded page.
        embedded: Whether its content is a page of its own, drawn in a frame of the pane (the
            AI settings, whose tabs are the page's own).
    """

    category: str
    look: PaneLook
    tabs: tuple[SectionTab, ...] = ()
    embedded: bool = False

    @property
    def id(self) -> str:
        """The pane's id on the page (``settings:Grading``)."""
        return SETTINGS_PANE_PREFIX + self.category

    def title(self, category_title: str) -> str:
        """Its title, in the current language: "Grading settings"."""
        return t("{category} settings", "Cài đặt: {category}", category=category_title)


#: What a sample's pane id starts with: ``sample:ankivocabulary``. A plugin id has no colon.
SAMPLE_PANE_PREFIX = "sample:"

#: The category the samples are listed in: the Sample Library's group. Shown whenever a sample
#: ships, though it has no feature (the library is not one, ADR-040).
SAMPLES_CATEGORY = "Samples & study"

#: How a sample's pane looks: an open book, in the Samples category's hue.
SAMPLE_LOOK = PaneLook(
    blurb="",
    icon=(
        "M2.5 5h6.5a3 3 0 0 1 3 3v12a2.2 2.2 0 0 0-2.2-2H2.5z "
        "M21.5 5H15a3 3 0 0 0-3 3v12a2.2 2.2 0 0 1 2.2-2h7.3z"
    ),
    hue="cyan",
)


@dataclass(frozen=True)
class SampleAction:
    """The button a sample's status points at (Install, Update, Install tools…).

    Attributes:
        op: Its op (``sample-action``).
        label: Its words, in the current language.
    """

    op: str
    label: str


@dataclass(frozen=True)
class SampleModel:
    """One sample as the page lists it: an item of the Samples category, with a pane of its own.

    Attributes:
        id: The sample's id (its folder name).
        title: Its title, the same in every language (a name).
        summary: Its one-paragraph summary, behind More in its pane.
        intro: What it is and what the learner does with it, in two lines, under its title;
            ``""``: the summary stands there.
        status: Where it stands in this collection, in a few words (a ``Text`` pair).
        tone: The hue its status is drawn in (a name from ``gui/shell/kit/web/tokens.css``).
        has_guide: Whether it has a study guide, so its pane offers a Guide button.
        hidden: Whether it is still being prepared (its manifest's ``hidden``): not listed in
            the sidebar or the overview, but found by search, which says so, and its pane
            opens like any other — so whoever prepares it can read its guide and try it.
        action: The button its status points at, drawn on its row of the Samples pane; none
            when nothing needs doing.
        news: With an update available, its newest change in one line, under its status on
            its row of the Samples pane; ``""`` otherwise.
        part_of: The title of the bundle it is installed with (ADR-107): listed through that
            bundle, not on its own, and found by search, which says so; ``""`` for none.
        bundle_pane: That bundle's pane, which it is drawn inside; ``""`` for none.
        features: The ``(id, name)`` of each sample feature whose settings its pane draws, so
            search opens them there.
        framed: Its pane draws a page of its own under its body (a sample feature's map).
        hue: The hue its pane and its rows wear.
        face: The drawing at the head of its pane, TRUSTED SVG (a shipped file); ``""``: none.
    """

    id: str
    title: str
    summary: str
    status: str
    tone: str
    has_guide: bool = False
    hidden: bool = False
    action: SampleAction | None = None
    news: str = ""
    part_of: str = ""
    bundle_pane: str = ""
    features: tuple[tuple[str, str], ...] = ()
    framed: bool = False
    hue: str = SAMPLE_LOOK.hue
    face: str = ""
    intro: str = ""

    @property
    def pane_id(self) -> str:
        """Its pane's id on the page (``sample:ankivocabulary``)."""
        return SAMPLE_PANE_PREFIX + self.id


@dataclass(frozen=True)
class OmniaPane:
    """A pane that is neither a feature's, a sample's nor a category's settings.

    Omnia's own (Sync: a page drawn in a frame, opened from a button on Omnia's row of the
    sidebar), or the Samples category's two (its list of samples, and its Features pane).

    Attributes:
        id: The pane's id on the page (``omnia:sync``): never a plugin id, which has no colon.
        label: Its name: the pane's title, and its button's tooltip (a ``Text`` pair).
        look: Its blurb, icon and hue.
        job: The background job whose progress its button shows (``setActionProgress``), or "".
    """

    id: str
    label: str
    look: PaneLook
    job: str = ""


#: Sync: copy decks and settings from another computer. It belongs to the whole add-on, so it
#: sits on Omnia's own row at the top of the sidebar, not in a category; its button shows a pull
#: in progress.
SYNC = OmniaPane(
    id="omnia:sync",
    label=Text("Sync", "Đồng bộ"),
    look=PaneLook(
        blurb=Text(
            "Copy decks and settings from your other computer.",
            "Chép deck và cài đặt từ máy tính kia của bạn.",
        ),
        icon=(
            "M4 12a8 8 0 0 1 13.7-5.7L20 8.5 M20 4v4.5h-4.5 "
            "M20 12a8 8 0 0 1-13.7 5.7L4 15.5 M4 20v-4.5h4.5"
        ),
        hue="blue",
        guide="sync",
    ),
    job="sync",
)

#: The Omnia Assistant (ADR-047, ADR-058): answers about Omnia, Anki and the learner's own
#: collection, from the bundled guides and (when shared) the collection. Not a
#: plugin (no card, no switch, no sidebar item): a pane of the whole add-on, beside Sync.
ASSISTANT = OmniaPane(
    id="omnia:assistant",
    label=Text("Assistant", "Trợ lý"),
    look=PaneLook(
        blurb=Text(
            "Ask about Omnia's features, your decks and Anki; answers say where they come "
            "from.",
            "Hỏi về các tính năng của Omnia, các deck của bạn và Anki; câu trả lời có ghi "
            "nguồn.",
        ),
        icon=(
            "M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z "
            "M8.5 12h.01 M12 12h.01 M15.5 12h.01"
        ),
        hue="cyan",
        # No header Guide: its page draws one of its own, beside its other buttons.
    ),
)

#: The panes of the whole add-on: buttons on Omnia's row of the sidebar.
OMNIA_PANES: tuple[OmniaPane, ...] = (SYNC, ASSISTANT)

#: Samples: every sample, with where it stands and the button its status points at. The ONE
#: item of the Samples category, so the sidebar stays short however many samples ship; the
#: sample opened from it is listed under it, nested, while it is the one open.
SAMPLES_PANE = OmniaPane(
    id="samples:library",
    label=Text("Samples", "Mẫu"),
    look=PaneLook(
        blurb=Text(
            "Ready-made note types: install one, and read how to study with it.",
            "Các note type làm sẵn: cài một mẫu, và đọc cách học với nó.",
        ),
        icon=SAMPLE_LOOK.icon,
        hue=SAMPLE_LOOK.hue,
        guide="sample-library",
    ),
)

#: The sample features that samples share (ADR-040), one tab each: the settings each shares on
#: every note type, and the note types it is added to, each with its own. A feature of one sample
#: is on that sample's pane. Opened by the Features button on the Samples category's heading.
SAMPLE_FEATURES_PANE = OmniaPane(
    id="samples:features",
    label=Text("Note type features", "Tính năng của note type"),
    look=PaneLook(
        blurb=Text(
            "Features that several samples use: add them to the note types of the samples you "
            "installed. A feature of one sample is on that sample's page.",
            "Các tính năng nhiều mẫu cùng dùng: thêm chúng vào note type của các mẫu bạn đã "
            "cài. Tính năng riêng của một mẫu nằm ở trang của mẫu đó.",
        ),
        # Blocks with one being added: features you put on a note type.
        icon="M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M17.5 14v7 M14 17.5h7",
        hue=SAMPLE_LOOK.hue,
    ),
)


def pane_guide(pane_id: str) -> tuple[str, str] | None:
    """``(name, guide)`` of the pane that is not a feature's whose Guide asked, or None.

    The panes of the whole add-on, the Samples list and the AI settings: each names its guide
    in its look, as a feature names it in its plugin.
    """
    panes = {
        pane.id: (pane.label, pane.look)
        for pane in (*OMNIA_PANES, SAMPLES_PANE, AI_FEATURES_PANE)
    }
    for category, look in EMBEDDED_SETTINGS.items():
        pane = SettingsPane(category, look, embedded=True)
        panes[pane.id] = (
            pane.title(tr(category_style(category).title or category)),
            look,
        )
    found = panes.get(pane_id)
    if found is None or not found[1].guide:
        return None
    return tr(found[0]), found[1].guide


#: The Features button's words, on the heading of the Samples and the AI categories.
FEATURES_BUTTON = Text("Features", "Tính năng")


@dataclass(frozen=True)
class FeaturePage:
    """A part of a category that has no switch, drawn as a page on a tab of its Features pane.

    Attributes:
        id: Its tab's id (``data-tab``), which search points at.
        look: Its name (its look's title), one line, icon, hue, guide and the other names search
            finds it by.
    """

    id: str
    look: PaneLook

    @property
    def tab(self) -> SectionTab:
        """Its tab, drawn as a sample feature's is: its icon in its hue, then its name."""
        return SectionTab(
            id=self.id,
            name=self.look.title,
            description=self.look.blurb,
            style=FeatureStyle(icon=self.look.icon, hue=self.look.hue),
        )


#: The clippers (the Web and Desktop Clippers): installing each, the connection service they
#: reach Anki through (Word Lookup), and which of their buttons each shows. Not a plugin (no
#: switch): a page of the AI category's Features, since what the clippers do is look words up
#: and write notes with Omnia's AI.
CLIPPERS = FeaturePage(
    id="clippers",
    look=PaneLook(
        title=Text("Clippers", "Clipper"),
        blurb=Text(
            "Install the clippers, check their connection to Anki, and choose which buttons "
            "each one shows.",
            "Cài các clipper, kiểm tra kết nối của chúng với Anki, và chọn mỗi clipper hiện "
            "những nút nào.",
        ),
        # Scissors: a clipper cuts a word out of a page.
        icon=(
            "M6 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6z "
            "M20 4 8.1 15.9 M14.5 14.5 20 20 M8.1 8.1 12 12"
        ),
        hue="sky",
        guide="clippers",
        terms=(
            Text("Word Lookup", "Word Lookup"),
            Text("Connection service", "Dịch vụ kết nối"),
            Text("Service port", "Cổng dịch vụ"),
            Text("Omnia Web Clipper", "Omnia Web Clipper"),
            Text("Omnia Desktop Clipper", "Omnia Desktop Clipper"),
            Text("Fix a phrase", "Sửa một câu"),
        ),
    ),
)

#: The AI category's Features: what Omnia's AI offers that is not switched on or off, one page
#: each (the Clippers). Opened by the Features button on the AI heading, as the Samples one
#: opens the sample features.
AI_FEATURES_PANE = OmniaPane(
    id="ai:features",
    label=Text("AI features", "Tính năng AI"),
    look=PaneLook(
        blurb=Text(
            "Parts of Omnia's AI that have no switch of their own, each on its tab.",
            "Các phần AI của Omnia không có công tắc riêng, mỗi phần một tab.",
        ),
        icon=SAMPLE_FEATURES_PANE.look.icon,
        hue="grey",
        # ponytail: one guide for the pane -- a second page on it wants a Guide per tab.
        guide=CLIPPERS.look.guide,
    ),
)

#: Each category whose Features pane holds pages, by group name: the pane and its pages, in
#: tab order.
FEATURE_PAGES: dict[str, tuple[OmniaPane, tuple[FeaturePage, ...]]] = {
    "AI": (AI_FEATURES_PANE, (CLIPPERS,)),
}


@dataclass(frozen=True)
class CategoryModel:
    """One category: its features in display order, then its samples.

    Attributes:
        name: The group name — the identity a plugin declares, never translated.
        style: How the category is painted (its title and blurb in both languages).
        features: The category's features, already in display order.
        samples: Its samples, drawn after the features (the Samples category's).
        settings: Its settings pane, opened from its heading, if it has one.
        sample_features: The features samples share, one tab each of the Features pane (the Samples
            category's; its heading offers the pane only when there is one).
        pages: Its parts with no switch (the AI category's Clippers), one tab each of its
            Features pane (``pages_pane``).
        pages_pane: The Features pane those pages are drawn in.
    """

    name: str
    style: CategoryStyle
    features: list[FeatureModel]
    samples: tuple[SampleModel, ...] = ()
    settings: SettingsPane | None = None
    sample_features: tuple[SectionTab, ...] = ()
    pages: tuple[FeaturePage, ...] = ()
    pages_pane: OmniaPane | None = None

    @property
    def title(self) -> str:
        """The category's name in the current language (the group name when it has no title)."""
        return tr(self.style.title or self.name)

    @property
    def listed_samples(self) -> tuple[SampleModel, ...]:
        """Its samples the sidebar and the overview list: all but those still being prepared,
        and the members of a bundle (listed through it)."""
        return tuple(
            sample
            for sample in self.samples
            if not sample.hidden and not sample.part_of
        )

    @property
    def features_pane(self) -> OmniaPane | None:
        """The pane its heading's Features button opens: its sample features, or its pages."""
        if self.listed_samples and self.sample_features:
            return SAMPLE_FEATURES_PANE
        return self.pages_pane if self.pages else None


def status_text(*, enabled: bool, active: bool) -> str:
    """A feature's state in a word: on, off, or a failed enable."""
    if enabled and not active:
        return t("failed to enable — see logs", "không bật được — xem log")
    return t("active", "đang chạy") if active else t("off", "tắt")


def category_models(
    groups: list[tuple[str, list[FeatureModel]]],
    *,
    order: Collection[str] = (),
    settings_tabs: Mapping[str, Sequence[SectionTab]] | None = None,
    samples: Sequence[SampleModel] = (),
    sample_features: Sequence[SectionTab] = (),
) -> list[CategoryModel]:
    """Resolve grouped features into ordered categories, each with its samples and settings.

    Args:
        groups: ``[(group_name, [FeatureModel])]`` in display order (what
            :func:`omnia.core.manager.group_plugins` produces; it drops a group with no feature).
        order: Every category's display order; a category with samples or settings but no
            feature is put back at its place in it.
        settings_tabs: Each category's settings sections, in tab order (ADR-041); such a
            category gets a settings pane of them.
        samples: The samples, in the order they are listed: the Samples category's items.
        sample_features: The features samples share, the tabs of the Samples category's Features
            pane (drawn only with samples).

    Returns:
        One :class:`CategoryModel` per category that has a feature, a sample or settings.
    """
    tabs = settings_tabs or {}
    listed = {SAMPLES_CATEGORY: tuple(samples)} if samples else {}
    features = dict(groups)
    names = list(features)
    for name in order:
        if name not in features and (
            listed.get(name) or _settings_of(name, tabs) or name in FEATURE_PAGES
        ):
            names.insert(_place(name, names, order), name)
    return [
        CategoryModel(
            name=name,
            style=category_style(name),
            features=features.get(name, []),
            samples=listed.get(name, ()),
            settings=_settings_of(name, tabs),
            sample_features=tuple(sample_features) if listed.get(name) else (),
            pages=FEATURE_PAGES[name][1] if name in FEATURE_PAGES else (),
            pages_pane=FEATURE_PAGES[name][0] if name in FEATURE_PAGES else None,
        )
        for name in names
    ]


def _settings_of(
    name: str, tabs: Mapping[str, Sequence[SectionTab]]
) -> SettingsPane | None:
    """``name``'s settings pane: a page of its own, or its settings sections, or none."""
    if name in EMBEDDED_SETTINGS:
        return SettingsPane(name, EMBEDDED_SETTINGS[name], embedded=True)
    if tabs.get(name):
        return SettingsPane(name, SECTIONS, tabs=tuple(tabs[name]))
    return None


def _place(name: str, names: list[str], order: Collection[str]) -> int:
    """Where ``name`` goes among ``names``: before the first one that comes after it."""
    ranked = list(order)
    after = ranked.index(name)
    for index, other in enumerate(names):
        if other in ranked and ranked.index(other) > after:
            return index
    return len(names)
