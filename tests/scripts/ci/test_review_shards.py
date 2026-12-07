"""Tests for the review-shard split (:class:`ReviewShards`).

The merge gate trusts that the shards together reviewed the whole diff, so the property that
matters most is that every changed file lands in exactly one shard: a dropped file is a file no
reviewer looked at, a duplicated one is two reviewers disagreeing about it.
"""

from __future__ import annotations

import json
from collections import Counter

import pytest

from scripts.ci import review_shards
from scripts.ci.marker_board import MarkerBoard
from scripts.ci.review_marker import ReviewMarker
from scripts.ci.review_shards import ReviewShards, main

#: One path per area, plus the awkward ones: the package root, an unlisted core package, a
#: path that merely starts like an area, and top-level files.
SAMPLE = (
    "src/omnia/core/intelligence/providers/llm/base.py",
    "src/omnia/core/intelligence/providers/tts/local/piper.py",
    "src/omnia/core/intelligence/assistant/knowledge/retrieval.py",
    "src/omnia/core/intelligence/assistant/agent/loop.py",
    "src/omnia/core/system/native_runtimes/speech/worker.py",
    "src/omnia/core/intelligence/speech/audio/pcm.py",
    "src/omnia/core/system/network/transport/client.py",
    "src/omnia/core/components/config/models.py",
    "src/omnia/core/reviewer/ease_pipeline.py",
    "src/omnia/core/registry.py",
    "src/omnia/__init__.py",
    "src/omnia/plugins/grading/typed_accuracy/plugin.py",
    "src/omnia/gui/shell/settings/page/overview/page.py",
    "src/omnia/guidesX.py",
    "tests/core/test_registry.py",
    "scripts/ci/review_shards.py",
    "docs/guidance/README.md",
    "vendor/universal/tomli_w/__init__.py",
    ".claude/JOURNAL.md",
    ".github/workflows/pr-pipeline.yml",
    "README.md",
)


def _many(count: int) -> list[str]:
    """Return ``count`` distinct paths cycling through :data:`SAMPLE`'s areas."""
    return [f"{SAMPLE[i % len(SAMPLE)]}.{i}" for i in range(count)]


class TestTheThreshold:
    def test_a_small_pr_is_one_shard(self):
        paths = _many(ReviewShards.THRESHOLD)
        assert ReviewShards.partition(paths) == {ReviewShards.SINGLE: paths}

    def test_an_empty_diff_still_yields_one_shard(self):
        assert ReviewShards.partition([]) == {ReviewShards.SINGLE: []}

    def test_one_file_over_the_threshold_shards_by_area(self):
        shards = ReviewShards.partition(_many(ReviewShards.THRESHOLD + 1))
        assert ReviewShards.SINGLE not in shards
        assert set(shards) == set(ReviewShards.names())

    def test_blank_lines_and_duplicates_do_not_count(self):
        paths = _many(ReviewShards.THRESHOLD)
        noisy = paths + paths + ["", "  "]
        assert ReviewShards.partition(noisy) == {ReviewShards.SINGLE: paths}


class TestTheAreas:
    @pytest.mark.parametrize(
        ("path", "shard"),
        [
            ("src/omnia/core/intelligence/providers/llm/base.py", "core-providers"),
            (
                "src/omnia/core/intelligence/providers/tts/local/piper.py",
                "core-speech-providers",
            ),
            (
                "src/omnia/core/intelligence/providers/stt/whisper.py",
                "core-speech-providers",
            ),
            (
                "tests/core/intelligence/providers/tts/test_piper.py",
                "core-speech-providers",
            ),
            (
                "src/omnia/core/intelligence/assistant/knowledge/retrieval.py",
                "core-assistant",
            ),
            ("src/omnia/core/intelligence/assistant/agent/loop.py", "core-assistant"),
            ("tests/core/intelligence/assistant/test_guard.py", "core-assistant"),
            ("src/omnia/core/system/native_runtimes/speech/worker.py", "core-runtime"),
            ("src/omnia/core/components/config/models.py", "core-runtime"),
            ("src/omnia/core/reviewer/ease_pipeline.py", "core-runtime"),
            ("src/omnia/core/registry.py", "core-runtime"),
            ("src/omnia/__init__.py", "core-runtime"),
            ("src/omnia/plugins/grading/typed_accuracy/plugin.py", "plugins"),
            ("src/omnia/gui/shell/settings/page/overview/page.py", "gui"),
            ("tests/core/test_registry.py", "core-runtime"),
            ("tests/core/system/native_runtimes/test_venv.py", "core-runtime"),
            ("tests/core/intelligence/providers/llm/test_base.py", "core-providers"),
            ("tests/plugins/grading/test_x.py", "plugins"),
            ("tests/gui/shell/settings/test_window.py", "gui"),
            ("tests/architecture/test_layers.py", "scripts-tests-rest"),
            ("vendor/universal/tomli_w/__init__.py", "vendor-docs"),
            ("docs/guidance/README.md", "vendor-docs"),
            (".github/workflows/pr-pipeline.yml", "scripts-tests-rest"),
            ("src/omnia_other/x.py", "scripts-tests-rest"),
        ],
    )
    def test_a_path_lands_in_its_area(self, path, shard):
        assert ReviewShards.area_of(path) == shard

    def test_every_file_lands_in_exactly_one_shard(self):
        paths = _many(len(SAMPLE) * 5)
        shards = ReviewShards.partition(paths)
        seen = Counter(path for members in shards.values() for path in members)
        assert set(seen) == set(paths)
        assert set(seen.values()) == {1}

    def test_empty_shards_are_dropped(self):
        paths = [f"tests/test_{i}.py" for i in range(ReviewShards.THRESHOLD)]
        paths.append("src/omnia/gui/window.py")
        assert ReviewShards.partition(paths) == {
            "gui": ["src/omnia/gui/window.py"],
            "scripts-tests-rest": paths[:-1],
        }

    def test_shards_keep_table_order(self):
        shards = ReviewShards.partition(reversed(_many(ReviewShards.THRESHOLD * 2)))
        assert list(shards) == list(ReviewShards.names())


class TestTheCommandLine:
    def test_it_writes_one_file_per_shard_and_prints_the_plan(self, tmp_path, capsys):
        changed = tmp_path / "changed.txt"
        paths = _many(ReviewShards.THRESHOLD + 10)
        changed.write_text("\n".join(paths) + "\n", encoding="utf-8")
        out = tmp_path / "shards"

        assert main(["review_shards", str(changed), str(out)]) == 0

        plan = json.loads(capsys.readouterr().out)
        names = list(ReviewShards.names())
        assert plan["shards"] == names
        # Without the PR's comments there is no marker: every shard is reviewed in full.
        assert plan["review"] == names
        assert {entry["mode"] for entry in plan["modes"].values()} == {"full"}
        written = [
            line
            for name in names
            for line in (out / f"{name}.txt").read_text(encoding="utf-8").splitlines()
        ]
        assert sorted(written) == sorted(paths)

    def test_a_carried_shard_is_listed_but_not_reviewed(
        self, tmp_path, capsys, monkeypatch
    ):
        changed = tmp_path / "changed.txt"
        changed.write_text("src/omnia/gui/window.py\n", encoding="utf-8")
        marker = ReviewMarker("all", "a" * 40, "APPROVE")
        comments = tmp_path / "comments.json"
        body = MarkerBoard([]).updated({"all": marker})
        comments.write_text(
            json.dumps([{"user": {"login": "github-actions[bot]"}, "body": body}]),
            encoding="utf-8",
        )

        class _Unchanged:
            def __init__(self, root):
                pass

            def is_ancestor(self, sha):
                return True

            def changed_since(self, sha):
                return set()

        monkeypatch.setattr(review_shards, "GitHistory", _Unchanged)
        assert (
            main(["review_shards", str(changed), str(tmp_path / "s"), str(comments)])
            == 0
        )

        plan = json.loads(capsys.readouterr().out)
        assert plan["shards"] == ["all"]
        assert plan["review"] == []
        assert plan["modes"]["all"]["reason"] == f"carried from {'a' * 40}"

    def test_wrong_arguments_print_usage(self, capsys):
        assert main(["review_shards"]) == 2
        assert "Usage" in capsys.readouterr().err
