"""The Sync page: thin glue over the sync seam, drawn in the Sync pane of the settings window.

Everything that decides anything lives in :mod:`omnia.core.sync` and is pure; this owns the
page and the four ``pycmd`` ops it sends. The socket's lifetime belongs to
:mod:`omnia.gui.shell.sync.sharing.session`, which outlives this page on purpose. Once the other
computer answers, the pane shows what it has (:class:`~omnia.gui.shell.sync.offer.page.OfferPage`) in
place of this page, with the way back.

Two things are deliberate about the shape:

* **The page never learns how the machines reach each other.** It sends ops and renders a state;
  addresses, ports and keys are folded into the ID by :mod:`omnia.core.sync.identity.pairing`.
* **Nothing here blocks the Qt thread on the network.** Checking another machine dials a host
  that may be asleep, which costs the full timeout, so it goes through
  :func:`~omnia.core.system.anki_compat.run_in_background` and the answer is rendered when it lands.

The Tailscale row in this computer's half is :mod:`omnia.gui.shell.sync.tailscale`'s: it detects off
the Qt thread each time the pane opens, and the one thing it changes HERE is the ID — an ID
built before Tailscale connected names an address the other network cannot reach, so a detection
that finds a different best address rebuilds it.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import replace
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, message_of, t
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
from omnia.core.sync.tailscale import TailscaleStatus
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.shell.sync.document import PanelState, build_sync_html
from omnia.gui.shell.sync.offer.document import machine_name
from omnia.gui.shell.sync.offer.page import OfferPage
from omnia.gui.shell.sync.sharing import session
from omnia.gui.shell.sync.sharing.collect import inventory_reader
from omnia.gui.shell.sync.tailscale import TailscaleHelper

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
    "Sharing could not start — port {port} is in use. Close the other copy of Anki, or pick "
    "another port under Port {port} below.",
    "Không bật chia sẻ được — cổng {port} đang bị dùng. Hãy đóng bản Anki còn lại, hoặc chọn "
    "cổng khác ở mục Cổng {port} bên dưới.",
)
#: A port typed that no socket can use.
_BAD_PORT = Text(
    "Pick a port from 1024 to 65535.", "Hãy chọn một cổng từ 1024 đến 65535."
)
#: Lowest port a user program may bind everywhere (below it needs administrator rights).
_FIRST_USER_PORT = 1024


def _new_id(fresh: str, status: TailscaleStatus) -> Text:
    """Why the ID on screen just changed, and that the old one should not be handed out."""
    if status.through_tailscale and status.id_on_mesh(fresh):
        return Text(
            "Connected through Tailscale: this computer has a new ID that works from any "
            "network. Give the other computer this one.",
            "Đã kết nối qua Tailscale: máy tính này có ID mới, dùng được từ mạng bất kỳ. "
            "Hãy đưa ID này cho máy tính kia.",
        )
    return Text(
        "This computer's network changed, so its ID did too. Give the other computer the "
        "new one.",
        "Mạng của máy tính này đã đổi nên ID cũng đổi. Hãy đưa ID mới cho máy tính kia.",
    )


class SyncPage(EmbeddedPage):
    """Shows this machine's ID, and asks the other machine what it has.

    Args:
        repo: The config repository (this machine's settings, the remembered peer).
        host: Where the page is drawn: it is redrawn whole as its state changes.
    """

    def __init__(self, repo: Any, host: FrameHost) -> None:
        self._repo = repo
        self._host = host
        self._settings = MachineSettings(repo)
        self._inventory = inventory_reader(repo)
        # What the other computer has, on screen in place of this page once it answered.
        self._offer: Optional[OfferPage] = None
        self._client: Any = None
        self._state = self._initial_state()
        # Whether the Tailscale row has had its first answer drawn (see `_tailscale_changed`).
        self._row_settled = False
        self._tailscale = TailscaleHelper(
            self._tailscale_changed, parent=host.parent_widget
        )
        self._tailscale.check()

    def html(self) -> str:
        """What the pane shows: the picker once the other computer answered, else this page."""
        return self._offer.html() if self._offer is not None else self._render()

    def ops(self) -> Mapping[str, PageOp]:
        """This page's ops, and the picker's while it is on screen (with its way back)."""
        ops: dict[str, PageOp] = {
            "sharing": self._on_sharing,
            "port": self._on_port,
            "connect": self._on_connect,
            "copy": self._on_copy,
            "regenerate": self._on_regenerate,
            **self._tailscale.ops(),
        }
        if self._offer is not None:
            ops.update(self._offer.ops())
            ops["back"] = self._on_back
        return ops

    def shown(self) -> None:
        """The pane opened again: Tailscale may have been installed or signed in meanwhile."""
        self._tailscale.check()

    def close(self) -> None:
        """The pane is gone: the picker stops watching a pull (the pull itself carries on)."""
        self._tailscale.close()
        if self._offer is not None:
            self._offer.close()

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
            port=identity.port,
        )

    def _remembered(self, key: str) -> str:
        try:
            return str(self._repo.raw_section("sync").get(key, "") or "")
        except Exception:
            return ""

    def _render(self) -> str:
        from aqt.theme import theme_manager

        return build_sync_html(
            self._state,
            dark=theme_manager.night_mode,
            tailscale_row=self._tailscale.row.html(),
        )

    def _show(self, state: PanelState) -> None:
        """Adopt ``state`` and rebuild the page in place, unless the picker is on screen.

        A whole re-render rather than a patch per op: partial updates would mean every op
        knowing how its answer changes every other part of the page, which is how a panel ends
        up showing a stale ID beside a fresh status. The panel's sentences are kept as pairs
        where they are pairs, so a page drawn after a language switch rewords them too.
        """
        self._state = state
        if self._offer is None:
            self._host.set_html(self._render())

    def _on_back(self, _data: dict[str, Any]) -> dict[str, Any]:
        """From the picker back to this page, which says whom it is connected to."""
        if self._offer is not None:
            self._offer.close()
            self._offer = None
        self._host.set_html(self._render())
        return {}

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

    def _on_port(self, data: dict[str, Any]) -> dict[str, Any]:
        """Offer on another port (this computer's own setting), reopening a live socket on it.

        The ID carries the port, so a new port is a new ID: said, so the other computer is
        given the one on screen. A port that is taken too is said the same way as at the
        switch, and sharing goes off, with the port kept to change again.
        """
        try:
            port = int(str(data.get("port", "")).strip())
        except ValueError:
            port = 0
        if not _FIRST_USER_PORT <= port <= 65535:
            self._show(self._keeping_peer(**self._this_half(), local_status=_BAD_PORT))
            return {"ok": False}
        self._settings.set_port(port)
        identity = self._settings.identity()
        if not identity.sharing:
            self._show(self._off())
            return {"ok": True}
        started = session.start(identity, self._inventory, self._repo)
        if not started:
            self._settings.set_sharing(False)
            self._show(self._off(local_status=_PORT_TAKEN.format(port=port)))
            return {"ok": False}
        self._show(
            self._keeping_peer(
                sharing=True,
                machine_id=machine_id(identity),
                access_code=access_code(identity),
                local_status=Text(
                    "Sharing now uses port {port}, so this computer's ID changed. Give the "
                    "other computer the new one.",
                    "Giờ chia sẻ dùng cổng {port}, nên ID của máy tính này đã đổi. Hãy đưa ID "
                    "mới cho máy tính kia.",
                ).format(port=port),
            )
        )
        return {"ok": True}

    def _this_half(self) -> dict[str, Any]:
        """This computer's half as it is on screen now (sharing, its ID and code)."""
        state = self._state
        return {
            "sharing": state.sharing,
            "machine_id": state.machine_id,
            "access_code": state.access_code,
        }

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
    def _tailscale_changed(self, detected: Optional[TailscaleStatus]) -> None:
        """Show the Tailscale row's news; after a detection, rebuild a stale ID.

        Built from the addresses the detection already found, so the Qt thread probes nothing.
        Only a NON-empty ID replaces the one on screen: a probe that found no route at all is a
        moment without a network, and the switch's own path already says what to do about that.

        Only two things redraw the whole page: the ID moving (the card's numbers change), and
        the row's FIRST answer, which lands while the frame may still be loading — a push into a
        document that does not exist yet would leave "Checking…" on screen for good, and nobody
        has typed anything in those few milliseconds. Everything else is pushed into the row in
        place (:meth:`_push_row`): a redraw reloads the document, and the pane detects again
        every time it is reopened, so redrawing then would throw away an ID and a code typed into
        the other computer's boxes but not checked yet. The push happens even when the row did
        not change, because it is also what gives a pressed *Check again* its button back.
        """
        state = self._state
        if detected is not None and state.sharing:
            fresh = machine_id(
                self._settings.identity(), addresses=list(detected.addresses)
            )
            if fresh and fresh != state.machine_id:
                state = replace(
                    state, machine_id=fresh, local_status=_new_id(fresh, detected)
                )
        if state is not self._state or not self._row_settled:
            self._row_settled = True
            self._show(state)
            return
        self._push_row()

    def _push_row(self) -> None:
        """Replace the Tailscale row in the page as it is, leaving every box on it alone."""
        if self._offer is not None:
            return  # the picker is on screen; going back draws the row as it is by then
        self._host.eval_js(
            "window.omniaSyncMesh && window.omniaSyncMesh("
            + json.dumps(self._tailscale.row.html())
            + ");"
        )

    def _show_offer(self, peer_id: str, peer_code: str, inventory: Any) -> None:
        """Remember it connected, and show what the other machine has in this page's place.

        The way back (``back``) finds this page saying whom it is connected to.
        """
        self._state = PanelState(
            sharing=self._state.sharing,
            machine_id=self._state.machine_id,
            access_code=self._state.access_code,
            local_status=self._state.local_status,
            peer_id=peer_id,
            peer_code=peer_code,
            status=Text("Connected to {machine}.", "Đã kết nối với {machine}.").format(
                machine=machine_name(inventory)
            ),
            connected=True,
            port=self._state.port,
        )
        if self._offer is not None:
            self._offer.close()
        # The client goes with it: the picker is where the copying is started from, and a picker
        # that could only list would have to build a second one from numbers it does not hold.
        self._offer = OfferPage(inventory, self._client, self._repo, self._host)
        self._host.set_html(self._offer.html())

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
            port=self._state.port,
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
            port=self._settings.identity().port,
        )
