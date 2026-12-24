"""The Study path map: drawn in a frame under its bundle's pane (``PanePages.samples``).

The map is a shell the script fills from JSON (``window.studyPath.update(payload)``): the today
strip, the next unlock, the decks view (where to study) and the topics view (what you know: the
tree, and the picked topic's flow drawn with the kit's ``OmniaFlowView``), and a drawer per
topic. Python
pushes each sweep's map as it lands, so the view and the scroll position survive a refresh.

The page holds no handle to the running feature: it asks for it by name each time
(:meth:`StudyPathService.running`, ADR-019), and listens under the feature's listener prefix
(ADR-089), so it is drawn whether Study Path runs or not, and says which. Only loaded inside
Anki (its theme is read from ``aqt``).

Each page draws one path (ADR-128): a bundle's own, on that bundle's pane, or the default one on
Interview Prep's. It asks the running feature for that path's map and drops a push that names
another path; a push naming none (Study Path switched off) is for every page.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import (
    flow_graph,
    read_asset,
    side_drawer,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.plugins.samples.sample.shared_features.study_path import (
    StudyPathService,
)

logger = get_logger("study_path")

#: The hue the map wears (identity only; controls stay the accent).
HUE = "cyan"
#: A confirmed Organise preview's fingerprint: a sha1, 40 hex digits.
_FINGERPRINT = re.compile(r"^[0-9a-f]{40}$")
#: The longest Browser search the map may ask for.
_MAX_QUERY = 600


def build_study_path_html(*, dark: bool, path: str = "") -> str:
    """The complete map page, on Omnia's tokens, with the kit's side drawer and flow.

    ``path``: the bundle whose own path it draws (``""``: the default path), for the words
    the page says before any map arrives.
    """
    drawer_css, drawer_js = side_drawer()
    flow_css, flow_js = flow_graph()
    own = f"window.studyPathBundle = {json.dumps(path)};"
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=HUE,
        css=with_tokens(
            "\n".join([drawer_css, flow_css, read_asset(__file__, "web", "page.css")])
        ),
        js=with_i18n(
            with_sender(
                "\n".join(
                    [own, drawer_js, flow_js, read_asset(__file__, "web", "page.js")]
                )
            )
        ),
    )


class StudyPathPage(EmbeddedPage):
    """The map of one path, redrawn after every sweep.

    Args:
        host: Where the page is drawn: each sweep's map is pushed into it.
        path: The bundle whose own path it draws; ``""``: the default path.
    """

    def __init__(self, host: FrameHost, *, path: str = "") -> None:
        self._host = host
        self._path = path
        self._listener = f"{StudyPathService.LISTENERS}{id(self)}"
        services.provide(self._listener, self._push)

    def html(self) -> str:
        """The page's shell; the map arrives once it asks (``refresh``)."""
        from aqt.theme import theme_manager

        return build_study_path_html(dark=theme_manager.night_mode, path=self._path)

    def ops(self) -> Mapping[str, PageOp]:
        """The map's own requests, each checked before it reaches the feature."""
        return {
            "refresh": self._refresh,
            "steps": self._steps,
            "organise_preview": self._organise_preview,
            "organise_apply": self._organise_apply,
            "open_browser": self._open_browser,
        }

    def close(self) -> None:
        """The page is gone: stop listening."""
        services.revoke(self._listener)

    # --- pushes ------------------------------------------------------------------------
    def _push(self, payload: Mapping[str, Any]) -> None:
        """Draw a pushed map: this page's path's, or one naming no path (switched off)."""
        if payload.get("path", self._path) != self._path:
            return
        self._call("update", payload)

    def _which(self) -> dict[str, str]:
        """How a call to the feature names this page's path: the default one goes unnamed."""
        return {"path": self._path} if self._path else {}

    def _call(self, name: str, payload: Mapping[str, Any]) -> None:
        self._host.eval_js(
            f"window.studyPath && window.studyPath.{name}("
            f"{json.dumps(dict(payload), default=str)})"
        )

    # --- ops ---------------------------------------------------------------------------
    def _refresh(self, data: dict[str, Any]) -> dict[str, Any]:
        """The map as it stands (a sweep first when ``recheck``); off when not running."""
        service = StudyPathService.running()
        if service is None:
            return {"state": "off", "fsrs": True}
        if data.get("recheck"):
            service.recheck()
        report = service.last_report(**self._which())
        return report.payload() if report is not None else {"state": "loading"}

    def _steps(self, data: dict[str, Any]) -> dict[str, Any]:
        """A topic's drawer, for a topic of the last map only."""
        key = data.get("topic")
        service = StudyPathService.running()
        report = service.last_report(**self._which()) if service is not None else None
        if not isinstance(key, str) or report is None or not report.knows(key):
            return {
                "error": t(
                    "That topic is not on the map any more; it was drawn again.",
                    "Chủ đề này không còn trên bản đồ; bản đồ đã được vẽ lại.",
                )
            }
        drawer = report.steps(key)
        return drawer if drawer is not None else {}

    def _organise_preview(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The dry run, read off the main thread and pushed (``organised``) when ready."""
        service = StudyPathService.running()
        if service is None:
            return _off()
        service.preview_organise(
            lambda preview: self._call("organised", preview), **self._which()
        )
        return {"pending": True}

    def _organise_apply(self, data: dict[str, Any]) -> dict[str, Any]:
        """Move the cards the confirmed preview listed (its fingerprint), then push ``moved``."""
        fingerprint = data.get("fingerprint")
        if not isinstance(fingerprint, str) or not _FINGERPRINT.match(fingerprint):
            return {
                "error": t(
                    "Preview the moves again before moving.",
                    "Hãy xem trước các thay đổi lần nữa trước khi chuyển.",
                )
            }
        service = StudyPathService.running()
        if service is None:
            return _off()
        service.apply_organise(
            fingerprint, lambda result: self._call("moved", result), **self._which()
        )
        return {"pending": True}

    @staticmethod
    def _open_browser(data: dict[str, Any]) -> dict[str, Any]:
        """Open Browse on a search the map offered (read-only)."""
        query = data.get("query")
        if not isinstance(query, str) or not query.strip() or len(query) > _MAX_QUERY:
            return {"error": t("Nothing to show.", "Không có gì để hiện.")}
        anki_compat.open_browser(query)
        return {"ok": True}


def _off() -> dict[str, Any]:
    """What an op that needs the running feature answers while it is off."""
    return {
        "error": t(
            "Study Path is off: turn it on for a note type first.",
            "Study Path đang tắt: hãy bật nó cho một note type trước.",
        )
    }
