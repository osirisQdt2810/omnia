"""omnia-infer's declaration: the v1.5.0 pin and the serve command the manager can fill."""

from __future__ import annotations

from omnia.core.system.native_runtimes.omnia_infer.spec import PACKAGE, SPEC, VERSION
from omnia.core.system.native_runtimes.venvs import VenvManager


class TestThePin:
    def test_it_is_the_pinned_omnia_infer_with_no_extra_and_a_digest(self):
        assert VERSION == "1.5.0"
        # The whole URL: a moved owner or repository must fail here, not at install.
        assert PACKAGE == (
            "omnia-infer @ https://github.com/osirisQdt2810/omnia-infer/archive/v1.5.0.zip"
            "#sha256=0cb7239d9045626edf1ed61f2cbf5a624f642060ced1b603039b78f431ed7e45"
        )


class TestTheServeCommand:
    def test_every_placeholder_is_one_the_manager_fills(self):
        filled = VenvManager._substitute(
            SPEC.server_argv,
            {
                "{python}": "py",
                "{bin}": "bin",
                "{home}": "home",
                "{host}": "127.0.0.1",
                "{port}": "8771",
                # The runtime's own extra (OmniaInferRuntime): the add-on's user_files/models.
                "{models}": "weights",
            },
        )

        assert filled[:4] == ["py", "-m", "omnia_infer", "serve"]
        assert filled[filled.index("--models-dir") + 1] == "weights"

    def test_the_home_carries_the_mode_and_stdin_ends_it(self):
        assert "--mode" not in SPEC.server_argv
        assert SPEC.server_argv[-1] == "--exit-with-stdin"
