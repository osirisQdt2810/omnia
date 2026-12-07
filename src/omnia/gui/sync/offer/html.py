"""The picker: what the other machine has, and what to take from it.

Its own page, and its own window, rather than more rows under the pairing panel. Those are two
different jobs — one is set up once per pair of machines and then never looked at again, the
other is the thing you come back to — and a panel that does both makes the ID and the access code
scroll away exactly when somebody is trying to read them out.

How the tree behaves is the whole design:

* **Collapsed to the top level.** A real collection has hundreds of decks; a list that opens with
  all of them is one nobody reads. An arrow on any deck that has sub-decks opens ONE level.
* **Clicking the name picks the deck and everything under it**, and clicking again unpicks the
  same. That is what "sync this deck" means, and making somebody tick forty children by hand is
  how a picker gets abandoned halfway.
* **A parent whose children were picked one at a time renders partial**, never picked — drawing
  it as picked would promise to bring a parent nobody chose.

Pure string building, no ``aqt`` — the page unit-tests headless. The selection rules live in
:mod:`omnia.core.sync.pull.tree`, which has no HTML in it.
"""

from __future__ import annotations

import html
from typing import Any

from omnia.core.language.i18n import t, tr
from omnia.core.registry import get_registered
from omnia.core.sync.pull.tree import DeckRow, DeckTree
from omnia.gui.shell.kit.assets import read_asset, with_i18n, with_sender, with_tokens


def machine_name(inventory: Any) -> str:
    """What to call the machine ``inventory`` came from, in a sentence."""
    return inventory.machine or t("the other computer", "máy tính kia")


def build_offer_html(inventory: Any, *, dark: bool) -> str:
    """Build the complete picker page for ``inventory``, in Omnia's current language."""
    tree = DeckTree.from_entries(inventory.decks)
    return read_asset(__file__, "web", "offer.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        css=with_tokens(read_asset(__file__, "web", "offer.css")),
        heading=html.escape(
            t("On {machine}", "Trên {machine}", machine=machine_name(inventory))
        ),
        decks=_tree_html(tree),
        extras=_extras_html(inventory),
        js=with_i18n(with_sender(read_asset(__file__, "web", "offer.js"))),
    )


def _tree_html(tree: DeckTree) -> str:
    """Every deck as a row, collapsed to the top level."""
    rows = tree.rows()
    if not rows:
        empty = t(
            "There are no decks on that computer.", "Máy tính đó không có deck nào."
        )
        return f'<p class="offer-note">{html.escape(empty)}</p>'
    return f'<ul class="offer-tree">{"".join(_row_html(row) for row in rows)}</ul>'


def _row_html(row: DeckRow) -> str:
    """One deck.

    Everything the page needs to run the tree is on the element: its full name, its depth, and
    whether it starts hidden. The JS reads structure out of the NAMES (a sub-deck's name starts
    with its parent's, plus ``::``) rather than keeping a parallel model that can disagree with
    what is on screen.
    """
    node = row.node
    show = html.escape(t("Show sub-decks", "Hiện các deck con"), quote=True)
    arrow = (
        f'<button type="button" class="offer-arrow" aria-label="{show}">'
        '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6 4l4 4-4 4" '
        'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        'stroke-linejoin="round"/></svg></button>'
        if row.expandable
        else '<span class="offer-arrow offer-arrow-none" aria-hidden="true"></span>'
    )
    return (
        f'<li class="offer-row{"" if row.depth == 0 else " offer-hidden"}" '
        f'data-deck="{html.escape(node.name, quote=True)}" data-depth="{row.depth}" '
        f'data-cards="{node.cards}" style="--depth:{row.depth}">'
        f"{arrow}"
        f'<button type="button" class="offer-name">{html.escape(row.label)}</button>'
        f'<span class="offer-cards">{_count_html(row)}</span>'
        "</li>"
    )


def _count_html(row: DeckRow) -> str:
    """The one number on the right of a row, and what it counts.

    A parent is picked for what is UNDER it, so that is the number it shows; its own cards are
    a footnote and appear only when there are any. Showing both unconditionally put
    "75,760 in all" beside a bare "0" on every parent in the tree, which reads as two
    unrelated figures and made the column impossible to scan.
    """
    node = row.node
    if not row.expandable:
        return f"{node.cards:,}"
    in_all = html.escape(t("in all", "tất cả"))
    total = f'{node.total_cards:,} <span class="offer-total">{in_all}</span>'
    if not node.cards:
        return total
    here = html.escape(t("{count} here", "{count} ở đây", count=f"{node.cards:,}"))
    return f'{total} <span class="offer-total">\u00b7 {here}</span>'


def _extras_html(inventory: Any) -> str:
    """Note types and settings, as two sections of chips you click.

    Note types are not picked the way decks are. They light up because a chosen deck needs them
    — a different colour, because it is a different thing from choosing something — and clicking
    one DROPS it: the deck still comes, its notes of that type do not. A deck holding two note
    types where only one is worth carrying is the case this exists for.
    """
    return (
        '<div class="offer-extras">'
        + _section_html(
            "note-types",
            t("Note types", "Note type"),
            t(
                "They light up green when a deck needs them; click one to leave it behind and "
                "the deck still comes without those notes. Click one nothing needs to bring "
                "just its definition, with no notes at all.",
                "Note type sáng màu xanh khi một deck cần đến nó; bấm vào để bỏ lại, deck vẫn "
                "được chép nhưng không kèm các note đó. Bấm vào một note type không deck nào "
                "cần để chỉ lấy định nghĩa của nó, không kèm note nào.",
            ),
            [
                _chip_html("note-type", entry.name, _notes_label(entry))
                for entry in getattr(inventory, "note_types", ())
            ],
            empty=t(
                "That computer has no note types.",
                "Máy tính đó không có note type nào.",
            ),
        )
        + _section_html(
            "config",
            t("Settings", "Cài đặt"),
            t(
                "Omnia's own settings for these features. API keys never travel.",
                "Cài đặt riêng của Omnia cho các tính năng này. API key không bao giờ được "
                "chép đi.",
            ),
            [
                _chip_html("feature", name, "", shown=_feature_name(name))
                for name in getattr(inventory.config, "features", ())
            ],
            empty=t(
                "Nothing is configured over there.", "Bên máy đó chưa thiết lập gì."
            ),
        )
        + "</div>"
    )


def _section_html(
    handle: str, title: str, note: str, chips: list[str], *, empty: str
) -> str:
    body = (
        f'<div class="offer-chips">{"".join(chips)}</div>'
        if chips
        else f'<p class="offer-note">{html.escape(empty)}</p>'
    )
    return (
        f'<section class="offer-extra" data-extra="{handle}">'
        f"<h3>{html.escape(title)}</h3>"
        f'<p class="offer-note">{html.escape(note)}</p>'
        f"{body}"
        "</section>"
    )


def _chip_html(kind: str, name: str, detail: str, *, shown: str = "") -> str:
    """One clickable chip. Its state is a class the page is TOLD, never one it works out.

    ``name`` is what is picked (a note type's name, a settings section's id); ``shown`` what
    the chip says when that is not the name itself.
    """
    suffix = (
        f'<span class="offer-chip-detail">{html.escape(detail)}</span>'
        if detail
        else ""
    )
    return (
        f'<button type="button" class="offer-chip offer-idle" data-kind="{kind}" '
        f'data-name="{html.escape(name, quote=True)}">'
        f'<span class="offer-chip-name">{html.escape(shown or name)}</span>{suffix}'
        "</button>"
    )


def _feature_name(section: str) -> str:
    """A settings section by the name its feature goes by ("Audio Speed", not
    ``audio_speed``); a section this build does not know keeps its id."""
    component = get_registered().get(section)
    return tr(getattr(component, "name", "") or section)


def _notes_label(entry: Any) -> str:
    """How many notes use a note type — the number that says whether it matters."""
    count = int(getattr(entry, "notes", 0) or 0)
    if not count:
        return ""
    return f"{count:,}"
