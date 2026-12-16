"""The facts sheet: every registered feature, and the live setup only when it is shared."""

from __future__ import annotations

from omnia.core.components.sections import SectionSetting
from omnia.core.intelligence.assistant.knowledge import FactSheet, LiveFacts
from omnia.core.intelligence.providers.presets import AINeed
from omnia.core.reviewer.ease_pipeline import GraderSlot, GradeSource


class _AutoFlip:
    name = "Auto Flip"
    group = "Reviewing"
    description = "Auto-advance question -> answer -> grade."
    guide = "auto-flip"
    ai_needs = ()


class _Smart:
    name = "Smart Notes"
    group = "AI"
    description = "Generate fields."
    guide = "smart-notes"
    ai_needs = (AINeed("text"), AINeed("image"))


class _Status(SectionSetting):
    name = "Grading Status"
    group = "Grading"
    description = "Say which features change the grade."
    guide = "grading-status"
    ai_needs = ()


_REGISTRY = {"auto_flip": _AutoFlip, "smart_notes": _Smart, "grading_status": _Status}


class TestStatic:
    def test_every_plugin_is_listed_with_its_facts(self):
        text = FactSheet(_REGISTRY).text(live=None)

        assert "- auto_flip | Auto Flip | Reviewing | Auto-advance" in text
        assert "uses AI: image, text" in text
        assert "a setting of its category" in text
        assert "This learner's setup" not in text

    def test_only_keeps_the_features_asked_for(self):
        text = FactSheet(_REGISTRY).text(live=None, only={"auto_flip"})

        assert "auto_flip" in text and "smart_notes" not in text

    def test_names_and_guides_come_from_the_registry(self):
        sheet = FactSheet(_REGISTRY)

        assert sheet.names()["smart_notes"] == "Smart Notes"
        assert sheet.guide_of("auto_flip") == "auto-flip"
        assert sheet.guide_of("missing") == ""

    def test_the_shipped_registry_is_listed_whole(self):
        import omnia.plugins  # noqa: F401  (runs every @register)
        from omnia.core.registry import get_registered

        text = FactSheet(get_registered()).text(live=None)

        assert all(f"- {plugin_id} |" in text for plugin_id in get_registered())


class TestLive:
    def test_the_switches_and_the_grader_order_are_said(self):
        graders = (
            GraderSlot(
                "answer_grading",
                10,
                10,
                True,
                measures=frozenset({GradeSource.TYPED, GradeSource.CHOICE}),
            ),
            GraderSlot("overdue_guard", 20, 20, True, rule=True),
            GraderSlot("auto_flip", 90, 90, False),
        )
        live = LiveFacts(
            enabled={"auto_flip": True, "smart_notes": False}, graders=graders
        )

        text = FactSheet(_REGISTRY).text(live=live)

        assert "Switched on: auto_flip." in text
        assert "Switched off: smart_notes." in text
        assert "the last one wins" in text
        order = text.split("rules fold over the grade at their place): ")[1]
        assert order.index("answer_grading") < order.index("overdue_guard")
        assert order.index("overdue_guard") < order.index("auto_flip")
        assert "answer_grading (measures choice, typed)" in order
        assert "overdue_guard (a rule over the grade)" in order
        assert "auto_flip (only describes)" in order

    def test_no_grader_is_said_too(self):
        text = FactSheet(_REGISTRY).text(live=LiveFacts())

        assert "No grader is running now." in text
