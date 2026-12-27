"""Word Lookup's port: a taken one is said plainly, and the Lookup dialog moves it live.

It used to be bound once at start, a taken port was an ERROR with a full traceback and nothing
on screen, and changing it meant restarting Anki.
"""

from __future__ import annotations

import logging
import socket
from types import SimpleNamespace

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.general.word_lookup import LOOKUP_CAPABILITY, WordLookupFacility
from omnia.plugins.general.word_lookup.config import WordLookupSettings
from omnia.plugins.general.word_lookup.server import (
    PORT_CAPABILITY,
    LookupService,
)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def held():
    """A port another program holds for the test."""
    port = _free_port()
    other = LookupService(lambda word, client: {}, port=port)
    assert other.start()
    yield port
    other.stop()


@pytest.fixture
def tips(monkeypatch) -> list:
    shown: list = []
    monkeypatch.setattr(
        anki_compat, "show_tooltip", lambda text, period_ms=None: shown.append(text)
    )
    return shown


def _enable(port: int) -> WordLookupFacility:
    facility = WordLookupFacility()
    facility.on_enable(SimpleNamespace(settings=WordLookupSettings(port=port)))
    return facility


class TestATakenPort:
    def test_is_one_warning_line_not_a_traceback(self, held, caplog):
        service = LookupService(lambda word, client: {}, port=held)

        with caplog.at_level(logging.WARNING):
            assert service.start() is False

        (record,) = [r for r in caplog.records if r.name.endswith("word_lookup")]
        assert record.levelno == logging.WARNING and record.exc_info is None
        assert f"port {held}" in record.getMessage()

    def test_tells_the_learner_where_to_pick_another(self, held, tips):
        facility = _enable(held)
        try:
            (tip,) = tips
            assert f"port {held} is in use" in tip
            assert "Clippers → Connection service" in tip
        finally:
            facility.on_disable(None)


class TestThePortControl:
    def test_is_published_while_it_runs_and_withdrawn_after(self, tips):
        facility = _enable(_free_port())

        control = services.lookup(PORT_CAPABILITY)
        assert control is not None and control.serving

        assert services.lookup(LOOKUP_CAPABILITY) == facility.lookup

        facility.on_disable(None)
        assert services.lookup(PORT_CAPABILITY) is None
        assert services.lookup(LOOKUP_CAPABILITY) is None

    def test_moves_the_service_to_a_free_port_at_once(self, tips):
        facility = _enable(_free_port())
        try:
            control = services.lookup(PORT_CAPABILITY)
            target = _free_port()

            assert control.serve_on(target) is True
            assert (control.port, control.serving) == (target, True)
        finally:
            facility.on_disable(None)

    def test_a_taken_port_keeps_the_old_one_serving(self, held, tips):
        start = _free_port()
        facility = _enable(start)
        try:
            control = services.lookup(PORT_CAPABILITY)

            assert control.serve_on(held) is False
            assert (control.port, control.serving) == (start, True)
        finally:
            facility.on_disable(None)

    def test_a_service_that_never_started_can_be_started_on_another(self, held, tips):
        facility = _enable(held)
        try:
            control = services.lookup(PORT_CAPABILITY)
            assert control.serving is False

            assert control.serve_on(_free_port()) is True
            assert control.serving is True
        finally:
            facility.on_disable(None)
