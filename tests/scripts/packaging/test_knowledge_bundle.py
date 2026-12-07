"""The companion repositories packed for the Assistant (ADR-069): what goes in, what stays out."""

from __future__ import annotations

import gzip
import json
import zipfile

from scripts.packaging.build_addon import AddonBuilder
from scripts.packaging.knowledge_bundle import KnowledgeBundle


def _repo(root, name: str, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / "3rdparty" / name / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _read(data: bytes) -> dict:
    return json.loads(gzip.decompress(data))


class TestCollect:
    def test_readable_sources_go_in_and_tests_ci_and_builds_stay_out(self, tmp_path):
        _repo(
            tmp_path,
            "omnia-infer",
            {
                "README.md": "# omnia-infer\n",
                "src/omnia_infer/server.py": "def serve(): ...\n",
                "src/omnia_infer/web/app.min.js": "x",
                "src/omnia_infer/data.json": "{}",
                "tests/test_server.py": "def test_x(): ...\n",
                ".github/workflows/ci.md": "ci",
                "dist/old.py": "x = 1\n",
            },
        )

        repos = KnowledgeBundle(tmp_path).collect()

        assert sorted(repos["omnia-infer"]["files"]) == [
            "README.md",
            "src/omnia_infer/server.py",
        ]

    def test_a_repo_that_is_not_checked_out_is_skipped(self, tmp_path, capsys):
        _repo(tmp_path, "omnia-web-clipper", {"src/content.js": "function clip() {}\n"})
        (tmp_path / "3rdparty" / "omnia-infer").mkdir()

        repos = KnowledgeBundle(tmp_path).collect()

        assert list(repos) == ["omnia-web-clipper"]
        assert "omnia-infer is not checked out" in capsys.readouterr().out

    def test_a_file_over_the_limit_stays_out(self, tmp_path, monkeypatch):
        monkeypatch.setattr(KnowledgeBundle, "MAX_FILE_BYTES", 10)
        _repo(tmp_path, "omnia-infer", {"a.py": "x = 1\n", "b.py": "y = 2  # long\n"})

        assert list(KnowledgeBundle(tmp_path).collect()["omnia-infer"]["files"]) == [
            "a.py"
        ]

    def test_private_and_hidden_folders_stay_out_of_a_plain_folder(self, tmp_path):
        _repo(
            tmp_path,
            "omnia-infer",
            {
                "a.py": "x = 1\n",
                "archive/notes.md": "private",
                ".cache/b.py": "y = 2\n",
            },
        )

        assert list(KnowledgeBundle(tmp_path).collect()["omnia-infer"]["files"]) == [
            "a.py"
        ]

    def test_a_checkout_git_cannot_list_is_skipped_not_walked(
        self, tmp_path, monkeypatch, capsys
    ):
        import subprocess

        _repo(tmp_path, "omnia-infer", {"a.py": "x = 1\n", "secret.md": "ignored"})
        (tmp_path / "3rdparty" / "omnia-infer" / ".git").write_text("gitdir: elsewhere")

        def refuse(*_args, **_kwargs):
            raise subprocess.CalledProcessError(128, "git", stderr="dubious ownership")

        monkeypatch.setattr(subprocess, "run", refuse)

        assert KnowledgeBundle(tmp_path).collect() == {}
        assert "git cannot list omnia-infer" in capsys.readouterr().out


class TestWrite:
    def test_the_bundle_is_the_format_the_add_on_reads(self, tmp_path):
        from omnia.core.intelligence.assistant.knowledge.sources import BundleSource

        _repo(tmp_path, "omnia-infer", {"src/server.py": "def serve(port): ...\n"})

        target = KnowledgeBundle(tmp_path).write(tmp_path / "out")

        assert target is not None and target.name == BundleSource.FILE
        assert _read(target.read_bytes())["format"] == BundleSource.FORMAT
        labels = [p.ref.label for p in BundleSource(target).passages()]
        assert labels == ["omnia-infer/src/server.py:serve"]

    def test_the_same_sources_give_the_same_bytes(self, tmp_path):
        _repo(tmp_path, "omnia-infer", {"a.py": "x = 1\n"})

        assert KnowledgeBundle(tmp_path).data() == KnowledgeBundle(tmp_path).data()

    def test_no_repo_no_bundle(self, tmp_path):
        assert KnowledgeBundle(tmp_path).write(tmp_path / "out") is None


class TestTheBuild:
    def test_the_archive_carries_the_bundle_when_there_is_one(
        self, monkeypatch, tmp_path
    ):
        monkeypatch.setattr(KnowledgeBundle, "data", lambda _self: b"bundle")

        archive = AddonBuilder(dist_dir=tmp_path).build()

        with zipfile.ZipFile(archive) as zf:
            assert zf.read("knowledge/subrepos.json.gz") == b"bundle"

    def test_without_one_the_build_still_succeeds(self, monkeypatch, tmp_path):
        monkeypatch.setattr(KnowledgeBundle, "data", lambda _self: None)

        archive = AddonBuilder(dist_dir=tmp_path).build()

        with zipfile.ZipFile(archive) as zf:
            assert not [n for n in zf.namelist() if n.startswith("knowledge/")]
