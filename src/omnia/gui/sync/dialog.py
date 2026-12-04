"""The Sync dialog: thin Qt glue over the sync seam.

Everything that decides anything lives in :mod:`omnia.core.sync` and is pure; this owns the
window and the four ``pycmd`` ops the page sends. The socket's lifetime belongs to
:mod:`omnia.gui.sync.sharing.session`, which outlives this window on purpose.

Two things are deliberate about the shape:

* **The page never learns how the machines reach each other.** It sends ops and renders a state;
  addresses, ports and keys are folded into the ID by :mod:`omnia.core.sync.identity.pairing`.
* **Nothing here blocks the Qt thread on the network.** Checking another machine dials a host
  that may be asleep, which costs the full timeout, so it goes through
  :func:`~omnia.core.anki_compat.run_in_background` and the answer is rendered when it lands.
"""

from __future__ import annotations

from typing import Any

from omnia.core import anki_compat
from omnia.core.i18n import Text, message_of, t
from omnia.core.logging import get_logger
from omnia.core.sync import (
    MachineSettings,
    PairingAddress,
    PairingError,
    SyncClient,
    SyncError,
    access_code,
    machine_id,
    parse_machine_id,
    parse_passcode,
)
from omnia.gui.sync.html import PanelState, build_sync_html
from omnia.gui.sync.offer.html import machine_name
from omnia.gui.sync.sharing import session
from omnia.gui.sync.sharing.collect import inventory_reader
from omnia.gui.web_dialog import WebDialog

logger = get_logger("sync")

#: Where the other machine's ID and code are remembered. They name a COMPUTER rather than a
#: collection, so they belong beside this machine's own settings in ``machine.toml`` — the other
#: machine in this pair is not the same one once the collection syncs to a third.
#:
#: The code is remembered as well as the ID because they are a pair: keeping half of it means
#: retyping nine digits on every check, which is the part of this people give up on.
PEER_KEY = "peer_id"
PEER_CODE_KEY = "peer_code"

#: One wording for one condition, used by both ops that can hit it.
_PORT_TAKEN = Text(
    "Sharing could not start — port {port} is already in use. Close the other copy of Anki, "
    "or use a different port.",
    "Không bật chia sẻ được — cổng {port} đang bị dùng. Hãy đóng bản Anki còn lại, hoặc dùng "
    "một cổng khác.",
)


class SyncDialog(WebDialog):
    """Shows this machine's ID, and asks the other machine what it has."""

    def __init__(self, repo: Any, parent: Any = None) -> None:
        self._repo = repo
        self._settings = MachineSettings(repo)
        self._inventory = inventory_reader(repo)
        # Held so the picker is not garbage-collected the moment this method returns — it is
        # shown, not exec'd, so nothing else on the Python side refers to it.
        self._offer: Any = None
        self._client: Any = None
        self._state = self._initial_state()
        super().__init__(
            parent,
            title=_window_title(),
            html=self._render(),
            handlers={
                "sharing": self._on_sharing,
                "connect": self._on_connect,
                "copy": self._on_copy,
                "regenerate": self._on_regenerate,
            },
            width=620,
            height=560,
        )

    # --- state ------------------------------------------------------------------------
    def _initial_state(self) -> PanelState:
        """What the panel shows on opening: the switch as it really is, not as it was saved.

        ``sharing and session.running()`` rather than the stored flag alone, because they can
        disagree — sharing was left on and the port is now taken by something else. A switch
        drawn from the preference would then be a lie about a socket that is not there.
        """
        identity = self._settings.identity()
        live = identity.sharing and session.running()
        return PanelState(
            sharing=live,
            machine_id=machine_id(identity) if live else "",
            access_code=access_code(identity) if live else "",
            peer_id=self._remembered(PEER_KEY),
            peer_code=self._remembered(PEER_CODE_KEY),
        )

    def _remembered(self, key: str) -> str:
        try:
            return str(self._repo.raw_section("sync").get(key, "") or "")
        except Exception:
            return ""

    def _render(self) -> str:
        from aqt.theme import theme_manager

        return build_sync_html(self._state, dark=theme_manager.night_mode)

    def _show(self, state: PanelState) -> None:
        """Adopt ``state`` and rebuild the page in place.

        A whole re-render rather than a patch per op: partial updates would mean every op
        knowing how its answer changes every other part of the page, which is how a panel ends
        up showing a stale ID beside a fresh status.
        """
        self._state = state
        self.set_html(self._render())

    def relanguage(self) -> None:
        """Redraw the window in Omnia's current language (the settings page's EN | VI switch).

        The panel's sentences are kept as pairs where they are pairs, so the redraw rewords
        them too.
        """
        # Modal today, so a switch cannot reach it while open; kept for when it becomes non-modal.
        self.setWindowTitle(_window_title())
        self.set_html(self._render())

    # --- ops --------------------------------------------------------------------------
    def _on_sharing(self, data: dict[str, Any]) -> dict[str, Any]:
        """Open or close this machine's socket, and remember which the user chose."""
        wanted = bool(data.get("on"))
        self._settings.set_sharing(wanted)
        if not wanted:
            session.stop()
            self._show(self._off())
            return {"ok": True}

        identity = self._settings.identity()
        started = session.start(identity, self._inventory, self._repo)
        if started:
            self._show(
                self._keeping_peer(
                    sharing=True,
                    machine_id=machine_id(identity),
                    access_code=access_code(identity),
                )
            )
        else:
            # The preference is put back too: leaving it on would restore a socket at the next
            # profile open that could not be opened now, and the panel would keep disagreeing
            # with itself.
            self._settings.set_sharing(False)
            self._show(self._off(local_status=_PORT_TAKEN.format(port=identity.port)))
        return {"ok": started}

    def _on_regenerate(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Mint a new access code, which stops the old one opening this machine."""
        identity = self._settings.regenerate()
        session.stop()
        restarted = (
            session.start(identity, self._inventory, self._repo)
            if identity.sharing
            else False
        )
        if identity.sharing and not restarted:
            # The same case `_on_sharing` handles, and it has to be handled the same way here:
            # the socket is closed, so leaving the preference on would have the next profile open
            # silently retry a port that is taken, while the panel says off. Windows is where
            # this actually bites — `allow_reuse_address` is off there, so a rebind straight
            # after a close can fail.
            self._settings.set_sharing(False)
            self._show(self._off(local_status=_PORT_TAKEN.format(port=identity.port)))
            return {"ok": False}
        self._show(
            self._keeping_peer(
                sharing=restarted,
                machine_id=machine_id(identity) if restarted else "",
                access_code=access_code(identity) if restarted else "",
                local_status=Text(
                    "This computer has a new access code. The old one no longer opens it — "
                    "the ID has not changed.",
                    "Máy tính này đã có mã truy cập mới. Mã cũ không mở được nó nữa — ID "
                    "vẫn giữ nguyên.",
                ),
            )
        )
        return {"ok": True}

    def _on_copy(self, data: dict[str, Any]) -> dict[str, Any]:
        """Put the ID on the clipboard — Python owns it, so the button behaves everywhere."""
        from aqt.qt import QApplication

        QApplication.clipboard().setText(str(data.get("text", "")))
        return {"ok": True}

    def _on_connect(self, data: dict[str, Any]) -> None:
        """Ask the other machine what it has, OFF the Qt thread.

        A machine that is asleep costs the full timeout to find out about, and a frozen Anki is
        a worse answer than a slow one. Returns nothing: the page has already disabled its
        button, and the answer arrives as a re-render rather than as this call's return value.
        """
        typed = str(data.get("id", ""))
        typed_code = str(data.get("code", ""))
        try:
            host, port = parse_machine_id(typed)
            address = PairingAddress(host, port, parse_passcode(typed_code))
        except PairingError as exc:
            # Reported without dialling anything: a mistyped number is answered in the moment
            # the user is still looking at the box they typed it into, rather than after the
            # full connection timeout with "could not connect".
            self._show(self._with_status(typed, typed_code, message_of(exc)))
            return

        self._repo.update_section("sync", {PEER_KEY: typed, PEER_CODE_KEY: typed_code})
        # Kept on the dialog: the picker that opens when this succeeds does the copying, and it
        # needs the same connection rather than rebuilding one from numbers it does not hold.
        self._client = client = SyncClient(address)

        def ask() -> Any:
            """Prove the code, then fetch the menu.

            ``hello`` first because it is a few bytes: a wrong access code, a machine that is not
            sharing and a version mismatch are all answered before a quarter of a megabyte of
            deck names crosses a link that may be a laptop on the other side of a VPN. It is also
            what makes the button's name true — it checks, and only then fetches.
            """
            client.hello()
            return client.inventory()

        anki_compat.run_in_background(
            ask,
            on_success=lambda inventory: self._show_offer(typed, typed_code, inventory),
            on_failure=lambda exc: self._show_failure(typed, typed_code, exc),
            label=t(
                "Omnia: asking the other computer…", "Omnia: đang hỏi máy tính kia…"
            ),
        )

    # --- callbacks ---------------------------------------------------------------------
    def _show_offer(self, peer_id: str, peer_code: str, inventory: Any) -> None:
        """Say it connected, then open what the other machine has in its own window."""
        self._show(
            PanelState(
                sharing=self._state.sharing,
                machine_id=self._state.machine_id,
                access_code=self._state.access_code,
                local_status=self._state.local_status,
                peer_id=peer_id,
                peer_code=peer_code,
                status=Text(
                    "Connected to {machine}.", "Đã kết nối với {machine}."
                ).format(machine=machine_name(inventory)),
                connected=True,
            )
        )
        # Deferred, like every other webview this add-on opens from inside a callback: a nested
        # AnkiWebView built synchronously here loads with full content and never composites,
        # which reads as a blank window. A 0ms timer lets this return first.
        from aqt.qt import QTimer

        QTimer.singleShot(0, lambda: self._open_offer(inventory, self._client))

    def _open_offer(self, inventory: Any, client: Any) -> None:
        from omnia.gui.sync.offer.dialog import open_offer_dialog

        # The client goes with it: the picker is where the copying is started from, and a picker
        # that could only list would have to build a second one from numbers it does not hold.
        self._offer = open_offer_dialog(inventory, client, self._repo, self)

    def _show_failure(self, peer_id: str, peer_code: str, exc: BaseException) -> None:
        # A SyncError already carries the sentence that names its own fix; anything else is a bug
        # HERE, and the user still gets words rather than a dialog full of traceback.
        if isinstance(exc, SyncError):
            message = message_of(exc)
        else:
            logger.error("sync: asking the other machine failed", exc_info=exc)
            message = t(
                "Something went wrong on this computer — see the Omnia log.",
                "Đã có lỗi trên máy tính này — xem log của Omnia.",
            )
        self._show(self._with_status(peer_id, peer_code, message))

    def _with_status(self, peer_id: str, peer_code: str, status: str) -> PanelState:
        """This machine's half unchanged, the other machine's half replaced by ``status``."""
        return PanelState(
            sharing=self._state.sharing,
            machine_id=self._state.machine_id,
            access_code=self._state.access_code,
            local_status=self._state.local_status,
            peer_id=peer_id,
            peer_code=peer_code,
            status=status,
        )

    def _off(self, *, local_status: str = "") -> PanelState:
        """Sharing off, with everything about the OTHER machine left exactly as it was.

        ``status`` and ``connected`` describe one thing and have to move together: the first is
        the sentence, the second is whether it is good news, and carrying one without the other
        repaints "Connected to the-mac." as an orange warning. Switching THIS machine's sharing
        off says nothing about whether the other machine answered.
        """
        return self._keeping_peer(sharing=False, local_status=local_status)

    def _keeping_peer(
        self,
        *,
        sharing: bool,
        local_status: str = "",
        machine_id: str = "",
        access_code: str = "",
    ) -> PanelState:
        """A state that changes THIS machine's half and leaves the other machine's alone.

        One constructor for every op that touches only this card, so "leave the other half alone"
        is written once instead of copied into each — copying it is how one of them ended up
        keeping the peer's sentence and dropping the flag that says how to colour it.
        """
        return PanelState(
            sharing=sharing,
            machine_id=machine_id,
            access_code=access_code,
            local_status=local_status,
            peer_id=self._state.peer_id,
            peer_code=self._state.peer_code,
            status=self._state.status,
            connected=self._state.connected,
        )


def _window_title() -> str:
    return t("Omnia — Sync", "Omnia — Đồng bộ")


def open_sync_dialog(repo: Any, parent: Any = None) -> None:
    """Open the panel. The one entry point the settings page's action tile reaches."""
    SyncDialog(repo, parent).exec()
