"""A setting that only acts under another is hidden while that switch is off, everywhere.

The settings form hides a dependent field (one with ``requires``) while its switch is off and
shows it again with the switch, indented one level deeper than it (TODO 52): a toggle's child
rows disappear, they are never greyed. One behaviour on every page: this walks every registered
component's form and every sample feature's, the entries of their per-note-type maps included.
A sample feature's entry is switched on per note type by its ``enabled`` toggle, so every other
setting of the entry is that toggle's child.
"""

from __future__ import annotations

from collections.abc import Iterator

from omnia.core.components.config.fields import ConfigField


def _forms() -> Iterator[tuple[str, tuple[ConfigField, ...]]]:
    """Every form drawn: each component's, and each of its per-note-type maps' entries."""
    import omnia.plugins  # noqa: F401  (registration side effect)
    from omnia.core.components.config.schema import schema_from_model
    from omnia.core.registry import COMPONENT_REGISTRY
    from omnia.plugins.samples.sample import registered_sample_features

    forms = [
        (component.id, tuple(component.config_schema()))
        for component in (cls() for cls in COMPONENT_REGISTRY.values())
    ]
    forms += [
        (feature.id, tuple(schema_from_model(feature.config_model)))
        for feature in registered_sample_features().values()
    ]
    for form_id, fields in forms:
        yield form_id, fields
        for field in fields:
            if field.entry_fields:
                yield f"{form_id}:{field.key}", field.entry_fields


def _fields() -> Iterator[tuple[str, ConfigField]]:
    for form_id, fields in _forms():
        for field in fields:
            yield form_id.split(":")[0], field


class TestDependentFields:
    def test_every_form_is_walked(self):
        dependents = [(cid, f.key) for cid, f in _fields() if f.requires]

        # Voice Answer alone has a dozen; an empty walk would pass for nothing.
        assert len(dependents) > 10

    def test_a_sample_features_entry_settings_are_children_of_its_toggle(self):
        from omnia.core.components.config.schema import schema_from_model
        from omnia.plugins.samples.sample import registered_sample_features

        loose = [
            (feature.id, field.key)
            for feature in registered_sample_features().values()
            for field in schema_from_model(feature.note_type_model)
            if field.key != "enabled" and field.kind != "dict" and not field.requires
        ]

        # Off for a note type, a feature's entry shows its toggle alone.
        assert loose == []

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
