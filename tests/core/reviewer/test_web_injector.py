"""Tests for the reviewer web injector (pure parsing/routing + asset collection)."""

from __future__ import annotations

from omnia.core.reviewer.web_injector import (
    MessageRouter,
    WebAsset,
    WebInjector,
    build_message,
    parse_message,
)


class TestMessageParsing:
    def test_parse_roundtrip(self):
        msg = build_message("answer_grading", "rated", {"cid": 7, "ease": 3})
        parsed = parse_message(msg)
        assert parsed is not None
        assert parsed.plugin == "answer_grading"
        assert parsed.op == "rated"
        assert parsed.data == {"cid": 7, "ease": 3}

    def test_parse_rejects_foreign_or_invalid(self):
        assert parse_message("notomnia:{}") is None
        assert parse_message("omnia:not json") is None
        assert parse_message("omnia:[1,2]") is None
        assert parse_message('omnia:{"op": "x"}') is None  # missing plugin

    def test_parse_compact_form_for_template_authors(self):
        parsed = parse_message("omnia:word_mastery:score:3:4:5200")
        assert parsed is not None
        assert (parsed.plugin, parsed.op) == ("word_mastery", "score")
        assert parsed.data == {"args": ["3", "4", "5200"]}

    def test_parse_tolerates_whitespace_before_json(self):
        parsed = parse_message('omnia: {"plugin": "p", "op": "o"}')
        assert parsed is not None and (parsed.plugin, parsed.op) == ("p", "o")

    def test_parse_compact_form_without_args(self):
        parsed = parse_message("omnia:auto_flip:media_idle")
        assert parsed is not None
        assert parsed.data == {"args": []}

    def test_parse_compact_form_rejects_names_that_are_not_ids(self):
        assert parse_message("omnia:Memory Stages:score") is None
        assert parse_message("omnia:word_mastery") is None  # no op
        assert parse_message("omnia::score:1") is None


class TestMessageRouter:
    def test_router_dispatch_routes_to_handler(self):
        router = MessageRouter()
        seen = {}
        router.register("p", "op", lambda data, ctx: seen.update(data) or "ok")
        handled, result = router.dispatch(
            build_message("p", "op", {"a": 1}), context=None
        )
        assert handled is True
        assert result == "ok"
        assert seen == {"a": 1}

    def test_router_passes_through_unknown(self):
        router = MessageRouter()
        handled, result = router.dispatch(
            build_message("p", "missing", {}), context=None
        )
        assert handled is False
        assert result is None
        assert router.dispatch("not-ours", None) == (False, None)

    def test_router_unregister_plugin(self):
        router = MessageRouter()
        router.register("p", "a", lambda d, c: 1)
        router.register("p", "b", lambda d, c: 2)
        router.register("q", "a", lambda d, c: 3)
        router.unregister_plugin("p")
        assert router.dispatch(build_message("p", "a", {}), None) == (False, None)
        assert router.dispatch(build_message("q", "a", {}), None)[0] is True


class TestWebInjector:
    def test_collect_js_includes_side_specific_js_and_css(self):
        inj = WebInjector()
        inj.add_asset("p", WebAsset(css=".x{}", question_js="Q();", answer_js="A();"))
        q = inj.collect_js("question")
        a = inj.collect_js("answer")
        assert "Q();" in q and "A();" not in q
        assert "A();" in a and "Q();" not in a
        assert "omnia-style-p" in q  # css injected per-plugin

    def test_remove_clears_asset_and_handlers(self):
        inj = WebInjector()
        inj.add_asset("p", WebAsset(question_js="Q();"))
        inj.add_handler("p", "op", lambda d, c: 1)
        inj.remove("p")
        assert inj.collect_js("question") == ""
        handled, _ = inj._router.dispatch(build_message("p", "op", {}), None)
        assert handled is False


class TestDynamicProviderIsolation:
    """One plugin's failing per-card JS must never take the others' off the card."""

    def test_a_failing_provider_is_skipped_and_the_rest_still_inject(self):
        def broken(_card):
            raise RuntimeError("boom")

        inj = WebInjector()
        inj.add_dynamic("first", on_question=lambda card: "first();")
        inj.add_dynamic("broken", on_question=broken)
        inj.add_dynamic("last", on_question=lambda card: "last();")

        assert inj._dynamic_js("question", object()) == "first();\nlast();"
