"""What removing one model from one mode deletes (``RuntimeUsage``, ``RemovalPlan``).

Two machines pin the rules: a CUDA box, where ``faster_whisper`` serves Whisper on CPU and GPU
from the same files, and an Apple Silicon Mac, where Whisper's CPU runs on ``faster_whisper``
and its GPU on ``mlx_whisper`` (another engine, other files in the same model folder).
"""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import set_language, tr
from omnia.core.system.native_runtimes.omnia_infer.report import (
    RuntimeUsage,
    Variant,
)
from omnia.core.system.native_runtimes.omnia_infer.report.runtime_usage import (
    KEEP,
    MODE_ONLY,
    WHOLE,
)
from tests.core.system.native_runtimes.omnia_infer.report import samples


@pytest.fixture(autouse=True)
def _english():
    set_language("en")
    yield
    set_language("en")


def _v(model, mode, engine, installed=True, runtime=120, files=900):
    return Variant(
        model=model,
        name=model.replace("-", " ").title(),
        mode=mode,
        engine=engine,
        installed=installed,
        runtime_mib=runtime,
        files_mib=files,
    )


class TestCudaSharedFiles:
    """One engine, one set of files for both modes."""

    def test_removing_one_mode_keeps_the_files_and_drops_that_modes_record(self):
        usage = RuntimeUsage(
            [
                _v("whisper-small", "cpu", "faster_whisper"),
                _v("whisper-small", "gpu", "faster_whisper"),
            ]
        )

        plan = usage.plan("whisper-small", "gpu")

        assert plan is not None and plan.possible
        assert not plan.files and plan.runtime == MODE_ONLY
        assert (plan.part, plan.mode) == ("env", "gpu")
        assert not plan.leaves_model
        assert tr(plan.question()) == (
            "Its files stay: the CPU still uses them. Nothing is freed on disk."
        )

    def test_the_last_mode_takes_files_and_runtime_for_every_mode(self):
        usage = RuntimeUsage(
            [
                _v("whisper-small", "cpu", "faster_whisper", installed=False),
                _v("whisper-small", "gpu", "faster_whisper"),
            ]
        )

        plan = usage.plan("whisper-small", "gpu")

        assert plan is not None and plan.files and plan.runtime == WHOLE
        # Both modes resolve to the one engine: "" removes it for both.
        assert (plan.part, plan.mode) == ("all", "")
        assert plan.leaves_model and plan.freed_mib == 1020
        assert tr(plan.question()) == (
            "Frees 1.0 GB: the model 900 MB + its runtime 120 MB (no other installed "
            "model uses it)."
        )

    def test_a_runtime_another_model_uses_stays(self):
        usage = RuntimeUsage(
            [
                _v("whisper-small", "gpu", "faster_whisper"),
                _v("whisper-base", "gpu", "faster_whisper"),
            ]
        )

        plan = usage.plan("whisper-small", "gpu")

        assert plan is not None and plan.files and plan.runtime == KEEP
        assert (plan.part, plan.mode) == ("weights", "")
        assert tr(plan.question()) == (
            "Frees 900 MB. The GPU runtime stays: Whisper Base · GPU still uses it."
        )


class TestMacTwoEngines:
    """Whisper's CPU on faster_whisper, its GPU on mlx_whisper."""

    def test_removing_the_gpu_removes_its_own_runtime_and_keeps_the_files(self):
        usage = RuntimeUsage(
            [
                _v("whisper-small", "cpu", "faster_whisper"),
                _v("whisper-small", "gpu", "mlx_whisper", runtime=300),
            ]
        )

        plan = usage.plan("whisper-small", "gpu")

        assert plan is not None and not plan.files and plan.runtime == WHOLE
        # Only the GPU: "" would also take the CPU's faster_whisper away.
        assert (plan.part, plan.mode) == ("env", "gpu")
        assert tr(plan.question()) == (
            "Frees 300 MB: its runtime (no other installed model uses it). Its files "
            "stay: the CPU still uses them."
        )

    def test_a_mode_whose_files_and_runtime_are_both_in_use_cannot_go_alone(self):
        usage = RuntimeUsage(
            [
                _v("whisper-small", "cpu", "faster_whisper"),
                _v("whisper-small", "gpu", "mlx_whisper"),
                _v("whisper-base", "cpu", "faster_whisper"),
            ]
        )

        plan = usage.plan("whisper-small", "cpu")

        assert plan is not None and not plan.possible and plan.part == ""
        assert "Whisper Small · GPU" in tr(plan.question())
        assert "Whisper Base · CPU" in tr(plan.question())

    def test_the_cpu_only_family_frees_its_runtime_with_its_last_model(self):
        usage = RuntimeUsage(
            [
                _v("moonshine-base", "cpu", "sherpa_onnx", runtime=60, files=700),
                _v("parakeet-v2", "gpu", "parakeet_mlx"),
            ]
        )

        plan = usage.plan("moonshine-base", "cpu")

        assert plan is not None and (plan.part, plan.mode) == ("all", "")
        assert plan.freed_mib == 760


class TestEdges:
    def test_a_mode_not_installed_has_no_plan(self):
        usage = RuntimeUsage([_v("whisper-small", "cpu", "faster_whisper", False)])

        assert usage.plan("whisper-small", "cpu") is None
        assert usage.plan("whisper-small", "gpu") is None

    def test_an_unknown_engine_never_removes_a_runtime(self):
        usage = RuntimeUsage([_v("whisper-small", "cpu", "")])

        plan = usage.plan("whisper-small", "cpu")

        assert plan is not None and plan.runtime == KEEP and plan.part == "weights"

    def test_it_reads_the_engines_from_a_diagnostics_listing(self):
        listing = samples.listing(
            [
                samples.model(
                    "whisper-small",
                    "stt",
                    "Whisper small",
                    900,
                    {
                        "cpu": samples.mode(
                            env="prepared",
                            env_mib=120,
                            weights="present",
                            weights_mib=480,
                            backend={"engine": "faster_whisper"},
                        ),
                        "gpu": samples.mode(
                            env="prepared",
                            env_mib=300,
                            weights="present",
                            weights_mib=900,
                            backend={"engine": "mlx_whisper"},
                        ),
                    },
                    installed_mib=1400,
                )
            ]
        )

        usage = RuntimeUsage.read(listing)

        gpu = usage.variant("whisper-small", "gpu")
        assert gpu is not None and gpu.engine == "mlx_whisper" and gpu.installed
        assert gpu.runtime_mib == 300 and gpu.files_mib == 1400
        plan = usage.plan("whisper-small", "gpu")
        assert plan is not None and (plan.part, plan.mode) == ("env", "gpu")

    def test_the_words_are_vietnamese_too(self):
        set_language("vi")
        usage = RuntimeUsage([_v("whisper-small", "cpu", "faster_whisper")])

        plan = usage.plan("whisper-small", "cpu")

        assert plan is not None and tr(plan.question()).startswith("Giải phóng")
