"""The connection service on the Clippers page: its state, and the port it is moved to.

The port used to be the Lookup dialog's Service port; it is the page's own now, with the same
rule: the running service moves at once, and the port is written only once it is free.
"""

from __future__ import annotations

from typing import Any

from omnia.core.components import services
from omnia.gui.shell.clippers.service import (
    RUNNING,
    STOPPED,
    TAKEN,
    ConnectionService,
    published_control,
)
from omnia.plugins.general.word_lookup.config import WordLookupSettings
from omnia.plugins.general.word_lookup.server import PORT_CAPABILITY, PortControl


class _Repo:
    """Word Lookup's section, as ``feature_settings`` and ``update_section`` see it."""

    def __init__(self, port: int = 8766) -> None:
        self.section: dict[str, Any] = {"port": port}
        self.writes: list[dict[str, Any]] = []

    def feature_settings(self, _id: str) -> WordLookupSettings:
        return WordLookupSettings.parse_obj(self.section)

    def update_section(self, _id: str, values: dict[str, Any]) -> None:
        self.writes.append(values)
        self.section.update(values)


class _Service:
    """A running service: on ``port``, serving or not, and the ports it could bind."""

    def __init__(
        self, port: int, *, serving: bool = True, free: set[int] = frozenset()
    ):
        self.port, self.serving, self.free = port, serving, set(free)
        self.moves: list[int] = []

    def control(self) -> PortControl:
        return PortControl(lambda: self.port, lambda: self.serving, self.serve_on)

    def serve_on(self, port: int) -> bool:
        self.moves.append(port)
        if port in self.free:
            self.port, self.serving = port, True
            return True
        return False


def _page_service(repo: _Repo, running: _Service | None) -> ConnectionService:
    return ConnectionService(
        repo, control=lambda: running.control() if running is not None else None
    )


class TestItsState:
    def test_a_running_service_says_its_port(self):
        state = _page_service(_Repo(), _Service(8766)).state()

        assert state == {"port": 8766, "state": RUNNING}

    def test_a_port_another_program_holds_is_said(self):
        state = _page_service(_Repo(), _Service(8766, serving=False)).state()

        assert state == {"port": 8766, "state": TAKEN}

    def test_without_a_service_the_stored_port_is_shown(self):
        state = _page_service(_Repo(port=9100), None).state()

        assert state == {"port": 9100, "state": STOPPED}

    def test_the_published_control_is_word_lookups(self):
        running = _Service(8766)
        services.provide(PORT_CAPABILITY, running.control())
        try:
            control = published_control()
            assert control is not None and control.port == 8766
        finally:
            services.revoke(PORT_CAPABILITY)

        assert published_control() is None


class TestApplyingAPort:
    def test_an_unchanged_port_moves_nothing_and_is_stored(self):
        repo, running = _Repo(), _Service(8766)

        answer = _page_service(repo, running).apply("8766")

        assert answer["saved"] is True and running.moves == []
        assert repo.writes == [{"port": 8766}]

    def test_a_free_port_is_moved_to_before_it_is_stored(self):
        repo, running = _Repo(), _Service(8766, free={9001})

        answer = _page_service(repo, running).apply(9001)

        assert running.moves == [9001] and repo.writes == [{"port": 9001}]
        assert answer["service"] == {"port": 9001, "state": RUNNING}

    def test_a_taken_port_is_said_and_not_stored(self):
        repo, running = _Repo(), _Service(8766)

        answer = _page_service(repo, running).apply(9002)

        assert answer["saved"] is False and repo.writes == []
        assert "Port 9002 is in use" in answer["error"]
        assert answer["service"] == {"port": 8766, "state": RUNNING}

    def test_a_service_on_a_taken_port_moves_to_a_free_one(self):
        repo, running = _Repo(), _Service(8766, serving=False, free={9003})

        answer = _page_service(repo, running).apply(9003)

        assert answer["saved"] is True and answer["service"]["state"] == RUNNING

    def test_without_the_service_the_port_is_stored_for_next_time(self):
        repo = _Repo()

        answer = _page_service(repo, None).apply(9004)

        assert answer["saved"] is True and repo.writes == [{"port": 9004}]
        assert answer["service"] == {"port": 9004, "state": STOPPED}

    def test_a_port_out_of_range_or_not_a_number_is_refused(self):
        repo, running = _Repo(), _Service(8766, free={80})

        for typed in ("80", "70000", "", "eighty", None):
            answer = _page_service(repo, running).apply(typed)
            assert answer["saved"] is False and "1024" in answer["error"], typed

        assert repo.writes == [] and running.moves == []
