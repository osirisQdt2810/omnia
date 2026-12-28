"""Anki's Tools menu: what Omnia puts there, and that each entry says whose it is.

The menu is shared with Anki and every other add-on, so Omnia keeps to three entries: its settings
window, Auto Flip's pause, and Add a Film. A feature with more to offer has shortcuts
(``add_tools_menu_action(..., listed=False)``) or its own pane.
"""

from __future__ import annotations

import ast

from omnia.core.system import anki_compat
from tests.conftest import SRC_ROOT

_ADDS = "add_tools_menu_action"


def _listed() -> dict[str, ast.Call]:
    """The calls that put an entry in the menu, by the file each is in."""
    found = {}
    for path in (SRC_ROOT / "omnia").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if _ADDS not in text or path.parent.name == "anki_compat":
            continue
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Call) and ast.unparse(node.func).endswith(_ADDS):
                kept = [k for k in node.keywords if k.arg == "listed"]
                if not kept or ast.literal_eval(kept[0].value):
                    found[path.relative_to(SRC_ROOT / "omnia").as_posix()] = node
    return found


class TestTheToolsMenu:
    def test_two_features_have_an_entry_beside_omnias_own(self):
        assert set(_listed()) == {
            "plugins/reviewing/auto_flip/reviewer/controls.py",
            "plugins/samples/sample/movie_listening/add_film/making/service.py",
        }

    def test_nothing_else_reaches_for_the_menu(self):
        inside = {
            path.relative_to(SRC_ROOT / "omnia").as_posix()
            for path in (SRC_ROOT / "omnia").rglob("*.py")
            if "menuTools" in path.read_text(encoding="utf-8")
        }

        assert inside == {"__init__.py", "core/system/anki_compat/ui.py"}
        assert callable(getattr(anki_compat, _ADDS))

    def test_each_says_whose_it_is_in_both_languages(self):
        from omnia.plugins.reviewing.auto_flip.reviewer.controls import (
            TOOLS_ACTION_LABEL,
        )
        from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
            MENU,
        )

        assert TOOLS_ACTION_LABEL.startswith("Omnia · ")
        assert MENU.startswith("Omnia · ") and MENU.vi.startswith("Omnia · ")
