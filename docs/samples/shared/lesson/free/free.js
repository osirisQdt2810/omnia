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
     listening; ticks: the learner's, once they set one. */
  F.given = function (idea, text, aloud, ticks) {
    if (ticks) {
      var grade = graded(met(ticks) / ticks.length, 0.8, 0.5);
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
  /* The verdict on mark m; words: {g, h, a} in place of the usual; more: after the grade. */
  F.verdict = function (parent, m, words, more) {
    var tone = C.tone(m), p = C.el(parent, "p", "lc-outcome"), none = !m.text && !m.own;
    p.setAttribute("aria-live", "polite");
    C.el(p, "b", "lc-t-" + tone, SIGN[tone] + " " + (m.pending ? "Heard" : none ? "No answer" :
      tone === "o" ? "Compare, then tick what yours does" :
        (words || {g: "Good answer", h: "Nearly there", a: "Not yet"})[tone]));
    var ticks = m.ticks || [];
    C.el(p, "small", "", m.pending ? "Your teacher is reading it" : tone === "o" ? "" : GRADE[tone] +
      (more ? " \u00b7 " + more : ticks.length && !none ? " \u00b7 " + met(ticks) + " of " + ticks.length : ""));
  };
  /* What the learner said or wrote, in quotes. */
  F.mine = function (parent, m) {
    if (m.text) C.el(parent, "p", "lc-mine", "\u201c" + m.text + "\u201d");
    else if (m.own) F.small(parent, "You said it aloud.");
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
  /* The teacher's note on m: what was good, the one thing to fix, the learner's answer said
     better. With no answer: what to say next time (attempt). */
  F.note = function (parent, m, attempt) {
    var note = m.note || {}, rows = [["Good", note.good], ["Fix", note.fix], ["Better", note.better]];
    if (!m.text && !m.own) rows = [["Try", attempt]];
    rows = rows.filter(function (row) { return row[1]; });
    if (rows.length) {
      var list = C.el(parent, "dl", "lc-note");
      rows.forEach(function (row) {
        C.el(list, "dt", "", row[0]);
        F.rich(C.el(list, "dd", row[0] === "Better" ? "lc-better" : ""), row[1]);
      });
    }
    if (m.pending) F.small(parent, "The note comes in a few seconds. Read the model answer meanwhile.");
    else if (note.error) F.small(parent, "The teacher\u2019s note: " + note.error);
    else if (m.own && !rows.length) {
      F.small(parent, "You tick it yourself here. With an AI model set up in Omnia, the ticks and a teacher\u2019s note come by themselves.");
    }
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
  /* The microphone and how long the answer is: goal [from, to] seconds is a good length. */
  function live(parent, goal) {
    var row = C.el(parent, "div", "lc-live"), mic = C.el(row, "span", "lc-micro"), side = C.el(row, "div", "lc-meter");
    mic.innerHTML = MIC;
    var top = goal[1] * 1.35, head = C.el(side, "div", "lc-meter-head"), word = C.el(head, "span"), time = C.el(head, "span");
    var track = C.el(side, "div", "lc-length"), good = C.el(track, "s"), bar = C.el(track, "i");
    word.setAttribute("aria-live", "polite");
    good.style.left = goal[0] / top * 100 + "%";
    good.style.width = (goal[1] - goal[0]) / top * 100 + "%";
    return {row: row, mic: mic, show: function (now, secs) {
      word.textContent = now.checking ? "Checking" : secs < 3 && !now.speaking ? "Listening. Take a moment, then speak" :
        secs < goal[0] ? "Listening. Say a little more" : secs <= goal[1] ? "Listening. Good length" :
          "Listening. Bring it to an end";
      time.textContent = F.clock(secs);
      bar.style.width = Math.min(100, secs / top * 100) + "%";
    }};
  }
  /* The learner's turn in parent: the box to type in (or, with none, words that say to speak) with
     Check beside it, and in its place the microphone while it hears. Returns turn(now), which
     LessonCard's drawing is told at every change. o: {typed, goal, prompt}. */
  F.turn = function (parent, lesson, o) {
    var box = C.el(parent, "div", "lc-turn"), row, prompt = null;
    if (o.typed) {
      row = lesson.box(box, "Type your answer, or say it aloud and press Check", true);
    } else {
      row = C.el(box, "div", "lc-ask");
      prompt = C.el(row, "b", "lc-prompt");
      C.button(row, "lc-go", "Check", lesson.press);
    }
    var meter = live(box, o.goal), tip = F.small(box, "", "lc-tip"), from = 0, spoke = false, now = {}, heard = false;
    function tick() {
      if (!box.isConnected || !(now.hearing || now.speaking || now.checking)) return;
      if (!now.checking) meter.secs = (Date.now() - from) / 1000;
      meter.show(now, meter.secs || 0);
      setTimeout(tick, 250);
    }
    return function (next) {
      var was = now.hearing || now.speaking || now.checking, on = next.hearing || next.speaking || next.checking;
      now = next;
      if (on && !was || now.speaking && !spoke) from = Date.now();
      spoke = !!now.speaking;
      heard = heard || on;
      box.classList.toggle("lc-hears", !!on);
      meter.mic.classList.toggle("lc-on", !!on && !now.checking);
      if (prompt) prompt.textContent = now.playing || !now.asked ? "Listen first" : o.prompt;
      tip.textContent = on || !now.asked || !now.voice || !heard ? "" :
        "The microphone is closed. " + (o.typed ? "Type your answer, or say it aloud and press Check." : "Say it aloud, then press Check.");
      if (on && !was) tick();
    };
  };
  /* The score line: names(i) is what idea i is called, what the results are of. */
  F.score = function (parent, lesson, names, what) {
    var tones = lesson.ideas.map(function (_, i) { return C.tone(lesson.mark(i)); });
    function count(tone) { return tones.filter(function (t) { return t === tone; }).length; }
    var low = ["a", "h", "o", "g"].filter(count)[0] || "o";
    C.el(parent, "b", "", count("g") + " of " + tones.length);
    C.el(parent, "span", "", [["h", "Hard"], ["a", "Again"], ["o", "Not ticked"], ["", "Not answered"]].map(function (pair) {
      var some = tones.map(function (t, i) { return t === pair[0] ? names(i) : ""; }).filter(Boolean);
      return some.length ? pair[1] + ": " + some.join(", ") : "";
    }).filter(Boolean).join(" \u00b7 ") || "All good");
    C.el(parent, "small", "", low === "o" ? "You press the button" :
      "The lowest " + what + " grades the card: " + (count("") ? "Again" : GRADE[low]));
  };
  return F;
})();
