/* A job interview on a video call, one question a card, then the whole conversation. Written in
   docs/samples/shared/lesson/interview/interview.js: edit it there. It uses the player
   (IELTSAudio), LessonCard, LessonDesk, LessonFree, LessonStudy and LessonFigure, which come before it.
   A question card: the interviewer leads in, a short silence follows, then the question; it is
   answered part by part, each part in the learner's own words and ticked for the facts it states.
   What was said before stays at the left. The whole conversation: every question heard, each
   answered in one go, all the notes at the end; a question is written down once somebody asks to
   see it, it cannot be heard or it was asked before the card was drawn again. An empty Question
   field is no question: the others are counted without it.
   Fields (elements iv-d-<name>): With: name | what they do | he or she; Opening: sentences, a || b,
   what the interviewer says first; Figures: pictures, named by their place; Question 1 to 12, one each:
     label | the question
     link: what the interviewer says before it, from the second question there is on
     aim: what they want to know      figure: 1 (with the question)   after: 2 (with the answer)
     follow: a question they may ask next || another one
     ## The headline | what this part of the answer says, asked, never told
     say: a strong answer to this part, its [[key phrases]] marked
     fact: what it states, one a line           why: why it is strong
   Audio, one clip each, in order: Opening audio, a sentence; Question audio, a question, its link
   (from the second one on) in a clip before it; Model audio, a part of an answer. */
window.InterviewLesson = (function () {
  var C = window.LessonCard, D = window.LessonDesk, F = window.LessonFree, L = window.LessonFigure, A = window.IELTSAudio, I = {};
  var KEYS = ["link", "aim", "figure", "after", "follow", "say", "fact", "why"], MOST = 12;
  var NUMBERS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"];
  var VERDICT = {g: "All that matters is there", h: "Nearly there", a: "Not yet"};

  function node(name) { return document.getElementById("iv-d-" + name); }
  function raw(name) { return node(name) ? C.clean(node(name).textContent.replace(/\u00a0/g, " ")) : ""; }
  function words(n) { return NUMBERS[n] || String(n); }

  /* The conversation as the note holds it: {who, opening, questions, problems}. */
  I.read = function () {
    var problems = [], questions = [], person = raw("with").split("|").map(C.clean);
    /* An empty field is no question: the others are counted without it. */
    for (var n = 1; n <= MOST; n++) if (raw("q" + n)) questions.push(one(n));
    function one(n) {
      var found = C.parse(node("q" + n), KEYS), head = /^([^|]*)\|\s*(.*)$/.exec(found.before.map(function (line) { return line.text; }).join(" "));
      function wrong(what) { problems.push("Question " + n + " " + what); }
      function first(values, key) { return (values[key] || [])[0] || ""; }
      /* A line about the question counts wherever it stands. */
      function every(key) {
        return [].concat.apply([], [found].concat(found.ideas).map(function (block) { return block.values[key] || []; }));
      }
      function about(key) { return every(key)[0] || ""; }
      var q = {field: n, label: head ? head[1].trim() : "Question " + n, question: head ? head[2].trim() : (found.before[0] || {}).text || "",
        link: questions.length ? about("link") : "", aim: about("aim"), figure: about("figure"), after: about("after"),
        follow: C.parts(every("follow").join(" || "))};
      q.parts = found.ideas.map(function (block, i) {
        var part = {label: block.label || "Part " + (i + 1), cue: block.rest, say: first(block.values, "say"),
          why: first(block.values, "why"), facts: block.values.fact || []};
        if (!part.say) wrong("\u201c" + part.label + "\u201d has no say: line, a strong answer");
        if (!part.facts.length) wrong("\u201c" + part.label + "\u201d has no fact: line, what it states");
        return part;
      });
      if (!head || !q.question) wrong("starts with label | the question");
      if (!q.parts.length) wrong("has no parts: each starts with ## label | what it says");
      if (questions.length && !q.link) wrong("has no link: line, what is said before it");
      return q;
    }
    if (!questions.length) problems.push("No questions: the first goes in the field Question 1");
    [["title", "Title", "what this conversation is"], ["context", "Context", "the situation"], ["with", "With", "who asks"],
      ["opening", "Opening", "what the interviewer says first"]].forEach(function (one) {
      if (!raw(one[0])) problems.push("The " + one[1] + " field is empty: " + one[2]);
    });
    return {who: {name: person[0] || "The interviewer", role: person[1] || "", is: (/^(he|she)$/i.exec(person[2] || "") || [""])[0].toLowerCase()},
      opening: C.parts(raw("opening")), questions: questions, problems: problems};
  };

  /* The clips of role, or none when there is not one for each of the things it says. */
  function clips(role, field, of, problems, silent) {
    var found = A.clips(role);
    if (found.length === of) return found;
    if (!found.length) silent.push(field);
    else problems.push(field + " has " + found.length + " clips for " + of + ": clear it and generate it again");
    return [];
  }

  /* o: card (its name), question (1 to 12; none: the whole conversation) and its settings, cfg. */
  I.start = function (o) {
    var root = document.getElementById("lc");
    if (!root || !C || !D || !F || !L || !A) return null;
    var cfg = o.cfg, talk = I.read(), questions = talk.questions, problems = talk.problems, who = talk.who, silent = [];
    var full = !o.question, at = full ? 0 : questions.findIndex(function (q) { return q.field === o.question; }), here = questions[at];
    var said = clips("opening", "Opening audio", talk.opening.length, problems, silent);
    var asked = clips("question", "Question audio", questions.reduce(function (sum, q) { return sum + (q.link ? 2 : 1); }, 0), problems, silent);
    var models = clips("model", "Model audio", questions.reduce(function (sum, q) { return sum + q.parts.length; }, 0), problems, silent);
    if (silent.length) problems.push("No audio yet (" + silent.join(", ") + "): make it with Smart Notes");
    /* Where each question's own clips begin. */
    questions.reduce(function (from, q) {
      q.asked = asked.slice(from[0], from[0] + (q.link ? 2 : 1));
      q.models = models.slice(from[1], from[1] + q.parts.length);
      return [from[0] + (q.link ? 2 : 1), from[1] + q.parts.length];
    }, [0, 0]);
    problems.forEach(function (text) { C.el(root.querySelector(".lc-problems"), "p", "", text); });
    A.aiVoice(document.getElementById("iv-ai"), said.concat(asked, models));
    if (!here || !full && !here.parts.length) return null;
    var lesson = null, turn = null, left = null, hints = {}, played = {}, unheard = {}, written = {}, large = {root: root, lesson: function () { return lesson; }};
    var first = full || !at, opening = first ? {lines: talk.opening, clips: said} :
      {lines: here.link ? [here.link] : [], clips: here.link ? here.asked.slice(0, 1) : []};
    var tiles = call();
    heading();

    /* Who is on the call; the one who speaks is lit. */
    function call() {
      var box = C.el(root.querySelector(".lc-hero"), "div", "lc-call");
      box.setAttribute("aria-hidden", "true");
      function tile(cls, name) {
        var one = C.el(box, "div", "lc-tile " + cls);
        if (!/lc-at-/.test(cls)) C.el(one, "b", "", name.charAt(0));
        C.el(one, "span", "", name);
        return one;
      }
      return {them: tile("lc-them" + (who.is ? " lc-at-call-" + who.is : ""), who.name), you: tile("lc-you lc-at-call-you", "You")};
    }
    function heading() {
      var n = full ? questions.length : here.parts.length, long = full ? questions.length * 80 + 30 : here.parts.length * 45 + 35;
      var minutes = Math.max(1, Math.round(long / 60)), time = " About " + minutes + (minutes > 1 ? " minutes." : " minute.");
      document.getElementById("lc-kind").textContent += full ? " \u00b7 Full conversation" : " \u00b7 Question " + (at + 1) + " of " + questions.length;
      document.getElementById("lc-task").textContent = (full ? n > 1 ? "Answer all " + words(n) + " questions, one after another, as in the interview." :
        "Answer the question in one go, as in the interview." : "Answer this question" + (n > 1 ? " in " + words(n) + " parts, one at a time." : " in a few sentences.")) + time;
    }
    /* What an answer is judged by: the question, and what was said before it. */
    function told(i, part) {
      function said(q) { return (q.link ? C.plain(q.link) + " " : "") + q.question; }
      return ["Job interview: " + raw("title") + ". " + raw("context"), i ? "Asked before: " + questions.slice(0, i).map(said).join(" / ") : "",
        questions[i].link ? who.name + " then says: " + C.plain(questions[i].link) : "", who.name + " asks: " + questions[i].question, part ? "Only this part of the answer: " + part.label + ". " + part.cue : ""].filter(Boolean).join("\n");
    }
    function whole(q) { return q.parts.map(function (part) { return part.say; }).join(" "); }
    var ideas = full ? questions.map(function (q, i) {
      return {label: q.label, free: true, facts: true, question: told(i), role: "Job interview, a whole answer", full: C.plain(whole(q)),
        checks: [].concat.apply([], q.parts.map(function (part) { return part.facts; })).slice(0, 8), context: [raw("title"), q.question, C.plain(whole(q))].join(". ")};
    }) : here.parts.map(function (part) {
      return {label: part.label, free: true, facts: true, question: told(at, part), role: "Job interview, one part of an answer",
        full: C.plain(part.say), checks: part.facts.slice(0, 8), context: [raw("title"), here.question, C.plain(part.say)].join(". ")};
    });

    /* --- what is played, one thing after another ---------------------------------------------- */
    var table = D.of({root: root, opening: opening, who: who.name, pause: cfg.OPENING_PAUSE_SECONDS, first: full ? "First question" : "The question",
      speaks: function (name) { tiles.them.classList.toggle("lc-lit", name === who.name); },
      failed: function (item) { unheard[item.idea] = true; }});
    function items(list, name, i) { return list.map(function (clip) { return {clip: clip, who: name, idea: i}; }); }
    function strong(q, i) { return items(q.models, "A strong answer", i); }
    function list(i, how) {
      if (how === "all") {
        if (!lesson.ended()) return [];
        return full ? [].concat.apply([], questions.map(function (q, k) { return items(q.asked, who.name, k).concat(strong(q, k)); })) :
          items(here.asked, who.name, 0).concat(strong(here, 0));
      }
      if (how === "again" && lesson.done(i) && (!full || lesson.ended())) return full ? strong(questions[i], i) : items(here.models.slice(i, i + 1), "A strong answer", i);
      if (full) {
        played[i] = true;
        return (i || how ? [] : table.items()).concat(items(questions[i].asked, who.name, i));
      }
      /* A question card asks once, before the first part of its answer. Asked again, or with its
         opening heard before, the words that lead to it are said with it. */
      if (i && !how) return [];
      return how || table.list.told() ? items(here.asked, who.name, i) : table.items().concat(items(here.asked.slice(first ? 0 : -1), who.name, i));
    }
    var player = said.length || asked.length || models.length ? table.list.player(list) : null;

    /* --- the call, at the left ----------------------------------------------------------------- */
    function brief(parent, label, text) {
      var p = C.el(parent, "span", "lc-brief");
      C.el(p, "i", "", label + " ");
      p.appendChild(document.createTextNode(C.plain(text)));
    }
    /* What the interviewer says before question q, in their name. */
    function lead(parent, q) {
      if (!q.link) return;
      var p = C.el(parent, "span", "lc-lead");
      C.el(p, "i", "", who.name + ": ");
      p.appendChild(document.createTextNode(C.plain(q.link)));
    }
    /* again: only the marks have changed, so a list the learner has moved stays where it is. */
    function conversation(again) {
      var was = again && left.querySelector(".lc-talk") ? left.querySelector(".lc-talk").scrollTop : -1;
      C.clear(left);
      /* What is shared stands at the left, where there is a left: the box to answer in stays in sight. */
      if (root.classList.contains("lc-begun")) pictures(left, shared(), "lc-wide-only");
      /* A long list opens at its end: who is on the call stands over it. */
      C.el(left, "p", "lc-label", full || !at ? "The conversation" + (full ? "" : " starts here") :
        "The conversation so far \u00b7 " + who.name + (who.role ? ", " + who.role : ""));
      var rows = C.el(left, "ol", "lc-talk"), begun = root.classList.contains("lc-begun"), hello = C.el(rows, "li");
      C.el(hello, "b", "", who.name + (who.role ? ", " + who.role : ""));
      C.el(hello, "span", "lc-brief", talk.opening.join(" "));
      questions.forEach(function (q, i) {
        if (full) heard(rows, q, i, begun);
        else if (i < at) before(rows, q);
        else if (i === at) now(rows, begun);
      });
      var more = questions.length - at - 1;
      if (!full && more) F.small(left, (more > 1 ? words(more).replace(/^./, function (c) { return c.toUpperCase(); }) + " more questions follow, each" : "One more question follows,") + " on a card of its own.");
      if (!full) C.button(left, "lc-fullb", "Full conversation", lesson.whole);
      /* A long call is a list that scrolls: it opens where the call is now. */
      var row = rows.querySelector(".lc-now");
      rows.scrollTop = was >= 0 || !row ? Math.max(was, 0) :
        Math.min(row.offsetTop, row.offsetTop + row.offsetHeight - rows.clientHeight);
    }
    /* An earlier question with a strong answer: the learner's own is on its card. */
    function before(rows, q) {
      var b = C.button(C.el(rows, "li"), "lc-row", "", function () { /* the panel shows it */ });
      lead(b, q);
      C.el(b, "b", "", q.question);
      brief(b, "A strong answer:", whole(q));
      lesson.hint(b, function (box) { F.rich(C.el(box, "p"), whole(q)); }, true);
    }
    function now(rows, begun) {
      var row = C.el(rows, "li", "lc-now");
      row.setAttribute("aria-current", "step");
      lead(row, here);
      C.el(row, "b", "", here.question);
      var parts = C.el(row, "ol", "lc-parts");
      here.parts.forEach(function (part, i) {
        var m = lesson.mark(i), li = C.el(parts, "li", begun && i === lesson.index() ? "lc-here" : "");
        if (!m) {
          li.textContent = part.label;
          return;
        }
        var b = C.button(li, "lc-row", "", function () { lesson.open(i); });
        F.sign(b, C.tone(m));
        C.el(b, "span", "", part.label);
        lesson.hint(b, function (box) { peek(box, i); });
      });
    }
    function heard(rows, q, i, begun) {
      var m = lesson.mark(i), row = C.el(rows, "li", begun && i === lesson.index() ? "lc-now" : m ? "" : "lc-wait"), over = lesson.ended();
      if (!m && !over) {
        row.textContent = "Question " + (i + 1);
        return;
      }
      var b = C.button(row, "lc-row", "", function () { lesson.open(i); });
      if (m && over) F.sign(b, C.tone(m));
      lead(b, q);
      C.el(b, "b", "", q.question);
      if (over) lesson.hint(b, function (box) { peek(box, i); });
    }
    function peek(box, i) {
      if (!lesson.done(i) || full && !lesson.ended()) C.el(box, "p", "", full ? "The answers come at the end." : "Answer it first.");
      else F.rich(C.el(box, "p"), full ? whole(questions[i]) : here.parts[i].say);
    }
    /* On a phone the call stands under the question: here it is over the card, in one press. */
    function sofar(box) {
      var now = full ? lesson.index() : at;
      function line(name, text) {
        if (!text) return;
        var p = C.el(box, "p");
        C.el(p, "b", "", name + ": ");
        p.appendChild(document.createTextNode(C.plain(text)));
      }
      C.el(box, "h2", "", "The situation");
      C.el(box, "p", "", C.plain(raw("context")));
      C.el(box, "h2", "", "On the call");
      C.el(box, "p", "", who.name + (who.role ? ", " + who.role : ""));
      C.el(box, "h2", "", "What was said");
      line(who.name, talk.opening.join(" "));
      questions.slice(0, now + 1).forEach(function (q, i) {
        if (full && i === now && !written[i] && !lesson.done(i)) return;
        line(who.name, (q.link ? q.link + " " : "") + q.question);
        if (!full && i < now) line("A strong answer", whole(q));
        if (full) line("You", (lesson.mark(i) || {}).text);
      });
    }
    /* Where the lesson is; on a phone also who asks, and the way to what was said. */
    function heads(side, text) {
      var row = C.el(side, "div", "lc-heads"), p = C.el(row, "p", "lc-label");
      C.el(p, "span", "lc-narrow-only", who.name + " \u00b7 ");
      p.appendChild(document.createTextNode(text));
      C.button(row, "lc-pill lc-opener lc-narrow-only", "What was said", function () {
        window.LessonStudy.show(lesson, root, "What was said so far", "", sofar);
      });
    }

    /* --- your turn, at the right ----------------------------------------------------------------- */
    /* The picture that goes with the question on screen, where there is one. */
    function shared() {
      return full ? lesson.done(lesson.index()) && !lesson.ended() ? "" : questions[lesson.index()].figure : here.figure;
    }
    function pictures(parent, which, cls) {
      L.pictures(parent, node("figures"), which, Object.assign({cls: cls, above: function (box) {
        F.small(box, who.name + " shares a screen", "lc-shares " + (cls || ""));
      }}, large));
    }
    function start(box) {
      var sides = table.sides(box);
      left = sides.left;
      conversation();
      table.opening(sides.right, full ? [asked.length ? "Listen: the questions are not written down." : "Read the question, once.",
        "Answer each one in full: the headline, the facts that matter, what it costs.", "The next question follows. All the notes come at the end."] :
        [asked.length ? "Listen to the question." : "Read the question.", "Answer " + (here.parts.length > 1 ? "one part at a time, " : "") + "in two or three sentences, as you would say it on the call.",
          "See which facts you stated, and " + (models.length ? "hear" : "read") + " a strong answer."]);
    }
    function stage(box) {
      var sides = table.sides(box), i = lesson.index();
      table.over();
      turn = null;
      left = sides.left;
      conversation();
      if (!lesson.done(i)) ask(sides.right, i);
      else if (full && !lesson.ended()) later(sides.right, i);
      else shown(sides.right, i);
    }
    function place(i) {
      return full ? "Question " + (i + 1) + " of " + questions.length :
        "Question " + (at + 1) + (here.parts.length > 1 ? " \u00b7 Part " + (i + 1) + " of " + here.parts.length : "");
    }
    function ask(side, i) {
      var q = full ? questions[i] : here, part = full ? null : here.parts[i], hidden = full && q.asked.length > 0 && !written[i];
      heads(side, place(i));
      if (q.asked.length) lesson.playRow(side);
      var asks = C.el(side, "div", "lc-asks"), question = null, reveal = null, sounded = false;
      function write() {
        C.clear(asks);
        hidden = false;
        written[i] = true;
        lead(asks, q);
        C.el(asks, "p", "lc-question" + (q.question.length > 110 ? " lc-long-q" : ""), q.question);
      }
      if (!hidden) write();
      else {
        question = C.el(asks, "p", "lc-question", "Listen to " + who.name);
        F.small(asks, "As on a call, the question is not written down. The round button plays it again.");
        reveal = C.button(asks, "lc-pill lc-hide", "Show the question", function () {
          write();
          lesson.refocus();
        });
        /* Nothing is heard: the sound is held back, or its file never comes. */
        setTimeout(function () { if (hidden && !sounded && asks.isConnected) write(); }, 4000);
      }
      if (part) {
        var cue = C.el(side, "p", "lc-cue-line");
        C.el(cue, "b", "", part.label);
        if (part.cue) C.el(cue, "span", "", part.cue);
        if (q.aim && !i) F.small(side, who.name + " wants to know: " + q.aim);
      }
      pictures(side, q.figure, "lc-narrow-only");
      var answer = C.el(side, "div", "lc-answer");
      var show = F.turn(answer, lesson, {typed: true, goal: cfg.GOOD_SECONDS, hint: "Type your answer"}), instead = F.instead(answer, lesson);
      turn = function (state) {
        sounded = sounded || state.playing;
        if (hidden && !state.playing && state.asked) {
          /* Asked before the card was drawn again, or with a clip that cannot be played. */
          if (!played[i] || unheard[i]) write();
          else {
            question.textContent = "Your turn to answer";
            reveal.classList.remove("lc-hide");
          }
        }
        instead(state);
        show(state);
      };
    }
    /* An answered question of the whole conversation: nothing is said of it before the end. */
    function later(side, i) {
      heads(side, place(i));
      C.el(side, "p", "lc-question", "Answered");
      C.el(side, "p", "lc-small lc-of", questions[i].question);
      var p = F.small(side, "The notes and the strong answers come at the end.");
      if (lesson.ideas.some(function (_, k) { return !lesson.done(k); })) lesson.next(side);
      turn = function (state) { if (state.closing) p.textContent = "Your answers are being read."; };
    }
    function shown(side, i) {
      var m = lesson.mark(i) || {free: true, ticks: [], text: ""}, q = full ? questions[i] : here, part = full ? null : here.parts[i];
      heads(side, place(i) + (part ? " \u00b7 " + part.label : ""));
      C.el(side, "p", "lc-small lc-of", q.question);
      F.verdict(side, m, Object.assign({pending: m.said ? "Heard" : "Handed in"}, VERDICT));
      F.mine(side, m, !m.said);
      F.checks(side, i, lesson);
      F.note(side, m, lesson, {attempt: "Buy a second: \u201cLet me think about that.\u201d Then say the one thing you are sure of."});
      F.model(side, "A strong answer", part ? part.say : whole(q), part ? part.why : "", (part ? q.models[i] : q.models[0]) ? lesson.replay : null);
      if (!part || i === here.parts.length - 1) pictures(side, q.after);
      lesson.next(C.el(side, "div", "lc-onward"));
      turn = function (state) {
        var b = side.querySelector(".lc-wide");
        if (b && state.closing) b.textContent = "Waiting for the teacher\u2019s note";
      };
    }

    /* --- the whole conversation, the score above it --------------------------------------------- */
    function pair(box, i, title, answer, why) {
      var m = lesson.mark(i), known = lesson.done(i) && (!full || lesson.ended());
      F.pair(box, function (side) {
        if (full && m) lead(side, questions[i]);
        if (!known) {
          C.el(side, "b", "lc-small", full && !m ? "Question " + (i + 1) : title);
          return;
        }
        var b = C.button(side, "lc-row", "", function () { lesson.open(i); });
        if (m) F.sign(b, C.tone(m));
        C.el(b, "b", "", title);
        if (!m) return;
        F.mine(side, m, !m.said);
        if (!m.text && !m.own) F.small(side, "No answer");
        F.under(side, i, lesson, hints);
      }, function (side) {
        if (!known) {
          F.small(side, m ? "Answered" : "Not answered yet");
          return;
        }
        C.el(side, "p", "lc-label", "A strong answer");
        F.rich(C.el(side, "p", "lc-strong"), answer);
        if (why) F.small(side, why);
      });
    }
    function earlier(box) {
      questions.slice(0, at).forEach(function (q) {
        F.pair(box, function (side) {
          lead(side, q);
          C.el(side, "b", "", q.question);
        }, function (side) { F.rich(C.el(side, "p", "lc-strong"), whole(q)); });
      });
    }
    function all(box) {
      hints = {};
      if (lesson.back && player && (asked.length || models.length)) lesson.playRow(box);
      if (!lesson.ended()) F.halfway(box, lesson, full ? "As on a call: the questions, the notes and the strong answers come at the end." : "");
      if (!lesson.back || !at) hello(box);
      if (full) questions.forEach(function (q, i) { pair(box, i, q.question, whole(q), ""); });
      else {
        if (!lesson.back) earlier(box);
        F.pair(box, function (side) {
          lead(side, here);
          C.el(side, "b", "", here.question);
        }, function (side) {
          if (here.aim) F.small(side, who.name + " wants to know: " + here.aim);
          pictures(side, here.figure);
        });
        here.parts.forEach(function (part, i) { pair(box, i, part.label, part.say, part.why); });
        if (lesson.back) after(box);
      }
    }
    function hello(box) {
      F.pair(box, function (side) { C.el(side, "b", "", who.name); }, function (side) { C.el(side, "p", "lc-strong", talk.opening.join(" ")); });
    }
    /* Under the answer, once the card is turned: its picture, what may come next, what came before. */
    function after(box) {
      if (here.after || here.follow.length) {
        F.pair(box, function (side) {
          if (!here.follow.length) return;
          C.el(side, "p", "lc-label", who.name + " may ask next");
          var list = C.el(side, "ul", "lc-follow");
          here.follow.forEach(function (text) { C.el(list, "li", "", text); });
        }, function (side) { pictures(side, here.after); });
      }
      if (!at) return;
      C.el(C.el(box, "div", "lc-pairs lc-before-this"), "p", "lc-label", "What was said before");
      hello(box);
      earlier(box);
    }

    function taken(draw) {
      return function (box, now) {
        table.use(lesson = now);
        draw(box);
      };
    }
    var card = window.omniaCard && window.omniaCard.card_id;
    lesson = C.start({
      root: root, id: (card ? "card:" + card : "note:" + raw("id")) + ":" + o.card, look: cfg.LOOK, inOrder: true, boxed: true, quiet: full,
      wholeName: full ? "Every question with a strong answer" : "The question and a strong answer",
      readSeconds: table.seconds(cfg.READ_SECONDS), questionSeconds: cfg.AUTO_QUESTION_SECONDS, answerSeconds: cfg.AUTO_ANSWER_SECONDS,
      ideas: ideas, given: F.given, tabs: "",
      draw: {opening: taken(start), stage: taken(stage), whole: taken(all), peek: peek, soon: table.soon, aside: function () { conversation(true); },
        score: taken(function (parent) {
          F.score(parent, lesson, function (i) { return full ? "question " + (i + 1) : here.parts[i].label; }, full ? "question" : "part");
        }),
        turn: function (state) {
          tiles.you.classList.toggle("lc-lit", !!(state.hearing || state.speaking));
          if (turn) turn(state);
        }},
      player: player
    });
    A.replayWith(function () { lesson.replay(); });
    if (window.LessonStudy) window.LessonStudy.attach(lesson, root);
    return lesson;
  };
  return I;
})();
