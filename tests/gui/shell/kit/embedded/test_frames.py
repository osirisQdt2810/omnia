"""The pages drawn in settings panes' frames: built once, messages relayed, pushes run inside."""

from __future__ import annotations

import json

import pytest

from omnia.gui.shell.kit.embedded import (
    Declined,
    EmbeddedFrames,
    EmbeddedPage,
    with_bridge,
)


class _Page(EmbeddedPage):
    def __init__(self, host) -> None:
        self.host = host
        self.closed = False

    def html(self) -> str:
        return "<!doctype html><html><HEAD><meta charset='utf-8'></HEAD><body>x</body></html>"

    def ops(self):
        return {
            "echo": lambda data: {"got": data},
            "boom": lambda data: 1 / 0,
        }

    def close(self) -> None:
        self.closed = True


class _Stubborn(_Page):
    def close(self) -> None:
        raise RuntimeError("cannot let go")


def _frames(pushed: list | None = None, **factories) -> EmbeddedFrames:
    return EmbeddedFrames(
        factories or {"settings:AI": _Page},
        eval_js=(pushed if pushed is not None else []).append,
        parent_widget=lambda: "the window",
    )


def _message(op: str, data: dict | None = None) -> str:
    return "omnia:" + json.dumps(
        {"plugin": "ai_settings", "op": op, "data": data or {}}
    )


class TestTheBridge:
    def test_it_is_the_first_thing_the_head_runs(self):
        page = with_bridge(_Page(None).html(), "settings:AI")

        head = page.index("<HEAD>") + len("<HEAD>")
        assert page[head:].startswith("<script>")
        assert page.index("parent.omniaEmbed.send") < page.index("<meta")
        assert 'var id = "settings:AI";' in page
        assert 'classList.add("omnia-embedded")' in page

    def test_a_document_without_a_head_gets_it_first(self):
        assert with_bridge("<p>x</p>", "p").startswith("<script>")

    def test_a_pane_id_cannot_end_its_script(self):
        assert "</script><b>" not in with_bridge("<head></head>", "</script><b>")

    def test_an_answer_is_copied_into_the_frames_own_objects(self):
        # An array made in another document fails this one's `instanceof Array`.
        assert "JSON.parse(JSON.stringify(res))" in with_bridge("<head></head>", "p")

    def test_a_page_that_saves_as_it_changes_can_tell_the_window(self):
        page = with_bridge("<head></head>", "word_mastery")

        assert "window.omniaHost" in page
        assert "parent.omniaEmbed.saved(id, summary, note)" in page
        assert "parent.omniaEmbed.refused(id, reason)" in page


class TestOpening:
    def test_a_page_is_built_the_first_time_and_kept(self):
        frames = _frames()

        first = frames.open("settings:AI")
        again = frames.open("settings:AI")

        assert first is not None and "<body>x</body>" in first
        assert again is None

    def test_a_pane_with_no_page_opens_nothing(self):
        frames = _frames()

        assert not frames.has("settings:Grading")
        assert frames.open("settings:Grading") is None

    def test_the_page_is_given_the_window_to_parent_dialogs_on(self):
        frames = _frames()
        frames.open("settings:AI")

        assert frames._pages["settings:AI"].host.parent_widget() == "the window"


class TestAnswering:
    def test_a_message_is_answered_by_the_pages_own_op(self):
        frames = _frames()
        frames.open("settings:AI")

        assert frames.answer("settings:AI", _message("echo", {"a": 1})) == {
            "got": {"a": 1}
        }

    @pytest.mark.parametrize(
        "message", ["not ours", _message("nope"), "omnia:{broken", _message("boom")]
    )
    def test_anything_else_is_answered_with_nothing(self, message):
        frames = _frames()
        frames.open("settings:AI")

        assert frames.answer("settings:AI", message) is None

    def test_a_page_that_is_not_open_answers_nothing(self):
        assert _frames().answer("settings:AI", _message("echo")) is None


class TestPushing:
    def test_a_push_runs_inside_the_pages_frame(self):
        pushed: list = []
        frames = _frames(pushed)
        frames.open("settings:AI")

        frames._pages["settings:AI"].host.eval_js('window.__snX("</script>");')

        assert pushed == [
            'window.omniaEmbed && window.omniaEmbed.run("settings:AI", '
            '"window.__snX(\\"</script>\\");");'
        ]

    def test_a_push_for_a_page_that_is_gone_is_dropped(self):
        pushed: list = []
        frames = _frames(pushed)
        frames.open("settings:AI")
        host = frames._pages["settings:AI"].host
        frames.close_all()

        host.eval_js("late();")

        assert pushed == []


class TestClosing:
    def test_every_page_lets_go_and_the_next_opening_builds_anew(self):
        frames = _frames()
        frames.open("settings:AI")
        page = frames._pages["settings:AI"]

        frames.close_all()

        assert page.closed
        assert frames.open("settings:AI") is not None

    def test_one_page_failing_to_let_go_does_not_keep_the_others(self):
        frames = _frames(**{"settings:A": _Stubborn, "settings:B": _Page})
        frames.open("settings:A")
        frames.open("settings:B")
        other = frames._pages["settings:B"]

        frames.close_all()

        assert other.closed
        assert frames._pages == {}


class _Changing(_Page):
    """A page that shows another of its documents, with that document's ops (Sync's picker)."""

    picker = False

    def ops(self):
        return {"pick": lambda data: "picked"} if self.picker else {"echo": lambda d: d}


class TestRedrawing:
    def test_a_page_redraws_itself_whole_with_its_bridge(self):
        pushed: list = []
        frames = _frames(pushed)
        frames.open("settings:AI")

        frames._pages["settings:AI"].host.set_html("<head></head><p>again</p>")

        (script,) = pushed
        assert script.startswith(
            'window.omniaEmbed && window.omniaEmbed.mount("settings:AI", '
        )
        assert "parent.omniaEmbed.send" in script and "<p>again</p>" in script

    def test_a_redraw_for_a_page_that_is_gone_is_dropped(self):
        pushed: list = []
        frames = _frames(pushed)
        frames.open("settings:AI")
        host = frames._pages["settings:AI"].host
        frames.close_all()

        host.set_html("<p>late</p>")

        assert pushed == []

    def test_its_ops_are_asked_for_each_message(self):
        frames = _frames(**{"omnia:sync": _Changing})
        frames.open("omnia:sync")

        assert frames.answer("omnia:sync", _message("pick")) is None
        frames._pages["omnia:sync"].picker = True
        assert frames.answer("omnia:sync", _message("pick")) == "picked"


class TestAFeaturesPage:
    """A feature's own page is built only while it runs, and let go when it stops."""

    def test_a_page_that_declines_is_not_kept_and_is_asked_for_again(self):
        built: list = []

        def factory(host):
            built.append(host)
            return Declined(follows_feature=True) if len(built) == 1 else _Page(host)

        frames = _frames(**{"cultivation": factory})

        assert frames.open("cultivation") is None
        assert frames.open("cultivation") is not None
        assert len(built) == 2

    def test_one_page_is_let_go_and_the_others_kept(self):
        frames = _frames(**{"cultivation": _Page, "settings:AI": _Page})
        frames.open("cultivation")
        frames.open("settings:AI")
        page = frames._pages["cultivation"]

        frames.close("cultivation")
        frames.close("cultivation")  # twice is fine

        assert page.closed
        assert list(frames._pages) == ["settings:AI"]


class _Following(_Page):
    follows_feature = True


class TestWhetherAPageFollowsItsFeature:
    """The page says whether it comes and goes with its feature; the window never names it."""

    def test_a_page_that_says_so_follows_and_still_does_once_let_go(self):
        frames = _frames(**{"cultivation": _Following})
        frames.open("cultivation")

        assert frames.follows_feature("cultivation") is True
        frames.close("cultivation")
        assert frames.follows_feature("cultivation") is True

    def test_a_page_that_sets_its_feature_up_does_not(self):
        frames = _frames(**{"smart_notes": _Page})
        frames.open("smart_notes")

        assert frames.follows_feature("smart_notes") is False

    def test_a_page_whose_factory_declined_while_its_feature_is_off_follows(self):
        frames = _frames(**{"cultivation": lambda host: Declined(follows_feature=True)})
        frames.open("cultivation")

        assert frames.follows_feature("cultivation") is True

    def test_a_factory_that_declined_for_another_reason_does_not_make_it_follow(self):
        frames = _frames(
            **{"cultivation": lambda host: Declined(follows_feature=False)}
        )

        assert frames.open("cultivation") is None
        assert frames.follows_feature("cultivation") is False

    def test_a_pane_never_opened_has_nothing_to_follow(self):
        frames = _frames(**{"cultivation": _Following})

        assert frames.follows_feature("cultivation") is False


class _Watching(_Page):
    """A page that is told when its pane is shown again."""

    def __init__(self, host) -> None:
        super().__init__(host)
        self.shown_again = 0

    def shown(self) -> None:
        self.shown_again += 1


class TestShownAgain:
    def test_a_page_is_told_when_its_pane_opens_again(self):
        frames = _frames(**{"smart_notes": _Watching})
        frames.open("smart_notes")
        page = frames._pages["smart_notes"]

        assert frames.open("smart_notes") is None
        assert page.shown_again == 1

    def test_the_host_carries_the_way_to_another_pane(self):
        opened: list = []
        frames = EmbeddedFrames(
            {"smart_notes": _Page},
            eval_js=lambda js: None,
            parent_widget=lambda: None,
            open_pane=lambda pane, script: opened.append((pane, script)),
        )
        frames.open("smart_notes")

        frames._pages["smart_notes"].host.open_pane("settings:AI", "x();")

        assert opened == [("settings:AI", "x();")]

    def test_the_host_follows_a_guide_link_over_its_own_pane(self):
        followed: list = []
        frames = EmbeddedFrames(
            {"word_mastery": _Page},
            eval_js=lambda js: None,
            parent_widget=lambda: None,
            show_guide_link=lambda *args: followed.append(args),
        )
        frames.open("word_mastery")

        frames._pages["word_mastery"].host.show_guide_link(
            "memory-stages/README.md", "../glossary/README.md#stage"
        )

        assert followed == [
            ("word_mastery", "memory-stages/README.md", "../glossary/README.md#stage")
        ]

    def test_without_a_window_to_follow_it_the_host_says_so(self):
        frames = _frames(**{"word_mastery": _Page})
        frames.open("word_mastery")

        assert frames._pages["word_mastery"].host.show_guide_link is None
