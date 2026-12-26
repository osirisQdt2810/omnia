/* Answers in the learner's own words, on a lesson card (LessonCard, before it): what one comes to
   with no Omnia, the ticks, the teacher's note and the turn to speak. Written in
   docs/samples/shared/lesson/free/free.js: edit it there. No key marks such an answer: it is
   ticked for a few things a good one does, by a teacher's note (an AI model, with Omnia) or by the
   learner, who may change every tick. All of them is Good, half or more is Hard, fewer is Again.
   Better words are between ** **, key phrases between [[ ]]. */
window.LessonFree = (function () {
  var C = window.LessonCard, F = {};
  var SIGN = {g: "\u2713", h: "\u25d0", a: "\u2717", o: "\u25cb"};
  var GRADE = {g: "Good", h: "Hard", a: "Again", o: "not graded yet"};
  var MIC = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15a4 4 0 0 0 4-4V6a4 4 0 0 0-8 0v5a4 4 0 0 0 4 4z"/>' +
    '<path d="M5 11a7 7 0 0 0 14 0h-2a5 5 0 0 1-10 0H5zm6 7h2v4h-2z"/></svg>';

  function graded(share, good, hard) { return share >= good ? "Good" : share >= hard ? "Hard" : "Again"; }
  function met(ticks) { return ticks.filter(Boolean).length; }
  /* What an answer comes to on the page itself (LessonCard's given): aloud: said with nobody
     listening; ticks: the learner's, once they set one; short: too short to be Good. */
  F.given = function (idea, text, aloud, ticks, short) {
    if (ticks) {
      var grade = graded(met(ticks) / ticks.length, 0.8, 0.5);
      if (short && grade === "Good") grade = "Hard";
      return {free: true, own: true, ticks: ticks, grade: grade, right: grade === "Good"};
    }
    if (aloud || idea.free && text) return {free: true, own: true, ticks: [], grade: "", right: false};
    if (idea.free) {
      return {free: true, own: false, ticks: idea.checks.map(function () { return false; }), grade: "Again", right: false};
    }
    var said = C.compare(idea.answer, text), share = said.of ? said.got / said.of : 0;
    return {free: false, percent: Math.round(share * 100), grade: graded(share, 0.9, 0.7), right: share >= 0.9};
  };
  F.MIC = MIC;
  F.clock = function (s) { return Math.floor(s / 60) + ":" + ("0" + Math.floor(s) % 60).slice(-2); };
  F.small = function (parent, text, cls) { return C.el(parent, "p", "lc-small" + (cls ? " " + cls : ""), text); };
  /* Text with [[key phrases]] marked and **new words** strong. */
  F.rich = function (parent, text) {
    String(text).split(/(\[\[.*?\]\]|\*\*.*?\*\*)/).forEach(function (part) {
      var strong = /^\*\*/.test(part), key = /^\[\[/.test(part);
      if (strong || key) C.el(parent, strong ? "strong" : "mark", "", part.slice(2, -2));
      else if (part) parent.appendChild(document.createTextNode(part));
    });
    return parent;
  };
  /* A mark's sign, always with a word for who cannot see it. */
  F.sign = function (parent, tone) {
    var node = C.el(parent, "span", "lc-sign lc-t-" + tone, SIGN[tone]);
    node.setAttribute("role", "img");
    node.setAttribute("aria-label", GRADE[tone]);
    return node;
  };
  /* The verdict on mark m; words: {g, h, a, none, pending} in place of the usual, those that
     differ; more: after the grade. */
  F.verdict = function (parent, m, words, more) {
    var tone = C.tone(m), p = C.el(parent, "p", "lc-outcome"), none = !m.text && !m.own;
    p.setAttribute("aria-live", "polite");
    C.el(p, "b", "lc-t-" + tone, SIGN[tone] + " " + (m.pending ? words && words.pending || "Heard" : none ? words && words.none || "No answer" :
      tone === "o" ? (m.expired && !m.text ? "Time is up. If you said it, tick what it did" : "Compare, then tick what yours does") :
        words && words[tone] || {g: "Good answer", h: "Nearly there", a: "Not yet"}[tone]));
    var ticks = m.ticks || [];
    C.el(p, "small", "", m.pending ? "Your teacher is reading it" : tone === "o" ? "" : GRADE[tone] +
      (more ? " \u00b7 " + more : ticks.length && !none ? " \u00b7 " + met(ticks) + " of " + ticks.length : ""));
  };
  /* What the learner said, in quotes, or wrote (as it stands, line by line). */
  F.mine = function (parent, m, wrote) {
    if (m.text) C.el(parent, "p", "lc-mine" + (wrote ? " lc-lines" : ""), wrote ? m.text : "\u201c" + m.text + "\u201d");
    else if (m.own && !m.expired) F.small(parent, "You said it aloud.");
  };
  /* The checks of idea i, each a tick the learner may change, on either side. */
  F.checks = function (parent, i, lesson) {
    var idea = lesson.ideas[i], m = lesson.mark(i), box = C.el(parent, "div", "lc-checks");
    var set = (m.ticks || []).length > 0, ticks = idea.checks.map(function (_, k) { return !!(m.ticks || [])[k]; });
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", "What the answer does: press one to change it");
    idea.checks.forEach(function (check, k) {
      var b = C.button(box, "lc-check" + (ticks[k] ? " lc-met" : ""), "", function () {
        lesson.tick(i, ticks.map(function (on, at) { return at === k ? !on : on; }));
      });
      C.el(b, "span", "lc-sign lc-t-" + (ticks[k] ? "g" : set ? "a" : "o"), ticks[k] ? SIGN.g : set ? SIGN.a : SIGN.o);
      b.appendChild(document.createTextNode(check));
      b.setAttribute("aria-pressed", String(ticks[k]));
    });
  };
  /* Why the learner is to tick answer m, by what is missing; "": they are not. */
  F.why = function (lesson, m) {
    if (!m || !m.own || (m.ticks || []).length) return "";
    if (!lesson.omnia()) return "Tick each thing your answer does.";
    if (!lesson.teacher()) {
      return "Tick each thing your answer does. A teacher\u2019s note does it for you once Omnia has an AI model: Tools \u2192 Omnia \u2192 AI settings.";
    }
    if (m.note && m.note.error) return m.note.fix ? "The ticks are yours this time." : "No note this time. Tick it yourself.";
    return m.text ? "Tick each thing your answer does." : lesson.voice() ? "The microphone heard no words, so tick it yourself." :
      "Nobody heard it, so tick it yourself. With Voice on, your teacher hears it.";
  };
  /* The teacher's note on m: what was good, the one thing to fix, the learner's answer said
     better. more: attempt, with no answer, what to say next time; brief: what to change alone. */
  F.note = function (parent, m, lesson, more) {
    var note = m.note || {}, rows = [["Good", !more.brief && note.good], ["Fix", note.fix], ["Better", note.better]];
    if (!m.text && !m.own) rows = [["Try", more.attempt]];
    rows = rows.filter(function (row) { return row[1]; });
    if (rows.length) {
      var list = C.el(parent, "dl", "lc-note");
      rows.forEach(function (row) {
        C.el(list, "dt", "", row[0]);
        F.rich(C.el(list, "dd", row[0] === "Better" ? "lc-better" : ""), row[1]);
        if (row[0] === "Fix") (note.more || []).forEach(function (words) { F.rich(C.el(list, "dd", "lc-more"), words); });
      });
    }
    var why = m.pending ? "The note comes in a few seconds. Read the model answer meanwhile." : more.brief ? "" : F.why(lesson, m);
    if (why) F.small(parent, why);
  };
  /* The whole lesson looked at before its end: what is still open is not shown, and the way back. */
  F.halfway = function (parent, lesson, words) {
    var top = C.el(parent, "div", "lc-pairs");
    F.small(top, words || "What you have not answered yet stays hidden.");
    C.button(top, "lc-fullb", "Back", function () {
      lesson.open(Math.max(0, lesson.ideas.findIndex(function (_, i) { return !lesson.done(i); })));
    });
  };
  /* The whole lesson, answer by answer: a row of two, the learner's side and the better one. */
  F.pair = function (parent, first, second) {
    var row = C.el(parent, "div", "lc-pairs");
    first(C.el(row, "div"));
    second(C.el(row, "div"));
  };
  /* There, under the learner's own words on idea i: what they do, ticked, and what to change in
     them. hints: {} for each drawing: why the learner is to tick is said once. */
  F.under = function (parent, i, lesson, hints) {
    var m = lesson.mark(i);
    if (!m || !m.free || !m.text && !m.own) return;
    if (!(m.ticks || []).length && !m.pending) {
      F.small(parent, hints.said ? "Tick this one too." : F.why(lesson, m));
      hints.said = true;
    }
    if (!m.pending) F.checks(parent, i, lesson);
    F.note(parent, m, lesson, {brief: true});
  };
  /* A strong answer, its key phrases marked, and why it is better; hear: plays it. */
  F.model = function (parent, label, text, why, hear) {
    var box = C.el(parent, "div", "lc-model"), head = C.el(box, "p", "lc-label", label + " ");
    if (hear) C.button(head, "lc-hear", "\u25b6 Hear it", hear).setAttribute("data-aud", "model");
    F.rich(C.el(box, "p", "lc-strong"), text);
    if (why) F.small(box, "Why it is better: " + why);
  };
  /* The words of key that were said, the others marked as lost. */
  F.words = function (parent, key, said) {
    var p = C.el(parent, "p", "lc-strong");
    C.compare(key, said).words.forEach(function (w) {
      C.el(p, "span", w.got ? "lc-got" : "lc-lost", w.text);
      if (!/-$/.test(w.text)) p.appendChild(document.createTextNode(" "));
    });
  };
  /* The microphone and how long the answer is: goal [from, to] seconds is a good length (none: it
     has no length to keep to). */
  function live(parent, goal) {
    var row = C.el(parent, "div", "lc-live"), mic = C.el(row, "span", "lc-micro"), side = C.el(row, "div", "lc-meter");
    mic.innerHTML = MIC;
    var head = C.el(side, "div", "lc-meter-head"), word = C.el(head, "span"), time = C.el(head, "span");
    var track = goal ? C.el(side, "div", "lc-length") : null, top = goal ? goal[1] * 1.35 : 0, bar = null;
    word.setAttribute("aria-live", "polite");
    if (goal) {
      var good = C.el(track, "s");
      bar = C.el(track, "i");
      good.style.left = goal[0] / top * 100 + "%";
      good.style.width = (goal[1] - goal[0]) / top * 100 + "%";
    }
    return {row: row, mic: mic, show: function (now, secs) {
      word.textContent = now.checking ? "Checking" : !now.speaking ? "Listening. Take a moment, then speak" :
        !goal ? "Listening" : secs < goal[0] ? "Listening. Say a little more" : secs <= goal[1] ? "Listening. Good length" :
          "Listening. Bring it to an end";
      time.textContent = F.clock(secs);
      if (bar) bar.style.width = Math.min(100, secs / top * 100) + "%";
    }};
  }
  /* The clock of an answer starts with its first word (now.speaking) and stops with its last.
     The learner's turn in parent: the box to type in (or, with none, words that say to speak) with
     Check beside it, and in its place the microphone while it hears. Returns turn(now), which
     LessonCard's drawing is told at every change. o: {typed, goal, prompt}, and for an answer that is
     written hint, what an empty box says, and start, the words it opens with. */
  F.turn = function (parent, lesson, o) {
    var box = C.el(parent, "div", "lc-turn"), row, prompt = null;
    if (o.typed) {
      row = lesson.box(box, o.hint || "Type your answer, or say it aloud and press Check", true, o.start);
    } else {
      row = C.el(box, "div", "lc-ask");
      prompt = C.el(row, "b", "lc-prompt");
      C.button(row, "lc-go", "Check", lesson.press);
    }
    var meter = live(box, o.goal), tip = F.small(box, "", "lc-tip"), from = 0, secs = 0, spoke = false, now = {}, heard = false;
    var typed = o.typed ? box.querySelector(".lc-field") : null, go = box.querySelector(".lc-go");
    function tick() {
      if (!box.isConnected || !(now.hearing || now.speaking || now.checking)) return;
      show();
      setTimeout(tick, 250);
    }
    function show() {
      if (now.speaking) secs = (Date.now() - from) / 1000;
      else if (!now.checking) secs = 0;
      meter.show(now, secs);
    }
    /* Check does nothing before the question is over, unless something is typed. */
    function ready() { go.disabled = !now.asked && !(typed && C.clean(typed.value)); }
    if (typed) typed.addEventListener("input", ready);
    return function (next) {
      var was = now.hearing || now.speaking || now.checking, on = next.hearing || next.speaking || next.checking;
      now = next;
      if (now.speaking && !spoke) from = Date.now();
      spoke = !!now.speaking;
      heard = heard || on;
      box.classList.toggle("lc-hears", !!on);
      meter.mic.classList.toggle("lc-on", !!on && !now.checking);
      if (prompt) prompt.textContent = now.playing || !now.asked ? "Listen first" : o.prompt;
      ready();
      tip.textContent = on || !now.asked || !now.voice || !heard ? "" :
        "The microphone is closed. " + (o.hint || lesson.written ? "Type your answer." : o.typed ? "Type your answer, or say it aloud and press Check." : "Say it aloud, then press Check.");
      if (on && !was) tick();
      else if (on) show();
    };
  };
  /* Under the box of an answer in one's own words (LessonCard's boxed): that it was said aloud with
     nobody listening, or that it is not known. A guess teaches nothing: not knowing is an answer
     too. Returns what turn(now) is told: with Voice on it is heard, so nobody has to say so. */
  F.instead = function (parent, lesson) {
    var row = C.el(parent, "div", "lc-instead"), aloud = C.button(row, "lc-unsure", "I said it aloud", function () {
      /* Words in the box are the answer: they are never thrown away for it. */
      if (lesson.begun(lesson.index())) lesson.press();
      else lesson.aloud();
    });
    F.unsure(row, lesson);
    return function (now) { aloud.classList.toggle("lc-hide", now.voice); };
  };
  /* key: its key is shown; with a box on screen a 0 is typed there. */
  F.unsure = function (parent, lesson, key) {
    var b = C.button(parent, "lc-unsure", "", function () { lesson.pick(null); });
    if (key) C.el(b, "kbd", "", key);
    C.el(b, "span", "", "I don\u2019t know");
  };
  /* The score line: the result first, then how many answers came to what. names(i) is what
     idea i is called, what the results are of. As Omnia grades the card: the lowest one decides,
     one not answered is Again beside any other, and one not ticked leaves it to the learner while
     none is Again: it may be the lowest. Graded another way (lesson.result().by), Omnia says the
     grade, and one not ticked always leaves it to the learner. */
  F.score = function (parent, lesson, names, what) {
    var marks = lesson.ideas.map(function (_, i) { return lesson.mark(i); }), read = marks.some(function (m) { return m && m.pending; });
    var tones = marks.map(C.tone);
    function count(tone) { return tones.filter(function (t) { return t === tone; }).length; }
    var some = count("g") + count("h") + count("a"), graded = !lesson.omnia() || marks.some(function (m) { return m && m.grade; });
    var low = count("a") || count("") && some ? "a" : count("o") ? "o" : count("h") ? "h" : "g";
    var told = lesson.result(), other = {average: "The average of the " + what + "s", share: "The share of " + what + "s right"}[told.by];
    if (other) low = count("o") ? "o" : "";
    C.el(parent, "b", "", low === "o" ? "Not graded yet:" : (other ? told.grade || "Not graded" : GRADE[low]) + ":");
    C.el(parent, "span", "", [["a", "not yet"], ["h", "nearly there"], ["o", read ? "with your teacher" : "to tick"], ["", "not answered"], ["g", "good"]].map(function (pair) {
      var those = tones.map(function (t, i) { return t === pair[0] ? names(i) : ""; }).filter(Boolean);
      return !those.length ? "" : those.length + " " + pair[1] +
        (pair[0] === "g" || those.length === tones.length ? "" : " (" + those.join(", ") + ")");
    }).filter(Boolean).join(" \u00b7 "));
    C.el(parent, "small", "", low === "o" ? read ? "The note is on its way" : "Tick " + (count("o") > 1 ? "them" : "it") + ", or press a button yourself" :
      !C.live() ? "Press " + GRADE[low] : !graded || other && !told.grade ? "You press the button" : other ? other + " grades the card" : tones.length > 1 ? "The lowest " + what + " grades the card" : "");
  };
  return F;
})();
