"""``feedback/verdict/announcer``: the verdict clip and its pause, put in front of the answer's
sounds through Anki's ``reviewer_will_play_answer_sounds``."""

from __future__ import annotations

import random
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import pytest

from omnia.plugins.reviewing.voice_answer.cards.spoken_verdict import (
    SpokenVerdictSetup,
)
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    VerdictAnnouncer,
    VerdictClips,
)
from tests.plugins.reviewing.voice_answer.feedback.verdict.test_clips import _FOLDER
from tests.plugins.reviewing.voice_answer.feedback.verdict.test_judge import (
    _phrases,
    _said,
)

_CARD = SimpleNamespace(id=7)


class _FakeCard:
    """A card whose ``answer_av_tags()``/``question_av_tags()`` IS the list handed in.

    Mirrors Anki's ``Card.answer_av_tags()``: it returns the same cached list object every
    call, so mutating what ``answer_sounds`` is given mutates what a later ``play:a:N`` click
    would index too (TODO 45).
    """

    def __init__(self, answer_tags: list, question_tags: Optional[list] = None) -> None:
        self.id = 7
        self._answer_tags = answer_tags
        self._question_tags = question_tags if question_tags is not None else []

    def answer_av_tags(self) -> list:
        return self._answer_tags

    def question_av_tags(self) -> list:
        return self._question_tags


def _announcer(
    tmp_path: Path, result, requeue=None, run_js=None, **setup
) -> VerdictAnnouncer:
    settings = SimpleNamespace(
        say_verdict=setup.get("say", True),
        verdict_pause_seconds=setup.get("pause", 1.0),
        verdict_when_correct=setup.get("when_correct", False),
    )
    return VerdictAnnouncer(
        lambda card: result,
        lambda card: SpokenVerdictSetup.of(settings),
        VerdictClips(_FOLDER, tmp_path, random.Random(3)),
        lambda path: ("tag", Path(path).name),
        requeue,
        run_js,
    )


class TestTheHook:
    def test_a_wrong_answer_is_said_then_the_pause_then_the_card_s_audio(
        self, tmp_path
    ):
        sounds = ["card-audio"]
        _announcer(tmp_path, _said("pounds")).answer_sounds(_CARD, sounds)

        (kind, clip), pause, rest = sounds[0], sounds[1], sounds[2:]
        assert kind == "tag" and clip in {
            n for n, _w in VerdictClips.WORDS["incorrect"]
        }
        assert pause == ("tag", "silence-1000ms.wav") and rest == ["card-audio"]

    def test_it_plays_when_the_deck_does_not_autoplay(self, tmp_path):
        # Anki hands the hook an empty list then, and plays whatever it holds after.
        sounds: list = []
        _announcer(tmp_path, _phrases(True, False)).answer_sounds(_CARD, sounds)
        assert len(sounds) == 2

    def test_the_pause_follows_the_setting(self, tmp_path):
        sounds: list = []
        _announcer(tmp_path, _said("x"), pause=2.5).answer_sounds(_CARD, sounds)
        assert sounds[1] == ("tag", "silence-2500ms.wav")

    def test_a_correct_answer_is_said_only_when_asked(self, tmp_path):
        quiet: list = []
        _announcer(tmp_path, _said("pounce")).answer_sounds(_CARD, quiet)
        said: list = []
        _announcer(tmp_path, _said("pounce"), when_correct=True).answer_sounds(
            _CARD, said
        )
        assert quiet == []
        assert said[0][1] in {n for n, _w in VerdictClips.WORDS["correct"]}

    def test_no_answer_is_said(self, tmp_path):
        sounds: list = []
        _announcer(tmp_path, _said("")).answer_sounds(_CARD, sounds)
        assert sounds[0][1] in {"no-answer.mp3", "didnt-hear.mp3"}

    def test_off_or_no_spoken_answer_says_nothing(self, tmp_path):
        off: list = []
        _announcer(tmp_path, _said("x"), say=False).answer_sounds(_CARD, off)
        none: list = []
        _announcer(tmp_path, None).answer_sounds(_CARD, none)
        assert off == [] and none == []

    def test_a_verdict_that_cannot_be_written_leaves_the_audio_alone(self, tmp_path):
        blocked = tmp_path / "file"
        blocked.write_text("not a folder")
        announcer = VerdictAnnouncer(
            lambda card: _said("x"),
            lambda card: SpokenVerdictSetup(say=True),
            VerdictClips(_FOLDER, blocked / "cache"),
            lambda path: path,
        )
        sounds = ["card-audio"]
        announcer.answer_sounds(_CARD, sounds)
        assert sounds == ["card-audio"]


class TestRestoringTheCardsOwnTags:
    """TODO 45: ``answer_sounds`` mutates the card's own cached list; ``restore`` undoes it."""

    def test_restore_undoes_the_prepend_and_index_0_maps_to_the_cards_audio(
        self, tmp_path
    ):
        card = _FakeCard(["card-audio"])
        announcer = _announcer(tmp_path, _said("pounds"))

        announcer.answer_sounds(card, card.answer_av_tags())
        assert (
            len(card.answer_av_tags()) == 3
        )  # verdict, pause, card-audio: still mutated

        announcer.restore(card)

        assert card.answer_av_tags() == ["card-audio"]
        assert card.answer_av_tags()[0] == "card-audio"

    def test_restore_is_a_no_op_once_already_restored(self, tmp_path):
        card = _FakeCard(["card-audio"])
        announcer = _announcer(tmp_path, _said("pounds"))
        announcer.answer_sounds(card, card.answer_av_tags())
        announcer.restore(card)

        announcer.restore(
            card
        )  # a second call (e.g. a second subscriber) changes nothing

        assert card.answer_av_tags() == ["card-audio"]

    def test_no_verdict_leaves_nothing_pending_to_restore(self, tmp_path):
        card = _FakeCard(["card-audio"])
        announcer = _announcer(tmp_path, _said("x"), say=False)
        announcer.answer_sounds(card, card.answer_av_tags())

        announcer.restore(card)

        assert card.answer_av_tags() == ["card-audio"]


class TestSwallowingATemplatesAutoClick:
    """TODO 44: a note type's own auto-click must not cut the verdict/pause sequence short."""

    _PASS = (False, None)

    def _queued(self, tmp_path, verdict="pounds", card_audio="card-audio"):
        card = _FakeCard([card_audio])
        announcer = _announcer(tmp_path, _said(verdict))
        announcer.answer_sounds(card, card.answer_av_tags())
        announcer.restore(
            card
        )  # Anki restores the tags before any JS message can arrive
        return announcer, card

    def test_a_click_on_the_cards_own_tag_is_swallowed_while_still_queued(
        self, tmp_path
    ):
        announcer, _card = self._queued(tmp_path)

        result = announcer.on_js_message(self._PASS, "play:a:0", None)

        assert result == (True, None)

    def test_a_template_click_on_the_first_clip_drops_the_rest_of_the_cards_audio(
        self, tmp_path
    ):
        # The template auto-clicks its first replay button: without the verdict that click
        # would play the word alone, so the example sentence after it must not play either.
        queued: list = []
        card = _FakeCard(["word-audio", "example-audio"])
        announcer = _announcer(tmp_path, _said("taxis"), requeue=queued.extend)
        announcer.answer_sounds(card, card.answer_av_tags())
        announcer.restore(card)

        assert announcer.on_js_message(self._PASS, "play:a:0", None) == (True, None)
        assert queued[-1] == "word-audio"
        assert "example-audio" not in queued
        assert queued[0][1].startswith("silence-")

    def test_a_click_after_the_sequence_ends_plays_normally(self, tmp_path):
        announcer, _card = self._queued(tmp_path)
        # The verdict clip, the pause, then the card's own audio, each finishing in turn.
        announcer.clip_ended()
        announcer.clip_ended()
        announcer.clip_ended()

        result = announcer.on_js_message(self._PASS, "play:a:0", None)

        assert result is self._PASS

    def test_a_click_on_a_question_side_tag_still_queued_is_swallowed_too(
        self, tmp_path
    ):
        # A deck that replays the question audio on the answer side queues it as well; the
        # card's `question_av_tags()` is what a `play:q:N` click indexes.
        card = _FakeCard(["front-audio", "card-audio"], question_tags=["front-audio"])
        announcer = _announcer(tmp_path, _said("pounds"))
        announcer.answer_sounds(card, card.answer_av_tags())
        announcer.restore(card)

        assert announcer.on_js_message(self._PASS, "play:q:0", None) == (True, None)

    def test_reset_drops_the_queue_a_new_side_is_never_held_up_by_the_last_one(
        self, tmp_path
    ):
        announcer, _card = self._queued(tmp_path)

        announcer.reset()

        assert announcer.on_js_message(self._PASS, "play:a:0", None) is self._PASS

    def test_an_unrelated_click_passes_through(self, tmp_path):
        announcer, _card = self._queued(tmp_path)

        assert announcer.on_js_message(self._PASS, "ans", None) is self._PASS
        assert announcer.on_js_message(self._PASS, "play:a:99", None) is self._PASS

    def test_no_verdict_never_swallows_a_click(self, tmp_path):
        card = _FakeCard(["card-audio"])
        announcer = _announcer(tmp_path, _said("x"), say=False)
        announcer.answer_sounds(card, card.answer_av_tags())
        announcer.restore(card)

        assert announcer.on_js_message(self._PASS, "play:a:0", None) is self._PASS


class TestTheTemplatesOwnAudioWaits:
    """A template that plays its own HTML5 audio waits for the verdict and its pause."""

    def _said(self, tmp_path, result=None):
        ran: list[str] = []
        announcer = _announcer(tmp_path, result or _said("pounds"), run_js=ran.append)
        card = _FakeCard([])
        announcer.answer_sounds(card, card.answer_av_tags())
        return announcer, card, ran

    def test_the_answer_side_holds_its_plays_while_the_verdict_is_said(self, tmp_path):
        announcer, card, _ran = self._said(tmp_path)

        js = announcer.answer_js(card)

        # The verdict (2 s at most), the 1 s pause, and 2 s to spare: never silent for ever.
        assert js.endswith("window.__omniaMediaWatch.hold(5000);")

    def test_they_go_once_the_verdict_and_its_pause_have_ended(self, tmp_path):
        announcer, _card, ran = self._said(tmp_path)

        announcer.clip_ended()  # the verdict
        assert ran == []
        announcer.clip_ended()  # the pause

        assert ran == [
            "if (window.__omniaMediaWatch) { window.__omniaMediaWatch.release(); }"
        ]
        announcer.clip_ended()  # the card's own clips play on, released once
        announcer.reset()
        assert len(ran) == 1

    def test_it_tells_once_that_the_verdict_and_its_pause_were_said(self, tmp_path):
        told: list[bool] = []
        announcer = _announcer(tmp_path, _said("pounds"))
        announcer._on_said = lambda: told.append(announcer.saying)
        card = _FakeCard(["card-audio"])
        assert not announcer.saying
        announcer.answer_sounds(card, card.answer_av_tags())

        announcer.clip_ended()  # the verdict
        assert announcer.saying and told == []
        announcer.clip_ended()  # the pause
        announcer.clip_ended()  # the card's own

        assert told == [False]

    def test_a_new_side_drops_them_unplayed(self, tmp_path):
        announcer, _card, ran = self._said(tmp_path)

        announcer.reset()

        assert ran == [
            "if (window.__omniaMediaWatch) { window.__omniaMediaWatch.cancel(); }"
        ]

    def test_nothing_is_held_without_a_verdict(self, tmp_path):
        ran: list[str] = []
        announcer = _announcer(tmp_path, None, run_js=ran.append)
        card = _FakeCard([])
        announcer.answer_sounds(card, card.answer_av_tags())

        assert announcer.answer_js(card) == ""
        announcer.clip_ended()
        announcer.reset()
        assert ran == []

    def test_nothing_is_held_on_another_card(self, tmp_path):
        announcer, _card, _ran = self._said(tmp_path)

        assert announcer.answer_js(_FakeCard([])) == ""

    def test_without_a_way_to_run_a_script_nothing_is_held(self, tmp_path):
        announcer = _announcer(tmp_path, _said("pounds"))
        card = _FakeCard([])
        announcer.answer_sounds(card, card.answer_av_tags())

        assert announcer.answer_js(card) == ""


class TestAHeadsetSwitchingBack:
    """Right after a take on a Bluetooth headset switching back, its silence goes first: the
    verdict is heard whole, and the sequence is still exactly what the player plays."""

    class _Clock:
        now = 10.0

        def __call__(self) -> float:
            return self.now

    @pytest.fixture(autouse=True)
    def _no_wrap(self, monkeypatch):
        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "wrap_audio_play", lambda *_a: None)
        monkeypatch.setattr(anki_compat, "subscribe_hook", lambda *_a: None)

    def _held(self, tmp_path, run_js=None):
        from omnia.core.intelligence.speech.audio.headset import AudioSettle

        clock = self._Clock()
        # Speakers it cannot read: the fixed wait (0.8 s), so the numbers below are known.
        settle = AudioSettle(
            tmp_path / "settle",
            lambda _ms, _then: None,
            output=lambda: None,
            clock=clock,
            tag=lambda path: ("tag", Path(path).name),
        )
        settle.install()
        settle.mic_closed()
        announcer = VerdictAnnouncer(
            lambda card: _said("pounds"),
            lambda card: SpokenVerdictSetup(say=True, pause_s=1.0),
            VerdictClips(_FOLDER, tmp_path, random.Random(3)),
            lambda path: ("tag", Path(path).name),
            run_js=run_js,
            settle=settle,
        )
        return announcer, settle

    def test_the_silence_goes_before_the_verdict(self, tmp_path):
        announcer, settle = self._held(tmp_path)
        sounds = ["card-audio"]

        announcer.answer_sounds(_CARD, sounds)

        assert sounds[0] == ("tag", "settle-300s.wav")
        assert sounds[2] == ("tag", "silence-1000ms.wav") and sounds[3] == "card-audio"
        # The player's own wrap sees it held already: nothing more goes in front.
        assert settle.settled(sounds) is sounds

    def test_restore_takes_all_three_away(self, tmp_path):
        announcer, _settle = self._held(tmp_path)
        card = _FakeCard(["card-audio"])

        announcer.answer_sounds(card, card.answer_av_tags())
        announcer.restore(card)

        assert card.answer_av_tags() == ["card-audio"]

    def test_the_templates_own_audio_waits_for_all_three(self, tmp_path):
        ran: list[str] = []
        announcer, _settle = self._held(tmp_path, run_js=ran.append)
        card = _FakeCard([])
        announcer.answer_sounds(card, card.answer_av_tags())

        # The silence (0.8 s), the verdict (2 s at most), the pause, and 2 s to spare.
        assert announcer.answer_js(card).endswith("hold(5800);")
        announcer.clip_ended()  # the silence
        announcer.clip_ended()  # the verdict
        assert ran == []
        announcer.clip_ended()  # the pause
        assert ran == [
            "if (window.__omniaMediaWatch) { window.__omniaMediaWatch.release(); }"
        ]

    def test_once_settled_nothing_goes_first(self, tmp_path):
        announcer, settle = self._held(tmp_path)
        settle.uninstall()
        sounds = ["card-audio"]

        announcer.answer_sounds(_CARD, sounds)

        assert len(sounds) == 3 and sounds[1] == ("tag", "silence-1000ms.wav")
