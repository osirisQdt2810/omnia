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


#: What places a row (``form.fields._PLACE``): a child sits under a parent placed alike.
_PLACE = ("section", "within", "view", "viewValue", "subtab")


class TestChildrenSitUnderTheirParent:
    """A row that acts under another is drawn right under it (after its earlier children), at
    every depth, whatever order the fields were declared in."""

    def test_every_drawn_form_keeps_each_child_under_its_parent(self):
        from omnia.gui.shell.settings.form.fields import field_payloads

        astray = []
        for form_id, fields in _forms():
            rows = field_payloads(list(fields), {})
            index = {row["key"]: at for at, row in enumerate(rows)}
            by_key = {row["key"]: row for row in rows}
            # A child of a row's tick box is that row's child.
            by_key |= {r["companion"]["key"]: r for r in rows if r.get("companion")}

            def under(row: dict, ancestor: str, by_key: dict = by_key) -> bool:
                seen: set[str] = set()
                while row.get("requires") in by_key and row["key"] not in seen:
                    seen.add(row["key"])
                    row = by_key[row["requires"]]
                    if row["key"] == ancestor:
                        return True
                return False

            for row in rows:
                parent = by_key.get(row.get("requires", ""))
                if parent is None or parent is row:
                    continue
                if any(row.get(key) != parent.get(key) for key in _PLACE):
                    continue
                between = rows[index[parent["key"]] + 1 : index[row["key"]]]
                if index[row["key"]] < index[parent["key"]] or not all(
                    under(other, parent["key"]) for other in between
                ):
                    astray.append((form_id, row["key"], parent["key"]))

        assert astray == []

    def test_a_child_declared_away_from_its_parent_is_drawn_under_it(self):
        from omnia.gui.shell.settings.form.fields import children_under_parents

        rows = [
            {"key": "mode"},
            {"key": "other"},
            {"key": "wait", "requires": "mode"},
            {"key": "deep", "requires": "wait"},
            {"key": "early", "requires": "late"},
            {"key": "late"},
            {"key": "apart", "requires": "mode", "subtab": "sounds"},
        ]

        keys = [row["key"] for row in children_under_parents(rows)]

        assert keys == ["mode", "wait", "deep", "other", "late", "early", "apart"]
