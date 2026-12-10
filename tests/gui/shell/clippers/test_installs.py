"""What a failed clipper install or launch says, on the page and in the log.

The failure arrives in a callback on the main thread, after the worker caught it: the log must be
handed the exception (a bare ``exception()`` call there logs "NoneType: None", which is all two
failed upgrades left), and the page must say the reason whatever was raised.
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.shell.clippers import installs  # noqa: E402
from omnia.gui.shell.clippers.installs import ClipperInstalls  # noqa: E402
from omnia.plugins.intelligence.smart_notes.clippers.install import (  # noqa: E402
    InstallError,
)


class _Log:
    """The logger, recording what each call was handed."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def error(self, message: str, *args: Any, **kwargs: Any) -> None:
        self.calls.append((message % args, args, kwargs))

    def exception(self, message: str, *args: Any, **kwargs: Any) -> None:
        raise AssertionError("exception() outside an except block logs no exception")


@pytest.fixture
def log(monkeypatch) -> _Log:
    recorder = _Log()
    monkeypatch.setattr(installs, "logger", recorder)
    return recorder


class TestAFailedInstall:
    def test_any_exception_is_logged_with_its_traceback_and_said(self, log):
        exc = PermissionError("[Errno 13] Permission denied: '/x/.git/index.lock'")

        said = ClipperInstalls._install_error_text(exc)

        assert "PermissionError" in said and "index.lock" in said
        ((line, _args, kwargs),) = log.calls
        assert kwargs["exc_info"] is exc
        assert "index.lock" in line

    def test_an_install_error_is_said_as_it_is(self, log):
        exc = InstallError("`git -C /x fetch --depth 1 origin main` failed (exit 128).")

        assert ClipperInstalls._install_error_text(exc) == str(exc)
        assert log.calls[0][2]["exc_info"] is exc


class TestAFailedLaunch:
    def test_any_exception_is_logged_with_its_traceback_and_said(self, log):
        exc = OSError("no such app")

        said = ClipperInstalls._launch_error_text(exc)

        assert "no such app" in said
        assert log.calls[0][2]["exc_info"] is exc
