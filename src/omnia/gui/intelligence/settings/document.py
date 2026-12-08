"""Pure builders for the AI settings window: its page, and the native-runtime decisions.

The AI settings dialog (``dialog.py``) is thin Qt/webview glue; this module holds what can be
decided without Qt — the page assembled from the sibling ``web/`` folder, the native-runtime
panel's payload and the install/uninstall routing — so all of it unit-tests headless.
Everything is inlined into one document (no external <link>/<script src>) because the host
:class:`~omnia.gui.shell.kit.web_dialog.WebDialog` applies a strict CSP.

The page talks back through the WebDialog bridge with the ``ai_settings`` envelope; the ops are
the controllers' (``controllers/``, merged by ``page.AiSettingsPage``). Results
computed off the Qt thread come back through the ``window.__sn*`` hooks, named for the Smart
Notes page this code was moved out of.

This module imports nothing from ``aqt``/``anki``.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.intelligence.providers.hub.views.catalog import catalog_payload
from omnia.core.language.i18n import Text, t, tr
from omnia.gui.shell.kit.assets import (
    info_marker,
    model_list,
    model_source,
    pronunciation_panel,
    read_asset,
    read_assets,
    script_safe,
    speech_words,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.settings.page.entries import AI_SETTINGS
from omnia.gui.shell.settings.page.markup import icon_svg

if TYPE_CHECKING:
    from pathlib import Path


#: The subtabs, in display order. ``tab`` is one of these; anything else opens the first.
#: ``stt`` is the Speech recognition default. A feature's own model is chosen in its own pane
#: (its Model section), not here.
TABS = ("text", "image", "sound", "stt", "keys", "runtimes")

# The page script is split into cohesive pieces under ``web/``; they are concatenated in this
# exact order (a single IIFE opened by the first and closed by the last).
_PAGE_JS_PARTS = [
    "01-bridge.js",
    "02-account.js",
    "02-speech-test.js",
    "03-keys.js",
    "04-runtimes.js",
    "04-omnia-infer.js",
    "04-model-library.js",
    "05-installed-models.js",
    "06-init.js",
]

#: A Native-runtimes section's heading, where its id is not already the word to show (``tts``
#: and ``stt`` read as themselves).
_SECTION_TITLES = {"audio": Text("Audio", "Âm thanh")}

#: A runtime switch's failure messages, ``(with the error, generic)``, per direction.
_INSTALL = (
    Text("Install failed: {error}", "Không cài được: {error}"),
    Text("Install failed — see logs.", "Không cài được — xem log."),
)
_UNINSTALL = (
    Text("Uninstall failed: {error}", "Không gỡ được: {error}"),
    Text("Uninstall failed — see logs.", "Không gỡ được — xem log."),
)


def page_script() -> str:
    """The page's script as it runs: the shared drawings, then the parts in order.

    The shared sender (:func:`~omnia.gui.shell.kit.assets.with_sender`), then the shared word drawing,
    the two-source model picker and the Pronunciation check's panel, for the speech playground,
    the model list of an endpoint card's rows, and the ⓘ a Keys row's name carries. Without the interface language:
    :func:`build_ai_settings_html` (and the bundle lint) wrap it with
    :func:`~omnia.gui.shell.kit.assets.with_i18n`.
    """
    shared = [
        speech_words()[1],
        model_source()[1],
        model_list()[1],
        pronunciation_panel()[1],
        info_marker()[1],
    ]
    return with_sender(
        "\n".join([*shared, read_assets(__file__, "web", names=_PAGE_JS_PARTS)])
    )


def build_ai_settings_html(
    *,
    dark: bool,
    catalog: dict[str, object] | None = None,
    tab: str = "",
    account: dict[str, object] | None = None,
) -> str:
    """Build the full AI settings page, opened on ``tab``.

    Args:
        dark: Render the dark palette (Anki night mode) when True, else the light palette.
        catalog: The provider/model/voice catalog (``window.__SN_CATALOG``) the pickers read.
            Defaults to the plain
            :func:`~omnia.core.intelligence.providers.hub.views.catalog.catalog_payload`; the dialog passes the
            user's own endpoints and configured models in.
        tab: The subtab to open on (see :data:`TABS`). A link that names a subtab this build
            does not have opens Text rather than an empty window.
        account: The ``account_data`` reply (usage tables, defaults, Auto-detect map), baked
            into ``window.__AI_ACCOUNT`` so the first paint needs no ``pycmd`` round trip —
            Anki's bridge connects only after the page's first script has run. ``None`` makes
            the page ask for it instead.

    Returns:
        A complete, self-contained HTML document string.
    """
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        # The window wears the icon and hue its sidebar entry does (gui/shell/settings/page).
        hue=AI_SETTINGS.hue,
        icon=icon_svg(AI_SETTINGS.icon),
        css=with_tokens(
            "\n".join(
                [
                    read_asset(__file__, "web", "page.css"),
                    speech_words()[0],
                    model_source()[0],
                    model_list()[0],
                    pronunciation_panel()[0],
                    info_marker()[0],
                ]
            )
        ),
        catalog_json=script_safe(
            json.dumps(catalog if catalog is not None else catalog_payload())
        ),
        tab_json=json.dumps(tab if tab in TABS else TABS[0]),
        account_json=script_safe(json.dumps(account)) if account else "null",
        js=with_i18n(page_script()),
    )


def _is_installed(runtime: Any) -> bool:
    """Whether ``runtime`` (a lookup's answer, None for a name it does not know) is installed."""
    return runtime is not None and bool(runtime.is_installed())


def native_runtimes_payload(
    lookup: Optional[Callable[[str], Any]] = None,
) -> dict[str, Any]:
    """Build the "Native runtimes" panel data, grouped by section.

    Walks the native-runtime registry (grouped by section) and, for each runtime, reports its
    identity, download-size hint, and whether it is installed. A runtime with a row of its own
    (``own_row``, omnia-infer: its row is ``04-omnia-infer.js``) is left out, and so is a
    section that leaves empty. Pure: the runtimes are looked up through ``lookup``, so it
    unit-tests with runtimes over a fake manager, no venv/pip/network.

    Args:
        lookup: ``name`` → the runtime instance; the registry's
            :func:`~omnia.core.system.native_runtimes.native_runtime` by default.

    Returns:
        ``{"sections": [{"section": str, "title": str, "runtimes": [{name, label, size_hint,
        section, installed}, ...]}, ...]}`` in the registry's deterministic section/name order,
        its words in Omnia's current language.
    """
    from omnia.core.system.native_runtimes import (
        native_runtime,
        native_runtimes_by_section,
    )

    lookup = lookup or native_runtime
    sections: list[dict[str, Any]] = []
    for section, classes in native_runtimes_by_section().items():
        shown = [cls for cls in classes if not cls.own_row]
        if not shown:
            continue
        sections.append(
            {
                "section": section,
                "title": tr(_SECTION_TITLES.get(section, section)),
                "runtimes": [
                    {
                        "name": cls.name,
                        "label": tr(cls.label),
                        "size_hint": tr(cls.size_hint),
                        "section": cls.section,
                        "installed": _is_installed(lookup(cls.name)),
                    }
                    for cls in shown
                ],
            }
        )
    return {"sections": sections}


def set_native_runtime(
    name: str,
    enabled: bool,
    *,
    run_async: Callable[
        [
            Callable[[], Any],
            Callable[[Any], None],
            Callable[[Exception], None],
            Text,
        ],
        None,
    ],
    push_progress: Callable[[str, str], None],
    push_done: Callable[[str, bool, str, str], None],
    lookup: Optional[Callable[[str], Any]] = None,
) -> None:
    """Route an install (enabled) / uninstall (disabled) toggle for one native runtime.

    Pure decision logic for ``set_native_runtime``, with its Anki-touching collaborators
    injected so it unit-tests headless (runtimes over a fake manager + a synchronous
    ``run_async``). Both directions run off the Qt main thread and report through ``push_done``;
    the row updates through the pushes, never a return value:

    * Unknown ``name``, or a runtime with a row of its own → push a done-error.
    * ``enabled`` → the runtime's ``install`` (slow: venv + pip), forwarding progress lines
      via ``push_progress``.
    * not ``enabled`` → the runtime's ``uninstall``. Stopping what runs in it and deleting its
      venv can take seconds on Windows (it waits for processes to end and for their files to
      unlock), and what it could not delete becomes the row's notice.

    Args:
        name: The runtime name from the page.
        enabled: True to install, False to uninstall.
        run_async: ``(op, on_success, on_failure, label)`` runs ``op`` off-thread, then
            ``on_success(result)`` / ``on_failure(exc)`` on the main thread. The dialog backs
            this with ``anki_compat.run_in_background``.
        push_progress: ``(name, message)`` → a progress line for the row.
        push_done: ``(name, installed, error, notice)`` → the final outcome for the row.
        lookup: ``name`` → the runtime instance; the registry's by default.
    """
    from omnia.core.system.native_runtimes import native_runtime
    from omnia.core.system.native_runtimes.folder_remover import FolderRemover
    from omnia.core.system.native_runtimes.managed import VenvRuntime

    runtime = (lookup or native_runtime)(name)
    if not isinstance(runtime, VenvRuntime) or runtime.own_row:
        push_done(name, False, t("Unknown runtime.", "Không có runtime này."), "")
        return

    if not enabled:

        def uninstalled(left: list[Path]) -> None:
            notice = FolderRemover.notice(left, runtime.venv_dir()) if left else ""
            push_done(name, False, "", tr(notice))

        run_async(
            runtime.uninstall,
            uninstalled,
            # Whatever failed, the row shows what is on disk now.
            lambda exc: push_done(
                name, runtime.is_installed(), _native_error(exc, _UNINSTALL), ""
            ),
            Text("Omnia: removing native runtime…", "Omnia: đang gỡ runtime cục bộ…"),
        )
        return

    def op() -> None:
        runtime.install(on_progress=lambda msg: push_progress(name, msg))

    run_async(
        op,
        lambda _none: push_done(name, True, "", ""),
        lambda exc: push_done(name, False, _native_error(exc, _INSTALL), ""),
        Text("Omnia: installing native runtime…", "Omnia: đang cài runtime cục bộ…"),
    )


def _native_error(exc: Exception, failed: tuple[Text, Text]) -> str:
    """A short user-facing message for a native-runtime install or uninstall failure.

    A :class:`ProviderError` already carries an actionable message (e.g. "no host Python …"),
    so it is shown verbatim, in Omnia's language; anything else is generic.

    Args:
        exc: What the operation raised.
        failed: The operation's ``(with the error, generic)`` messages, :data:`_INSTALL` or
            :data:`_UNINSTALL`.
    """
    from omnia.core.intelligence.providers.errors import ProviderError

    with_error, generic = failed
    if isinstance(exc, ProviderError):
        return tr(with_error.format(error=exc))
    return tr(generic)
