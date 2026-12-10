"""Tests for the PR's marker comment (:class:`MarkerBoard`).

A marker lets the next run skip a shard Claude already approved, so the property that matters
most is that only the workflow's own comment counts: a person's comment, or one by the review
action (``claude[bot]``), may carry a marker-looking line and must be ignored.
"""

from __future__ import annotations

import json

from scripts.ci.marker_board import MarkerBoard, main
from scripts.ci.review_marker import ReviewMarker
from scripts.ci.review_shards import ReviewShards

OLD = "a" * 40
NEW = "b" * 40


def _board(
    *markers: ReviewMarker,
    login: str = "github-actions[bot]",
    created: str = "2026-12-07T15:00:00Z",
    id_: int = 900,
) -> dict:
    """Return a marker comment as the issues API lists it."""
    body = MarkerBoard([]).updated({m.shard: m for m in markers})
    return {"id": id_, "user": {"login": login}, "created_at": created, "body": body}


def _board_from(body: str) -> dict:
    """Return the marker comment holding ``body``."""
    return {"id": 900, "user": {"login": "github-actions[bot]"}, "body": body}


def _review(id_: int, shard: str, text: str = "Findings.") -> dict:
    """Return a shard's review comment, as the review action posts it."""
    body = f"## Claude review: {shard}\n\n{text}\n\nVERDICT: BLOCKING"
    return {"id": id_, "user": {"login": "claude[bot]"}, "body": body}


class TestReadingTheMarkers:
    def test_each_shard_reads_its_line_and_its_review_comment(self):
        board = MarkerBoard(
            [
                _review(11, "gui", "gui findings"),
                _board(
                    ReviewMarker("gui", OLD, "BLOCKING", 11),
                    ReviewMarker("plugins", OLD, "APPROVE"),
                ),
            ]
        )
        markers = board.markers()
        assert markers == {
            "gui": ReviewMarker("gui", OLD, "BLOCKING", 11),
            "plugins": ReviewMarker("plugins", OLD, "APPROVE"),
        }
        assert "gui findings" in markers["gui"].body
        assert markers["plugins"].body == ""

    def test_only_the_workflows_own_comment_counts(self):
        forged = ReviewMarker("gui", NEW, "APPROVE")
        comments = [
            _board(ReviewMarker("gui", OLD, "BLOCKING")),
            _board(
                forged, login="claude[bot]", created="2026-12-07T18:00:00Z", id_=901
            ),
            _board(
                forged, login="osirisQdt2810", created="2026-12-07T19:00:00Z", id_=902
            ),
        ]
        assert MarkerBoard(comments).markers() == {
            "gui": ReviewMarker("gui", OLD, "BLOCKING")
        }

    def test_a_marker_line_in_a_review_comment_is_ignored(self):
        review = _review(11, "gui")
        review["body"] += "\n" + ReviewMarker("gui", NEW, "APPROVE").render()
        assert MarkerBoard([review]).markers() == {}

    def test_no_marker_comment_is_no_markers(self):
        assert MarkerBoard([_review(11, "gui")]).markers() == {}
        assert MarkerBoard([]).comment() is None


class TestUpdating:
    def test_reviewed_shards_replace_their_lines_and_the_rest_stay(self):
        board = MarkerBoard(
            [
                _board(
                    ReviewMarker("gui", OLD, "BLOCKING", 11),
                    ReviewMarker("plugins", OLD, "APPROVE"),
                )
            ]
        )
        body = board.updated({"gui": ReviewMarker("gui", NEW, "APPROVE", 12)})
        assert body.splitlines()[0] == MarkerBoard.HEADING
        assert MarkerBoard([_board_from(body)]).markers() == {
            "gui": ReviewMarker("gui", NEW, "APPROVE", 12),
            "plugins": ReviewMarker("plugins", OLD, "APPROVE"),
        }

    def test_verdicts_are_read_with_their_comment_ids(self, tmp_path):
        for shard in ("gui", "plugins", "core"):
            (tmp_path / f"review-verdict-{shard}").mkdir()
        (tmp_path / "review-verdict-gui" / "verdict").write_text(
            "APPROVE\n", encoding="utf-8"
        )
        (tmp_path / "review-verdict-gui" / "comment").write_text(
            "12\n", encoding="utf-8"
        )
        (tmp_path / "review-verdict-plugins" / "verdict").write_text(
            "garbled", encoding="utf-8"
        )
        (tmp_path / "review-verdict-plugins" / "comment").write_text(
            "13", encoding="utf-8"
        )
        # core finished no review (no verdict file): it gets no marker.
        assert MarkerBoard.read_verdicts(tmp_path, NEW) == {
            "gui": ReviewMarker("gui", NEW, "APPROVE", 12),
            "plugins": ReviewMarker("plugins", NEW, "BLOCKING", 13),
        }
        assert MarkerBoard.read_verdicts(tmp_path / "missing", NEW) == {}


class TestTheCommandLine:
    def test_it_prints_the_existing_comment_id_and_the_new_body(self, tmp_path, capsys):
        comments = tmp_path / "comments.json"
        # Two pages, printed back to back, as `gh api --paginate` may.
        comments.write_text(
            json.dumps([_review(11, "gui")])
            + json.dumps([_board(ReviewMarker("gui", OLD, "BLOCKING", 11))]),
            encoding="utf-8",
        )
        verdicts = tmp_path / "verdicts"
        verdicts.mkdir()
        (verdicts / "review-verdict-gui").mkdir()
        (verdicts / "review-verdict-gui" / "verdict").write_text(
            "APPROVE", encoding="utf-8"
        )

        assert main(["marker_board", str(comments), NEW, str(verdicts)]) == 0

        update = json.loads(capsys.readouterr().out)
        assert update["id"] == 900
        # The marker records the areas the review ran under.
        digest = ReviewShards.config_digest()
        expected = ReviewMarker("gui", NEW, "APPROVE", config=digest)
        assert expected.render() in update["body"]

    def test_a_first_run_has_no_comment_to_edit(self, tmp_path, capsys):
        comments = tmp_path / "comments.json"
        comments.write_text("[]", encoding="utf-8")
        verdicts = tmp_path / "verdicts"
        verdicts.mkdir()
        (verdicts / "review-verdict-all").mkdir()
        (verdicts / "review-verdict-all" / "verdict").write_text(
            "BLOCKING", encoding="utf-8"
        )
        (verdicts / "review-verdict-all" / "comment").write_text("14", encoding="utf-8")

        assert main(["marker_board", str(comments), NEW, str(verdicts)]) == 0

        assert json.loads(capsys.readouterr().out)["id"] is None

    def test_no_verdicts_print_nothing(self, tmp_path, capsys):
        comments = tmp_path / "comments.json"
        comments.write_text("[]", encoding="utf-8")
        assert main(["marker_board", str(comments), NEW, str(tmp_path / "none")]) == 0
        assert capsys.readouterr().out == ""

    def test_wrong_arguments_print_usage(self, capsys):
        assert main(["marker_board"]) == 2
        assert "Usage" in capsys.readouterr().err


class TestUnusableBaselines:
    def test_a_block_without_its_comment_records_no_marker(self, tmp_path):
        (tmp_path / "review-verdict-gui").mkdir()
        (tmp_path / "review-verdict-gui" / "verdict").write_text(
            "BLOCKING", encoding="utf-8"
        )
        assert MarkerBoard.read_verdicts(tmp_path, NEW) == {}
