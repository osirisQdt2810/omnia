"""The Sync window and the picker speak Omnia's language.

The panel keeps its sentences as pairs where they are pairs, so a window redrawn after the
EN | VI switch rewords them; everything computed for a page is resolved when it is computed.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core import i18n  # noqa: E402
from omnia.core.i18n import Text  # noqa: E402
from omnia.gui.sync.dialog import SyncDialog  # noqa: E402
from omnia.gui.sync.html import PanelState, build_sync_html  # noqa: E402


class _Inventory:
    machine = ""
    decks = ()
    note_types = ()

    class config:  # noqa: N801 - the shape OfferDialog reads
        features = ()


class TestThePanel:
    def test_it_is_drawn_in_vietnamese(self):
        i18n.set_language("vi")

        page = build_sync_html(PanelState(), dark=False)

        assert "Máy tính này" in page
        assert "Máy tính kia" in page
        assert 'window.__OMNIA_LANG = "vi"' in page

    def test_relanguage_rewords_a_status_already_on_screen(self, monkeypatch):
        panel = SyncDialog.__new__(SyncDialog)
        panel._state = PanelState(
            sharing=True,
            machine_id="1",
            access_code="2",
            local_status=Text("The code changed.", "Mã đã đổi."),
            status=Text("Connected to {machine}.", "Đã kết nối với {machine}.").format(
                machine="the-mac"
            ),
            connected=True,
        )
        drawn: dict = {}
        monkeypatch.setattr(
            SyncDialog, "_render", lambda self: build_sync_html(self._state, dark=False)
        )
        monkeypatch.setattr(
            panel,
            "setWindowTitle",
            lambda title: drawn.update(title=title),
            raising=False,
        )
        monkeypatch.setattr(panel, "set_html", lambda html: drawn.update(html=html))

        i18n.set_language("vi")
        panel.relanguage()

        assert drawn["title"] == "Omnia — Đồng bộ"
        assert "Mã đã đổi." in drawn["html"]
        assert "Đã kết nối với the-mac." in drawn["html"]


class TestThePicker:
    def test_it_is_drawn_in_vietnamese(self):
        from omnia.gui.sync.offer_html import build_offer_html

        i18n.set_language("vi")

        page = build_offer_html(_Inventory(), dark=False)

        assert "<h1>Trên máy tính kia</h1>" in page
        assert "Máy tính đó không có deck nào." in page

    def test_the_clash_sentences_are_in_vietnamese(self):
        from omnia.core.sync.clash import KEEP, Clashes, describe

        i18n.set_language("vi")

        lines = describe(Clashes(decks=tuple(f"D{n}" for n in range(6))), KEEP)

        assert lines[0].startswith("D0, D1, D2, D3 và 2 mục khác — đã có ở đây.")
        assert lines[-1] == "Note có ở cả hai máy sẽ được giữ nguyên như ở máy này."


class TestProgressAndOutcome:
    def test_a_pull_in_progress_is_described_in_vietnamese(self):
        from omnia.core.sync.progress import DOWNLOADING, Progress

        i18n.set_language("vi")

        summary = Progress(
            phase=DOWNLOADING, done_bytes=50, total_bytes=100, eta_seconds=600
        ).summary()

        assert summary == "Đang chép sang… · 50% · còn khoảng 10 phút"

    def test_what_arrived_is_said_in_vietnamese(self):
        from omnia.gui.sync.apply import ApplyResult

        result = ApplyResult()
        result.notes_added = 3
        result.notes_updated = 1

        i18n.set_language("vi")

        assert result.summary == "3 note mới, 1 note được cập nhật"

    def test_a_finished_pull_rewords_its_outcome_after_a_switch(self):
        from omnia.gui.sync.job import _OUR_FAULT, PullJob

        job = PullJob(client=None, request=None, repo=None)
        job._result = _OUR_FAULT

        assert job.result.startswith("Something went wrong")
        i18n.set_language("vi")
        assert job.result.startswith("Đã có lỗi trên máy tính này")


class TestWhyAConnectionFailed:
    def test_a_wrong_code_is_said_in_vietnamese(self):
        from omnia.core.sync.client import _from_status

        i18n.set_language("vi")

        assert i18n.tr(_from_status(403, "")).startswith(
            "Mã truy cập này không mở được"
        )

    def test_a_mistyped_id_is_said_in_vietnamese(self):
        from omnia.core.i18n import message_of
        from omnia.core.sync import PairingError, parse_machine_id

        try:
            parse_machine_id("")
        except PairingError as exc:
            error = exc

        assert str(error) == "no ID was entered"
        i18n.set_language("vi")
        assert message_of(error) == "chưa nhập ID"

    def test_the_inventorys_own_sentence_survives_the_client(self):
        from omnia.core.i18n import message_of
        from omnia.core.sync.client import SyncError
        from omnia.core.sync.inventory import OLDER_OMNIA, InventoryError

        wrapped = SyncError(*InventoryError(OLDER_OMNIA).args)

        i18n.set_language("vi")
        assert message_of(wrapped).startswith("máy kia chạy Omnia cũ hơn máy này")
