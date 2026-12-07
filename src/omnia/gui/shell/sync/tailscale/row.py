"""The Tailscale row of the Sync pane's "This computer" card: one line of state, one next step.

Sync works on its own when the two computers share a network. On two different networks it needs
Tailscale on both, signed in to one account, and each missing step is one row state with one
action:

* **checking** — nothing is drawn as fact before the detector answered;
* **not installed** — *Install Tailscale* (Windows, macOS) or *Open install page* (Linux, where
  there is no installer file to download), with what installing will ask of the user;
* **installed, not connected** — *Open Tailscale* where there is an app to open, and the sign-in
  hint: the same account on both computers;
* **connected** — one green line, no button;
* **reachable, Tailscale not found** — this computer has a mesh-range address but Tailscale is not
  on disk. That range is shared address space (a phone tether, a mobile modem or a campus network
  can hand one out), so the row does NOT claim Tailscale: it says the computer may already be
  reachable, and keeps the install step and *Check again* in reach in case it is not.

Every state but *connected* says that none of this is needed on the same network, so nobody
installs a VPN to copy a deck across their own desk. *Check again* is there for when the user
comes back from the installer or the sign-in: nothing tells Anki that Tailscale just connected.

Pure string building, no ``aqt`` — so each state unit-tests headless.
"""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Optional

from omnia.core.language.i18n import t, tr
from omnia.core.sync.tailscale import (
    CONNECTED,
    LINUX,
    MACOS,
    NOT_CONNECTED,
    NOT_INSTALLED,
    TailscaleStatus,
)


@dataclass(frozen=True)
class TailscaleRow:
    """What the row shows.

    Attributes:
        status: The detector's answer, or None while it has not answered yet.
        note: The last action's result (a :class:`~omnia.core.language.i18n.Text`, resolved when drawn):
            the installer opened, the download failed. "" when there is none.
        failed: Whether ``note`` reports a failure (orange) rather than a step done (green).
        busy: Whether the installer is downloading — its button stays disabled until it lands.
    """

    status: Optional[TailscaleStatus] = None
    note: str = ""
    failed: bool = False
    busy: bool = False

    def html(self) -> str:
        """The row's markup."""
        status = self.status
        if status is None:
            # A detection that failed leaves no status, only its note — and Check again.
            state = "checking"
            body = (
                _buttons("")
                if self.note
                else _line(
                    t("Checking Tailscale…", "Đang kiểm tra Tailscale…"), "sync-note"
                )
            )
        elif status.state == CONNECTED and not status.through_tailscale:
            state = "reachable"
            body = self._not_installed(
                status,
                lead=t(
                    "This computer may already be reachable from other networks, but "
                    "Tailscale was not found on it. If the other computer cannot connect, "
                    "install Tailscale.",
                    "Máy tính này có thể đã kết nối được từ mạng khác, nhưng không tìm thấy "
                    "Tailscale trên máy. Nếu máy tính kia không kết nối được, hãy cài "
                    "Tailscale.",
                ),
            )
        elif status.state == CONNECTED:
            state = CONNECTED
            body = _line(
                t(
                    "Connected through Tailscale — your ID works from any network.",
                    "Đã kết nối qua Tailscale — ID của bạn dùng được từ mạng bất kỳ.",
                ),
                "sync-ok",
            )
        elif status.state == NOT_CONNECTED:
            state = NOT_CONNECTED
            body = self._not_connected(status)
        else:
            state = NOT_INSTALLED
            body = self._not_installed(status)
        note = ""
        if self.note:
            kind = "sync-warn" if self.failed else "sync-ok"
            note = f'<p class="{kind}" id="sync-mesh-note">{html.escape(tr(self.note))}</p>'
        return (
            f'<div class="sync-mesh" id="sync-mesh" data-state="{state}">'
            f"{body}{note}</div>"
        )

    def _not_installed(self, status: TailscaleStatus, lead: str = "") -> str:
        """The install step, after ``lead`` (by default: why one would install it)."""
        if status.platform == LINUX:
            button = _button(
                "install", t("Open install page", "Mở trang cài đặt"), disabled=False
            )
            how = t(
                "On Linux, Tailscale is installed from a terminal, so there is no file to "
                "download here: the button opens the official steps in your browser. Then "
                "sign in with the same account on both computers.",
                "Trên Linux, Tailscale được cài từ terminal nên ở đây không có tệp nào để "
                "tải: nút này mở các bước chính thức trong trình duyệt. Sau đó đăng nhập "
                "cùng một tài khoản trên cả hai máy tính.",
            )
        else:
            label = (
                t("Downloading…", "Đang tải…")
                if self.busy
                else t("Install Tailscale", "Cài Tailscale")
            )
            button = _button("install", label, disabled=self.busy)
            how = t(
                "Install it on both computers. It cannot install silently: {approval} Then "
                "sign in with the same account on both.",
                "Cài trên cả hai máy tính. Việc cài không thể diễn ra ngầm: {approval} Sau "
                "đó đăng nhập cùng một tài khoản trên cả hai máy.",
                approval=_approval(status.platform),
            )
        lead = lead or t(
            "To copy between computers on different networks, install Tailscale.",
            "Để chép giữa hai máy tính ở hai mạng khác nhau, hãy cài Tailscale.",
        )
        return (
            _line(lead, "sync-note")
            + _buttons(button)
            + _hint(how)
            + _hint(_not_needed())
        )

    def _not_connected(self, status: TailscaleStatus) -> str:
        opener = (
            _button("open", t("Open Tailscale", "Mở Tailscale"), disabled=False)
            if status.app
            else ""
        )
        return (
            _line(
                t(
                    "Tailscale is installed, but this computer is not connected through it.",
                    "Đã cài Tailscale, nhưng máy tính này chưa kết nối qua nó.",
                ),
                "sync-note",
            )
            + _buttons(opener)
            + _hint(_sign_in(status.platform))
            + _hint(_not_needed())
        )


def _approval(platform: str) -> str:
    """What the OS will ask before the installer may install, per platform."""
    if platform == MACOS:
        return t(
            "macOS asks you to approve the installer, then to allow Tailscale's system "
            "extension and VPN configuration.",
            "macOS sẽ hỏi bạn duyệt bộ cài, rồi cho phép system extension và cấu hình VPN "
            "của Tailscale.",
        )
    return t(
        "Windows asks whether the installer may make changes — choose Yes.",
        "Windows sẽ hỏi bộ cài có được thay đổi máy không — hãy chọn Yes.",
    )


def _sign_in(platform: str) -> str:
    """Where signing in happens on this platform, and the one rule: the same account."""
    if platform == MACOS:
        where = t(
            "Sign in from the Tailscale icon in the menu bar",
            "Đăng nhập từ biểu tượng Tailscale trên thanh menu",
        )
    elif platform == LINUX:
        where = t(
            "Sign in from a terminal with sudo tailscale up, then open the link it prints",
            "Đăng nhập từ terminal bằng sudo tailscale up, rồi mở đường link nó in ra",
        )
    else:
        where = t(
            "Sign in from the Tailscale icon next to the clock",
            "Đăng nhập từ biểu tượng Tailscale cạnh đồng hồ",
        )
    return t(
        "{where} — with the same account on both computers — then press Check again.",
        "{where} — dùng cùng một tài khoản trên cả hai máy tính — rồi bấm Kiểm tra lại.",
        where=where,
    )


def _not_needed() -> str:
    return t(
        "Not needed on the same network: two computers on the same Wi-Fi or router copy "
        "without it.",
        "Không cần khi cùng một mạng: hai máy tính dùng chung Wi-Fi hoặc router chép được "
        "mà không cần nó.",
    )


def _line(text: str, kind: str) -> str:
    return f'<p class="{kind}">{html.escape(text)}</p>'


def _hint(text: str) -> str:
    return f'<p class="sync-hint">{html.escape(text)}</p>'


def _button(op: str, label: str, *, disabled: bool) -> str:
    """A row button; the page script sends ``mesh-<op>`` when it is pressed."""
    off = " disabled" if disabled else ""
    return (
        f'<button class="sync-btn" data-mesh="{op}"{off}>{html.escape(label)}</button>'
    )


def _buttons(primary: str) -> str:
    """The row's buttons: its one action, and *Check again* for when the user comes back."""
    again = (
        '<button class="sync-btn sync-btn-quiet" data-mesh="check">'
        f'{html.escape(t("Check again", "Kiểm tra lại"))}</button>'
    )
    return f'<div class="sync-row">{primary}{again}</div>'
