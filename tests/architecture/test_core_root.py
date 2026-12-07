"""The ``core`` root holds the plugin framework and six groups, nothing else.

``manager`` (the lifecycle), ``plugin`` (the contract) and ``registry`` (the ``@register``
decorator) are the framework every feature sits on. Everything else in ``core`` lives in one of
:data:`CORE_GROUPS`, each named for what its code is about, so a module or package dropped at the
root is one nobody placed. Changing either set means editing it here and saying why in an ADR.
"""

from __future__ import annotations

from tests.architecture import layout_ratchet
from tests.architecture.source_tree import SourceTree
from tests.conftest import REPO_ROOT

#: The only modules ``omnia.core`` may hold directly (its ``__init__`` aside).
CORE_ROOT_MODULES = frozenset({"manager", "plugin", "registry"})

#: The only packages ``omnia.core`` may hold directly.
CORE_GROUPS = frozenset(
    {"components", "language", "system", "intelligence", "reviewer", "sync"}
)


def group_offenders(tree: SourceTree) -> set[str]:
    """R1: packages at the core root that are not a group, and groups that are missing."""
    groups = {
        package.name.rpartition(".")[2]
        for package in tree.packages("omnia.core")
        if package.name.count(".") == 2
    }
    return {f"extra:{g}" for g in groups - CORE_GROUPS} | {
        f"missing:{g}" for g in CORE_GROUPS - groups
    }


class TestCoreRoot:
    def test_the_core_root_holds_only_the_plugin_framework(self):
        tree = SourceTree(REPO_ROOT)
        core = tree.modules["omnia.core"]
        own = {module.name.rpartition(".")[2] for module in tree.own_modules(core)}

        assert own == CORE_ROOT_MODULES, (
            "place these in a core group named after their responsibility: "
            f"{sorted(own - CORE_ROOT_MODULES)}; missing: "
            f"{sorted(CORE_ROOT_MODULES - own)}"
        )

    def test_the_core_root_holds_only_its_groups(self):
        layout_ratchet.check("R1", group_offenders(SourceTree(REPO_ROOT)))
