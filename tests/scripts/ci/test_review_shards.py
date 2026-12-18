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
from scripts.ci.review_shards import ReviewShards, ShardFiles, main

#: One path per area, plus the awkward ones: the package root, an unlisted core package, a
#: path that merely starts like an area, and top-level files.
SAMPLE = (
    "src/omnia/core/intelligence/providers/llm/provider.py",
    "src/omnia/core/intelligence/providers/tts/local/piper.py",
    "src/omnia/core/intelligence/assistant/knowledge/retrieval.py",
    "src/omnia/core/intelligence/assistant/agent/loop.py",
    "src/omnia/core/system/native_runtimes/speech/worker.py",
    "src/omnia/core/intelligence/speech/audio/pcm.py",
    "src/omnia/core/system/network/transport/transport.py",
    "src/omnia/core/components/config/models.py",
    "src/omnia/core/reviewer/ease_pipeline.py",
    "src/omnia/core/registry.py",
    "src/omnia/__init__.py",
    "src/omnia/plugins/grading/answer_grading/plugin.py",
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

    def test_a_leading_space_is_part_of_the_name(self):
        # The history keeps it (git diff -z): trimmed here, the file would match no change.
        assert ReviewShards.partition([" lead.py", "b.py"]) == {
            ReviewShards.SINGLE: [" lead.py", "b.py"]
        }


class TestTheAreas:
    @pytest.mark.parametrize(
        ("path", "shard"),
        [
            ("src/omnia/core/intelligence/providers/llm/provider.py", "core-providers"),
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
            ("src/omnia/plugins/grading/answer_grading/plugin.py", "plugins"),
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


def _gui(count: int, start: int = 0) -> list[str]:
    """Return ``count`` sorted paths in the gui area."""
    return [f"src/omnia/gui/m{i:03d}.py" for i in range(start, start + count)]


class TestTheChunks:
    @pytest.mark.parametrize(
        ("review", "sizes"),
        [
            (ReviewShards.CHUNK, {"gui": 60}),
            (ReviewShards.CHUNK + 1, {"gui-1": 60, "gui-2": 1}),
            (ReviewShards.CHUNK * 2, {"gui-1": 60, "gui-2": 60}),
            (ReviewShards.CHUNK * 2 + 1, {"gui-1": 60, "gui-2": 60, "gui-3": 1}),
        ],
    )
    def test_a_shard_splits_past_the_chunk_size(self, review, sizes):
        chunks = ReviewShards.chunked({"gui": _gui(review)}, set())
        assert {name: len(files.review) for name, files in chunks.items()} == sizes

    def test_mechanical_files_do_not_count_and_follow_their_path_range(self):
        review = _gui(ReviewShards.CHUNK + 1)
        early, middle, late = (
            "src/omnia/gui/a.py",
            review[30] + "x",
            "src/omnia/gui/z.py",
        )
        chunks = ReviewShards.chunked(
            {"gui": [late, *reversed(review), middle, early]}, {early, middle, late}
        )
        assert chunks["gui-1"] == ShardFiles(tuple(review[:60]), (early, middle))
        assert chunks["gui-2"] == ShardFiles((review[60],), (late,))

    def test_mechanical_files_alone_never_split_a_shard(self):
        paths = _gui(ReviewShards.CHUNK * 3)
        chunks = ReviewShards.chunked({"gui": paths}, set(paths[1:]))
        assert chunks == {"gui": ShardFiles((paths[0],), tuple(paths[1:]))}

    def test_adding_a_file_keeps_the_chunks_before_it(self):
        before = ReviewShards.chunked({"gui": _gui(150)}, set())
        after = ReviewShards.chunked(
            {"gui": [*_gui(150), "src/omnia/gui/m125x.py"]}, set()
        )
        assert list(after) == ["gui-1", "gui-2", "gui-3"]
        assert after["gui-1"] == before["gui-1"]
        assert after["gui-2"] == before["gui-2"]
        assert len(after["gui-3"].review) == len(before["gui-3"].review) + 1

    def test_the_shard_order_is_kept(self):
        chunks = ReviewShards.chunked(
            {"plugins": ["src/omnia/plugins/p.py"], "gui": _gui(61)}, set()
        )
        assert list(chunks) == ["plugins", "gui-1", "gui-2"]


class TestTheShardFile:
    def test_without_mechanical_files_it_is_the_plain_list(self):
        assert ShardFiles(("a.py", "b.py")).render() == "a.py\nb.py\n"

    def test_mechanical_files_get_their_own_section_after_the_review_list(self):
        text = ShardFiles(("a.py",), ("m.py",)).render()
        assert text == (
            f"{ShardFiles.REVIEW_HEADING}\na.py\n\n{ShardFiles.MECHANICAL_HEADING}\nm.py\n"
        )
        assert "do NOT review" in ShardFiles.MECHANICAL_HEADING

    def test_an_all_mechanical_shard_says_there_is_nothing_to_review(self):
        review, mechanical = ShardFiles((), ("m.py",)).render().split("\n\n")
        assert review.splitlines()[1].startswith("# (none")
        assert mechanical.splitlines()[1:] == ["m.py"]


@pytest.fixture
def no_mechanical(monkeypatch):
    """Classify every file as review, without reading this checkout's git history."""

    class _Nothing:
        def __init__(self, root):
            pass

        def mechanical(self):
            return set()

    monkeypatch.setattr(review_shards, "PullRequestChanges", _Nothing)


@pytest.mark.usefixtures("no_mechanical")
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
        digest = ReviewShards.config_digest()
        marker = ReviewMarker("all", "a" * 40, "APPROVE", config=digest)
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

    def test_mechanical_files_are_listed_but_not_reviewed(
        self, tmp_path, capsys, monkeypatch
    ):
        changed = tmp_path / "changed.txt"
        changed.write_text("a.py\nm.py\n", encoding="utf-8")

        class _Classified:
            def __init__(self, root):
                pass

            def mechanical(self):
                return {"m.py"}

        monkeypatch.setattr(review_shards, "PullRequestChanges", _Classified)
        assert main(["review_shards", str(changed), str(tmp_path / "s")]) == 0

        plan = json.loads(capsys.readouterr().out)
        assert plan["modes"]["all"] == {"mode": "full", "files": 1}
        text = (tmp_path / "s" / "all.txt").read_text(encoding="utf-8")
        assert (
            text.index("a.py")
            < text.index(ShardFiles.MECHANICAL_HEADING)
            < text.index("m.py")
        )

    def test_chunks_are_always_reviewed_in_full(self, tmp_path, capsys, monkeypatch):
        paths = _gui(ReviewShards.CHUNK * 2 + 1)
        changed = tmp_path / "changed.txt"
        changed.write_text("\n".join(paths) + "\n", encoding="utf-8")
        old, delta = "a" * 40, "b" * 40
        digest = ReviewShards.config_digest()
        markers = {
            "gui-1": ReviewMarker("gui-1", old, "APPROVE", config=digest),
            "gui-2": ReviewMarker("gui-2", delta, "APPROVE", config=digest),
            # The unchunked shard's marker no longer names any shard.
            "gui": ReviewMarker("gui", old, "APPROVE", config=digest),
        }
        comments = tmp_path / "comments.json"
        body = MarkerBoard([]).updated(markers)
        comments.write_text(
            json.dumps([{"user": {"login": "github-actions[bot]"}, "body": body}]),
            encoding="utf-8",
        )

        class _History:
            def __init__(self, root):
                pass

            def is_ancestor(self, sha):
                return True

            def changed_since(self, sha):
                return {paths[70]} if sha == delta else set()

        monkeypatch.setattr(review_shards, "GitHistory", _History)
        out = tmp_path / "s"
        assert main(["review_shards", str(changed), str(out), str(comments)]) == 0

        plan = json.loads(capsys.readouterr().out)
        assert plan["shards"] == ["gui-1", "gui-2", "gui-3"]
        # A chunk's membership can shift, so no chunk carries or reviews a delta.
        assert plan["review"] == ["gui-1", "gui-2", "gui-3"]
        modes = {name: entry["mode"] for name, entry in plan["modes"].items()}
        assert modes == {"gui-1": "full", "gui-2": "full", "gui-3": "full"}


class TestOtherReposAreas:
    def test_a_json_map_replaces_the_areas(self, monkeypatch):
        monkeypatch.setattr(ReviewShards, "AREAS", ReviewShards.AREAS)
        ReviewShards.configure('{"server": ["src/server/"], "docs": ["docs/"]}')
        assert ReviewShards.names() == ("server", "docs", ReviewShards.REST)
        assert ReviewShards.area_of("src/server/app.py") == "server"
        assert ReviewShards.area_of("README.md") == ReviewShards.REST

    def test_an_empty_map_keeps_everything_in_the_rest(self, monkeypatch):
        monkeypatch.setattr(ReviewShards, "AREAS", ReviewShards.AREAS)
        ReviewShards.configure("{}")
        assert ReviewShards.names() == (ReviewShards.REST,)


class TestShardIds:
    @pytest.mark.parametrize(
        "areas", ['{"api.delta": ["a/"]}', '{"web api": ["a/"]}', '{"all": []}']
    )
    def test_ids_the_marker_cannot_read_back_are_rejected(self, monkeypatch, areas):
        monkeypatch.setattr(ReviewShards, "AREAS", ReviewShards.AREAS)
        with pytest.raises(ValueError):
            ReviewShards.configure(areas)

    def test_the_digest_follows_the_areas(self, monkeypatch):
        monkeypatch.setattr(ReviewShards, "AREAS", ReviewShards.AREAS)
        before = ReviewShards.config_digest()
        ReviewShards.configure('{"api": ["src/api/"]}')
        assert ReviewShards.config_digest() != before


class TestCoverageSettings:
    def test_the_mechanical_setting_changes_the_digest(self):
        assert ReviewShards.config_digest(True) != ReviewShards.config_digest(False)

    def test_nul_separated_paths_are_read_exactly(self, tmp_path, capsys, monkeypatch):
        monkeypatch.setenv("REVIEW_SKIP_MECHANICAL", "false")
        changed = tmp_path / "changed.txt"
        changed.write_text("docs/caf\u00e9 notes.md\0README.md\0", encoding="utf-8")
        out = tmp_path / "s"
        assert main(["review_shards", str(changed), str(out)]) == 0
        listed = (out / "all.txt").read_text(encoding="utf-8").splitlines()
        assert sorted(listed) == ["README.md", "docs/caf\u00e9 notes.md"]


class TestShardIdsAndScope:
    def test_a_chunk_style_shard_id_is_refused(self):
        with pytest.raises(ValueError):
            review_shards.ReviewShards.configure(
                json.dumps({"api": ["a/"], "api-1": ["b/"]})
            )

    def test_the_scope_changes_the_digest(self):
        digest = review_shards.ReviewShards.config_digest
        assert digest(True, "rules|base1") != digest(True, "rules|base2")
        assert digest(True, "rules|base1") == digest(True, "rules|base1")
