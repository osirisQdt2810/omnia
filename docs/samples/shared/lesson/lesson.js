/* A lesson on one card: its ideas asked one after another, by hand or with Omnia. Written in
   docs/samples/shared/lesson/lesson.js and copied into the templates by
   scripts/dev/sample_blocks.py: edit it there, never here. Every pycmd call is behind typeof
   pycmd; with no Omnia the card works the same, and its last line says which button to press.
   It has all of LessonText (text.js, copied before it);
   start(o) runs the card and returns the lesson its drawing uses. o:
     root, id (whose attempt it is), look ("auto" follows Anki's theme), readSeconds (before the
     first idea plays), questionSeconds and answerSeconds (Auto with no Omnia);
     ideas (at most 20): [{label (short: a tab, a grade's reason), answer, accepts, options, loose, context}];
       words: the answer is said again word for word; free: answered in the learner's own words, with
       the question, the role of the idea and the checks a good answer meets (facts: it states them);
       kind: "number" (one value, near: how far from it still counts) or "order" (lines, as shown;
       answer: their right places, "3 1 2");
     given(idea, answer, aloud, ticks, short) -> what a free or repeated answer comes to: {ticks, own, grade};
     wholeName: what the whole lesson's recording is called;
     quiet: an answer is followed by the next idea at once, and all is shown at the end;
     boxed: Check hands in words alone: that an answer was said with nobody listening is lesson.aloud();
     written: answers are written: an empty box is no answer, never one said aloud, Shift+Enter
       starts a new line and Ctrl+Enter is Check too; paragraphs: so does Enter alone;
     held: the drawing times one long answer itself (draw.held() once it is asked);
     short() -> whether that answer was far too short: it is Hard at most;
     counted(i, text) -> what the card counts in a free answer by itself: {short: Hard at most,
       whoever ticks it, unmet: [the checks it does not do, whatever a teacher says]};
     tabs: the last tab's name, or "" when the drawing has a list of its own to move by;
     unit: what an idea is called when its label is a number ("question");
     judge(idea, text) -> right or not (else: the text is the answer or a form it accepts);
     draw: {stage(box, lesson), whole(box, lesson) or null, peek(box, i, lesson)}, and if it has them:
       opening(box, lesson): what is on the stage until the first idea is reached, with soon(n), the
       seconds left before it; turn(now): whose turn it is, told at every change of {playing, asked,
       hearing, speaking, checking, voice, shown, closing}; aside(): the marks of the other ideas
       changed; score(box, lesson): the score line; pause(on): something is read over the card, or no more;
       key(key) -> whether the drawing used a key pressed while its idea is asked;
     player: {play(i, done, how), skip(), stop(), pause(), resume()}, or null. how: "" as idea i is
     reached, "again" (a replay), "on" (from i to the lesson's end), "all" (the whole lesson, for
     its last tab). It calls
     lesson.sounding() once it is heard, lesson.introducing(on) while what plays is read out before
     the first idea (the play control and Enter then call skip()), lesson.reached(i) as it
     comes to idea i by itself.
   An answered idea is locked: it is looked at and heard again, never answered again. Drawn again in
   the same showing, the card goes on where it was: what was handed in, what stands in each box
   (LessonAttempt, before it), and nothing read out twice (lesson.resumed). The back is
   the front with an element #lc-back before it: every answer shown, the score on top.
   With Omnia (plugin lesson_walk) Voice Answer and Auto Flip do for each idea what they do for a
   card. The page says begin, ask (the idea's audio is over; typed: its box is written in already),
   shown (its answer is), away, typing, focus, answer, count, tick, hold, reading, switch and finish; it hears window.omniaLesson.take({type:
   listening | speaking | checking | deaf | mark | note | again | tick | expire | next | pause | enter}).
   Never write a field reference inside a script:
   Anki fills it in, even inside a comment. */
window.LessonCard = (function () {
  var C = Object.assign({}, window.LessonText), T = window.LessonAttempt, MOST = 24, LOOK = 1500, NOTE = 5000;
  var AGAIN = ["This lesson starts again.", "This lesson starts again. What you wrote is still in the boxes."];

  C.live = function () { return typeof pycmd === "function"; };
  C.el = function (parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  };
  /* A button of the card ("tappable": AnkiDroid leaves a tap on it to the card). */
  C.button = function (parent, cls, text, run) {
    var b = C.el(parent, "button", cls + " tappable", text);
    b.type = "button";
    b.addEventListener("click", function (ev) {
      if (ev.stopPropagation) ev.stopPropagation();
      run(ev);
    });
    return b;
  };
  C.clear = function (node) {
    while (node.firstChild) node.removeChild(node.firstChild);
    return node;
  };
  /* Words not shown yet, blurred: other letters stand in the page, so nothing gives them away. */
  C.blur = function (parent, text) {
    var node = C.el(parent, "span", "lc-blur", C.plain(text).replace(/[0-9A-Za-z\u00c0-\u1ef9]/g, "x"));
    node.setAttribute("role", "img");
    node.setAttribute("aria-label", "hidden until you answer");
    return node;
  };
  /* Pieces drawn in parent: the answers marked, or blurred while not seen. */
  C.words = function (parent, pieces, seen) {
    pieces.forEach(function (p) {
      if (!p.key) parent.appendChild(document.createTextNode(p.text));
      else if (seen) C.el(parent, "mark", "", p.text);
      else C.blur(parent, p.text);
    });
    return parent;
  };

  /* One key listener for the page's life; it answers for the lesson on screen. */
  function listen(lesson, root) {
    window.__lessonKeys = {root: root, run: lesson.key, over: function () { return !!lesson.over; }};
    if (window.__lessonKeysBound) return;
    window.__lessonKeysBound = true;
    document.addEventListener("keydown", function (ev) {
      var on = window.__lessonKeys;
      var joined = ev.ctrlKey || ev.metaKey;
      if (!on || !on.root.isConnected || ev.altKey || joined && ev.key !== "Enter") return;
      var over = on.over();
      if (ev.isComposing || !on.run(ev.key, ev.target, joined, ev.shiftKey)) return;
      ev.preventDefault();
      /* What is read over the card takes its key alone: Esc closes it, and never the microphone. */
      if (over && ev.stopImmediatePropagation) ev.stopImmediatePropagation();
      else ev.stopPropagation();
    }, true);
  }

  C.start = function (o) {
    var root = o.root, ideas = o.ideas, draw = o.draw, player = o.player || null;
    var back = !!document.getElementById("lc-back"), facts = window.omniaCard;
    var card = facts && facts.card_id ? facts.card_id : null;
    /* What Omnia is told each idea asks. */
    var asked = ideas.map(function (idea) {
      var from = offset(idea);
      return {label: idea.label, answer: idea.answer, accepts: idea.accepts || [],
        options: (idea.lines || idea.options || []).slice(from, from + MOST), loose: !!idea.loose, context: idea.context || "",
        words: !!idea.words, free: !!idea.free, question: idea.question || "", role: idea.role || "",
        checks: idea.checks || [], facts: !!idea.facts, full: idea.full || "", kind: idea.kind || "", near: idea.near || 0};
    });
    var state = T.open({key: o.id, showing: card ? card + ":" + facts.reps : "", ideas: ideas, print: T.sign(JSON.stringify(asked)), back: back});
    var marks = state.marks, omnia = null, index = 0, ended = back, full = back && !!draw.whole;
    /* phase: what Omnia was last told of the idea on screen ("ask", "shown" or ""). */
    var turn = 0, phase = "", since = 0, spent = {}, moved = false, typed = false, held = false;
    var playing = -1, sounds = 0, paused = false, waiting = null, hearing = false, again = false, pressed = 0;
    var intro = false, skip = -1, field = null, given = "", check = null, status = null, line = null, tabs = [], rail = null;
    var writing = null;   /* the text box on screen, whoever drew it (lesson.owns) */
    var voice = false, auto = false, taught = false, left = null, counting = null, buttons = {};
    var opening = !back && !!draw.opening, speaking = false, checking = false, closing = null;
    var notice = state.again === "edited" ? AGAIN[1] : "";
    /* kept: what a drawing keeps of this attempt for the back (a talk's notes, its seconds). */
    var lesson = {back: back, seed: state.seed, count: ideas.length, kept: state.kept = state.kept || {}, resumed: false};

    /* --- Omnia ----------------------------------------------------------------------- */
    function post(op, data, reply) {
      if (typeof pycmd !== "function" || !card) return;
      data.card_id = card;
      pycmd("omnia:" + JSON.stringify({plugin: "lesson_walk", op: op, data: data}),
        reply || function () { /* nothing to do */ });
    }
    function tell(op, data, reply) {
      if (omnia && !back) post(op, data || {}, reply);
    }
    /* The first of idea's options Omnia is told of: it takes MOST at a time, the answer among
       them (a passage has more sentences than that). */
    function offset(idea) {
      var list = idea.options || [], at = list.indexOf(idea.answer);
      return Math.max(0, Math.min(list.length - MOST, at - MOST / 2));
    }
    function begin() {
      post("begin", {ideas: asked}, function (r) {
        if (!r || !r.ok || !root.isConnected) return;
        omnia = r;
        taught = !!r.teacher;
        var lost = reconcile(r.marks || []);
        if (r.line) state.line = String(r.line);
        switches(r);
        if (held) tell("focus", {held: true});
        if (lost || !back && !moved && marks.some(Boolean)) {
          if (!lost) index = Math.max(0, unanswered());
          resume();
          return;
        }
        if (back) index = firstMissed();
        if (back || marks.some(Boolean)) paint();
        if (phase) heard();
      });
    }

    /* The marks are Omnia's. One it has not (it was started again meanwhile) is an answer to hand
       in once more: its words go back to the box. Whether there was one. */
    function reconcile(told) {
      var lost = false;
      if (!back) {
        marks.forEach(function (m, i) {
          if (!m || told.some(function (one) { return one && one.index === i; })) return;
          if (m.option === null && m.text) state.typed[i] = m.text;
          marks[i] = null;
          lost = true;
          index = Math.min(index, i);
        });
        if (lost) notice = AGAIN[Object.keys(state.typed).length ? 1 : 0];
      }
      told.forEach(function (m) { if (m) merge(m.index, m, true); });
      return lost;
    }

    /* --- where the lesson stands -------------------------------------------------------- */
    function done(i) { return back || !!marks[i]; }
    function unanswered() { return marks.findIndex(function (m) { return !m; }); }
    function firstMissed() {
      return Math.max(0, marks.findIndex(function (m) { return m && !m.right; }));
    }
    /* Off the idea on screen: its audio, its clock, Omnia's microphone and timer. */
    function leave() {
      turn += 1;
      clearTimeout(waiting);
      seconds(null);
      // First: stopping ends the introduction, and an idea left during it was not heard.
      playing = -1;
      if (player) player.stop();
      hearing = speaking = checking = false;
      if (phase === "ask") spent[index] = (spent[index] || 0) + Date.now() - since;
      if (phase) tell("away");
      phase = "";
    }
    /* The idea on screen is heard: ask for its answer, or say that the answer is there. */
    function heard() {
      if (full || !root.isConnected) return;
      phase = done(index) ? "shown" : "ask";
      since = Date.now();
      typed = false;
      at(index, true);
      if (o.held && phase === "ask") {
        phase = "";
        draw.held();
        return;
      }
      /* Nobody listens over words that stand in the box already: they are the answer begun. */
      tell(phase, phase === "ask" && voice && written() ? {index: index, typed: true} : {index: index});
      sound();
      count();
    }
    /* Where the learner is, kept: idea i, and whether it was asked (or its answer shown). */
    function at(i, asked) {
      if (back) return;
      T.save(Object.assign(state, {at: i, asked: asked ? i : -1, begun: state.begun || !!asked}));
    }
    /* Drawn again in the same showing: on where it was, with nothing read out before it. */
    function resume() {
      moved = lesson.resumed = true;
      opening = false;
      leave();
      paint();
      if (state.asked === index || done(index)) heard();
      else run(index);
    }
    /* The first idea is reached: what was read before it goes. */
    function reach() {
      if (!opening) return;
      opening = false;
      paint();
    }
    /* Play idea i (the one on screen, unless its line in the whole lesson is pressed). */
    function run(i, how) {
      leave();
      var mine = turn;
      if (!player) {
        reach();
        heard();
        return;
      }
      playing = i;
      sounds = 0;
      sound();
      player.play(i, function () {
        if (mine !== turn || !root.isConnected) return;
        state.heard[i] = true;
        playing = -1;
        if (full) paint();
        sound();
        heard();
      }, how || "");
    }
    function open(i) {
      moved = true;
      opening = false;
      leave();
      index = i;
      full = false;
      again = false;
      notice = "";
      at(i, false);
      paint();
      run(i);
    }
    function whole() {
      moved = true;
      opening = false;
      leave();
      full = true;
      paint();
      if (player) run(0, "all");
    }
    /* Omnia goes on: a right answer said aloud moves on at once, so the verdict is held on
       screen for LOOK ms first. A press meanwhile goes on by itself. */
    function goOn() {
      var mine = turn, left = phase === "shown" ? LOOK - (Date.now() - since) : 0;
      if (left <= 0) next();
      else setTimeout(function () { if (mine === turn && root.isConnected) next(); }, left);
    }
    /* The next idea with no answer yet; after the last one the card turns over. */
    function next() {
      moved = true;
      var i = unanswered();
      if (!back && i >= 0) {
        open(i);
        return;
      }
      if (back || ended && C.live()) return;
      if (closing !== null) return;
      if (!awaited()) end();
      else {
        closing = setTimeout(end, NOTE);
        sound();
      }
    }
    /* Whether a teacher's note is still on its way. */
    function awaited() { return marks.some(function (m) { return m && m.pending; }); }
    /* The lesson is over: its notes are there, or no longer waited for. */
    function end() {
      clearTimeout(closing);
      closing = null;
      if (!root.isConnected) return;
      leave();
      ended = true;
      if (!C.live()) {
        full = !!draw.whole;
        index = firstMissed();
        paint();
      } else if (!omnia) pycmd("ans");
      else {
        tell("finish", {}, function (r) {
          state.line = r && r.line || "";
          T.save(state);
          if (root.isConnected) pycmd("ans");
        });
      }
    }

    /* --- answers ------------------------------------------------------------------------ */
    function right(idea, text, option) {
      if (idea.options && idea.options.length) {
        return option !== null && C.fold(idea.options[option]) === C.fold(idea.answer);
      }
      if (o.judge) return o.judge(idea, text);
      return [idea.answer].concat(idea.accepts || []).some(function (form) {
        return C.fold(form, idea.loose) === C.fold(text, idea.loose);
      });
    }
    /* nobody: its time ran out with nobody listening, so it may have been said aloud; loud: the
       learner says that it was. */
    function answer(text, option, expired, nobody, loud) {
      var i = index, idea = ideas[i];
      if (full || opening || done(i)) return;
      var ms = (spent[i] || 0) + (phase === "ask" ? Date.now() - since : 0);
      var said = option === null ? tidy(text) : (idea.options || [])[option] || "", counts = counted(i, said);
      var short = !!(o.short && o.short()) || !!counts.short;
      phase = "";
      leave();
      moved = true;
      state.heard[i] = true;
      delete state.typed[i];
      marks[i] = {right: right(idea, said, option), text: said, option: option,
        expired: expired, short: short};
      /* Said with nobody listening: the learner says how it went. */
      var aloud = !!(idea.free || idea.words) && !said && !o.written &&
        (!!loud || expired && !!nobody || !expired && !o.boxed);
      if (o.given && (idea.free || idea.words)) Object.assign(marks[i], o.given(idea, said, aloud));
      if (omnia && idea.free && said) marks[i].pending = true;   /* until Omnia says who ticks it */
      at(i, true);
      if (!o.quiet) paint();
      var told = option === null ? -1 : option - offset(idea);
      tell("answer", {index: i, text: said, option: told < 0 || told >= MOST ? null : told, right: marks[i].right,
        elapsed_ms: Math.max(0, Math.round(ms)), expired: expired, aloud: aloud, short: short, unmet: counts.unmet || []}, function (r) {
        if (!r || !r.mark) return;
        merge(i, r.mark, r.ok === false);
        /* A sentence is as right as its grade: letters are measured there, whole words here. */
        var was = marks[i].right;
        if (idea.loose && r.mark.ease) marks[i].right = r.mark.ease > 2;
        if (idea.free || idea.words) {
          noted();
          return;
        }
        T.save(state);
        if (!root.isConnected || full || index !== i) return;
        if (was === marks[i].right) grade();
        else paint();
      });
      go();
    }
    /* What the card counts in answer i by itself. */
    function counted(i, text) { return ideas[i].free && text && o.counted ? o.counted(i, text) : {}; }
    /* An answer as it is kept: a text keeps its paragraphs. */
    function tidy(text) { return o.paragraphs ? C.tidy(text) : C.clean(text); }
    /* What the box holds; "" while it is as it was given (a sentence to correct). */
    function written() {
      var text = field ? tidy(field.value) : "";
      return C.clean(text) === given ? "" : text;
    }
    /* From an answer to what follows it: its own answer, or the next idea at once. */
    function go() {
      if (!o.quiet) heard();
      else next();
    }
    /* What Omnia says of idea i: its grade; for an answer it heard, right or wrong as well. */
    function merge(i, m, verdict) {
      if (!ideas[i]) return;
      var was = marks[i] || {text: "", option: null, expired: false, right: false};
      if (verdict) {
        was.right = !!m.right;
        was.said = m.spoken !== undefined ? !!m.spoken : m.option === null || m.option === undefined;
        was.text = tidy(m.heard);
        was.option = typeof m.option === "number" ? m.option + offset(ideas[i]) : null;
        if (was.option !== null) was.text = (ideas[i].options || [])[was.option] || was.text;
      }
      was.grade = m.grade || "";
      was.percent = typeof m.percent === "number" ? m.percent : null;
      ["free", "ticks", "own", "pending", "note", "short"].forEach(function (name) {
        if (m[name] !== undefined) was[name] = m[name];
      });
      if (was.free) was.right = !!m.right;
      marks[i] = was;
      state.heard[i] = true;
      T.save(state);
    }
    /* Enter, Space and the main button: Check, then Next. An empty box asks once more, as
       Skip: an answer is kept for good. While the introduction is read, they skip it. Two presses
       within 0.4 s are one. */
    function press() {
      if (Date.now() - pressed < 400) return;
      pressed = Date.now();
      if (lesson.over) {
        lesson.over();
        return;
      }
      if (intro && !written()) player.skip();
      else if (opening) {
        moved = true;
        run(index);
      } else if (closing !== null) end();
      else if (full || done(index)) {
        next();
      } else if (!o.written && !o.boxed && (ideas[index].free || ideas[index].words)) {
        var said = written();
        if (said || phase === "ask" && !(hearing || speaking || checking)) answer(said, null, false);
      } else if (field && !written() && skip !== index) {
        skip = index;
        check.textContent = given ? "Skip: nothing changed" : "Skip";
        field.placeholder = "No answer yet";
        focus();
      } else if (field) answer(written(), null, false);
    }
    lesson.key = function (key, target, joined, shifted) {
      var tag = target && target.tagName || "";
      if (joined && !o.written) return false;
      if (lesson.over) {
        if (key === "Escape") lesson.over();
        return key === "Escape" || (key === "Enter" || key === " ") && tag !== "BUTTON";
      }
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(tag)) {
        if (key === "Escape") target.blur();
        else if (key === "Enter" && target === field && (joined || !o.paragraphs && !(shifted && o.written))) press();
        else return false;
        return true;
      }
      if (key === "Escape") {
        hide();
        return true;
      }
      if (joined) return false;
      if (key === "Enter" || key === " ") {
        if (back || tag === "BUTTON" && root.contains(target)) return false;
        /* Space goes on with what is being written: it is typed there, and never hands it in. */
        if (key === " " && wrote()) {
          writing.focus({preventScroll: true});
          return false;
        }
        if (target && target.classList && target.classList.contains("lc-choose")) target.click();
        else press();
        return true;
      }
      if (draw.key && !full && !opening && !done(index) && draw.key(key)) return true;
      if (/^[1-9]$/.test(key)) {
        if (o.keyed === false || full || done(index) || !(ideas[index].options || [])[key - 1]) return false;
        answer("", key - 1, false);
        return true;
      }
      if (key !== "ArrowLeft" && key !== "ArrowRight") return false;
      var end = o.tabs || draw.aside ? ideas.length : ideas.length - 1;
      var to = (full ? ideas.length : index) + (key === "ArrowRight" ? 1 : -1);
      if (to < 0 || to > end || opening) return false;
      if (o.inOrder && to < ideas.length && !done(to) && to !== unanswered()) return false;
      if (to === ideas.length) whole();
      else open(to);
      return true;
    };

    /* --- Voice and Auto: Voice Answer and Auto Flip on this card ----------------------------- */
    function switches(r) {
      voice = !!r.voice;
      auto = !!r.auto;
      [["voice", voice], ["auto", auto]].forEach(function (pair) {
        buttons[pair[0]].setAttribute("aria-pressed", String(pair[1]));
        buttons[pair[0]].classList.toggle("lc-hide", back ||
          pair[0] === "voice" && !omnia || pair[0] === "auto" && !!o.held);
      });
      seconds(auto ? left : null);
      if (field) field.placeholder = voice ? "Say it, or type" : hintText;
      sound();
    }
    function turnOn(what) {
      var on = !(what === "voice" ? voice : auto);
      if (omnia) {
        tell("switch", {what: what, on: on}, function (r) {
          if (r && r.ok && root.isConnected) switches(r);
        });
        return;
      }
      switches({voice: false, auto: T.auto(on)});
      count();
    }
    /* The seconds left, in the Auto switch; null: none are counted. */
    function seconds(n) {
      clearTimeout(counting);
      left = n;
      buttons.left.textContent = n === null ? "" : n + " s";
    }
    /* With no Omnia the page times each idea itself: the question, then its answer. */
    function count() {
      if (omnia || back || !auto || !phase || paused || full) return;
      (function tick(n) {
        seconds(n);
        counting = setTimeout(function () {
          if (!root.isConnected) return;
          if (n > 1) tick(n - 1);
          else if (done(index)) next();
          else answer(written(), null, true, true);
        }, 1000);
      })(phase === "ask" ? o.questionSeconds : o.answerSeconds);
    }

    /* --- drawing ------------------------------------------------------------------------- */
    var hintText = "";
    function paint() {
      hide();
      if (held) tell("focus", {held: false});
      held = false;
      field = check = status = line = writing = null;
      given = "";
      tabs.forEach(function (b, i) {
        var m = marks[i], now = full ? i === ideas.length : i === index;
        b.classList.toggle("lc-ok", !!m && m.right);
        b.classList.toggle("lc-no", !!m && !m.right);
        if (now) b.setAttribute("aria-current", "step");
        else b.removeAttribute("aria-current");
        if (i < ideas.length) {
          b.querySelector("span").textContent = m ? (m.right ? "\u2713 Correct" : "\u2717 Missed") :
            back ? "Not answered" : "To do";
        }
        if (now) rail.scrollLeft = (b.offsetLeft || 0) - (rail.clientWidth - b.offsetWidth) / 2;
      });
      C.clear(body);
      if (notice) C.el(body, "p", "lc-notice", notice);
      if (ended) score(body);
      root.classList.toggle("lc-begun", !opening);
      if (opening) draw.opening(C.el(body, "div", "lc-stage lc-opening"), lesson);
      else if (full) draw.whole(C.el(body, "div", "lc-whole"), lesson);
      else draw.stage(C.el(body, "div", "lc-stage"), lesson);
      sound();
      grade();
      focus();
    }
    /* The keyboard to the answer box on a computer; on a phone it would hide the task. */
    function focus() {
      if (field && C.live() && !lesson.over) field.focus({preventScroll: true});
    }
    /* Whether the box on screen holds words. */
    function wrote() { return !!writing && !!C.clean(writing.value); }
    /* What was over the card is closed: the keyboard goes on where it was, the cursor in its place. */
    lesson.refocus = function () {
      var to = writing || body.querySelector(".lc-wide");
      if (to && C.live()) to.focus({preventScroll: true});
    };
    /* The play line and the microphone as they stand. */
    function sound() {
      var on = playing >= 0 && sounds > 0;
      if (line) {
        line.disc.classList.toggle("lc-on", on && !paused && !intro);
        line.disc.classList.toggle("lc-skip", on && intro);
        line.disc.title = on && intro ? "Skip to the recording" : "";
        line.disc.setAttribute("aria-label", !on ? "Play" : intro ? "Skip to the recording" :
          paused ? "Go on" : "Pause");
        if (!on) {
          lesson.progress(0, full ? o.wholeName || "The whole recording" :
            state.heard[index] && playing < 0 ? "Replay" : "Listen");
        }
      }
      if (draw.turn && !full && !opening) {
        draw.turn({playing: on, asked: phase === "ask" || !player, hearing: hearing, speaking: speaking,
          checking: checking, voice: voice, shown: done(index), closing: closing !== null});
      }
      if (!status) return;
      status.classList.toggle("lc-mic", hearing || again);
      status.textContent = again ? "Say it again: " + ideas[index].answer :
        !hearing ? "" : done(index) ? "Say \u201cdone\u201d to go on" : "Listening";
    }
    /* The grade Omnia gave the idea on screen, beside its verdict. */
    function grade() {
      var m = marks[index], box = body.querySelector(".lc-grade");
      if (!box) return;
      box.textContent = m && m.grade ? m.grade +
        (m.percent === null ? "" : " \u00b7 " + m.percent + "%") : "";
    }
    /* How the lesson went: how many are right, which are not, and what that makes the card. */
    function score(parent) {
      if (draw.score && marks.some(Boolean)) {
        draw.score(C.el(parent, "div", "lc-score"), lesson);
        return;
      }
      var good = marks.filter(function (m) { return m && m.right; }).length;
      function names(want) {
        var some = ideas.filter(function (_, i) { return want(marks[i]); });
        return (o.unit && some.length ? o.unit + (some.length > 1 ? "s " : " ") : "") +
          some.map(function (idea) { return idea.label; }).join(", ");
      }
      var missed = names(function (m) { return m && !m.right; });
      var open = names(function (m) { return !m; }), row = C.el(parent, "div", "lc-score");
      if (!marks.some(Boolean)) {
        C.el(row, "span", "", "Not answered here: grade yourself.");
        return;
      }
      C.el(row, "b", "", good + " of " + ideas.length);
      C.el(row, "span", "", [missed && "Missed: " + missed, open && "Not answered: " + open]
        .filter(Boolean).join(" \u00b7 ") || "All correct");
      C.el(row, "small", "", state.line || (good === ideas.length ?
        "Every answer is right: press Good" : "Lowest result: press Again"));
    }

    /* --- what the drawing is made of -------------------------------------------------------- */
    lesson.index = function () { return index; };
    lesson.done = done;
    lesson.mark = function (i) { return marks[i]; };
    lesson.heard = function (i) { return done(i) || !!state.heard[i]; };
    lesson.open = open;
    lesson.whole = whole;
    lesson.redraw = paint;
    lesson.press = press;
    lesson.ended = function () { return ended; };
    /* Closes what is read over the card, while something is (LessonStudy). */
    lesson.over = null;
    lesson.pick = function (option) { answer("", option, false); };
    /* With o.boxed: the learner says that it was said aloud, with nobody listening. */
    lesson.aloud = function () { answer("", null, false, false, true); };
    /* An answer the drawing put together itself (an order), as it is written. */
    lesson.give = function (text) { answer(text, null, false); };
    lesson.ideas = ideas;
    lesson.written = !!o.written;
    lesson.voice = function () { return voice; };
    /* Whether Omnia runs the card, and whether somebody writes a note on a free answer. */
    lesson.omnia = function () { return !!omnia; };
    lesson.teacher = function () { return taught; };
    /* The learner's own ticks on idea i, their last word on it. */
    lesson.tick = function (i, ticks) {
      var m = marks[i];
      if (!m) return;
      Object.assign(m, o.given(ideas[i], m.text, true, ticks, m.short));
      T.save(state);
      paint();
      if (!omnia) return;
      post("tick", {index: i, ticks: ticks}, function (r) {
        if (!r || !r.mark) return;
        merge(i, r.mark, false);
        noted(r.line);
      });
    };
    /* The drawing times this answer: hear it from now (on), or no more; heard(ok): whether
       somebody listens. */
    lesson.hold = function (on, ok) {
      if (!omnia || !voice) ok(false);
      else tell("hold", {index: index, on: on, short: !on && !!(o.short && o.short())}, function (r) { ok(!!(r && r.ok)); });
    };
    /* The answer the drawing timed is over, and nobody heard it. */
    lesson.said = function () { answer("", null, false); };
    /* What stands in idea i's box, not handed in; and keeping what the drawing put in kept. */
    lesson.begun = function (i) { return state.typed[i] || ""; };
    lesson.keep = function () { T.save(state); };
    /* Something is read over the card (on), or no more: nothing moves meanwhile. */
    lesson.reading = function (on) {
      if (omnia) post("reading", {on: on});
      else pause(on);
    };
    /* Play on from idea i to the lesson's end (its line in the whole lesson is pressed). */
    lesson.play = function (i) {
      moved = true;
      run(i, "on");
    };
    /* What is on screen again: its idea, or the whole lesson. */
    lesson.replay = function () {
      moved = true;
      if (full) run(0, "all");
      else run(index, "again");
    };
    lesson.playing = function (i) { return playing === i; };
    /* The player: the audio really sounds now. An app may block it until a tap. */
    lesson.sounding = function () {
      if (playing < 0 || sounds) return;
      sounds = Date.now();
      begun();
      sound();
    };
    /* The idea is heard from when its own audio sounds, not while the introduction is read. */
    function begun() { if (playing >= 0 && sounds && !intro) state.heard[playing] = true; }
    /* The player: what plays is read out before the first idea (on), or no more. */
    lesson.introducing = function (on) {
      if (intro === on) return;
      intro = on;
      begun();
      if (on || playing < 0) sound();
      else if (opening) reach();
      else sound();
    };
    /* The player: the whole lesson has come to idea i, which has been heard now. */
    lesson.reached = function (i) {
      playing = i;
      state.heard[i] = true;
    };
    /* How far the audio is (0-1) and who is speaking. */
    lesson.progress = function (share, who) {
      if (!line) return;
      line.bar.style.width = Math.round(share * 100) + "%";
      if (who) line.who.textContent = who;
    };
    /* The round play button, who is speaking, and how far it is. */
    lesson.playRow = function (parent) {
      var row = C.el(parent, "div", "lc-play");
      var disc = C.button(row, "lc-disc", "", function () {
        if (playing < 0 || !sounds) {
          lesson.replay();
          return;
        }
        if (Date.now() - sounds < 400) return;   /* the tap that let the sound start */
        if (intro) {
          sounds = Date.now();
          player.skip();
          return;
        }
        paused = !paused;
        player[paused ? "pause" : "resume"]();
        sound();
      });
      disc.setAttribute("data-aud", "lesson");
      C.el(disc, "i");
      var side = C.el(row, "div", "lc-line"), who = C.el(side, "span", "lc-who");
      line = {disc: disc, who: who, bar: C.el(C.el(side, "div", "lc-track"), "i")};
    };
    /* A box the learner types in: the keyboard is its own while it has it, or holds their words
       (else Anki would take a Space outside it for Enter, and a letter for a command). */
    lesson.owns = function (box) {
      writing = box;
      box.addEventListener("focus", function () {
        held = true;
        tell("focus", {held: true});
      });
      box.addEventListener("blur", function () {
        if (!held || wrote()) return;
        tell("focus", {held: false});
        held = false;
      });
    };
    /* The answer box with Check beside it; long: a box for a whole sentence; start: the words it
       opens with, which are no answer until something in them is changed. What is typed is kept
       with every key. */
    lesson.box = function (parent, hint, long, start) {
      var row = C.el(parent, "div", "lc-ask" + (long ? " lc-long" : ""));
      field = C.el(row, long ? "textarea" : "input", "lc-field tappable");
      if (long) field.setAttribute("rows", "3");
      else field.type = "text";
      field.value = state.typed[index] || start || "";
      given = C.clean(start);
      hintText = hint;
      field.placeholder = voice ? "Say it, or type" : hint;
      field.setAttribute("aria-label", "Your answer");
      ["autocomplete", "autocapitalize", "autocorrect"].forEach(function (name) {
        field.setAttribute(name, "off");
      });
      field.setAttribute("spellcheck", "false");
      lesson.owns(field);
      var i = index;
      field.addEventListener("input", function () {
        state.typed[i] = field.value;
        T.save(state);
        check.textContent = "Check";
        skip = -1;
        if (typed) return;
        typed = true;
        hearing = speaking = checking = false;
        sound();
        tell("typing");
      });
      check = C.button(row, "lc-go", "Check", press);
      if (!draw.turn) lesson.status(parent);
      return row;
    };
    /* Where the card says that it listens; one per stage. */
    lesson.status = function (parent) {
      status = C.el(parent, "p", "lc-say");
      status.setAttribute("aria-live", "polite");
    };
    /* The verdict on idea i: key with a tick or a cross, and what was answered beside a miss. */
    lesson.verdict = function (parent, i, key) {
      var m = marks[i], p = C.el(parent, "p", "lc-verdict");
      p.setAttribute("aria-live", "polite");
      if (m) p.classList.add(m.right ? "lc-ok" : "lc-no");
      C.el(p, "b", "", (m ? (m.right ? "\u2713 " : "\u2717 ") : "") + key);
      C.el(p, "span", "lc-grade");
      if (!m) C.el(p, "small", "", "Not answered.");
      else if (!m.text) C.el(p, "small", "", "No answer.");
      else if (!m.right || C.fold(m.text) !== C.fold(key)) {
        C.el(p, "small", "", (m.said ? "You said " : "You wrote ") + m.text);
      }
      return p;
    };
    /* The main button of an answered idea. */
    lesson.next = function (parent) {
      if (ended) return;
      var b = C.button(parent, "lc-go lc-wide", unanswered() >= 0 ? "Next" : "See result", press);
      if (C.live()) b.focus({preventScroll: true});
      lesson.status(parent);
    };

    /* --- the panel that opens on hover, keyboard focus or a long press ------------------------ */
    var body = C.el(null, "div", "lc-body"), panel = null, holding = null;
    root.insertBefore(body, root.querySelector(".lc-foot"));
    function hide() {
      clearTimeout(holding);
      if (panel && panel.parentNode) panel.parentNode.removeChild(panel);
      panel = null;
    }
    /* Show fill(panel) by target while it is pointed at; tap: a tap opens it as well. Returns
       whether the last touch was a long press (its click then does nothing else). */
    lesson.hint = function (target, fill, tap) {
      var long = false;
      function show() {
        hide();
        panel = C.el(root, "div", "lc-peek");
        panel.setAttribute("role", "tooltip");
        fill(panel);
        if (!panel.firstChild) {
          hide();
          return;
        }
        var at = target.getBoundingClientRect(), box = root.getBoundingClientRect();
        var edge = Math.max(12, box.width - panel.offsetWidth - 12);
        panel.style.left = Math.max(12, Math.min(at.left - box.left, edge)) + "px";
        panel.style.top = at.top - box.top + (at.height || 0) + 6 + "px";
      }
      function touch(ev) { return ev.pointerType === "touch"; }
      target.addEventListener("pointerenter", function (ev) { if (!touch(ev)) show(); });
      target.addEventListener("pointerleave", function (ev) {
        clearTimeout(holding);
        if (!touch(ev)) hide();
      });
      target.addEventListener("focus", function () { if (!long) show(); });
      target.addEventListener("blur", hide);
      target.addEventListener("pointerdown", function (ev) {
        long = false;
        clearTimeout(holding);
        if (!touch(ev)) return;
        holding = setTimeout(function () {
          long = true;
          show();
        }, 450);
      });
      ["pointerup", "pointercancel"].forEach(function (type) {
        target.addEventListener(type, function () { if (!long) clearTimeout(holding); });
      });
      target.addEventListener("contextmenu", function (ev) { if (long) ev.preventDefault(); });
      if (tap) target.addEventListener("click", show);
      return function () { return long; };
    };
    if (o.tabs) {
      rail = C.el(null, "div", "lc-rail");
      root.insertBefore(rail, body);
      rail.setAttribute("role", "group");
      rail.setAttribute("aria-label", "Parts of the lesson");
      ideas.forEach(function (idea, i) {
        var pressing = null, b = C.button(rail, "lc-tab", "", function () {
          if (!pressing || !pressing()) open(i);
        });
        C.el(b, "b", "", idea.label);
        C.el(b, "span");
        pressing = lesson.hint(b, function (box) { draw.peek(box, i, lesson); });
        tabs.push(b);
      });
      tabs.push(C.button(rail, "lc-tab lc-full", o.tabs, whole));
    }
    var corner = C.el(root.querySelector(".lc-hero") || root, "div", "lc-switches");
    buttons.voice = C.button(corner, "lc-switch lc-hide", "Voice", function () { turnOn("voice"); });
    buttons.voice.title = "Voice Answer on this card";
    buttons.auto = C.button(corner, "lc-switch lc-hide", "Auto", function () { turnOn("auto"); });
    buttons.auto.title = "Auto Flip on this card";
    buttons.left = C.el(buttons.auto, "span", "lc-left");

    /* A teacher's note, or new ticks, on an answer that is on screen, or was. */
    function noted(line) {
      if (line) state.line = line;
      T.save(state);
      if (closing !== null && !awaited()) end();
      else if (!root.isConnected) return;
      else if (full || done(index)) paint();
      else if (draw.aside) draw.aside();
    }
    function pause(on) {
      paused = on;
      if (playing >= 0 && player) player[paused ? "pause" : "resume"]();
      if (paused) {
        clearTimeout(waiting);
        clearTimeout(counting);
      } else if (!moved && playing < 0 && !phase) read(1);
      else count();
      if (draw.pause) draw.pause(on);
      sound();
    }

    /* An answer said aloud: Omnia is told what the card counts in it. */
    function said(i) {
      var counts = counted(i, marks[i].text);
      delete state.typed[i];
      T.save(state);
      if (!counts.short) return;
      marks[i].short = true;
      tell("count", {index: i, short: true, unmet: counts.unmet || []}, function (r) {
        if (!r || !r.mark) return;
        merge(i, r.mark, false);
        noted();
      });
    }

    /* --- what Omnia says ------------------------------------------------------------------- */
    window.omniaLesson = {take: function (message) {
      var d = message || {}, here = d.index === index && !full;
      if (!root.isConnected || back && d.type !== "note") return;
      if (d.type === "listening") {
        hearing = here;
        speaking = checking = false;
        sound();
      } else if (d.type === "speaking" || d.type === "checking") {
        speaking = here && d.type === "speaking";
        checking = here && d.type === "checking";
        if (checking) hearing = false;
        sound();
      } else if (d.type === "note" && marks[d.index]) {
        merge(d.index, d, false);
        noted(d.line);
      } else if (d.type === "deaf") {
        if (here) hearing = again = speaking = checking = false;
        sound();
      } else if (d.type === "mark" && ideas[d.index]) {
        if (!marks[d.index]) {
          if (here) {
            phase = "";
            leave();
          }
          moved = true;
          merge(d.index, d, true);
          said(d.index);
          if (!here || !o.quiet) paint();
          if (here) go();
        } else {
          merge(d.index, d, false);
          grade();
        }
      } else if (d.type === "again") {
        again = here;
        hearing = false;
        sound();
      } else if (d.type === "tick") {
        seconds(phase && typeof d.seconds === "number" && d.seconds > 0 ? d.seconds : null);
      } else if (d.type === "expire") {
        if (here && !marks[index]) answer(written(), null, true, !d.listened);
      } else if (d.type === "next") {
        if (here) goOn();
      } else if (d.type === "pause") {
        pause(!!d.on);
      } else if (d.type === "enter") {
        var on = document.activeElement;   /* Anki took the key from what opens over the card */
        if (!lesson.over && on && on.classList && on.classList.contains("lc-opener")) on.click();
        else press();
      }
    }};

    /* --- off it goes ------------------------------------------------------------------------ */
    /* Seconds to read the title and the task, then the first idea. */
    function read(n) {
      if (!root.isConnected || moved || paused) return;
      if (n <= 0) {
        run(index);
        if (!intro) reach();
        return;
      }
      if (draw.soon) draw.soon(n);
      else if (player) lesson.progress(0, "Starts in " + n);
      waiting = setTimeout(function () { read(n - 1); }, 1000);
    }
    if (o.look === "auto") root.classList.add("lc-auto");
    if (back) root.classList.add("lc-turned");
    listen(lesson, root);
    index = back ? firstMissed() : state.begun ? Math.min(state.at, ideas.length - 1) : 0;
    if (!back) T.save(state);
    switches({auto: T.auto()});
    if (!back && state.begun) resume();
    else paint();
    if (card) begin();
    if (!back && !moved) read(player || opening ? o.readSeconds : 0);
    return lesson;
  };
  return C;
})();
