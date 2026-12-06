"""The companion repositories, read from the bundle the build ships."""

from __future__ import annotations

import gzip
import json

from omnia.core.assistant.knowledge.code import BundleSource


def _bundle(path, data) -> None:
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        json.dump(data, handle)


_DATA = {
    "format": 1,
    "repos": {
        "omnia-infer": {
            "commit": "abc123",
            "files": {
                "src/omnia_infer/server.py": "def serve(port):\n    return port\n",
                "README.md": "# omnia-infer\n\n## Ports\n\nIt listens on a port.\n",
            },
        }
    },
}


class TestBundle:
    def test_every_file_is_cut_and_cited_under_its_repository(self, tmp_path):
        path = tmp_path / BundleSource.FILE
        _bundle(path, _DATA)

        labels = {p.ref.label for p in BundleSource(path).passages()}

        assert labels == {
            "omnia-infer/src/omnia_infer/server.py:serve",
            "omnia-infer/README.md:Ports",
        }
        assert BundleSource(path).repos() == {"omnia-infer": "abc123"}

    def test_no_bundle_is_no_error(self, tmp_path):
        source = BundleSource(tmp_path / "missing.json.gz")

        assert source.passages() == [] and source.fingerprint() == "absent"

    def test_a_broken_or_newer_bundle_is_skipped(self, tmp_path):
        broken = tmp_path / "broken.json.gz"
        broken.write_bytes(b"not gzip")
        newer = tmp_path / "newer.json.gz"
        _bundle(newer, {**_DATA, "format": 99})

        assert BundleSource(broken).passages() == []
        assert BundleSource(newer).passages() == []
