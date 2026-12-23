"""Tests for :func:`omnia.core.components.config.schema.schema_from_model`.

Locks the model → :class:`ConfigField` mapping the generic settings form relies on: type →
kind (bool/int/float/text/secret/choice), ``description`` → help, ``ge``/``le`` → bounds, the
field default, and that complex fields (typed lists/dicts, nested models) are skipped.
"""

from __future__ import annotations

import enum
from typing import Literal, Optional

import pytest
from pydantic import BaseModel, Field

from omnia.core.components.config.fields import Band, Bands, ConfigField, Group
from omnia.core.components.config.schema import schema_from_model


class _Color(enum.Enum):
    RED = "red"
    BLUE = "blue"


class _Nested(BaseModel):
    x: int = 0


class _Sample(BaseModel):
    flag: bool = True
    count: int = Field(2, ge=0, le=10, description="how many")
    ratio: float = Field(0.5, ge=0.0, le=1.0)
    name: str = ""
    api_key: str = ""
    access_token: str = ""
    mode: Literal["a", "b"] = "a"
    color: _Color = _Color.RED
    # Complex fields — must be skipped by the deriver.
    mapping: dict[str, _Nested] = Field(default_factory=dict)
    items: list[_Nested] = Field(default_factory=list)
    nested: _Nested = Field(default_factory=_Nested)


def _by_key(model: type[BaseModel]) -> dict[str, object]:
    return {field.key: field for field in schema_from_model(model)}


class TestSchemaFromModel:
    def test_maps_scalar_kinds(self):
        fields = _by_key(_Sample)
        assert fields["flag"].kind == "bool"
        assert fields["count"].kind == "int"
        assert fields["ratio"].kind == "float"
        assert fields["name"].kind == "text"

    def test_str_named_like_credential_is_secret(self):
        fields = _by_key(_Sample)
        assert fields["api_key"].kind == "secret"
        assert fields["access_token"].kind == "secret"

    def test_literal_becomes_choice(self):
        fields = _by_key(_Sample)
        assert fields["mode"].kind == "choice"
        assert fields["mode"].choices == ("a", "b")

    def test_enum_becomes_choice(self):
        fields = _by_key(_Sample)
        assert fields["color"].kind == "choice"
        assert fields["color"].choices == ("red", "blue")

    def test_description_becomes_help(self):
        fields = _by_key(_Sample)
        assert fields["count"].help == "how many"
        assert fields["flag"].help == ""

    def test_ge_le_become_bounds(self):
        fields = _by_key(_Sample)
        assert fields["count"].minimum == 0
        assert fields["count"].maximum == 10
        assert fields["ratio"].minimum == 0.0
        assert fields["ratio"].maximum == 1.0

    def test_default_is_carried(self):
        fields = _by_key(_Sample)
        assert fields["flag"].default is True
        assert fields["count"].default == 2
        assert fields["mode"].default == "a"

    def test_complex_fields_are_skipped(self):
        keys = set(_by_key(_Sample))
        assert "mapping" not in keys  # typed dict
        assert "items" not in keys  # typed list
        assert "nested" not in keys  # nested model

    def test_order_follows_declaration(self):
        keys = [field.key for field in schema_from_model(_Sample)]
        assert keys == [
            "flag",
            "count",
            "ratio",
            "name",
            "api_key",
            "access_token",
            "mode",
            "color",
        ]


class _OnlyComplex(BaseModel):
    items: list = Field(default_factory=list)
    mapping: dict = Field(default_factory=dict)


class _OptionalScalar(BaseModel):
    note: Optional[int] = None


class _Grouped(BaseModel):
    shown: bool = Field(True, section="Main")
    folded: bool = Field(True, section=Group("Advanced", collapsible=True))
    open_group: bool = Field(True, section=Group("Plain"))


class TestAGroupHeading:
    def test_a_collapsible_group_is_its_title_and_folds(self):
        fields = _by_key(_Grouped)

        assert (fields["folded"].section, fields["folded"].collapsible) == (
            "Advanced",
            True,
        )

    def test_a_plain_heading_and_a_group_that_does_not_fold_stay_open(self):
        fields = _by_key(_Grouped)

        assert (fields["shown"].section, fields["shown"].collapsible) == ("Main", False)
        assert (fields["open_group"].section, fields["open_group"].collapsible) == (
            "Plain",
            False,
        )


class TestSchemaEdgeCases:
    def test_bare_list_and_dict_are_skipped(self):
        assert schema_from_model(_OnlyComplex) == []

    def test_optional_scalar_still_rendered(self):
        fields = _by_key(_OptionalScalar)
        assert fields["note"].kind == "int"


class _ColorSample(BaseModel):
    text_color: str = "#c62828"
    color_token: str = ""  # 'token' is a secret hint AND 'color' — secret must win
    label: str = ""  # plain text (no colour/secret hint)


class TestColorDetection:
    def test_str_named_like_colour_is_color(self):
        assert _by_key(_ColorSample)["text_color"].kind == "color"

    def test_secret_hint_wins_over_colour(self):
        # A name matching both is a secret: the secret check runs before the colour check.
        assert _by_key(_ColorSample)["color_token"].kind == "secret"

    def test_plain_str_is_still_text(self):
        assert _by_key(_ColorSample)["label"].kind == "text"


class TestSchemaAgainstPluginModels:
    def test_answer_grading_pass_ease_is_choice(self):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        fields = _by_key(AnswerGradingSettings)
        assert fields["pass_ease"].kind == "choice"
        assert fields["pass_ease"].choices == ("good", "no")
        assert fields["threshold"].minimum == 0.0
        assert fields["threshold"].maximum == 1.0

    def test_a_note_maintenance_field_option_is_a_field_picker(self):
        from omnia.plugins.editing.note_maintenance.tasks.reformat_synonyms.rewrite import (
            ReformatSynonymsConfig,
        )

        assert _by_key(ReformatSynonymsConfig)["field"].kind == "note_field"

    def test_answer_grading_declares_a_bands_track_per_section(self):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings

        fields = _by_key(AnswerGradingSettings)
        typing = fields["threshold"].bands
        choice = fields["choice_hard_from"].bands

        assert typing is not None and choice is not None
        assert typing.cutoffs == ("again_threshold", "threshold", "high_threshold")
        assert choice.cutoffs == ("choice_hard_from", "choice_good_from")
        assert [f.key for f in fields.values() if f.bands is not None] == [
            "threshold",
            "choice_hard_from",
        ]


class _Banded(BaseModel):
    low: float = Field(0.2, ge=0.0, le=1.0)
    mid: float = Field(
        0.5,
        ge=0.0,
        le=1.0,
        bands=Bands(
            title="Track",
            cutoffs=("low", "mid"),
            bands=(Band("a", "A", "a"), Band("b", "B", "b"), Band("c", "C", "c")),
        ),
    )
    wrong: float = Field(0.5, ge=0.0, le=1.0, bands="not a Bands")


class TestBandsDeclaration:
    def test_a_bands_declaration_reaches_the_config_field(self):
        spec = _by_key(_Banded)["mid"].bands

        assert isinstance(spec, Bands)
        assert spec.title == "Track"

    def test_a_field_without_one_has_none(self):
        assert _by_key(_Banded)["low"].bands is None

    def test_anything_else_under_that_name_is_ignored(self):
        assert _by_key(_Banded)["wrong"].bands is None

    def test_auto_flip_per_deck_is_skipped(self):
        from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings

        keys = set(_by_key(AutoFlipSettings))
        assert "per_deck" not in keys
        assert {"delay_question_seconds", "wait_for_audio"} <= keys


class _Offered(BaseModel):
    language: str = Field("English", choices=("English", "French"))
    free: str = ""


def test_str_field_with_choices_renders_as_a_dropdown():
    fields = {f.key: f for f in schema_from_model(_Offered)}
    assert fields["language"].kind == "choice"
    assert fields["language"].choices == ("English", "French")
    assert fields["free"].kind == "text"


def test_str_field_with_choices_still_loads_a_value_outside_them():
    # ADR-010: the dropdown is presentation only; a value another build saved still loads.
    assert _Offered(language="vi").language == "vi"


class _Presented(BaseModel):
    on: bool = Field(True, section="Main")
    rate: float = Field(0.5, ge=0.3, le=0.95, step=0.05, section="Main", requires="on")
    plain: int = Field(1, ge=0, le=9)
    bad_step: float = Field(0.5, ge=0.0, le=1.0, step="fine")
    zero_step: float = Field(0.5, ge=0.0, le=1.0, step=0)
    bool_step: float = Field(0.5, ge=0.0, le=1.0, step=True)
    bad_section: str = Field("", section=5, requires=None)


class TestPresentationExtras:
    """``step``, ``section`` and ``requires`` ride on ``Field`` extras into the ConfigField."""

    def test_each_extra_reaches_the_config_field(self):
        rate = _by_key(_Presented)["rate"]

        assert (rate.step, rate.section, rate.requires) == (0.05, "Main", "on")

    def test_a_field_without_them_has_the_neutral_values(self):
        plain = _by_key(_Presented)["plain"]

        assert (plain.step, plain.section, plain.requires) == (None, "", "")

    def test_a_step_that_is_not_a_positive_number_is_dropped(self):
        fields = _by_key(_Presented)

        assert fields["bad_step"].step is None
        assert fields["zero_step"].step is None
        assert fields["bool_step"].step is None

    def test_a_section_or_requires_of_the_wrong_type_is_dropped(self):
        field = _by_key(_Presented)["bad_section"]

        assert (field.section, field.requires) == ("", "")

    def test_a_section_keeps_its_text_pair(self):
        from omnia.core.language.i18n import Text

        class _Model(BaseModel):
            x: bool = Field(True, section=Text("Recording", "Ghi âm"))

        section = _by_key(_Model)["x"].section

        assert isinstance(section, Text) and section.vi == "Ghi âm"


class _Kinds(enum.Enum):
    KEYS = "shortcut"
    FIELD = "note_field"


class _Rendered(BaseModel):
    keys: str = Field("Ctrl+R", renders_as="shortcut")
    keys_by_enum: str = Field("F9", renders_as=_Kinds.KEYS)
    a_field: str = Field("Back", renders_as=_Kinds.FIELD)
    plain_word: str = Field("x", renders_as="scalar")
    picked: str = Field("a", choices=("a", "b"), renders_as="shortcut")


class _Misdeclared(BaseModel):
    keys: str = Field("F9", renders_as="keyboard")


class TestRendersAs:
    """``Field(renders_as=<kind>)``: what a ``str`` means when its type cannot say (ADR-042)."""

    def test_a_kind_name_sets_the_kind(self):
        assert _by_key(_Rendered)["keys"].kind == "shortcut"

    def test_an_enum_whose_value_is_a_kind_does_too(self):
        assert _by_key(_Rendered)["keys_by_enum"].kind == "shortcut"

    def test_note_maintenances_option_kinds_are_kinds_too(self):
        assert _by_key(_Rendered)["a_field"].kind == "note_field"

    def test_scalar_keeps_the_inferred_kind(self):
        assert _by_key(_Rendered)["plain_word"].kind == "text"

    def test_a_value_that_names_no_kind_is_refused(self):
        # Our own source is wrong; drawn as a text box, the typo would hide.
        with pytest.raises(ValueError, match="keyboard"):
            schema_from_model(_Misdeclared)

    def test_the_declared_kind_drops_the_offered_choices(self):
        field = _by_key(_Rendered)["picked"]

        assert (field.kind, field.choices) == ("shortcut", ())

    def test_the_stored_type_does_not_change(self):
        assert _Rendered(keys="Shift+]").keys == "Shift+]"


class _Collection(BaseModel):
    deck: str = Field("Default", renders_as="deck", allow_new=True)
    note_type: str = Field("Basic", renders_as="note_type")
    loose: str = Field("x", renders_as="deck", allow_new="yes")


class TestCollectionKinds:
    def test_a_deck_and_a_note_type_are_their_own_kinds(self):
        fields = _by_key(_Collection)

        assert (fields["deck"].kind, fields["note_type"].kind) == ("deck", "note_type")

    def test_allow_new_is_read_only_when_it_is_true(self):
        fields = _by_key(_Collection)

        assert fields["deck"].allow_new is True
        assert fields["note_type"].allow_new is False
        assert fields["loose"].allow_new is False


class _Entry(BaseModel):
    answer: str = Field("", renders_as="note_fields", blank_label="Detect")
    phrases: str = Field("KeyPhrases", renders_as="note_field")


class _PerNoteType(BaseModel):
    note_types: dict = Field(
        default_factory=dict, renders_as="note_type_map", entry_model=_Entry
    )
    per_deck: dict = Field(default_factory=dict)


class _MapWithoutEntry(BaseModel):
    note_types: dict = Field(default_factory=dict, renders_as="note_type_map")


class TestNoteTypeMaps:
    def test_a_declared_map_is_drawn_although_it_is_a_dict(self):
        fields = _by_key(_PerNoteType)

        assert fields["note_types"].kind == "note_type_map"
        assert "per_deck" not in fields

    def test_its_entry_is_the_entry_models_own_schema(self):
        entry = {f.key: f for f in _by_key(_PerNoteType)["note_types"].entry_fields}

        assert (entry["answer"].kind, entry["phrases"].kind) == (
            "note_fields",
            "note_field",
        )
        assert entry["phrases"].default == "KeyPhrases"

    def test_a_blank_label_says_what_an_empty_choice_means(self):
        entry = {f.key: f for f in _by_key(_PerNoteType)["note_types"].entry_fields}

        assert entry["answer"].blank_label == "Detect"
        assert entry["phrases"].blank_label == ""

    def test_a_map_declared_without_its_entry_is_refused(self):
        with pytest.raises(ValueError, match="entry fields"):
            schema_from_model(_MapWithoutEntry)

    def test_only_a_map_carries_entry_fields(self):
        assert all(not f.entry_fields for f in schema_from_model(_Entry))


class _Hinted(BaseModel):
    delay: float = Field(3.0, ge=0, le=120, unit="s")
    ratio: float = Field(0.8, ge=0, le=10, format="multiplier")
    share: float = Field(0.7, ge=0, le=1, format="percent")
    mode: Literal["a", "b"] = Field("a", choice_help={"a": "Does A", "b": "Does B"})
    after: int = Field(7, ge=0, le=3650, unit="days", off_label="Never")
    later: int = Field(0, ge=0, le=3650, off_label="Never", on_value=7)
    wrong: float = Field(
        1.0, unit=3, format="fraction", choice_help=["a"], off_label=False, on_value="7"
    )


class TestUiHints:
    """``unit``, ``format``, ``choice_help`` and ``off_label`` say how a field is DRAWN."""

    def test_each_hint_reaches_the_config_field(self):
        fields = _by_key(_Hinted)

        assert fields["delay"].unit == "s"
        assert fields["ratio"].format == "multiplier"
        assert fields["share"].format == "percent"
        assert fields["mode"].choice_help == {"a": "Does A", "b": "Does B"}
        assert (fields["after"].unit, fields["after"].off_label) == ("days", "Never")
        assert (fields["after"].on_value, fields["later"].on_value) == (None, 7.0)

    def test_a_field_without_them_has_the_neutral_values(self):
        plain = _by_key(_Sample)["count"]

        assert (plain.unit, plain.format, plain.choice_help, plain.off_label) == (
            "",
            "",
            None,
            "",
        )

    def test_a_hint_of_the_wrong_shape_is_dropped(self):
        wrong = _by_key(_Hinted)["wrong"]

        assert (wrong.unit, wrong.format, wrong.choice_help, wrong.off_label) == (
            "",
            "",
            None,
            "",
        )
        assert wrong.on_value is None

    def test_a_unit_keeps_its_text_pair(self):
        from omnia.core.language.i18n import Text

        class _Model(BaseModel):
            x: int = Field(2, unit=Text("days", "ngày"))

        unit = _by_key(_Model)["x"].unit

        assert isinstance(unit, Text) and unit.vi == "ngày"

    def test_the_stored_value_is_untouched(self):
        assert _Hinted(share=0.75).share == 0.75


class TestAFormatOfOurOwnThatIsWrong:
    def test_a_hand_written_field_with_an_unknown_format_is_refused(self):
        with pytest.raises(ValueError, match="number format"):
            ConfigField("x", "X", "float", 1.0, format="fraction")


class _Chosen(BaseModel):
    voice_provider: str = ""
    voice_model: str = Field(
        "", renders_as="model_source", model_kind="tts", provider_key="voice_provider"
    )
    ai_provider: str = ""
    ai_model: str = Field(
        "",
        renders_as="model_source",
        model_kind="text",
        provider_key="ai_provider",
        offers_default=True,
    )


class TestAModelChoice:
    """``renders_as="model_source"``: a provider and its model, one control, two keys."""

    def test_the_model_field_carries_its_kind_and_where_its_provider_is(self):
        field = _by_key(_Chosen)["voice_model"]

        assert (field.kind, field.model_kind, field.provider_key) == (
            "model_source",
            "tts",
            "voice_provider",
        )
        assert field.offers_default is False

    def test_omnias_default_is_offered_only_when_declared(self):
        assert _by_key(_Chosen)["ai_model"].offers_default is True

    def test_the_provider_half_is_not_a_row_of_its_own(self):
        # Drawn alone, it could be set to a provider the model beside it does not belong to.
        assert list(_by_key(_Chosen)) == ["voice_model", "ai_model"]

    def test_a_choice_without_a_kind_or_a_provider_key_is_refused(self):
        class _Half(BaseModel):
            model: str = Field("", renders_as="model_source", model_kind="tts")

        with pytest.raises(ValueError, match="model_kind and a provider_key"):
            schema_from_model(_Half)

    def test_a_kind_the_control_cannot_offer_is_refused(self):
        with pytest.raises(ValueError, match="model_kind"):
            ConfigField("m", "M", "model_source", model_kind="video", provider_key="p")

    def test_the_stored_types_do_not_change(self):
        stored = _Chosen(voice_provider="piper", voice_model="en_US-amy")

        assert (stored.voice_provider, stored.voice_model) == ("piper", "en_US-amy")


class _FlaggedPerNoteType(BaseModel):
    delay: float = Field(3.0, per_note_type=True)
    shortcut: str = ""
    odd: int = Field(1, per_note_type="yes")


class TestPerNoteType:
    def test_the_flag_is_carried_into_the_field(self):
        fields = {f.key: f for f in schema_from_model(_FlaggedPerNoteType)}
        assert fields["delay"].per_note_type is True

    def test_it_defaults_to_false_and_only_a_literal_true_counts(self):
        fields = {f.key: f for f in schema_from_model(_FlaggedPerNoteType)}
        assert fields["shortcut"].per_note_type is False
        assert fields["odd"].per_note_type is False


class _Scale(BaseModel):
    level: str = Field(
        "c", choices=("a", "b", "c", "d", "e"), segmented=True, title="Level"
    )
    other: str = Field("a", choices=("a", "b", "c", "d"))


def test_a_long_choice_asks_to_be_segmented_only_when_it_says_so():
    fields = {field.key: field for field in schema_from_model(_Scale)}
    assert fields["level"].segmented is True
    assert fields["other"].segmented is False


class _StandIn(BaseModel):
    model: str = Field(
        "",
        renders_as="model_source",
        model_kind="score",
        provider_key="provider",
        guide="voice-answer/README.md#which-models",
        guide_label="Which models? →",
    )
    provider: str = ""
    own_model: str = Field(
        "",
        per_note_type=True,
        scoped_only=True,
        stands_in_for="model",
        renders_as="model_source",
        model_kind="score",
        provider_key="own_provider",
        offers_default=True,
    )
    own_provider: str = Field("", per_note_type=True, scoped_only=True)


class TestAStandIn:
    """A note type's own model row stands in for the shared one (ADR-115)."""

    def test_its_shared_row_and_its_link_words_are_read(self):
        fields = {field.key: field for field in schema_from_model(_StandIn)}
        assert fields["own_model"].stands_in_for == "model"
        assert fields["model"].guide_label == "Which models? →"
        # The provider halves are the controls' own, never rows.
        assert set(fields) == {"model", "own_model"}

    def test_a_stand_in_with_a_feature_wide_value_is_refused(self):
        with pytest.raises(ValueError, match="scoped_only"):
            ConfigField(key="x", label="X", kind="text", stands_in_for="model")


class _Checked(BaseModel):
    microphone: str = Field("", action_label="Check level…")
    plain: str = Field("", action_label=3)


def test_a_field_may_declare_a_button_under_its_control():
    fields = {field.key: field for field in schema_from_model(_Checked)}

    assert fields["microphone"].action_label == "Check level…"
    # A wrong shape costs the button, never the field.
    assert fields["plain"].action_label == ""


class _SharedNote(BaseModel):
    threshold: float = Field(0.5, requires="phrases", shared_note="Only with phrases")
    plain: float = Field(0.5, shared_note=3)


class TestASharedNote:
    def test_a_row_says_where_it_acts_on_the_features_own_page(self):
        fields = {field.key: field for field in schema_from_model(_SharedNote)}

        assert fields["threshold"].shared_note == "Only with phrases"
        # A wrong shape costs the line, never the field.
        assert fields["plain"].shared_note == ""


def _headset_line(values) -> str:
    return f"Listening with {values.get('microphone') or 'the default'}"


class _Status(BaseModel):
    headset: str = Field("off", status_from=_headset_line)
    plain: str = Field("off", status_from="not a reader")


class TestAStatusLine:
    def test_a_row_may_read_a_line_about_this_computer(self):
        fields = {field.key: field for field in schema_from_model(_Status)}

        assert fields["headset"].status_from is _headset_line
        # A wrong shape costs the line, never the field.
        assert fields["plain"].status_from is None


class _Sources(BaseModel):
    move_on: list = Field(
        default_factory=list, renders_as="item_sources", rules_folder="voice_rules"
    )
    plain_list: list = Field(default_factory=list)


class _SourcesWithoutFolder(BaseModel):
    move_on: list = Field(default_factory=list, renders_as="item_sources")


class TestItemSources:
    def test_a_declared_list_of_item_sources_is_drawn(self):
        fields = _by_key(_Sources)

        assert fields["move_on"].kind == "item_sources"
        assert "plain_list" not in fields

    def test_its_rules_folder_is_read(self):
        assert _by_key(_Sources)["move_on"].rules_folder == "voice_rules"

    def test_one_declared_without_a_rules_folder_is_refused(self):
        with pytest.raises(ValueError, match="rules_folder"):
            schema_from_model(_SourcesWithoutFolder)
