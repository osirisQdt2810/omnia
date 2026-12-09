"""The Clippers page: everything that belongs to the companion clippers, in one place.

The Web and Desktop Clippers send words to Anki and look them up there. Their page is not a
feature (it has no switch): it is a page of the AI category's Features in the settings window
(AI → Features → Clippers), and gathers what used to hide in Smart Notes' and Phrase Check's
options:

* ``page`` — :class:`ClippersPage`, the page drawn in its pane, and the ops it answers;
* ``document`` — :func:`build_clippers_html`, its document (pure);
* ``payload`` — :class:`ClippersPayload`, what it draws: each clipper, its switches, its lookup,
  what runs (pure);
* ``switches`` — :class:`ClipperSwitches`, which buttons each clipper shows and where it saves a
  fixed phrase (pure);
* ``service`` — :class:`ConnectionService`, the connection service's state and port (pure);
* ``installs`` — :class:`ClipperInstalls`, installing, opening and checking each clipper.
"""

from omnia.gui.shell.clippers.document import build_clippers_html
from omnia.gui.shell.clippers.page import ClippersPage

__all__ = ["ClippersPage", "build_clippers_html"]
