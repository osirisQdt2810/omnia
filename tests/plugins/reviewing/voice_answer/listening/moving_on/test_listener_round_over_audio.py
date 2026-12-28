"""A round answered while the card's own audio plays (ADR-170), headless: it goes in its usual order
and time, nothing of Omnia's is heard, the card's audio is never stopped, round 2 comes at once
where it is answered over the audio too, and the card moves on only once its audio has ended.
Said, it needs headphones; typed, it does not. A round without it waits, as ever.
"""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.listening.moving_on.listener import TYPING
from omnia.plugins.reviewing.voice_answer.listening.moving_on.speaker import SILENT_MS
from omnia.plugins.reviewing.voice_answer.panel.view import RECORDING, WAITING
from tests.plugins.reviewing.voice_answer.listening.moving_on.test_listener_at_once import (
    _AGAIN,
    _ROUNDS,
    RIGHT,
    WRONG,
    _Rig,
)

_ONE = {**_ROUNDS, "done_over_audio": True}
_BOTH = {**_ONE, "done2_over_audio": True}
_ASKED = {**_BOTH, "done_aloud_ask": True}
_AUDIO = ["perturb.mp3"]


def _step(rig: _Rig) -> list[int]:
    """The waits due now, run once each: how long each was."""
    due = [t for t in rig.bridge.timers if t[0] < 5000]
    rig.bridge.timers.clear()
    for _ms, callback in due:
        callback()
    return [ms for ms, _callback in due]


class TestSaid:
    def test_it_listens_as_the_back_shows_over_the_audio(self):
        rig = _Rig(**_BOTH).show(audio=_AUDIO)

        assert rig.mic and rig.done.action == "done"
        assert rig.told == [] and rig.bridge.stops == 0

    @pytest.mark.parametrize("values", [_ROUNDS, {**_ROUNDS, "done2_over_audio": True}])
    def test_a_round_without_it_waits_for_the_audio(self, values):
        rig = _Rig(**values).show(audio=_AUDIO)
        assert not rig.mic

        rig.end_clip()
        assert rig.mic

    def test_on_speakers_it_waits_for_the_audio(self):
        rig = _Rig(headphones=False, **_BOTH).show(audio=_AUDIO)
        assert not rig.mic

        rig.end_clip()
        assert rig.mic

    def test_the_prompt_takes_its_time_without_a_sound(self):
        rig = _Rig(**_ASKED)
        rig.player.play(_AUDIO)
        rig.done.on_answer(rig.bridge.card)

        waits = []
        while not rig.mic:
            waits += _step(rig)

        assert SILENT_MS in waits  # the prompt's own time
        assert rig.aloud.asked and rig.bridge.played == []
        assert rig.bridge.stops == 0

    def test_wrong_shows_its_mark_in_silence_and_listens_on(self):
        rig = _Rig(**_BOTH).show(audio=_AUDIO)

        rig.say("table")

        assert rig.shown == "✗ table" and rig.mic
        rig.fire()
        assert rig.told == [] and rig.mic and rig.bridge.stops == 0

    def test_right_leads_to_round_two_at_once_and_the_last_waits_for_the_audio(self):
        rig = _Rig(**_BOTH).show(audio=_AUDIO)

        rig.say("disturb")
        assert rig.mic and rig.done.round == 2 and rig.shown == "✓ disturb"
        rig.say("calm")
        rig.fire()
        assert rig.shown == "✓ calm" and not rig.mic
        assert (rig.told, rig.moved_on, rig.done.phase) == ([], False, WAITING)
        assert rig.bridge.stops == 0

        rig.end_clip()
        assert rig.moved_on and rig.told == []

    def test_a_round_two_without_it_waits_for_the_audio(self):
        rig = _Rig(**_ONE).show(audio=_AUDIO)

        rig.say("disturb")
        rig.fire()
        assert not rig.mic and rig.done.round == 2

        rig.end_clip()
        rig.finish()
        assert rig.mic
        rig.say("calm")
        rig.finish()
        assert rig.moved_on

    def test_without_opening_on_the_mark_the_silent_clips_are_waited_for(self):
        rig = _Rig(**_BOTH, speak_at_once=False).show(audio=_AUDIO)

        rig.say("disturb")
        assert not rig.mic
        rig.fire()

        assert rig.mic and rig.done.round == 2 and rig.told == []

    def test_the_audio_ending_meanwhile_gives_omnia_its_voice_back(self):
        rig = _Rig(**_BOTH).show(audio=_AUDIO)
        rig.speak("table")

        rig.end_clip()
        assert rig.done.phase == RECORDING
        rig.pause()

        assert rig.told == [WRONG] and rig.mic

    def test_played_again_it_keeps_listening(self):
        rig = _Rig(**_BOTH).show()

        rig.replay()
        rig.fire()

        assert rig.mic
        rig.say("disturb")
        assert rig.told == [] and rig.done.round == 2

    def test_done_waits_for_the_audio_too(self):
        rig = _Rig(**_BOTH).show(audio=_AUDIO)

        rig.say("done")
        rig.fire()
        assert not rig.moved_on and not rig.mic

        rig.end_clip()
        assert rig.moved_on

    def test_out_of_tries_the_last_round_waits_for_the_audio(self):
        rig = _Rig(**_BOTH, done2_tries=1).show(audio=_AUDIO)
        rig.say("disturb")

        rig.say("table")
        rig.fire()
        assert not rig.moved_on and rig.told == []

        rig.end_clip()
        assert rig.moved_on

    def test_a_press_never_stops_the_cards_audio(self):
        rig = _Rig(**_ASKED)
        rig.player.play(_AUDIO)
        rig.done.on_answer(rig.bridge.card)
        while SILENT_MS not in [ms for ms, _callback in rig.bridge.timers]:
            _step(rig)

        rig.done.toggle()  # skips the silent prompt

        assert rig.mic and rig.bridge.stops == 0 and rig.player.current is not None

    def test_leaving_the_card_drops_a_silent_clip(self):
        rig = _Rig(**_BOTH, speak_at_once=False).show(audio=_AUDIO)
        rig.say("disturb")

        rig.done.cancel()
        rig.fire()

        assert not rig.mic and rig.bridge.stops == 0


class TestAfterSayingItAgain:
    def test_said_right_round_one_comes_at_once(self):
        rig = _Rig(first="disturb", **{**_AGAIN, **_BOTH}).show(audio=_AUDIO)

        rig.say("perturb")

        assert rig.mic and rig.done.action == "done" and rig.shown == "✓ perturb"
        rig.say("disturb")
        rig.say("calm")
        rig.fire()
        assert rig.told == [] and not rig.moved_on
        rig.end_clip()
        assert rig.moved_on

    def test_the_audio_over_all_is_said_as_ever(self):
        rig = _Rig(first="disturb", **{**_AGAIN, **_BOTH}).show(audio=_AUDIO)
        rig.end_clip()

        rig.say("perturb")

        assert rig.told == [RIGHT] and rig.mic


class TestTyped:
    @staticmethod
    def _typed(*, headphones: bool = True, **values) -> _Rig:
        rig = _Rig(headphones=headphones, **values)
        rig.keyboard = True
        return rig.show(audio=_AUDIO)

    @pytest.mark.parametrize("headphones", [True, False])
    def test_the_bar_comes_at_once_on_speakers_too(self, headphones):
        rig = self._typed(headphones=headphones, **_ASKED)

        assert rig.done.phase == TYPING and not rig.mic
        assert rig.told == []

    def test_both_rounds_are_typed_while_it_plays_and_the_card_waits(self):
        rig = self._typed(headphones=False, **_ASKED)

        assert rig.done.typed("disturb, unsettle")["right"]
        rig.fire()
        assert rig.done.phase == TYPING and rig.done.round == 2
        assert not rig.done.typed("table")["right"]
        rig.fire()
        assert rig.done.typed("calm")["right"]
        rig.fire()
        assert rig.told == [] and not rig.moved_on and rig.bridge.stops == 0

        rig.end_clip()
        assert rig.moved_on

    def test_a_round_two_without_it_brings_its_bar_after_the_audio(self):
        rig = self._typed(**_ONE)

        assert rig.done.typed("disturb")["right"]
        rig.fire()
        assert rig.done.phase == WAITING

        rig.end_clip()
        rig.finish()
        assert rig.done.phase == TYPING and rig.done.round == 2
