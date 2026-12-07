"""``SelectionPlan``: a pick merged into what the server serves, as one selection update."""

from __future__ import annotations

from omnia.core.intelligence.providers.infer import SelectionPlan
from omnia.core.system.native_runtimes.omnia_infer import ServedSelection
from tests.core.system.native_runtimes.omnia_infer.report import samples

_SERVED = ServedSelection.read(
    samples.selection(
        {
            "text": {"model": "qwen3-4b", "mode": "gpu"},
            "tts": [
                {"model": "piper-vi", "mode": "cpu"},
                {"model": "kokoro-82m", "mode": "cpu"},
            ],
            "stt": [{"model": "whisper-small.en", "mode": "cpu"}],
        }
    )
)


def _pairs(choices) -> list[tuple[str, str]]:
    return [(c.model, c.mode) for c in choices]


class TestAListKindKeepsTheOthers:
    def test_a_voice_pick_keeps_every_other_voice_model_served(self):
        # Kokoro picked on the card must not unload piper-vi a Smart Notes field uses.
        update = SelectionPlan(_SERVED).choose("tts", "kokoro-82m", "gpu").update()

        assert _pairs(update.tts) == [("kokoro-82m", "gpu"), ("piper-vi", "cpu")]

    def test_a_new_speech_model_joins_the_one_served(self):
        update = SelectionPlan(_SERVED).choose("stt", "whisper-large", "gpu").update()

        assert _pairs(update.stt) == [
            ("whisper-large", "gpu"),
            ("whisper-small.en", "cpu"),
        ]

    def test_dropping_one_keeps_the_rest(self):
        update = SelectionPlan(_SERVED).drop("tts", "piper-vi").update()

        assert _pairs(update.tts) == [("kokoro-82m", "cpu")]

    def test_a_drop_then_a_pick_keeps_the_drop(self):
        update = (
            SelectionPlan(_SERVED)
            .drop("tts", "piper-vi")
            .choose("tts", "vits-vi", "cpu")
            .update()
        )

        assert _pairs(update.tts) == [("vits-vi", "cpu"), ("kokoro-82m", "cpu")]

    def test_two_picks_of_one_kind_keep_both(self):
        update = (
            SelectionPlan(_SERVED)
            .choose("stt", "whisper-large", "gpu")
            .choose("stt", "whisper-base", "cpu")
            .update()
        )

        assert _pairs(update.stt) == [
            ("whisper-base", "cpu"),
            ("whisper-large", "gpu"),
            ("whisper-small.en", "cpu"),
        ]

    def test_a_model_the_server_no_longer_offers_is_not_named_again(self):
        # Re-sending a `filtered` choice is refused 400 model_not_offered, the whole update
        # with it: the new pick would never land.
        served = ServedSelection.read(
            samples.selection(
                {
                    "tts": [
                        {"model": "piper-vi", "mode": "cpu", "filtered": True},
                        {"model": "kokoro-82m", "mode": "cpu"},
                    ]
                }
            )
        )

        update = SelectionPlan(served).choose("tts", "vits-vi", "cpu").update()

        assert _pairs(update.tts) == [("vits-vi", "cpu"), ("kokoro-82m", "cpu")]


class TestASingleKind:
    def test_text_is_replaced(self):
        update = SelectionPlan(_SERVED).choose("text", "qwen3-1.7b", "cpu").update()

        assert (update.text.model, update.text.mode) == ("qwen3-1.7b", "cpu")

    def test_a_kind_not_planned_is_left_as_it_is(self):
        plan = SelectionPlan(_SERVED).choose("text", "q", "cpu")
        update = plan.update()

        assert update.tts is None and update.stt is None and update.image is None
        assert plan.kinds == frozenset({"text"})
