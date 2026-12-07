"""Once no model runs inside Omnia (ADR-071/ADR-073), "builtin vs remote" means nothing.

A provider is shown by its own name, with a quiet kind hint — never the ``builtin::``/
``remote::`` source prefix, and never a ``locality`` concept. This guards the whole switch-over:
any of the three tokens reappearing in the add-on's source or the in-app guides is the old design
creeping back in, in code or in words a learner would read.
"""

from __future__ import annotations

from pathlib import Path

from tests.conftest import REPO_ROOT, SRC_ROOT

#: The retired tokens, checked verbatim (substring, not a whole-word regex): ``builtin::``/
#: ``remote::`` are the old source-prefix markers, and ``locality`` is the attribute/concept
#: that produced them.
_RETIRED = ("builtin::", "remote::", "locality")

#: File types a learner-facing guide or a shipped source file is written in.
_SUFFIXES = (".py", ".js", ".css", ".html", ".md")


def _offenders(root: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in _SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8")
        hits = [token for token in _RETIRED if token in text]
        if hits:
            found[str(path.relative_to(REPO_ROOT))] = hits
    return found


class TestNoLocality:
    def test_src_omnia_names_no_builtin_remote_or_locality(self):
        found = _offenders(SRC_ROOT / "omnia")
        assert found == {}, (
            "ADR-073: a provider is shown by its own name, never builtin::/remote:: or a "
            f"locality concept: {found}"
        )

    def test_the_guides_name_no_builtin_remote_or_locality(self):
        found = _offenders(REPO_ROOT / "docs" / "guidance")
        assert found == {}, (
            "the in-app guides must not teach the retired builtin::/remote::/locality design: "
            f"{found}"
        )
