"""Which control each declared option gets, and the payload the settings page renders from.

The per-plugin settings form is no longer a Qt dialog — it is a view of the settings page. This
module is the half of that decision worth testing: it needs no browser and no ``QApplication``,
which is the point of it living in Python rather than in ``settings.js``.

The rules it encodes are judgements, not lookups ("a choice of two is a segmented control, of
eight a dropdown"), and a judgement with no test is a preference somebody will quietly reverse.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from omnia.core.components.config.fields import Band, Bands, ConfigField
from omnia.core.components.config.schema import schema_from_model
from omnia.core.language import i18n
from omnia.core.language.i18n import Text
from omnia.gui.shell.settings.form import (
    CONTROLS,
    MAX_SLIDER_STEPS,
    SEGMENTED_MAX,
    control_for,
    field_payload,
    panel_payload,
)


def _field(**kw) -> ConfigField:
    base = {"key": "k", "label": "Label", "kind": "text"}
    base.update(kw)
    if base["kind"] in ("note_type_map", "card_map"):
        # A map is refused without the schema of its entries.
        base.setdefault("entry_fields", (ConfigField("f", "F", "note_field"),))
    if base["kind"] == "model_source":
        # A model choice is refused without its kind and where its provider is stored.
        base.setdefault("model_kind", "stt")
        base.setdefault("provider_key", "k_provider")
    if base["kind"] == "item_sources":
        # A list of item sources is refused without a folder for its Python rules.
        base.setdefault("rules_folder", "sample_rules")
    return ConfigField(**base)


class TestWhichControl:
    def test_a_switch_for_a_boolean(self):
        assert control_for(_field(kind="bool")) == "switch"

    def test_a_short_choice_is_segmented(self):
        # Both registers of Phrase Check visible at once, and one click to pick — against a
        # dropdown's click, scan, click.
        assert (
            control_for(_field(kind="choice", choices=("spoken", "written")))
            == "segmented"
        )

    def test_exactly_the_maximum_is_still_segmented(self):
        choices = tuple(str(i) for i in range(SEGMENTED_MAX))
        assert control_for(_field(kind="choice", choices=choices)) == "segmented"

    def test_one_more_than_that_is_a_dropdown(self):
        # A segmented control of eight model ids is a wall, not a control.
        choices = tuple(str(i) for i in range(SEGMENTED_MAX + 1))
        assert control_for(_field(kind="choice", choices=choices)) == "dropdown"

    def test_an_ordered_scale_asks_to_stay_segmented(self):
        # Voice Answer's Bias recognition: five levels read left to right, by increasing hint.
        choices = tuple(str(i) for i in range(SEGMENTED_MAX + 2))
        field = _field(kind="choice", choices=choices, segmented=True)
        assert control_for(field) == "segmented"

    def test_a_number_with_both_ends_is_a_slider(self):
        # The bounds are the useful part of such a setting, and a spin box hides them.
        assert control_for(_field(kind="float", minimum=0.0, maximum=1.0)) == "slider"
        assert control_for(_field(kind="int", minimum=1, maximum=30)) == "slider"

    def test_a_number_with_an_open_end_is_a_plain_field(self):
        # A slider needs somewhere to stop.
        assert control_for(_field(kind="int", minimum=0)) == "number"
        assert control_for(_field(kind="float", maximum=9.0)) == "number"
        assert control_for(_field(kind="int")) == "number"

    def test_a_zero_bound_still_counts_as_a_bound(self):
        # `field.minimum or default` would read a real 0 as "unset" and widen the range past it;
        # the same falsy trap decides slider-vs-number here.
        assert control_for(_field(kind="int", minimum=0, maximum=10)) == "slider"

    def test_the_remaining_kinds_map_to_themselves(self):
        assert control_for(_field(kind="color")) == "color"
        assert control_for(_field(kind="secret")) == "secret"
        assert control_for(_field(kind="text")) == "text"

    def test_every_kind_produces_a_control_the_page_knows(self):
        # A control with no renderer draws as nothing, and a settings row that is simply absent
        # is the hardest kind of missing to notice.
        from omnia.core.components.config.fields import FIELD_KINDS

        for kind in FIELD_KINDS:
            assert control_for(_field(kind=kind)) in CONTROLS, kind


class TestOneFieldsPayload:
    def test_it_carries_what_the_page_draws_with(self):
        payload = field_payload(
            _field(label="Explain in", help="Which language."), "English"
        )

        assert payload["key"] == "k"
        assert payload["label"] == "Explain in"
        assert payload["help"] == "Which language."
        assert payload["value"] == "English"
        assert payload["control"] == "text"

    def test_a_field_of_a_collapsible_group_says_so(self):
        folded = field_payload(_field(section="Advanced", collapsible=True), "x")

        assert (folded["section"], folded["collapsible"]) == ("Advanced", True)
        assert "collapsible" not in field_payload(_field(section="Main"), "x")

    def test_a_missing_value_is_not_a_missing_control(self):
        assert field_payload(_field(), None)["value"] == ""

    def test_a_number_arrives_as_a_number(self):
        assert (
            field_payload(_field(kind="int", minimum=0, maximum=9), "4")["value"] == 4
        )
        assert (
            field_payload(_field(kind="float", minimum=0, maximum=9), "1.5")["value"]
            == 1.5
        )

    def test_a_boolean_arrives_as_one(self):
        assert field_payload(_field(kind="bool"), 1)["value"] is True
        assert field_payload(_field(kind="bool"), None)["value"] is False

    def test_bounds_and_step_travel_with_a_number(self):
        payload = field_payload(_field(kind="float", minimum=0.25, maximum=4.0), 1.0)

        assert (payload["min"], payload["max"]) == (0.25, 4.0)
        assert payload["step"] == 0.1

    def test_an_integer_steps_by_one(self):
        # Half a card is not a thing.
        assert field_payload(_field(kind="int", minimum=1, maximum=30), 7)["step"] == 1

    def test_an_enum_member_is_normalised_to_its_value(self):
        # pydantic v1 without use_enum_values hands back the MEMBER, and a page comparing that
        # against its stringy choices matches nothing — so the first option shows as selected
        # and saving silently rewrites the setting.
        import enum

        class Colour(enum.Enum):
            GREEN = "green"

        field = _field(kind="choice", choices=("red", "green"))
        assert field_payload(field, Colour.GREEN)["value"] == "green"
        assert "green" in field_payload(field, Colour.GREEN)["choices"]

    def test_a_stored_value_outside_the_choices_is_kept(self):
        # Otherwise merely OPENING the form rewrites a hand-edited config, or a model id from a
        # newer build, to whatever happens to sort first.
        payload = field_payload(_field(kind="choice", choices=("a", "b")), "z")

        assert payload["value"] == "z"
        assert "z" in payload["choices"]

    def test_a_value_already_among_the_choices_is_not_duplicated(self):
        payload = field_payload(_field(kind="choice", choices=("a", "b")), "b")

        assert payload["choices"] == ["a", "b"]

    def test_an_empty_choice_is_not_appended_as_one(self):
        # "" means "whatever Omnia is set to" where a plugin offers it, and appending a second
        # empty row would give the dropdown a blank line nobody can tell apart from the first.
        payload = field_payload(_field(kind="choice", choices=("", "a")), "")

        assert payload["choices"] == ["", "a"]


class TestThePanelPayload:
    def _fields(self):
        return [
            _field(key="language", label="Explain in"),
            _field(key="mode", kind="choice", choices=("spoken", "written")),
            _field(key="n", kind="int", minimum=1, maximum=9),
        ]

    def test_every_field_is_present_and_in_order(self):
        payload = panel_payload(
            plugin_id="p", name="P", fields=self._fields(), values={}
        )

        assert [f["key"] for f in payload["fields"]] == ["language", "mode", "n"]

    def test_a_value_the_settings_do_not_carry_falls_back_to_the_default(self):
        fields = [_field(key="language", default="English")]

        payload = panel_payload(plugin_id="p", name="P", fields=fields, values={})

        assert payload["fields"][0]["value"] == "English"

    def test_stored_values_win_over_defaults(self):
        fields = [_field(key="language", default="English")]

        payload = panel_payload(
            plugin_id="p", name="P", fields=fields, values={"language": "Vietnamese"}
        )

        assert payload["fields"][0]["value"] == "Vietnamese"

    def test_the_id_travels_so_a_save_cannot_land_in_the_wrong_namespace(self):
        payload = panel_payload(
            plugin_id="phrase_check", name="P", fields=[], values={}
        )

        assert payload["id"] == "phrase_check"

    def test_a_plugin_with_no_options_still_produces_a_panel(self):
        payload = panel_payload(plugin_id="p", name="P", fields=[], values={})

        assert payload["fields"] == []

    def test_the_whole_thing_survives_json(self):
        # It crosses the pycmd bridge; a value that will not serialise is a panel that never
        # opens, reported as nothing happening when the button is pressed.
        payload = panel_payload(
            plugin_id="p", name="P", fields=self._fields(), values={"n": 3}
        )

        assert json.loads(json.dumps(payload))["fields"][2]["value"] == 3


class TestAgainstTheRealPlugins:
    """Every shipped plugin's declared options, through the real path."""

    @pytest.fixture(scope="class")
    def plugins(self):
        import omnia.plugins  # noqa: F401 - the import runs every @register
        from omnia.core.registry import COMPONENT_REGISTRY

        return [cls() for cls in COMPONENT_REGISTRY.values()]

    def test_each_one_renders_with_controls_the_page_knows(self, plugins):
        for plugin in plugins:
            fields = plugin.config_schema()
            if not fields:
                continue
            payload = panel_payload(
                plugin_id=plugin.id, name=plugin.name, fields=fields, values={}
            )
            for field in payload["fields"]:
                assert field["control"] in CONTROLS, (plugin.id, field)

    def test_every_declared_option_is_reachable_on_the_page(self, plugins):
        """Not "one payload per field" — a control may own several settings.

        Cutoffs that split the same axis share one track, and the toggles of the bands between
        them sit on it too, so the count stopped matching. What
        still must hold, and is the thing worth pinning, is that NOTHING a plugin declares is
        left without a way to set it: a settings page that silently drops an option is the
        failure a count was standing in for.
        """
        for plugin in plugins:
            fields = plugin.config_schema()
            if not fields:
                continue
            payload = panel_payload(
                plugin_id=plugin.id, name=plugin.name, fields=fields, values={}
            )
            reachable = set()
            for rendered in payload["fields"]:
                reachable.add(rendered["key"])
                reachable.update(c["key"] for c in rendered.get("cutoffs", []))
                # A fixed band has no field of its own to reach.
                reachable.update(
                    b["key"] for b in rendered.get("bands", []) if not b["fixed"]
                )
                # Each number drawn on another's row (``inline_with``, chained).
                member = rendered.get("inline")
                while member:
                    reachable.add(member["key"])
                    member = member.get("inline")
                # The tick box drawn on a switch's row (``companion``).
                if rendered.get("companion"):
                    reachable.add(rendered["companion"]["key"])

            # A stand-in (``stands_in_for``) is drawn on a note type's form only, in the place
            # of the shared row it replaces (``NoteTypePanel.stand_in``).
            reachable.update(f.key for f in fields if f.stands_in_for)
            # So is the tick box of a note type's own row (``scoped_only``, ``companion``), with
            # the number drawn beside it (``inline_with``).
            ticks = {f.companion for f in fields if f.scoped_only and f.companion}
            reachable.update(ticks)
            reachable.update(
                f.inline_with for f in fields if f.key in ticks and f.inline_with
            )
            assert {f.key for f in fields} == reachable, plugin.id

    def test_each_one_serialises(self, plugins):
        for plugin in plugins:
            payload = panel_payload(
                plugin_id=plugin.id,
                name=plugin.name,
                fields=plugin.config_schema(),
                values={},
            )
            json.dumps(payload)

    def test_every_deck_or_note_type_is_picked_rather_than_typed(self, plugins):
        """A name typed by hand that matches nothing fails silently, so they are picked."""
        typed = [
            (plugin.id, field.key)
            for plugin in plugins
            if not plugin.has_custom_config_dialog()
            for field in plugin.config_schema()
            if ("deck" in field.key or "note_type" in field.key)
            and field.kind not in ("deck", "note_type", "note_type_map")
        ]

        assert typed == []

    def test_every_field_of_a_note_type_entry_is_picked_rather_than_typed(
        self, plugins
    ):
        """Inside a note type's entry the fields are known, so none is typed by hand."""
        typed = [
            (plugin.id, field.key, entry.key)
            for plugin in plugins
            if not plugin.has_custom_config_dialog()
            for field in plugin.config_schema()
            for entry in field.entry_fields
            if entry.key.endswith(("_field", "_fields"))
            and entry.kind not in ("note_field", "note_fields")
        ]

        assert typed == []

    def test_every_shortcut_is_recorded_rather_than_typed(self, plugins):
        """A key combination typed as text binds whatever Qt makes of the typo (ADR-042)."""
        typed = [
            (plugin.id, field.key)
            for plugin in plugins
            if not plugin.has_custom_config_dialog()
            for field in plugin.config_schema()
            if "shortcut" in field.key and field.kind != "shortcut"
        ]

        assert typed == []

    def test_every_number_in_a_generic_form_declares_both_ends(self, plugins):
        """A number is a slider or a number box with its range shown, never an open guess.

        Wider than the slider rule below: an open end is what turns a slider into a plain box,
        so the bounds are where the range is declared at all (``Field(ge=…, le=…)``).
        """
        open_ended = [
            (plugin.id, field.key)
            for plugin in plugins
            if not plugin.has_custom_config_dialog()
            for field in plugin.config_schema()
            if field.kind in ("int", "float")
            and (field.minimum is None or field.maximum is None)
        ]

        assert open_ended == []

    @pytest.mark.parametrize("for_scope", [False, True])
    def test_every_declared_dependency_names_a_switch_on_its_panel(
        self, plugins, for_scope
    ):
        # A `requires` that does not resolve is dropped without a word (the field just never
        # greys), so a typo in a shipped model would go unnoticed without this.
        unresolved = []
        for plugin in plugins:
            fields = plugin.config_schema()
            scoped = {field.key for field in fields if field.scoped_only}
            payload = panel_payload(
                plugin_id=plugin.id,
                name=plugin.name,
                fields=fields,
                values={},
                for_scope=for_scope,
            )
            sent: dict[str, str] = {}
            # A cutoff a track owns has no row: it is greyed with its track's row.
            row_of = {
                cutoff["key"]: row["key"]
                for row in payload["fields"]
                for cutoff in row.get("cutoffs", [])
            }
            for row in payload["fields"]:
                # A number drawn on another's row carries its own switch.
                member: Any = row
                while member:
                    sent[member["key"]] = (
                        "!=" if member.get("requiresNot") else "="
                    ).join(
                        filter(
                            None,
                            (
                                member.get("requires", ""),
                                member.get("requiresValue", ""),
                            ),
                        )
                    )
                    member = member.get("inline")
                # A tick box on a switch's row is shown only while that switch is on.
                tick = row.get("companion")
                if tick:
                    sent[tick["key"]] = tick["requires"]
                    # So is the number drawn beside it, only while it is ticked.
                    if tick.get("inline"):
                        sent[tick["inline"]["key"]] = tick["inline"]["requires"]
            unresolved += [
                (plugin.id, field.key, field.requires)
                for field in fields
                if field.requires
                # A stand-in is not on this page (a note type's form draws it).
                and not (field.stands_in_for and not for_scope)
                # On the feature's own page a note type's own switch has no value: the row
                # is shown there (its shared note says where it acts).
                and not (
                    field.requires.partition("!")[0].partition("=")[0] in scoped
                    and not for_scope
                )
                and sent.get(row_of.get(field.key, field.key)) != field.requires
            ]

        assert unresolved == []

    def test_every_numeric_field_a_slider_draws_has_both_ends(self, plugins):
        # The slider reads its track from min and max; one of them missing would put the thumb
        # at NaN, which renders as the far left and reads as "this setting is zero".
        for plugin in plugins:
            for field in plugin.config_schema():
                if control_for(field) != "slider":
                    continue
                assert field.minimum is not None, (plugin.id, field.key)
                assert field.maximum is not None, (plugin.id, field.key)


class TestASliderHasToBePickable:
    """Bounds alone do not make a number draggable — the GRID does.

    The dialog is 720px, so a slider's track is roughly 500. `overdue_guard` declares
    `force_again_after_days` as 0–3650 in steps of one: about seven days per pixel, with its
    default of 7 sharing the first two pixels with 0 and 13. Nudge it off 7 and you cannot get
    back. `word_lookup.port` is 64,511 steps. Both were sliders.
    """

    def test_a_narrow_range_is_still_a_slider(self):
        assert control_for(_field(kind="float", minimum=0.0, maximum=1.0)) == "slider"
        assert control_for(_field(kind="int", minimum=1, maximum=20)) == "slider"

    def test_a_range_nobody_could_aim_at_is_a_number(self):
        assert control_for(_field(kind="int", minimum=0, maximum=3650)) == "number"
        assert control_for(_field(kind="int", minimum=1024, maximum=65535)) == "number"
        assert control_for(_field(kind="float", minimum=0.0, maximum=120.0)) == "number"

    def test_the_boundary_is_the_step_count_not_the_span(self):
        # A wide span in coarse steps is fine; a narrow one in fine steps is not.
        assert (
            control_for(_field(kind="int", minimum=0, maximum=MAX_SLIDER_STEPS))
            == "slider"
        )
        assert (
            control_for(_field(kind="int", minimum=0, maximum=MAX_SLIDER_STEPS + 1))
            == "number"
        )

    def test_a_float_counts_in_its_own_step(self):
        # 0..12 in tenths is 120 stops — the same count as 0..120 in ones.
        assert control_for(_field(kind="float", minimum=0.0, maximum=12.0)) == "slider"
        assert control_for(_field(kind="float", minimum=0.0, maximum=12.1)) == "number"

    def test_a_degenerate_range_is_not_a_slider(self):
        # Nothing to drag along, and the fill would divide by zero.
        assert control_for(_field(kind="int", minimum=5, maximum=5)) == "number"
        assert control_for(_field(kind="int", minimum=9, maximum=2)) == "number"

    def test_every_shipped_slider_is_actually_pickable(self):
        # The rule exists for the real settings, so it is asserted against them.
        import omnia.plugins  # noqa: F401
        from omnia.core.registry import COMPONENT_REGISTRY

        for plugin in (cls() for cls in COMPONENT_REGISTRY.values()):
            for field in plugin.config_schema():
                if control_for(field) != "slider":
                    continue
                span = float(field.maximum) - float(field.minimum)
                step = 1 if field.kind == "int" else 0.1
                assert span / step <= MAX_SLIDER_STEPS, (
                    plugin.id,
                    field.key,
                    span / step,
                )


class TestOptionsThatDependOnSettings:
    """A plugin's options may depend on the current config — never on it being switched on.

    Configure is offered for any plugin that declares a schema, enabled or not, so the repo is
    handed in by the caller rather than read off the activation context. No shipped plugin needs
    it today: Phrase Check's model picker, the one that did, moved to Settings → Per feature.
    """

    class _Repo:
        class _LLM:
            provider = "gemini"

        def llm_settings(self):
            return self._LLM()

    def test_phrase_checks_model_is_chosen_under_per_feature_now(self):
        import omnia.plugins  # noqa: F401
        from omnia.core.registry import COMPONENT_REGISTRY

        plugin = COMPONENT_REGISTRY["phrase_check"]()

        assert "model" not in {f.key for f in plugin.config_schema(self._Repo())}
        assert "model" not in {f.key for f in plugin.config_schema()}

    def test_the_base_implementation_ignores_the_repo(self):
        # Every plugin takes the argument and has no use for it.
        import omnia.plugins  # noqa: F401
        from omnia.core.registry import COMPONENT_REGISTRY

        for plugin in (cls() for cls in COMPONENT_REGISTRY.values()):
            assert (
                plugin.config_schema(self._Repo()) == plugin.config_schema()
            ), plugin.id


class TestThePayloadSpeaksOmniasLanguage:
    """The page receives words in the current language — never a pair it would have to pick."""

    _TRACK = Bands(
        title=Text("Grade bands", "Dải điểm"),
        cutoffs=("low",),
        bands=(
            Band(key="low_band", label=Text("Hard", "Hard"), on="hard"),
            Band(key="high_band", label=Text("Good", "Good"), on="good", off="no"),
        ),
        off_label=Text("No", "Không"),
    )

    def _fields(self) -> list[ConfigField]:
        return [
            ConfigField(
                key="low",
                label=Text("Pass mark", "Điểm đạt"),
                kind="float",
                default=0.5,
                help=Text("Below it: Hard.", "Dưới mức này: Hard."),
                minimum=0.0,
                maximum=1.0,
                bands=self._TRACK,
            ),
            ConfigField(
                key="low_band",
                label="x",
                kind="choice",
                default="hard",
                choices=("hard", "no"),
                help=Text("The low band.", "Dải thấp."),
            ),
            ConfigField(
                key="high_band",
                label="y",
                kind="choice",
                default="good",
                choices=("good", "no"),
            ),
            ConfigField(
                key="mode",
                label=Text("Mode", "Chế độ"),
                kind="choice",
                default="auto",
                choices=("auto", "semi_auto", ""),
                choice_labels={
                    "auto": Text("Auto", "Tự động"),
                    "semi_auto": Text("Semi-auto", "Bán tự động"),
                },
            ),
        ]

    def _payload(self, values=None) -> dict:
        return panel_payload(
            plugin_id="p", name="P", fields=self._fields(), values=values or {}
        )

    def test_english_by_default(self):
        track, mode = self._payload()["fields"]

        assert (track["label"], track["offLabel"]) == ("Grade bands", "No")
        assert track["cutoffs"][0]["label"] == "Pass mark"
        assert mode["label"] == "Mode"
        assert mode["choiceLabels"] == ["Auto", "Semi-auto", ""]

    def test_vietnamese_everywhere_the_page_reads_words(self):
        i18n.set_language("vi")

        track, mode = self._payload()["fields"]

        assert track["label"] == "Dải điểm"
        assert track["offLabel"] == "Không"
        assert track["cutoffs"][0] == {
            "key": "low",
            "label": "Điểm đạt",
            "help": "Dưới mức này: Hard.",
            "value": 0.5,
        }
        assert track["bands"][0]["help"] == "Dải thấp."
        assert mode["label"] == "Chế độ"
        assert mode["choiceLabels"] == ["Tự động", "Bán tự động", ""]
        # The stored values are what the page saves; only the words changed.
        assert mode["choices"] == ["auto", "semi_auto", ""]
        assert json.loads(json.dumps(self._payload())) == self._payload()

    def test_a_kept_unknown_value_reads_as_itself(self):
        _track, mode = self._payload({"mode": "turbo"})["fields"]

        assert mode["choices"][-1] == "turbo"
        assert mode["choiceLabels"][-1] == "turbo"
        assert len(mode["choiceLabels"]) == len(mode["choices"])


class TestADeclaredStep:
    """``Field(step=…)``: a grid the kind's own step cannot give."""

    @pytest.mark.parametrize("step", [0, -0.1])
    def test_a_step_that_moves_nowhere_is_refused_when_written_by_hand(self, step):
        with pytest.raises(ValueError, match="step"):
            _field(kind="float", minimum=0.0, maximum=1.0, step=step)

    def test_it_replaces_the_kinds_step(self):
        field = _field(kind="float", minimum=0.3, maximum=0.95, step=0.05)

        assert field_payload(field, 0.6)["step"] == 0.05

    def test_without_one_the_kinds_step_applies(self):
        field = _field(kind="float", minimum=0.3, maximum=0.95)

        assert field_payload(field, 0.6)["step"] == 0.1

    def test_it_decides_whether_the_range_can_be_dragged(self):
        # 0..10 is 100 tenths, a slider; in thousandths it is 10,000 stops nobody could aim at.
        coarse = _field(kind="float", minimum=0.0, maximum=10.0)
        fine = _field(kind="float", minimum=0.0, maximum=10.0, step=0.001)

        assert (control_for(coarse), control_for(fine)) == ("slider", "number")


class TestSections:
    def test_the_heading_travels_in_the_current_language(self):
        field = _field(kind="bool", section=Text("Recording", "Ghi âm"))
        i18n.set_language("vi")

        assert field_payload(field, True)["section"] == "Ghi âm"

    def test_a_field_without_one_sends_an_empty_heading(self):
        assert field_payload(_field(), "x")["section"] == ""

    def test_a_track_takes_its_leads_section(self):
        lead = _field(
            key="low",
            kind="float",
            minimum=0.0,
            maximum=1.0,
            section="Grades",
            bands=Bands(
                title="Track",
                cutoffs=("low",),
                bands=(
                    Band(key="a", label="A", on="x"),
                    Band(key="b", label="B", on="y"),
                ),
            ),
        )
        toggles = [
            _field(key=key, kind="choice", choices=(on, "no"))
            for key, on in (("a", "x"), ("b", "y"))
        ]

        (track,) = panel_payload(
            plugin_id="p", name="P", fields=[lead, *toggles], values={}
        )["fields"]

        assert (track["control"], track["section"]) == ("bands", "Grades")


class TestRequires:
    """``Field(requires=…)``: greyed while a switch on the same panel is off."""

    _SWITCH = ConfigField(
        key="show", label=Text("Show it", "Hiện nó"), kind="bool", default=True
    )

    def _rows(self, *fields: ConfigField) -> dict[str, dict]:
        payload = panel_payload(plugin_id="p", name="P", fields=list(fields), values={})
        return {row["key"]: row for row in payload["fields"]}

    def test_a_field_names_the_switch_and_its_label(self):
        rows = self._rows(self._SWITCH, _field(key="where", requires="show"))

        assert rows["where"]["requires"] == "show"
        assert rows["where"]["requiresLabel"] == "Show it"

    def test_the_label_follows_the_language(self):
        i18n.set_language("vi")

        rows = self._rows(self._SWITCH, _field(key="where", requires="show"))

        assert rows["where"]["requiresLabel"] == "Hiện nó"

    def test_a_switch_that_is_not_on_the_panel_is_ignored(self):
        rows = self._rows(_field(key="where", requires="show"))

        assert "requires" not in rows["where"]

    def test_only_a_switch_can_be_depended_on(self):
        rows = self._rows(_field(key="name"), _field(key="where", requires="name"))

        assert "requires" not in rows["where"]

    def test_a_field_cannot_depend_on_itself(self):
        rows = self._rows(_field(key="show", kind="bool", requires="show"))

        assert "requires" not in rows["show"]

    def test_the_switch_itself_carries_no_dependency(self):
        rows = self._rows(self._SWITCH, _field(key="where", requires="show"))

        assert "requires" not in rows["show"]


class TestRequiresAChoice:
    """``Field(requires="mode=auto")``: greyed unless that value of a choice is picked."""

    _MODE = ConfigField(
        key="mode",
        label=Text("Mode", "Chế độ"),
        kind="choice",
        default="manual",
        choices=("manual", "auto"),
        choice_labels={"auto": Text("Hands-free", "Rảnh tay")},
    )

    def _rows(self, *fields: ConfigField) -> dict[str, dict]:
        payload = panel_payload(plugin_id="p", name="P", fields=list(fields), values={})
        return {row["key"]: row for row in payload["fields"]}

    def test_it_names_the_choice_the_value_and_their_words(self):
        rows = self._rows(self._MODE, _field(key="wait", requires="mode=auto"))

        assert rows["wait"]["requires"] == "mode"
        assert rows["wait"]["requiresValue"] == "auto"
        assert rows["wait"]["requiresLabel"] == "Mode"
        assert rows["wait"]["requiresChoice"] == "Hands-free"

    def test_the_words_follow_the_language(self):
        i18n.set_language("vi")

        rows = self._rows(self._MODE, _field(key="wait", requires="mode=auto"))

        assert (rows["wait"]["requiresLabel"], rows["wait"]["requiresChoice"]) == (
            "Chế độ",
            "Rảnh tay",
        )

    def test_it_may_act_under_several_values(self):
        rows = self._rows(self._MODE, _field(key="wait", requires="mode=auto|manual"))

        assert rows["wait"]["requiresValue"] == "auto|manual"
        assert rows["wait"]["requiresChoice"].startswith("Hands-free / ")

        one_unknown = _field(key="wait", requires="mode=auto|robot")
        assert "requires" not in self._rows(self._MODE, one_unknown)["wait"]

    def test_a_value_the_choice_does_not_offer_is_ignored(self):
        rows = self._rows(self._MODE, _field(key="wait", requires="mode=robot"))

        assert "requires" not in rows["wait"]

    def test_a_value_on_a_switch_is_ignored(self):
        switch = ConfigField(key="show", label="Show", kind="bool", default=True)

        rows = self._rows(switch, _field(key="wait", requires="show=auto"))

        assert "requires" not in rows["wait"]

    def test_a_choice_without_a_value_is_ignored(self):
        rows = self._rows(self._MODE, _field(key="wait", requires="mode"))

        assert "requires" not in rows["wait"]


class TestAShortcut:
    """A key combination: shown as this platform writes it, saved as it is stored."""

    _FIELD = ConfigField(
        key="record", label="Record", kind="shortcut", default="Ctrl+Shift+R"
    )

    def test_it_gets_the_shortcut_control(self):
        assert control_for(self._FIELD) == "shortcut"

    def test_the_stored_value_travels_untouched_beside_its_display(self):
        row = field_payload(
            self._FIELD, "Ctrl+]", describe_shortcut=lambda value: f"<{value}>"
        )

        assert (row["value"], row["display"]) == ("Ctrl+]", "<Ctrl+]>")

    def test_without_a_describer_it_reads_as_stored(self):
        assert field_payload(self._FIELD, "Alt+[")["display"] == "Alt+["

    def test_an_unbound_one_has_nothing_to_describe(self):
        row = field_payload(self._FIELD, "", describe_shortcut=lambda value: "never")

        assert (row["value"], row["display"]) == ("", "")

    def test_the_panel_passes_its_describer_down(self):
        payload = panel_payload(
            plugin_id="p",
            name="P",
            fields=[self._FIELD],
            values={"record": "F9"},
            describe_shortcut=str.lower,
        )

        assert payload["fields"][0]["display"] == "f9"


class TestAPicker:
    """A deck or a note type: the collection's names, and the stored one kept as it is."""

    @staticmethod
    def _choices():
        from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

        return CollectionChoices(decks=("Default", "Words"), note_types=("Basic",))

    def test_a_note_type_gets_the_picker_control(self):
        assert control_for(_field(kind="note_type")) == "picker"

    @pytest.mark.parametrize("kind", ["deck", "subdeck"])
    def test_a_deck_gets_the_deck_picker_never_a_text_box(self, kind):
        assert control_for(_field(kind=kind)) == "deck_picker"

    def test_a_subdeck_picker_offers_the_leaf_names_once_each(self):
        from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

        choices = CollectionChoices(
            decks=("Prep", "Prep::A::1 Learn", "Prep::B::1 Learn", "Prep::A::2 Talk")
        )
        row = field_payload(_field(kind="subdeck"), "1 Learn", choices=choices)

        assert row["options"] == ["1 Learn", "2 Talk"]
        assert row["leaf"] is True

    def test_a_full_deck_picker_is_not_a_leaf_one(self):
        assert field_payload(_field(kind="deck"), "Default")["leaf"] is False

    def test_it_offers_the_collections_names_for_its_kind(self):
        row = field_payload(_field(kind="deck"), "Words", choices=self._choices())

        assert row["options"] == ["Default", "Words"]

    def test_a_stored_name_the_collection_lacks_is_still_the_value(self):
        row = field_payload(_field(kind="deck"), "Gone::Away", choices=self._choices())

        assert row["value"] == "Gone::Away"
        assert "Gone::Away" not in row["options"]

    def test_whether_a_new_name_may_be_typed_travels(self):
        open_ended = _field(kind="note_type", allow_new=True)

        assert field_payload(open_ended, "")["allowNew"] is True
        assert field_payload(_field(kind="note_type"), "")["allowNew"] is False

    def test_without_the_collection_it_offers_nothing(self):
        assert field_payload(_field(kind="deck"), "Default")["options"] == []

    def test_the_panel_passes_the_collection_down(self):
        payload = panel_payload(
            plugin_id="p",
            name="P",
            fields=[_field(key="deck", kind="deck")],
            values={},
            choices=self._choices(),
        )

        assert payload["fields"][0]["options"] == ["Default", "Words"]


class TestAFieldPicker:
    """One field of the note type it is drawn for, a lost one kept and marked."""

    _FIELD = _field(kind="note_field", blank_label=Text("(none)", "(không có)"))

    def test_it_gets_the_field_picker_control(self):
        assert control_for(self._FIELD) == "field_picker"

    def test_it_offers_the_blank_then_the_note_types_fields(self):
        row = field_payload(self._FIELD, "Back", note_fields=("Front", "Back"))

        assert row["options"] == [
            {"value": "", "label": "(none)", "stale": False},
            {"value": "Front", "label": "Front", "stale": False},
            {"value": "Back", "label": "Back", "stale": False},
        ]

    def test_a_field_the_note_type_no_longer_has_is_kept_and_marked(self):
        row = field_payload(self._FIELD, "Say", note_fields=("Front", "Back"))

        assert row["value"] == "Say"
        assert row["options"][-1]["value"] == "Say"
        assert row["options"][-1]["stale"] is True

    def test_the_blank_speaks_the_current_language(self):
        i18n.set_language("vi")
        try:
            row = field_payload(self._FIELD, "", note_fields=("Front",))
        finally:
            i18n.set_language("en")

        assert row["options"][0]["label"] == "(không có)"


class TestSeveralFields:
    """Several fields of the note type, in order, stored comma-joined."""

    _FIELD = _field(kind="note_fields", blank_label=Text("(none)", "(không có)"))

    def test_it_gets_the_fields_picker_control(self):
        assert control_for(self._FIELD) == "fields_picker"

    def test_the_stored_fields_are_its_chips_in_their_order(self):
        row = field_payload(self._FIELD, "Say, Back", note_fields=("Back", "Say"))

        assert [chip["value"] for chip in row["chosen"]] == ["Say", "Back"]
        assert row["options"] == ["Back", "Say"]

    def test_a_field_the_note_type_lacks_is_a_marked_chip(self):
        row = field_payload(self._FIELD, "Back, Say", note_fields=("Back",))

        assert [chip["stale"] for chip in row["chosen"]] == [False, True]

    def test_none_chosen_says_what_that_means(self):
        row = field_payload(self._FIELD, "", note_fields=("Back",))

        assert (row["chosen"], row["blankLabel"]) == ([], "(none)")


class TestANoteTypeMap:
    """A setting per note type: the rows, each entry's form built with its own fields."""

    _MAP = _field(
        key="note_types",
        kind="note_type_map",
        entry_fields=(
            ConfigField("answer", "Answer", "note_fields", default="Back"),
            ConfigField("lang", "Language", "choice", default="", choices=("", "en")),
        ),
    )

    @staticmethod
    def _choices():
        from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

        return CollectionChoices(
            note_types=("Basic", "Cloze"),
            fields_by_note_type={"Basic": ("Front", "Back"), "Cloze": ("Text",)},
        )

    def test_it_gets_the_map_control(self):
        assert control_for(self._MAP) == "note_type_map"

    def test_the_table_travels_as_its_rows_not_as_a_value(self):
        row = field_payload(
            self._MAP, {"Basic": {"answer": "Front"}}, choices=self._choices()
        )

        assert row["value"] is None
        assert [entry["name"] for entry in row["noteTypes"]] == ["Basic", "Cloze"]

    def test_each_entry_is_a_form_of_rows_like_the_panels_own(self):
        row = field_payload(
            self._MAP, {"Basic": {"answer": "Front"}}, choices=self._choices()
        )
        basic = row["noteTypes"][0]["fields"]

        assert [(f["key"], f["control"]) for f in basic] == [
            ("answer", "fields_picker"),
            ("lang", "segmented"),
        ]
        assert [chip["value"] for chip in basic[0]["chosen"]] == ["Front"]
        assert basic[0]["options"] == ["Front", "Back"]

    def test_a_new_entrys_pickers_offer_that_note_types_fields(self):
        row = field_payload(self._MAP, {}, choices=self._choices())
        cloze = row["noteTypes"][1]["fields"][0]

        assert (cloze["options"], cloze["chosen"]) == (["Text"], [])

    def test_the_payload_is_json(self):
        json.dumps(
            panel_payload(
                plugin_id="p",
                name="P",
                fields=[self._MAP],
                values={"note_types": {"Basic": {}, "Odd": "x"}},
                choices=self._choices(),
            )
        )


class TestTheUiHints:
    """``unit``, ``format``, ``choice_help`` and ``off_label`` travel to the page as words."""

    def test_a_number_carries_its_unit_and_format(self):
        payload = field_payload(
            _field(kind="float", default=3.0, minimum=0, maximum=120, unit="s"), 3.0
        )

        assert (payload["control"], payload["unit"], payload["format"]) == (
            "number",
            "s",
            "",
        )

    def test_a_slider_carries_its_format(self):
        payload = field_payload(
            _field(kind="float", minimum=0.0, maximum=1.0, format="percent"), 0.7
        )

        assert (payload["control"], payload["format"]) == ("slider", "percent")

    def test_each_choice_carries_its_line_index_for_index(self):
        field = _field(
            kind="choice",
            default="a",
            choices=("a", "b"),
            choice_help={"b": Text("Does B", "Làm B")},
        )

        payload = field_payload(field, "c")

        # The stored value it does not know is kept as a choice, with no line of its own.
        assert payload["choices"] == ["a", "b", "c"]
        assert payload["choiceHelp"] == ["", "Does B", ""]

    def test_a_choice_without_lines_carries_none(self):
        payload = field_payload(_field(kind="choice", choices=("a", "b")), "a")

        assert "choiceHelp" not in payload

    def test_a_number_whose_0_means_never_says_so_and_what_on_brings_back(self):
        field = _field(
            kind="int", default=7, minimum=0, maximum=3650, off_label="Never"
        )

        payload = field_payload(field, 0)

        assert (payload["offLabel"], payload["onValue"], payload["value"]) == (
            "Never",
            7,
            0,
        )

    def test_with_a_default_of_0_on_brings_back_one_step(self):
        field = _field(
            kind="int", default=0, minimum=0, maximum=3650, off_label="Never"
        )

        assert field_payload(field, 0)["onValue"] == 1

    def test_a_declared_on_value_wins_over_the_default(self):
        field = _field(
            kind="int",
            default=0,
            minimum=0,
            maximum=3650,
            off_label="Never",
            on_value=7.0,
        )

        assert field_payload(field, 0)["onValue"] == 7

    def test_overdue_guards_switches_come_on_at_a_week_and_a_month(self):
        from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings

        fields = {f.key: f for f in schema_from_model(OverdueGuardSettings)}

        assert field_payload(fields["force_again_after_days"], 0)["onValue"] == 7
        assert field_payload(fields["hard_cap_days"], 0)["onValue"] == 30

    def test_the_words_are_in_the_page_language(self):
        i18n.set_language("vi")
        field = _field(
            kind="int",
            default=7,
            minimum=0,
            maximum=3650,
            unit=Text("days", "ngày"),
            off_label=Text("Never", "Không bao giờ"),
        )

        payload = field_payload(field, 7)

        assert (payload["unit"], payload["offLabel"]) == ("ngày", "Không bao giờ")


class TestAModelField:
    """A ``model_source``: the shared single-list control, its provider saved beside its model."""

    _FIELD = ConfigField(
        "recheck_model",
        Text("Re-check with", "Kiểm tra lại bằng"),
        "model_source",
        "",
        model_kind="stt",
        provider_key="recheck_provider",
    )

    def test_it_is_drawn_by_the_two_source_control(self):
        assert control_for(self._FIELD) == "model_source"

    def test_it_carries_both_halves_and_what_the_control_offers(self):
        from omnia.gui.shell.settings.form.choices.model import ModelChoices

        payload = field_payload(
            self._FIELD,
            "whisper-large-v3",
            provider="custom:infer",
            models=ModelChoices(endpoints=("custom:infer",)),
        )

        assert (payload["value"], payload["provider"], payload["providerKey"]) == (
            "whisper-large-v3",
            "custom:infer",
            "recheck_provider",
        )
        # One ordered list, no Builtin/Remote split (ADR-073): the endpoint is first and live.
        providers = payload["sources"]["providers"]
        assert providers[0]["id"] == "custom:infer"
        assert providers[0]["live"] is True
        assert "inherit" not in payload["sources"]
        assert payload["labels"]["provider"] == "Provider"
        json.dumps(payload)

    def test_omnias_default_is_offered_only_by_a_field_that_allows_it(self):
        from dataclasses import replace

        from omnia.gui.shell.settings.form.choices.model import ModelChoices

        models = ModelChoices(defaults={"stt": {"provider": "openai", "model": ""}})
        payload = field_payload(
            replace(self._FIELD, offers_default=True), "", models=models
        )

        assert payload["sources"]["inherit"] == {"label": "Omnia’s default — OpenAI"}

    def test_the_panel_reads_the_provider_from_its_own_key(self):
        payload = panel_payload(
            plugin_id="va",
            name="Voice Answer",
            fields=[self._FIELD],
            values={"recheck_provider": "faster_whisper", "recheck_model": "medium"},
        )

        (field,) = payload["fields"]
        assert (field["provider"], field["value"]) == ("faster_whisper", "medium")

    def test_its_words_follow_the_interface_language(self):
        try:
            i18n.set_language("vi")
            payload = field_payload(self._FIELD, "")
        finally:
            i18n.set_language("en")
        assert payload["label"] == "Kiểm tra lại bằng"
        assert payload["labels"]["inherit"] == "Mặc định của Omnia"


class TestTheItemsHidingTick:
    """ "Hide" and its seconds ride on "Fields whose items move on", a note type's own."""

    @staticmethod
    def _rows(for_scope: bool) -> dict:
        from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin

        payload = panel_payload(
            plugin_id="voice_answer",
            name="Voice Answer",
            fields=VoiceAnswerPlugin().config_schema(),
            values={},
            for_scope=for_scope,
        )
        return {row["key"]: row for row in payload["fields"]}

    def test_on_a_note_types_form_it_is_on_the_items_row(self):
        rows = self._rows(for_scope=True)

        tick = rows["done_items"]["companion"]
        assert (tick["key"], tick["label"]) == ("done_hide_items", "Hide")
        seconds = tick["inline"]
        assert (seconds["key"], seconds["value"]) == ("done_hide_seconds", 4)
        assert seconds["spin"] is True and seconds["requires"] == "done_hide_items"
        assert "done_hide_seconds" not in rows
        assert "done_hide_items" not in rows

    def test_the_features_own_page_draws_neither(self):
        rows = self._rows(for_scope=False)

        assert rows["done_items"]["control"] == "scope_note"
        assert "companion" not in rows["done_items"]
        assert "done_hide_seconds" not in rows
        assert "done_hide_items" not in rows
