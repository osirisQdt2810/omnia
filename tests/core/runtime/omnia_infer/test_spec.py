"""omnia-infer's declaration: the v0.4.0 pin and the serve command the manager can fill."""

from __future__ import annotations

from omnia.core.runtime.native_runtime import NativeRuntimeManager
from omnia.core.runtime.omnia_infer.spec import PACKAGE, SPEC, VERSION


class TestThePin:
    def test_it_is_omnia_infer_041_with_speech_recognition_and_a_digest(self):
        assert VERSION == "0.4.1"
        assert PACKAGE.startswith("omnia-infer[stt] @ https://github.com/")
        assert "/omnia-infer/archive/v0.4.1.zip#sha256=17910456" in PACKAGE


class TestTheServeCommand:
    def test_every_placeholder_is_one_the_manager_fills(self):
        filled = NativeRuntimeManager._substitute(
            SPEC.server_argv,
            {
                "{python}": "py",
                "{bin}": "bin",
                "{home}": "home",
                "{host}": "127.0.0.1",
                "{port}": "8771",
            },
        )

        assert filled[:4] == ["py", "-m", "omnia_infer", "serve"]

    def test_the_home_carries_the_mode_and_stdin_ends_it(self):
        assert "--mode" not in SPEC.server_argv
        assert SPEC.server_argv[-1] == "--exit-with-stdin"
