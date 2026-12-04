"""Cultivation's DSA tables: a column reads one way, its header included.

They already marked their figure columns, but the page's own header rule (``.cv-table th``)
outranked the class, so "Open for", "Problem rating" and "Your change" stayed left-aligned over
right-aligned figures across a full-width table. They now draw with the shared data table
(``gui/web/tokens.css``). The shipped ``renderDsaDetail``, run in node.
"""

from __future__ import annotations

import json
import re

import pytest

from tests.conftest import SRC_ROOT
from tests.gui.data_table import TableColumns, page_function, run_node

_JS = SRC_ROOT / "omnia/gui/cultivation/web/cultivation.js"

_CARD = {
    "debts": [{"lc_id": 146, "title": "LRU Cache", "opened": "2026-11-20", "days": 15,
               "warn": True}],
    "recent": [{"day": "2026-12-04", "lc_id": 146, "title": "LRU Cache", "status": "solution",
                "rating": 1650, "delta": -2.5, "note": "looked it up"}],
}  # fmt: skip


@pytest.fixture(scope="module")
def tables() -> list[TableColumns]:
    source = _JS.read_text(encoding="utf-8")
    shipped = "\n".join(
        page_function(source, name)
        for name in (
            "esc",
            "num",
            "signed",
            "days",
            "th",
            "textLine",
            "renderDsaDetail",
        )
    )
    script = f"""
function t(en, vi, args) {{ return en.replace(/\\{{(\\w+)\\}}/g, (_, k) => args[k]); }}
const detail = {{innerHTML: ""}};
const $ = () => detail;
{shipped}
renderDsaDetail({json.dumps(_CARD)});
process.stdout.write(detail.innerHTML);
"""
    html = run_node(script)
    return [TableColumns(table) for table in re.findall(r"<table.*?</table>", html)]


def test_both_are_the_shared_data_table():
    detail = page_function(_JS.read_text(encoding="utf-8"), "renderDsaDetail")

    assert detail.count('<table class="omnia-table">') == 2


@pytest.mark.parametrize(
    ("which", "header"),
    [(0, "Open for"), (1, "Problem rating"), (1, "Your change")],
)
def test_a_figure_column_is_right_aligned_header_and_cells(tables, which, header):
    head, cells = tables[which].column(header)

    assert "omnia-num" in head
    assert cells and all("omnia-num" in cell for cell in cells)


@pytest.mark.parametrize(
    ("which", "header"), [(0, "Title"), (1, "Problem"), (1, "Note")]
)
def test_a_text_column_is_left_aligned_and_takes_the_spare_width(tables, which, header):
    head, cells = tables[which].column(header)

    assert not head & {"omnia-num", "omnia-fit"}
    assert all(not cell & {"omnia-num", "omnia-fit"} for cell in cells)
