"""The Assistant's pane: its ops reach the session and the reader; its pushes reach the page."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.gui.shell.kit.embedded import FrameHost
from tests.core.intelligence.assistant.corpus import write_guides
from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.shell.assistant import AssistantPage  # noqa: E402


class _Session:
    def __init__(self) -> None:
        self.listener = None
        self.asked: list[str] = []
        self.stopped = 0
        self.conversation_ops: list[tuple[str, str]] = []
        self.warmed = 0
        self.shared: list[bool] = []
        self.cards: list[bool] = []
        self.browsed: list[str] = []
        self.bookmarks: list[bool] = []
        # What model_pick answers (a ModelPick), or the error it raises.
        self.pick = None
        self.live: list[bool] = []
        self.settings = SimpleNamespace(
            set_share_setup=self.shared.append,
            set_include_cards=self.cards.append,
            set_live_transcription=self.live.append,
            live_transcription=lambda: not self.live or self.live[-1],
        )
        self.service = SimpleNamespace(
            allows_link=lambda url: url.startswith("https://docs.ankiweb.net/")
        )

    def attach(self, listener):
        self.listener = listener

    def detach(self, listener):
        if self.listener is listener:
            self.listener = None

    def warm(self):
        self.warmed += 1

    def ask(self, text):
        self.asked.append(text)
        return {"request": 1}

    def stop(self):
        self.stopped += 1

    def new_conversation(self):
        self.conversation_ops.append(("new", ""))
        return {"conversation": "00000000aa"}

    def conversations(self):
        return {"conversations": [{"id": "00000000aa", "title": "q", "when": "x"}]}

    def open_conversation(self, conversation_id):
        self.conversation_ops.append(("open", conversation_id))
        return {"conversation": conversation_id, "thread": [], "footer": ""}

    def delete_conversation(self, conversation_id):
        self.conversation_ops.append(("delete", conversation_id))
        return {"conversations": [], "conversation": "00000000bb", "cleared": True}

    def bookmark(self, on):
        self.bookmarks.append(on)
        return {"conversation": "00000000aa", "bookmarked": on}

    def model_pick(self):
        if isinstance(self.pick, Exception):
            raise self.pick
        return self.pick

    def browse(self, deck):
        self.browsed.append(deck)
        return True

    def state(self):
        return {
            "thread": [],
            "pending": None,
            "share": True,
            "suggestions": [],
            "footer": "",
        }

    def speech(self):
        return "stt"

    def live_speech(self):
        return None


class _AutoFlip:
    guide = "auto-flip"


@pytest.fixture
def rig(tmp_path, monkeypatch, config_dir):
    import omnia.gui.shell.assistant.page as page_module
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.core.components.config.storage import ConfigLoader

    monkeypatch.setattr(page_module, "get_registered", lambda: {"auto_flip": _AutoFlip})
    opened: list = []
    from omnia.core.system import anki_compat

    monkeypatch.setattr(anki_compat, "open_external_url", opened.append)
    pushed: list[str] = []
    guides: list[str] = []
    panes: list = []
    host = FrameHost(
        eval_js=pushed.append,
        set_html=lambda _html: None,
        parent_widget=lambda: None,
        show_guide=guides.append,
        open_pane=lambda pane, script: panes.append((pane, script)),
    )
    session = _Session()
    repo = ConfigRepository(ConfigLoader(config_dir))
    page = AssistantPage(session, host, repo=repo, catalog=write_guides(tmp_path / "g"))
    return SimpleNamespace(
        repo=repo,
        page=page,
        session=session,
        ops=page.ops(),
        pushed=pushed,
        guides=guides,
        panes=panes,
        opened=opened,
    )


class TestOps:
    def test_ask_and_stop_reach_the_session(self, rig):
        assert rig.ops["ask"]({"text": "x" * 3000}) == {"request": 1}
        rig.ops["stop"]({})

        assert len(rig.session.asked[0]) == 2000
        assert rig.session.stopped == 1

    def test_the_conversation_ops_reach_the_session(self, rig):
        assert rig.ops["new-conversation"]({}) == {"conversation": "00000000aa"}
        assert rig.ops["conversations"]({})["conversations"][0]["title"] == "q"
        opened = rig.ops["open-conversation"]({"id": "00000000aa"})
        deleted = rig.ops["delete-conversation"]({"id": "x" * 500})

        assert opened["conversation"] == "00000000aa" and deleted["cleared"] is True
        assert rig.session.conversation_ops == [
            ("new", ""),
            ("open", "00000000aa"),
            ("delete", "x" * 64),
        ]

    def test_the_bookmark_reaches_the_session_as_a_strict_switch(self, rig):
        assert rig.ops["bookmark"]({"on": True}) == {
            "conversation": "00000000aa",
            "bookmarked": True,
        }
        rig.ops["bookmark"]({"on": "yes"})
        rig.ops["bookmark"]({})

        assert rig.session.bookmarks == [True, False, False]

    def test_a_source_opens_on_its_tab(self, rig):
        page = rig.ops["source"](
            {
                "ref": {
                    "kind": "guide",
                    "key": "auto-flip",
                    "path": "auto-flip/README.md",
                    "section": 1,
                },
                "language": "en",
            }
        )

        assert page["initialTab"] == 1 and page["pane"] is True

    def test_a_bad_source_payload_is_nothing(self, rig):
        assert rig.ops["source"]({"ref": "nonsense"}) == {}
        assert rig.ops["source-link"]({"current": None, "href": "x"}) == {}

    def test_open_in_its_pane_goes_to_the_feature_or_the_pane(self, rig):
        rig.ops["open-in-pane"]({"kind": "guide", "key": "auto-flip"})
        rig.ops["open-in-pane"]({"kind": "guide", "key": "sync"})
        rig.ops["open-in-pane"]({"kind": "guide", "key": "local-server"})

        assert rig.guides == ["auto_flip"]
        assert rig.panes == [("omnia:sync", "")]

    def test_open_ai_settings_goes_to_native_runtimes(self, rig):
        rig.ops["open-ai-settings"]({})

        assert rig.panes == [
            (
                "settings:AI",
                "window.aiSettings && window.aiSettings.showTab('runtimes');",
            )
        ]

    def test_the_share_switch_is_stored(self, rig):
        rig.ops["share-setup"]({"on": False})

        assert rig.session.shared == [False]

    def test_there_is_no_what_is_sent_op(self, rig):
        assert "sent-preview" not in rig.ops

    def test_the_read_my_cards_switch_is_stored(self, rig):
        rig.ops["include-cards"]({"on": False})

        assert rig.session.cards == [False]

    def test_the_live_transcription_switch_is_stored_and_answered(self, rig):
        answer = rig.ops["live-transcription"]({"on": False})

        assert rig.session.live == [False]
        assert answer["on"] is False and answer["live"] is False
        assert answer["label"] == "Live transcription" and "is off" in answer["status"]

    def test_esc_on_the_microphone_reaches_it_as_a_stop(self, rig, monkeypatch):
        stopped: list[bool] = []
        monkeypatch.setattr(rig.page._mic, "stop", lambda: stopped.append(True))
        rig.ops["mic-stop"]({})
        assert stopped == [True]

    def test_browse_asks_the_session_which_checks_the_deck(self, rig):
        rig.ops["browse-deck"]({"deck": "Spanish Verbs"})

        assert rig.session.browsed == ["Spanish Verbs"]

    def test_only_a_page_of_ankis_manual_opens(self, rig):
        rig.ops["manual-link"]({"href": "https://evil.example"})
        rig.ops["manual-link"]({"href": "https://docs.ankiweb.net/studying.html"})

        assert rig.opened == ["https://docs.ankiweb.net/studying.html"]

    def test_the_assistants_own_guide_opens_in_the_reader(self, rig, tmp_path):
        guide = tmp_path / "g" / "assistant"
        guide.mkdir()
        (guide / "README.md").write_text("# Assistant\n\n## What it does\n\nAnswers.\n")

        page = rig.ops["open-guide"]({})

        assert page["path"] == "assistant/README.md" and page["initialTab"] == 0


class TestItsModelSection:
    """The Assistant chooses its own model in its pane (ADR-048), as a feature does in its."""

    def test_it_offers_its_text_and_speech_need(self, rig):
        models = rig.ops["models"]({})

        assert models["owner"] == "assistant"
        assert [need["kind"] for need in models["needs"]] == ["text", "stt"]
        assert models["needs"][0]["value"] == {"provider": "", "model": ""}
        # The "Live transcription" switch comes with it (ADR-120): on, not live with no endpoint.
        assert models["live"]["on"] is True and models["live"]["live"] is False

    def test_a_choice_is_stored_under_its_consumer_id(self, rig):
        answer = rig.ops["save-ai-choice"](
            {"kind": "stt", "provider": "openai", "model": "whisper-1"}
        )

        assert "error" not in answer and "live" in answer
        assert rig.repo.raw_section("ai_presets") == {
            "assistant": {"stt": {"provider": "openai", "model": "whisper-1"}}
        }
        assert answer["models"]["needs"][1]["value"]["model"] == "whisper-1"

    def test_omnias_default_is_stored_as_the_blank_pair(self, rig):
        rig.ops["save-ai-choice"]({"kind": "text", "provider": "gemini", "model": "x"})

        rig.ops["save-ai-choice"]({"kind": "text", "provider": "", "model": ""})

        assert rig.repo.raw_section("ai_presets") == {
            "assistant": {"text": {"provider": "", "model": ""}}
        }


class TestTheModelChip:
    """The composer's Model chip names the model the next question goes to."""

    def test_it_names_the_model_and_says_the_provider_in_its_tooltip(self, rig):
        from omnia.core.intelligence.assistant import READY, ModelPick

        rig.session.pick = ModelPick("", False, READY, label="openai", model="gpt-5")

        chip = rig.ops["model-chip"]({})

        assert chip["name"] == "gpt-5"
        assert chip["title"].startswith("Model: openai · gpt-5.")

    def test_a_provider_with_no_model_named_shows_the_provider(self, rig):
        from omnia.core.intelligence.assistant import READY, ModelPick

        rig.session.pick = ModelPick("", False, READY, label="gemini")

        assert rig.ops["model-chip"]({})["name"] == "gemini"

    def test_with_none_set_up_it_offers_to_choose_one(self, rig):
        from omnia.core.intelligence.assistant import NEEDS_SETUP, ModelPick

        rig.session.pick = ModelPick("", False, NEEDS_SETUP)

        assert rig.ops["model-chip"]({})["name"] == "Choose a model"

    def test_a_chooser_that_fails_still_gives_a_chip(self, rig):
        rig.session.pick = RuntimeError("no settings")

        assert rig.ops["model-chip"]({})["name"] == "Choose a model"

    def test_its_words_follow_the_language(self, rig):
        from omnia.core.intelligence.assistant import NEEDS_SETUP, ModelPick
        from omnia.core.language import i18n

        rig.session.pick = ModelPick("", False, NEEDS_SETUP)
        i18n.set_language("vi")

        assert rig.ops["model-chip"]({})["name"] == "Chọn model"


class TestTheGlue:
    def test_a_session_event_is_pushed_into_the_page(self, rig):
        rig.session.listener("final", {"request": 1})

        assert rig.pushed == [
            'window.omniaAssistant && window.omniaAssistant.final({"request": 1});'
        ]

    def test_opening_warms_the_index_and_closing_lets_go(self, rig):
        assert rig.session.warmed == 1

        rig.page.close()

        assert rig.session.listener is None

    def test_the_page_is_drawn_from_the_sessions_state(self, rig):
        html = rig.page.html()

        assert 'id="as-thread"' in html and 'role="log"' in html
        assert "window.__ASSISTANT = " in html and "function omniaSend(" in html
        assert "OmniaGuideTabs" in html
