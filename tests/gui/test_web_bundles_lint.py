"""`no-undef` over the assembled page bundles.

There are ~4k lines of JavaScript behind the settings, Smart Notes and Settings dialogs, and until this
they had no linter at all. The bug that prompted it: a refactor removed a `const` and left one
of its two readers behind, so the gen-order animation threw a `ReferenceError` inside the
timeout callback — before the line that reschedules it. The animation stopped dead on the
first field for every user, Play stayed disabled, and nothing in the suite noticed, because
reading an undeclared identifier is perfectly valid syntax.

The check runs over the ASSEMBLED bundle, not the pieces. The Smart Notes page is eleven files
concatenated into one IIFE in a fixed order, so linting them separately reports every
cross-piece reference as undefined — hundreds of them, all fine. Assembled the way the page
assembles it, the only undefined names left are the page's real globals, listed below.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.gui import (  # noqa: F401  (three bundles come with their Qt windows)
    aqt_stubs,
)

#: Names the host supplies rather than the bundle: Anki's webview bridge, and the note-type
#: list the page bakes in. Anything else undefined is a bug, which is the point.
PAGE_GLOBALS = ("pycmd", "SN_TYPES")

#: Browser globals the bundles legitimately use. Not `eslint-config-*`'s browser preset: this
#: is a QtWebEngine view, the list is short, and an explicit one says which host APIs the page
#: is allowed to assume.
BROWSER_GLOBALS = [
    "window",
    "document",
    "console",
    "navigator",
    "location",
    "alert",
    "confirm",
    "setTimeout",
    "clearTimeout",
    "setInterval",
    "clearInterval",
    "requestAnimationFrame",
    "getComputedStyle",
    "MutationObserver",
    "ResizeObserver",
    "Event",
    "URL",
    "Blob",
    "FileReader",
    "DOMParser",
    "XMLHttpRequest",
    "fetch",
    "Image",
]


def _bundles() -> dict[str, str]:
    """Each page's JavaScript, assembled exactly as the page builder assembles it.

    Through :func:`~omnia.gui.shell.kit.assets.with_i18n`, as every builder does: that is what declares the
    global ``t()`` the pages call, so a page linted without it would report every translated
    string as an undefined name.
    """
    import omnia.gui
    import omnia.gui.grading.answer_grading.stats_injector as ta_stats
    import omnia.gui.intelligence.settings.document as ai_html
    import omnia.gui.intelligence.smart_notes.document as sn_html
    import omnia.gui.shell.settings.document as settings_html
    from omnia.gui.reviewing.memory_stage import page as memory_stages
    from omnia.gui.samples.sample.dictation_notebook.add_tapes.look import notebook
    from omnia.gui.samples.sample.movie_listening.add_film.shelf.window import (
        shelf_look,
    )
    from omnia.gui.samples.sample.movie_listening.add_film.window import add_film_look
    from omnia.gui.samples.sample.movie_listening.quiz.completing import completing_look
    from omnia.gui.shell.assistant.document import AssistantDocument
    from omnia.gui.shell.kit.assets import (
        info_marker,
        read_asset,
        with_i18n,
        with_sender,
    )
    from omnia.gui.shell.kit.maker.document import maker_script

    # By path: these packages import their Qt windows on import, which the stubs lack.
    gui = Path(omnia.gui.__file__).parent
    sync_html = str(gui / "shell" / "sync" / "document.py")
    offer_html = str(gui / "shell" / "sync" / "offer" / "document.py")
    cultivation_html = str(gui / "progress" / "cultivation" / "page.py")

    return {
        "smart_notes.js": with_i18n(sn_html.page_script()),
        # With every feature's preview inside it, as the page builder assembles it.
        "settings.js": with_i18n(settings_html.page_script()),
        # Its helpers are copies of the Smart Notes page's; a helper left uncopied is exactly
        # the undefined name this check exists to catch.
        # With the shared word drawing (gui/shell/kit/web/speech-words.js) its playground calls.
        "ai_settings.js": with_i18n(ai_html.page_script()),
        "sync.js": with_i18n(read_asset(sync_html, "web", "page.js")),
        "offer.js": with_i18n(with_sender(read_asset(offer_html, "web", "page.js"))),
        "assistant.js": with_i18n(
            AssistantDocument.script(
                {"thread": [], "pending": None, "share": True, "suggestions": []}
            )
        ),
        # With the kit's note type list, its row buttons and Copy to, the rule editor and the
        # saving as it changes.
        "memory_stages.js": memory_stages.document_script(),
        # With the shared ⓘ (gui/shell/kit/web/info-marker.js) its settings carry.
        "cultivation.js": with_i18n(
            with_sender(
                info_marker()[1] + "\n" + read_asset(cultivation_html, "web", "page.js")
            )
        ),
        # The windows that make notes, each with the frame they share.
        **{
            name: with_i18n(with_sender(maker_script(look.js)))
            for name, look in (
                ("add_film.js", add_film_look()),
                ("my_films.js", shelf_look()),
                ("complete_scenes.js", completing_look()),
                ("add_tapes.js", notebook()),
            )
        },
        # Evaluated into Anki's Statistics screen, scoped in a function of its own.
        "answer_grading_stats.js": ta_stats._scoped(
            with_i18n(
                ta_stats.StatsInjector(
                    Path(ta_stats.__file__).parent / "web"
                )._read_js(),
                page=False,
            )
        ),
    }


def _lint(tmp_path, bundles: dict[str, str]) -> list[dict]:
    """Run eslint's `no-undef` over `bundles`; return its messages."""
    globals_map = {name: "readonly" for name in (*BROWSER_GLOBALS, *PAGE_GLOBALS)}
    (tmp_path / "eslint.config.mjs").write_text(
        "export default [{files: ['**/*.js'], languageOptions: "
        "{ecmaVersion: 2020, sourceType: 'script', globals: " + json.dumps(globals_map)
        # `id-denylist` on `t`: a local `t` (a loop variable, a temp) silently shadows the
        # global `t()` from web/i18n.js, and every pair inside its scope then throws or
        # returns nonsense. i18n.js's own declaration is the one exempted line.
        + "}, rules: {'no-undef': 'error', 'id-denylist': ['error', 't']}}];",
        encoding="utf-8",
    )
    for name, source in bundles.items():
        # Explicit: Windows writes in the locale codec by default and the bundles are full of
        # arrows and check marks, so the check died on cp1252 before eslint saw a byte — which
        # is what the Windows leg reported the first time this ran.
        (tmp_path / name).write_text(source, encoding="utf-8")
    try:
        result = _run(tmp_path, bundles)
    except OSError as exc:
        # On Windows `npx` is a `.cmd`, which CreateProcess will not launch directly. Rather
        # than shelling out (and quoting paths by hand), the check runs where it can: the
        # Linux leg of the matrix is the gate, and this is JavaScript — nothing about the
        # result is platform-specific.
        pytest.skip(f"cannot launch npx here: {exc}")
    if not result.stdout.strip():
        pytest.skip(f"eslint unavailable (no network for npx?): {result.stderr[:300]}")
    return [
        {"file": os.path.basename(entry["filePath"]), **message}
        for entry in json.loads(result.stdout)
        for message in entry["messages"]
    ]


def _run(tmp_path, bundles: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            # Resolved, not the bare name: on Windows `npx` is a `.cmd` shim and subprocess
            # does not go through the shell to find it.
            shutil.which("npx") or "npx",
            "--yes",
            "eslint@9",
            "--no-config-lookup",
            "-c",
            "eslint.config.mjs",
            "-f",
            "json",
            *bundles,
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
    )


@pytest.mark.skipif(
    shutil.which("npx") is None,
    reason="needs node/npx; CI runners all ship it, a contributor's box may not",
)
class TestNothingReadsAnIdentifierThatWasNeverDeclared:
    def test_the_bundles_are_clean(self, tmp_path):
        messages = _lint(tmp_path, _bundles())

        assert not messages, "\n".join(
            f"{m['file']}:{m['line']} {m['message']}" for m in messages
        )

    def test_the_check_is_actually_running(self, tmp_path):
        """A lint that silently lints nothing is worse than no lint.

        It is also the failure mode this file is one step away from: assembled wrongly, or
        pointed at the pieces, eslint reports either everything or nothing.
        """
        bundles = _bundles()
        bundles[
            "smart_notes.js"
        ] += "\nfunction sanity() { return aNameNobodyDeclared; }\n"

        messages = _lint(tmp_path, bundles)

        assert [m["ruleId"] for m in messages] == ["no-undef"]
        assert "aNameNobodyDeclared" in messages[0]["message"]

    def test_a_cross_piece_reference_is_not_reported(self, tmp_path):
        """The pieces are one IIFE, so `send` in 11-transfer resolves to `01-bridge`'s.

        Linting them separately would report hundreds of those. This asserts the assembly is
        what gets linted, which is the whole reason the check is usable at all.
        """
        messages = _lint(tmp_path, _bundles())

        assert not [m for m in messages if "'send'" in m["message"]]

    def test_a_local_t_shadowing_the_translator_is_reported(self, tmp_path):
        """A loop variable named `t` would hide the global `t()` from web/i18n.js."""
        bundles = _bundles()
        bundles["settings.js"] += (
            "\nfunction shadow(items) { items.forEach(function (t) { t(); });"
            ' return t("Save", "Lưu"); }\n'
        )

        messages = _lint(tmp_path, bundles)

        assert [m["ruleId"] for m in messages] == ["id-denylist"]
