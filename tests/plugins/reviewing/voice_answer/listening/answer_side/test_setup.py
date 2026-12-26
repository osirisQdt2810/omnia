"""How a card listens for "done": its scope's ``done_*`` settings, and the hint it sends."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.answer_side import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.answer_side.cue import Outcome
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import (
    REARM_MS,
    TAKE_MS,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    CARD_1,
    FakeCard,
    PromptedStt,
    scoped,
    scoped_section,
)


class TestTheSettings:
    def test_off_by_default(self):
        assert DoneSetup.of(VoiceAnswerSettings()).enabled is False

    def test_on_and_auto_with_its_own_timings(self):
        setup = DoneSetup.of(
            VoiceAnswerSettings(
                done_enabled=True,
                done_listen_after_seconds=0.5,
                done_end_silence_seconds=0.6,
                done_sensitivity="high",
                done_idle_minutes=2,
                # The question's own timings are not read.
                end_silence_seconds=2.5,
            )
        )

        assert (setup.enabled, setup.hands_free, setup.settle_ms) == (True, True, 500)
        assert setup.idle_ms == 120_000
        timing = setup.endpointing
        assert (timing.end_silence_ms, timing.sensitivity) == (600, "high")
        # A take is 3 s at most, and a listen that hears nothing starts again: not settings.
        assert (timing.max_speech_ms, timing.start_timeout_ms) == (TAKE_MS, REARM_MS)
        assert TAKE_MS == 3000

    def test_a_voice_is_told_from_noise_as_on_the_question(self):
        """The card's own noise handling, its model with it: on the back too."""
        settings = VoiceAnswerSettings(
            done_enabled=True,
            noise_handling="neural",
            vad_provider="custom:home",
            vad_model="silero-vad",
            speech_threshold=0.7,
        )

        back = DoneSetup.of(settings).endpointing.noise

        assert back == Endpointing.from_settings(settings).noise
        assert (back.mode, back.vad_model, back.speech_threshold) == (
            "neural",
            "silero-vad",
            0.7,
        )

    def test_it_pauses_after_five_minutes_of_no_speech_by_default(self):
        assert DoneSetup.of(VoiceAnswerSettings()).idle_ms == 300_000

    def test_manual_is_pressed(self):
        setup = DoneSetup.of(VoiceAnswerSettings(done_enabled=True, done_mode="manual"))

        assert setup.hands_free is False


class TestTheHint:
    @pytest.mark.parametrize("strength", ["light", "sound_alikes", "word_list", "full"])
    def test_done_is_named_while_hint_strength_prompts(self, strength):
        setup = DoneSetup.of(VoiceAnswerSettings(hint_strength=strength))

        assert setup.biased and setup.hint.prompt().text == "done."

    @pytest.mark.parametrize("strength", ["off", "acoustic"])
    def test_nothing_is_sent_while_it_does_not(self, strength):
        setup = DoneSetup.of(VoiceAnswerSettings(hint_strength=strength))

        assert setup.biased is False and setup.hint.prompt().text == ""

    def test_next_is_named_once_the_tries_ran_out(self):
        setup = DoneSetup.of(VoiceAnswerSettings(hint_strength="full")).saying("next")

        assert setup.hint.prompt().text == "next."
        assert setup.prompt("Space")[0] == "Say “next”…"
        assert setup.outcome("Next!", "Next!").move_on
        assert not setup.outcome("done", "done").move_on

    def test_the_former_switch_still_reads(self):
        assert DoneSetup.of(VoiceAnswerSettings(bias_recognition=False)).biased is False


class TestScopes:
    def test_a_note_type_and_a_card_have_their_own(self):
        settings = scoped(
            scoped_section(
                note_type={"done_enabled": True, "done_mode": "manual"},
                cards={CARD_1: {"done_mode": "auto", "hint_strength": "off"}},
            )
        )

        card = DoneSetup.of(settings.for_card(FakeCard()))
        other = DoneSetup.of(settings.for_card(FakeCard(template="Card 2")))
        elsewhere = DoneSetup.of(settings.for_card(FakeCard(note_type_id=99)))

        assert (card.enabled, card.hands_free, card.biased) == (True, True, False)
        assert (other.enabled, other.hands_free, other.biased) == (True, False, True)
        assert elsewhere.enabled is False


#: The items a word card's Synonyms and Antonyms list, said back by a fake matcher.
_ITEMS = ("brave", "courageous", "cowardly")


def _said(text: str):
    return next((item for item in _ITEMS if item in text.casefold()), None)


def _stt(text: str) -> PromptedStt:
    """A speech model that writes ``text``, prompted or not."""
    return PromptedStt(Transcript(text, 0.9, "en"), Transcript(text, 0.9, "en"))


def _with_items(**settings) -> DoneSetup:
    return DoneSetup.of(VoiceAnswerSettings(done_enabled=True, **settings)).with_items(
        _ITEMS, "en-GB", _said
    )


class TestItems:
    def test_none_leave_the_setup_as_it_was(self):
        setup = DoneSetup.of(VoiceAnswerSettings(done_enabled=True))

        assert setup.with_items((), "en", _said) is setup

    def test_an_item_moves_on(self):
        assert _with_items().outcome("Courageous.", "Courageous.").move_on

    def test_done_moves_on_too_while_its_switch_is_on(self):
        assert _with_items().outcome("done", "done").move_on
        assert not _with_items(done_word_too=False).outcome("done", "done").move_on

    def test_another_word_says_it_is_not_one_of_them(self):
        outcome = _with_items().outcome("timid", "timid")

        assert not outcome.move_on
        assert outcome.message == "Not one of them — heard: “timid”"

    def test_nothing_heard_says_nothing(self):
        assert _with_items().outcome("", "") == Outcome()

    def test_a_spoken_take_is_checked_against_its_item_unless_it_says_done(self):
        rechecked = []

        def recheck(heard, audio, language):
            rechecked.append((heard.text, audio, language))
            return Transcript("Brave.", heard.confidence, heard.language)

        setup = DoneSetup.of(VoiceAnswerSettings(done_enabled=True)).with_items(
            _ITEMS, "en-GB", _said, recheck=recheck
        )

        assert setup.hear(_stt("Brav."), b"wav").text == "Brave."
        assert setup.hear(_stt("Done."), b"wav").text == "Done."
        assert rechecked == [("Brav.", b"wav", "en-GB")]

    def test_without_items_the_words_are_todays(self):
        setup = DoneSetup.of(
            VoiceAnswerSettings(done_enabled=True, hint_strength="full")
        )

        assert setup.language == "en"
        assert setup.prompt("Space") == (
            "Say “done”…",
            "Say “done” to move on. Space: check now.",
        )
        assert setup.outcome("timid", "timid").message == (
            "Say “done” to go on — heard: “timid”"
        )

    def test_english_ones_are_heard_in_their_language_and_named_after_the_word(self):
        setup = _with_items(hint_strength="full")

        assert setup.language == "en-GB"
        # The word first: a long list of items is cut at its end, never the word.
        assert setup.hint.card.answers == ("done", *_ITEMS)
        assert setup.hint.card.language == "en-GB"
        assert (
            _with_items(hint_strength="full", done_word_too=False).hint.card.answers
            == _ITEMS
        )

    def test_the_prompt_names_the_items_and_the_word_it_accepts(self):
        assert _with_items().prompt("Space") == (
            "Say an item…",
            "Say one of: brave, courageous, cowardly, or “done”, to move on. Space: "
            "check now.",
        )
        assert _with_items(done_word_too=False).prompt("Space")[1] == (
            "Say one of: brave, courageous, cowardly, to move on. Space: check now."
        )

    def test_many_items_are_cut_in_the_prompt(self):
        items = tuple(f"synonym{n}" for n in range(20))
        setup = DoneSetup(enabled=True).with_items(items, "en", _said)

        title = setup.prompt("Space")[1]

        assert "synonym0, synonym1" in title and "synonym19" not in title
        assert "…, or “done”" in title

    def test_next_keeps_the_items_and_is_always_accepted(self):
        setup = _with_items(done_word_too=False).saying("next")

        assert setup.items == _ITEMS
        assert setup.outcome("Next!", "Next!").move_on
        assert setup.outcome("brave", "brave").move_on
        assert not setup.outcome("done", "done").move_on


class TestTheItemsLanguage:
    def test_english_items_on_a_vietnamese_card_are_english(self):
        assert DoneSetup.items_language(["brave", "fearless"], "vi") == "en"

    def test_the_cards_own_code_is_kept_when_the_guess_agrees(self):
        assert DoneSetup.items_language(["brave"], "en-GB") == "en-GB"
        assert DoneSetup.items_language(["dũng cảm"], "vi") == "vi"

    def test_vietnamese_items_on_an_english_card_are_vietnamese(self):
        assert DoneSetup.items_language(["dũng cảm", "gan dạ"], "en") == "vi"

    def test_an_accented_english_item_stays_english(self):
        assert DoneSetup.items_language(["café"], "en") == "en"

    def test_a_card_in_a_language_it_cannot_tell_keeps_it(self):
        assert DoneSetup.items_language(["mutig"], "de") == "de"

    def test_english_items_are_heard_in_english_beside_done(self):
        setup = DoneSetup(enabled=True).with_items(_ITEMS, "en", _said)

        assert setup.language == "en"

    def test_items_in_another_language_beside_done_let_the_provider_detect(self):
        setup = DoneSetup(enabled=True).with_items(("dũng cảm",), "vi", _said)

        assert setup.language == ""
        assert setup.hint.card.language == ""

    def test_items_alone_are_heard_in_their_language(self):
        setup = DoneSetup(enabled=True, word_too=False).with_items(
            ("dũng cảm",), "vi", _said
        )

        assert setup.language == "vi"
        assert setup.saying("next").language == ""


class TestTheMoveOnLine:
    def test_it_names_the_word_the_items_or_both(self):
        assert DoneSetup().move_on_line() == "Say “done” to move on."
        assert _with_items().move_on_line() == (
            "Say one of: brave, courageous, cowardly, or “done”, to move on."
        )
        assert _with_items(done_word_too=False).move_on_line() == (
            "Say one of: brave, courageous, cowardly, to move on."
        )


class TestSpeakingAloud:
    """What a card's back says aloud about its items (TODO 58)."""

    _ASKS = {"done_aloud": True, "done_aloud_ask": True}

    def _items(self, fields=("Synonyms", "Antonyms"), **settings) -> DoneSetup:
        setup = DoneSetup.of(VoiceAnswerSettings(done_enabled=True, **settings))
        return setup.with_items(_ITEMS, "en", _said, fields)

    def test_the_prompt_names_the_fields_and_done(self):
        assert self._items(**self._ASKS).asking == (
            "Say a synonym, or an antonym, or done, to move on"
        )

    def test_done_is_not_offered_while_it_does_not_move_on(self):
        setup = self._items(**self._ASKS, done_word_too=False)

        assert setup.asking == "Say a synonym, or an antonym, to move on"
        # Out of tries "next" always moves on: it is offered.
        assert setup.saying("next").asking == (
            "Say a synonym, or an antonym, or next, to move on"
        )

    def test_nothing_is_asked_without_items_or_with_asking_off(self):
        no_items = DoneSetup.of(VoiceAnswerSettings(done_enabled=True, **self._ASKS))

        assert no_items.asking == ""
        assert self._items().asking == ""
        assert self._items(done_aloud_ask=True).asking == ""  # the parent is off

    def test_an_item_said_is_named_and_another_word_is_a_miss(self):
        setup = self._items()

        assert setup.outcome("Courageous.", "Courageous.") == Outcome(
            move_on=True, item="courageous"
        )
        assert setup.outcome("done", "done") == Outcome(move_on=True)
        assert setup.outcome("timid", "timid").missed

    def test_without_items_another_word_is_no_miss(self):
        setup = DoneSetup.of(VoiceAnswerSettings(done_enabled=True))

        assert not setup.outcome("timid", "timid").missed


class TestEarlyAccept:
    """What moves on, read at a short pause."""

    def test_the_word_and_short_items_are_short(self):
        assert DoneSetup(enabled=True).short
        assert _with_items().short

    def test_an_item_that_is_a_long_explanation_is_not(self):
        long_item = " ".join(["word"] * 16)
        setup = DoneSetup(enabled=True).with_items((long_item,), "en", _said)

        assert not setup.short

    def test_the_word_or_an_item_is_accepted_anything_else_is_not(self):
        assert _with_items().accepts("um, done")
        assert _with_items().accepts("courageous")
        assert not _with_items().accepts("dawn")
        assert not _with_items(done_word_too=False).accepts("done")


class TestTyped:
    """The items typed instead of said (TODO 78): what a typed take is shown against."""

    def test_the_closest_item_by_edit_distance(self):
        setup = _with_items()

        assert setup.closest("coward") == "cowardly"
        assert setup.closest("BRAV") == "brave"

    def test_done_counts_while_it_is_accepted(self):
        assert _with_items().closest("don") == "done"
        assert _with_items(done_word_too=False).closest("don") != "done"

    def test_the_word_alone_without_items(self):
        assert DoneSetup.of(VoiceAnswerSettings(done_enabled=True)).closest("dome") == (
            "done"
        )

    def test_the_bar_says_to_type(self):
        label, title = _with_items().typing_prompt()

        assert label == "Type an item…"
        assert "Enter" in title and "Esc" in title
        assert DoneSetup().typing_prompt()[0] == "Type “done”…"


class TestTries:
    """ "Tries at most" (``done_tries``): words naming no item before the answer is given."""

    def test_three_by_default_and_read_per_card(self):
        assert DoneSetup.of(VoiceAnswerSettings()).tries == 3
        assert DoneSetup.of(VoiceAnswerSettings(done_tries=0)).tries == 0

    def test_the_last_miss_gives_the_first_item_and_moves_on(self):
        setup = _with_items(done_tries=2)
        miss = setup.outcome("timid", "timid")

        assert setup.after_misses(miss, 1) == miss
        given = setup.after_misses(miss, 2)
        assert (given.move_on, given.item, given.revealed, given.missed) == (
            True,
            "brave",
            True,
            False,
        )
        assert given.message == (
            "Not one of them — heard: “timid”. The answer is “brave”."
        )

    def test_no_limit_never_gives_it(self):
        setup = _with_items(done_tries=0)
        miss = setup.outcome("timid", "timid")

        assert setup.after_misses(miss, 99) == miss

    def test_only_a_miss_counts(self):
        setup = _with_items(done_tries=1)

        for outcome in (setup.outcome("", ""), setup.outcome("brave", "brave")):
            assert setup.after_misses(outcome, 5) == outcome
