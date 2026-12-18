"""Where a topic chip and a Learn deck link lead."""

from __future__ import annotations

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer.links import (
    TopicLinks,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer.progress import (
    STUDY_PATH,
)


class _Path:
    def __init__(self) -> None:
        self.opened: list[str] = []

    def open_topic(self, key):
        self.opened.append(key)
        return True


@pytest.fixture
def path():
    found = _Path()
    services.provide(STUDY_PATH, found)
    yield found
    services.revoke(STUDY_PATH)


class TestTopicLinks:
    def test_a_chip_opens_the_topics_view_through_study_path(self, path):
        assert TopicLinks().on_topic({"topic": " a::b "}, None) == {"ok": True}
        assert path.opened == ["a::b"]

    def test_a_chip_without_study_path_or_with_a_bad_key_does_nothing(self, path):
        links = TopicLinks()
        assert links.on_topic({"topic": 3}, None) == {"ok": False}
        assert links.on_topic({"topic": "x" * 400}, None) == {"ok": False}
        services.revoke(STUDY_PATH)
        assert links.on_topic({"topic": "a"}, None) == {"ok": False}

    def test_the_learn_deck_opens_in_browse(self, monkeypatch):
        searches: list[str] = []
        monkeypatch.setattr(anki_compat, "open_browser", searches.append)

        assert TopicLinks.on_learn({"deck": 'I::1 Learn::02 "DNS"'}, None) == {
            "ok": True
        }
        assert TopicLinks.on_learn({"deck": ""}, None) == {"ok": False}
        assert searches == ['"deck:I::1 Learn::02 \\"DNS\\""']
