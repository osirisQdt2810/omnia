"""A setting that only acts under another is hidden while that switch is off, everywhere.

The settings form hides a dependent field (one with ``requires``) while its switch is off and
shows it again with the switch; ``dim_when_off=True`` keeps one greyed with its reason instead.
One behaviour on every page: this walks every registered component's form, the entries of its
per-note-type maps included, and fails on a dimmed field that is not in :data:`DIMMED`, where
each one names why greying it teaches more than hiding it.
"""

from __future__ import annotations

from collections.abc import Iterator

from omnia.core.components.config.fields import ConfigField

#: ``{(component id, field key): why}``: the fields deliberately greyed. None today.
DIMMED: dict[tuple[str, str], str] = {}


def _forms() -> Iterator[tuple[str, tuple[ConfigField, ...]]]:
    """Every form drawn: each component's, and each of its per-note-type maps' entries."""
    import omnia.plugins  # noqa: F401  (registration side effect)
    from omnia.core.registry import COMPONENT_REGISTRY

    for component_cls in COMPONENT_REGISTRY.values():
        component = component_cls()
        fields = tuple(component.config_schema())
        yield component.id, fields
        for field in fields:
            if field.entry_fields:
                yield f"{component.id}:{field.key}", field.entry_fields


def _fields() -> Iterator[tuple[str, ConfigField]]:
    for form_id, fields in _forms():
        for field in fields:
            yield form_id.split(":")[0], field


class TestDependentFields:
    def test_every_form_is_walked(self):
        dependents = [(cid, f.key) for cid, f in _fields() if f.requires]

        # Voice Answer alone has a dozen; an empty walk would pass for nothing.
        assert len(dependents) > 10

    def test_no_dependent_field_is_dimmed_unless_listed(self):
        dimmed = {
            (cid, field.key)
            for cid, field in _fields()
            if field.requires and field.dim_when_off
        }

        assert dimmed == set(DIMMED)

    def test_no_requires_points_at_a_key_its_form_does_not_draw(self):
        # A switch removed from a form must take its dependents' ``requires`` with it: the
        # page would otherwise show them always, and nothing would say why.
        orphans = []
        for form_id, fields in _forms():
            keys = {field.key for field in fields}
            for field in fields:
                switch = field.requires.split("!=")[0].split("=")[0]
                if switch and switch not in keys:
                    orphans.append((form_id, field.key, field.requires))

        assert orphans == []
