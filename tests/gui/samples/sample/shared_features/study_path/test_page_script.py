"""The map's script (``web/page.js``), run in node on the shared fake DOM.

It draws itself from the JSON a real sweep builds (``ReportBuilder``): the today strip, the next
unlock, the decks view, the topics view; a topic opens its drawer from the ``steps`` op; Organise
decks asks for the dry run and moves only the confirmed plan.
"""

from __future__ import annotations

import json

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.samples.sample.shared_features.study_path import (  # noqa: E402
    page as page_module,
)
from omnia.gui.shell.kit.assets import (  # noqa: E402
    flow_graph,
    read_asset,
    side_drawer,
    with_i18n,
    with_sender,
)
from omnia.plugins.samples.sample.shared_features.study_path.decks import (  # noqa: E402
    DeckLayout,
)
from omnia.plugins.samples.sample.shared_features.study_path.report import (  # noqa: E402
    ReportBuilder,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import (  # noqa: E402
    LOCKED,
    MARK_KEY,
    DailyBudget,
    PathGate,
    PathPlan,
    PathSnapshot,
    Role,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import (  # noqa: E402
    TopicTree,
)
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (  # noqa: E402
    EVAL,
    RAG,
    RULES,
    card,
)

_STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Practice", Role.MOCK: "3 Mock"}


@pytest.fixture(scope="module")
def report():
    lessons = [
        card(
            Role.LEARN,
            note=100 + i,
            topics=frozenset({RAG}),
            ctype=2 if i < 7 else 0,
            secure=i < 7,
            reps=int(i < 7),
            home_deck_id=3,
            note_type_id=10,
            sort_text=f"Lesson {i}",
        )
        for i in range(10)
    ]
    waiting = card(
        Role.PRACTICE,
        note=1,
        queue=-1,
        custom={MARK_KEY: LOCKED},
        home_deck_id=4,
        note_type_id=20,
        sort_text="Walk me through a request",
    )
    snapshot = PathSnapshot(
        cards=(*lessons, waiting),
        decks={3: "Prep::Serving::1 Learn", 4: "Prep::Serving::2 Practice"},
        today=200,
        review_days=frozenset({198, 199, 200}),
        reviews_today=12,
    )
    tree = TopicTree()
    for c in snapshot.cards:
        tree.add(c.topics, c.role.value, secure=c.secure, started=c.reps > 0)
    return ReportBuilder(DeckLayout("", _STAGES)).build(
        snapshot,
        tree,
        PathGate(tree, RULES),
        PathPlan(),
        {Role.PRACTICE: DailyBudget(3, 200, 2), Role.MOCK: DailyBudget(1)},
    )


_HARNESS = """
document.createElementNS = function (_ns, tag) { return new Node(tag); };
Object.defineProperty(Node.prototype, "innerHTML", {
  get: function () { return this.textContent; },
  set: function (html) {
    var self = this;
    this.textContent = "";
    String(html).split(/(<[^>]*>)/).forEach(function (part) {
      var open = /^<([a-z0-9]+)/i.exec(part);
      if (open) { make(self, open[1], {}); }
      else if (part && part[0] !== "<") { self.appendChild(document.createTextNode(part)); }
    });
  },
});
Object.defineProperty(Node.prototype, "lastChild", {
  get: function () { return this.children[this.children.length - 1] || null; },
});
window.innerHeight = 800;
const timers = [];
globalThis.setTimeout = function (cb) { timers.push(cb); return timers.length; };
globalThis.clearTimeout = function () {};
["sp-strip", "sp-state", "sp-hero", "sp-views", "sp-decks", "sp-topics", "sp-toast"].forEach(
  function (id) { make(document.body, id === "sp-views" ? "nav" : "section", {id: id}); });
make($("sp-strip"), "div", {id: "sp-stats"});
make($("sp-strip"), "button", {id: "sp-recheck"});
const organise = make($("sp-strip"), "button", {id: "sp-organise"});
make(organise, "span", {id: "sp-outside"});
make($("sp-views"), "button", {class: "sp-view sp-view-on", "data-view": "decks"});
make($("sp-views"), "button", {class: "sp-view", "data-view": "topics"});
const replies = {refresh: %(payload)s, steps: %(drawer)s,
                 organise_preview: {pending: true}, organise_apply: {pending: true}};
const sent = [];
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  sent.push([env.op, env.data]);
  if (cb) { cb(replies[env.op]); }
};
function $(id) { return document.getElementById(id); }
function texts(selector) {
  return document.querySelectorAll(selector).map(function (n) { return n.textContent; });
}
"""


def _run(run_in_page, report, *steps: str, payload=None) -> list:
    harness = _HARNESS % {
        "payload": json.dumps(payload if payload is not None else report.payload()),
        "drawer": json.dumps(report.steps("llm::rag")),
    }
    script = with_i18n(
        with_sender(
            "\n".join(
                [
                    side_drawer()[1],
                    flow_graph()[1],
                    read_asset(page_module.__file__, "web", "page.js"),
                ]
            )
        )
    )
    return run_in_page(harness, script, *steps)


class TestTheMap:
    def test_the_strip_the_hero_and_the_decks_are_drawn(self, run_in_page, report):
        strip, hero, tracks, hidden = _run(
            run_in_page,
            report,
            "out.push(texts('.sp-pill'));"
            "out.push($('sp-hero').textContent);"
            "out.push(texts('.sp-track-name'));"
            "out.push([$('sp-strip').hidden, $('sp-topics').hidden, $('sp-decks').hidden]);",
        )

        assert strip[0] == "3-day streak"
        assert "Reviews today12" in strip and "Practice opened2/3" in strip
        assert "2 more cards to unlock" in hero and "opens 1 notes" in hero
        assert tracks == ["Serving"]
        assert hidden == [False, True, False]

    def test_the_topics_view_draws_the_tree_with_status_words(
        self, run_in_page, report
    ):
        labels, statuses, hidden = _run(
            run_in_page,
            report,
            "fire(document.querySelectorAll('.sp-view')[1], 'click');"
            "out.push(texts('.sp-node-label'));"
            "out.push(document.querySelector('.sp-tree').querySelectorAll('.sp-status')"
            ".map(function (n) { return n.textContent; }));"
            "out.push([$('sp-decks').hidden, $('sp-topics').hidden]);",
        )

        assert labels == ["llm", "rag"]
        assert statuses == ["Learning", "Learning"]
        assert hidden == [True, False]

    def test_off_draws_the_welcome_and_hides_the_map(self, run_in_page, report):
        state, strip = _run(
            run_in_page,
            report,
            "out.push($('sp-state').textContent); out.push($('sp-strip').hidden);",
            payload={"state": "off", "fsrs": True},
        )

        assert "Your study path starts here" in state and strip is True

    def test_without_fsrs_the_map_says_so(self, run_in_page, report):
        payload = {**report.payload(), "fsrs": False, "unmatched": ["llm::raag"]}

        (state,) = _run(
            run_in_page, report, "out.push($('sp-state').textContent);", payload=payload
        )

        assert "FSRS is off" in state and "llm::raag" in state


class TestNestedDecks:
    def test_a_track_holds_its_sections_and_a_section_folds(self, run_in_page, report):
        section = {
            "path": "I::01 Serving::02 RAG",
            "name": "02 RAG",
            "progress": 0.5,
            "stages": report.payload()["tracks"][0]["stages"],
            "groups": [],
        }
        track = {
            "path": "I::01 Serving",
            "name": "01 Serving",
            "progress": 0.5,
            "stages": [],
            "groups": [section],
        }
        payload = {**report.payload(), "tracks": [track]}

        names, lanes, folded = _run(
            run_in_page,
            report,
            "out.push(texts('.sp-track-name'));"
            "out.push(document.querySelectorAll('.sp-lane').length);"
            "out.push(document.querySelectorAll('.sp-group .sp-caret').length);",
            payload=payload,
        )

        assert names == ["01 Serving", "02 RAG"]
        assert (
            lanes == 1
        )  # the track has no stage deck of its own: only its section's lane
        assert folded == 0  # a section with nothing under it has no caret


class TestTwoViews:
    """Decks says where to study; Topics says what you know. Never the same picture."""

    def test_the_decks_view_counts_due_new_and_locked_and_names_no_topic(
        self, run_in_page, report
    ):
        counts, topics, statuses = _run(
            run_in_page,
            report,
            "out.push($('sp-decks').querySelectorAll('.sp-count')"
            ".map(function (n) { return n.textContent; }));"
            "out.push($('sp-decks').querySelectorAll('[data-topic]').length);"
            "out.push($('sp-decks').querySelectorAll('.sp-status').length);",
        )

        assert any(c.endswith(" due") for c in counts)
        assert any(c.endswith(" locked") for c in counts)
        assert (topics, statuses) == (0, 0)

    def test_the_topics_view_says_what_a_topic_opens_next(self, run_in_page, report):
        (lines,) = _run(
            run_in_page,
            report,
            "fire(document.querySelectorAll('.sp-view')[1], 'click');"
            "out.push(texts('.sp-node-next'));",
        )

        assert "Next: 1 practice notes, after 2 more lessons are secure" in lines

    def test_the_topic_in_focus_draws_its_flow_and_what_unlocks_it(
        self, run_in_page, report
    ):
        asked, kinds, steps, stage = _run(
            run_in_page,
            report,
            "fire(document.querySelectorAll('.sp-view')[1], 'click');"
            "out.push(sent.filter(function (s) { return s[0] === 'steps'; }));"
            "out.push(document.querySelectorAll('[data-node]').map(function (n) {"
            " return n.getAttribute('data-kind'); }));"
            "out.push(document.querySelector('.sp-explain').children.map(function (n) {"
            " return n.textContent; }));"
            "out.push(texts('.sp-stages-step[aria-current]'));",
        )

        assert asked[-1] == ["steps", {"topic": "llm::rag"}]
        assert kinds == ["learn", "practice"]
        assert steps[0].startswith("Finish 2 more Learn cards of rag")
        assert "unlocks its 1 Interview notes" in steps[1]
        assert stage == ["Learning"]

    def test_no_topic_is_asked_for_while_the_decks_view_is_shown(
        self, run_in_page, report
    ):
        (asked,) = _run(
            run_in_page,
            report,
            "out.push(sent.filter(function (s) { return s[0] === 'steps'; }).length);",
        )

        assert asked == 0


class TestTheDrawer:
    def test_a_topics_steps_say_where_you_are(self, run_in_page, report):
        here, why = _run(
            run_in_page,
            report,
            "fire(document.querySelectorAll('.sp-view')[1], 'click');"
            "const more = $('sp-focus').querySelectorAll('.sp-btn-quiet');"
            "fire(more[more.length - 1], 'click');"
            "out.push(texts('.sp-here'));"
            "out.push(texts('.sp-why-missing'));",
        )

        assert here == ["You are here"]
        assert why == ["rag: 2 more cards secure"]


class TestOrganise:
    def test_the_dry_run_first_then_the_confirmed_move(self, run_in_page, report):
        preview = {
            "fingerprint": "f" * 40,
            "count": 2,
            "groups": [
                {
                    "from": "Default",
                    "to": "Prep::T::2 Practice",
                    "count": 2,
                    "presetChanges": True,
                }
            ],
            "create": ["Prep::T::2 Practice"],
            "skipped": {"filtered": 1},
        }
        asked, button, warn, moved = _run(
            run_in_page,
            report,
            "fire($('sp-organise'), 'click');"
            "out.push(sent.map(function (s) { return s[0]; }));"
            f"window.studyPath.organised({json.dumps(preview)});"
            "const move = document.querySelector('.sp-drawer-foot').children[0];"
            "out.push(move.textContent); out.push(texts('.sp-warn').length);"
            "fire(move, 'click');"
            "out.push(sent.filter(function (s) { return s[0] === 'organise_apply'; }));",
        )

        assert asked == ["refresh", "organise_preview"]
        assert button == "Move 2 cards" and warn == 1
        assert moved == [["organise_apply", {"fingerprint": "f" * 40}]]


class TestALinkToATopic:
    """``window.studyPath.focusTopic``: Conversation View's chip opens the topics view on it."""

    def test_it_shows_the_topics_view_on_the_topic_asked(self, run_in_page, report):
        hidden, pressed, asked = _run(
            run_in_page,
            report,
            "window.studyPath.focusTopic('llm::rag');"
            "out.push([$('sp-decks').hidden, $('sp-topics').hidden]);"
            "out.push(document.querySelectorAll('.sp-node-row').filter(function (r) {"
            " return r.getAttribute('aria-pressed') === 'true'; }).map(function (r) {"
            " return r.getAttribute('data-topic'); }));"
            "out.push(sent.filter(function (s) { return s[0] === 'steps'; }).pop());",
        )

        assert hidden == [True, False]
        assert pressed == ["llm::rag"]
        assert asked == ["steps", {"topic": "llm::rag"}]

    def test_asked_before_the_map_arrives_it_waits_for_it(self, run_in_page, report):
        (asked,) = _run(
            run_in_page,
            report,
            "sent.length = 0; window.studyPath.focusTopic('llm');"
            "window.studyPath.update(replies.refresh);"
            "out.push(sent.filter(function (s) { return s[0] === 'steps'; }).pop());",
        )

        assert asked == ["steps", {"topic": "llm"}]


def _lessons_then_an_exam(*extra, **gate):
    """A bundle's map: ten lessons on RAG (seven secure), a Reading-test Mock waiting on RAG,
    and ``extra`` cards; drawn through a gate built with ``gate``."""
    lessons = [
        card(
            Role.LEARN,
            note=100 + i,
            topics=frozenset({RAG}),
            ctype=2 if i < 7 else 0,
            secure=i < 7,
            reps=int(i < 7),
            home_deck_id=3,
            note_type_id=10,
            sort_text=f"Lesson {i}",
        )
        for i in range(10)
    ]
    exam = card(
        Role.MOCK,
        note=1,
        queue=-1,
        custom={MARK_KEY: LOCKED},
        home_deck_id=4,
        note_type_id=10,
        sort_text="Reading test 1",
    )
    snapshot = PathSnapshot(
        cards=(*lessons, exam, *extra),
        decks={3: "Prep::Reading::1 Learn", 4: "Prep::Reading::3 Mock"},
        today=200,
    )
    tree = TopicTree()
    for c in snapshot.cards:
        tree.add(c.topics, c.role.value, secure=c.secure, started=c.reps > 0)
    return ReportBuilder(DeckLayout("", {**_STAGES, Role.PRACTICE: ""})).build(
        snapshot,
        tree,
        PathGate(tree, RULES, **gate),
        PathPlan(),
        {Role.PRACTICE: DailyBudget(3), Role.MOCK: DailyBudget(2, 200, 1)},
    )


@pytest.fixture(scope="module")
def two_stage():
    """A bundle's map where no card practices: lessons, then a Mock waiting on them."""
    return _lessons_then_an_exam(mock_waits_on=Role.LEARN)


class TestATwoStageMap:
    """ADR-128: learn → mock, nothing about practice."""

    def test_the_strip_and_the_stages_leave_practice_out(self, run_in_page, two_stage):
        strip, steps, next_lines = _run(
            run_in_page,
            two_stage,
            "out.push(texts('.sp-pill'));"
            "fire(document.querySelectorAll('.sp-view')[1], 'click');"
            "out.push(texts('.sp-stages-step'));"
            "out.push(texts('.sp-node-next'));",
        )

        assert "Mock opened1/2" in strip
        assert not any(pill.startswith("Practice opened") for pill in strip)
        assert steps == ["Not started", "Learning", "Learned", "Mock ready"]
        assert "Next: its Mock card, after 2 more lessons are secure" in next_lines

    def test_the_drawer_has_no_practice_ring(self, run_in_page, two_stage):
        (rings,) = _run(
            run_in_page,
            two_stage,
            "fire(document.querySelectorAll('.sp-view')[1], 'click');"
            "const more = $('sp-focus').querySelectorAll('.sp-btn-quiet');"
            "fire(more[more.length - 1], 'click');"
            "out.push(texts('.sp-ring-box-label'));",
        )

        assert rings == ["Learn", "Mock"]

    def test_a_bundles_page_off_speaks_of_its_sample(self, run_in_page, report):
        harness = "window.studyPathBundle = 'ielts';\n" + _HARNESS % {
            "payload": json.dumps({"state": "off", "fsrs": True}),
            "drawer": json.dumps({}),
        }
        script = with_i18n(
            with_sender(
                "\n".join(
                    [
                        side_drawer()[1],
                        flow_graph()[1],
                        read_asset(page_module.__file__, "web", "page.js"),
                    ]
                )
            )
        )

        (state,) = run_in_page(harness, script, "out.push($('sp-state').textContent);")

        assert "Once this sample is installed" in state
        assert "Interview Prep" not in state


class TestABundleMapWhereOneTopicPractices:
    """ADR-128: three stages, yet a topic no practice card reaches says its Mock waits on its
    lessons."""

    def test_its_next_line_counts_lessons(self, run_in_page):
        drill = card(
            Role.PRACTICE,
            note=2,
            topics=frozenset({EVAL}),
            home_deck_id=4,
            note_type_id=20,
            sort_text="Speaking drill",
        )
        report = _lessons_then_an_exam(drill, mock_falls_back_to_lessons=True)

        (next_lines,) = _run(
            run_in_page,
            report,
            "fire(document.querySelectorAll('.sp-view')[1], 'click');"
            "out.push(texts('.sp-node-next'));",
        )

        assert report.payload()["stages"] == 3
        assert "Next: its Mock card, after 2 more lessons are secure" in next_lines
