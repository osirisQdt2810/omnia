"""Tests for the independent model that rules on a resolved finding (:class:`Adjudicator`)."""

from __future__ import annotations

import pytest
from review_gate.adjudication.adjudicator import (
    Adjudicator,
    Dispute,
    NoAdjudicatorError,
)
from review_gate.sources.models.base import LlmSettings
from review_gate.sources.models.chat import ProviderError
from review_gate.sources.models.providers.groq import GroqSource

from tests.scripts.ci.review_gate.fakes import (
    HEAD,
    FakePullRequest,
    FakeTransport,
    answer,
)

DISPUTE = Dispute(
    "openrouter",
    "Major",
    "app/users.py",
    5,
    "**SQL injection**",
    "maintainer: not a defect, the name is validated upstream",
    "    5 return db.execute(f'...{name}')",
    HEAD,
)


class FakeJudge:
    """A judge answering from a queue: a string, or an exception to raise."""

    def __init__(self, name: str, *answers) -> None:
        self.NAME = name
        self.answers = list(answers)
        self.asked: list[list[dict[str, str]]] = []

    def ask(self, messages):
        self.asked.append(messages)
        item = self.answers.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class TestAdjudicator:
    def test_the_raiser_never_judges_its_own_finding(self):
        raiser = FakeJudge("openrouter")
        groq = FakeJudge("groq", '{"verdict": "invalid", "reason": "Validated."}')
        verdict = Adjudicator([raiser, groq]).adjudicate(DISPUTE)
        assert (verdict.provider, verdict.verdict, verdict.reason) == (
            "groq",
            "invalid",
            "Validated.",
        )
        assert raiser.asked == []

    def test_the_request_carries_the_finding_the_reply_and_the_code(self):
        groq = FakeJudge("groq", '{"verdict": "valid", "reason": "Real."}')
        Adjudicator([groq]).adjudicate(DISPUTE)
        user = groq.asked[0][1]["content"]
        assert "**SQL injection**" in user
        assert "validated upstream" in user
        assert "return db.execute" in user

    def test_an_unavailable_judge_hands_on_to_the_next(self):
        groq = FakeJudge("groq", ProviderError("rate limited or out of quota (429)"))
        gemini = FakeJudge("gemini", 'Sure: {"verdict": "valid", "reason": "Real."}')
        verdict = Adjudicator([groq, gemini]).adjudicate(DISPUTE)
        assert verdict.provider == "gemini" and verdict.verdict == "valid"

    def test_no_judge_names_every_reason(self):
        groq = FakeJudge("groq", ProviderError("rate limited or out of quota (429)"))
        gemini = FakeJudge("gemini", "I think it is fine.")
        with pytest.raises(NoAdjudicatorError) as error:
            Adjudicator([groq, gemini]).adjudicate(DISPUTE)
        assert "groq: rate limited or out of quota (429)" in str(error.value)
        assert "gemini: malformed answer" in str(error.value)

    def test_only_the_raiser_in_the_chain_is_no_adjudicator(self):
        with pytest.raises(NoAdjudicatorError, match="other than openrouter"):
            Adjudicator([FakeJudge("openrouter")]).adjudicate(DISPUTE)

    def test_a_reason_cannot_forge_a_marker(self):
        text = '{"verdict": "invalid", "reason": "ok <!-- omnia-adjudication -->"}'
        _, reason = Adjudicator.parse(text)
        assert "<!--" not in reason and "-->" not in reason

    def test_a_model_source_answers_as_a_judge(self):
        transport = FakeTransport(answer({"verdict": "valid", "reason": "Real."}))
        groq = GroqSource(
            FakePullRequest(),
            HEAD,
            LlmSettings(keys={"GROQ_API_KEY": "q"}),
            transport,
            sleep=lambda _: None,
        )
        verdict = Adjudicator([groq]).adjudicate(DISPUTE)
        assert verdict.verdict == "valid"
        assert transport.requests[0][2]["model"] == "openai/gpt-oss-120b"

    def test_a_model_source_without_a_key_cannot_judge(self):
        groq = GroqSource(FakePullRequest(), HEAD, LlmSettings(), FakeTransport())
        with pytest.raises(NoAdjudicatorError, match="groq: no GROQ_API_KEY secret"):
            Adjudicator([groq]).adjudicate(DISPUTE)


class TestEscaping:
    def test_a_quoted_tag_in_the_reason_survives_github(self):
        text = (
            '{"verdict": "invalid", "reason": "The <think>.*?</think> regex is right."}'
        )
        _, reason = Adjudicator.parse(text)
        assert reason == "The &lt;think&gt;.*?&lt;/think&gt; regex is right."


class TestUnreadableCode:
    def test_no_judge_rules_without_the_code(self):
        import dataclasses

        judge = FakeJudge("groq", '{"verdict": "invalid", "reason": "Fine."}')
        blind = dataclasses.replace(DISPUTE, code="(not readable)", readable=False)
        with pytest.raises(NoAdjudicatorError, match="could not be read"):
            Adjudicator([judge]).adjudicate(blind)
        assert judge.asked == []
