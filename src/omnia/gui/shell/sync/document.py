"""The Sync panel's markup: two halves, one per machine, and nothing about networking.

The user's model is two steps and the page is built to show exactly those:

* **This machine** — a switch, the ID to read out, and the access code beneath it. Two numbers,
  the way remote-desktop tools do it, and for the same reason: without a rendezvous server the ID
  has to BE the address, which uses up every digit it has
  (:mod:`omnia.core.sync.identity.pairing`).
* **The other machine** — a box for its ID, a box for its code, and a button that says whether
  it worked. What that machine HOLDS opens in its own window.

Every state the panel can be in gets words rather than a spinner that stops: not ready, sharing
off, sharing on, checking, connected, and each way a connection fails. That is the whole design
— a sync that cannot start is the normal case while someone sets this up, and "could not
connect" is the answer that leaves them with nothing to try.

Every word is in Omnia's current language when the page is built; a switch rebuilds it.

Pure string building, no ``aqt`` — so the page unit-tests headless.
"""

from __future__ import annotations

import html
from dataclasses import dataclass

from omnia.core.language.i18n import t, tr
from omnia.gui.shell.kit.assets import read_asset, with_i18n, with_tokens


@dataclass(frozen=True)
class PanelState:
    """Everything the page needs to draw itself.

    Attributes:
        sharing: Whether this machine currently answers.
        machine_id: The number to show for this machine, or "" when nothing could dial it.
        access_code: The code to show beneath it.
        local_status: A sentence about THIS machine — sharing would not start, the code was
            replaced. Like ``status``, it may be a :class:`~omnia.core.language.i18n.Text`, resolved
            when the page is drawn, so a redraw after a language switch rewords it. Its own field rather than sharing ``status``: that one is rendered inside
            the other machine's card, so a local port conflict appeared under "The other
            computer" in the same orange used for "could not reach that ID", and read as a
            failure to reach a peer the user had not tried yet.
        peer_id: The last ID typed for the other machine, remembered between openings.
        peer_code: The last code typed for it. Remembered too — it is the pair that opens a
            machine, and remembering half of it means retyping the other half every time.
        status: A sentence about the other machine — the result of the last check, or "".
        port: The port this computer offers on (``machine.toml``, this computer's only),
            changed under its half when another program holds it.
        connected: Whether ``status`` is a success rather than a failure. What the other
            machine HOLDS is not in here: it opens in its own window
            (:mod:`omnia.gui.shell.sync.offer.document`), because pairing is done once per pair of
            machines and picking is the thing somebody comes back to — sharing one panel would
            scroll the ID and the access code away exactly when they are being read out.
    """

    sharing: bool = False
    machine_id: str = ""
    access_code: str = ""
    local_status: str = ""
    peer_id: str = ""
    peer_code: str = ""
    status: str = ""
    connected: bool = False
    port: int = 0


def build_sync_html(state: PanelState, *, dark: bool, tailscale_row: str = "") -> str:
    """Build the complete Sync page.

    Args:
        state: Everything the two halves show.
        dark: Whether Anki is in night mode.
        tailscale_row: The Tailscale row's markup (:mod:`omnia.gui.shell.sync.tailscale.row`), drawn
            at the foot of this computer's half; "" draws none.
    """
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        css=with_tokens(read_asset(__file__, "web", "page.css")),
        this_machine=_this_machine_html(state, tailscale_row),
        other_machine=_other_machine_html(state),
        js=with_i18n(read_asset(__file__, "web", "page.js")),
    )


def _this_machine_html(state: PanelState, tailscale_row: str = "") -> str:
    """The half about this computer: the switch, the ID to read out, and the Tailscale row."""
    checked = " checked" if state.sharing else ""
    if not state.sharing:
        # Not "no ID": the ID exists, it is simply not answering. Saying which of the two is the
        # case is the difference between "turn this on" and "something is wrong here".
        body = '<p class="sync-note">{}</p>'.format(
            html.escape(
                t(
                    "Turn this on when you want to copy from this computer to another one. "
                    "It stays off until you do.",
                    "Bật lên khi bạn muốn chép từ máy tính này sang máy khác. Nó sẽ tắt cho "
                    "tới khi bạn bật.",
                )
            )
        )
    elif not state.machine_id:
        body = '<p class="sync-warn">{}</p>'.format(
            html.escape(
                t(
                    "This computer has no address another one could reach right now. Connect "
                    "it to a network, then turn sharing off and on again.",
                    "Lúc này máy tính này không có địa chỉ nào để máy khác kết nối tới. Hãy "
                    "kết nối mạng, rồi tắt chia sẻ và bật lại.",
                )
            )
        )
    else:
        type_both = t(
            "Type both of these into the other computer.",
            "Gõ cả hai số này vào máy tính kia.",
        )
        new_code = t("New code", "Mã mới")
        hint = t(
            "The ID stays. A new code stops the old one opening this computer.",
            "ID vẫn giữ nguyên. Mã mới khiến mã cũ không mở được máy tính này nữa.",
        )
        body = (
            f'<p class="sync-note">{html.escape(type_both)}</p>'
            '<div class="sync-pair">'
            f'{_number_html("ID", "sync-id", state.machine_id)}'
            f'{_number_html(t("Access code", "Mã truy cập"), "sync-code", state.access_code)}'
            "</div>"
            '<div class="sync-row">'
            '<button class="sync-btn sync-btn-quiet" id="sync-regen">'
            f"{html.escape(new_code)}</button>"
            f'<span class="sync-hint">{html.escape(hint)}</span>'
            "</div>"
        )
    note = ""
    if state.local_status:
        # Green when sharing is on and the sentence is about something that worked; orange when
        # it is not, which is every failure this card can report.
        kind = "sync-ok" if state.sharing else "sync-warn"
        note = (
            f'<p class="{kind}" id="sync-local-status">'
            f"{html.escape(tr(state.local_status))}</p>"
        )
    return (
        '<section class="sync-card">'
        f'<div class="sync-head"><h2>{html.escape(t("This computer", "Máy tính này"))}</h2>'
        '<label class="sync-switch"><input type="checkbox" id="sync-sharing"'
        f'{checked}><span class="sync-slider"></span></label></div>'
        f"{body}{note}{_port_html(state.port)}{tailscale_row}"
        "</section>"
    )


def _port_html(port: int) -> str:
    """The port this computer offers on, changed here when another program holds it.

    This computer's own setting (``machine.toml``): the other computer reads it inside the ID.
    Hidden until asked for, behind a small toggle: almost nobody needs it, and a number box on
    the card would read as one more thing to fill in.
    """
    if not port:
        return ""
    label = t("Port", "Cổng")
    hint = t(
        "Change it only if another program already uses this port. The ID changes with it.",
        "Chỉ đổi khi một chương trình khác đang dùng cổng này. ID sẽ đổi theo.",
    )
    return (
        '<details class="sync-more" id="sync-port-row">'
        f"<summary>{html.escape(t('Port {port}', 'Cổng {port}', port=port))}</summary>"
        '<div class="sync-row">'
        f'<label class="sync-label" for="sync-port">{html.escape(label)}</label>'
        f'<input class="sync-input sync-input-short" id="sync-port" type="number" '
        f'min="1024" max="65535" value="{int(port)}" inputmode="numeric">'
        f'<button class="sync-btn sync-btn-quiet" id="sync-port-use">'
        f"{html.escape(t('Use this port', 'Dùng cổng này'))}</button>"
        "</div>"
        f'<p class="sync-hint">{html.escape(hint)}</p>'
        "</details>"
    )


def _number_html(label: str, handle: str, value: str) -> str:
    """One of the two numbers, with its label ABOVE it rather than beside it.

    Beside it, the label competes for the row and a nine-digit code wraps onto a second line —
    which is the one thing a number somebody has to transcribe must not do.
    """
    return (
        '<div class="sync-field"><div class="sync-field-body">'
        f'<span class="sync-label">{html.escape(label)}</span>'
        f'<span class="sync-number" id="{handle}">{html.escape(value)}</span></div>'
        f'<button class="sync-btn sync-btn-small" data-copy="{handle}">'
        f'{html.escape(t("Copy", "Sao chép"))}</button></div>'
    )


def _other_machine_html(state: PanelState) -> str:
    """The half about the other computer: paste its ID, check it, then see what it has."""
    status = ""
    if state.status:
        kind = "sync-ok" if state.connected else "sync-warn"
        status = (
            f'<p class="{kind}" id="sync-status">{html.escape(tr(state.status))}</p>'
        )
    heading = t("The other computer", "Máy tính kia")
    note = t("Type the two numbers it shows.", "Gõ hai số mà máy đó hiển thị.")
    its_id = t("its ID", "ID của máy đó")
    its_code = t("its access code", "mã truy cập của máy đó")
    check = t("Check", "Kiểm tra")
    return (
        '<section class="sync-card">'
        f"<h2>{html.escape(heading)}</h2>"
        f'<p class="sync-note">{html.escape(note)}</p>'
        '<div class="sync-row">'
        f'<input class="sync-input" id="sync-peer" value="{html.escape(state.peer_id)}" '
        f'placeholder="{html.escape(its_id)}" inputmode="numeric" spellcheck="false">'
        f'<input class="sync-input sync-input-short" id="sync-peer-code" '
        f'value="{html.escape(state.peer_code)}" placeholder="{html.escape(its_code)}" '
        'inputmode="numeric" spellcheck="false">'
        f'<button class="sync-btn" id="sync-check">{html.escape(check)}</button>'
        "</div>"
        f"{status}"
        "</section>"
    )
