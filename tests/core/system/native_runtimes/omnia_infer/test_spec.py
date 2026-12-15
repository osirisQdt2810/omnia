"""omnia-infer's declaration: the v1.1.3 pin and the serve command the manager can fill."""

from __future__ import annotations

from omnia.core.system.native_runtimes.omnia_infer.spec import PACKAGE, SPEC, VERSION
from omnia.core.system.native_runtimes.venvs import VenvManager


class TestThePin:
    def test_it_is_the_pinned_omnia_infer_with_no_extra_and_a_digest(self):
        assert VERSION == "1.1.3"
        assert PACKAGE.startswith("omnia-infer @ https://github.com/")
        assert "[stt]" not in PACKAGE
        assert PACKAGE.endswith(
            "/omnia-infer/archive/v1.1.3.zip"
            "#sha256=bf533a5b99ccecfe4bae36e660ff2aaa6fd9525b2f26d972c9ef411a9b17b9a4"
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
