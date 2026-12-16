"""``LibraryRow``: one model of the Local models catalog, read only — its badges, whether and
where it is installed, its state line in both languages, and its payload."""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import set_language
from omnia.core.system.native_runtimes.omnia_infer.report import LibraryRow
from tests.core.system.native_runtimes.omnia_infer.report import samples


@pytest.fixture(autouse=True)
def _english():
    set_language("en")
    yield
    set_language("en")


def _row(modes: dict, *, in_use: bool = False, gpu_unread: bool = False) -> LibraryRow:
    raw = samples.model("whisper-small", "stt", "Whisper small", 480, modes)
    (model,) = samples.listing([raw]).models
    return LibraryRow(model, in_use=in_use, gpu_unread=gpu_unread)


_INSTALLED = {"env": "prepared", "weights": "present"}


class TestBadges:
    def test_a_badge_per_mode_with_a_build_here(self):
        row = _row(
            {
                "cpu": samples.mode(**_INSTALLED),
                "gpu": samples.mode("blocked", reason_code="no_gpu"),
            }
        )

        chips = row.size_payload()["chips"]

        assert [(c["mode"], c["available"], c["installed"]) for c in chips] == [
            ("cpu", True, True),
            ("gpu", False, False),
        ]
        assert chips[1]["reason"] == "No GPU was found."

    def test_a_mode_with_no_build_has_no_badge(self):
        row = _row({"cpu": samples.mode(), "gpu": samples.mode("no_build")})

        assert [m for m, _ in row.chips()] == ["cpu"]

    def test_a_gpu_that_could_not_be_read_shows_cpu_only(self):
        row = _row({"cpu": samples.mode(), "gpu": samples.mode()}, gpu_unread=True)

        assert [m for m, _ in row.chips()] == ["cpu"]

    def test_a_model_with_no_badge_is_not_listed(self):
        assert not _row({"cpu": samples.mode("filtered")}).visible


class TestState:
    def test_installed_says_where(self):
        row = _row(
            {"cpu": samples.mode(**_INSTALLED), "gpu": samples.mode(**_INSTALLED)}
        )

        assert row.installed_modes() == ["cpu", "gpu"]
        assert str(row.status()) == "Installed (CPU, GPU)"

    def test_loaded_now_says_so(self):
        row = _row({"cpu": samples.mode(**_INSTALLED)}, in_use=True)

        assert str(row.status()) == "Installed (CPU) · Loaded now"

    def test_files_without_their_runtime_are_not_installed(self):
        row = _row({"cpu": samples.mode(weights="present")})

        assert not row.installed
        assert str(row.status()).startswith("Not installed")

    def test_blocked_everywhere_says_why_per_mode(self):
        row = _row(
            {
                "cpu": samples.mode("blocked", reason_code="not_viable"),
                "gpu": samples.mode(
                    "blocked", reason_code="insufficient_memory", needs_mib=19000
                ),
            }
        )

        assert row.blocked
        status = str(row.status())
        assert status.startswith("CPU: ") and "GPU: " in status and "19000 MB" in status

    def test_vietnamese_too(self):
        set_language("vi")
        row = _row({"cpu": samples.mode(**_INSTALLED)}, in_use=True)

        assert row.size_payload()["status"] == "Đã cài (CPU) · Đã nạp"


class TestPayload:
    def test_the_snapshot(self):
        row = _row({"cpu": samples.mode(**_INSTALLED, recommended=True)})

        payload = row.size_payload()

        assert payload == {
            "id": "whisper-small",
            "kind": "stt",
            "name": "Whisper small",
            "size": "480 MB",
            "licence": "Apache-2.0",
            "language": "",
            "recommended": True,
            "chips": [
                {
                    "mode": "cpu",
                    "label": "CPU",
                    "available": True,
                    "installed": True,
                    "reason": "",
                }
            ],
            "blocked": False,
            "in_use": False,
            "installed": True,
            "status": "Installed (CPU)",
        }

    def test_nothing_on_the_row_acts(self):
        payload = _row({"cpu": samples.mode()}).size_payload()

        assert not {"prepare", "remove", "update", "retry", "job"} & set(payload)
