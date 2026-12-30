"""What a card's back says aloud about its items, read from its settings, as steps (TODO 58)."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.items_aloud import AloudSetup, Step
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import (
    AFTER_CLIP_MS,
    AROUND_ITEM_MS,
    ASK_AFTER_MS,
    ITEM,
    PAUSE,
    PROMPT,
    PROMPT_SPEED,
)
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.wording import (
    ANSWER_IS,
)

_ALL_ON = {
    "done_aloud": True,
    "done_aloud_ask": True,
    "done_aloud_result": True,
    "done_aloud_make_sounds": True,
}


class TestTheSettings:
    def test_everything_is_off_and_the_wait_is_three_tenths_by_default(self):
        settings = VoiceAnswerSettings()
        setup = AloudSetup.of(settings)

        assert (settings.done_aloud, settings.done_aloud_ask) == (False, False)
        assert (settings.done_aloud_result, settings.done_aloud_make_sounds) == (
            False,
            False,
        )
        assert settings.done_aloud_ask_pause_seconds == 0.3
        assert setup == AloudSetup(ask_pause_ms=300)
        assert not setup.speaks

    def test_the_children_act_only_under_the_parent(self):
        values = {**_ALL_ON, "done_aloud": False}
        setup = AloudSetup.of(VoiceAnswerSettings(**values))

        assert (setup.asks, setup.says_result, setup.makes_sounds) == (
            False,
            False,
            False,
        )

    def test_making_sounds_acts_only_under_saying_the_result(self):
        values = {**_ALL_ON, "done_aloud_result": False}
        setup = AloudSetup.of(VoiceAnswerSettings(**values))

        assert setup.asks and not setup.makes_sounds

    def test_the_fixed_timings_are_not_settings(self):
        assert (ASK_AFTER_MS, AFTER_CLIP_MS, AROUND_ITEM_MS, PROMPT_SPEED) == (
            900,
            500,
            200,
            1.1,
        )


class TestTheSteps:
    def test_before_a_listen_a_pause_the_prompt_then_the_rows_wait(self):
        values = {**_ALL_ON, "done_aloud_ask_pause_seconds": 0.7}
        setup = AloudSetup.of(VoiceAnswerSettings(**values))

        assert setup.before_listening("Say a synonym to move on") == (
            Step(PAUSE, ASK_AFTER_MS),
            Step(PROMPT, text="Say a synonym to move on"),
            Step(PAUSE, 700),
        )

    def test_once_asked_on_the_back_only_a_short_pause_is_left(self):
        setup = AloudSetup.of(VoiceAnswerSettings(**_ALL_ON))

        assert setup.before_listening("Say a synonym to move on", asked=True) == (
            Step(PAUSE, AFTER_CLIP_MS),
        )

    def test_no_words_or_no_asking_is_no_step(self):
        setup = AloudSetup.of(VoiceAnswerSettings(**_ALL_ON))

        assert setup.before_listening("") == ()
        assert setup.before_listening("", asked=True) == ()
        assert AloudSetup().before_listening("Say a synonym to move on") == ()

    def test_after_an_item_a_pause_its_sound_and_a_pause(self):
        setup = AloudSetup.of(VoiceAnswerSettings(**_ALL_ON))

        assert setup.after_item("courageous") == (
            Step(PAUSE, 200),
            Step(ITEM, text="courageous"),
            Step(PAUSE, 200),
        )
        assert setup.after_item("") == ()
        assert AloudSetup().after_item("courageous") == ()

    def test_without_reading_it_back_nothing_follows_correct_but_the_answer_is_given(
        self,
    ):
        setup = AloudSetup.of(VoiceAnswerSettings(**_ALL_ON, done_aloud_item=False))

        assert setup.says_result
        assert setup.after_item("courageous") == ()
        assert setup.giving("courageous")[-2] == Step(ITEM, text="courageous")

    def test_once_the_tries_ran_out_the_answer_is_then_the_item(self):
        setup = AloudSetup.of(VoiceAnswerSettings(**_ALL_ON))

        assert setup.giving("courageous") == (
            Step(PAUSE, 200),
            Step(PROMPT, text=ANSWER_IS),
            Step(PAUSE, 200),
            Step(ITEM, text="courageous"),
            Step(PAUSE, 200),
        )
        assert ANSWER_IS == "The answer is"
        assert AloudSetup().giving("courageous") == ()


class TestTheSoundModelOfTheCard:
    def test_blank_is_voice_answers_and_a_picked_one_keeps_its_voice(self):
        shared = AloudSetup.of(VoiceAnswerSettings())
        own = AloudSetup.of(
            VoiceAnswerSettings(
                own_sound_provider="edge_tts", own_sound_voice="en-GB-HollieNeural"
            )
        )

        assert shared.sound.inherits
        assert (own.sound.provider, own.sound.voice) == (
            "edge_tts",
            "en-GB-HollieNeural",
        )
