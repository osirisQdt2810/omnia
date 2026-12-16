"""The Prompt cell fades exactly when the row's chain never reads the prompt.

Whether a chain reads its prompt is the ENGINE's question (``Tool.reads_prompt``, a classmethod
over the tool's params, which a user tool may answer any way it likes), so the page is told the
answer rather than guessing it: ``row_to_payload`` carries it on first paint and the
``chain_reads_prompt`` op answers again after every Tools-picker edit. The provider cells keep
their own rule (``uses_provider``) — ``cloze_audio`` speaks through the row's voice without ever
reading the prompt, so the two must not be the same fade.

The page half runs the shipped functions in node on the shared fake DOM, fed the answers the
Python half gives for the same chains, with AnkiVocabulary's own user tools registered.
"""

from __future__ import annotations

import json

import pytest

import omnia.gui.intelligence.smart_notes.document as html_module
from omnia.gui.intelligence.smart_notes.payload import FieldRowCodec
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldConfig
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    TOOL_REGISTRY,
    Tool,
    UserToolLoader,
    UserToolSource,
    UserToolStore,
    get_tool,
)
from omnia.plugins.samples.sample_library.catalog import SampleCatalog
from tests.conftest import REPO_ROOT

_PICK_FAMILY = [
    {
        "tool": "user:pick-relation",
        "params": {
            "explained_field": "",
            "part": "family",
            "source_field": "Word (family)",
            "which": "first",
            "word_field": "Word",
        },
    }
]
_AI = [{"tool": "ai", "params": {}}]
_CLOZE_BLANK = [
    {"tool": "cloze", "params": {"sentence_field": "", "word_field": "Word"}}
]
_CLOZE_NAMED = [
    {"tool": "cloze", "params": {"sentence_field": "Definition", "word_field": "Word"}}
]
_CLOZE_AUDIO_NAMED = [
    {"tool": "cloze_audio", "params": {"source_field": "Definition (cloze)"}}
]


@pytest.fixture
def sample_tools(monkeypatch, tmp_path):
    """AnkiVocabulary's user tools, registered as a real install would register them."""
    sample = SampleCatalog(REPO_ROOT / "docs" / "samples").get("ankivocabulary")
    loader = UserToolLoader(UserToolStore(tmp_path))
    for slug, text in sample.tools.items():
        cls = loader.compile_tool(UserToolSource.parse(slug, text))
        monkeypatch.setitem(TOOL_REGISTRY, cls.name, cls)
    return sample


# -- The Python half: the answer the page is given -------------------------------------------


@pytest.mark.parametrize(
    ("chain", "reads"),
    [
        (_PICK_FAMILY, False),
        (_AI, True),
        (
            _CLOZE_BLANK,
            True,
        ),  # a blank sentence_field falls back to the prompt's first ref
        (_CLOZE_NAMED, False),
        (_CLOZE_AUDIO_NAMED, False),
        (_CLOZE_NAMED + _AI, True),
        ([], True),  # the engine's own answer for an empty chain
        ([{"tool": "user:not-on-this-device", "params": {}}], True),  # cannot be judged
        ("not a list", True),
    ],
)
def test_the_page_is_told_the_engines_answer(sample_tools, chain, reads):
    assert FieldRowCodec.chain_reads_prompt_payload(chain) is reads


def test_a_user_tool_that_declares_nothing_keeps_reading_the_prompt(monkeypatch):
    class Silent(Tool):
        name = "user:silent"
        label = description = "Silent"
        kinds = frozenset({"text"})
        deterministic = True

        def run(self, request, ctx):  # pragma: no cover - never run here
            raise AssertionError

    monkeypatch.setitem(TOOL_REGISTRY, Silent.name, Silent)

    assert (
        FieldRowCodec.chain_reads_prompt_payload(
            [{"tool": "user:silent", "params": {}}]
        )
        is True
    )


def test_the_sample_tools_declare_what_they_read_and_call(sample_tools):
    # Each reads only the fields its params name, and only the speaking one calls the row's
    # provider: so a leftover prompt on their rows is dead text, and so are the Provider /
    # Model / Voice cells of every row but a spoken one.
    for slug in sample_tools.tools:
        cls = get_tool(f"user:{slug}")
        assert cls.uses_provider is (slug == "speak-first-item"), slug
        assert cls.reads_prompt({"source_field": "Synonyms"}) is False, slug
    assert get_tool("user:pick-relation").reads_prompt({"source_field": ""}) is False
    # The audio-file-name tool DOES fall back to the prompt's first ref when left blank.
    names = get_tool("user:extract-audio-file-name")
    assert names.reads_prompt({"source_field": ""}) is True
    assert names.reads_prompt({"source_field": "Word (audio)"}) is False


def test_the_relation_family_row_arrives_with_its_prompt_marked_unread(sample_tools):
    document = json.loads(
        (
            REPO_ROOT / "docs" / "samples" / "ankivocabulary" / "smart_notes.json"
        ).read_text(encoding="utf-8")
    )
    (stored,) = [r for r in document["fields"] if r["field"] == "Relation (family)"]
    payload = FieldRowCodec.row_to_payload(SmartNotesFieldConfig.parse_obj(stored))

    assert payload["prompt"]  # it HAS a prompt — the one nothing reads
    assert payload["reads_prompt"] is False


# -- The page half: what the row shows -------------------------------------------------------


def _function(script: str, name: str) -> str:
    start = script.index(f"  function {name}(")
    return script[start : script.index("\n  }\n", start) + len("\n  }\n")]


def _render_line() -> str:
    script = read_asset(html_module.__file__, "web", "03-render.js")
    start = script.index("    tr.dataset.readsPrompt = row.reads_prompt")
    return script[start : script.index("\n", start)]


def _page() -> str:
    render = read_asset(html_module.__file__, "web", "03-render.js")
    tools = read_asset(html_module.__file__, "web", "09-tools.js")
    return "\n".join(
        [_function(render, "applyKindState"), _function(render, "chainUsesAi")]
        + [
            _function(tools, name)
            for name in ("toolSpec", "readTools", "writeTools", "refreshReadsPrompt")
        ]
    )


def _setup(catalog: list[dict], answers: dict[str, bool]) -> str:
    """The row's DOM, the baked tool catalog, and a bridge that answers like Python would."""
    return f"""
    const TOOLS = {json.dumps(catalog)};
    const ANSWERS = {json.dumps(answers)};
    const pending = [];
    let deferReplies = false;
    function isTts(kind) {{ return kind === "tts"; }}
    function updateToolsSummary(tr) {{}}
    function send(op, data, cb) {{
      calls.push(op);
      const reply = function () {{ cb({{reads_prompt: ANSWERS[JSON.stringify(data.tools)]}}); }};
      if (deferReplies) {{ pending.push(reply); }} else {{ reply(); }}
    }}
    function buildRow(kind) {{
      const tr = make(document.body, "tr", {{}});
      tr.dataset = {{}};
      make(tr, "select", {{class: "sn-type"}}).value = kind;
      make(tr, "td", {{class: "sn-provider-cell"}});
      make(tr, "td", {{class: "sn-model-cell"}});
      make(tr, "td", {{class: "sn-voice-cell"}});
      const cell = make(tr, "td", {{class: "sn-prompt-cell"}});
      make(cell, "div", {{class: "sn-prompt-body sn-lockable"}});
      make(cell, "button", {{class: "sn-lock"}});
      return tr;
    }}
    function faded(tr) {{
      const na = function (sel) {{ return tr.querySelector(sel).classList.contains("sn-na"); }};
      return {{
        prompt: na(".sn-prompt-body"),
        promptCell: na(".sn-prompt-cell"),
        provider: na(".sn-provider-cell"),
      }};
    }}
    """


def _catalog() -> list[dict]:
    return [
        {"name": name, "uses_provider": get_tool(name).uses_provider}
        for name in ("ai", "cloze", "cloze_audio", "user:pick-relation")
    ]


_CHAINS = {
    "pick-relation": (_PICK_FAMILY, "text"),
    "ai": (_AI, "text"),
    "cloze, blank sentence": (_CLOZE_BLANK, "text"),
    "cloze_audio, named source": (_CLOZE_AUDIO_NAMED, "tts"),
}


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("pick-relation", {"prompt": True, "promptCell": False, "provider": True}),
        ("ai", {"prompt": False, "promptCell": False, "provider": False}),
        (
            "cloze, blank sentence",
            {"prompt": False, "promptCell": False, "provider": True},
        ),
        # Reaches a provider (it speaks) yet never reads the prompt: two different fades.
        (
            "cloze_audio, named source",
            {"prompt": True, "promptCell": False, "provider": False},
        ),
    ],
)
def test_first_paint_fades_the_prompt_of_a_chain_that_never_reads_it(
    run_in_page, sample_tools, label, expected
):
    chain, kind = _CHAINS[label]
    row = {"reads_prompt": FieldRowCodec.chain_reads_prompt_payload(chain)}

    (shown,) = run_in_page(
        _setup(_catalog(), {}),
        _page(),
        f"const row = {json.dumps(row)};",
        f"const tr = buildRow({json.dumps(kind)});",
        f"tr.dataset.tools = {json.dumps(json.dumps(chain))};",
        _render_line(),
        f"applyKindState(tr, {json.dumps(kind)}); out.push(faded(tr));",
    )

    assert shown == expected


@pytest.mark.parametrize(
    ("label", "prompt_faded"),
    [
        ("pick-relation", True),
        ("ai", False),
        ("cloze, blank sentence", False),
        ("cloze_audio, named source", True),
    ],
)
def test_editing_the_chain_asks_again_and_fades_on_the_answer(
    run_in_page, sample_tools, label, prompt_faded
):
    chain, kind = _CHAINS[label]
    answers = {
        json.dumps(
            chain, separators=(",", ":")
        ): FieldRowCodec.chain_reads_prompt_payload(chain)
    }

    shown, asked = run_in_page(
        _setup(_catalog(), answers),
        _page(),
        f"const tr = buildRow({json.dumps(kind)});",
        "tr.dataset.tools = '[]'; tr.dataset.readsPrompt = '1';",
        f"writeTools(tr, {json.dumps(chain)});",
        "out.push(faded(tr).prompt, calls);",
    )

    assert shown is prompt_faded
    assert asked == ["chain_reads_prompt"]


def test_an_answer_for_a_chain_the_row_no_longer_holds_is_dropped(
    run_in_page, sample_tools
):
    compact = {"separators": (",", ":")}
    answers = {
        json.dumps(_PICK_FAMILY, **compact): FieldRowCodec.chain_reads_prompt_payload(
            _PICK_FAMILY
        ),
        json.dumps(_AI, **compact): FieldRowCodec.chain_reads_prompt_payload(_AI),
    }

    (shown,) = run_in_page(
        _setup(_catalog(), answers),
        _page(),
        "const tr = buildRow('text'); tr.dataset.tools = '[]';",
        "deferReplies = true;",
        f"writeTools(tr, {json.dumps(_PICK_FAMILY)});",
        f"writeTools(tr, {json.dumps(_AI)});",
        # The AI chain's answer lands first, then the stale "pick-relation reads nothing".
        "pending[1](); pending[0](); out.push(faded(tr).prompt);",
    )

    assert shown is False


def test_an_emptied_chain_is_lit_without_a_round_trip(run_in_page, sample_tools):
    shown, asked = run_in_page(
        _setup(_catalog(), {}),
        _page(),
        "const tr = buildRow('text'); tr.dataset.tools = '[]'; tr.dataset.readsPrompt = '0';",
        "writeTools(tr, []); out.push(faded(tr).prompt, calls);",
    )

    assert shown is False
    assert asked == []


@pytest.mark.parametrize(
    ("chain", "kind", "kept"),
    [
        # Text → sound: cloze is text-only; nothing left, so the AI tool alone.
        ([{"tool": "cloze", "params": {}}], "tts", ["ai"]),
        # An emptied chain never stays empty.
        ([], "tts", ["ai"]),
        # A tool that serves the new kind is kept, in its place.
        ([{"tool": "ai", "params": {}}], "tts", ["ai"]),
    ],
)
def test_a_kind_change_keeps_the_tools_that_serve_the_new_kind(
    run_in_page, sample_tools, chain, kind, kept
):
    tools = read_asset(html_module.__file__, "web", "09-tools.js")

    catalog = [
        {"name": name, "kinds": sorted(get_tool(name).kinds)}
        for name in ("ai", "cloze", "cloze_audio")
    ]

    (result,) = run_in_page(
        _setup(catalog, {}),
        _function(tools, "toolSpec"),
        _function(tools, "toolsForKind"),
        f"out.push(toolsForKind({json.dumps(chain)}, {json.dumps(kind)})"
        ".map(function (e) { return e.tool; }));",
    )

    assert result == kept
