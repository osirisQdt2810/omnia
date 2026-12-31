"""Tests for the translation registry: a new service is one subclass and one registration."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers import ProviderError
from omnia.core.intelligence.providers.llm.registry import LLM_REGISTRY
from omnia.core.intelligence.providers.translate import (
    TRANSLATION_REGISTRY,
    available_translators,
    create_translator,
)


class TestTheRegistry:
    def test_no_service_ships_yet_and_none_may_take_a_language_models_name(self):
        assert available_translators() == []
        assert not set(TRANSLATION_REGISTRY) & set(LLM_REGISTRY)

    def test_an_unknown_name_is_refused(self):
        with pytest.raises(ProviderError, match="Unknown Translation provider"):
            create_translator({"provider": "nope"})
