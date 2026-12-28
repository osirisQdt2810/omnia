"""Turns a surface on screen into a published picture (:class:`Camera`).

The order is fixed, and each step is there because a picture once came out wrong without it:

1. **Freeze** every page: no CSS transitions (a half-faded panel), looping animations held at
   their first frame (a pulsing microphone), no text caret (it blinks), no focus ring.
2. **Mask** what a list says to replace (an ID, a code, an address).
3. **Check it is clean**: no IPv4 address, no home folder and no user name in any page's text,
   or the shot fails rather than publish it.
4. **Grab** the widget (Qt renders it offscreen; no screen-recording permission is needed) and
   paint the tooltips and popups open over it, which are windows of their own.
5. **Crop**, drop the alpha channel (a screenshot has none to keep) and encode the PNG
   (:class:`~scripts.dev.guide_shots.image.PngEncoder`). The same pixels always give the same
   bytes, so a re-run changes a file only when the interface did.
6. **Check the budget** (:class:`~scripts.dev.guide_shots.image.ImageBudget`): a picture
   over it is written, so it can be looked at, and reported as failed.
"""

from __future__ import annotations

import getpass
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from aqt.qt import (
    QApplication,
    QImage,
    QPainter,
    QPoint,
    QRect,
    Qt,
    QWidget,
)

from scripts.dev.guide_shots.driver.page import PageScript, pump
from scripts.dev.guide_shots.image import (
    FewColours,
    ImageBudget,
    PngEncoder,
    PngHeader,
)
from scripts.dev.guide_shots.job import ShotResult

#: Injected into every page before a picture: nothing moves, nothing blinks.
FREEZE_CSS = (
    "*,*::before,*::after{transition:none!important;caret-color:transparent!important;"
    "scroll-behavior:auto!important}"
    ":focus,:focus-visible{outline:none!important}"
)
_FREEZE_JS = (
    "(function(){{var d=document;if(!d.getElementById('omnia-shots-freeze')){{"
    "var s=d.createElement('style');s.id='omnia-shots-freeze';s.textContent={css};"
    "(d.head||d.documentElement).appendChild(s);}}"
    "if(d.activeElement&&d.activeElement.blur)d.activeElement.blur();"
    # A looping animation (a pulsing microphone) is held at its first frame; one that plays
    # once (a fade-in) is played to its end.
    "(d.getAnimations?d.getAnimations():[]).forEach(function(a){{try{{"
    "var t=a.effect&&a.effect.getTiming?a.effect.getTiming():{{}};"
    "if(t.iterations===Infinity){{a.pause();a.currentTime=0;}}else{{a.finish();}}"
    "}}catch(e){{}}}});return true;}})()"
)
_MASK_JS = (
    "(function(){{var n=0,d=document.querySelectorAll({selector});"
    "for(var i=0;i<d.length;i++){{d[i].textContent={text};n++;}}return n;}})()"
)
_TEXT_JS = "document.body?document.body.innerText:''"
_IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
#: The top-level windows composed over a grab: Anki's tooltips and Qt's menus and popups.
_POPUP_TYPES = (Qt.WindowType.ToolTip, Qt.WindowType.Popup)


@dataclass
class Framing:
    """What a surface puts in front of the camera.

    Attributes:
        widget: The widget grabbed.
        rect: The part of it kept, in its own pixels (None: all of it).
        pages: Every page shown in it, frozen, masked and checked before the grab.
        widgets: Qt widgets whose own text is checked too (a dialog's labels and fields).
    """

    widget: Any
    rect: Optional[QRect] = None
    pages: Sequence[PageScript] = ()
    widgets: Sequence[Any] = field(default_factory=list)

    def clipped(self, height: int) -> Framing:
        """This framing with at most ``height`` pixels kept, from its top (0: unchanged)."""
        if not height:
            return self
        rect = QRect(self.rect) if self.rect is not None else self.widget.rect()
        rect.setHeight(min(rect.height(), height))
        return Framing(self.widget, rect, self.pages, self.widgets)


class Camera:
    """Freezes, masks, checks, grabs, crops, encodes and budgets one picture at a time."""

    def __init__(self, out: Path, budget: ImageBudget) -> None:
        """Args:
        out: The folder pictures are written under, at their repo-relative paths.
        budget: The ceilings each picture keeps.
        """
        self._out = out
        self._budget = budget

    def capture(
        self,
        framing: Framing,
        *,
        guide: str,
        path: str,
        mask: Sequence[tuple[str, str]] = (),
        colours: int = 0,
    ) -> ShotResult:
        """Take one picture and write it to ``path`` (repo-relative) under the output folder,
        drawn with at most ``colours`` colours (0: all it has).

        Raises:
            ValueError: A page shows something private (see :meth:`assert_clean`).
        """
        for page in framing.pages:
            page.run(_FREEZE_JS.format(css=json.dumps(FREEZE_CSS)))
            for selector, text in mask:
                page.run(
                    _MASK_JS.format(
                        selector=json.dumps(selector), text=json.dumps(text)
                    )
                )
        # Two frames: the frozen sheet and the masked text are painted before the grab.
        pump(250)
        self.assert_clean(framing)
        data = self.encode(self.grab(framing), colours)
        target = self._out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        header = PngHeader.read(data)
        return ShotResult(
            guide=guide,
            path=path,
            size=len(data),
            width=header.width,
            height=header.height,
            error="; ".join(self._budget.problems(path, data)),
        )

    def assert_clean(self, framing: Framing) -> None:
        """Refuse a picture whose text shows an IPv4 address, the home folder or the user.

        Raises:
            ValueError: Naming what was found (never the text around it).
        """
        texts = [str(page.run(_TEXT_JS) or "") for page in framing.pages]
        for widget in framing.widgets:
            texts += [
                str(getattr(child, "text", lambda: "")() or "")
                for child in widget.findChildren(QWidget)
                if hasattr(child, "text")
            ]
        joined = "\n".join(texts)
        user = getpass.getuser()
        if _IPV4.search(joined):
            raise ValueError("the picture shows an IPv4 address: mask it")
        if str(Path.home()) in joined:
            raise ValueError("the picture shows the home folder: mask it")
        if len(user) > 2 and re.search(rf"\b{re.escape(user)}\b", joined, re.I):
            raise ValueError("the picture shows the user name: mask it")

    def grab(self, framing: Framing) -> QImage:
        """The widget as rendered, with the popups over it, cropped."""
        widget = framing.widget
        image = widget.grab().toImage()
        painter = QPainter(image)
        origin = widget.mapToGlobal(QPoint(0, 0))
        for popup in QApplication.topLevelWidgets():
            if popup is widget.window() or not popup.isVisible():
                continue
            if not any(popup.windowType() == kind for kind in _POPUP_TYPES):
                continue
            painter.drawPixmap(popup.mapToGlobal(QPoint(0, 0)) - origin, popup.grab())
        painter.end()
        if framing.rect is not None:
            image = image.copy(framing.rect.intersected(image.rect()))
        # A grab is at the device's pixel ratio; the offscreen platform's is 1, a Retina
        # screen's 2. Published pictures are at 1x, the size the guide pane shows them at.
        ratio = image.devicePixelRatio()
        if ratio > 1:
            image = image.scaledToWidth(
                round(image.width() / ratio),
                Qt.TransformationMode.SmoothTransformation,
            )
        return image

    @staticmethod
    def encode(image: QImage, colours: int = 0) -> bytes:
        """``image`` as an opaque PNG (:class:`PngEncoder`), with at most ``colours`` colours
        when a number is given (:class:`~scripts.dev.guide_shots.image.FewColours`)."""
        rgb = image.convertToFormat(QImage.Format.Format_RGB888)
        stride = rgb.bytesPerLine()
        pixels = bytes(rgb.constBits().asstring(stride * rgb.height()))
        if colours:
            row = 3 * rgb.width()
            tight = b"".join(
                pixels[at : at + row] for at in range(0, len(pixels), stride)
            )
            pixels, stride = FewColours(colours).redraw(tight), row
        return PngEncoder().encode(rgb.width(), rgb.height(), pixels, stride)
