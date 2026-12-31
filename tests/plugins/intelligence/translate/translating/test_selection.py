"""Tests for translating a selection: the limits, the memory and what a failure says."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.answers import AnswerCache
from omnia.core.intelligence.providers import ProviderError
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.providers.translate import (
    Translation,
    TranslationProvider,
)
from omnia.core.language.i18n import Text
from omnia.plugins.intelligence.translate.translating import (
    MAX_CHARACTERS,
    SelectionTranslator,
    TranslateError,
)


class _Provider(TranslationProvider):
    model = "small"

    def __init__(self) -> None:
        self.asked: list[tuple[str, str, str]] = []
        self.fail: Exception | None = None

    def translate(self, text, target, source="", *, instructions=""):
        self.asked.append((text, target, instructions))
        if self.fail is not None:
            raise self.fail
        return Translation(f"{text} #{len(self.asked)}", "English")


class _Hub:
    def __init__(self) -> None:
        self.provider = _Provider()
        self.choice = AIChoice("custom:gpu", "small")
        self.fail: Exception | None = None

    def preset_choice(self, kind: str) -> AIChoice:
        assert kind == "translate"
        return self.choice

    def translator(self) -> TranslationProvider:
        if self.fail is not None:
            raise self.fail
        return self.provider


@pytest.fixture
def hub() -> _Hub:
    return _Hub()


@pytest.fixture
def store() -> dict:
    return {}


def _translator(hub: _Hub, store: dict, instructions: str = "") -> SelectionTranslator:
    cache = AnswerCache(lambda: store, store.update)
    return SelectionTranslator(hub, cache, instructions=instructions)


class TestRemembering:
    def test_the_same_question_is_asked_once(self, hub, store):
        first = _translator(hub, store).translate(" Hello\nyou ", "Vietnamese")
        again = _translator(hub, store).translate("Hello\nyou", "Vietnamese")

        assert first == again == Translation("Hello\nyou #1", "English")
        assert hub.provider.asked == [("Hello\nyou", "Vietnamese", "")]

    def test_refresh_asks_again_and_the_new_answer_is_kept(self, hub, store):
        _translator(hub, store).translate("Hello", "Vietnamese")
        fresh = _translator(hub, store).translate("Hello", "Vietnamese", refresh=True)

        assert fresh.text == "Hello #2"
        assert _translator(hub, store).translate("Hello", "Vietnamese") == fresh

    def test_another_language_model_or_wish_is_another_question(self, hub, store):
        _translator(hub, store).translate("Hello", "Vietnamese")
        _translator(hub, store).translate("Hello", "French")
        _translator(hub, store, "be brief").translate("Hello", "Vietnamese")
        hub.provider.model = "large"
        _translator(hub, store).translate("Hello", "Vietnamese")

        assert len(hub.provider.asked) == 4
        assert hub.provider.asked[2][2] == "be brief"

    def test_a_failure_is_not_remembered(self, hub, store):
        hub.provider.fail = ProviderError("HTTP 429")
        with pytest.raises(TranslateError):
            _translator(hub, store).translate("Hello", "Vietnamese")

        assert store == {}


class TestWhatIsRefused:
    @pytest.mark.parametrize("text", ["", "  \n", "x" * (MAX_CHARACTERS + 1)])
    def test_nothing_or_too_much_never_reaches_a_model(self, hub, store, text):
        with pytest.raises(TranslateError) as caught:
            _translator(hub, store).translate(text, "Vietnamese")

        assert isinstance(caught.value.args[0], Text) and caught.value.args[0].vi
        assert hub.provider.asked == []


class TestWhatAFailureSays:
    def test_the_providers_own_words_in_both_languages(self, hub, store):
        hub.provider.fail = ProviderError(Text("no key", "chưa có key"))

        with pytest.raises(TranslateError) as caught:
            _translator(hub, store).translate("Hello", "Vietnamese")

        message = caught.value.args[0]
        assert message == "Could not translate that — no key"
        assert message.vi == "Không dịch được — chưa có key"
        assert caught.value.user_facing is True

    def test_a_provider_that_cannot_be_built_says_so_too(self, hub, store):
        hub.fail = ProviderError("Unknown LLM provider")

        with pytest.raises(TranslateError, match="Unknown LLM provider"):
            _translator(hub, store).translate("Hello", "Vietnamese")

    def test_an_internal_error_is_not_shown(self, hub, store):
        hub.provider.fail = ValueError("https://api.example/?key=secret")

        with pytest.raises(TranslateError) as caught:
            _translator(hub, store).translate("Hello", "Vietnamese")

        assert "secret" not in str(caught.value)
