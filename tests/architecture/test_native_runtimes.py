"""Every native runtime is a :class:`NativeRuntime` subclass, registered once by name (R21).

A runtime's name is persisted: it is its venv folder under ``user_files/native_envs/``, the key
the registry and the Native-runtimes page use, and (for omnia-infer) its ``machine.toml``
section and its endpoints' ``runtime`` value (ADR-010). So the shipped names are pinned, and a
venv runtime's spec carries the same name as its class.
"""

from __future__ import annotations

from omnia.core.system.native_runtimes import (
    NATIVE_RUNTIMES,
    native_runtimes_by_section,
)
from omnia.core.system.native_runtimes.contract import NativeRuntime
from omnia.core.system.native_runtimes.managed import VenvRuntime

#: The runtimes Omnia ships, by their persisted names.
PINNED_NAMES = frozenset({"audio", "omnia_infer"})


def runtime_offenders(registry: dict[str, type]) -> list[str]:
    """What breaks the rule in ``registry`` (``{name: class}``)."""
    found = []
    for name, cls in registry.items():
        if not (isinstance(cls, type) and issubclass(cls, NativeRuntime)):
            found.append(f"{name}: not a NativeRuntime")
            continue
        if cls.name != name:
            found.append(f"{name}: registered as {cls.name!r}")
        if issubclass(cls, VenvRuntime) and cls.spec.name != name:
            found.append(f"{name}: its spec is {cls.spec.name!r}")
    return found


class TestNativeRuntimes:
    def test_every_registered_runtime_is_a_native_runtime_under_its_name(self):
        native_runtimes_by_section()  # loads the shipped runtimes

        assert runtime_offenders(NATIVE_RUNTIMES) == []

    def test_the_shipped_names_are_pinned(self):
        names = {
            cls.name for group in native_runtimes_by_section().values() for cls in group
        }

        assert names >= PINNED_NAMES

    def test_the_rule_bites(self):
        class Stray:
            name = "stray"

        assert runtime_offenders({"stray": Stray}) == ["stray: not a NativeRuntime"]
