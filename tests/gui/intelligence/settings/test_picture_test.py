"""Trying a card's Text-in-pictures model on a picture: the controller over a fake reader, and
the row's test area drawn in the page (ADR-148)."""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system import anki_compat
from omnia.gui.intelligence.settings.controllers import PictureTestController
from omnia.gui.intelligence.settings.controllers.picture_test import MAX_FILE_BYTES
from tests.core.system.native_runtimes.omnia_infer.report import samples
from tests.gui.intelligence.settings.test_model_downloads import (  # noqa: F401
    _caps,
    _card,
    _draw,
    _pushed,
    script,
)

_ROW = {
    "provider": "custom:gpu",
    "base_url": "https://typed.example/v1",
    "api_key": "typed",
    "model": "pp-ocrv6-small",
    "mode": "cpu",
}


class _Reader:
    def __init__(self) -> None:
        self.config: dict = {}
        self.read_calls: list[tuple[bytes, str]] = []
        self.fails: Exception | None = None

    def __call__(self, config) -> _Reader:
        self.config = dict(config)
        return self

    def read(self, data: bytes, *, language: str):
        self.read_calls.append((data, language))
        if self.fails:
            raise self.fails
        return types.SimpleNamespace(text="Hello\nthere")


@pytest.fixture
def test_area(monkeypatch, config_repo, tmp_path):
    def run_now(fn, on_success, on_failure, label, uses_collection):
        assert uses_collection is False
        try:
            result = fn()
        except Exception as exc:
            on_failure(exc)
        else:
            on_success(result)

    picture = tmp_path / "page.png"
    picture.write_bytes(b"\x89PNG")
    picked = types.SimpleNamespace(path=str(picture))
    monkeypatch.setattr(anki_compat, "pick_file", lambda **kwargs: picked.path)
    monkeypatch.setattr(anki_compat, "run_in_background", run_now)
    evals: list[str] = []
    ctx = types.SimpleNamespace(
        repo=config_repo,
        eval_js=evals.append,
        parent_widget=lambda: None,
        friendly=lambda exc, prefix: f"{prefix}: {exc}",
    )
    reader = _Reader()
    controller = PictureTestController(ctx, reader=reader)  # type: ignore[arg-type]
    return types.SimpleNamespace(
        controller=controller, reader=reader, evals=evals, picked=picked, dir=tmp_path
    )


class TestReadingAPickedFile:
    def test_it_reads_with_what_the_card_holds_now(self, test_area):
        answer = test_area.controller.on_picture_text({**_ROW, "language": "vi"})

        assert answer == {"ok": True}
        assert test_area.reader.config == {
            "base_url": "https://typed.example/v1",
            "api_key": "typed",
            "runtime": "",
            "model": "pp-ocrv6-small",
            "mode": "cpu",
        }
        assert test_area.reader.read_calls == [(b"\x89PNG", "vi")]
        assert _pushed(test_area.evals, "__snPictureText") == {
            "provider": "custom:gpu",
            "name": "page.png",
            "text": "Hello\nthere",
        }

    def test_an_unknown_language_is_read_as_english(self, test_area):
        test_area.controller.on_picture_text({**_ROW, "language": "xx"})

        assert test_area.reader.read_calls[0][1] == "en"

    def test_a_failure_is_said_on_the_card(self, test_area):
        test_area.reader.fails = ProviderError("too old")

        test_area.controller.on_picture_text(_ROW)

        assert _pushed(test_area.evals, "__snPictureText")["error"] == (
            "Could not read the picture: too old"
        )

    def test_nothing_picked_sends_nothing(self, test_area):
        test_area.picked.path = ""

        assert test_area.controller.on_picture_text(_ROW) == {"ok": False}
        assert test_area.reader.read_calls == [] and test_area.evals == []

    def test_a_file_that_cannot_be_read_or_is_too_large_is_said(self, test_area):
        test_area.picked.path = str(test_area.dir / "gone.png")
        gone = test_area.controller.on_picture_text(_ROW)
        large = test_area.dir / "large.pdf"
        with large.open("wb") as handle:
            handle.truncate(MAX_FILE_BYTES + 1)
        test_area.picked.path = str(large)
        refused = test_area.controller.on_picture_text(_ROW)

        assert "Could not read the file" in gone["error"]
        assert "100 MB" in refused["error"]
        assert test_area.reader.read_calls == []


def _ocr_caps(weights: str) -> str:
    model = samples.model(
        "pp-ocrv6-small",
        "ocr",
        "PP-OCRv6",
        31,
        {"cpu": samples.mode(env="prepared", weights=weights, weights_mib=31)},
    )
    return _caps(models=[model])


def _ocr_card() -> dict:
    card = _card()
    card["fields"].append(
        {
            "key": "ocr_model",
            "label": "Text-in-pictures model",
            "type": "model",
            "value": "pp-ocrv6-small",
            "mode": "cpu",
        }
    )
    return card


_AREA = "const area = () => card().querySelector('.sn-key-picture');"


class TestTheRow:
    def test_a_model_not_installed_offers_download_and_no_test(
        self, run_in_page, script  # noqa: F811
    ):
        (state,) = _draw(
            run_in_page,
            script,
            _ocr_card(),
            _AREA,
            _ocr_caps("absent"),
            "open('ocr'); out.push({lines: lines(), hidden: area().hidden});",
        )

        assert state["hidden"] is True
        assert state["lines"] == ["PP-OCRv6⬇ Download · 31 MBⓘ⬇ Download"]

    def test_an_installed_model_is_tried_and_its_text_shown(
        self, run_in_page, script  # noqa: F811
    ):
        asked, waiting, read, empty = _draw(
            run_in_page,
            script,
            _ocr_card(),
            _AREA,
            _ocr_caps("present"),
            "const button = area().querySelector('.sn-key-picture-try');",
            "const result = area().querySelector('.sn-key-picture-result');",
            "reply = {ok: true}; fire(button, 'click');",
            "out.push(asked('picture_text')[0]);",
            "out.push({off: button.disabled, said: result.textContent});",
            "window.__snPictureText(PROVIDER, {name: 'p.png', text: 'Hello '});",
            "out.push({off: button.disabled, said: result.textContent});",
            "window.__snPictureText(PROVIDER, {name: 'p.png', text: ''});",
            "out.push(result.textContent);",
        )

        assert (asked["model"], asked["mode"], asked["base_url"]) == (
            "pp-ocrv6-small",
            "cpu",
            "http://h/v1",
        )
        assert waiting == {"off": True, "said": "Reading…"}
        assert read == {"off": False, "said": "p.png:\nHello"}
        assert empty == "p.png: no text was found."

    def test_a_server_with_no_such_model_has_no_test(
        self, run_in_page, script  # noqa: F811
    ):
        (areas,) = _draw(
            run_in_page,
            script,
            _ocr_card(),
            _AREA,
            _caps(),
            "out.push(!area() || area().hidden);",
        )

        assert areas is True


class TestThePush:
    def test_the_text_travels_as_json(self, test_area):
        test_area.controller.on_picture_text(_ROW)

        assert json.dumps("Hello\nthere") in test_area.evals[-1]
