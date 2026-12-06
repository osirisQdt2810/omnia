"""Runs a shot's steps (:class:`StepRunner`): the generic ones here, a surface's own beside them.

``wait``, ``js``, ``wait_for`` and ``click`` work on any surface with a page; each names the page
it runs in (``in``: the surface's own page, a settings pane's frame, the reviewer's bottom bar).
A surface adds its own named steps (the reviewer's ``show_answer``, ``speak``…) as handlers.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from scripts.dev.guide_shots.driver.page import PageScript, pump
from scripts.dev.guide_shots.shot_list import PAGE, Step


class StepRunner:
    """Dispatches each step to its handler."""

    def __init__(
        self,
        pages: Mapping[str, PageScript],
        actions: Mapping[str, Callable[[Step], Any]] | None = None,
    ) -> None:
        """Args:
        pages: The surface's pages by the name a step's ``in`` uses.
        actions: The surface's own named steps.
        """
        self._pages = pages
        self._actions = dict(actions or {})

    def extend(self, actions: Mapping[str, Callable[[Step], Any]]) -> StepRunner:
        """This runner with ``actions`` added (the steps every surface shares, like
        ``llm_reply``, which the director answers)."""
        self._actions.update(actions)
        return self

    def run(self, step: Step) -> None:
        """Do ``step``.

        Raises:
            ValueError: The surface has no such step.
            TimeoutError / LookupError: The page never got where the step waits for, or has
                nothing to click.
        """
        if step.action in self._actions:
            self._actions[step.action](step)
            return
        if step.action == "wait":
            pump(int(step.arg("ms")))
            return
        page = self._pages[str(step.arg("in", PAGE))]
        if step.action == "js":
            page.run(str(step.arg("code")))
        elif step.action == "wait_for":
            page.wait_for(
                str(step.arg("js")), timeout_ms=int(step.arg("timeout_ms", 8000))
            )
        elif step.action == "click":
            page.click(str(step.arg("selector")), int(step.arg("index", 0)))
        else:
            raise ValueError(f"this surface has no step {step.action!r}")
        pump(150)
