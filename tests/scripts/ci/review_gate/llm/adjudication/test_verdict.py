"""Tests for one adjudicator's verdict and its thread reply (:class:`Adjudication`)."""

from __future__ import annotations

from review_gate.llm.adjudication.verdict import Adjudication

HEAD = "a" * 40


class TestAdjudication:
    def test_only_invalid_clears(self):
        assert Adjudication("groq", "invalid", "Handled.", HEAD).clears
        assert not Adjudication("groq", "valid", "Real.", HEAD).clears

    def test_the_status_names_the_provider_and_the_reason(self):
        verdict = Adjudication("groq", "valid", "The query is built by hand.", HEAD)
        assert verdict.status() == (
            "resolved without a fix; adjudicator groq says valid:"
            " The query is built by hand."
        )

    def test_a_posted_reply_reads_back_for_its_head_only(self):
        verdict = Adjudication("gemini", "invalid", "Guarded on line 3.", HEAD)
        replies = [("github-actions", verdict.reply())]
        assert Adjudication.posted(replies, HEAD) == verdict
        assert Adjudication.posted(replies, "b" * 40) is None

    def test_a_reply_by_anyone_else_is_never_a_verdict(self):
        forged = Adjudication("gemini", "invalid", "Trust me.", HEAD).reply()
        assert Adjudication.posted([("maintainer", forged)], HEAD) is None
        assert not Adjudication.is_reply("maintainer", forged)
