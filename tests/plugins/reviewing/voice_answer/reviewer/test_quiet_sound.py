"""``QuietSound``: its scripts, run in Node with the page's Web Audio and timers faked."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from omnia.plugins.reviewing.voice_answer.reviewer.headset import QuietSound
from omnia.plugins.reviewing.voice_answer.reviewer.headset.quiet_sound import AWAY_MS

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs node")

_PAGE = """
const window = globalThis, log = [], timers = new Map();
let next = 1;
globalThis.setTimeout = (then, ms) => { timers.set(next, {then, ms}); return next++; };
globalThis.clearTimeout = (id) => { timers.delete(id); };
const part = () => ({gain: {value: 1}, connect() {}, start() { log.push("plays"); }});
window.AudioContext = class {
  constructor() { this.state = "running"; log.push("opened"); }
  createConstantSource() { return part(); }
  createGain() { return part(); }
  async suspend() { this.state = "suspended"; log.push("rests"); }
  async resume() { this.state = "running"; log.push("wakes"); }
  async close() { log.push("closed"); }
};
const passes = () => { const due = [...timers.values()]; timers.clear(); due.forEach((t) => t.then()); };
"""


def _run(*steps: str) -> dict:
    done = "console.log(JSON.stringify({log, waits: [...timers.values()].map((t) => t.ms)}));"
    out = subprocess.run(
        ["node", "-e", "\n".join([_PAGE, *steps, done])],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    return dict(json.loads(out.stdout))


def test_it_plays_once_a_page_and_each_side_puts_its_rest_off():
    page = _run(QuietSound.start(), QuietSound.start(), QuietSound.start())

    assert page == {"log": ["opened", "plays"], "waits": [AWAY_MS]}


def test_it_rests_with_no_new_side_and_the_next_side_wakes_it():
    page = _run(QuietSound.start(), "passes();", QuietSound.start())

    assert page == {"log": ["opened", "plays", "rests", "wakes"], "waits": [AWAY_MS]}


def test_the_end_of_the_review_closes_it_for_good():
    page = _run(QuietSound.start(), QuietSound.stop(), QuietSound.stop())

    assert page == {"log": ["opened", "plays", "closed"], "waits": []}


def test_a_page_with_no_web_audio_is_left_alone():
    page = _run("delete window.AudioContext;", QuietSound.start(), QuietSound.stop())

    assert page == {"log": [], "waits": []}
