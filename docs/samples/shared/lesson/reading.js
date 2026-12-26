/* A reading lesson: the Ideas field read once, drawn as Main idea, Find the sentence or True or
   False: the whole passage on the left, the questions on the right, which are also the way
   around. Written in docs/samples/shared/lesson/reading.js: edit it there. It uses the kit
   (IELTSKit) and LessonCard, which come before it. A paragraph:
     ## A | Rain with nowhere to go           its letter and its heading
     When heavy rain falls on a city, ...     its sentences, one a line
     * Roads and car parks do not let ...     the sentence find: says in other words
     key: the sentence that carries the main idea
     find: a sentence of the paragraph in other words
     pairs: hard surfaces = roads and car parks || full != dry    the same, or the opposite
     judge: a statement      answer: TRUE, FALSE or NOT GIVEN (or YES, NO, NOT GIVEN)
     evidence: the words that decide it, for NOT GIVEN the closest ones      why: one line
     word: hollow = a low place in the ground      a word worth knowing      vi: ...
   Above the first paragraph: spare: a heading that fits none; scale: ynng (else read from the
   answers). A paragraph without key, find or judge is no question on that card. */
window.ReadingLesson = (function () {
  var K = window.IELTSKit, C = window.LessonCard, R = {};
  var KEYS = ["key", "find", "pairs", "judge", "answer", "evidence", "why", "word", "vi", "spare",
    "scale"];
  var SCALES = {tfng: ["TRUE", "FALSE", "NOT GIVEN"], ynng: ["YES", "NO", "NOT GIVEN"]};

  function upper(text) { return C.clean(text).toUpperCase(); }
  /* {paragraphs: [{letter, heading, sentences, star, ...}], spares, scale}. */
  R.read = function () {
    var found = C.parse(document.getElementById("ie-d-ideas"), KEYS);
    function all(values, key) {
      return (values[key] || []).reduce(function (list, v) { return list.concat(C.parts(v)); }, []);
    }
    var paragraphs = found.ideas.map(function (idea, i) {
      function one(key) { return (idea.values[key] || [""])[0]; }
      var star = idea.lines.findIndex(function (l) { return l.sign === "*"; });
      return {letter: idea.label || String.fromCharCode(65 + i), heading: idea.rest, star: star,
        sentences: idea.lines.map(function (l) { return l.text; }), key: one("key"),
        find: one("find"), judge: one("judge"), answer: upper(one("answer")), why: one("why"),
        evidence: one("evidence"), vi: one("vi"),
        words: all(idea.values, "word").map(function (w) {
          var at = w.indexOf("=");
          return {word: w.slice(0, at).trim(), means: w.slice(at + 1).trim()};
        }).filter(function (w) { return w.word && w.means; }),
        pairs: all(idea.values, "pairs").map(function (p) {
          var cut = /^(.*?)\s*(!?=)\s*(.*)$/.exec(p);
          return cut && {asked: cut[1], same: cut[2] === "=", said: cut[3]};
        }).filter(Boolean)};
    });
    var scale = ((found.values.scale || [""])[0] || "").toLowerCase();
    if (!SCALES[scale]) {
      scale = paragraphs.some(function (p) { return /^(YES|NO)$/.test(p.answer); }) ? "ynng" : "tfng";
    }
    return {paragraphs: paragraphs, spares: all(found.values, "spare"), scale: scale};
  };
  /* The place of the sentence that holds words, or -1. */
  function holding(sentences, words) {
    var want = C.fold(words, true);
    return !want ? -1 : sentences.findIndex(function (s) {
      var text = C.fold(s, true);
      return text.indexOf(want) >= 0 || want.indexOf(text) >= 0;
    });
  }

  /* The three exercises: which paragraphs ask, what, and which sentence answers. */
  var EXERCISES = {
    idea: {
      kind: "Main idea", task: "Choose the heading that fits each paragraph.",
      asks: function (p) { return p.heading; },
      question: function (p) { return "Paragraph " + p.letter; },
      at: function (p) { return holding(p.sentences, p.key); }
    },
    find: {
      kind: "Find the sentence",
      task: "Each line says a sentence of the passage in other words. Click that sentence.",
      asks: function (p) { return p.find && p.star >= 0; },
      question: function (p) { return p.find; },
      at: function (p) { return p.star; }
    },
    judge: {
      kind: "True, False, Not Given", task: "Do the statements agree with the passage?",
      asks: function (p) { return p.judge; },
      question: function (p) { return p.judge; },
      at: function (p) { return holding(p.sentences, p.evidence); }
    }
  };

  /* o: exercise ("idea", "find" or "judge"), and the card's settings, cfg. */
  R.start = function (o) {
    var root = document.getElementById("lc"), cfg = o.cfg, exercise = EXERCISES[o.exercise];
    if (!root || !K || !C || !exercise) return null;
    var read = R.read(), paragraphs = read.paragraphs, lesson = null;
    var kind = document.getElementById("lc-kind"), task = document.getElementById("lc-task");
    var views = o.exercise === "judge" && read.scale === "ynng";
    kind.textContent = "Reading: " + (views ? "Yes, No, Not Given" : exercise.kind);
    task.textContent = views ? "Do the statements agree with the writer's views?" : exercise.task;
    var asked = [];
    paragraphs.forEach(function (p, i) { if (exercise.asks(p)) asked.push(i); });
    /* An order of the note's own, the same at each showing. Find the sentence asks in it: in the
       passage's order, a question's number would say which paragraph to look in. */
    var seed = K.raw("id").split("").reduce(function (sum, c) {
      return (sum * 31 + c.charCodeAt(0)) % 1000003;
    }, 7);
    if (o.exercise === "find") asked = C.shuffled(asked, seed);
    var choices = SCALES[read.scale], names = [], problems = [];
    if (o.exercise === "judge") {
      asked.forEach(function (i) {
        if (choices.indexOf(paragraphs[i].answer) < 0) {
          problems.push("Paragraph " + paragraphs[i].letter + ": answer: should be " +
            choices.join(", "));
        }
      });
    }
    /* Find the sentence is answered by a sentence's place: A1, A2, B1... */
    paragraphs.forEach(function (p) {
      p.places = p.sentences.map(function (_, n) {
        names.push(p.letter + (n + 1));
        return names.length - 1;
      });
    });
    if (!asked.length) {
      problems.push("No paragraph of Ideas has " + {idea: "a heading", find:
        "a find: line and its * sentence", judge: "a judge: line"}[o.exercise] + " for this card");
    }
    problems.forEach(function (text) {
      C.el(root.querySelector(".lc-problems"), "p", "", text);
    });
    if (!asked.length) return null;

    function key(p) {
      return o.exercise === "idea" ? p.heading : o.exercise === "judge" ? p.answer :
        p.letter + (p.star + 1);
    }
    var headings = [];
    if (o.exercise === "idea") {
      headings = C.shuffled(paragraphs.map(function (p) { return p.heading; }).filter(Boolean)
        .concat(read.spares), seed);
    }
    var options = o.exercise === "idea" ? headings : o.exercise === "judge" ? choices : names;

    /* --- the passage ------------------------------------------------------------------------ */
    /* text in parent, the paragraph's words worth knowing given their meaning on hover (tap:
       and on a tap; where a tap picks the sentence, a long press). */
    function glossed(parent, text, p, tap) {
      var low = C.fold(text);
      var found = p.words.map(function (w) {
        var word = C.fold(w.word), at = low.indexOf(word);
        while (at > 0 && /[a-z]/.test(low.charAt(at - 1))) at = low.indexOf(word, at + 1);
        var end = at + word.length;
        while (/[a-z]/.test(low.charAt(end))) end++;
        return {at: at, end: end, word: w};
      }).filter(function (f) { return f.at >= 0; }).sort(function (a, b) { return a.at - b.at; });
      var from = 0;
      found.forEach(function (f) {
        if (f.at < from) return;
        parent.appendChild(document.createTextNode(text.slice(from, f.at)));
        var word = C.el(parent, "span", "lc-word tappable", text.slice(f.at, f.end));
        word.setAttribute("tabindex", "0");
        lesson.hint(word, function (box) {
          C.el(box, "b", "", f.word.word + " ");
          box.appendChild(document.createTextNode(f.word.means));
        }, tap);
        from = f.end;
      });
      parent.appendChild(document.createTextNode(text.slice(from)));
    }
    function passage(parent) {
      var now = asked[lesson.index()], open = !lesson.done(lesson.index()), shown = null;
      paragraphs.forEach(function (p, i) {
        var q = asked.indexOf(i), done = q >= 0 && lesson.done(q), here = done && i === now;
        var box = C.el(parent, "div", "lc-paragraph" + (here ? " lc-now" : ""));
        var letter = C.el(box, "b", "lc-letter", p.letter);
        if (done && p.vi) {
          letter.setAttribute("tabindex", "0");
          lesson.hint(letter, function (hint) {
            C.el(hint, "p", "lc-vi", p.vi).setAttribute("lang", "vi");
          }, true);
        }
        if (done && o.exercise === "idea") C.el(box, "span", "lc-heading", p.heading);
        var text = C.el(box, "p"), marked = done ? exercise.at(p) : -1;
        var m = lesson.mark(lesson.index());
        p.sentences.forEach(function (sentence, n) {
          if (n) text.appendChild(document.createTextNode(" "));
          var cls = n === marked ? "lc-evidence" + (here ? "" : " lc-other") : "";
          var yours = !open && m && !m.right && m.option === p.places[n] && o.exercise === "find";
          var part = C.el(text, cls ? "mark" : "span", cls + (yours ? " lc-picked" : ""));
          if (o.exercise === "find") C.el(part, "sup", "", String(n + 1));
          glossed(part, sentence, p, o.exercise !== "find" || !open);
          if (here && n === marked) shown = part;
          if (o.exercise !== "find" || !open) return;
          part.classList.add("lc-choose", "tappable");
          part.setAttribute("role", "button");
          part.setAttribute("tabindex", "0");
          part.addEventListener("click", function () { lesson.pick(p.places[n]); });
        });
        if (here && !shown) shown = text;
      });
      return shown;
    }

    /* --- the questions ---------------------------------------------------------------------- */
    function pairs(parent, p) {
      var question = C.fold(exercise.question(p));
      p.pairs.forEach(function (pair) {
        if (o.exercise === "idea" || question.indexOf(C.fold(pair.asked)) < 0) return;
        var row = C.el(parent, "p", "lc-pair");
        C.el(row, "span", "", pair.asked);
        C.el(row, "i", "", pair.same ? "=" : "but the text says");
        C.el(row, "span", "", pair.said);
      });
    }
    function result(parent, i, p) {
      var m = lesson.mark(i), good = m && m.right;
      var said = o.exercise === "find" ? "Sentence " + key(p) : key(p);
      C.el(parent, "span", "lc-result" + (m ? (good ? " lc-ok" : " lc-no") : ""),
        (m ? (good ? "\u2713 " : "\u2717 ") : "") + said);
      if (m && !good) {
        C.el(parent, "span", "lc-result", m.text ? "You chose " + m.text : "No answer");
      }
    }
    function question(list, q) {
      var p = paragraphs[asked[q]], now = q === lesson.index(), done = lesson.done(q);
      var item = C.el(list, "li", "lc-item" + (now ? " lc-now" : ""));
      var head = C.button(item, "lc-head-q", "", function () { lesson.open(q); });
      if (now) head.setAttribute("aria-current", "step");
      C.el(head, "b", "", String(q + 1));
      C.el(head, "span", "", exercise.question(p));
      if (done) result(head, q, p);
      if (!now) return item;
      if (!done) {
        if (o.exercise === "find") {
          lesson.status(C.el(item, "div", "lc-more"));
          return item;
        }
        var box = C.el(item, "div", o.exercise === "judge" ? "lc-three" : "lc-options");
        options.forEach(function (text, n) {
          var used = o.exercise === "idea" && asked.some(function (i, at) {
            return lesson.done(at) && paragraphs[i].heading === text;
          });
          var b = C.button(box, "lc-option" + (used ? " lc-used" : ""), "",
            function () { lesson.pick(n); });
          if (n < 9) C.el(b, "kbd", "", String(n + 1));
          C.el(b, "span", "", o.exercise === "judge" ?
            text.charAt(0) + text.slice(1).toLowerCase() : text);
        });
        lesson.status(item);
        return item;
      }
      var more = C.el(item, "div", "lc-more");
      C.el(more, "span", "lc-grade");
      if (o.exercise === "judge" && p.why) C.el(more, "p", "lc-why", p.why);
      pairs(more, p);
      lesson.next(more);
      return item;
    }
    function stage(box) {
      box.className = "lc-stage lc-spread";
      var text = C.el(box, "div", "lc-text"), shown = passage(text);
      var side = C.el(box, "div", "lc-questions"), list = C.el(side, "ol"), here = null;
      asked.forEach(function (_, q) {
        var item = question(list, q);
        if (q === lesson.index()) here = item;
      });
      /* The question and its evidence, each brought into view in its own column. */
      if (here && side.scrollHeight > side.clientHeight) {
        side.scrollTop = Math.max(0, here.offsetTop - 12);
      }
      if (shown && shown.scrollIntoView && moved) {
        shown.scrollIntoView({block: "nearest"});
      }
      moved = true;
    }
    var moved = false;

    return C.start({
      root: root, id: K.key() + ":" + o.exercise, look: cfg.LOOK,
      questionSeconds: cfg.AUTO_QUESTION_SECONDS, answerSeconds: cfg.AUTO_ANSWER_SECONDS,
      ideas: asked.map(function (i, q) {
        var p = paragraphs[i];
        return {label: String(q + 1), answer: key(p),
          options: options, context: exercise.question(p)};
      }),
      /* A sentence is chosen in the passage: no number stands beside it to press. */
      tabs: "", unit: "question", keyed: o.exercise !== "find",
      draw: {stage: function (box, now) { lesson = now; stage(box); }, whole: null, peek: null}
    });
  };
  return R;
})();
