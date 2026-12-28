"""A window that makes notes out of what the learner has: choose, wait, look, add.

Add a film, Add tapes and Complete older scenes are such windows. Each draws itself in a look of
its own; what they share is here: one page that shows one step at a time, the work under way with
its steps, and a window that says before what was made is lost.

- ``window``: :class:`MakerWindow`, the window: the state it shows, a file dropped on it, closing.
- ``document``: :func:`maker_html`, the page of a look and its script.
- ``run``: :class:`WorkInHand`, the one piece of background work it has under way.
- ``plan``: :class:`WorkPlan`, the steps of that work, how far it is and the sentence said.
- ``web/``: the page: its frame (``frame.*``), the work under way (``work.js``) and a clip played
  in it (``clip.js``).
"""

from __future__ import annotations

from omnia.gui.shell.kit.maker.document import MakerLook, as_data_url, maker_html
from omnia.gui.shell.kit.maker.plan import WorkPlan, WorkStep
from omnia.gui.shell.kit.maker.run import WorkInHand
from omnia.gui.shell.kit.maker.window import MakerWindow

__all__ = [
    "MakerLook",
    "MakerWindow",
    "WorkInHand",
    "WorkPlan",
    "WorkStep",
    "as_data_url",
    "maker_html",
]
