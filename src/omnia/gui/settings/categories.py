"""Presentation metadata for the settings page: the CATEGORIES (icon, blurb, accent) and each
FEATURE's icon and hue.

Purely visual, so it lives in ``gui`` — ``core`` must never import ``gui``, and ``core`` has
no business knowing an SVG path. This table is also the categories' DISPLAY ORDER: it is the
only place that lists them, and :func:`category_order` hands that order to
:func:`omnia.core.manager.group_plugins`, which knows how to sort but not what the sections
are. Keeping order and paint in one table means a category cannot exist in one and be missing
from the other.

Nothing here is derived from a plugin: a category is a *group name*, and the page stays
generic over the registry (ADR-002, ADR-011/012). A plugin declaring an unlisted group still
renders — it falls back to :data:`DEFAULT_CATEGORY_STYLE`, whose accents point at the theme
variables so it matches whichever palette is active.

Each feature has its own icon and hue (:data:`FEATURE_STYLES`), so a sidebar of a dozen items is
not a dozen identical squares. The hue is identity only — the icon tile — and never the colour of
a control. Keyed by plugin id, which is persisted and never renamed (CONVENTIONS, "Package
structure"); a plugin with no entry falls back to its category's icon and a grey hue.

This module imports nothing from ``aqt``/``anki`` so it tests headless.
"""

from __future__ import annotations

from dataclasses import dataclass

from omnia.core.i18n import Text


@dataclass(frozen=True)
class CategoryStyle:
    """How one category is painted on the landing grid.

    Attributes:
        icon: SVG path data (the ``d`` attribute) drawn in a 24x24 viewBox, stroked with
            ``currentColor``. A TRUSTED constant — emitted raw into the page, so nothing
            derived from a plugin or from config may ever be assigned here.
        blurb: One line, shown on the tile and in the category header (a ``Text`` pair).
        accent_from: Gradient start; either ``#rrggbb`` or a ``var(--…)`` theme reference.
        accent_to: Gradient end; same two forms as ``accent_from``.
        title: The category's name on screen (a ``Text`` pair), or ``""`` to show the group
            name itself. The group NAME stays the identity — what a plugin declares, what
            :data:`~omnia.gui.settings.html.CATEGORY_ACTIONS` is keyed by, what the DOM handle
            is built from — so translating a category never moves a plugin or breaks a link.
    """

    icon: str
    blurb: str
    accent_from: str
    accent_to: str
    title: str = ""


# Insertion order IS the section order on the landing page (see ``category_order``); a group
# nobody lists here still renders, after these, with ``DEFAULT_CATEGORY_STYLE``.
#
# ``docs/guide.md`` §2.1 lists these categories for the user. Nothing checks that it agrees —
# pinning prose against a table costs more than the drift does — so editing here means editing
# there, and this line is the only reminder there is.
#
# There is deliberately no "Integrations" here. Smart Notes has a tab by that name — the clipper
# cards, their install buttons and their per-clipper "Lookup…" settings — and a category on this
# grid sharing the word read as the same place while being an unrelated plugin bucket holding a
# single on/off switch. One name, one meaning: integrations are a Smart Notes thing.
CATEGORY_STYLES: dict[str, CategoryStyle] = {
    "Reviewing": CategoryStyle(
        icon=(
            "M12 2 2 7l10 5 10-5-10-5z M2 17l10 5 10-5 M2 12l10 5 10-5"
        ),  # stacked cards
        blurb=Text(
            "What happens while you review a card.",
            "Những gì diễn ra khi bạn ôn một thẻ.",
        ),
        title=Text("Reviewing", "Ôn tập"),
        accent_from="#5b6ef5",
        accent_to="#8a5cf6",
    ),
    "Grading": CategoryStyle(
        icon=(
            "M22 11.08V12a10 10 0 1 1-5.93-9.14 M22 4 12 14.01l-3-3"
        ),  # check in a circle
        blurb=Text(
            "How an answer turns into an ease.",
            "Câu trả lời được chấm thành điểm ra sao.",
        ),
        title=Text("Grading", "Chấm điểm"),
        accent_from="#10b981",
        accent_to="#22d3ee",
    ),
    "AI": CategoryStyle(
        icon=(
            "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z "
            "M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15z"
        ),  # sparkles
        blurb=Text(
            "Generate and fill fields with language models.",
            "Tạo nội dung và điền vào field bằng model ngôn ngữ.",
        ),
        title=Text("AI", "AI"),
        accent_from="#8b5cf6",
        accent_to="#ec4899",
    ),
    "Editing": CategoryStyle(
        icon=(
            "M12 20h9 M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z"
        ),  # pencil
        blurb=Text("Keep notes and fields tidy.", "Giữ note và field gọn gàng."),
        title=Text("Editing", "Chỉnh sửa"),
        accent_from="#f59e0b",
        accent_to="#f43f5e",
    ),
    "Samples & study": CategoryStyle(
        icon=(
            "M2 4h7a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H2z "
            "M22 4h-7a3 3 0 0 0-3 3v13a2 2 0 0 1 2-2h8z"
        ),  # open book
        blurb=Text(
            "Ready-made note types and how to study with them.",
            "Note type dựng sẵn và cách học với chúng.",
        ),
        title=Text("Samples & study", "Mẫu & cách học"),
        accent_from="#14b8a6",
        accent_to="#6366f1",
    ),
    "Progress": CategoryStyle(
        icon="M3 17l6-6 4 4 8-8 M14 7h7v7",  # trending up
        blurb=Text(
            "See how far your learning has come.", "Xem bạn đã học được tới đâu."
        ),
        title=Text("Progress", "Tiến độ"),
        accent_from="#0ea5e9",
        accent_to="#10b981",
    ),
}

DEFAULT_CATEGORY_STYLE = CategoryStyle(
    icon="M3 3h7v7H3z M14 3h7v7h-7z M14 14h7v7h-7z M3 14h7v7H3z",  # grid
    blurb=Text("Features in this group.", "Các tính năng trong nhóm này."),
    # Theme variables, not literal colours: an unlisted group inherits the active palette
    # instead of guessing one that only works in light or only in dark mode.
    accent_from="var(--accent)",
    accent_to="var(--accent-2)",
)


# ``FeaturePlugin.group`` defaults to "General", so a plugin whose author never picked a group
# lands here. Nothing does today — word_lookup was the only occupant and is now always-on, with
# no card at all — so the section renders only if a future plugin forgets to choose. Kept for
# exactly that: a plugin with no group must still appear somewhere rather than vanish. It borrows
# the default's icon and accents, because a catch-all should not compete with the named groups
# for attention.
CATEGORY_STYLES["General"] = CategoryStyle(
    icon=DEFAULT_CATEGORY_STYLE.icon,
    blurb=Text(
        "Everything that belongs to none of the above.",
        "Những gì không thuộc nhóm nào ở trên.",
    ),
    title=Text("General", "Chung"),
    accent_from=DEFAULT_CATEGORY_STYLE.accent_from,
    accent_to=DEFAULT_CATEGORY_STYLE.accent_to,
)


def category_style(group_name: str) -> CategoryStyle:
    """Return the style for a group, or :data:`DEFAULT_CATEGORY_STYLE` if it is unlisted."""
    return CATEGORY_STYLES.get(group_name, DEFAULT_CATEGORY_STYLE)


def category_order() -> tuple[str, ...]:
    """The categories' display order — the styled ones, in the order they are declared.

    Handed to :func:`omnia.core.manager.group_plugins`. Sorting is a mechanism and lives in
    ``core``; WHICH sections exist and in what order is presentation and lives here.
    """
    return tuple(CATEGORY_STYLES)


@dataclass(frozen=True)
class FeatureStyle:
    """How one feature is recognised in the sidebar, the overview and its own page.

    Attributes:
        icon: SVG path data in a 24x24 viewBox, stroked with ``currentColor``. A TRUSTED constant,
            like :attr:`CategoryStyle.icon`.
        hue: A name from the hue table in ``gui/web/tokens.css`` (``[data-hue="…"]``).
    """

    icon: str
    hue: str


#: The hue of a feature that has no entry below: neutral, so it never claims another's colour.
FALLBACK_HUE = "grey"

FEATURE_STYLES: dict[str, FeatureStyle] = {
    "auto_flip": FeatureStyle(
        icon="M20 11a8 8 0 1 0-2.3 5.7 M20 4v5h-5 M12 8v4l2.5 1.5", hue="indigo"
    ),
    "word_mastery": FeatureStyle(icon="M3 20h5v-5h5v-5h5V5h3", hue="teal"),
    "audio_speed": FeatureStyle(
        icon="M12 14l4-4 M3.5 18.5a9 9 0 1 1 17 0 M12 6v1.5 M6 9.5l1 .8 M18 9.5l-1 .8",
        hue="orange",
    ),
    "voice_answer": FeatureStyle(
        icon=(
            "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z "
            "M18.5 11a6.5 6.5 0 0 1-13 0 M12 17.5V21 M9 21h6"
        ),
        hue="rose",
    ),
    "typed_accuracy": FeatureStyle(
        icon=(
            "M4 6h16a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z "
            "M6.5 10h.01 M10 10h.01 M13.5 10h.01 M17 10h.01 M8 14h8"
        ),
        hue="green",
    ),
    "overdue_guard": FeatureStyle(
        icon=(
            "M12 21.5s7.5-3.6 7.5-9.5V5.5L12 3 4.5 5.5V12c0 5.9 7.5 9.5 7.5 9.5z "
            "M12 8v4.2l2.4 1.4"
        ),
        hue="amber",
    ),
    "smart_notes": FeatureStyle(
        icon=(
            "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z "
            "M19 15l.8 1.9 1.9.8-1.9.8L19 20.4l-.8-1.9-1.9-.8 1.9-.8z"
        ),
        hue="violet",
    ),
    "phrase_check": FeatureStyle(
        icon="M3.5 16 8 5l4.5 11 M5.3 12h5.4 M14 16.5l2.8 2.8L22 13", hue="fuchsia"
    ),
    "note_maintenance": FeatureStyle(
        icon=(
            "M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.5-3.5a6 6 0 0 1-7.9 "
            "7.9l-6.6 6.6a2.1 2.1 0 0 1-3-3l6.6-6.6a6 6 0 0 1 7.9-7.9z"
        ),
        hue="ochre",
    ),
    "cultivation": FeatureStyle(
        icon=(
            "M12 21v-8 M12 13c0-4 3-6.5 7.5-6.5 0 4.5-3 6.5-7.5 6.5z "
            "M12 15.5C12 12 9.5 10 5 10c0 3.8 2.5 5.5 7 5.5z"
        ),
        hue="emerald",
    ),
}


def feature_style(plugin_id: str, group_name: str) -> FeatureStyle:
    """``plugin_id``'s icon and hue; one with no entry wears its category's icon, in grey."""
    style = FEATURE_STYLES.get(plugin_id)
    if style is not None:
        return style
    return FeatureStyle(icon=category_style(group_name).icon, hue=FALLBACK_HUE)
