"""The rules list's ops: what it draws, and what a save or a delete writes (and refuses)."""

from __future__ import annotations

import pytest

from omnia.gui.intelligence.phrase_check.rules_editor import RulesEditor


class _Reader:
    def note_types(self):
        return ["Basic", "Cloze"]

    def fields(self, name):
        return {"Basic": ["Sentence", "Fixed", "Back"], "Cloze": ["Text", "Extra"]}.get(
            name, []
        )


@pytest.fixture
def editor(config_repo):
    remembered: list = []
    return (
        RulesEditor(config_repo, _Reader(), before_write=remembered.append),
        config_repo,
        remembered,
    )


def _save(editor, **values):
    data = {"note_type": "Basic", "source_field": "Sentence", "dest_field": "Fixed"}
    return editor.save({**data, **values})


class TestCrud:
    def test_a_new_rule_is_stored_and_drawn(self, editor):
        rules, repo, remembered = editor

        result = _save(rules, write="marked")

        assert result["saved"] is True
        stored = repo.raw_section("phrase_check")["rules"]
        assert stored == [
            {
                "note_type": "Basic",
                "source_field": "Sentence",
                "dest_field": "Fixed",
                "write": "marked",
                "when_filled": "skip",
            }
        ]
        assert result["payload"]["rules"][0]["index"] == 0
        assert remembered == [{"rules": stored}]

    def test_editing_writes_over_the_rule_at_its_index(self, editor):
        rules, repo, _ = editor
        _save(rules)

        _save(rules, index=0, dest_field="Back", when_filled="overwrite")

        stored = repo.raw_section("phrase_check")["rules"]
        assert len(stored) == 1
        assert (
            stored[0]["dest_field"] == "Back"
            and stored[0]["when_filled"] == "overwrite"
        )

    def test_delete_removes_it(self, editor):
        rules, repo, _ = editor
        _save(rules)

        assert rules.delete({"index": 0})["saved"] is True
        assert repo.raw_section("phrase_check")["rules"] == []

    def test_the_form_s_settings_are_left_alone(self, editor):
        rules, repo, _ = editor
        repo.update_section("phrase_check", {"fixes_shown": 3})

        _save(rules)

        assert repo.raw_section("phrase_check")["fixes_shown"] == 3


class TestValidation:
    def test_source_equal_to_dest_is_refused(self, editor):
        rules, repo, _ = editor

        result = _save(rules, dest_field="Sentence")

        assert "different" in result["error"]
        assert not repo.raw_section("phrase_check").get("rules")

    def test_a_field_the_note_type_lacks_is_refused(self, editor):
        rules, _, _ = editor

        assert "no field Nope" in _save(rules, dest_field="Nope")["error"]

    def test_a_note_type_not_in_the_collection_is_refused(self, editor):
        rules, _, _ = editor

        assert "no note type" in _save(rules, note_type="Gone")["error"]

    def test_a_second_rule_writing_the_same_field_is_refused(self, editor):
        rules, _, _ = editor
        _save(rules)

        assert "already writes" in _save(rules, source_field="Back")["error"]


class TestWhatIsDrawn:
    def test_a_rule_whose_field_is_gone_says_so(self, editor):
        rules, repo, _ = editor
        repo.update_section(
            "phrase_check",
            {
                "rules": [
                    {"note_type": "Basic", "source_field": "Old", "dest_field": "Fixed"}
                ]
            },
        )

        row = rules.payload()["rules"][0]

        assert "no field Old" in row["problem"]

    def test_the_choices_and_note_types_are_offered(self, editor):
        rules, _, _ = editor

        payload = rules.payload()

        assert payload["noteTypes"] == ["Basic", "Cloze"]
        assert [c["value"] for c in payload["writes"]] == ["corrected", "marked"]
        assert [c["value"] for c in payload["whenFilled"]] == ["skip", "overwrite"]
        assert rules.fields("Cloze") == ["Text", "Extra"]
