"""The camera's promise, on real Qt: the same page rendered twice gives the same file.

This needs Anki's own interpreter (Qt WebEngine), so it runs only where that is installed and
is skipped on CI, which has none. It renders a small page offscreen, twice, in two fresh
webviews, grabs and encodes each with :meth:`Camera.encode`, and compares the bytes: the whole
reason a re-run of the harness changes a picture only when the interface did.
"""

from __future__ import annotations

import os
import subprocess

import pytest

from scripts.dev.guide_shots.isolated_anki import IsolatedAnki
from tests.conftest import REPO_ROOT

_PYTHON = IsolatedAnki.default_python()

_SCRIPT = """
import hashlib, os, sys
sys.path.insert(0, {repo!r})
from aqt.qt import QApplication, QEventLoop, QTimer, QWebEngineView
app = QApplication.instance() or QApplication(sys.argv)
from scripts.dev.guide_shots.driver.camera import Camera

PAGE = (
    "<html><body style='margin:0;padding:12px;font:15px sans-serif;background:#fff'>"
    "<h1 style='margin:0 0 8px'>Omnia</h1><p>Same pixels, same bytes.</p>"
    "<button>Show Answer</button></body></html>"
)

def pump(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()

def render():
    view = QWebEngineView()
    view.resize(320, 160)
    view.show()
    loaded = QEventLoop()
    view.loadFinished.connect(lambda ok: loaded.quit())
    view.setHtml(PAGE)
    QTimer.singleShot(15000, loaded.quit)
    loaded.exec()
    pump(800)
    data = Camera.encode(view.grab().toImage())
    view.close()
    return data

first, second = render(), render()
print(hashlib.sha256(first).hexdigest(), hashlib.sha256(second).hexdigest(),
      len(first), first[:8].hex())
"""


@pytest.mark.skipif(
    not _PYTHON.is_file() or bool(os.environ.get("CI")),
    reason="needs Anki's own interpreter (not on CI)",
)
class TestTheSameRenderGivesTheSameFile:
    def test_two_renders_of_one_page_encode_to_identical_bytes(self):
        env = {
            **os.environ,
            "QT_QPA_PLATFORM": "offscreen",
            "QTWEBENGINE_CHROMIUM_FLAGS": "--disable-gpu --lang=en-US",
        }
        done = subprocess.run(
            [str(_PYTHON), "-c", _SCRIPT.format(repo=str(REPO_ROOT))],
            capture_output=True,
            text=True,
            timeout=180,
            env=env,
            check=False,
        )
        assert done.returncode == 0, done.stderr[-2000:]
        first, second, size, head = done.stdout.split()[-4:]

        assert first == second
        assert head == "89504e470d0a1a0a"  # a PNG
        assert 0 < int(size) < 20_000
