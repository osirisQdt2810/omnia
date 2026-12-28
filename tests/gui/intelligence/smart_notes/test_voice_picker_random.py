"""A sound field's Voice picker offers "Random voice (<Language>)" for a pinned provider.

The shipped page functions, run in node over a DOM just big enough — the pattern of
``test_provider_picker.py``. What is pinned: where the random choices sit, that a saved one is
shown selected (or kept as "(saved)" when the provider does not offer it), that the hover text
names the voices that may speak, and that switching provider keeps a random choice only when
the new provider offers it too. Auto-detect is a voice there too: a row naming a provider keeps
it as its blank voice, a row on "(inherit)" offers it beside "(inherit)".
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from tests.conftest import SRC_ROOT

_WEB = SRC_ROOT / "omnia/gui/intelligence/smart_notes/web"
#: The page's translator (`t()`), which every shipped label goes through; in English here.
_TRANSLATOR = 'var window = {__OMNIA_LANG: "en"};\n' + (
    SRC_ROOT / "omnia/gui/shell/kit/web/i18n.js"
).read_text(encoding="utf-8")

_CATALOG = {
    "auto_voice": {"value": "auto_voices", "label": "Auto-detect (per language)"},
    "voices": {
        "edge_tts": [
            {"voice": "vi-VN-HoaiMyNeural", "label": "Vietnamese · HoaiMy · Female"},
            {"voice": "vi-VN-NamMinhNeural", "label": "Vietnamese · NamMinh · Male"},
        ],
        "viettts": [{"voice": "nu", "label": "Vietnamese · nu · Female"}],
        "custom:home": [
            {"voice": "an", "label": "Vietnamese · An", "model": "talker"},
            {"voice": "nam", "label": "Vietnamese · Nam", "model": "talker"},
        ],
    },
    "languages": [{"code": "vi", "label": "Vietnamese"}],
    "random_voices": {
        "edge_tts": [
            {
                "value": "random:en",
                "lang": "en",
                "label": "Random voice (English)",
                "voices": ["Aria · Female", "Guy · Male"],
            },
            {
                "value": "random:vi",
                "lang": "vi",
                "label": "Random voice (Vietnamese)",
                "voices": ["HoaiMy · Female", "NamMinh · Male"],
            },
        ],
        "viettts": [
            {
                "value": "random:vi",
                "lang": "vi",
                "label": "Random voice (Vietnamese)",
                "voices": ["nu · Female", "nam · Male"],
            }
        ],
        "custom:home": [
            {
                "value": "random:vi:an|nam",
                "lang": "vi",
                "label": "Random voice (Vietnamese)",
                "model": "talker",
                "voices": ["An", "Nam"],
            }
        ],
    },
}


def _function(source: str, name: str) -> str:
    """The top-level page function ``name``, cut out of its piece of the page IIFE."""
    found = re.search(rf"  function {name}\(.*?\n  \}}", source, re.S)
    assert found, f"{name} moved"
    return found.group(0)


def _run(steps: str, saved: str, model: str = "") -> list[dict]:
    """Run ``steps`` (JS calling ``rebuildVoice``/``pick``/``snap``) and return the snapshots."""
    bridge = (_WEB / "01-bridge.js").read_text(encoding="utf-8")
    catalog = (_WEB / "02-catalog.js").read_text(encoding="utf-8")
    render = (_WEB / "03-render.js").read_text(encoding="utf-8")
    shipped = "\n".join(
        [
            _function(bridge, "opt"),
            _function(catalog, "isTts"),
            _function(catalog, "voiceEntries"),
            _function(catalog, "randomVoiceEntries"),
            _function(catalog, "savedRandomVoice"),
            _function(render, "fillCellSelect"),
            _function(render, "voiceTitle"),
            _function(render, "rebuildVoice"),
        ]
    )
    script = f"""
{_TRANSLATOR}
function node(tag) {{
  return {{tag, children: [], className: "", textContent: "", value: "", selected: false,
    title: "", innerHTML: "", handlers: {{}},
    get options() {{ return this.children; }},
    appendChild(c) {{ this.children.push(c); if (c.selected) {{ this.value = c.value; }} }},
    addEventListener(ev, fn) {{ this.handlers[ev] = fn; }},
    querySelector(sel) {{
      const cls = sel.slice(1);
      for (const c of this.children) {{
        if ((c.className || "").split(" ").includes(cls)) {{ return c; }}
        const deep = c.querySelector ? c.querySelector(sel) : null;
        if (deep) {{ return deep; }}
      }}
      return null;
    }}}};
}}
const document = {{createElement: node}};
const CATALOG = {json.dumps(_CATALOG)};
const cell = node("td");
cell.className = "sn-voice-cell";
const tr = {{dataset: {{voice: {json.dumps(saved)}, model: {json.dumps(model)}}},
  querySelector(s) {{ return s === ".sn-voice-cell" ? cell : null; }}}};
{shipped}
const out = [];
function sel() {{ return cell.children[0]; }}
function snap() {{
  out.push({{
    values: sel().options.map((o) => o.value),
    labels: sel().options.map((o) => o.textContent),
    titles: sel().options.map((o) => o.title),
    selected: sel().options.filter((o) => o.selected).map((o) => o.value),
    selectTitle: sel().title,
    voice: tr.dataset.voice,
  }});
}}
function pick(value) {{ sel().value = value; sel().handlers.change(); }}
{steps}
console.log(JSON.stringify(out));
"""
    out = subprocess.run(
        ["node", "-e", script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestTheRandomVoiceChoices:
    def test_they_sit_between_auto_detect_and_the_voices(self):
        (got,) = _run('rebuildVoice(tr, "edge_tts"); snap();', "")

        assert got["values"] == [
            "",
            "random:en",
            "random:vi",
            "vi-VN-HoaiMyNeural",
            "vi-VN-NamMinhNeural",
        ]
        assert got["labels"][1:3] == [
            "Random voice (English)",
            "Random voice (Vietnamese)",
        ]

    def test_a_saved_choice_is_selected_and_explained(self):
        (got,) = _run('rebuildVoice(tr, "edge_tts"); snap();', "random:vi")

        assert got["selected"] == ["random:vi"]
        assert "HoaiMy · Female, NamMinh · Male" in got["selectTitle"]
        assert "regenerating keeps the same voice" in got["selectTitle"]

    def test_each_random_option_carries_its_own_hover_text(self):
        (got,) = _run('rebuildVoice(tr, "edge_tts"); snap();', "")

        assert "Aria · Female, Guy · Male" in got["titles"][1]
        assert "HoaiMy · Female, NamMinh · Male" in got["titles"][2]
        assert got["titles"][0] == got["titles"][3] == ""
        assert got["selectTitle"] == ""

    def test_choosing_one_updates_the_hover_text(self):
        got = _run(
            'rebuildVoice(tr, "edge_tts"); pick("random:vi"); snap();'
            'pick("vi-VN-HoaiMyNeural"); snap();',
            "",
        )

        assert got[0]["voice"] == "random:vi"
        assert "NamMinh · Male" in got[0]["selectTitle"]
        assert (got[1]["voice"], got[1]["selectTitle"]) == ("vi-VN-HoaiMyNeural", "")

    def test_inherit_offers_none(self):
        (got,) = _run('rebuildVoice(tr, ""); snap();', "")

        assert not [value for value in got["values"] if value.startswith("random:")]


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestSwitchingProvider:
    def test_a_choice_the_new_provider_offers_is_kept(self):
        (got,) = _run('rebuildVoice(tr, "viettts", true); snap();', "random:vi")

        assert got["voice"] == "random:vi"
        assert got["selected"] == ["random:vi"]
        assert "nu · Female, nam · Male" in got["selectTitle"]

    def test_a_choice_the_new_provider_lacks_is_cleared(self):
        (got,) = _run('rebuildVoice(tr, "viettts", true); snap();', "random:en")

        assert got["voice"] == ""
        assert got["selected"] == [""]

    def test_inherit_clears_it(self):
        (got,) = _run('rebuildVoice(tr, "", true); snap();', "random:vi")

        assert got["voice"] == ""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestAnUnofferedSavedChoice:
    def test_it_is_kept_as_saved_on_first_paint(self):
        # A value from a newer release, or a language this build's seed no longer pairs up,
        # must survive the next save exactly as a pinned voice does.
        (got,) = _run('rebuildVoice(tr, "edge_tts"); snap();', "random:xx")

        assert got["selected"] == ["random:xx"]
        assert got["labels"][-1] == "random:xx (saved)"
        assert got["voice"] == "random:xx"


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestAnEndpointsOwnVoices:
    """The value names the voices it picks from, so the saved one and today's may differ."""

    _DRAWN = 'rebuildVoice(tr, "custom:home"); snap();'

    def test_the_model_offers_its_random_voice(self):
        (got,) = _run(self._DRAWN, "", "talker")

        assert got["values"] == ["", "random:vi:an|nam", "an", "nam"]
        assert got["labels"][1] == "Random voice (Vietnamese)"

    def test_another_model_does_not(self):
        (got,) = _run(self._DRAWN, "", "other")

        assert got["values"] == [""]

    def test_saved_with_the_same_voices_it_is_that_choice(self):
        (got,) = _run(self._DRAWN, "random:vi:an|nam", "talker")

        assert got["selected"] == ["random:vi:an|nam"]
        assert len(got["values"]) == 4

    def test_saved_with_other_voices_it_stays_beside_the_one_of_today(self):
        (got,) = _run(self._DRAWN, "random:vi:an|ly|nam", "talker")

        assert got["values"][1:3] == ["random:vi:an|nam", "random:vi:an|ly|nam"]
        assert got["selected"] == ["random:vi:an|ly|nam"]
        assert got["labels"][2] == "Random voice (Vietnamese), the 3 voices saved"
        assert "an, ly, nam" in got["selectTitle"]

    def test_with_no_list_fetched_here_it_is_still_shown(self):
        (got,) = _run('rebuildVoice(tr, "custom:away"); snap();', "random:vi:an|nam")

        assert got["selected"] == ["random:vi:an|nam"]
        assert got["voice"] == "random:vi:an|nam"

    def test_another_model_or_provider_drops_it(self):
        (got,) = _run('rebuildVoice(tr, "edge_tts", true); snap();', "random:vi:an|nam")

        assert got["voice"] == ""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestAutoDetectIsAVoice:
    def test_a_row_naming_a_provider_keeps_it_as_its_blank_voice(self):
        (got,) = _run('rebuildVoice(tr, "edge_tts"); snap();', "")

        assert (got["values"][0], got["labels"][0]) == (
            "",
            "Auto-detect (per language)",
        )
        assert "auto_voices" not in got["values"]

    def test_a_row_on_inherit_offers_inherit_and_auto_detect(self):
        (got,) = _run('rebuildVoice(tr, ""); snap();', "")

        assert got["values"] == ["", "auto_voices"]
        assert got["labels"] == ["(inherit)", "Auto-detect (per language)"]
        assert got["selected"] == [""]

    def test_auto_detect_on_inherit_is_stored_as_its_own_value(self):
        got = _run('rebuildVoice(tr, ""); snap(); pick("auto_voices"); snap();', "")

        assert got[1]["voice"] == "auto_voices"
        again = _run('rebuildVoice(tr, ""); snap();', "auto_voices")[0]
        assert again["selected"] == ["auto_voices"]

    def test_switching_to_a_provider_keeps_auto_detect_as_the_blank_voice(self):
        (got,) = _run('rebuildVoice(tr, "edge_tts", true); snap();', "auto_voices")

        assert (got["voice"], got["selected"]) == ("", [""])
