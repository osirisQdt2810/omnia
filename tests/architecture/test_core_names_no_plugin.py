"""Core never names a feature: no ``omnia.plugins.<…>`` path in its source, even as text.

The coupling rule (``core/* never imports plugins/*``) is about more than imports: a seam does
not know which features use it, so a docstring, a message or a constant in ``core/`` that names a
plugin's module couples it all the same. Stating the rule itself ("never imports
``omnia.plugins``") is fine; naming a module under it is not.
"""

from __future__ import annotations

import re

from tests.conftest import SRC_ROOT

_CORE = SRC_ROOT / "omnia" / "core"
_NAMED = re.compile(r"omnia\.plugins\.[A-Za-z_]")


def test_no_core_source_names_a_plugin_module():
    named = [
        f"{path.relative_to(_CORE)}:{number}"
        for path in sorted(_CORE.rglob("*.py"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if _NAMED.search(line)
    ]

    assert named == [], f"core names a plugin module: {named}"
