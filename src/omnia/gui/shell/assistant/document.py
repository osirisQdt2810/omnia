"""The Assistant's page: its document, assembled from ``web/`` (pure, tests headless).

One self-contained document (the host webview's CSP allows nothing external): the template,
Omnia's tokens and the shared sheets (guide tabs, model picker, Model section) before the page's
own, and one script — the interface language (``with_i18n``), the shared sender
(``with_sender``), the shared guide tabs renderer, model picker and Model section, the session's
state baked in, then the page's pieces as one IIFE.
"""

from __future__ import annotations

import json
from typing import Any, ClassVar

from omnia.gui.shell.guides.tabs import GuideTabs
from omnia.gui.shell.kit.assets import (
    feature_models,
    model_source,
    read_asset,
    read_assets,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)


class AssistantDocument:
    """Builds the page (see the module docstring)."""

    #: The page script's pieces, in load order: one IIFE, opened by the first, closed by the last.
    PARTS: ClassVar[list[str]] = [
        "01-thread.js",
        "02-composer.js",
        "03-reader.js",
        "03-models.js",
        "03-conversations.js",
        "03-history.js",
        "03-quick-asks.js",
        "04-init.js",
    ]

    @classmethod
    def script(cls, state: dict[str, Any]) -> str:
        """The page's script, without the language (``with_i18n`` adds it)."""
        baked = f"window.__ASSISTANT = {script_safe(json.dumps(state))};\n"
        return with_sender(
            "\n".join(
                [
                    GuideTabs.script(),
                    model_source()[1],
                    feature_models()[1],
                    baked + read_assets(__file__, "web", names=cls.PARTS),
                ]
            )
        )

    @classmethod
    def document(cls, state: dict[str, Any], *, dark: bool) -> str:
        """The whole page, in Omnia's current language.

        Args:
            state: What the page opens on (``AssistantSession.state()``).
            dark: Anki's night mode.
        """
        return read_asset(__file__, "web", "page.html").format(
            theme_class="omnia-dark" if dark else "omnia-light",
            css=with_tokens(
                "\n".join(
                    [
                        GuideTabs.css(),
                        model_source()[0],
                        feature_models()[0],
                        read_asset(__file__, "web", "page.css"),
                    ]
                )
            ),
            js=with_i18n(cls.script(state)),
        )
