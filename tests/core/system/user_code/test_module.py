"""A checked source executed as a fresh module of its own."""

from __future__ import annotations

import sys

import pytest

from omnia.core.system.user_code import UserModule


class TestTheModule:
    def test_runs_registered_under_its_name(self):
        module = UserModule.execute(
            "import sys\nSEEN = __name__ in sys.modules\nX = 2\n",
            "omnia_test_user_module",
            "<test>",
        )
        assert module.X == 2 and module.SEEN and module.__file__ == "<test>"
        UserModule.forget("omnia_test_user_module")
        assert "omnia_test_user_module" not in sys.modules

    def test_what_the_code_raises_raises(self):
        with pytest.raises(ZeroDivisionError):
            UserModule.execute("1 / 0\n", "omnia_test_user_module_2", "<test>")
        UserModule.forget("omnia_test_user_module_2")
