"""Pages drawn inside another page, each in a frame of its own: the contract and the relay.

The settings window shows every part of Omnia in one place: a feature's settings are a pane of
the settings page, and so is a page that used to be a window of its own (the AI settings, Sync,
and in turn Cultivation, Smart Notes). Such a page keeps its document, its script and its ops;
it is drawn in a frame under its pane's header. The contract is the host's to fulfil, not the
settings window's to own: a page imports it from here, and a window that is not a pane yet (the
AI settings Smart Notes opens) fulfils it with its own webview.

* ``page`` — :class:`EmbeddedPage`, what such a page says (its document, its ops), and
  :class:`FrameHost`, what it is given (its pushes, a parent for native dialogs);
* ``frames`` — :class:`EmbeddedFrames`, which builds each page when its pane opens, relays its
  messages and runs its pushes in its frame; :class:`Declined`, what a builder answers when it
  builds nothing yet, and why.

Pure: nothing here imports ``aqt``/``anki``.
"""

from omnia.gui.shell.kit.embedded.frames import (
    Declined,
    EmbeddedFrames,
    PageFactory,
    with_bridge,
)
from omnia.gui.shell.kit.embedded.page import EmbeddedPage, FrameHost, PageOp

__all__ = [
    "Declined",
    "EmbeddedFrames",
    "EmbeddedPage",
    "FrameHost",
    "PageFactory",
    "PageOp",
    "with_bridge",
]
