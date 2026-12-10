"""The pages drawn in frames of the settings page: built on demand, their messages relayed.

A pane whose content is another page (``page.EmbeddedPage``) holds an ``<iframe>``; the page's
document is drawn in it through ``srcdoc``, so its sheet, its script and its ``window.*`` hooks
stay its own. Two things a frame cannot do for itself are done here:

* **Its messages.** Anki puts its ``pycmd`` bridge into the top document only, so the document
  drawn in a frame is given one (:func:`with_bridge`) that hands each message, untouched, to the
  settings page (``window.omniaEmbed.send``), which sends it on as the ``embed`` op with the
  pane's id. :meth:`EmbeddedFrames.answer` routes it to the page's own op, exactly as the page's
  window did, and the answer goes back to the page's callback.
* **Its pushes.** A page's controllers push results it cannot receive through a callback
  (``eval_js``); here they are run inside its frame (``window.omniaEmbed.run``), where its hooks
  are.
* **What it says to the window.** A page that saves as it changes (``kit/web/auto-save.js``) has
  the window say how a save went, as it does for every other pane: the bridge gives it
  ``window.omniaHost``, whose ``saved(summary, note)`` shows the toast with Undo (and ``note``,
  a warning, in the callout under the pane's header) and ``refused(reason)`` says in that
  callout why a change was not kept.

A page is built the first time its pane opens and kept until the window closes or the settings
page is drawn anew, so leaving a pane and coming back finds it as it was left.

Pure: nothing here imports ``aqt``/``anki``, so it tests headless.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Optional, Union

from omnia.core.components.logs import get_logger
from omnia.core.reviewer.web_injector import parse_message
from omnia.gui.shell.kit.embedded.page import EmbeddedPage, FrameHost

logger = get_logger()


@dataclass(frozen=True)
class Declined:
    """What a page builder answers when it builds nothing yet; the next opening asks again.

    The builder says why, so the window reads its reason rather than the page's absence: a
    builder that declines for any other reason is never taken for a page that follows its
    feature.

    Attributes:
        follows_feature: Whether it declined because the page shows what its running feature
            computes and the feature is off (Cultivation's levels): the page then comes with
            the feature's switch, as :attr:`EmbeddedPage.follows_feature` says of a page that
            was built. False for any other reason: switching the feature on asks for nothing.
    """

    follows_feature: bool


#: Builds the page a pane shows, from the host it is given; or says why there is nothing to
#: show yet (:class:`Declined`), and the next opening asks again.
PageFactory = Callable[[FrameHost], Union[EmbeddedPage, Declined]]

#: The first thing a framed document runs. Its ``pycmd`` is the settings page's relay, with the
#: answer copied into the frame's own objects: an object made in another document fails that
#: document's ``instanceof Array``. ``omniaHost`` is how it tells the window a save was kept or
#: refused. The class lets a page drop what its pane's header already shows (its own title).
_BRIDGE = (
    "<script>(function () {{"
    "var id = {pane};"
    'document.documentElement.classList.add("omnia-embedded");'
    "window.pycmd = function (message, cb) {{"
    "return parent.omniaEmbed.send(id, message, cb ? function (res) {{"
    "cb(res === null || res === undefined ? res : JSON.parse(JSON.stringify(res)));"
    "}} : null);"
    "}};"
    "window.omniaHost = {{"
    "saved: function (summary, note) {{ parent.omniaEmbed.saved(id, summary, note); }},"
    "refused: function (reason) {{ parent.omniaEmbed.refused(id, reason); }}"
    "}};"
    "}})();</script>"
)

_HEAD = re.compile(r"<head[^>]*>", re.IGNORECASE)


def with_bridge(document: str, pane_id: str) -> str:
    """``document`` with its bridge to pane ``pane_id`` as the first script it runs."""
    bridge = _BRIDGE.format(pane=json.dumps(pane_id).replace("</", "<\\/"))
    head = _HEAD.search(document)
    if head is None:
        return bridge + document
    return document[: head.end()] + bridge + document[head.end() :]


class EmbeddedFrames:
    """The pages drawn in panes of one settings window, by pane id.

    Args:
        factories: Each embedded pane's page, by pane id.
        eval_js: Runs a script in the settings page itself.
        parent_widget: The settings window, to parent a page's native dialogs on.
        show_guide: Puts a feature's guide on screen in the settings window, by plugin id.
        open_pane: Puts another pane on screen, with a script for the page it draws.
        show_guide_link: Reads the guide page a framed page's link leads to over that page's
            pane: ``(pane id, the guide page the link is read from, the link)``.
        cover: Puts a native widget over the window, or takes it away (``FrameHost.cover``).
    """

    def __init__(
        self,
        factories: Mapping[str, PageFactory],
        *,
        eval_js: Callable[[str], None],
        parent_widget: Callable[[], Any],
        show_guide: Optional[Callable[[str], None]] = None,
        open_pane: Optional[Callable[[str, str], None]] = None,
        show_guide_link: Optional[Callable[[str, str, str], None]] = None,
        cover: Optional[Callable[[Any], None]] = None,
    ) -> None:
        self._factories = dict(factories)
        self._eval_js = eval_js
        self._parent_widget = parent_widget
        self._show_guide = show_guide
        self._open_pane = open_pane
        self._show_guide_link = show_guide_link
        self._cover = cover
        self._pages: dict[str, EmbeddedPage] = {}
        #: The panes whose page comes and goes with its feature: one that declared it, or one
        #: whose factory declined to build it because its feature was off.
        self._following: set[str] = set()

    def has(self, pane_id: str) -> bool:
        """Whether pane ``pane_id`` shows a page of its own."""
        return pane_id in self._factories

    def open(self, pane_id: str) -> Optional[str]:
        """The document to draw in pane ``pane_id``'s frame, or None.

        None when the pane shows no page, when its frame already holds it (the pane was left
        and opened again: drawing it anew would throw away what is on it, so the page is only
        told it is shown again), or when its builder declines to build it yet (:class:`Declined`:
        its feature is off, say).
        """
        factory = self._factories.get(pane_id)
        if factory is None:
            return None
        if pane_id in self._pages:
            self._pages[pane_id].shown()
            return None
        page = factory(self._host(pane_id))
        if isinstance(page, Declined):
            if page.follows_feature:
                self._following.add(pane_id)
            return None
        if page.follows_feature:
            self._following.add(pane_id)
        self._pages[pane_id] = page
        return with_bridge(page.html(), pane_id)

    def follows_feature(self, pane_id: str) -> bool:
        """Whether pane ``pane_id``'s page comes and goes with its feature's switch.

        The window asks when the feature is switched: a page that follows is let go when the
        feature stops, and asked for again when it runs.

        Known once the pane has been opened: its page said so
        (:attr:`EmbeddedPage.follows_feature`), or its builder declined to build it because its
        feature was off (:attr:`Declined.follows_feature`). A builder that declined for another
        reason does not make it follow. A pane never opened has no page to let go and none to
        ask for again.

        Args:
            pane_id: The pane's id (a feature's own pane is its plugin id).

        Returns:
            True when the pane's page comes and goes with its feature's switch.
        """
        return pane_id in self._following

    def answer(self, pane_id: str, message: str) -> Any:
        """Answer one message a framed page sent, as its own window answered it.

        A message that is not an Omnia envelope, an op the page does not have, or a page that is
        not open is answered with None — as a window answers a message it does not route. An op
        that raises is logged and answered with None, so one failing control cannot break the
        window.

        Routed on the op alone, not the envelope's ``plugin``: the pane the message came from
        already names its page, which is all a window's own routing ever told apart.
        """
        page = self._pages.get(pane_id)
        parsed = parse_message(message) if page is not None else None
        if page is None or parsed is None:
            return None
        handler = page.ops().get(parsed.op)
        if handler is None:
            return None
        try:
            return handler(parsed.data)
        except Exception:  # UI boundary: never let a page's op crash the window
            logger.exception("settings: %s op %r failed", pane_id, parsed.op)
            return None

    def run(self, pane_id: str, js: str) -> None:
        """Run ``js`` inside pane ``pane_id``'s frame (queued there until its document loaded)."""
        if pane_id not in self._pages:
            return
        self._eval_js(
            "window.omniaEmbed && window.omniaEmbed.run("
            f"{json.dumps(pane_id)}, {json.dumps(js)});"
        )

    def redraw(self, pane_id: str, html: str) -> None:
        """Draw pane ``pane_id``'s page anew with the document ``html`` (with its bridge)."""
        if pane_id not in self._pages:
            return
        self._eval_js(
            "window.omniaEmbed && window.omniaEmbed.mount("
            f"{json.dumps(pane_id)}, {json.dumps(with_bridge(html, pane_id))});"
        )

    def close(self, pane_id: str) -> None:
        """Let pane ``pane_id``'s page go (its feature was switched off); none to let go is fine."""
        page = self._pages.pop(pane_id, None)
        if page is None:
            return
        try:
            page.close()
        except Exception:  # letting go must not stop the switch that asked for it
            logger.exception("settings: closing the %s page failed", pane_id)

    def close_all(self) -> None:
        """Every frame is gone: let each page go. The next opening builds it anew."""
        pages, self._pages = self._pages, {}
        for pane_id, page in pages.items():
            try:
                page.close()
            except Exception:  # one page failing to let go must not keep the others
                logger.exception("settings: closing the %s page failed", pane_id)

    def _host(self, pane_id: str) -> FrameHost:
        follow = self._show_guide_link
        return FrameHost(
            eval_js=lambda js: self.run(pane_id, js),
            set_html=lambda html: self.redraw(pane_id, html),
            parent_widget=self._parent_widget,
            show_guide=self._show_guide,
            open_pane=self._open_pane,
            show_guide_link=(
                (lambda path, href: follow(pane_id, path, href))
                if follow is not None
                else None
            ),
            cover=self._cover,
        )
