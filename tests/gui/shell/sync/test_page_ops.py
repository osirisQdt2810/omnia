"""Tests for the Sync page's ops, driven on a real :class:`SyncPage` without Qt.

Constructed with ``__new__`` and handed exactly what the ops touch. That is deliberate rather
than lazy: these methods contain the decisions — which preference to write back when a socket
refuses to open, which card a sentence lands in — and testing a copy of them would test the copy.
Everything Qt (``_show``, ``_render``) is replaced, because none of it decides anything.
"""

from __future__ import annotations

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.sync import MachineSettings  # noqa: E402
from omnia.gui.shell.sync.document import PanelState  # noqa: E402
from omnia.gui.shell.sync.page import SyncPage  # noqa: E402
from omnia.gui.shell.sync.sharing import session  # noqa: E402
from omnia.gui.shell.sync.tailscale import TailscaleHelper  # noqa: E402


class _Repo:
    def __init__(self, **sections: dict) -> None:
        self.sections: dict[str, dict] = dict(sections)

    def raw_section(self, name: str) -> dict:
        return dict(self.sections.get(name, {}))

    def update_section(self, name: str, values: dict) -> None:
        self.sections.setdefault(name, {}).update(values)


@pytest.fixture
def dialog(monkeypatch):
    """A SyncPage with its drawing replaced, sharing already on."""
    repo = _Repo(sync={"key": "123456789", "sharing": True, "port": 8767})
    panel = SyncPage.__new__(SyncPage)
    panel._repo = repo
    panel._settings = MachineSettings(repo)
    panel._inventory = lambda: None
    panel._offer = None
    panel._row_settled = False
    panel._tailscale = TailscaleHelper(panel._tailscale_changed)
    # Seeded with a SUCCESSFUL peer result. Every op below touches only this machine's half, and
    # an assertion against an empty `status` is vacuous — it passes whether the op preserves the
    # peer's sentence or wipes it, which is exactly how a regression here went unnoticed.
    panel._state = PanelState(
        sharing=True,
        machine_id="1",
        access_code="2",
        status="Connected to the-mac.",
        connected=True,
    )
    shown: list[PanelState] = []
    monkeypatch.setattr(SyncPage, "_show", lambda self, state: shown.append(state))
    panel.shown = shown
    yield panel
    session.stop()


class TestRegeneratingTheAccessCode:
    def test_it_replaces_the_code_and_says_the_id_has_not_changed(
        self, dialog, monkeypatch
    ):
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: True
        )
        before = dialog._settings.identity().key

        dialog._on_regenerate({})

        assert dialog._settings.identity().key != before
        state = dialog.shown[-1]
        assert "new access code" in state.local_status
        assert "the ID has not changed" in state.local_status

    def test_a_restart_that_fails_turns_the_preference_off_too(
        self, dialog, monkeypatch
    ):
        # Windows is where this bites: `allow_reuse_address` is off there, so rebinding straight
        # after a close can fail. Leaving `sharing = true` behind would have the next profile
        # open silently retry a port that is taken, while the panel says off — the preference
        # and the screen disagreeing with nothing on screen to explain it.
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: False
        )

        dialog._on_regenerate({})

        assert dialog._settings.identity().sharing is False
        assert dialog._repo.sections["sync"]["sharing"] is False

    def test_a_restart_that_fails_says_which_port_and_what_to_do(
        self, dialog, monkeypatch
    ):
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: False
        )

        dialog._on_regenerate({})

        state = dialog.shown[-1]
        assert "8767" in state.local_status
        assert "is in use" in state.local_status
        # And NOT in the other machine's slot, which is where it used to land.
        assert state.status == "Connected to the-mac."

    def test_a_failed_restart_shows_no_id_to_hand_out(self, dialog, monkeypatch):
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: False
        )

        dialog._on_regenerate({})

        assert dialog.shown[-1].machine_id == ""
        assert dialog.shown[-1].access_code == ""


class TestTheSharingSwitch:
    def test_turning_it_off_leaves_the_other_machine_alone(self, dialog):
        dialog._state = PanelState(
            sharing=True, peer_id="168 604 419 56", peer_code="123 456 789"
        )

        dialog._on_sharing({"on": False})

        state = dialog.shown[-1]
        assert state.sharing is False
        assert state.peer_id == "168 604 419 56"
        assert state.peer_code == "123 456 789"

    def test_a_port_that_is_taken_reports_under_this_computer(
        self, dialog, monkeypatch
    ):
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: False
        )

        answer = dialog._on_sharing({"on": True})

        assert answer == {"ok": False}
        assert dialog._settings.identity().sharing is False
        assert "is in use" in dialog.shown[-1].local_status
        # Says where to pick another: this computer's Port, on the same card.
        assert "Port 8767" in dialog.shown[-1].local_status
        assert dialog.shown[-1].status == "Connected to the-mac."


class TestThePort:
    """It lived only in ``machine.toml``: a taken port left no way out but editing a file."""

    def test_a_new_port_is_kept_and_a_live_socket_reopens_on_it(
        self, dialog, monkeypatch
    ):
        opened: list[int] = []
        monkeypatch.setattr(
            session,
            "start",
            lambda identity, inventory, repo=None: opened.append(identity.port) or True,
        )

        answer = dialog._on_port({"port": "9123"})

        assert answer == {"ok": True}
        assert dialog._repo.sections["sync"]["port"] == 9123
        assert opened == [9123]
        state = dialog.shown[-1]
        assert state.sharing is True and state.port == 9123
        assert "ID changed" in state.local_status
        assert state.status == "Connected to the-mac."

    def test_while_sharing_is_off_it_is_only_kept(self, dialog, monkeypatch):
        dialog._settings.set_sharing(False)
        monkeypatch.setattr(
            session,
            "start",
            lambda *_a, **_k: pytest.fail("nothing to reopen while off"),
        )

        assert dialog._on_port({"port": 9200}) == {"ok": True}
        assert dialog.shown[-1].port == 9200

    def test_a_port_taken_too_turns_sharing_off_and_says_so(self, dialog, monkeypatch):
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: False
        )

        assert dialog._on_port({"port": "9300"}) == {"ok": False}
        assert dialog._settings.identity().sharing is False
        assert "port 9300 is in use" in dialog.shown[-1].local_status

    @pytest.mark.parametrize("typed", ["", "abc", "80", "70000"])
    def test_a_port_no_program_may_use_is_refused_and_nothing_is_kept(
        self, dialog, typed
    ):
        assert dialog._on_port({"port": typed}) == {"ok": False}
        assert dialog._repo.sections["sync"]["port"] == 8767
        assert "1024 to 65535" in dialog.shown[-1].local_status


class TestTheOtherMachinesHalfIsLeftAlone:
    """``status`` and ``connected`` describe ONE thing and have to move together.

    The first is the sentence, the second is whether it is good news and therefore green. Every
    op below touches only this machine, and carrying the sentence without the flag repaints
    "Connected to the-mac." as an orange warning — the bug class this whole area exists to
    remove, reintroduced two lines under the fix for it.
    """

    @staticmethod
    def _assert_peer_intact(state) -> None:
        assert state.status == "Connected to the-mac."
        assert state.connected is True

    def test_turning_sharing_off_keeps_the_peer_result(self, dialog):
        dialog._on_sharing({"on": False})

        self._assert_peer_intact(dialog.shown[-1])

    def test_a_port_conflict_keeps_the_peer_result(self, dialog, monkeypatch):
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: False
        )

        dialog._on_sharing({"on": True})

        self._assert_peer_intact(dialog.shown[-1])

    def test_turning_sharing_on_keeps_the_peer_result(self, dialog, monkeypatch):
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: True
        )

        dialog._on_sharing({"on": True})

        self._assert_peer_intact(dialog.shown[-1])

    def test_a_new_access_code_keeps_the_peer_result(self, dialog, monkeypatch):
        # The sibling op dropped it entirely, which is the same inconsistency wearing the other
        # face: one of the two ops kept the peer's sentence and the other silently binned it.
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: True
        )

        dialog._on_regenerate({})

        self._assert_peer_intact(dialog.shown[-1])

    def test_a_new_code_whose_restart_fails_keeps_it_too(self, dialog, monkeypatch):
        monkeypatch.setattr(
            session, "start", lambda identity, inventory, repo=None: False
        )

        dialog._on_regenerate({})

        self._assert_peer_intact(dialog.shown[-1])


class TestCheckingTheOtherMachine:
    def test_a_mistyped_id_is_answered_without_dialling_anything(
        self, dialog, monkeypatch
    ):
        # The check runs off the Qt thread and costs the full timeout against a sleeping machine.
        # A number that cannot be an ID must never get that far.
        called: list[str] = []
        monkeypatch.setattr(
            "omnia.core.system.anki_compat.run_in_background",
            lambda *a, **k: called.append("dialled"),
        )

        dialog._on_connect({"id": "168 604 419 57", "code": "123 456 789"})

        assert called == []
        assert "mistyped" in dialog.shown[-1].status

    def test_a_bad_access_code_is_answered_the_same_way(self, dialog, monkeypatch):
        called: list[str] = []
        monkeypatch.setattr(
            "omnia.core.system.anki_compat.run_in_background",
            lambda *a, **k: called.append("dialled"),
        )

        dialog._on_connect({"id": "168 604 419 56", "code": "12"})

        assert called == []
        assert "9 digits" in dialog.shown[-1].status

    def test_both_numbers_are_remembered_for_next_time(self, dialog, monkeypatch):
        monkeypatch.setattr(
            "omnia.core.system.anki_compat.run_in_background", lambda *a, **k: None
        )

        dialog._on_connect({"id": "168 604 419 56", "code": "123 456 789"})

        stored = dialog._repo.sections["sync"]
        assert stored["peer_id"] == "168 604 419 56"
        assert stored["peer_code"] == "123 456 789"


class _Host:
    """Where the page is drawn: what it redraws and pushes, kept for the test to read."""

    def __init__(self) -> None:
        self.drawn: list[str] = []
        self.pushed: list[str] = []

    def set_html(self, html: str) -> None:
        self.drawn.append(html)

    def eval_js(self, js: str) -> None:
        self.pushed.append(js)

    def parent_widget(self):
        return "the window"


class _Inventory:
    machine = "the-mac"
    decks = ()
    note_types = ()

    class config:  # noqa: N801 - the shape OfferPage reads
        features = ()


@pytest.fixture
def pane(monkeypatch):
    """A SyncPage drawn into a stand-in host, sharing on, not yet connected."""
    from omnia.gui.shell.sync.offer.page import OfferPage

    repo = _Repo(sync={"key": "123456789", "sharing": True, "port": 8767})
    page = SyncPage.__new__(SyncPage)
    page._repo = repo
    page._host = _Host()
    page._settings = MachineSettings(repo)
    page._inventory = lambda: None
    page._offer = None
    page._client = "the client"
    page._row_settled = False
    page._tailscale = TailscaleHelper(page._tailscale_changed)
    page._state = PanelState(sharing=True, machine_id="1", access_code="2")
    monkeypatch.setattr(SyncPage, "_render", lambda self: "<p>pairing</p>")
    monkeypatch.setattr(OfferPage, "html", lambda self: "<p>picker</p>")
    yield page
    session.stop()


class TestThePickerInThePane:
    """Once the other computer answers, the pane shows what it has, with the way back."""

    def test_it_is_drawn_in_place_of_this_page_and_its_ops_are_answered(self, pane):
        pane._show_offer("168 604 419 56", "123 456 789", _Inventory())

        assert pane._host.drawn == ["<p>picker</p>"]
        assert pane.html() == "<p>picker</p>"
        assert {"pick_deck", "check", "pull", "back", "sharing"} <= set(pane.ops())
        assert pane._state.connected and "the-mac" in pane._state.status

    def test_back_puts_this_page_back_saying_whom_it_is_connected_to(self, pane):
        pane._show_offer("168 604 419 56", "123 456 789", _Inventory())

        pane.ops()["back"]({})

        assert pane._host.drawn[-1] == "<p>pairing</p>"
        assert pane._offer is None and "back" not in pane.ops()
        assert pane._state.connected

    def test_this_page_is_not_drawn_over_the_picker(self, pane):
        pane._show_offer("168 604 419 56", "123 456 789", _Inventory())

        pane._show(PanelState(sharing=False))

        assert pane._host.drawn == ["<p>picker</p>"]
        assert pane._state.sharing is False

    def test_without_a_picker_a_change_redraws_this_page(self, pane):
        pane._show(PanelState(sharing=False))

        assert pane._host.drawn == ["<p>pairing</p>"]

    def test_closing_the_pane_stops_the_picker_watching_a_pull(self, pane):
        pane._show_offer("168 604 419 56", "123 456 789", _Inventory())
        stopped: list = []
        pane._offer._stop_watching = lambda: stopped.append(True)

        pane.close()

        assert stopped == [True]

    def test_a_pulls_progress_is_pushed_into_the_pane(self, pane):
        from omnia.core.sync.pull.progress import DONE

        pane._show_offer("168 604 419 56", "123 456 789", _Inventory())
        offer = pane._offer

        class _Job:
            result = "3 new notes"

            def snapshot(self):
                class _Progress:
                    phase = DONE
                    percent = 100

                    def summary(self):
                        return "done"

                return _Progress()

        offer._job = _Job()
        offer._tick()

        (push,) = pane._host.pushed
        assert push.startswith("window.omniaSync && window.omniaSync.showProgress(")
        assert '"summary": "3 new notes"' in push and '"finished": true' in push


class TestTheTailscaleRow:
    """The row's ops are the page's, and a detection that moves the best address renews the ID."""

    _MESH = "100.101.102.103"
    _LAN = "192.168.1.40"

    def _detected(self, *addresses: str, installed: bool = True):
        from omnia.core.sync.tailscale import CONNECTED, NOT_CONNECTED, TailscaleStatus

        state = CONNECTED if self._MESH in addresses else NOT_CONNECTED
        return TailscaleStatus(
            state=state, platform="darwin", installed=installed, addresses=addresses
        )

    def test_its_ops_are_answered_by_the_page(self, dialog):
        assert {"mesh-check", "mesh-install", "mesh-open"} <= set(dialog.ops())

    def test_an_id_built_before_tailscale_connected_is_rebuilt(self, dialog):
        from omnia.core.sync import format_machine_id

        dialog._state = PanelState(
            sharing=True, machine_id=format_machine_id(self._LAN, 8767)
        )

        dialog._tailscale_changed(self._detected(self._MESH, self._LAN))

        state = dialog.shown[-1]
        assert state.machine_id == format_machine_id(self._MESH, 8767)
        assert "works from any network" in state.local_status

    def test_the_other_computers_half_is_left_alone(self, dialog):
        dialog._state = PanelState(
            sharing=True,
            machine_id="1",
            peer_id="168 604 419 56",
            status="Connected to the-mac.",
            connected=True,
        )

        dialog._tailscale_changed(self._detected(self._MESH))

        state = dialog.shown[-1]
        assert (state.peer_id, state.status, state.connected) == (
            "168 604 419 56",
            "Connected to the-mac.",
            True,
        )

    def test_an_id_that_still_matches_is_not_touched(self, dialog):
        from omnia.core.sync import format_machine_id

        same = format_machine_id(self._MESH, 8767)
        dialog._state = PanelState(sharing=True, machine_id=same)

        dialog._tailscale_changed(self._detected(self._MESH))

        assert dialog.shown[-1].machine_id == same
        assert dialog.shown[-1].local_status == ""

    def test_a_network_that_moved_off_tailscale_says_the_id_changed(self, dialog):
        from omnia.core.sync import format_machine_id

        dialog._state = PanelState(
            sharing=True, machine_id=format_machine_id(self._MESH, 8767)
        )

        dialog._tailscale_changed(self._detected(self._LAN))

        assert dialog.shown[-1].machine_id == format_machine_id(self._LAN, 8767)
        assert "network changed" in dialog.shown[-1].local_status

    def test_no_id_is_shown_while_sharing_is_off(self, dialog):
        dialog._state = PanelState(sharing=False)

        dialog._tailscale_changed(self._detected(self._MESH))

        assert dialog.shown[-1].machine_id == ""

    def test_a_probe_that_found_nothing_keeps_the_id(self, dialog):
        dialog._state = PanelState(sharing=True, machine_id="1")

        dialog._tailscale_changed(self._detected())

        assert dialog.shown[-1].machine_id == "1"

    def test_a_note_alone_does_not_rebuild_the_id(self, dialog):
        dialog._state = PanelState(sharing=True, machine_id="1")

        dialog._tailscale_changed(None)

        assert dialog.shown[-1].machine_id == "1"

    def test_the_page_draws_the_row(self, dialog, monkeypatch):
        monkeypatch.undo()  # the real _render, which the fixture's _show replacement left alone

        assert 'id="sync-mesh"' in dialog._render()

    def test_a_mesh_address_without_tailscale_is_not_called_tailscale(self, dialog):
        # The mesh range is shared address space: a phone tether can hand one out. The ID still
        # moves to it (it ranks first), but the sentence claims nothing about Tailscale.
        from omnia.core.sync import format_machine_id

        dialog._state = PanelState(
            sharing=True, machine_id=format_machine_id(self._LAN, 8767)
        )

        dialog._tailscale_changed(self._detected(self._MESH, installed=False))

        assert "Tailscale" not in dialog.shown[-1].local_status
        assert "network changed" in dialog.shown[-1].local_status


def _pushed_row(push: str) -> str:
    """The row markup a ``window.omniaSyncMesh(...)`` push carries."""
    import json

    return json.loads(push[push.index("(") + 1 : push.rindex(")")])


class TestAReopenedPaneKeepsWhatWasTyped:
    """After its first answer, the row is pushed into the page in place, never redrawn whole.

    The pane detects again every time it is reopened, and a whole redraw reloads the frame: an ID
    and a code typed into the other computer's boxes but not checked yet would be thrown away.
    """

    def _status(self, state: str = "not_installed", *addresses: str):
        from omnia.core.sync.tailscale import TailscaleStatus

        return TailscaleStatus(state=state, platform="win32", addresses=addresses)

    def test_the_first_answer_is_drawn_whole(self, pane):
        # It lands while the frame may still be loading, before anybody could type.
        pane._tailscale._detected(self._status())

        assert len(pane._host.drawn) == 1
        assert pane._host.pushed == []

    def test_an_unchanged_detection_is_pushed_not_redrawn(self, pane):
        pane._tailscale._detected(self._status())

        pane._tailscale._detected(self._status())  # the pane was reopened: same answer

        assert len(pane._host.drawn) == 1
        (push,) = pane._host.pushed
        assert push.startswith("window.omniaSyncMesh && window.omniaSyncMesh(")
        assert 'id="sync-mesh"' in _pushed_row(push)

    def test_a_changed_row_is_pushed_in_place(self, pane):
        pane._tailscale._detected(self._status())

        pane._tailscale._detected(self._status("connected"))

        assert len(pane._host.drawn) == 1
        assert 'data-state="reachable"' in _pushed_row(pane._host.pushed[-1])

    def test_a_rebuilt_id_is_drawn_whole(self, pane):
        from omnia.core.sync import format_machine_id

        pane._tailscale._detected(self._status("not_installed", "192.168.1.40"))

        pane._tailscale._detected(self._status("not_installed", "192.168.7.9"))

        assert len(pane._host.drawn) == 2
        assert pane._state.machine_id == format_machine_id("192.168.7.9", 8767)

    def test_nothing_is_pushed_into_the_picker(self, pane):
        pane._tailscale._detected(self._status())
        pane._show_offer("168 604 419 56", "123 456 789", _Inventory())

        pane._tailscale._detected(self._status())

        assert pane._host.pushed == []

    def test_check_again_gets_its_answer_even_when_nothing_changed(
        self, pane, monkeypatch
    ):
        # The pressed button is disabled and reads "Checking…" until the row comes back; an
        # unchanged answer must still bring it back, or the button is dead for good.
        from omnia.core.system import anki_compat

        def run_inline(op, *, on_success, on_failure=None, **_kw):
            on_success(op())

        monkeypatch.setattr(anki_compat, "run_in_background", run_inline)
        pane._tailscale._detector.detect = self._status
        pane._tailscale.check()

        pane.ops()["mesh-check"]({})

        assert len(pane._host.drawn) == 1
        assert len(pane._host.pushed) == 1
