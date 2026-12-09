"""Where a clipper's lookup profile is read and written.

The dialog is Qt and is not built here, but the rule it saves by is not: ``store_profile``
lives in the pure config module and the dialog calls exactly this function, so these tests
fail when the dialog would have written the wrong thing.
"""

from __future__ import annotations

from omnia.plugins.general.word_lookup.config import (
    DESKTOP_CLIPPER,
    WEB_CLIPPER,
    LookupProfile,
    WordLookupSettings,
    store_profile,
)


def _save(raw, client, profile):
    """The dialog's save path, minus the widget: it calls exactly this function.

    ``settings`` is parsed from the same stored section the dialog reads it from
    (``repo.feature_settings``), so these tests exercise the pair the dialog really passes.
    """
    return store_profile(
        raw,
        client,
        profile,
        settings=WordLookupSettings.parse_obj(raw),
    )


class TestSavingOneClipper:
    def test_it_does_not_delete_the_other_clipper(self):
        # `update_section` merges SHALLOWLY, so writing `clients` replaces the whole map. A
        # save that started from an empty dict would silently wipe the other clipper's profile.
        raw = {"clients": {DESKTOP_CLIPPER: {"max_results": 9}}}

        stored = _save(raw, WEB_CLIPPER, {"max_results": 3})["clients"]
        assert stored[DESKTOP_CLIPPER] == {"max_results": 9}
        assert stored[WEB_CLIPPER]["max_results"] == 3

    def test_a_client_key_a_newer_build_added_survives(self):
        # ADR-010, one layer above the models: a key this build cannot name is still someone's.
        raw = {"clients": {"phone_clipper": {"max_results": 2}}}

        section = _save(raw, WEB_CLIPPER, {"max_results": 3})

        assert "phone_clipper" in section["clients"]

    def test_a_profile_save_never_writes_the_port(self):
        # There is ONE server and both clippers talk to it: its port is the Clippers page's
        # Connection service, never part of one clipper's profile, nor written with it.
        section = _save({"port": 9999}, WEB_CLIPPER, {"max_results": 3})

        assert "port" not in section
        assert "port" not in section["clients"][WEB_CLIPPER]

    def test_the_flat_pre_upgrade_keys_are_never_written_again(self):
        # They are still READ — that is what an older clipper sending no `client` is served
        # from — but every profile belongs to somebody now, so a save only touches `clients`.
        section = _save({"max_results": 9}, WEB_CLIPPER, {"max_results": 3})

        assert set(section) == {"clients"}
        assert section["clients"][WEB_CLIPPER]["max_results"] == 3


class TestSaveKeepsWhatTheDialogCannotRender:
    """ADR-010 one level down: inside a client's entry, not just across the ``clients`` map.

    The dialog draws six of :class:`LookupProfile`'s seven settings, so an entry rebuilt from
    what it posts deletes ``hidden_fields`` on every save — and deletes any per-profile setting
    a newer Omnia added, which the other synced device is still reading. The entry is seeded
    with what this client is served TODAY (its stored entry, else the flat pre-profile keys) and
    the posted values are written over that, so a save can only ever change what was rendered.
    """

    def test_hidden_fields_survive_a_save_that_never_showed_them(self):
        raw = {
            "clients": {WEB_CLIPPER: {"hidden_fields": ["Note ID"], "max_fields": 4}}
        }

        stored = _save(raw, WEB_CLIPPER, {"max_fields": 9})["clients"][WEB_CLIPPER]

        assert stored["hidden_fields"] == ["Note ID"]
        assert stored["max_fields"] == 9

    def test_a_profile_key_only_a_newer_omnia_knows_survives(self):
        raw = {"clients": {WEB_CLIPPER: {"a_future_setting": {"a": 1}}}}

        stored = _save(raw, WEB_CLIPPER, {"max_results": 3})["clients"][WEB_CLIPPER]

        assert stored["a_future_setting"] == {"a": 1}

    def test_the_flat_hidden_fields_this_client_is_served_reach_its_first_entry(self):
        # Before its first save the client resolves to the pre-profile flat keys, so it IS being
        # served this list; writing an entry without it would silently change what it shows.
        raw = {"hidden_fields": ["Note ID"], "max_fields": 4}

        stored = _save(raw, WEB_CLIPPER, {"max_fields": 9})["clients"][WEB_CLIPPER]

        assert stored["hidden_fields"] == ["Note ID"]

    def test_the_saved_entry_round_trips_back_to_what_it_was_served(self):
        # The whole point, end to end: parse what the save wrote and ask for the profile again.
        raw = {
            "clients": {
                WEB_CLIPPER: {"hidden_fields": ["Note ID"], "match_word_forms": False}
            }
        }

        section = _save(raw, WEB_CLIPPER, {"max_results": 3})
        profile = WordLookupSettings.parse_obj(section).profile_for(WEB_CLIPPER)

        assert profile.hidden_fields == ["Note ID"]
        assert profile.match_word_forms is False
        assert profile.max_results == 3

    def test_it_writes_no_setting_the_profile_model_does_not_carry(self):
        # The seed is the RESOLVED profile, so a fresh client's entry is exactly the seven
        # content settings — never the port or the token, which are not per-client.
        stored = _save({"port": 9999, "token": "s3cret"}, WEB_CLIPPER, {})["clients"]

        assert set(stored[WEB_CLIPPER]) == set(LookupProfile().dict())


class TestReadingBack:
    def test_each_clipper_reads_its_own_profile(self):
        settings = WordLookupSettings.parse_obj(
            {
                "clients": {
                    WEB_CLIPPER: {"max_results": 3},
                    DESKTOP_CLIPPER: {"max_results": 9},
                }
            }
        )
        assert settings.profile_for(WEB_CLIPPER).max_results == 3
        assert settings.profile_for(DESKTOP_CLIPPER).max_results == 9

    def test_a_clipper_with_no_profile_falls_back_rather_than_raising(self):
        settings = WordLookupSettings.parse_obj({"max_results": 7})
        assert settings.profile_for(WEB_CLIPPER).max_results == 7
        assert settings.profile_for("").max_results == 7


def _dialog_class() -> type:
    """The dialog class, imported against the shared Qt stubs (there is no Qt to build it)."""
    from tests.gui.aqt_stubs import install_gui_stubs

    install_gui_stubs()
    from omnia.gui.general.word_lookup.dialog import WordLookupSettingsDialog

    return WordLookupSettingsDialog


class TestTheNoteTypeList:
    """The picker that replaced the tick-list: what it starts with, and what it keeps."""

    def test_stored_names_open_in_collection_spelling_and_order(self):
        chosen = _dialog_class()._chosen_on_open(
            ["Basic", "Vocab", "Kanji"], ["kanji", " vocab "]
        )

        assert chosen == ["Vocab", "Kanji"]

    def test_a_note_type_the_collection_lacks_is_kept_after_the_others(self):
        # The tick-list could not show it, so every save silently dropped it.
        chosen = _dialog_class()._chosen_on_open(["Vocab"], ["Gone", "Vocab"])

        assert chosen == ["Vocab", "Gone"]

    def test_selecting_away_from_a_missing_note_type_keeps_its_fields(self):
        # It shows no fields (the collection has none for it); copying those empty lists back
        # would erase the field choices stored for it.
        cls = _dialog_class()
        dialog = cls.__new__(cls)
        dialog._search_fields = {"Gone": ["Term"]}
        dialog._display_fields = {"Gone": ["Term", "Gloss"]}
        dialog._fields_of = lambda _name: []

        dialog._remember("Gone")

        assert dialog._search_fields == {"Gone": ["Term"]}
        assert dialog._display_fields == {"Gone": ["Term", "Gloss"]}


class TestTheDialogSaves:
    """Save writes one clipper's profile through ``store_profile`` into Word Lookup's section.

    The same path as before the Clippers page; only the port left it (the page's Connection
    service sets it now), so a profile save never moves or rewrites the port.
    """

    def test_it_writes_the_clippers_profile_and_never_the_port(self):
        class _Value:
            def __init__(self, value):
                self._value = value

            def value(self):
                return self._value

            def isChecked(self):
                return self._value

            def chosen(self):
                return self._value

        class _Repo:
            def __init__(self):
                self.writes = []

            def raw_section(self, section):
                assert section == "word_lookup"
                return {"port": 9100, "clients": {DESKTOP_CLIPPER: {"max_results": 9}}}

            def update_section(self, section, values):
                self.writes.append((section, values))

        cls = _dialog_class()
        dialog = cls.__new__(cls)
        dialog._repo = _Repo()
        dialog._client = WEB_CLIPPER
        dialog._settings = WordLookupSettings()
        dialog._current = ""
        dialog._search_fields = {"Vocab": ["Word"]}
        dialog._display_fields = {}
        dialog._note_types = _Value(["Vocab"])
        dialog._word_forms = _Value(True)
        dialog._max_results = _Value(3)
        dialog._max_fields = _Value(4)
        dialog.accept = lambda: None

        dialog._save()

        ((section, values),) = dialog._repo.writes
        assert section == "word_lookup" and "port" not in values
        assert values["clients"][DESKTOP_CLIPPER] == {"max_results": 9}
        web = values["clients"][WEB_CLIPPER]
        assert web["note_types"] == ["Vocab"] and web["search_fields"] == {
            "Vocab": ["Word"]
        }
        assert (web["max_results"], web["max_fields"]) == (3, 4)
