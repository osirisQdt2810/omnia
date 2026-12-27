"""One thing said in a talk → the partner's reply, or why there is none."""

from __future__ import annotations

from dataclasses import replace

import pytest

from omnia.core.intelligence.assistant import (
    NEEDS_SETUP,
    READY,
    Begin,
    Chunk,
    Final,
    ModelPick,
    ReplyKind,
)
from omnia.core.intelligence.assistant.answering.prompting import Turn
from omnia.core.intelligence.assistant.answering.talk import TalkPartner
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.provider import StreamChunk
from omnia.core.intelligence.providers.presets import AIChoice
from tests.core.intelligence.assistant.answering.talk.test_brief import TALK


class _Model:
    def __init__(self, *pieces, fails=False):
        self.pieces, self.fails, self.asked, self.closed = pieces, fails, [], False

    def stream_text(self, parts, *, system, temperature, max_tokens):
        self.asked.append((system, parts.joined()))
        try:
            for piece in self.pieces:
                yield StreamChunk(text=piece)
            if self.fails:
                raise ProviderError("HTTP 503")
        finally:
            self.closed = True


class _Hub:
    def __init__(self, model):
        self.model, self.chosen = model, []

    def llm(self, **choice):
        self.chosen.append(choice)
        return self.model


class _Chooser:
    def __init__(self, state=READY):
        self.state = state

    def pick(self):
        return ModelPick("gemini", False, self.state, "Gemini", "flash")


def _reply(model, *, talk=TALK, state=READY, **kwargs):
    hub = _Hub(model)
    partner = TalkPartner(_Chooser(state), lambda: hub)
    return hub, list(partner.reply(talk, "I think he sleep.", **kwargs))


class TestAReply:
    def test_it_streams_and_ends_whole_with_who_wrote_it(self):
        model = _Model("**Better:** I think he ", "is asleep.\n\nWhy do you think so?")

        hub, events = _reply(model)

        assert [type(e) for e in events] == [Begin, Chunk, Chunk, Final]
        reply = events[-1].reply
        assert reply.kind is ReplyKind.ANSWER
        assert reply.markdown.endswith("Why do you think so?")
        assert (reply.provider, reply.model) == ("Gemini", "flash")
        assert hub.chosen == [{"provider": "gemini"}] and model.closed

    def test_the_talk_so_far_goes_with_it(self):
        model = _Model("Good.")

        _reply(model, history=[Turn("He is late.", "Why?", True)])

        [(system, sent)] = model.asked
        assert "Why is he late?" in system
        assert "Learner: He is late." in sent and sent.endswith("I think he sleep.")

    def test_the_talks_own_model_wins(self):
        talk = replace(TALK, model=AIChoice("openai", "small", "gpu"))

        hub, events = _reply(_Model("Good."), talk=talk)

        assert hub.chosen == [{"provider": "openai", "model": "small", "mode": "gpu"}]
        assert events[-1].reply.model == "small"


class TestNoReply:
    @pytest.mark.parametrize(
        ("model", "state", "kind"),
        [
            (_Model("Good."), NEEDS_SETUP, ReplyKind.NEEDS_SETUP),
            (_Model("Go", fails=True), READY, ReplyKind.OFFLINE),
            (_Model(), READY, ReplyKind.OFFLINE),
        ],
    )
    def test_it_says_why(self, model, state, kind):
        assert _reply(model, state=state)[1][-1].reply.kind is kind

    def test_stopped_it_ends_and_closes_the_stream(self):
        model = _Model("One.", "Two.")

        _hub, events = _reply(model, stop=lambda: True)

        assert events[-1].reply.kind is ReplyKind.CANCELLED and model.closed
