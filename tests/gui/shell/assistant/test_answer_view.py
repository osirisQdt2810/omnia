"""A reply drawn for the page: escaped, with chips, labels, links and the right words."""

from __future__ import annotations

from omnia.core.intelligence.assistant import AssistantReply, Citation, ReplyKind
from omnia.core.intelligence.assistant.knowledge import ManualLink, SourceRef
from omnia.core.language import i18n
from omnia.gui.shell.assistant import AnswerView

_REF = SourceRef(
    "guide", "auto-flip", "auto-flip/README.md", 3, "Watch out", "Auto Flip"
)
_FACTS = SourceRef("facts", "", "", 0, "Omnia's features", "Omnia")


def _reply(**kwargs) -> dict:
    defaults = {
        "kind": ReplyKind.ANSWER,
        "markdown": "Pause it with **Ctrl+J**. [S1][F]",
        "citations": (Citation("S1", _REF, "en"), Citation("F", _FACTS, "en")),
        "provider": "openai",
        "model": "gpt-4o-mini",
        "usage": {"in": 900, "out": 42},
    }
    return AnswerView().reply(AssistantReply(**{**defaults, **kwargs}))


class TestAnAnswer:
    def test_markers_become_chips_and_markdown_is_drawn(self):
        reply = _reply()

        assert "<strong>Ctrl+J</strong>" in reply["html"]
        assert 'class="as-cite" data-marker="S1"' in reply["html"]
        assert "as-cite-facts" in reply["html"]
        assert "[S1]" not in reply["html"]

    def test_chips_list_the_cited_sections(self):
        [source, facts] = _reply()["citations"]

        assert source["label"] == "Auto Flip › Watch out" and source["number"] == "1"
        assert source["ref"] == {
            "kind": "guide",
            "key": "auto-flip",
            "path": "auto-flip/README.md",
            "section": 3,
        }
        assert facts["facts"] is True

    def test_html_a_model_wrote_is_shown_as_text(self):
        reply = _reply(markdown="<script>alert(1)</script> [S1]")

        assert "<script>" not in reply["html"] and "&lt;script&gt;" in reply["html"]

    def test_a_general_paragraph_is_labelled(self):
        reply = _reply(
            kind=ReplyKind.GENERAL_ANKI,
            markdown="[ANKI] Hard shortens it.",
            citations=(),
        )

        assert 'class="as-general-label">General Anki knowledge' in reply["html"]
        assert "[ANKI]" not in reply["html"]

    def test_the_footer_names_the_model_and_the_tokens(self):
        assert _reply()["footer"] == "openai · gpt-4o-mini · 900/42 tokens"

    def test_notes_say_what_the_audit_and_the_redactor_did(self):
        notes = _reply(trimmed=True, redacted=True)["notes"]

        assert notes[0].startswith("Parts without a source")
        assert "private" in notes[1]

    def test_the_models_own_knowledge_is_said_once(self):
        reply = _reply(own_knowledge=True, markdown="- a\n- b", citations=())

        assert reply["notes"] == [
            "Parts without a source number are the AI's own knowledge and can be wrong."
        ]


class TestNoAnswer:
    def test_a_refusal_has_its_words_and_no_html(self):
        reply = _reply(kind=ReplyKind.OUT_OF_SCOPE, markdown="", citations=())

        assert reply["html"] == ""
        assert "only help with Omnia, Anki and the language" in reply["message"]
        assert reply["setup"] is False

    def test_offline_says_why(self):
        reply = _reply(
            kind=ReplyKind.OFFLINE, markdown="", citations=(), detail="HTTP 503"
        )

        assert reply["message"].endswith("HTTP 503")

    def test_needs_setup_and_stopped_offer_ai_settings(self):
        assert _reply(kind=ReplyKind.NEEDS_SETUP, markdown="", citations=())["setup"]
        assert _reply(kind=ReplyKind.STOPPED, markdown="", citations=())["setup"]

    def test_suggestions_and_manual_links_are_offered(self):
        link = ManualLink("Anki manual: FSRS", "https://docs.ankiweb.net/x.html", ())
        reply = _reply(
            kind=ReplyKind.UNKNOWN,
            markdown="",
            citations=(),
            suggestions=(_REF,),
            links=(link,),
        )

        assert reply["suggestions"][0]["label"] == "Auto Flip › Watch out"
        assert reply["links"] == [
            {"title": "Anki manual: FSRS", "url": "https://docs.ankiweb.net/x.html"}
        ]

    def test_every_word_follows_the_language(self):
        i18n.set_language("vi")

        reply = _reply(kind=ReplyKind.OUT_OF_SCOPE, markdown="", citations=())

        assert reply["message"].startswith("Mình chỉ giúp được")


class TestTheCollectionSource:
    _C = SourceRef("collection", "", "", 0, "Your collection", "Your collection")

    def test_c_is_a_chip_that_opens_the_collection(self):
        reply = _reply(
            markdown="61 review cards are due. [C]",
            citations=(Citation("C", self._C, "en"),),
            collection="FACTS",
        )

        assert 'class="as-cite as-cite-collection" data-marker="C"' in reply["html"]
        [chip] = reply["citations"]
        assert chip["collection"] is True and chip["label"] == "Your collection"

    def test_the_page_shows_exactly_what_was_sent_escaped(self):
        facts = 'Deck "<b>Spanish</b>": 61 review.'

        page = _reply(collection=facts, collection_decks=("Spanish",))["collection"]

        assert page["kind"] == "collection" and page["pane"] is False
        assert page["decks"] == ["Spanish"]
        html = page["tabs"][0]["html"]
        assert "&lt;b&gt;Spanish&lt;/b&gt;" in html and "<b>" not in html
        assert "Nothing in your collection was changed" in html

    def test_no_facts_no_page(self):
        assert _reply()["collection"] is None

    def test_the_page_follows_the_language(self):
        i18n.set_language("vi")
        try:
            page = _reply(collection="FACTS")["collection"]
        finally:
            i18n.set_language("en")

        assert page["title"] == "Bộ sưu tập của bạn"


class TestSourcesThatAreNotGuides:
    """ADR-069: code, a card template or a note says what it is and opens what was read."""

    _CODE = SourceRef(
        "code",
        "core/reviewer",
        "core/reviewer/ease_pipeline.py",
        169,
        "trace_ease",
        "core/reviewer/ease_pipeline.py",
    )
    _TEMPLATE = SourceRef("template", "Basic", "Basic", 0, "Card 1 › Front", "Basic")
    _NOTE = SourceRef("note", "Basic", "601", 0, "ephemeral", "Basic")

    def _chip(self, ref: SourceRef, text: str = "<b>source</b>") -> dict:
        return AnswerView().citation(Citation("S2", ref, "", text=text))

    def test_code_is_named_by_its_path_and_symbol(self):
        chip = self._chip(self._CODE)

        assert chip["label"] == "core/reviewer/ease_pipeline.py:trace_ease"
        assert chip["kind"] == "code" and chip["page"]["notes"] == []
        assert "from line 169" in chip["page"]["tabs"][0]["html"]

    def test_a_template_is_named_note_type_card_side(self):
        assert self._chip(self._TEMPLATE)["label"] == "Basic › Card 1 › Front side"

    def test_a_template_s_side_is_said_in_omnia_s_language(self):
        i18n.set_language("vi")
        try:
            label = self._chip(self._TEMPLATE)["label"]
        finally:
            i18n.set_language("en")

        assert label == "Basic › Card 1 › Mặt trước"

    def test_a_note_is_named_by_its_words_and_offers_browse(self):
        chip = self._chip(self._NOTE)

        assert chip["label"] == "Note: ephemeral (Basic)"
        assert chip["page"]["notes"] == ["601"]

    def test_what_was_read_is_shown_escaped(self):
        html = self._chip(self._TEMPLATE, "<script>x</script>")["page"]["tabs"][0][
            "html"
        ]

        assert "<script>" not in html and "&lt;script&gt;" in html

    def test_a_guide_section_opens_the_guide_not_a_page(self):
        assert AnswerView().citation(Citation("S1", _REF, "en"))["page"] is None


class TestADeckSource:
    """A deck's numbers the agent read (ADR-070): its chip opens them and offers Browse."""

    def test_its_page_shows_what_was_read_and_offers_the_deck(self):
        name = "Spanish Verbs"
        ref = SourceRef("deck", name, name, 0, name, name)
        citation = Citation("S6", ref, "", text='Deck "Spanish Verbs"\nToday: 15 new')

        drawn = AnswerView().citation(citation)

        assert drawn["label"] == "Deck: Spanish Verbs"
        assert drawn["page"]["decks"] == ["Spanish Verbs"]
        assert "Today: 15 new" in drawn["page"]["tabs"][0]["html"]

    def test_the_deck_list_is_named_your_decks(self):
        from omnia.core.intelligence.assistant.tools.collection import DECKS_REF

        drawn = AnswerView().citation(Citation("S5", DECKS_REF, "", text="x"))

        assert drawn["label"] == "Your decks" and drawn["page"]["decks"] == []
