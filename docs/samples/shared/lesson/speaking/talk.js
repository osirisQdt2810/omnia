/* Part 2 as in the test: one minute to prepare, with a box for notes, then up to two minutes of
   talk on the examiner's clock. Written in docs/samples/shared/lesson/speaking/talk.js: edit it
   there; it comes before SpeakingLesson, which draws the desk beside it. With Voice on, the whole
   talk is heard, pauses to think included; else the learner ticks the points they covered. A talk
   of less than half its time (the note type's own share) is too short, whatever it covers: Hard at most. */
window.SpeakingTalk = (function () {
  var C = window.LessonCard, F = window.LessonFree, LONGEST = 90;

  /* o: cfg, note (the card and its points), followUp (what the examiner may round off with), root,
     lesson() (the lesson, once it runs). */
  function of(o) {
    var step = "", secs = 0, paused = false, hears = false, parts = {}, clock = null, sent = 0;
    function lesson() { return o.lesson(); }
    function tick() {
      clearTimeout(clock);
      if (!o.root.isConnected || step !== "prepare" && step !== "talk") return;
      show();
      clock = setTimeout(function () {
        if (!paused) secs += 1;
        if (step === "prepare" && secs >= o.cfg.PREPARE_SECONDS) talk();
        else if (step === "talk" && secs >= o.cfg.TALK_SECONDS) stop();
        else tick();
      }, 1000);
    }
    function again() { if (o.root.isConnected && !lesson().done(0)) lesson().redraw(); }
    function talk() {
      step = "talk";
      secs = 0;
      lesson().kept.talking = true;
      lesson().keep();
      lesson().hold(true, function (ok) {
        hears = ok;
        o.root.classList.toggle("lc-hearing", ok);
        show();
      });
      again();
      tick();
    }
    function stop() {
      if (step !== "talk") return;
      step = "over";
      clearTimeout(clock);
      lesson().kept.secs = secs;
      lesson().keep();
      o.root.classList.remove("lc-hearing");
      again();
      if (!hears) {
        lesson().said();
        return;
      }
      lesson().hold(false, function (ok) { if (!ok) lesson().said(); });
      sent = Date.now();
      (function wait() {
        /* Nothing came back: the talk is over all the same. */
        if (!o.root.isConnected || lesson().done(0)) return;
        if (Date.now() - sent > LONGEST * 1000) lesson().said();
        else setTimeout(wait, 1000);
      })();
    }
    /* The clock on screen, and what it asks for. */
    function show() {
      if (!parts.time) return;
      var left = o.cfg.PREPARE_SECONDS - secs, long = o.cfg.TALK_SECONDS;
      parts.time.textContent = F.clock(step === "talk" || step === "over" ? secs : step ? left : o.cfg.PREPARE_SECONDS);
      if (!parts.bar) return;
      parts.bar.style.width = Math.min(100, secs / long * 100) + "%";
      parts.word.textContent = step === "over" ? "Writing down what you said" : secs < long / 2 ?
        "Keep going. The green part is where a strong talk ends." : secs < long * 0.875 ?
          "Good. Now say why it matters to you." : "Bring it to an end.";
      parts.mic.classList.toggle("lc-on", hears && step === "talk");
      parts.ear.textContent = step === "over" ? "" : hears ? "Listening until you stop" :
        "Nobody is listening: talk to the end, then tick the points you covered.";
    }
    function draw(side) {
      parts = {};
      if (lesson().done(0)) shown(side);
      else if (step === "talk" || step === "over") talking(side);
      else preparing(side);
      show();
    }
    function preparing(side) {
      C.el(side, "p", "lc-label", "Prepare");
      parts.time = C.el(side, "p", "lc-big-time");
      if (lesson().kept.talking) C.el(side, "p", "lc-link", "The card was drawn again, so the talk starts over. Your notes are still here.");
      C.el(side, "p", "", "Write a word or two for each point. The talk starts when this minute is over.");
      var box = C.el(side, "textarea", "lc-field lc-notes tappable");
      box.setAttribute("aria-label", "Your notes");
      box.setAttribute("rows", "5");
      box.placeholder = "Your notes";
      box.value = lesson().kept.notes || "";
      box.addEventListener("input", function () {
        lesson().kept.notes = box.value;
        lesson().keep();
      });
      lesson().owns(box);
      if (step && C.live()) box.focus({preventScroll: true});
      C.button(C.el(side, "div", "lc-onward"), "lc-go lc-wide", "Start talking", function () { if (step === "prepare") talk(); });
    }
    function talking(side) {
      C.el(side, "p", "lc-label", step === "over" ? "Checking what you said" : "Talk");
      parts.time = C.el(side, "p", "lc-big-time");
      var track = C.el(side, "div", "lc-length lc-talk"), good = C.el(track, "s"), long = o.cfg.TALK_SECONDS;
      good.style.left = "87.5%";
      good.style.width = "12.5%";
      parts.bar = C.el(track, "i");
      var scale = C.el(side, "div", "lc-scale");
      [0, 0.5, 0.875, 1].forEach(function (at) { C.el(scale, "span", "", F.clock(at * long)).style.left = at * 100 + "%"; });
      parts.word = C.el(side, "p", "lc-urge");
      if (lesson().kept.notes) {
        C.el(side, "p", "lc-label", "Your notes");
        C.el(side, "p", "lc-mine lc-lines", lesson().kept.notes);
      }
      var row = C.el(side, "div", "lc-live lc-held");
      parts.mic = C.el(row, "span", "lc-micro");
      parts.mic.innerHTML = F.MIC;
      parts.ear = C.el(row, "span");
      if (step === "talk") C.button(row, "lc-go", "Done", stop);
    }
    function shown(side) {
      var m = lesson().mark(0) || {free: true, ticks: [], text: ""}, all = o.note.points.length;
      var got = (m.ticks || []).filter(Boolean).length + " of " + all + " points covered";
      var time = lesson().kept.secs ? F.clock(lesson().kept.secs) + " of " + F.clock(o.cfg.TALK_SECONDS) : "";
      C.el(side, "p", "lc-label", "Your talk");
      F.verdict(side, m, {g: got, h: got, a: got}, time);
      F.mine(side, m);
      F.checks(side, 0, lesson());
      if (m.short) F.small(side, "Under " + F.clock(o.cfg.TALK_SECONDS * lesson().share("short", 0.5)) + " is too short for Part 2, so it is Hard at most. Aim to talk past 1:45.", "lc-short");
      F.note(side, m, lesson(), {attempt: "Start with the first point and one detail from your notes. The clock helps: 25 seconds a point."});
      if (o.followUp) {
        var next = C.el(side, "p", "", "The examiner may round off with: ");
        C.el(next, "b", "", o.followUp);
      }
      lesson().next(C.el(side, "div", "lc-onward"));
    }
    return {
      draw: draw,
      /* The examiner has read the card out: the minute starts. */
      start: function () {
        if (step) return;
        step = "prepare";
        secs = 0;
        tick();
      },
      pause: function (on) { paused = on; },
      turn: show,
      short: function () { return step === "over" && secs < o.cfg.TALK_SECONDS * lesson().share("short", 0.5); },
      running: function () { return step === "talk" || step === "over"; }
    };
  }
  return {of: of};
})();
