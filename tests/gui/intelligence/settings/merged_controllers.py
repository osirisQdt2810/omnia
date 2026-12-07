"""The AI settings page's controllers behind one object, as the page merges their ops (tests only).

The Keys tab's ops are served by three controllers (account, defaults, endpoints); a test that
drives a sequence across them — add an endpoint, pick it as the default, remove it — talks to them
the way the page does: as one set of handlers.
"""

from __future__ import annotations

from typing import Any


class MergedControllers:
    """Answers an attribute from the first controller that has it."""

    def __init__(self, *controllers: Any) -> None:
        self._controllers = controllers

    def __getattr__(self, name: str) -> Any:
        for controller in self._controllers:
            if hasattr(controller, name):
                return getattr(controller, name)
        raise AttributeError(name)


def keys_controllers(ctx: Any) -> MergedControllers:
    """The account, defaults and endpoint controllers over one context."""
    from omnia.gui.intelligence.settings.controllers import (
        AccountController,
        DefaultsController,
        EndpointController,
    )

    return MergedControllers(
        AccountController(ctx), EndpointController(ctx), DefaultsController(ctx)
    )
