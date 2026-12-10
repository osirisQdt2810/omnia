"""What a grader says about a card: :class:`GraderStatus`."""

from __future__ import annotations

from omnia.core.reviewer.ease_pipeline import GraderStatus


def _status(plugin_id: str, **kw) -> GraderStatus:
    return GraderStatus(plugin_id, plugin_id.title(), plugin_id, "on", **kw)


class TestGraderStatus:
    def test_it_hashes_with_intervals_and_equal_statuses_hash_alike(self):
        status = _status("guard", intervals=((2, 12 * 86_400),))
        twin = _status("guard", intervals=((2, 12 * 86_400),))
        assert status == twin and hash(status) == hash(twin)
        assert len({status, twin, _status("guard")}) == 2

    def test_intervals_read_by_ease_in_a_fresh_dict(self):
        status = _status("guard", intervals=((2, 12 * 86_400),))
        read = status.intervals_by_ease()
        assert read == {2: 12 * 86_400}
        read[3] = 1  # the caller's copy; the status is unchanged
        assert status.intervals_by_ease() == {2: 12 * 86_400}
        assert _status("flip").intervals_by_ease() == {}
