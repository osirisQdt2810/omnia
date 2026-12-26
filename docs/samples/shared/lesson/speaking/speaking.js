/* A speaking lesson across the examiner's desk, drawn as Ask, Shadow or Talk. Written in
   docs/samples/shared/lesson/speaking/speaking.js: edit it there. It uses the kit (IELTSKit), the
   player (IELTSAudio), LessonCard, LessonFree and LessonStudy, which come before it.
   The examiner (in Shadow the teacher) opens the lesson, a short silence follows, then the first
   question; the play control or Enter skips to it. Ask: each question or point, with the shape of
   an answer and phrases, then what the teacher says. Shadow: a strong answer to say the same way.
   Talk: Parts 1 and 3 as in the test, the questions heard only and all notes at the end; Part 2 on
   the test's own clocks, one minute to prepare and two to talk.
   Fields: Ideas: "## label | question", then link: (said before it), phrase: a || b, notes:, say: (a
   strong answer, its key phrases between [[ ]]), why:, check: (in place of the part's own), vi:.
   Opening: "## <card name>", then one sentence a line. Cue: the card || its points. Opening audio
   has one clip a sentence, the question and model audio one clip an idea, in order. */
window.SpeakingLesson = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, C = window.LessonCard, F = window.LessonFree;
  var KEYS = ["link", "phrase", "notes", "say", "why", "check", "vi"];
  var CHECKS = {
    1: ["Answers the question first", "Adds a reason or a detail", "Two full sentences or more"],
    2: ["Covers this point", "A detail we can picture", "Leads on to the next point"],
    3: ["Gives a clear view", "Explains why", "Gives an example"]
  };
  var SHADOW_CHECKS = ["Every word was there", "The same words were stressed", "The same pauses"];
  var SHAPE = {
    1: ["Answer", "Reason or detail"],
    2: ["The point", "A detail to picture", "A link to the next"],
    3: ["Your view", "Why", "An example"]
  };
  var TEST = [["Part 1", "Questions about you", "4 to 5 minutes"],
    ["Part 2", "Your talk from a card", "1 minute to prepare, 2 to talk"], ["Part 3", "A discussion", "4 to 5 minutes"]];
  var TODO = {
    ask: {
      1: ["Listen to the question.", "Answer aloud. The phrases on the card can help you.",
        "Read the teacher\u2019s note, then take the next question."],
      2: ["Read the whole card first.", "Say one point at a time, about 25 seconds.",
        "Read the teacher\u2019s note, then say the next point."],
      3: ["Listen to the question.", "Give a view, say why, then an example.",
        "Read the teacher\u2019s note, then take the next question."]
    },
    shadow: ["Listen to the question and its answer.", "Say the answer aloud while you read it.",
      "See which words were lost, then go on."],
    talk: {
      1: ["Listen: the question is not written down.", "Answer aloud, two to four sentences.",
        "The next question follows. All the notes come at the end."],
      2: ["Prepare for one minute: a word or two for each point.",
        "Talk until the examiner stops you at two minutes.", "See which points you covered."],
      3: ["Listen: the question is not written down.", "Answer aloud: a view, why, an example.",
        "The next question follows. All the notes come at the end."]
    }
  };
  var S = {};

  /* The note as this card reads it, and what is missing from it. o: as start's. */
  S.read = function (o) {
    var found = C.parse(document.getElementById("ie-d-ideas"), KEYS), problems = [];
    var cue = K.parts(K.raw("cue")), opening = [], before = 0, mine = null;
    C.parse(document.getElementById("ie-d-opening"), []).ideas.forEach(function (block) {
      var lines = block.lines.map(function (line) { return line.text; });
      if (C.fold(block.label) === C.fold(o.card)) {
        mine = before;
        opening = lines;
      }
      before += lines.length;
    });
    var ideas = found.ideas.map(function (block, i) {
      function one(name) { return (block.values[name] || [])[0] || ""; }
      return {at: i, label: block.label || String(i + 1), question: block.rest || block.label, link: one("link"),
        phrases: C.parts((block.values.phrase || []).join(" || ")), notes: one("notes"), say: one("say"),
        why: one("why"), vi: one("vi"), checks: block.values.check || []};
    });
    if (!ideas.length) problems.push("No ideas: each starts with ## label | question");
    ideas.forEach(function (idea) {
      if (!idea.say) problems.push("\u201c" + idea.label + "\u201d has no say: line, the strong answer");
    });
    [["title", "Title"], ["context", "Context"]].forEach(function (pair) {
      if (!K.raw(pair[0])) problems.push("The " + pair[1] + " field is empty: it tells what this lesson is");
    });
    if (!opening.length) problems.push("The Opening field has no \u201c## " + o.card + "\u201d: what is said first");
    if (o.part === 2 && cue.length < 2) problems.push("The Cue field needs the card and its points: a || b || c");
    return {ideas: ideas.slice(0, 20), cue: cue[0] || "", points: cue.slice(1), opening: opening, first: mine || 0, problems: problems};
  };

  /* o: exercise ("ask", "shadow" or "talk"), part (1 to 3), card (its name) and its settings, cfg. */
  S.start = function (o) {
    var root = document.getElementById("lc");
    if (!root || !K || !A || !C || !F) return null;
    var cfg = o.cfg, shadow = o.exercise === "shadow", quiet = o.exercise === "talk" && o.part !== 2;
    var talk = o.exercise === "talk" && o.part === 2, note = S.read(o), title = K.raw("title");
    var opened = A.clips("opening"), asked = A.clips("question"), models = A.clips("model"), problems = note.problems;
    var missing = [[opened.length, "opening"], [talk || asked.length, "question"], [models.length, "model"]]
      .filter(function (pair) { return !pair[0]; }).map(function (pair) { return pair[1]; });
    if (missing.length && note.ideas.length) problems.push("No audio yet (" + missing.join(", ") + "): make it with Smart Notes.");
    var words = opened.slice(note.first, note.first + note.opening.length);
    problems.forEach(function (text) { C.el(root.querySelector(".lc-problems"), "p", "", text); });
    A.aiVoice(document.getElementById("ie-ai"), opened.concat(asked, models));
    if (!note.ideas.length) return null;
    var who = shadow ? "Your teacher" : "The examiner", unit = shadow ? "answer" : o.part === 2 ? "point" : "question";
    var lesson = null, turn = null, left = null, soon = null, spans = [], clocks = null, heard = {}, hinted = false;

    function role() { return "IELTS Speaking Part " + o.part + (talk ? ", the whole talk" : ", one " + (o.part === 2 ? "point of the talk" : "answer")); }
    function asks(idea) { return o.part === 2 ? note.cue + ". This point: " + idea.label + ". " + idea.question : idea.question; }
    var ideas = talk ? [{label: title, free: true, question: note.cue + ": " + note.points.join("; "), role: role(),
      checks: note.points, context: title}] : note.ideas.map(function (idea) {
      return {label: idea.label, question: asks(idea), role: role(), context: [title, idea.question].concat(idea.phrases).join(". "),
        answer: shadow ? C.plain(idea.say) : "", words: shadow, loose: shadow, free: !shadow,
        checks: shadow ? SHADOW_CHECKS : idea.checks.length ? idea.checks : CHECKS[o.part]};
    });

    /* --- what is played, one thing after another: a clip, or a silence ------------------------ */
    var media = document.getElementById("dynPlayer"), run = 0, now = null, playing = null, broken = {}, told = !words.length;
    function clip(list, i, name, intro) { return list[i] ? [{clip: list[i], who: name, idea: i, intro: intro}] : []; }
    function list(i, how) {
      if (how === "all") {
        if (quiet && !lesson.ended()) return [];
        return [].concat.apply([], note.ideas.map(function (_, k) {
          return talk || !lesson.back && !lesson.done(k) ? [] : clip(asked, k, "The examiner").concat(clip(models, k, "A strong answer"));
        }));
      }
      if (how === "model") return clip(models, i, "A strong answer");
      if (how === "again" && !talk) return lesson.done(i) || shadow ? clip(models, i, "A strong answer") : clip(asked, i, "The examiner");
      var first = i || told ? [] : words.map(function (one, line) { return {clip: one, who: who, intro: true, line: line}; });
      if (first.length) first.push({wait: cfg.OPENING_PAUSE_SECONDS, who: who, intro: true, line: words.length});
      return first.concat(talk ? [] : clip(asked, i, "The examiner"), shadow ? clip(models, i, "A strong answer") : []);
    }
    function quietly() {
      run += 1;
      if (now) clearTimeout(now.timer);
      if (playing) playing.stop();
      playing = now = null;
      line(-1);
      if (lesson) lesson.introducing(false);
    }
    function play(acts, done) {
      quietly();
      var mine = run;
      (function next(at) {
        if (mine !== run) return;
        var act = acts[at];
        if (!act) {
          quietly();
          done();
          return;
        }
        now = {act: act, at: at, of: acts.length, skip: function () {
          told = true;
          play(acts.filter(function (one) { return !one.intro; }), done);
        }};
        if (!act.intro) told = true;
        lesson.introducing(!!act.intro);
        if (act.intro) line(act.line);
        if (act.idea !== undefined && acts.length > 2) lesson.reached(act.idea);
        if (act.wait) wait(act.wait, function () { next(at + 1); });
        else {
          follow();
          playing = A.play([act.clip], {
            failed: function () {
              if (broken[act.clip.file]) return;
              broken[act.clip.file] = true;
              C.el(root.querySelector(".lc-problems"), "p", "", "This audio cannot be played: " + act.clip.file);
            },
            done: function () { next(at + 1); }
          });
        }
      })(0);
    }
    /* A silence, its seconds counted down where the first question is announced. */
    function wait(seconds, done) {
      var mine = now;
      mine.wait = function (n) {
        lesson.sounding();
        say(n);
        lesson.progress(1, who);
        mine.timer = setTimeout(function () { if (n > 1) mine.wait(n - 1); else done(); }, 1000);
        mine.left = n;
      };
      mine.wait(seconds);
    }
    function say(n) {
      if (soon) soon.textContent = (talk ? "Your minute starts" : "First " + unit) + " in " + n;
    }
    /* The sentence being said, in the words on the card. */
    function line(at) {
      spans.forEach(function (span, i) {
        span.classList.toggle("lc-saying", i === at);
        span.classList.toggle("lc-after", at >= 0 && i > at);
      });
    }
    function follow() {
      if (!now || !now.act.clip) return;
      var one = now.act.clip, from = one.start || 0, long = (one.end === null ? media.duration : one.end) - from;
      var share = long > 0 ? Math.max(0, Math.min(1, ((media.currentTime || 0) - from) / long)) : 0;
      var of = now.act.intro ? words.length : now.of, at = now.act.intro ? now.act.line : now.at;
      lesson.progress((at + share) / of, now.act.who);
    }
    if (media) {
      media.addEventListener("playing", function () { if (now && now.act.clip) lesson.sounding(); });
      media.addEventListener("timeupdate", follow);
    }
    var player = !words.length && !asked.length && !models.length ? null : {
      play: function (i, done, how) { play(list(i, how), done); },
      skip: function () { if (now) now.skip(); },
      stop: quietly,
      pause: function () {
        if (now && now.timer) clearTimeout(now.timer);
        else if (media) media.pause();
      },
      resume: function () {
        if (now && now.timer) now.wait(now.left);
        else if (now && media) {
          var going = media.play();
          if (going && going.catch) going.catch(function () { /* the next press plays it */ });
        }
      }
    };

    /* --- the desk, at the left ----------------------------------------------------------------- */
    function desk() {
      C.clear(left);
      if (o.part === 2) cueCard();
      else booklet();
      C.button(left, "lc-fullb", {1: "Full conversation", 2: "Full talk", 3: "Full discussion"}[o.part], lesson.whole);
    }
    function booklet() {
      var box = C.el(left, "div", "lc-paper"), rows = C.el(C.el(box, "h2", "", title) && box, "ol", "lc-asked");
      note.ideas.forEach(function (idea, i) {
        var m = lesson.mark(i), here = i === lesson.index(), row = C.el(rows, "li", here ? "lc-now" : m ? "" : "lc-wait");
        if (!m && !here && !lesson.back) {
          row.textContent = "Question " + (i + 1);
          return;
        }
        var b = C.button(row, "lc-row", "", function () { lesson.open(i); }), hidden = quiet && !lesson.ended();
        if (m && !hidden) F.sign(b, C.tone(m));
        C.el(b, "b", "", hidden ? "Question " + (i + 1) + (m ? ": answered" : ": listen") : idea.question);
        if (m && !hidden && !shadow) C.el(b, "span", "lc-brief", m.text || (m.own ? "Said aloud" : "No answer"));
        lesson.hint(b, function (box) { peek(box, i); });
      });
    }
    function cueCard() {
      var box = C.el(left, "div", "lc-paper lc-cue");
      C.el(box, "h2", "", note.cue || title);
      C.el(box, "p", "", "You should say:");
      var rows = C.el(box, "ul"), begun = root.classList.contains("lc-begun");
      note.points.forEach(function (point, i) {
        var m = talk ? null : lesson.mark(i), row = C.el(rows, "li", !talk && begun && i === lesson.index() ? "lc-now" : "");
        var ticks = talk && lesson.mark(0) && lesson.mark(0).ticks || [];
        if (m) F.sign(row, C.tone(m));
        else if (ticks.length) F.sign(row, ticks[i] ? "g" : "a");
        else C.el(row, "span", "lc-dot", "\u2022");
        if (!m) C.el(row, "span", "", point);
        else {
          var b = C.button(row, "lc-row", point, function () { lesson.open(i); });
          lesson.hint(b, function (box) { peek(box, i); });
        }
      });
    }
    function peek(box, i) {
      if (!lesson.done(i) || quiet && !lesson.ended()) {
        C.el(box, "p", "", quiet ? "The answers come at the end." : "Answer it first.");
        return;
      }
      F.rich(C.el(box, "p", ""), note.ideas[i].say);
      if (note.ideas[i].vi) C.el(box, "p", "lc-vi", note.ideas[i].vi).setAttribute("lang", "vi");
    }

    /* --- your turn, at the right ----------------------------------------------------------------- */
    function sides(box) {
      left = C.el(box, "div", "lc-left-side");
      return C.el(box, "div", "lc-right-side");
    }
    function opening(box) {
      var side = sides(box);
      if (o.part === 2) cueCard();
      else {
        var paper = C.el(left, "div", "lc-paper"), rows = C.el(C.el(paper, "h2", "", "Where you are in the test") && paper, "ol", "lc-where");
        TEST.forEach(function (part, i) {
          var row = C.el(rows, "li", i + 1 === o.part ? "lc-now" : "");
          C.el(row, "b", "", part[0]);
          C.el(row, "span", "", part[1]);
          C.el(row, "small", "", part[2]);
        });
      }
      if (words.length) lesson.playRow(side);
      else C.el(side, "p", "lc-label", who);
      var said = C.el(side, "p", "lc-said");
      spans = note.opening.map(function (text) {
        var span = C.el(said, "span", "", text);
        said.appendChild(document.createTextNode(" "));
        return span;
      });
      var steps = C.el(side, "ol", "lc-todo"), todo = TODO[o.exercise];
      (todo[o.part] && !shadow ? todo[o.part] : todo).forEach(function (text) { C.el(steps, "li", "", text); });
      soon = C.el(side, "p", "lc-soon", "\u00a0");
    }
    function heading(side, i, extra) {
      C.el(side, "p", "lc-label", unit.charAt(0).toUpperCase() + unit.slice(1) + " " + (i + 1) + " of " + note.ideas.length + (extra || ""));
    }
    function stage(box) {
      var side = sides(box), i = lesson.index(), idea = note.ideas[i];
      spans = [];
      soon = turn = null;
      desk();
      if (talk) clocks.draw(side);
      else if (!lesson.done(i)) ask(side, i, idea);
      else if (quiet && !lesson.ended()) later(side, i);
      else shown(side, i, idea);
    }
    function ask(side, i, idea) {
      heading(side, i, o.part === 2 ? "" : " \u00b7 " + title);
      if (shadow) C.el(side, "p", "lc-question", idea.question);
      if (player) lesson.playRow(side);
      if (shadow) {
        var model = C.el(side, "p", "lc-strong lc-model-text");
        if (heard[i] || !models[i]) F.rich(model, idea.say);
        else C.blur(model, idea.say);
      } else {
        if (idea.link && i) C.el(side, "p", "lc-link", "\u201c" + idea.link + "\u201d");
        var question = C.el(side, "p", "lc-question", quiet && asked[i] ? "Listen to the question" : idea.question);
        if (quiet) F.small(side, "As in the test, the question is not written down. The round button plays it again.");
        else help(side, idea);
      }
      var show = F.turn(side, lesson, {typed: !shadow, goal: cfg.GOOD_SECONDS, prompt: "Now you: say it aloud"});
      turn = function (state) {
        if (quiet && asked[i] && !state.playing && state.asked) question.textContent = "Your turn to answer";
        /* Listened to first, read while it is said. */
        if (shadow && state.asked && !heard[i]) {
          heard[i] = true;
          F.rich(C.clear(model), idea.say);
        }
        root.classList.toggle("lc-hearing", !!(state.hearing || state.speaking));
        show(state);
      };
    }
    function help(side, idea) {
      var shape = C.el(side, "p", "lc-shape");
      SHAPE[o.part].forEach(function (step, k) {
        if (k) C.el(shape, "i", "", " then ");
        C.el(shape, "b", "", step);
      });
      if (idea.phrases.length) {
        var p = C.el(side, "p", "lc-phrases");
        C.el(p, "span", "lc-small", "Phrases to try: ");
        idea.phrases.forEach(function (phrase) { C.el(p, "em", "", phrase); });
      }
      if (idea.notes) F.small(side, "Notes to speak from: " + idea.notes);
    }
    /* An answered question of Talk: nothing of it is said before the end. */
    function later(side, i) {
      heading(side, i);
      C.el(side, "p", "lc-question", "Answered");
      var p = F.small(side, "The notes and the model answers come at the end.");
      if (lesson.ideas.some(function (_, k) { return !lesson.done(k); })) lesson.next(side);
      turn = function (state) {
        root.classList.remove("lc-hearing");
        if (state.closing) p.textContent = "Your teacher is reading your answers.";
      };
    }
    function shown(side, i, idea) {
      var m = lesson.mark(i) || {free: !shadow, ticks: [], text: ""}, got = shadow && m.text ? C.compare(C.plain(idea.say), m.text) : null;
      heading(side, i, o.part === 2 ? " \u00b7 " + idea.label : "");
      if (o.part !== 2) C.el(side, "p", "lc-small lc-of", idea.question);
      F.verdict(side, m, shadow ? {g: "Close to the model", h: "Nearly there", a: "Not yet"} : null, got && got.got + " of " + got.of + " words");
      if (shadow) {
        if (got) F.words(side, C.plain(idea.say), m.text);
        else F.rich(C.el(side, "p", "lc-strong"), idea.say);
        if (m.free) F.checks(side, i, lesson);
        F.note(side, got ? {text: m.text, note: {fix: got.got < got.of ?
          "The marked words were not heard. Say their last sounds, then join them to the next word." :
          "Nothing was lost. Next time, copy where the voice goes up."}} : m, lesson, {attempt: "Say it along with the voice first, then alone."});
        if (models[i]) C.button(side, "lc-hear", "\u25b6 Hear it again", lesson.replay).setAttribute("data-aud", "model");
      } else {
        F.mine(side, m);
        F.checks(side, i, lesson);
        F.note(side, m, lesson, {attempt: "Buy a second: \u201cThat\u2019s a good question. Let me think.\u201d" +
          (idea.phrases[0] ? " Then begin with \u201c" + idea.phrases[0] + "\u201d." : "")});
        F.model(side, "A model answer", idea.say, idea.why, models[i] ? lesson.replay : null);
      }
      lesson.next(C.el(side, "div", "lc-onward"));
      turn = function (state) {
        root.classList.remove("lc-hearing");
        var b = side.querySelector(".lc-wide");
        if (b && state.closing) b.textContent = "Waiting for the teacher\u2019s note";
      };
    }

    /* --- the whole lesson, the score above it ---------------------------------------------------- */
    function whole(box) {
      hinted = false;
      if (lesson.back && player && !talk && (asked.length || models.length)) lesson.playRow(box);
      if (!lesson.ended()) {
        var top = C.el(box, "div", "lc-pairs");
        F.small(top, quiet ? "As in the test: the questions, the notes and the strong answers come at the end." :
          "What you have not answered yet stays hidden.");
        C.button(top, "lc-fullb", "Back", function () {
          var open = note.ideas.findIndex(function (_, i) { return !lesson.done(talk ? 0 : i); });
          lesson.open(talk || open < 0 ? 0 : open);
        });
      }
      pair(box, function (at) { C.el(at, "b", "", who); }, function (at) { C.el(at, "p", "lc-strong", note.opening.join(" ")); });
      var whole = talk ? lesson.mark(0) : null;
      if (whole) {
        pair(box, function (at) { C.el(at, "b", "", "Your talk"); }, function (at) {
          F.mine(at, whole);
          if (lesson.kept.notes) F.small(at, "Your notes: " + lesson.kept.notes);
          said(at, 0, whole);
        });
      }
      note.ideas.forEach(function (idea, i) {
        var m = lesson.mark(talk ? 0 : i), tick = talk && m && (m.ticks || []).length ? {free: true, grade: m.ticks[i] ? "Good" : "Again"} : m;
        if (!m && !lesson.back || quiet && !lesson.ended()) {
          pair(box, function (at) {
            C.el(at, "b", "lc-small", unit.charAt(0).toUpperCase() + unit.slice(1) + " " + (i + 1));
            if (m) F.mine(at, m);
          }, function (at) { F.small(at, m ? "Answered" : "Not answered yet"); });
          return;
        }
        pair(box, function (at) {
          var b = C.button(at, "lc-row", "", function () { lesson.open(talk ? 0 : i); });
          if (m) F.sign(b, C.tone(tick));
          C.el(b, "b", "", o.part === 2 ? talk ? note.points[i] || idea.label : idea.label : idea.question);
          if (talk || !m) return;
          F.mine(at, m);
          if (!m.text && !m.own) F.small(at, "No answer");
          said(at, i, m);
        }, function (at) {
          C.el(at, "p", "lc-label", "A strong answer");
          if (shadow && m && m.text) F.words(at, C.plain(idea.say), m.text);
          else F.rich(C.el(at, "p", "lc-strong"), idea.say);
          if (idea.why) F.small(at, idea.why);
          if (idea.vi) lesson.hint(at, function (peek) { C.el(peek, "p", "lc-vi", idea.vi).setAttribute("lang", "vi"); });
        });
      });
    }
    /* Under the learner's own words: what they do, ticked, and what to change in them. */
    function said(at, i, m) {
      if (!m.free || !m.text && !m.own) return;
      if (!(m.ticks || []).length && !m.pending) {
        F.small(at, hinted ? "Tick this one too." : F.why(lesson, m));
        hinted = true;
      }
      if (!m.pending) F.checks(at, i, lesson);
      F.note(at, m, lesson, {brief: true});
    }
    function pair(box, first, second) {
      var row = C.el(box, "div", "lc-pairs");
      first(C.el(row, "div"));
      second(C.el(row, "div"));
    }
    function score(parent) {
      if (!talk) {
        F.score(parent, lesson, function (i) { return o.part === 2 ? note.ideas[i].label : unit + " " + (i + 1); }, unit);
        return;
      }
      var m = lesson.mark(0), got = (m.ticks || []).filter(Boolean).length, tone = C.tone(m);
      C.el(parent, "b", "", tone === "o" ? "Not graded yet:" : {g: "Good", h: "Hard", a: "Again"}[tone] + ":");
      C.el(parent, "span", "", (tone === "o" ? "tick the points you covered" : got + " of " + note.points.length + " points covered") +
        (lesson.kept.secs ? " \u00b7 " + F.clock(lesson.kept.secs) + " of " + F.clock(cfg.TALK_SECONDS) : ""));
      C.el(parent, "small", "", m.short ? "Under a minute is too short: Hard at most" : "");
    }

    if (talk) {
      clocks = window.SpeakingTalk.of({cfg: cfg, note: note, followUp: K.parts(K.raw("followups"))[0] || "", root: root,
        lesson: function () { return lesson; }});
    }
    function taken(draw) { return function (box, now) { lesson = now; draw(box); }; }
    var spoken = note.opening.join(" ").split(" ").length;
    lesson = C.start({
      root: root, id: K.key() + ":" + o.card, look: cfg.LOOK, inOrder: true, wholeName: "Every question with a strong answer", quiet: quiet, held: talk,
      short: function () { return !!clocks && clocks.short(); },
      readSeconds: words.length ? 0 : Math.max(cfg.READ_SECONDS, Math.round(spoken / 2.5)),
      questionSeconds: cfg.AUTO_QUESTION_SECONDS, answerSeconds: cfg.AUTO_ANSWER_SECONDS,
      ideas: ideas, given: F.given, tabs: "",
      draw: {opening: taken(opening), stage: taken(stage), whole: taken(whole), peek: peek, soon: say,
        score: taken(score), aside: desk, held: function () { clocks.start(); },
        pause: function (on) { if (clocks) clocks.pause(on); },
        turn: function (state) { if (clocks) clocks.turn(state); else if (turn) turn(state); }},
      player: player
    });
    A.replayWith(function () { if (!clocks || !clocks.running()) lesson.replay(); });
    if (window.LessonStudy) window.LessonStudy.attach(lesson, root);
    return lesson;
  };
  return S;
})();
