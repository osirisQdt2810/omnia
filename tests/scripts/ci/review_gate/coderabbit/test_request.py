"""Tests for the ``@coderabbitai full review`` request (:class:`FullReviewRequest`)."""

from __future__ import annotations

from scripts.ci.review_gate.coderabbit.request import FullReviewRequest

HEAD = "4f2c9a1e8b7d6c5f4e3d2c1b0a9f8e7d6c5b4a39"
OTHER = "0a1b2c3d4e5f60718293a4b5c6d7e8f901234567"


def comment(body: str, login: str = "github-actions[bot]") -> dict:
    return {"user": {"login": login}, "body": body}


class TestTheRequest:
    def test_the_body_is_the_command_and_names_the_head(self):
        body = FullReviewRequest(HEAD).body()
        assert body.startswith("@coderabbitai full review\n")
        assert f"sha={HEAD}" in body

    def test_a_request_for_this_head_is_found(self):
        request = FullReviewRequest(HEAD)
        assert request.posted([comment(request.body())])

    def test_a_request_for_another_head_or_by_someone_else_is_not(self):
        request = FullReviewRequest(HEAD)
        assert not request.posted([comment(FullReviewRequest(OTHER).body())])
        assert not request.posted([comment(request.body(), login="someone")])
