"""Every user-visible string carries its Vietnamese — except where a lane has not finished.

The scan is :mod:`i18n_collect`'s. An area a lane is still translating is listed in
``tests/i18n/pending/<lane>.txt`` and skipped here; the lane deletes its file in its last
commit, and from then on its area is held to this test like every other. On failure the
message holds the coverage of every area that is NOT pending, then each bare string as
``file:line``.
"""

from __future__ import annotations

import pytest

from tests.i18n.i18n_collect import (
    SRC,
    Finding,
    Inventory,
    Pair,
    Pending,
    PythonScanner,
    coverage,
    coverage_table,
)


@pytest.fixture(scope="module")
def inventory() -> Inventory:
    return Inventory.build()


@pytest.fixture(scope="module")
def pending() -> Pending:
    return Pending.load()


class TestNothingIsBare:
    def test_every_string_outside_the_pending_areas_has_its_vietnamese(
        self, inventory, pending
    ):
        finished = pending.without(inventory)
        table = coverage_table(coverage(finished))
        print("\n" + table)
        assert not finished.findings, (
            table + "\n\n" + "\n".join(str(f) for f in finished.findings)
        )


class TestTheScannerStaysWired:
    """A module move that breaks the import match empties the scan rather than failing it."""

    def test_a_file_that_imports_the_i18n_module_yields_pairs(self):
        path = (
            SRC
            / "plugins"
            / "samples"
            / "sample_library"
            / "install"
            / "coordinator.py"
        )

        found = PythonScanner(path).scan()

        assert found.pairs, f"{path} imports the i18n module but yielded no pairs"

    def test_the_tree_wide_pair_count_has_not_collapsed(self, inventory):
        assert len(inventory.pairs) >= 1700


class TestThePendingFiles:
    def test_an_exclusion_takes_a_file_back(self):
        pending = Pending({"l4": ["core/**", "!core/language/i18n.py"]})

        assert pending.owner("core/manager.py") == "l4"
        assert pending.owner("core/language/i18n.py") == ""

    def test_pending_only_hides_its_own_area(self):
        pending = Pending({"l3": ["plugins/intelligence/smart_notes/**"]})
        inventory = Inventory(
            pairs=[Pair("gui/x.py", 1, "Save", "Lưu")],
            findings=[
                Finding("plugins/intelligence/smart_notes/a.py", 2, "bare"),
                Finding("gui/shell/settings/document.py", 3, "bare"),
            ],
        )

        left = pending.without(inventory)

        assert [f.file for f in left.findings] == ["gui/shell/settings/document.py"]
        assert len(left.pairs) == 1


class TestStandardButtons:
    """Qt labels a standard button in Anki's language; Omnia's must relabel it."""

    def _findings(self, tmp_path, monkeypatch, source: str) -> list[str]:
        from tests.i18n import i18n_collect

        monkeypatch.setattr(i18n_collect, "SRC", tmp_path)
        path = tmp_path / "gui" / "dialog.py"
        path.parent.mkdir()
        path.write_text(source, encoding="utf-8")
        return [f.message for f in i18n_collect.PythonScanner(path).scan().findings]

    def test_a_bare_box_or_message_button_is_caught(self, tmp_path, monkeypatch):
        found = self._findings(
            tmp_path,
            monkeypatch,
            "b = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)\n"
            "box.addButton(QMessageBox.StandardButton.Cancel)\n",
        )

        assert len(found) == 2 and all("standard button" in m for m in found)

    def test_a_relabelled_one_is_fine(self, tmp_path, monkeypatch):
        found = self._findings(
            tmp_path,
            monkeypatch,
            "b = localize_buttons(QDialogButtonBox(QDialogButtonBox.StandardButton.Ok))\n"
            "box.addButton(QMessageBox.StandardButton.Cancel).setText(t('Cancel', 'Hủy'))\n"
            "box.addButton('Go', QMessageBox.ButtonRole.AcceptRole)\n",
        )

        assert found == []
