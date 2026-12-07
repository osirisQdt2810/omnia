"""The registry of native runtimes: classes by name, one instance each, grouped for the page."""

from __future__ import annotations

import pytest

from omnia.core.system.native_runtimes import registry
from omnia.core.system.native_runtimes.managed import VenvRuntime
from omnia.core.system.native_runtimes.registry import (
    available_native_runtimes,
    native_runtime,
    native_runtimes_by_section,
    register_native_runtime,
)
from omnia.core.system.native_runtimes.venvs import VenvSpec


def _runtime(name: str, section: str = "tts") -> type[VenvRuntime]:
    spec = VenvSpec(
        name=name,
        section=section,
        label=f"{name} label",
        pip_packages=(name,),
        mode="cli",
        cli_argv=("{bin}/" + name,),
    )
    return type(f"Fake_{name}", (VenvRuntime,), {"spec": spec})


@pytest.fixture(autouse=True)
def _isolated(monkeypatch):
    """A registry of its own per test, with the shipped runtimes already counted as loaded."""
    monkeypatch.setattr(registry, "NATIVE_RUNTIMES", {})
    monkeypatch.setattr(registry, "_instances", {})
    monkeypatch.setattr(registry, "SHIPPED", ())


class TestRegistering:
    def test_a_class_registers_under_its_specs_name(self):
        cls = _runtime("viettts")

        assert register_native_runtime(cls) is cls
        assert cls.name == "viettts"
        assert cls.section == "tts"
        assert {"viettts": cls} == registry.NATIVE_RUNTIMES

    def test_registering_the_same_class_again_changes_nothing(self):
        cls = _runtime("viettts")
        register_native_runtime(cls)
        register_native_runtime(cls)

        assert available_native_runtimes() == [cls]

    def test_another_class_under_a_taken_name_is_refused(self):
        register_native_runtime(_runtime("viettts"))

        with pytest.raises(ValueError, match="already registered"):
            register_native_runtime(_runtime("viettts"))


class TestLookingUp:
    def test_one_instance_per_runtime_made_on_first_use(self):
        cls = register_native_runtime(_runtime("piper"))

        first = native_runtime("piper")

        assert isinstance(first, cls)
        assert native_runtime("piper") is first

    def test_an_unknown_name_is_none(self):
        assert native_runtime("nope") is None

    def test_by_section_sorts_sections_then_names(self):
        for name, section in (("viettts", "tts"), ("piper", "tts"), ("thing", "llm")):
            register_native_runtime(_runtime(name, section))

        grouped = native_runtimes_by_section()

        assert list(grouped) == ["llm", "tts"]
        assert [cls.name for cls in grouped["tts"]] == ["piper", "viettts"]


class TestTheShippedRuntimes:
    def test_a_lookup_imports_them(self, monkeypatch):
        monkeypatch.setattr(
            registry, "SHIPPED", ("omnia.core.system.native_runtimes.audio_codec",)
        )
        from omnia.core.system.native_runtimes.audio_codec import AudioCodecRuntime

        register_native_runtime(AudioCodecRuntime)  # the import already ran once

        assert [cls.name for cls in available_native_runtimes()] == ["audio"]
