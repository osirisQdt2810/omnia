"""A page drawn in a pane of the settings window: what it must say, and what it is given.

Omnia's other windows (the AI settings, and in turn Sync, Cultivation, Smart Notes) are whole web
pages, each with its own sheet, its own script, its own ``window.*`` hooks and its own ``pycmd``
ops. They are drawn inside the settings window as they are: each in a frame under its pane's
header, so none of its names can meet the settings page's (``frames.EmbeddedFrames`` carries its
messages and its pushes).

Pure: nothing here imports ``aqt``/``anki``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, ClassVar, Optional

#: One op of a page: ``(data) -> result`` sent back to the page's ``pycmd`` callback.
PageOp = Callable[[dict[str, Any]], Any]


@dataclass(frozen=True)
class FrameHost:
    """What the window around a page gives it.

    Attributes:
        eval_js: Runs a script inside the page's own document: a push the page cannot receive
            through a ``pycmd`` callback (a result computed off the Qt main thread).
        set_html: Draws the page anew with the document given: a page that redraws itself
            whole when its state changes (Sync), or shows another of its documents (Sync's
            picker).
        parent_widget: The window to parent a native dialog on (a file picker, a confirmation).
        show_guide: Puts a feature's guide on screen, inside the window (decision item 15),
            given its plugin id; None where the page is a window of its own, which then opens
            the guide as it always did.
        open_pane: Puts another pane on screen, given its id, and runs a script in the page it
            draws once that page is there (Smart Notes' link to a tab of the AI settings);
            None where the page is a window of its own, which then opens the other window.
        show_guide_link: Follows a guide link of the page, given the guide page it is read from
            and the link (Memory Stages' term ``terms.md#stage``): the page it
            leads to is read over the page's pane, on the tab and heading it names, with the
            way back to the page, as a guide's own link is; None where the page is a window of
            its own, which then opens a guide window.
        cover: Puts a native widget over the whole window in place of its page, or takes it
            away (None), the page then shown again as it was left: what a web page cannot draw
            itself (Memory Stages' card preview, a webview of Anki's own). None where the
            window cannot.
    """

    eval_js: Callable[[str], None]
    set_html: Callable[[str], None]
    parent_widget: Callable[[], Any]
    show_guide: Optional[Callable[[str], None]] = None
    open_pane: Optional[Callable[[str, str], None]] = None
    show_guide_link: Optional[Callable[[str, str], None]] = None
    cover: Optional[Callable[[Any], None]] = None


class EmbeddedPage(ABC):
    """A whole page shown in a pane: its document and the ops it sends.

    Built when its pane is first opened, and kept while the window is open, so a pane left and
    reopened finds the page as it was left. :meth:`close` is called when its frame goes: the
    window closed, the settings page was drawn anew (a language switch), or its feature was
    switched off (a page that follows its feature).

    Its document may answer the window through hooks on its own ``window``, each optional:
    ``omniaUnsaved()`` (it holds changes not saved yet: the pane is not left, nor the language
    switched), ``omniaPlace()`` / ``omniaRestorePlace(place)`` (where the reader is in it,
    anything JSON carries: its inner tab, say; a language switch draws the page anew and hands
    that back once it has loaded) — a page without them is only scrolled back — and, for a page
    that saves as it changes, ``omniaFlush(then)`` (save what still waits, then call ``then``:
    before the window closes or the language is switched) and ``omniaRestored()`` (the window's
    Undo put back what a save of this page replaced: draw it anew from what is stored).

    Attributes:
        follows_feature: Whether the page shows what its running feature computes (Cultivation's
            levels), so it comes and goes with the feature's switch: let go when the feature is
            switched off, asked for again when it is switched on. False for a page that sets its
            feature up, which stays either way. Declared by the page, so the window around it
            never names the features whose pages follow them; a builder that builds no page
            while its feature is off says the same with ``Declined(follows_feature=True)``.
    """

    follows_feature: ClassVar[bool] = False

    @abstractmethod
    def html(self) -> str:
        """The page's complete, self-contained document, in Omnia's current language."""

    @abstractmethod
    def ops(self) -> Mapping[str, PageOp]:
        """The ops the page sends, by name, each answered as its own window answered it.

        Asked for every message, so a page that shows another of its documents (Sync's picker)
        answers that document's ops while it is on screen.
        """

    def shown(self) -> None:  # noqa: B027 (a hook; most pages keep what they show)
        """Its pane was opened again: refresh what another pane may have changed (Smart Notes'
        provider catalog, after the AI settings). Nothing by default."""

    def close(self) -> None:  # noqa: B027 (a hook; most pages hold nothing)
        """Let go of what the page holds: a listener, a timer. Nothing by default."""
