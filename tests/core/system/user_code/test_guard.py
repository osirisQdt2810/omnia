"""What a learner's Python may import and call, read without running it."""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import Text
from omnia.core.system.user_code import CodeGuard, UserCodeError


class _Guard(CodeGuard):
    allowed = frozenset({"re", "omnia.core.language.notes"})
    who = Text("the rule", "quy tắc")


class TestTheGuard:
    def test_allowed_imports_pass(self):
        _Guard().check("import re\nfrom omnia.core.language.notes.text import x\n")

    @pytest.mark.parametrize(
        ("code", "said"),
        [
            ("import os\n", "may not import 'os'"),
            ("from . import x\n", "relative import"),
            ("eval('1')\n", "may not call eval()"),
            ("x = (\n", "syntax error on line 1"),
        ],
    )
    def test_refusals_name_the_code(self, code, said):
        with pytest.raises(UserCodeError, match=said) as raised:
            _Guard().check(code)
        assert str(raised.value).startswith("the rule")

    def test_a_subclass_raises_its_own_error(self):
        class _Error(Exception):
            pass

        class _Mine(_Guard):
            error = _Error

        with pytest.raises(_Error):
            _Mine().check("import os\n")
