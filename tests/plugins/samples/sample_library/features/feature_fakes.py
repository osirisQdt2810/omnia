"""A small sample feature for the host, scope and declaration tests (never registered).

``Echo`` reads one field per note type (``field_a``) and has one feature-wide setting
(``prefix``); like Conversation View, its section also holds the old flat ``field_a``.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.plugins.samples.sample_library.features.base import SampleFeature


class EchoSettings(PersistedModel):
    prefix: str = "p::"
    field_a: str = "A"
    note_types: dict[str, Any] = Field(default_factory=dict)


class EchoNoteType(PersistedModel):
    enabled: bool = False
    field_a: str = Field("A", renders_as="note_field")
    count: int = 1


class Echo(SampleFeature):
    """Records what it was attached with; detach is counted."""

    id = "echo"
    name = "Echo"
    config_model = EchoSettings
    note_type_model = EchoNoteType
    legacy_plugin_id = "echo_plugin"

    attached: list[Any] = []
    detached: list[Any] = []

    def attach(self, ctx: Any, scope: Any) -> None:
        Echo.attached.append(scope)

    def detach(self, ctx: Any) -> None:
        Echo.detached.append(ctx)
