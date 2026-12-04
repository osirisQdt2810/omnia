"""Pages drawn inside panes of the settings window, each in a frame of its own.

The settings window shows every part of Omnia in one place: a feature's settings are a pane of
the settings page, and so is a page that used to be a window of its own (the AI settings, and in
turn Sync, Cultivation, Smart Notes). Such a page keeps its document, its script and its ops; it
is drawn in a frame under its pane's header.

* ``page`` — :class:`EmbeddedPage`, what such a page says (its document, its ops), and
  :class:`FrameHost`, what it is given (its pushes, a parent for native dialogs);
* ``frames`` — :class:`EmbeddedFrames`, which builds each page when its pane opens, relays its
  messages and runs its pushes in its frame.

Pure: nothing here imports ``aqt``/``anki``.
"""

from omnia.gui.settings.embedded.frames import EmbeddedFrames, PageFactory, with_bridge
from omnia.gui.settings.embedded.page import EmbeddedPage, FrameHost, PageOp

__all__ = [
    "EmbeddedFrames",
    "EmbeddedPage",
    "FrameHost",
    "PageFactory",
    "PageOp",
    "with_bridge",
]
