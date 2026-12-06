"""What an omnia-infer serves now, each model with its mode (``ServedSelection``, ADR-067)."""

from __future__ import annotations

import pytest

from omnia.core.runtime.omnia_infer.report import ServedModel, ServedSelection


class TestReading:
    def test_a_04_selection_runs_every_model_in_its_one_mode(self):
        selection = ServedSelection.parse(
            {"mode": "gpu", "text": "q", "stt": ["whisper-small.en"]}
        )

        assert selection.first("text") == ServedModel("q", "gpu")
        assert selection.served("stt") == (ServedModel("whisper-small.en", "gpu"),)
        assert not selection.per_model

    def test_a_05_selection_names_a_mode_per_model(self):
        selection = ServedSelection.parse(
            {
                "text": {"model": "q", "mode": "gpu"},
                "stt": [{"model": "whisper-small.en", "mode": "cpu"}],
                "image": {"model": "sdxl-turbo", "mode": "gpu"},
            }
        )

        assert selection.mode_of("text", "q") == "gpu"
        assert selection.mode_of("stt", "whisper-small.en") == "cpu"
        assert selection.first("image") == ServedModel("sdxl-turbo", "gpu")
        assert selection.per_model

    def test_its_choices_beside_the_04_keys_win(self):
        # A 0.5 server keeps the 0.4 keys for older clients; ``choices`` has each mode.
        selection = ServedSelection.parse(
            {
                "mode": "gpu",
                "text": "q",
                "stt": ["whisper-small.en"],
                "choices": {
                    "text": {"model": "q", "mode": "gpu", "runs_on": "gpu"},
                    "stt": [
                        {"model": "whisper-small.en", "mode": "gpu", "runs_on": "cpu"}
                    ],
                },
                "on_gpu": ["q"],
            }
        )

        assert selection.first("text") == ServedModel("q", "gpu", "gpu")
        assert selection.first("stt") == ServedModel("whisper-small.en", "gpu", "cpu")
        assert selection.per_model
        assert selection.on_gpu == ("q",)

    def test_an_04_selection_says_nothing_of_the_gpu(self):
        assert ServedSelection.parse({"mode": "gpu", "text": "q"}).on_gpu is None

    def test_an_entry_without_its_own_mode_runs_in_the_servers(self):
        selection = ServedSelection.parse(
            {"mode": "cpu", "text": {"model": "q"}, "stt": []}
        )

        assert selection.mode_of("text", "q") == "cpu"
        assert not selection.per_model

    @pytest.mark.parametrize(
        "raw",
        [None, 3, {"text": {"id": "x"}}, {"text": 5, "stt": "s"}, {"stt": [1, ""]}],
    )
    def test_a_malformed_selection_reads_as_nothing_served(self, raw):
        selection = ServedSelection.parse(raw)

        assert selection.served("text") == () and selection.served("stt") == ()

    def test_a_model_is_selected_once_per_kind(self):
        selection = ServedSelection.parse(
            {"stt": [{"model": "a", "mode": "cpu"}, {"model": "a", "mode": "gpu"}]}
        )

        assert selection.served("stt") == (ServedModel("a", "cpu"),)


class TestNaming:
    def test_only_kinds_the_answer_names_are_named(self):
        raw = {"text": "", "choices": {"stt": []}}

        assert ServedSelection.names(raw, "text")
        assert ServedSelection.names(raw, "stt")
        assert not ServedSelection.names(raw, "image")
        assert not ServedSelection.names(None, "text")


class TestThePayload:
    def test_it_keeps_the_04_keys_and_adds_every_model_with_its_mode(self):
        payload = ServedSelection.parse(
            {"text": {"model": "q", "mode": "gpu"}, "stt": []}
        ).payload()

        assert payload == {
            "mode": "",
            "text": "q",
            "image": "",
            "stt": [],
            "models": {"text": [{"model": "q", "mode": "gpu"}], "image": [], "stt": []},
            "per_model": True,
        }


class TestA05ServerWithNothingChosen:
    def test_a_null_text_choice_is_nothing_served(self):
        # 0.5.0 as shipped: a kind with no model is `null` (speech `[]`).
        selection = ServedSelection.parse(
            {
                "mode": "cpu",
                "text": "",
                "stt": [],
                "choices": {"text": None, "stt": []},
                "on_gpu": [],
            }
        )

        assert selection.served("text") == () and selection.served("stt") == ()
        assert selection.per_model and selection.on_gpu == ()
