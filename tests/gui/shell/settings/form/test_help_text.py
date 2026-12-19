"""A setting's help as its row shows it: one line, and the rest behind its ⓘ (HelpText)."""

from __future__ import annotations

from omnia.core.components.config.fields import ConfigField
from omnia.gui.shell.settings.form import HelpText, field_payload


class TestTheRowsLine:
    def test_it_is_the_first_sentence(self):
        help_ = HelpText("Then the card flips. 0 flips at once.")

        assert help_.line == "Then the card flips."

    def test_an_abbreviation_or_a_number_does_not_end_it(self):
        help_ = HelpText("A pause, e.g. a breath of 0.6 s, is kept. More here.")

        assert help_.line == "A pause, e.g. a breath of 0.6 s, is kept."

    def test_a_quote_or_a_bracket_opens_the_next_sentence(self):
        assert HelpText("It counts. “Over time” too.").line == "It counts."
        assert HelpText("It counts. (Not always.)").line == "It counts."

    def test_a_first_line_without_an_end_is_the_line_whole(self):
        help_ = HelpText("Which register to start in\n• written: essays")

        assert help_.line == "Which register to start in"


class TestWhatTheInfoMarkerShows:
    def test_help_that_says_more_gives_the_whole_explanation(self):
        text = "Then the card flips.\n• Off: it waits for you."

        assert HelpText(text).info == text

    def test_one_sentence_has_nothing_behind_an_info_marker(self):
        assert HelpText("Slowest speed the shortcuts will go to.").info == ""

    def test_no_help_has_neither(self):
        assert HelpText("").payload() == {"help": "", "info": ""}


class TestTheFieldsPayload:
    def test_a_field_carries_its_line_and_its_info(self):
        field = ConfigField(
            key="delay",
            label="Question shown for",
            kind="float",
            help="Then the card flips. 0 flips at once.",
        )

        payload = field_payload(field, 3.0)

        assert payload["help"] == "Then the card flips."
        assert payload["info"] == "Then the card flips. 0 flips at once."

    def test_a_field_whose_help_is_its_line_gets_no_info(self):
        field = ConfigField(
            key="min_rate", label="Slowest", kind="float", help="Slowest speed."
        )

        assert field_payload(field, 0.5)["info"] == ""

    def test_every_generic_form_field_with_more_to_say_gets_an_info_marker(self):
        import omnia.plugins  # noqa: F401  (registration side effect)
        from omnia.core.registry import registered_features

        marked = []
        for cls in registered_features().values():
            plugin = cls()
            if plugin.has_custom_config_dialog():
                continue
            for field in plugin.config_schema():
                if field_payload(field, field.default)["info"]:
                    marked.append(field.key)

        # Applied generically, not per plugin: fields of several features carry one.
        assert {"delay_question_seconds", "ratio", "llm_feedback"} <= set(marked)


class TestASectionedHelp:
    def test_its_row_line_is_the_first_bullet_not_the_section_title(self):
        help_ = HelpText(
            "What it is\n• How the Scoring model weighs your audio. More here.\n"
            "What it's for\n• Fewer misheard words."
        )

        assert help_.line == "How the Scoring model weighs your audio."
        assert help_.info.startswith("What it is")

    def test_a_vietnamese_section_title_counts_too(self):
        help_ = HelpText("Là gì\n• Cách mô hình chấm âm thanh.\nVí dụ\n• pounce.")

        assert help_.line == "Cách mô hình chấm âm thanh."
