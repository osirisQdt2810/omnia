"""Two numbers on one row (``inline_with``), as the payload folds them."""

from __future__ import annotations

from pydantic import BaseModel, Field

from omnia.core.components.config.fields import ConfigField
from omnia.core.components.config.schema import schema_from_model
from omnia.core.language.i18n import Text
from omnia.gui.shell.settings.form.fields import field_payloads


def _number(key: str, **extra) -> ConfigField:
    return ConfigField(
        key, key.title(), "float", 1.0, minimum=0.0, maximum=5.0, **extra
    )


class TestInlineNumbers:
    def test_the_second_number_rides_on_the_first_ones_row(self):
        fields = [
            _number("grace", inline_with="extra", inline_joiner="+"),
            _number("extra"),
        ]

        (row,) = field_payloads(fields, {"extra": 0.5})

        assert row["key"] == "grace" and row["control"] == "number"
        assert (row["inline"]["key"], row["inline"]["value"]) == ("extra", 0.5)
        assert (row["inline"]["control"], row["inline"]["joiner"]) == ("number", "+")

    def test_an_unknown_or_non_number_partner_keeps_both_rows(self):
        flag = ConfigField("flag", "Flag", "bool", False)
        for fields in (
            [_number("grace", inline_with="missing")],
            [_number("grace", inline_with="flag"), flag],
            [_number("grace", inline_with="grace")],
        ):
            rows = field_payloads(fields, {})

            assert [row["key"] for row in rows] == [field.key for field in fields]
            assert all("inline" not in row for row in rows)

    def test_the_schema_reads_the_declaration(self):
        class Model(BaseModel):
            grace: float = Field(2.0, inline_with="extra", inline_joiner=Text("+", "+"))
            extra: float = 0.5

        grace = schema_from_model(Model)[0]

        assert (grace.inline_with, grace.inline_joiner) == ("extra", "+")
