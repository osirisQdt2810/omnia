"""The ``core`` root holds the plugin framework and nothing else.

``manager`` (the lifecycle), ``plugin`` (the contract) and ``registry`` (the ``@register``
decorator) are the framework every feature sits on. Everything else in ``core`` lives in a
subpackage named after its responsibility (``i18n``, ``services``, ``anki_compat``,
``providers``, ``config``…), so a module dropped at the root is a module nobody placed. Adding
one here means editing :data:`CORE_ROOT_MODULES` and saying why in an ADR.
"""

from __future__ import annotations

from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT

#: The only modules ``omnia.core`` may hold directly (its ``__init__`` aside).
CORE_ROOT_MODULES = frozenset({"manager", "plugin", "registry"})


class TestCoreRoot:
    def test_the_core_root_holds_only_the_plugin_framework(self):
        tree = SourceTree(REPO_ROOT)
        core = tree.modules["omnia.core"]
        own = {module.name.rpartition(".")[2] for module in tree.own_modules(core)}

        assert own == CORE_ROOT_MODULES, (
            "place these in a core subpackage named after their responsibility: "
            f"{sorted(own - CORE_ROOT_MODULES)}; missing: "
            f"{sorted(CORE_ROOT_MODULES - own)}"
        )
