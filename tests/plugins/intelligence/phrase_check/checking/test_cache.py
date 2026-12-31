"""Tests for remembering a correction.

The panel is transient by design — click outside and it is gone — so without this, coming back to
the same phrase costs another request, another wait, and another few cents. Worse, it can come
back DIFFERENT, because models are not deterministic; a second look that disagrees with the first
reads as the tool being unreliable rather than as sampling.

So the property under test is that a stored answer is returned for **exactly** the question that
produced it, and for no other.
"""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.answers import AnswerCache, AnswerFile
from omnia.plugins.intelligence.phrase_check.checking.cache import (
    STORE_FILENAME,
    CacheKey,
)


class _Clock:
    def __init__(self) -> None:
        self.now = 1_000_000.0

    def __call__(self) -> float:
        return self.now

    def tick(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock() -> _Clock:
    return _Clock()


@pytest.fixture
def cache(clock):
    store: dict = {}

    def read() -> dict:
        return store

    def write(new: dict) -> None:
        store.clear()
        store.update(new)

    return AnswerCache(read, write, clock=clock, max_entries=3, max_age=100.0)


def _key(text="I have went.", mode="written", language="en") -> CacheKey:
    return CacheKey(text=text, mode=mode, language=language)


class TestWhatCountsAsTheSameQuestion:
    def test_the_mode_is_part_of_it(self):
        # The same sentence corrected for speech is not the one corrected for writing.
        assert _key(mode="spoken").digest() != _key(mode="written").digest()

    def test_the_language_is_part_of_it(self):
        # An explanation in English is not one in Vietnamese.
        assert _key(language="en").digest() != _key(language="vi").digest()

    def test_the_target_language_is_part_of_it(self):
        # The same phrase corrected into English and into French are different answers.
        english = CacheKey(
            text="x", mode="written", language="en", target_language="English"
        )
        french = CacheKey(
            text="x", mode="written", language="en", target_language="French"
        )

        assert english.digest() != french.digest()

    def test_two_targets_miss_each_other(self, cache):
        english = CacheKey(
            text="x", mode="written", language="en", target_language="English"
        )
        french = CacheKey(
            text="x", mode="written", language="en", target_language="French"
        )
        cache.put(english, {"rewritten": "x"})

        assert cache.get(french) is None
        assert cache.get(english) is not None

    def test_the_pinned_model_is_part_of_it(self):
        # A stronger model is pinned precisely when the current answers are not good enough.
        # Leaving it out of the key means every phrase already asked keeps returning the cheap
        # model's answer for up to a month, with nothing on screen to say why.
        assert CacheKey(text="x", mode="written", language="en", model="").digest() != (
            CacheKey(text="x", mode="written", language="en", model="gpt-5").digest()
        )

    def test_two_pinned_models_are_two_questions(self):
        a = CacheKey(text="x", mode="written", language="en", model="haiku")
        b = CacheKey(text="x", mode="written", language="en", model="opus")

        assert a.digest() != b.digest()

    def test_whitespace_is_not(self, cache):
        # Selecting a phrase from a web page picks up ragged spacing and newlines; asking twice
        # because of them is paying twice for one answer.
        cache.put(_key("I  have\n went."), {"rewritten": "ok"})

        assert cache.get(_key("I have went.")).payload == {"rewritten": "ok"}

    def test_case_IS_part_of_it(self, cache):
        # Capitalisation is one of the things being corrected, so "i went" and "I went" are
        # genuinely different questions with different right answers.
        cache.put(_key("i went."), {"rewritten": "I went."})

        assert cache.get(_key("I went.")) is None

    def test_punctuation_INSIDE_it_is_part_of_it(self, cache):
        # "lets" and "let's" are the correction, so they cannot share an answer.
        cache.put(_key("lets go"), {"rewritten": "x"})

        assert cache.get(_key("let's go")) is None

    def test_a_full_stop_on_the_END_is_not(self, cache):
        # Dragging over a sentence catches the full stop about half the time. It is the same
        # question either way, and charging a second LLM call for it — with a second, possibly
        # different, answer — is a tax on how carefully someone selected text.
        cache.put(_key("I have went"), {"rewritten": "I have gone"})

        assert cache.get(_key("I have went.")).payload == {"rewritten": "I have gone"}

    def test_nor_one_on_the_front(self, cache):
        cache.put(_key("I have went"), {"rewritten": "I have gone"})

        assert cache.get(_key(".I have went")).payload == {"rewritten": "I have gone"}

    def test_commas_quotes_and_brackets_go_too(self, cache):
        # What a selection picks up when the phrase was mid-sentence.
        cache.put(_key("I have went"), {"rewritten": "I have gone"})

        for ragged in (
            '"I have went,"',
            "(I have went)",
            "I have went…",
            " I have went . ",
        ):
            assert cache.get(_key(ragged)).payload == {
                "rewritten": "I have gone"
            }, ragged

    def test_a_question_mark_is_NOT_stripped(self, cache):
        # It changes what the sentence IS. "you are coming" is a statement and "you are coming?"
        # is a question, and a corrector judging the wrong one is wrong about what follows.
        cache.put(_key("you are coming"), {"rewritten": "x"})

        assert cache.get(_key("you are coming?")) is None

    def test_a_trailing_apostrophe_is_NOT_stripped(self, cache):
        # It is a possessive, which is the correction itself — the same category as `lets` vs
        # `let's`. Collapsing these would hand one phrase the other's answer.
        cache.put(_key("that hat is the boys'"), {"rewritten": "x"})

        assert cache.get(_key("that hat is the boys")) is None

    def test_a_leading_one_is_not_either(self, cache):
        cache.put(_key("'Tis fine"), {"rewritten": "x"})

        assert cache.get(_key("Tis fine")) is None

    def test_an_exclamation_mark_is_not_either(self, cache):
        cache.put(_key("what a day"), {"rewritten": "x"})

        assert cache.get(_key("what a day!")) is None

    def test_the_digest_is_short_enough_to_read(self):
        # It is a key in a stored map; a five-hundred-character one makes that unreadable.
        assert len(_key("a" * 5000).digest()) == 32


class TestAnAnswerRemembersItsQuestion:
    """A hit hands back what it answered, not only the answer.

    The key ignores punctuation at the edges, so the phrase being asked now and the one that
    produced the stored answer can differ by a full stop. Everything a panel shows —
    ``already_good``, ``changed``, which words are marked — is derived by comparing the original
    with the rewrite, so an answer re-read against the wrong sentence reports a correct phrase as
    corrected and bolds a stop nobody wrote.
    """

    def test_the_phrase_that_produced_it_comes_back_with_it(self, cache):
        cache.put(_key("It is fine."), {"rewritten": "It is fine."})

        remembered = cache.get(_key("It is fine"))

        assert remembered.payload == {"rewritten": "It is fine."}
        assert remembered.text == "It is fine.", "the answer forgot what it answered"

    def test_it_is_the_stored_phrase_not_the_one_being_asked(self, cache):
        cache.put(_key("I have went"), {"rewritten": "I have gone"})

        assert cache.get(_key('"I have went,"')).text == "I have went"


class TestAnswersFromAnOlderBuild:
    """The answers moved to a shared cache; the file, its shape and the keys did not."""

    def test_a_file_an_older_build_wrote_is_still_found(self, clock, tmp_path):
        # The digest is written out: the one the build before the move filed this under.
        assert STORE_FILENAME == ".phrase_check_cache.json"
        path = tmp_path / STORE_FILENAME
        path.write_text(
            json.dumps(
                {
                    "0cf6b6f681db6333ec29ae4c490fde56": {
                        "at": clock(),
                        "text": "I have went there.",
                        "payload": {"rewritten": "I went there.", "fixes": []},
                    }
                }
            ),
            encoding="utf-8",
        )
        store = AnswerFile(path)

        remembered = AnswerCache(store.read, store.write, clock=clock).get(
            CacheKey(
                text="I have went there.",
                mode="written",
                language="Vietnamese",
                model="custom:gpu/qwen",
                target_language="English",
            )
        )

        assert remembered is not None
        assert remembered.payload == {"rewritten": "I went there.", "fixes": []}
        assert remembered.text == "I have went there."
