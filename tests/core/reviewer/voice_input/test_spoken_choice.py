"""Which option was picked, said aloud in English or Vietnamese."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.voice_input.spoken_choice import DONT_KNOW, SpokenChoice
from omnia.core.reviewer.voice_input.spoken_position import SpokenPosition

OPTIONS = [
    "Training pays off in the long run",
    "It costs too much",
    "Nobody cares about it",
    "Staff leave anyway",
]


class TestAPosition:
    @pytest.mark.parametrize(
        "said",
        ["two", "2", "Number 2.", "B", "option b", "bee", "the second one", "second"],
    )
    def test_in_english(self, said):
        assert SpokenChoice("en").pick(said, OPTIONS) == 1

    @pytest.mark.parametrize(
        "said", ["hai", "câu hai", "đáp án B", "số 2", "thứ hai", "bê"]
    )
    def test_in_vietnamese(self, said):
        assert SpokenChoice("vi").pick(said, OPTIONS) == 1

    def test_past_the_last_option_is_not_understood(self):
        assert SpokenChoice("en").pick("five", OPTIONS) is None

    def test_two_positions_are_not_one(self):
        assert SpokenChoice("en").pick("two or three", OPTIONS) is None


class TestWhatARecogniserWrites:
    """Whisper's own output for the answers learners say (``small.en``, recorded at a normal
    level and loud enough to clip): punctuation, capitals, digits, sound-alikes, fillers and
    the sign-off it adds to a short take."""

    @pytest.mark.parametrize(
        "said",
        [
            "2.",
            "Two.",
            "Number 2",
            "B.",
            "Bee.",
            "option B.",
            "The second one.",
            # A lone "two" said loudly comes back as the word it sounds like.
            "to",
            "Too.",
            "Ah, 2.",
            "uh, two",
            "Two. Thank you.",
        ],
    )
    def test_names_the_second_option(self, said):
        assert SpokenChoice("en").pick(said, OPTIONS) == 1

    @pytest.mark.parametrize("said, picked", [("for", 3), ("won", 0)])
    def test_other_sound_alikes(self, said, picked):
        assert SpokenChoice("en").pick(said, OPTIONS) == picked

    @pytest.mark.parametrize("said", ["Thank you.", "Bye!", "uh", "to or three"])
    def test_a_sign_off_or_a_filler_alone_names_nothing(self, said):
        assert SpokenChoice("en").pick(said, OPTIONS) is None

    @pytest.mark.parametrize(
        "said",
        ["Thank you so much", "Thanks you very much", "thank you very much indeed"],
    )
    def test_an_option_that_says_thank_you_is_still_read_by_its_words(self, said):
        options = [
            "Thank you very much.",
            "Very much so.",
            "Not at all.",
            "See you later.",
        ]

        assert SpokenChoice("en").pick(said, options) == 0

    def test_a_sound_alike_among_other_words_is_an_ordinary_word(self):
        options = [
            "I'm looking for a job.",
            "It is for you.",
            "No, thanks.",
            "I think so.",
        ]

        assert SpokenChoice("en").pick("It's for you", options) == 1

    @pytest.mark.parametrize("said", ["for you", "thanks to you", "go to bed"])
    def test_a_sound_alike_is_a_position_only_when_heard_alone(self, said):
        assert SpokenPosition("en").of_phrase(said, 4) is None

    def test_a_long_option_read_aloud_and_misheard_is_still_picked(self):
        options = [
            "Our team ships the mobile app every two weeks and fixes bugs in between.",
            "I'm a backend engineer on the payments team. We keep card transactions "
            "fast and correct for millions of shoppers.",
            "The library opens at nine and closes at six on weekdays.",
            "Rain is expected over the weekend, so the picnic moves indoors.",
        ]
        # Read loud enough to clip: words dropped, merged and misheard.
        heard = (
            "On the backend engineering laws payments team, we keep card "
            "transactions faster and co-rect for million shoppers."
        )

        assert SpokenChoice("en").pick(heard, options) == 1


class TestTheOptionsOwnWords:
    def test_said_as_written(self):
        assert SpokenChoice("en").pick("It costs too much.", OPTIONS) == 1

    def test_said_near_enough(self):
        assert SpokenChoice("en").pick("staff will leave anyway", OPTIONS) == 3

    def test_too_far_from_every_option_is_not_understood(self):
        assert SpokenChoice("en").pick("banana", OPTIONS) is None

    def test_an_option_that_is_a_number_wins_over_its_position(self):
        # "four" is the option written 4, not the fourth option.
        assert SpokenChoice("en").pick("four", ["2", "4", "8", "16"]) == 1

    def test_the_same_number_in_another_form_is_that_option(self):
        assert SpokenChoice("en").pick("one quarter", ["1/2", "1/4", "1/8"]) == 1


class TestIDontKnow:
    @pytest.mark.parametrize(
        "said", ["I don't know", "zero", "0", "skip", "không biết"]
    )
    def test_said_instead_of_an_answer(self, said):
        assert SpokenChoice("en").pick(said, OPTIONS) == DONT_KNOW

    def test_nothing_said_is_not_understood(self):
        assert SpokenChoice("en").pick("", OPTIONS) is None


class TestAPositionWord:
    def test_letters_and_ordinals(self):
        positions = SpokenPosition("en")

        assert positions.of_word("c", 4) == 3
        assert positions.of_word("third", 4) == 3
        assert positions.of_word("e", 4) is None

    def test_without_letters_a_letter_is_nothing(self):
        assert SpokenPosition("en").of_word("b", 4, letters=False) is None
