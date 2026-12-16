"""``CheckOptions`` and ``ModelPick``: a check window's own picks, as both pages draw them."""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.check import CheckOptions, ModelPick


class TestModelPick:
    def test_a_sent_pick_is_tidied(self):
        pick = ModelPick.of(" custom:infer ", "wav2vec2-phonemes-large", "tpu")

        assert pick == ModelPick("custom:infer", "wav2vec2-phonemes-large", "")
        assert pick.chosen and not ModelPick("custom:infer").chosen


class TestCheckOptions:
    def test_a_pick_changes_only_what_was_sent(self):
        options = CheckOptions(hint=False).picked({"listens_to": "sounds"})

        assert (options.hint, options.listens_to, options.hears_sounds) == (
            False,
            "sounds",
            True,
        )

    def test_an_unknown_mode_reads_as_words(self):
        assert CheckOptions.of(True, "vibes", ModelPick()).listens_to == "words"

    def test_a_sounds_pick_is_read_from_the_shared_control(self):
        options = CheckOptions().picked(
            {"sounds": {"provider": "custom:infer", "model": "m", "mode": "cpu"}}
        )

        assert options.sounds == ModelPick("custom:infer", "m", "cpu")

    def test_the_hint_decides_the_prompt(self):
        assert CheckOptions(hint=True).prompt("serve") == "serve"
        assert CheckOptions(hint=False).prompt("serve") == ""

    def test_the_payload_has_the_link_and_the_lock(self):
        picker = {"sources": {}, "labels": {}, "selected": {}, "empty": True}

        words = CheckOptions().payload(picker)
        sounds = CheckOptions(listens_to="sounds").payload(picker, locked=True)

        assert words["sounds"] is None and words["locked"] is False
        assert sounds["sounds"] == picker and sounds["locked"] is True
        assert sounds["labels"]["keys_link"] == (
            "Download a sounds model in AI settings → Keys"
        )
