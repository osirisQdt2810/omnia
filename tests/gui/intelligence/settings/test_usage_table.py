"""The usage table: a column reads one way, its header included.

Its headers were left-aligned over right-aligned figures, and the table spread every column over
the window, so "Calls" sat far from its 4 and drifted further as the window grew. A figure
column now wears ``omnia-num`` on its header AND its cells, and the date ``omnia-fit``; the
shared data table (``gui/shell/kit/web/tokens.css``, pinned in ``tests/gui/shell/kit/test_assets.py``) aligns and
sizes them. The shipped ``renderUsageTable``, run in node.
"""

from __future__ import annotations

import json
import re
from typing import ClassVar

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


#: The page functions the table is drawn with.
_FUNCTIONS = (
    "renderUsageTable",
    "modelName",
    "breakable",
    "figure",
    "amount",
    "fileSize",
    "lastCell",
)


def _drawn(rows: list[dict], kind: str = "text", lang: str = "en") -> str:
    """The table's HTML as the shipped functions draw ``rows`` on ``kind``'s tab."""
    account = (_WEB / "02-account.js").read_text(encoding="utf-8")
    shipped = "\n".join(page_function(account, name) for name in _FUNCTIONS)
    i18n = (SRC_ROOT / "omnia/gui/shell/kit/web/i18n.js").read_text(encoding="utf-8")
    translate = i18n[i18n.index("function t(") :].split("\n}\n", 1)[0] + "\n}"
    return run_node(f"""
const window = {{__OMNIA_LANG: {json.dumps(lang)}}};
{translate}
function esc(value) {{ return String(value == null ? "" : value); }}
const acctUsageEl = {{innerHTML: ""}};
const acctSubtab = {json.dumps(kind)};
const acctModels = {{[acctSubtab]: {json.dumps(rows)}}};
{shipped}
renderUsageTable();
process.stdout.write(acctUsageEl.innerHTML);
""")


def _cells(html: str) -> list[list[str]]:
    """The text of each body row's cells (a no-break space read as a space)."""
    return [
        [
            re.sub(r"<[^>]+>", "", cell).replace("\u00a0", " ")
            for cell in re.findall(r"<td.*?</td>", row)
        ]
        for row in re.findall(r"<tr>(?=<td).*?</tr>", html)
    ]


@pytest.fixture(scope="module")
def table() -> TableColumns:
    return TableColumns(_drawn(_ROWS))


def test_it_is_the_shared_data_table():
    account = (_WEB / "02-account.js").read_text(encoding="utf-8")

    assert '<table class="omnia-table sn-usage">' in page_function(
        account, "renderUsageTable"
    )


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
    def test_a_row_is_named_by_its_label_or_else_its_id(self):
        rows = [
            {"provider": "custom:gpu", "label": "gpu", "model": "m"},
            {"provider": "gemini", "model": "g"},
        ]

        assert [row[0] for row in _cells(_drawn(rows))] == ["gpu", "gemini"]


class TestTheSoundTab:
    _ROW: ClassVar[dict] = {
        "provider": "custom:home-server",
        "label": "home-server",
        "model": "kokoro-82m",
        "voice": "af_heart",
        "calls": 42404,
        "in_chars": 27076907,
        "out_chars": 12152881152,
    }

    def test_the_voice_has_a_column_there_only(self):
        sound = TableColumns(_drawn([self._ROW], "sound"))
        image = TableColumns(_drawn([self._ROW], "image"))

        assert list(sound.headers) == [
            "Provider",
            "Model",
            "Voice",
            "Calls",
            "In",
            "Out",
            "Last",
        ]
        assert "Voice" not in image.headers

    def test_the_model_and_the_voice_are_each_in_their_column(self):
        assert _cells(_drawn([self._ROW], "sound"))[0][:3] == [
            "home-server",
            "kokoro-82m",
            "af_heart",
        ]

    def test_no_model_is_a_dash_and_no_voice_the_default(self):
        row = {**self._ROW, "model": "", "voice": ""}

        assert _cells(_drawn([row], "sound"))[0][1:3] == ["—", "(default)"]
        assert _cells(_drawn([row], "sound", "vi"))[0][1:3] == ["—", "(mặc định)"]

    @pytest.mark.parametrize(
        ("lang", "figures"),
        [
            ("en", ["42,404", "27,076,907 ch", "12.2 GB"]),
            ("vi", ["42.404", "27.076.907 ký tự", "12,2 GB"]),
        ],
    )
    def test_numbers_are_written_as_the_page_s_language_does(self, lang, figures):
        assert _cells(_drawn([self._ROW], "sound", lang))[0][3:6] == figures

    def test_a_long_voice_breaks_between_its_words(self):
        row = {**self._ROW, "voice": "en-US-AndrewMultilingualNeural"}

        assert "Andrew<wbr>Multilingual<wbr>Neural" in _drawn([row], "sound")


class TestTheOutColumn:
    @pytest.mark.parametrize("kind", ["image", "sound"])
    @pytest.mark.parametrize(
        ("size", "shown"),
        [
            (0, "0"),
            (12, "0.1 KB"),
            (96_000, "96 KB"),
            (999_960, "1 MB"),
            (6_292_224, "6.3 MB"),
        ],
    )
    def test_a_file_is_a_size(self, kind, size, shown):
        row = {"provider": "p", "model": "m", "out_chars": size, "out_tokens": 1290}

        assert _cells(_drawn([row], kind))[0][-2] == shown

    def test_a_text_is_its_tokens_or_else_its_characters(self):
        rows = [
            {"provider": "p", "model": "m", "out_tokens": 20412, "out_chars": 99999},
            {"provider": "p", "model": "m", "out_chars": 6100},
        ]

        assert [row[-2] for row in _cells(_drawn(rows))] == ["20,412 tok", "6,100 ch"]


def test_the_last_use_is_a_day_with_its_time_in_the_title():
    html = _drawn([{"provider": "p", "model": "m", "last_used_ts": 1764900000}])

    assert re.fullmatch(r"\d+/\d+/2025", _cells(html)[0][-1])
    assert re.search(r'title="\d+/\d+/2025, [\d:]+', html)


def test_a_narrow_pane_breaks_a_long_id_instead_of_widening_the_table():
    css = (_WEB / "page.css").read_text(encoding="utf-8")

    assert ".sn-usage td { overflow-wrap: anywhere; }" in css
