"""What the settings window puts in front of the camera (``SettingsSurface.framing``).

When Memory Stages' journey preview covers the window, the settings page is hidden under it: the
camera must freeze, mask and privacy-check the page it actually photographs (the card's webview)
and the cover's labels, not only the hidden page.

The driver imports Qt names the suite's ``aqt.qt`` stub does not have; for this module every Qt
name is a stand-in, and the driver's modules are imported afresh and dropped again afterwards.
"""

from __future__ import annotations

import sys
import types
from typing import Any

import pytest


class _Anything:
    """A Qt name the test never uses for real: any attribute, any call, any flag."""

    def __getattr__(self, _name: str) -> Any:
        return _Anything()

    def __call__(self, *_args: Any, **_kwargs: Any) -> Any:
        return _Anything()

    def __or__(self, _other: Any) -> Any:
        return self

    __ror__ = __or__


class _View:
    """A webview: whether it shows."""

    def __init__(self, visible: bool) -> None:
        self.visible = visible

    def isVisible(self) -> bool:
        return self.visible


class _Dialog:
    """The settings window: its own page, and every webview it holds."""

    def __init__(self, views: list[_View]) -> None:
        self._web = views[0]
        self._views = views

    def findChildren(self, _kind: Any) -> list[_View]:
        return list(self._views)


class _Page:
    """A page script over a view (``PageScript``)."""

    def __init__(self, view: Any) -> None:
        self.view = view

    def in_frame(self) -> _Page:
        return _Page(("frame of", self.view))


@pytest.fixture
def surface_module(monkeypatch):
    # Every Qt name is a stand-in: the suite's stub may hold a bare one (another test's ``Qt``)
    # that lacks what the driver reads at import (``Qt.WindowType``).
    qt = types.ModuleType("aqt.qt")
    qt.__getattr__ = lambda _name: _Anything()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "aqt.qt", qt)
    for name in [
        m for m in sys.modules if m.startswith("scripts.dev.guide_shots.driver")
    ]:
        monkeypatch.delitem(sys.modules, name)
    from scripts.dev.guide_shots.driver.surfaces import settings

    monkeypatch.setattr(settings, "PageScript", _Page)
    yield settings
    for name in [
        m for m in sys.modules if m.startswith("scripts.dev.guide_shots.driver")
    ]:
        del sys.modules[name]


def _framing(module, views: list[_View]):
    from scripts.dev.guide_shots.shot_list import Crop, Region

    surface = module.SettingsSurface(None, None, None, None)
    surface._dialog = _Dialog(views)
    surface._page = _Page(views[0])
    return surface, surface.framing(Crop(Region.WINDOW))


class TestWhatTheCameraChecks:
    def test_a_cover_s_card_view_is_frozen_masked_and_checked_too(self, surface_module):
        settings_web, card_view = _View(False), _View(True)

        surface, framing = _framing(surface_module, [settings_web, card_view])

        assert [page.view for page in framing.pages] == [
            settings_web,
            ("frame of", settings_web),
            card_view,
        ]
        # The cover's labels (its title and info bar) are checked with the window's.
        assert framing.widgets == [surface._dialog]

    def test_without_a_cover_it_is_the_page_and_its_frame(self, surface_module):
        settings_web, hidden = _View(True), _View(False)

        _, framing = _framing(surface_module, [settings_web, hidden])

        assert [page.view for page in framing.pages] == [
            settings_web,
            ("frame of", settings_web),
        ]
