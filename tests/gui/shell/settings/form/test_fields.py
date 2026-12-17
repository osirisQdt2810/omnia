"""Two numbers on one row (``inline_with``), and a view switch (``views``), as the payload
folds them."""

from __future__ import annotations

import pytest
from pydantic import BaseModel, Field

from omnia.core.components.config.fields import ConfigField, Views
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


_SIDES = Views(
    {"q": Text("On the question", "Ở câu hỏi"), "a": Text("On the answer", "Ở đáp án")}
)


class TestAViewSwitch:
    def _form(self, *extra: ConfigField) -> list[ConfigField]:
        return [
            ConfigField(
                "mode", "Mode", "choice", "x", choices=("x", "y"), views=_SIDES
            ),
            ConfigField("ask", "Ask", "bool", True, view="mode=q"),
            ConfigField("say", "Say", "bool", False, view="mode=a"),
            *extra,
        ]

    def test_the_lead_carries_its_views_and_each_row_names_its_own(self):
        rows = {row["key"]: row for row in field_payloads(self._form(), {})}

        assert rows["mode"]["views"] == {
            "options": ["q", "a"],
            "labels": ["On the question", "On the answer"],
        }
        assert (rows["ask"]["view"], rows["ask"]["viewValue"]) == ("mode", "q")
        assert (rows["say"]["view"], rows["say"]["viewValue"]) == ("mode", "a")

    def test_a_view_that_does_not_resolve_is_drawn_in_every_view(self):
        rows = field_payloads(
            self._form(
                ConfigField("odd", "Odd", "bool", view="mode=elsewhere"),
                ConfigField("gone", "Gone", "bool", view="missing=q"),
                ConfigField("self", "Self", "bool", view="self=q"),
                ConfigField("flat", "Flat", "bool", view="ask=q"),
            ),
            {},
        )

        assert [row["key"] for row in rows if "view" in row] == ["ask", "say"]

    def test_the_schema_reads_both_from_the_model(self):
        class Model(BaseModel):
            mode: str = Field("x", views=_SIDES)
            ask: bool = Field(True, view="mode=q")

        mode, ask = schema_from_model(Model)

        assert (mode.views, ask.view) == (_SIDES, "mode=q")

    def test_one_view_is_no_switch(self):
        with pytest.raises(ValueError):
            Views({"only": "Only"})
