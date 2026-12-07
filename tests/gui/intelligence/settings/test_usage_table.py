"""The usage table: a column reads one way, its header included.

Its headers were left-aligned over right-aligned figures, and the table spread every column over
the window, so "Calls" sat far from its 4 and drifted further as the window grew. A figure
column now wears ``omnia-num`` on its header AND its cells, and the date ``omnia-fit``; the
shared data table (``gui/shell/kit/web/tokens.css``, pinned in ``tests/gui/shell/kit/test_assets.py``) aligns and
sizes them. The shipped ``renderUsageTable``, run in node.
"""

from __future__ import annotations

import json

import pytest

from tests.conftest import SRC_ROOT
from tests.gui.data_table import TableColumns, page_function, run_node

_WEB = SRC_ROOT / "omnia/gui/intelligence/settings/web"

#: A row of each shape: exact tokens, a character count, and a model never used.
_ROWS = [
    {"provider": "gemini", "model": "gemini-2.5-flash", "calls": 128, "in_tokens": 51234,
     "out_tokens": 20412, "last_used_ts": 1764900000},
    {"provider": "edge_tts", "model": "(default)", "calls": 4, "in_chars": 3878,
     "out_chars": 6292224, "last_used_ts": 1764900000},
    {"provider": "openrouter", "model": "qwen3", "calls": 0},
]  # fmt: skip


@pytest.fixture(scope="module")
def table() -> TableColumns:
    account = (_WEB / "02-account.js").read_text(encoding="utf-8")
    shipped = "\n".join(
        page_function(account, name)
        for name in ("renderUsageTable", "amount", "fmtTime")
    )
    script = f"""
function t(en) {{ return en; }}
function esc(value) {{ return String(value == null ? "" : value); }}
const acctUsageEl = {{innerHTML: ""}};
const acctSubtab = "text";
const acctModels = {{text: {json.dumps(_ROWS)}}};
{shipped}
renderUsageTable();
process.stdout.write(acctUsageEl.innerHTML);
"""
    return TableColumns(run_node(script))


def test_it_is_the_shared_data_table():
    account = (_WEB / "02-account.js").read_text(encoding="utf-8")

    assert '<table class="omnia-table">' in page_function(account, "renderUsageTable")


@pytest.mark.parametrize("header", ["Calls", "In", "Out"])
def test_a_figure_column_is_right_aligned_header_and_cells(table, header):
    """The header wears the class its figures do, so it sits right above them."""
    head, cells = table.column(header)

    assert "omnia-num" in head
    assert cells and all("omnia-num" in cell for cell in cells)


@pytest.mark.parametrize("header", ["Provider", "Model"])
def test_a_text_column_is_left_aligned_and_takes_the_spare_width(table, header):
    head, cells = table.column(header)

    assert not head & {"omnia-num", "omnia-fit"}
    assert all(not cell & {"omnia-num", "omnia-fit"} for cell in cells)


def test_the_date_reads_left_at_its_own_width(table):
    head, cells = table.column("Last")

    assert "omnia-fit" in head and "omnia-num" not in head
    assert all(cell == {"omnia-fit"} for cell in cells)


def test_every_column_is_in_its_place(table):
    assert list(table.headers) == ["Provider", "Model", "Calls", "In", "Out", "Last"]


class TestTheProviderColumn:
    def test_a_row_is_named_by_its_label_not_the_class_it_was_recorded_under(self):
        """An endpoint's calls are recorded as ``openai_compatible``; the table read so."""
        account = (_WEB / "02-account.js").read_text(encoding="utf-8")
        shipped = "\n".join(
            page_function(account, name)
            for name in ("renderUsageTable", "amount", "fmtTime")
        )
        rows = [
            {"provider": "openai_compatible", "label": "remote::gpu", "model": "m"},
            {"provider": "gemini", "model": "g"},
        ]
        script = f"""
function t(en) {{ return en; }}
function esc(value) {{ return String(value == null ? "" : value); }}
const acctUsageEl = {{innerHTML: ""}};
const acctSubtab = "text";
const acctModels = {{text: {json.dumps(rows)}}};
{shipped}
renderUsageTable();
process.stdout.write(acctUsageEl.innerHTML);
"""
        html = run_node(script)

        assert "<td>remote::gpu</td>" in html and "openai_compatible" not in html
        assert "<td>gemini</td>" in html  # a row with no label keeps its id
