"""Two numbers on one row, or a switch and a number (``inline_with``), a tick box on a switch's
row (``companion``), a view switch (``views``), and a line about this computer
(``status_from``), as the payload folds them.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel, Field

from omnia.core.components.config.fields import ConfigField, SubTab, Views
from omnia.core.components.config.schema import schema_from_model
from omnia.core.language import i18n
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

    def test_a_joined_number_may_join_a_third_one_row_of_numbers(self):
        fields = [
            _number("cost", inline_with="cap", inline_joiner="each, at most"),
            _number("cap", inline_with="pause", inline_joiner=", a pause over"),
            _number("pause"),
        ]

        (row,) = field_payloads(fields, {"cap": 0.15, "pause": 1.2})

        assert (
            row["inline"]["key"] == "cap" and row["inline"]["joiner"] == "each, at most"
        )
        third = row["inline"]["inline"]
        assert (third["key"], third["value"], third["joiner"]) == (
            "pause",
            1.2,
            ", a pause over",
        )

    def test_a_switch_carries_a_number_and_stays_a_switch(self):
        fields = [
            ConfigField(
                "ask", "Ask", "bool", False, inline_with="wait", inline_joiner="then"
            ),
            _number("wait", requires="ask"),
        ]

        (row,) = field_payloads(fields, {"wait": 0.3})

        assert (row["key"], row["control"]) == ("ask", "switch")
        inline = row["inline"]
        assert (inline["key"], inline["value"], inline["joiner"]) == (
            "wait",
            0.3,
            "then",
        )
        # Hidden on the row while the switch is off.
        assert inline["requires"] == "ask"

    def test_a_chain_that_comes_back_stops_at_the_row_s_own_number(self):
        fields = [
            _number("a", inline_with="b", inline_joiner="+"),
            _number("b", inline_with="a", inline_joiner="+"),
        ]

        rows = field_payloads(fields, {})

        assert all("inline" not in row.get("inline", {}) for row in rows)

    def test_an_unknown_or_non_number_partner_keeps_both_rows(self):
        flag = ConfigField("flag", "Flag", "bool", False)
        word = ConfigField("word", "Word", "text", "", inline_with="grace")
        for fields in (
            [_number("grace", inline_with="missing")],
            [_number("grace", inline_with="flag"), flag],
            [_number("grace", inline_with="grace")],
            [word, _number("grace")],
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


_SPLIT = Views(
    {"q": Text("On the question", "Ở câu hỏi"), "a": Text("On the answer", "Ở đáp án")},
    subtabs={
        "a": {
            "mine": SubTab(Text("Yours", "Của bạn")),
            "next": SubTab(Text("Next", "Tiếp"), switch="go"),
            "loud": SubTab(Text("Loud", "To"), switch="missing"),
        }
    },
)


class TestAViewsSubTabs:
    """A view split into sub-tabs (TODO 82): the lead carries each view's tabs, each row of
    that view names its tab."""

    def _form(self, *extra: ConfigField) -> list[ConfigField]:
        return [
            ConfigField(
                "mode", "Mode", "choice", "x", choices=("x", "y"), views=_SPLIT
            ),
            ConfigField("ask", "Ask", "bool", True, view="mode=q", subtab="next"),
            ConfigField("say", "Say", "bool", False, view="mode=a"),
            ConfigField("go", "Go", "bool", False, view="mode=a", subtab="next"),
            ConfigField("odd", "Odd", "bool", view="mode=a", subtab="nowhere"),
            *extra,
        ]

    def test_the_lead_carries_each_views_tabs_with_the_switches_that_resolve(self):
        rows = {row["key"]: row for row in field_payloads(self._form(), {})}

        assert rows["mode"]["views"]["subtabs"] == {
            "a": [
                {"name": "mine", "label": "Yours", "switch": "", "hides": False},
                {"name": "next", "label": "Next", "switch": "go", "hides": False},
                # No such row on the form: never dimmed.
                {"name": "loud", "label": "Loud", "switch": "", "hides": False},
            ]
        }

    def test_each_row_of_the_split_view_names_its_tab_else_the_first(self):
        rows = {row["key"]: row for row in field_payloads(self._form(), {})}

        assert rows["go"]["subtab"] == "next"
        assert rows["say"]["subtab"] == "mine"
        assert rows["odd"]["subtab"] == "mine"
        # The question's view has no tabs: a name there is not drawn.
        assert "subtab" not in rows["ask"]

    def test_a_switch_that_is_not_a_bool_dims_nothing(self):
        views = Views(
            {"q": "Q", "a": "A"},
            subtabs={"a": {"one": SubTab("One"), "two": SubTab("Two", switch="n")}},
        )
        form = [
            ConfigField("mode", "Mode", "choice", "x", choices=("x",), views=views),
            ConfigField("n", "N", "int", 1, view="mode=a"),
        ]

        lead = field_payloads(form, {})[0]

        assert lead["views"]["subtabs"]["a"][1]["switch"] == ""

    def test_the_language_follows(self):
        i18n.set_language("vi")

        lead = field_payloads(self._form(), {})[0]

        assert [tab["label"] for tab in lead["views"]["subtabs"]["a"]] == [
            "Của bạn",
            "Tiếp",
            "To",
        ]

    def test_the_schema_reads_the_tab_from_the_model(self):
        class Model(BaseModel):
            mode: str = Field("x", views=_SPLIT)
            go: bool = Field(False, view="mode=a", subtab="next")

        mode, go = schema_from_model(Model)

        assert (mode.views, go.subtab) == (_SPLIT, "next")

    @pytest.mark.parametrize(
        "subtabs",
        [
            {"elsewhere": {"one": SubTab("One"), "two": SubTab("Two")}},
            {"a": {"one": SubTab("One")}},
        ],
    )
    def test_tabs_need_a_view_of_the_switch_and_two_of_them(self, subtabs):
        with pytest.raises(ValueError):
            Views({"q": "Q", "a": "A"}, subtabs=subtabs)


class TestChoicesReadFromTheMachine:
    """A choice whose options are read when the form is drawn (this computer's microphones)."""

    @staticmethod
    def _form(found):
        class _Model(BaseModel):
            mic: str = Field(
                "",
                choices_from=found,
                choice_labels={"": Text("System default", "Mặc định")},
            )
            mode: str = Field(
                "a",
                choices=("a", "b", "c"),
                choice_unavailable=lambda: {"c": "Not served yet."},
            )

        return {f.key: f for f in schema_from_model(_Model)}

    def test_the_options_are_read_now_and_always_a_dropdown(self):
        fields = self._form(lambda: {"": "", "USB": "USB"})

        rows = {row["key"]: row for row in field_payloads(list(fields.values()), {})}

        assert rows["mic"]["control"] == "dropdown"
        assert rows["mic"]["choices"] == ["", "USB"]
        assert rows["mic"]["choiceLabels"] == ["System default", "USB"]

    def test_a_stored_one_not_connected_is_still_shown(self):
        fields = self._form(lambda: {"": ""})

        row, _mode = field_payloads(list(fields.values()), {"mic": "Old USB"})

        assert "Old USB" in row["choices"]

    def test_a_reader_that_fails_offers_the_stored_value_alone(self):
        def broken():
            raise RuntimeError("no audio backend")

        fields = self._form(broken)

        assert fields["mic"].kind == "choice" and fields["mic"].choices == ()

    def test_an_option_unavailable_here_says_why(self):
        fields = self._form(lambda: {"": ""})

        _mic, row = field_payloads(list(fields.values()), {})

        assert row["control"] == "segmented"
        assert row["choiceUnavailable"] == ["", "", "Not served yet."]


class TestAButtonUnderTheControl:
    def test_the_row_carries_its_words(self):
        field = ConfigField(
            "microphone", "Microphone", "text", "", action_label="Check"
        )

        (row,) = field_payloads([field], {"microphone": ""})

        assert row["action"] == "Check"

    def test_a_row_without_one_has_none(self):
        (row,) = field_payloads([ConfigField("name", "Name", "text", "")], {})

        assert "action" not in row


class TestAStatusLine:
    """A muted line under a row, read from the form's values each time it is drawn."""

    @staticmethod
    def _headset(reader) -> ConfigField:
        return ConfigField(
            "bluetooth_headset",
            "Bluetooth headset",
            "choice",
            "off",
            choices=("off", "wait", "keep_open"),
            status_from=reader,
        )

    def test_it_reads_the_values_the_form_is_drawn_with(self):
        def line(values):
            return Text("Listening with {mic}", "Đang nghe bằng {mic}").format(
                mic=values["microphone"]
            )

        (row,) = field_payloads([self._headset(line)], {"microphone": "USB"})

        assert row["status"] == "Listening with USB"

    def test_it_is_in_the_interface_language(self):
        i18n.set_language("vi")

        (row,) = field_payloads(
            [self._headset(lambda _v: Text("Two devices", "Hai thiết bị"))], {}
        )

        assert row["status"] == "Hai thiết bị"

    def test_an_empty_line_or_none_draws_none(self):
        empty, plain = field_payloads(
            [self._headset(lambda _v: ""), ConfigField("name", "Name", "text", "")], {}
        )

        assert "status" not in empty and "status" not in plain

    def test_a_reader_that_fails_costs_the_line_not_the_form(self):
        def broken(_values):
            raise RuntimeError("no audio backend")

        (row,) = field_payloads([self._headset(broken)], {})

        assert "status" not in row and row["control"] == "segmented"


class TestANumberThatSwitchesOff:
    def test_it_is_drawn_as_a_number_with_its_switch_even_in_a_short_range(self):
        field = ConfigField(
            "again",
            "Again after",
            "float",
            3.0,
            minimum=0.0,
            maximum=10.0,
            step=0.5,
            off_label="Stop",
            on_value=3.0,
        )

        (row,) = field_payloads([field], {"again": 0.0})

        assert (row["control"], row["offLabel"], row["onValue"]) == (
            "number",
            "Stop",
            3.0,
        )


class TestItemSources:
    def test_it_offers_the_scopes_fields_and_carries_its_list(self):
        field = ConfigField("move_on", "Move on", "item_sources", rules_folder="rules")
        stored = [{"field": "Synonyms", "items": {"mode": "auto"}}]

        (payload,) = field_payloads(
            [field], {"move_on": stored}, note_fields=("Word", "Synonyms")
        )

        assert payload["control"] == "item_sources"
        assert payload["options"] == ["Word", "Synonyms"]
        assert payload["value"] == stored

    def test_with_no_note_type_it_offers_no_fields(self):
        field = ConfigField("move_on", "Move on", "item_sources", rules_folder="rules")

        (payload,) = field_payloads([field], {})

        assert payload["options"] == [] and payload["value"] == []


class TestAGroupUnderASwitch:
    @pytest.mark.parametrize(
        "kind, value", [("bool", False), ("int", 0), ("float", 0.0)]
    )
    def test_a_bool_or_a_number_is_the_groups_switch(self, kind, value):
        fields = [
            ConfigField("switch", "Switch", kind, value),
            ConfigField("child", "Child", "text", "", section_requires="switch"),
        ]

        _switch, child = field_payloads(fields, {})

        assert child["sectionRequires"] == "switch"

    def test_a_text_row_is_no_switch(self):
        fields = [
            ConfigField("switch", "Switch", "text", ""),
            ConfigField("child", "Child", "text", "", section_requires="switch"),
        ]

        _switch, child = field_payloads(fields, {})

        assert "sectionRequires" not in child


class TestATickBoxOnASwitchsRow:
    """``companion``: one ``bool`` drawn as a tick box just before a switch, shown only while it
    is on, greyed with its ``status_from`` line when it cannot act here (TODO 77)."""

    @staticmethod
    def _pair(**tick) -> list[ConfigField]:
        return [
            ConfigField("again", "Say it again", "bool", False, companion="over"),
            ConfigField("over", "while the audio plays", "bool", True, **tick),
        ]

    def test_it_rides_on_the_switchs_row_under_its_own_key(self):
        rows = field_payloads(self._pair(), {"again": True, "over": False})

        assert [row["key"] for row in rows] == ["again"]
        tick = rows[0]["companion"]
        assert (tick["key"], tick["value"], tick["control"]) == ("over", False, "tick")
        assert tick["label"] == "while the audio plays"

    def test_it_is_shown_only_while_its_switch_is_on(self):
        (row,) = field_payloads(self._pair(), {})

        assert (row["companion"]["requires"], row["companion"]["requiresLabel"]) == (
            "again",
            "Say it again",
        )

    def test_it_carries_its_own_explanation(self):
        help_text = Text(
            "**What it is**\n- Listens over the audio.\n\n**What it's for**\n- No wait.",
            "**Đây là gì**\n- Nghe khi audio phát.\n\n**Dùng để làm gì**\n- Không chờ.",
        )
        (row,) = field_payloads(self._pair(help=help_text), {})

        assert "Listens over the audio." in (
            row["companion"]["info"] or row["companion"]["help"]
        )

    def test_a_line_saying_why_it_cannot_act_greys_it(self):
        (row,) = field_payloads(
            self._pair(status_from=lambda _v: Text("Speakers", "Loa")), {}
        )

        assert row["companion"]["unavailable"] == "Speakers"
        assert "status" not in row  # the switch's own row says nothing

    def test_one_that_can_act_is_not_greyed(self):
        (row,) = field_payloads(self._pair(status_from=lambda _v: ""), {})

        assert "unavailable" not in row["companion"]

    def test_a_list_of_fields_carries_one_on_its_row(self):
        # "Fields whose items move on [✓] Hide": shown while the row is.
        fields = [
            ConfigField(
                "items",
                "Fields whose items move on",
                "item_sources",
                [],
                companion="hide",
                rules_folder="voice_answer",
            ),
            ConfigField("hide", "Hide", "bool", False),
        ]
        (row,) = field_payloads(fields, {"hide": True})

        tick = row["companion"]
        assert (tick["key"], tick["value"], tick["requires"]) == ("hide", True, "items")

    @pytest.mark.parametrize(
        "fields",
        [
            [ConfigField("again", "Again", "bool", False, companion="missing")],
            [ConfigField("again", "Again", "bool", False, companion="again")],
            [
                ConfigField("again", "Again", "bool", False, companion="n"),
                _number("n"),
            ],
            [
                _number("n", companion="over"),
                ConfigField("over", "Over", "bool", True),
            ],
        ],
    )
    def test_one_that_does_not_resolve_keeps_its_own_row(self, fields):
        rows = field_payloads(fields, {})

        assert all("companion" not in row for row in rows)
        assert len(rows) == len(fields)
