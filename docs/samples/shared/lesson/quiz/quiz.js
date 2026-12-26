/* A quiz lesson on the code board: a round of questions of one lesson, asked in order.
   Written in docs/samples/shared/lesson/quiz/quiz.js: edit it there. It uses the player
   (IELTSAudio), LessonCard, LessonDesk, LessonFree, LessonStudy and LessonFigure, which come before it.
   The teacher opens the round, a short silence follows, then the first question. What each
   answered question taught stays on the left. Fields (elements lq-d-<name>): Opening: sentences,
   a || b, with one clip each in Opening audio; Figures: pictures, named by their place; Ideas:
     before: what an earlier round taught (above the first question, any number)
     linked: yes, there too, when each question uses the one before it: the card then says so
     ## label | question          then code between two lines of ```, and
     step: label | text           a worked step, any number; "?" for its text: left out
     figure: 1    after: 2        pictures of the question, of the answer ("1, 2": both)
     why: ...    recap: ...       why the answer is right; what to keep of it, one line
   and how it is answered, one of:
     * the right option    - another one    because: why that one is right, or wrong (under it)
     answer: about 8 GB    value: 8    near: 5% or 0.5    also: 8.0 || eight    one value, typed
     1. first line    2. second line                                            lines to order
     say: a full answer    check: a fact it states (one a line, at most 8)      an open question
   A line may hold <b>, <i>, <sub>, <sup>, `code` and \( maths \); \u21b5 is a new line in code. */
window.QuizLesson = (function () {
  var C = window.LessonCard, D = window.LessonDesk, F = window.LessonFree, L = window.LessonFigure, A = window.IELTSAudio, Q = {};
  var LINE = /^(before|linked|step|figure|after|why|recap|because|answer|value|near|also|say|check):\s*(.*)$/;
  var MANY = /^(before|step|check)$/, NUMBERS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"];

  function node(name) { return document.getElementById("lq-d-" + name); }
  function raw(name) { return node(name) ? C.clean(node(name).textContent.replace(/\u00a0/g, " ")) : ""; }
  /* The words of a line's HTML. */
  function plain(html) {
    var box = document.createElement("div");
    box.innerHTML = html;
    return C.clean(box.textContent.replace(/\u00a0/g, " ").replace(/`/g, "").replace(/\u21b5/g, " "));
  }
  /* A line's HTML in parent, `code` as code. */
  function rich(parent, html) {
    parent.innerHTML = html.replace(/`([^`]+)`/g, function (_, code) {
      return "<code>" + code.replace(/ ?\u21b5/g, "\n") + "</code>";
    }).replace(/\s*\u21b5\s*/g, "<br>");
    return parent;
  }
  var setting = Promise.resolve();
  /* Maths drawn after the card was: Anki sets only what is there when the card is shown. */
  function maths(box) {
    var M = window.MathJax;
    if (!M || !M.typesetPromise || !/\\[(\[]/.test(box.textContent)) return;
    setting = setting.then(function () { return M.typesetPromise([box]); }).catch(function () { /* left as text */ });
  }

  /* The lines of the field: {text, html}, or {code} for what stands between two ```. */
  function rows(box) {
    var code = null, found = [];
    String(box ? box.innerHTML : "").replace(/<\/(div|p|li|pre)>|<br[^>]*>|<(div|p|li|pre)[^>]*>/gi, "\n").split("\n").forEach(function (line) {
      var text = plain(line);
      if (/^\s*```/.test(line.replace(/<[^>]*>|&nbsp;/g, ""))) {
        if (code) found.push({code: code.join("\n")});
        code = code ? null : [];
      } else if (code) code.push(line.replace(/&nbsp;/g, " "));
      else if (text) {
        var html = line.replace(/&nbsp;/g, " ").trim();
        /* A line that opens with a tag is read by its words where its first sign matters. */
        found.push({text: text, html: /^</.test(html) && /^(##|[*-] |\d+[.)] |[a-z]+: )/.test(text) ?
          text.replace(/&/g, "&amp;").replace(/</g, "&lt;") : html});
      }
    });
    if (code) found.push({code: code.join("\n")});
    return found;
  }
  function places(text) {
    return (String(text || "").match(/\d+/g) || []).map(Number);
  }
  /* A value as it is written: {n, percent}, or null. Units and thousands are read over; a comma is
     a decimal point (0,25), or parts thousands (1,000); a fraction is 1/4 or Fraction(1, 4). */
  function value(text) {
    var s = C.clean(text).toLowerCase().replace(/\u2212/g, "-").replace(/^[\u2248~=$\u20ac\u00a3 ]+/, "");
    var two = /^([-+]?[\d.]+)\s*\/\s*([\d.]+)$/.exec(s) || /^fraction\(\s*([-+]?\d+)\s*,\s*(\d+)\s*\)$/.exec(s);
    if (two) return Number(two[2]) ? {n: two[1] / two[2]} : null;
    s = s.replace(/^([-+]?[1-9]\d{0,2})((?:,\d{3})+)(?!\d)/, function (_, first, rest) { return first + rest.replace(/,/g, ""); })
      .replace(/^([-+]?\d*),(?=\d)/, "$1.");
    var one = /^([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)\s*(%?)\D*$/.exec(s);
    return one ? {n: parseFloat(one[1]), percent: !!one[2]} : null;
  }
  function squash(text) { return C.fold(text).replace(/ /g, ""); }

  /* The round as the note holds it: {questions, before, problems}. */
  Q.read = function () {
    var now = null, before = [], linked = false, problems = [], questions = [];
    rows(node("ideas")).forEach(function (row) {
      var head = row.text && /^##\s*([^|]*)(?:\|\s*(.*))?$/.exec(row.html), pair = row.text && LINE.exec(row.html);
      var option = row.text && /^([*-])\s+(.*)$/.exec(row.html), line = row.text && /^\d+[.)]\s+(.*)$/.exec(row.html);
      if (head) {
        now = {label: plain(head[1]), html: head[2] || head[1], code: [], options: [], lines: [], step: [], check: []};
        questions.push(now);
      } else if (pair && pair[1] === "before") before.push(pair[2]);
      else if (pair && pair[1] === "linked") linked = /^yes/i.test(pair[2]);
      else if (!now) problems.push("Ideas: \u201c" + (row.text || "code").slice(0, 40) + "\u201d stands before the first ##");
      else if (row.code !== undefined) now.code.push(row.code);
      else if (pair && pair[1] === "because") (now.options[now.options.length - 1] || {}).because = pair[2];
      else if (pair && MANY.test(pair[1])) now[pair[1]].push(pair[2]);
      else if (pair) now[pair[1]] = pair[2];
      else if (option) now.options.push({html: option[2], text: plain(option[2]), right: option[1] === "*"});
      else if (line) now.lines.push(line[1]);
      else now.html += " " + row.html;
    });
    questions.forEach(function (q, i) {
      function wrong(what) { problems.push("\u201c" + (q.label || i + 1) + "\u201d " + what); }
      q.label = q.label || String(i + 1);
      q.question = plain(q.html);
      if (/^(true|false)$/i.test(q.answer || "") && !q.options.length) {
        q.options = ["True", "False"].map(function (word) {
          return {html: word, text: word, right: word.toLowerCase() === q.answer.toLowerCase(), stays: true};
        });
      }
      if (q.options.length) {
        q.kind = "choice";
        var texts = q.options.map(function (one) { return C.fold(one.text); });
        if (q.options.filter(function (one) { return one.right; }).length !== 1) wrong("needs one right option, marked *");
        if (texts.some(function (text, k) { return texts.indexOf(text) !== k; })) wrong("has two options that read the same");
      } else if (q.lines.length > 1) q.kind = "order";
      else if (q.check.length) {
        q.kind = "open";
        if (!q.say) wrong("has no say: line, a full answer");
      } else if (q.answer) {
        var key = value(q.value || plain(q.answer));
        q.kind = key ? "number" : "text";
        q.key = key ? key.n : null;
        q.near = !key || !q.near ? 0 : /%/.test(q.near) ? Math.abs(key.n) * parseFloat(q.near) / 100 : parseFloat(q.near) || 0;
      } else wrong("has nothing to answer: options, answer:, lines or check:");
    });
    if (!questions.length) problems.push("No questions in Ideas: each starts with ## label | question");
    [["title", "Title", "what this lesson is"], ["context", "Context", "the situation"], ["opening", "Opening", "what the teacher says first"]].forEach(function (one) {
      if (!raw(one[0])) problems.push("The " + one[1] + " field is empty: " + one[2]);
    });
    return {questions: questions.filter(function (q) { return q.kind; }).slice(0, 20), before: before, linked: linked, problems: problems};
  };

  /* Code with the number of each line at its left, when the question's words speak of a line
     ("line 7"). Counted from 1, or from where the code's own comments (# line 7) say; none at all
     where the numbers would not be the ones meant. */
  function numbered(code, words) {
    var spoken = (words.match(/\blines?\s+\d+/gi) || []).map(function (one) { return Number(/\d+/.exec(one)[0]); });
    var lines = code.split("\n"), first = null, open = [];
    lines.forEach(function (line, k) {
      var own = /(?:#|\/\/|--)\s*line\s+(\d+)\b/i.exec(line.replace(/<[^>]*>/g, ""));
      if (own) first = first === null || first === own[1] - k ? own[1] - k : NaN;
    });
    if (first === null) first = 1;
    var last = first + lines.length - 1;
    if (!spoken.length || !(first > 0) || spoken.some(function (n) { return n < first || n > last; })) return code;
    return '<span class="lc-numbered">' + lines.map(function (line, k) {
      /* A colour that runs over the end of a line is closed there, and goes on in the next. */
      var before = open.join("");
      (line.match(/<[^>]*>/g) || []).forEach(function (tag) { if (/^<\//.test(tag)) open.pop(); else if (!/\/>$/.test(tag)) open.push(tag); });
      var after = open.slice().reverse().map(function (tag) { return "</" + /^<([a-z0-9]+)/i.exec(tag)[1] + ">"; }).join("");
      return '<span class="lc-code-line" data-n="' + (first + k) + '">' + before + line + after + (k < lines.length - 1 ? "\n" : "") + "</span>";
    }).join("") + "</span>";
  }

  /* A number of its own for text, to shuffle by. */
  function seed(text) {
    return text.split("").reduce(function (sum, c) { return (sum * 31 + c.charCodeAt(0)) % 1000003; }, 7);
  }

  /* o: card (its name) and its settings, cfg. */
  Q.start = function (o) {
    var root = document.getElementById("lc");
    if (!root || !C || !D || !F || !L || !A) return null;
    var cfg = o.cfg, round = Q.read(), questions = round.questions, problems = round.problems;
    var card = window.omniaCard && window.omniaCard.card_id ? window.omniaCard : null;
    var whose = card ? "card:" + card.card_id : "note:" + raw("id");
    /* The options in another order at each review, and the same on both sides of one. */
    questions.forEach(function (q, i) {
      var all = q.options.length ? q.options : q.lines.map(function (_, k) { return k; });
      var by = seed(whose + ":" + (card && card.reps || 0) + ":" + i);
      q.shown = q.options[0] && q.options[0].stays ? all : C.shuffled(all, by);
      if (q.kind === "order" && q.shown.every(function (k, at) { return k === at; })) q.shown.push(q.shown.shift());
    });
    var opening = {lines: C.parts(raw("opening")), clips: A.clips("opening")};
    if (opening.lines.length && opening.clips.length !== opening.lines.length) {
      problems.push(opening.clips.length ? "Opening audio has not one clip for each sentence: clear it and generate it again" :
        "No audio yet (Opening audio): make it with Smart Notes");
      opening.clips = [];
    }
    problems.forEach(function (text) { C.el(root.querySelector(".lc-problems"), "p", "", text); });
    if (!questions.length) return null;
    heading();
    var lesson = null, turn = null, left = null, large = {root: root, lesson: function () { return lesson; }};
    var path = C.el(root.querySelector(".lc-hero"), "ol", "lc-path");
    path.setAttribute("aria-label", "Your way through the round");

    /* A lesson's name as it stands in a sentence: up to its colon, its first The small. */
    function subject(name) {
      return name.replace(/:\s.*$/, "").replace(/[:.\s]+$/, "").replace(/^(The|An?) /, function (word) { return word.toLowerCase(); });
    }
    /* Which lesson and round this is, and what is asked, in the card's own words. */
    function heading() {
      var kind = document.getElementById("lc-kind"), number = /^0*(\d+)\b[.: ]*(.*)$/.exec(raw("module")), where = /(\d+)\D+(\d+)/.exec(raw("round"));
      if (number || raw("module")) kind.textContent += " \u00b7 " + (number ? "Lesson " + number[1] : raw("module"));
      if (where && where[2] > 1) kind.textContent += " \u00b7 Round " + where[1] + " of " + where[2];
      var n = questions.length, long = questions.reduce(function (sum, q) {
        return sum + ({choice: 35, text: 45, number: 60, order: 50, open: 90})[q.kind] + (q.code.length ? 20 : 0);
      }, 20), minutes = Math.max(1, Math.round(long / 60));
      document.getElementById("lc-task").textContent = (NUMBERS[n] || n) + (n > 1 ? " questions" : " question") +
        (n > 1 && round.linked ? ", each built on the last." : number && number[2] ? " about " + subject(number[2]) + "." : ".") +
        " About " + minutes + (minutes > 1 ? " minutes." : " minute.");
    }
    /* All that the learner sees of a question, in words: its code, its steps, what its pictures show. */
    function asked(q) {
      return [q.question].concat(q.code.map(function (code) { return plain(code.replace(/\n/g, " \u21b5 ")); }),
        q.step.map(function (step, k) { return "Step " + (k + 1) + ": " + plain(step.replace(/\s*\|\s*/, ": ")); }),
        places(q.figure).map(function (n) {
          return "Picture: " + ((drawings()[n - 1] || {getAttribute: function () { return ""; }}).getAttribute("alt") || "not described");
        })).join("\n");
    }
    function drawings() { return node("figures") ? node("figures").querySelectorAll("img, svg") : []; }
    var ideas = questions.map(function (q) {
      var idea = {label: q.label, question: asked(q), context: raw("title") + ". " + q.question, role: "Learning Quiz: " + raw("track")};
      if (q.kind === "choice") {
        idea.options = q.shown.map(function (one) { return one.text; });
        idea.answer = (q.options.filter(function (one) { return one.right; })[0] || {}).text || "";
      } else if (q.kind === "order") {
        idea.kind = "order";
        idea.lines = q.shown.map(function (k) { return plain(q.lines[k]); });
        idea.answer = q.lines.map(function (_, k) { return q.shown.indexOf(k) + 1; }).join(" ");
      } else if (q.kind === "open") {
        idea.free = idea.facts = true;
        idea.checks = q.check.map(plain).slice(0, 8);
        idea.full = plain(q.say || "");
      } else {
        idea.answer = q.kind === "number" ? String(q.key) : plain(q.answer);
        idea.accepts = C.parts(plain(q.also || "")).concat(q.kind === "number" ? [plain(q.answer)] : []);
        if (q.kind === "number") {
          idea.kind = "number";
          idea.near = q.near;
        }
      }
      return idea;
    });
    function judge(idea, text) {
      if (idea.kind === "order") return text === idea.answer;
      if ([idea.answer].concat(idea.accepts || []).some(function (form) { return squash(form) === squash(text); })) return !!text;
      var said = idea.kind === "number" ? value(text) : null, key = Number(idea.answer);
      function near(n) { return Math.abs(n - key) <= Math.max(idea.near, 1e-9 * Math.max(Math.abs(n), Math.abs(key))); }
      return !!said && (near(said.n) || !!said.percent && near(said.n / 100));
    }

    /* --- the board at the left: what was learned -------------------------------------------- */
    function board(title) {
      C.clear(left);
      if (round.before.length) {
        C.el(left, "p", "lc-label", "From the rounds before");
        var old = C.el(left, "ul", "lc-before");
        round.before.forEach(function (line) { rich(C.el(old, "li"), line); });
      }
      C.el(left, "p", "lc-label", title);
      var list = C.el(left, "ol", "lc-known"), begun = root.classList.contains("lc-begun");
      questions.forEach(function (q, i) {
        var m = lesson.mark(i), done = lesson.done(i) && begun, here = begun && i === lesson.index();
        var row = C.el(list, "li", here ? "lc-now" : done ? "" : "lc-wait");
        if (here) row.setAttribute("aria-current", "step");
        if (!done) {
          row.textContent = q.label;
          return;
        }
        var b = C.button(row, "lc-row", "", function () { lesson.open(i); });
        F.sign(b, m ? C.tone(m) : "a");
        C.el(b, "b", "", q.label);
        if (q.recap) rich(C.el(b, "span", "lc-brief"), q.recap);
        lesson.hint(b, function (box) {
          rich(C.el(box, "p"), q.html);
          answer(C.el(box, "div"), q);
        });
      });
      C.button(left, "lc-fullb", "Full lesson", lesson.whole);
      steps();
      maths(left);
    }
    /* The way through the round, on the board at the top. */
    function steps() {
      C.clear(path);
      questions.forEach(function (_, i) {
        var m = lesson.mark(i), tone = m ? C.tone(m) : "", begun = root.classList.contains("lc-begun");
        var step = C.el(path, "li", tone ? "lc-t-" + tone : begun && i === lesson.index() && !lesson.ended() ? "lc-now" : "");
        if (m) F.sign(step, tone);
        else step.textContent = String(i + 1);
      });
    }

    /* --- the question ---------------------------------------------------------------------- */
    function pictures(parent, which) {
      L.pictures(parent, node("figures"), which, large);
    }
    function prompt(side, i, q) {
      C.el(side, "p", "lc-label", "Question " + (i + 1) + " of " + questions.length + (lesson.done(i) ? " \u00b7 " + q.label : ""));
      rich(C.el(side, "p", "lc-question" + (q.question.length > 160 ? " lc-long-q" : "")), q.html);
      given(side, q);
    }
    /* What the question is asked about: its code, its worked steps, its pictures. */
    function given(side, q) {
      var words = plain([q.html, q.why, q.say, q.answer].concat(q.check, q.step, q.options.map(function (one) { return one.html + " " + (one.because || ""); })).join(" "));
      q.code.forEach(function (code) {
        var pre = C.el(side, "pre", "lc-code");
        pre.innerHTML = numbered(code, words);
        L.code(pre, large);
      });
      if (q.step.length) {
        var list = C.el(side, "ol", "lc-worked");
        q.step.forEach(function (step) {
          var part = /^([^|]*)\|\s*(.*)$/.exec(step), row = C.el(list, "li");
          if (part) rich(C.el(row, "b"), part[1]);
          var text = part ? part[2] : step;
          if (text.trim() === "?") C.el(row, "span", "lc-gap", "?");
          else rich(C.el(row, "span"), text);
        });
      }
      pictures(side, q.figure);
    }
    function options(side, i, q, m) {
      var box = C.el(side, "div", "lc-options");
      q.shown.forEach(function (one, k) {
        var picked = m && m.option === k, b = C.button(box, "lc-option" + (!m ? "" : one.right ? " lc-right" : picked ? " lc-wrong" : " lc-rest"), "",
          function () { if (!m) lesson.pick(k); });
        if (m) b.disabled = true;
        if (m && (one.right || picked)) F.sign(b, one.right ? "g" : "a");
        else C.el(b, "kbd", "", String(k + 1));
        var words = C.el(b, "span");
        rich(C.el(words, "span"), one.html);
        if (m && one.because) rich(C.el(words, "small"), one.because);
      });
      if (!m) F.unsure(box, lesson, "0");
    }
    /* What the learner did beside a wrong pick, for the whole lesson: why it is not right. */
    function reason(parent, q, m) {
      var one = q.kind === "choice" && !m.right ? q.shown[m.option] : null;
      if (one && one.because) rich(F.small(parent, ""), one.because);
    }
    /* The lines tapped so far, kept with the attempt: the card may be drawn again at any moment. */
    function tapped(i, now) {
      var taps = lesson.kept.taps = lesson.kept.taps || {};
      if (now) {
        taps[i] = now;
        lesson.keep();
      }
      return taps[i] || [];
    }
    /* Lines tapped in the order they go; the last one is the answer. */
    function lines(side, i, q) {
      var box = C.el(side, "div", "lc-options"), sofar = tapped(i);
      q.shown.forEach(function (k, at) {
        var place = sofar.indexOf(at), b = C.button(box, "lc-option" + (place < 0 ? "" : " lc-tapped"), "", function () { tap(i, q, at); });
        C.el(b, "kbd", "", String(at + 1));
        rich(C.el(b, "span"), q.lines[k]);
        if (place >= 0) C.el(b, "b", "lc-nth", String(place + 1));
      });
      if (sofar.length) {
        C.button(box, "lc-unsure", "Start over", function () {
          tapped(i, []);
          lesson.redraw();
        });
      } else F.unsure(box, lesson, "0");
    }
    function tap(i, q, at) {
      var sofar = tapped(i);
      if (sofar.indexOf(at) >= 0 || at >= q.shown.length) return;
      sofar = tapped(i, sofar.concat(at));
      if (sofar.length < q.shown.length) lesson.redraw();
      else lesson.give(sofar.map(function (one) { return one + 1; }).join(" "));
    }
    function ask(side, i, q) {
      prompt(side, i, q);
      if (q.kind === "choice") options(side, i, q, null);
      else if (q.kind === "order") {
        F.small(side, "Tap the lines in the order they go, or press their numbers.");
        lines(side, i, q);
      } else if (q.kind === "open") {
        var show = F.turn(side, lesson, {typed: true, goal: cfg.GOOD_SECONDS, hint: "Type your answer"}), instead = F.instead(side, lesson);
        turn = function (state) {
          instead(state);
          show(state);
        };
        return;
      } else {
        lesson.box(side, q.kind === "number" ? "Type one value" : "Type your answer");
        F.unsure(side, lesson);
      }
      lesson.status(side);
    }

    /* --- its answer --------------------------------------------------------------------------- */
    /* The right answer of q, as short as it goes. */
    function answer(parent, q) {
      if (q.kind === "order") {
        var list = C.el(parent, "ol", "lc-ordered");
        q.lines.forEach(function (line) { rich(C.el(list, "li"), line); });
      } else rich(C.el(parent, "p", "lc-strong"), q.kind === "choice" ? q.options.filter(function (one) { return one.right; })[0].html : q.kind === "open" ? q.say || "" : q.answer);
    }
    /* What the learner answered beside it: words, or the lines in their order. */
    function mine(parent, q, m) {
      if (q.kind !== "order" || !m.text) {
        F.mine(parent, m, !m.said && q.kind !== "choice");
        return;
      }
      var list = C.el(parent, "ol", "lc-ordered lc-mine");
      places(m.text).forEach(function (at, k) {
        var row = C.el(list, "li"), line = q.shown[at - 1];
        F.sign(row, line === k ? "g" : "a");
        rich(C.el(row, "span"), q.lines[line] || "");
      });
    }
    function shown(side, i, q) {
      var m = lesson.mark(i) || {free: q.kind === "open", ticks: [], text: ""};
      prompt(side, i, q);
      if (q.kind === "choice") options(side, i, q, m);
      F.verdict(side, m, q.kind === "open" ? {g: "All that matters is there", h: "Nearly there", a: "Not yet", pending: m.said ? "Heard" : "Handed in"} :
        {g: "Right", h: "Right, but slow", a: {choice: "Not this one", order: "Not this order", text: "Not this word"}[q.kind] || "Not this value"});
      if (q.kind === "open") {
        F.mine(side, m, !m.said);
        F.checks(side, i, lesson);
        F.note(side, m, lesson, {attempt: "Say one thing you are sure of first, then add to it."});
        var model = C.el(side, "div", "lc-model");
        C.el(model, "p", "lc-label", "A full answer");
        answer(model, q);
      } else if (q.kind !== "choice") {
        if (m.text && !m.right) mine(side, q, m);
        C.el(side, "p", "lc-label", q.kind === "order" ? "The right order" : "The answer");
        answer(side, q);
      }
      if (q.why) rich(C.el(side, "p", "lc-why"), q.why);
      pictures(side, q.after);
      lesson.next(C.el(side, "div", "lc-onward"));
    }

    /* --- what is on the board --------------------------------------------------------------- */
    var desk = D.of({root: root, opening: opening, who: "Your teacher", first: "First question", pause: cfg.OPENING_PAUSE_SECONDS});
    function first(box) {
      var sides = desk.sides(box), picks = questions.every(function (q) { return q.kind === "choice"; });
      left = sides.left;
      board("What you will know at the end");
      desk.opening(sides.right, ["Read the question. Answer it in your head first.",
        picks ? "Pick an answer: click it, press its number, or say it." : "Then pick it, type it or say it, as the question asks.",
        "Read why, then go on. What you learned stays on the card."]);
    }
    function stage(box) {
      var sides = desk.sides(box), i = lesson.index(), q = questions[i];
      desk.over();
      turn = null;
      left = sides.left;
      board("What you know so far");
      if (lesson.done(i)) shown(sides.right, i, q);
      else ask(sides.right, i, q);
      maths(sides.right);
    }
    function whole(box) {
      steps();
      var hints = {};
      if (!lesson.ended()) F.halfway(box, lesson);
      F.pair(box, function (at) { C.el(at, "b", "", "The lesson"); }, function (at) { C.el(at, "p", "lc-strong", opening.lines.join(" ")); });
      questions.forEach(function (q, i) {
        var m = lesson.mark(i);
        F.pair(box, function (at) {
          if (!lesson.done(i)) {
            C.el(at, "b", "lc-small", "Question " + (i + 1) + ": " + q.label);
            return;
          }
          var b = C.button(at, "lc-row", "", function () { lesson.open(i); });
          if (m) F.sign(b, C.tone(m));
          rich(C.el(b, "b"), q.html);
          given(at, q);
          if (!m) return;
          if (m.text || m.own) mine(at, q, m);
          else F.small(at, "No answer");
          reason(at, q, m);
          F.under(at, i, lesson, hints);
        }, function (at) {
          if (!lesson.done(i)) {
            F.small(at, "Not answered yet");
            return;
          }
          C.el(at, "p", "lc-label", q.kind === "open" ? "A full answer" : q.kind === "order" ? "The right order" : "The answer");
          answer(at, q);
          if (q.why) rich(F.small(at, ""), q.why);
        });
      });
      maths(box);
    }
    function taken(draw) {
      return function (box, now) {
        lesson = now;
        desk.use(now);
        draw(box);
      };
    }
    lesson = C.start({
      root: root, id: whose + ":" + o.card, look: cfg.LOOK, inOrder: true, boxed: true, unit: "question",
      readSeconds: desk.seconds(cfg.READ_SECONDS), questionSeconds: cfg.AUTO_QUESTION_SECONDS, answerSeconds: cfg.AUTO_ANSWER_SECONDS,
      ideas: ideas, judge: judge, given: F.given, tabs: "",
      draw: {opening: taken(first), stage: taken(stage), whole: taken(whole), soon: desk.soon,
        score: taken(function (parent) { F.score(parent, lesson, function (i) { return questions[i].label; }, "question"); }),
        aside: function () { board("What you know so far"); },
        key: function (key) {
          var i = lesson.index(), q = questions[i];
          if (key === "0" && /^(choice|order)$/.test(q.kind)) lesson.pick(null);
          else if (q.kind === "order" && /^[1-9]$/.test(key) && key <= q.shown.length) tap(i, q, key - 1);
          else return false;
          return true;
        },
        turn: function (state) {
          root.classList.toggle("lc-hearing", !!(state.hearing || state.speaking));
          if (turn) turn(state);
          var b = root.querySelector(".lc-onward .lc-wide");
          if (b && state.closing) b.textContent = "Waiting for the teacher\u2019s note";
        }},
      player: opening.clips.length ? desk.list.player(function (i) { return i ? [] : desk.items(); }) : null
    });
    A.replayWith(function () { if (!root.classList.contains("lc-begun")) lesson.replay(); });
    if (window.LessonStudy) window.LessonStudy.attach(lesson, root);
    return lesson;
  };
  return Q;
})();
