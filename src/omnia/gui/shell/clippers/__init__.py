"""The Clippers page: everything that belongs to the companion clippers, in one place.

The Web and Desktop Clippers send words to Anki and look them up there. Their page is not a
feature (it has no switch): it sits on the same level as the AI settings in the settings
window, and gathers what used to hide in Smart Notes' options:

* ``page`` — :class:`ClippersPage`, the page drawn in its pane, and the ops it answers;
* ``document`` — :func:`build_clippers_html`, its document (pure);
* ``payload`` — :class:`ClippersPayload`, what it draws: each clipper, its lookup, what it can
  use (pure);
* ``service`` — :class:`ConnectionService`, the connection service's state and port (pure);
* ``installs`` — :class:`ClipperInstalls`, installing, opening and checking each clipper.
"""

from omnia.gui.shell.clippers.document import build_clippers_html
from omnia.gui.shell.clippers.page import ClippersPage

__all__ = ["ClippersPage", "build_clippers_html"]
