"""``contract``: the vendored client's package is named in ONE module, so its move to
``omnia_infer.client`` (omnia-infer 0.7) is one edit."""

from __future__ import annotations

import ast

from tests.conftest import REPO_ROOT

_CLIENT = "omnia_infer"
_CONTRACT = (
    REPO_ROOT
    / "src"
    / "omnia"
    / "core"
    / "intelligence"
    / "providers"
    / "infer"
    / "contract.py"
)


def _imports_the_client(path) -> bool:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and (node.module or "").split(".")[0] == _CLIENT
        ):
            return True
        if isinstance(node, ast.Import) and any(
            alias.name.split(".")[0] == _CLIENT for alias in node.names
        ):
            return True
    return False


def test_only_the_contract_imports_the_client_package():
    roots = [REPO_ROOT / "src" / "omnia", REPO_ROOT / "scripts", REPO_ROOT / "tests"]
    offenders = [
        str(path.relative_to(REPO_ROOT))
        for root in roots
        for path in root.rglob("*.py")
        if path != _CONTRACT and _imports_the_client(path)
    ]

    assert offenders == []


def test_the_contract_carries_every_name_omnia_uses():
    from omnia.core.intelligence.providers.infer import contract

    assert set(contract.__all__) >= {"AdminClient", "InferClient", "InferError", "Job"}
    assert all(hasattr(contract, name) for name in contract.__all__)
