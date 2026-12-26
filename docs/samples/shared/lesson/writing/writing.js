/* A writing lesson at the desk, drawn as Plan, Frame, Fix or Draft: one task, its question (and
   figure) always on the sheet at the left, answered part by part at the right. Written in
   docs/samples/shared/lesson/writing/writing.js: edit it there. It uses the kit (IELTSKit), the
   player (IELTSAudio), LessonCard, LessonPlaylist, LessonDesk, LessonFree, LessonStudy and LessonFigure,
   which come before it.
   Plan: a few words for each part. Frame: a key sentence on a pattern. Fix: another student's
   sentence, corrected right in the box. Draft: the whole text, one part after another.
   Fields: Prompt: the task (a || b: what it says, then what it asks). Ideas, for Plan and Draft: a
   block for each part, "## label | role" (introduction, overview, details, body, conclusion), then
   job:, plan:, say: (a strong version, its key phrases between [[ ]]), words:, why:, check:, vi:.
   Sentences, for Frame and Fix: the same head, then job:, frame: (its [slots]), say:, why:, check:,
   weak:, fix: (old -> new | why, one for each mistake), vi:. Opening: "## <card name>", then one
   sentence a line; Opening audio has one clip a sentence.
   Never write a field reference inside a script: Anki fills it in, even inside a comment. */
window.WritingLesson = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, C = window.LessonCard, D = window.LessonDesk, F = window.LessonFree;
  var KEYS = ["job", "plan", "say", "words", "frame", "weak", "fix", "why", "check", "vi"];
  var TEST = {1: "20 minutes in the test \u00b7 at least 150 words", 2: "40 minutes in the test \u00b7 at least 250 words"};
  var LEAST = {1: 150, 2: 250};
  var CHECKS = {
    1: {
      introduction: ["Not the task\u2019s own words", "What is measured", "Where and when"],
      overview: ["Says it is the overall picture", "All the main features", "No figures"],
      details: ["The figures that matter", "A comparison", "A linking word"]
    },
    2: {
      introduction: ["The topic in your own words", "Your answer is clear", "No memorised sentence"],
      body: ["One main idea, stated first", "A reason or an example", "It leads back to your answer"],
      conclusion: ["The same answer as the introduction", "New words for it", "No new idea"]
    }
  };
  var PLAN_CHECKS = ["It does this part\u2019s job", "Only what belongs here", "Enough to write from"];
  var JOBS = {
    1: {
      introduction: "Say what the figure shows, in your own words.",
      overview: "The main changes or differences, seen from far away. No figures.",
      details: "Choose the figures that matter, and compare them."
    },
    2: {
      introduction: "Say what the question is about in your own words, then give your answer.",
      body: "One main idea, why it is so, and an example.",
      conclusion: "Your answer again, in new words. Nothing new."
    }
  };
  var TODO = {
    plan: {1: ["Look at the figure on the sheet.", "Note a few words for each part.", "Compare your plan with the teacher\u2019s."],
      2: ["Read the question on the sheet.", "Note a few words for each paragraph.", "Compare your plan with the teacher\u2019s."]},
    frame: {1: ["Look at the figure on the sheet.", "Write one sentence. The frame shows its shape.", "Compare it with the teacher\u2019s sentence."],
      2: ["Read the question on the sheet.", "Write one sentence. The frame shows its shape.", "Compare it with the teacher\u2019s sentence."]},
    fix: {1: ["Read the sentence and look at the figure.", "Correct what is wrong in it.", "See the teacher\u2019s corrections."],
      2: ["Read the sentence and the question.", "Correct what is wrong in it.", "See the teacher\u2019s corrections."]},
    draft: {1: ["Look at the figure on the sheet.", "Write one part. Its job is written above the box.", "Mend one thing, then write the next."],
      2: ["Read the question again, on the sheet.", "Write one paragraph. Its job is written above the box.", "Mend one thing, then write the next."]}
  };
  var EMPTY = {plan: "A few words are enough", frame: "Write the sentence", fix: "Write the sentence, corrected", draft: "Write this part here"};
  /* The same where the microphone stands in the box's place. */
  var SAY = {plan: "Say a few words, not whole sentences.", frame: "Say the whole sentence.", fix: "Another student wrote this. Say it corrected.", draft: "Say this part"};
  var TRY = {
    plan: "Write three words: what this part is about, and one thing to say of it.",
    frame: "Copy the frame first, then fill its slots one by one. It does half the work.",
    fix: "Look at one thing at a time: the verb, then the endings, then the small words.",
    draft: "Write one sentence that does the job above. The second one comes more easily."
  };
  var VERDICTS = {plan: {g: "A plan you can write from"}, fix: {g: "Well corrected", none: "Nothing changed"}, frame: {}, draft: {}};
  var ROLES = {plan: "a plan in notes, not sentences", frame: "one sentence", fix: "correcting a sentence", draft: "one part of the text"};
  var W = {};

  W.count = function (text) {
    return String(text || "").split(/\s+/).filter(function (word) { return /[0-9A-Za-z\u00c0-\u024f]/.test(word); }).length;
  };
  /* A block's role in its text: as written after its label, else by the label. */
  function roleOf(block, task) {
    var said = C.fold(block.rest || block.label), known = Object.keys(CHECKS[task]);
    return known.filter(function (role) { return said.indexOf(role) === 0; })[0] || (task === 1 ? "details" : "body");
  }
  /* Where the words of old stand in text from place from on, as whole words; -1: nowhere. */
  function place(text, old, from) {
    var letter = /[0-9A-Za-z\u00c0-\u024f]/;
    for (var at = text.indexOf(old, from); at >= 0; at = text.indexOf(old, at + 1)) {
      var end = at + old.length;
      if (!(at && letter.test(text.charAt(at - 1)) && letter.test(old.charAt(0))) &&
        !(letter.test(text.charAt(end)) && letter.test(old.charAt(old.length - 1)))) return at;
    }
    return -1;
  }
  /* The teacher's pen on a sentence: weak as pieces {text}, {del, ins}, and the fixes it could not
     place. fixes: ["old -> new | why"]; "between ... to -> between ... and" marks each stretch;
     the words two sides share are left as they are. */
  W.pen = function (weak, fixes) {
    var spans = [], lost = [], checks = [];
    fixes.forEach(function (row) {
      var parts = row.split("|"), sides = parts[0].split(/\s*(?:->|\u2192)\s*/), why = C.clean(parts.slice(1).join("|"));
      var olds = C.clean(sides[0]).split(/\s*(?:\u2026|\.{3})\s*/), news = C.clean(sides[1]).split(/\s*(?:\u2026|\.{3})\s*/);
      checks.push(C.clean(sides[0]) + " \u2192 " + C.clean(sides[1]) + (why ? ": " + why : ""));
      if (olds.length !== news.length) {
        olds = [C.clean(sides[0])];
        news = [C.clean(sides[1])];
      }
      var from = 0, found = !!(sides[0] && sides.length === 2);
      olds.forEach(function (old, k) {
        var at = old ? place(weak, old, from) : -1;
        while (at >= 0 && spans.some(function (s) { return at < s.to && at + old.length > s.from; })) at = place(weak, old, at + 1);
        if (at < 0) {
          found = false;
          return;
        }
        from = at + old.length;
        if (old === news[k]) return;
        var a = old.split(" "), b = (news[k] || "").split(" "), head = 0, tail = 0;
        while (head < a.length - 1 && head < b.length - 1 && a[head] === b[head]) head++;
        while (tail < a.length - head - 1 && tail < b.length - head - 1 && a[a.length - 1 - tail] === b[b.length - 1 - tail]) tail++;
        var kept = a.slice(0, head).join(" ").length + (head ? 1 : 0), del = a.slice(head, a.length - tail).join(" ");
        spans.push({from: at + kept, to: at + kept + del.length, ins: b.slice(head, b.length - tail).join(" ")});
      });
      if (!found) lost.push(C.clean(sides[0]));
    });
    spans.sort(function (x, y) { return x.from - y.from; });
    var pieces = [], done = 0;
    spans.forEach(function (span) {
      if (span.from > done) pieces.push({text: weak.slice(done, span.from)});
      pieces.push({del: weak.slice(span.from, span.to), ins: span.ins});
      done = span.to;
    });
    if (done < weak.length) pieces.push({text: weak.slice(done)});
    return {pieces: pieces, checks: checks, lost: lost};
  };
  /* What a number only names, by what stands before it or after it: a group ("aged 18 to 25", "the
     65+ group", "over-65s", "EU-27"), a count of things ("12 stages"), a time ("24-hour", "3:00"). */
  var NAMES = /(\bage[ds]?\s+(between\s+)?(\d+\s*(to|and|-|\u2013)\s*)?|[a-z]-?)$/i;
  var NAMED = /^(:|\+|s\b|\s*(to|and|-|\u2013)\s*\d+[\s-]*(age|year)|[\s-]*(age|second|minute|hour|day|week|month|year|decade|centur|[ap]\.?m\b)|[\s-]*((main|different|separate|key)\s+)?(stage|step|phase|group|countr|cit(y|ies)|categor|type))/i;
  /* The figures of a text: neither years, nor numbers that only name or count something, nor
     those the task itself has. */
  function figures(text, task) {
    var found = [], each = /\d[\d,.]*/g, known = String(task || "").match(each) || [], m;
    function bare(number) { return number.replace(/[,.]+$/, ""); }
    known = known.map(bare);
    while ((m = each.exec(text))) {
      var said = bare(m[0]), before = text.slice(0, m.index), after = text.slice(m.index + said.length);
      if (/^(1[5-9]|20)\d\d$/.test(said) || known.indexOf(said) >= 0 || /:$/.test(before) || NAMES.test(before) || NAMED.test(after) ||
        /^([1-9]|10)$/.test(said) && !/^\s*(%|per ?cent|thousand|million|billion|times|fold)/i.test(after)) continue;
      found.push(said + (/^%/.test(after) ? "%" : ""));
    }
    return found;
  }
  /* What can be counted in an answer, true whoever judges it: most of it copied from the task in one
     run (names, years and fixed phrases are nobody's own, so a shorter run is left alone), figures where none belong, and a
     length far from the part's own. {facts: [said on the card], unmet: [the checks each one
     answers], short}: with one of them the answer is Hard at most, whoever ticks it. share(name,
     by default): how much of the words, or of the length, counts. */
  W.counted = function (idea, text, task, exercise, share) {
    var found = {facts: [], unmet: [], short: false};
    function fact(says, check) {
      found.facts.push(says);
      found.short = true;
      idea.checks.forEach(function (one, k) { if (check && check.test(one)) found.unmet.push(k); });
    }
    if (exercise === "plan" || exercise === "fix" || !text) return found;
    if (idea.role === "introduction") {
      var words = C.fold(text, true).split(" "), best = [];
      var said = " " + C.fold(task, true) + " ", kept = " " + C.fold(C.plain(idea.say), true) + " ";
      words.forEach(function (_, from) {
        for (var to = from + 6; to <= words.length; to++) {
          var run = " " + words.slice(from, to).join(" ") + " ";
          if (said.indexOf(run) < 0) break;
          if (to - from > best.length && kept.indexOf(run) < 0) best = words.slice(from, to);
        }
      });
      if (best.length >= words.length * share("copied", 0.6)) fact("Copied from the task: \u201c" + best.join(" ") + "\u201d. Examiners do not count copied words.", /own words/i);
    }
    if (idea.role === "overview" && !figures(C.plain(idea.say), task).length) {
      var all = figures(text, task);
      if (all.length) fact("Figures in it: " + all.join(", ") + ". Keep them for the details.", /^no (figures|numbers)/i);
    }
    if (exercise === "draft") {
      var count = W.count(text);
      if (count < idea.words * share("short", 0.6)) fact(count + (count === 1 ? " word." : " words.") + " A part like this one has about " + idea.words + ".");
    }
    return found;
  };

  /* The note as this card reads it, and what is missing from it. o: as start's. */
  W.read = function (o) {
    var problems = [], sentences = o.exercise === "frame" || o.exercise === "fix";
    var prompt = [].concat.apply([], C.rows(document.getElementById("ie-d-prompt")).map(C.parts));
    var ideas = C.parse(document.getElementById("ie-d-ideas"), KEYS).ideas.slice(0, 20).map(function (block, i) {
      function one(name) { return (block.values[name] || [])[0] || ""; }
      var role = roleOf(block, o.task), say = one("say"), pen = W.pen(one("weak"), block.values.fix || []);
      var idea = {at: i, label: block.label || String(i + 1), role: role, job: one("job") || JOBS[o.task][role], plan: one("plan"),
        say: say, frame: one("frame"), weak: one("weak"), pen: pen, why: one("why"), vi: one("vi"),
        words: parseInt(one("words"), 10) || Math.max(5, Math.ceil(W.count(C.plain(say)) / 5) * 5),
        checks: o.exercise === "fix" ? pen.checks : o.exercise === "plan" ? PLAN_CHECKS : block.values.check || CHECKS[o.task][role]};
      function need(name, what) { if (!one(name)) problems.push("\u201c" + idea.label + "\u201d has no " + name + ": line, " + what); }
      if (o.exercise === "plan") need("plan", "the teacher\u2019s plan");
      else if (o.exercise === "fix") {
        need("weak", "the sentence to correct");
        need("fix", "a correction: old -> new");
        if (idea.weak) pen.lost.forEach(function (old) { problems.push("\u201c" + idea.label + "\u201d: its weak: line does not say \u201c" + old + "\u201d"); });
      } else need("say", "the strong version");
      if (o.exercise === "frame") need("frame", "the pattern of the sentence");
      return idea;
    });
    if (!ideas.length) problems.push("No " + (sentences ? "Sentences" : "Ideas") + ": each starts with ## label | role");
    if (o.exercise === "draft" && ideas.length) {
      var total = Math.min.apply(null, [function (idea) { return W.count(C.plain(idea.say)); }, function (idea) { return idea.words; }]
        .map(function (count) { return ideas.reduce(function (sum, idea) { return sum + count(idea); }, 0); }));
      if (total < LEAST[o.task]) problems.push("The parts add up to " + total + " words, and the task asks for at least " + LEAST[o.task] + ": make its say: lines (or its words: lines) longer");
    }
    [["title", "Title", "it tells what this lesson is"], ["context", "Context", "it tells what this lesson is"], ["prompt", "Prompt", "the question to answer"]]
      .forEach(function (field) { if (!K.raw(field[0])) problems.push("The " + field[1] + " field is empty: " + field[2]); });
    return {ideas: ideas, prompt: prompt, opening: D.read(o.card, problems), problems: problems};
  };

  /* o: exercise ("plan", "frame", "fix" or "draft"), task (1 or 2), card (its name), cfg. */
  W.start = function (o) {
    var root = document.getElementById("lc");
    if (!root || !K || !A || !C || !D || !F) return null;
    var cfg = o.cfg, exercise = o.exercise, sentences = exercise === "frame" || exercise === "fix";
    var note = W.read(o), problems = note.problems, task = note.prompt.join(" "), clips = note.opening.clips;
    if (note.ideas.length && note.opening.lines.length && !clips.length) problems.push("No audio yet (opening): make it with Smart Notes.");
    problems.forEach(function (text) { C.el(root.querySelector(".lc-problems"), "p", "", text); });
    A.aiVoice(document.getElementById("ie-ai"), clips);
    if (!note.ideas.length) return null;
    var unit = sentences ? "sentence" : o.task === 2 ? "paragraph" : "part", text = o.task === 2 ? "essay" : "report";
    var lesson = null, turn = null, left = null, hints = {}, figure = window.LessonFigure.of(document.getElementById("ie-d-figure"), {root: root, lesson: function () { return lesson; }}), sheet = paper(), scrolled = 0;
    root.classList.toggle("lc-figured", !!figure);
    var table = D.of({root: root, opening: note.opening, who: "Your teacher", pause: cfg.OPENING_PAUSE_SECONDS, first: "First " + unit});

    /* What a model is told of an idea: it cannot see the figure, so a strong version gives it the facts. */
    function asked(idea) {
      var best = exercise === "plan" ? idea.plan : C.plain(idea.say);
      return exercise === "fix" ? "Correct the mistakes in this sentence: " + idea.weak + " Each check is one of them, wrong \u2192 right: it is met when " +
        "that mistake is gone, in these words or others. The task it answers: " + task :
        "This part: " + idea.label + ", of the " + text + ". Its job: " + idea.job + " The task: " + task + (best ? " A teacher\u2019s version, for its facts: " + best : "");
    }
    var ideas = note.ideas.map(function (idea) {
      return {label: idea.label, answer: "", free: true, question: asked(idea), role: "IELTS Writing Task " + o.task + ": " + ROLES[exercise],
        checks: idea.checks, context: [K.raw("title"), idea.label, task].join(". ")};
    });

    /* --- the sheet, at the left: the task, then the text so far --------------------------------------- */
    function paper() {
      var box = C.el(null, "div", "lc-paper lc-sheet-of-task"), head = C.el(box, "div", "lc-sheet-head");
      C.el(head, "span", "", "Writing Task " + o.task);
      C.el(head, "span", "", TEST[o.task]);
      prompt(box);
      return box;
    }
    function prompt(parent) {
      var box = C.el(parent, "div", "lc-prompt-text");
      note.prompt.forEach(function (row, i) { C.el(box, "p", i && i === note.prompt.length - 1 ? "lc-sheet-asks" : "", row); });
    }
    function desk() {
      C.clear(left);
      var box = C.el(left, "div", "lc-kept");
      box.appendChild(sheet);
      if (figure) sheet.appendChild(figure);
      var rows = C.el(box, "ol", "lc-parts"), begun = root.classList.contains("lc-begun");
      note.ideas.forEach(function (idea, i) {
        var m = lesson.mark(i), here = begun && i === lesson.index(), row = C.el(rows, "li", here ? "lc-now" : "");
        var name = (i + 1) + " " + idea.label, b = m || lesson.back ? C.button(row, "lc-row", "", function () { lesson.open(i); }) : row;
        if (m) F.sign(b, C.tone(m));
        C.el(b, "b", "", name);
        if (m && exercise === "draft" && !here) C.el(b, "span", "lc-so-far", m.text || "Left empty");
        lesson.hint(b, function (peek) { best(peek, i); });
      });
      C.button(box, "lc-fullb", exercise === "plan" ? "Full plan" : sentences ? "Every sentence" : "Full " + text, lesson.whole);
      /* It stays where the learner scrolled it to, whatever is drawn beside it. */
      box.scrollTop = scrolled;
      box.addEventListener("scroll", function () { scrolled = box.scrollTop; });
    }
    function best(box, i) {
      var idea = note.ideas[i], line = C.el(box, "p", "");
      if (!lesson.done(i)) line.textContent = "Answer it first.";
      else if (exercise === "fix") pen(line, idea);
      else F.rich(line, exercise === "plan" ? idea.plan : idea.say);
      if (lesson.done(i) && idea.vi) C.el(box, "p", "lc-vi", idea.vi).setAttribute("lang", "vi");
    }
    function pen(parent, idea) {
      idea.pen.pieces.forEach(function (piece) {
        if (piece.text) parent.appendChild(document.createTextNode(piece.text));
        else {
          C.el(parent, "del", "", piece.del);
          if (piece.ins) {
            parent.appendChild(document.createTextNode(" "));
            C.el(parent, "ins", "", piece.ins);
          }
        }
      });
      return parent;
    }

    /* --- your turn, at the right ----------------------------------------------------------------------- */
    function sides(box) {
      var two = table.sides(box);
      left = two.left;
      desk();
      return two.right;
    }
    function opening(box) { table.opening(sides(box), TODO[exercise][o.task]); }
    function heading(side, i, extra) {
      C.el(side, "p", "lc-label", unit.charAt(0).toUpperCase() + unit.slice(1) + " " + (i + 1) + " of " + note.ideas.length + (extra || ""));
    }
    function stage(box) {
      table.over();
      turn = null;
      var side = sides(box), i = lesson.index(), idea = note.ideas[i];
      if (lesson.done(i)) shown(side, i, idea);
      else ask(side, i, idea);
    }
    function ask(side, i, idea) {
      heading(side, i);
      C.el(side, "p", "lc-question", idea.label);
      var job = C.el(side, "p", "lc-job", exercise === "fix" ? "Another student wrote this. Correct it, right in the box." : idea.job), aloud = null;
      if (exercise === "fix") aloud = C.el(side, "p", "lc-mine", idea.weak);
      if (exercise === "frame" && idea.frame) {
        var frame = C.el(side, "p", "lc-frame");
        idea.frame.split(/\[([^\]]*)\]/).forEach(function (piece, k) {
          if (k % 2) C.el(frame, "em", "", piece);
          else if (piece) frame.appendChild(document.createTextNode(piece));
        });
      }
      if (exercise === "draft" && idea.plan) {
        var plan = F.small(side, "");
        C.el(plan, "b", "", "A plan to write from: ");
        plan.appendChild(document.createTextNode(idea.plan));
      }
      if (!aloud) aloud = F.small(side, SAY[exercise] + (exercise === "draft" ? ": about " + idea.words + " words." : ""));
      var typing = F.turn(side, lesson, {typed: true, hint: EMPTY[exercise], start: exercise === "fix" ? idea.weak : ""});
      count(side, idea);
      /* With the microphone in its place, what only the box says is said here. */
      turn = function (now) {
        aloud.classList.toggle("lc-hide", !now.voice);
        if (exercise === "fix") job.textContent = now.voice ? SAY.fix : "Another student wrote this. Correct it, right in the box.";
        typing(now);
      };
    }
    /* Draft counts the words in the box. */
    function count(side, idea) {
      var field = side.querySelector(".lc-field"), row = field.parentNode;
      row.classList.add("lc-written");
      var note = C.el(null, "span", "lc-small"), count = C.el(note, "span");
      if (exercise === "draft") C.el(note, "span", "lc-keys", " \u00b7 Ctrl+Enter checks it");
      row.insertBefore(note, row.querySelector(".lc-go"));
      function counted() {
        if (exercise === "draft") count.textContent = W.count(field.value) + " of about " + idea.words + " words";
      }
      field.addEventListener("input", counted);
      counted();
    }
    function facts(parent, i) {
      var counts = W.counted(note.ideas[i], lesson.mark(i).text, task, exercise, lesson.share);
      counts.facts.forEach(function (fact) { C.el(parent, "p", "lc-fact", fact); });
      if (counts.short) C.el(parent, "p", "lc-fact", "So this " + unit + " is Hard at most, whatever is ticked.");
    }
    function shown(side, i, idea) {
      var m = lesson.mark(i) || {free: true, ticks: [], text: ""}, words = Object.assign({pending: "Handed in"}, VERDICTS[exercise]);
      heading(side, i, " \u00b7 " + idea.label);
      F.verdict(side, m, words);
      F.mine(side, m, true);
      if (lesson.mark(i)) facts(side, i);
      if (exercise === "fix") red(side, idea);
      if (lesson.mark(i)) {
        F.checks(side, i, lesson);
        F.note(side, m, lesson, {attempt: TRY[exercise]});
      }
      if (exercise === "plan") {
        F.model(side, "The teacher\u2019s plan", idea.plan, "");
        F.small(side, "This part\u2019s job: " + idea.job);
      } else if (exercise !== "fix") F.model(side, "The teacher\u2019s version", idea.say, idea.why);
      lesson.next(C.el(side, "div", "lc-onward"));
      turn = function (state) {
        var b = side.querySelector(".lc-wide");
        if (b && state.closing) b.textContent = "Waiting for the teacher\u2019s note";
      };
    }
    function red(parent, idea) {
      C.el(parent, "p", "lc-label", "The teacher\u2019s pen on the student\u2019s sentence");
      pen(C.el(parent, "p", "lc-strong lc-pen"), idea);
    }

    /* --- the whole text, the score above it ------------------------------------------------------------ */
    function whole(box) {
      hints = {};
      if (!lesson.ended()) F.halfway(box, lesson);
      F.pair(box, function (at) {
        C.el(at, "b", "", "The task");
        if (figure) prompt(C.el(at, "div", "lc-task-again"));
        var words = lesson.ideas.reduce(function (sum, _, i) { return sum + W.count((lesson.mark(i) || {}).text); }, 0);
        if (exercise === "draft" && words) F.small(at, "Your " + text + " has " + words + " words. The test asks for at least " + LEAST[o.task] + ".");
      }, function (at) {
        if (figure) at.appendChild(figure);
        else prompt(C.el(at, "div", "lc-task-again"));
      });
      note.ideas.forEach(function (idea, i) {
        var m = lesson.mark(i);
        F.pair(box, function (at) {
          if (!m && !lesson.back) {
            C.el(at, "b", "lc-small", (i + 1) + " " + idea.label);
            return;
          }
          var b = C.button(at, "lc-row", "", function () { lesson.open(i); });
          if (m) F.sign(b, C.tone(m));
          C.el(b, "b", "", idea.label);
          if (!m) {
            var begun = lesson.begun(i);
            if (C.clean(begun) && C.clean(begun) !== C.clean(idea.weak)) {
              F.mine(at, {text: begun}, true);
              F.small(at, "Begun, not handed in");
            }
            return;
          }
          F.mine(at, m, true);
          if (!m.text) F.small(at, exercise === "fix" ? "Nothing changed" : "No answer");
          facts(at, i);
          F.under(at, i, lesson, hints);
        }, function (at) {
          if (!m && !lesson.back) {
            F.small(at, "Not answered yet");
            return;
          }
          if (exercise === "fix") red(at, idea);
          else {
            C.el(at, "p", "lc-label", exercise === "plan" ? "The teacher\u2019s plan" : "The teacher\u2019s version");
            F.rich(C.el(at, "p", "lc-strong"), exercise === "plan" ? idea.plan : idea.say);
          }
          if (exercise === "plan") F.small(at, "This part\u2019s job: " + idea.job);
          else if (exercise !== "fix" && idea.why) F.small(at, idea.why);
          if (idea.vi) lesson.hint(at, function (peek) { C.el(peek, "p", "lc-vi", idea.vi).setAttribute("lang", "vi"); });
        });
      });
    }

    function taken(draw) {
      return function (box, now) {
        table.use(lesson = now);
        draw(box);
      };
    }
    lesson = C.start({
      root: root, id: K.key() + ":" + o.card, look: cfg.LOOK, inOrder: true, written: true, paragraphs: exercise === "draft",
      readSeconds: table.seconds(cfg.READ_SECONDS), questionSeconds: cfg.AUTO_QUESTION_SECONDS, answerSeconds: cfg.AUTO_ANSWER_SECONDS,
      ideas: ideas, given: F.given, tabs: "",
      counted: function (i, text) { return W.counted(note.ideas[i], text, task, exercise, lesson.share); },
      draw: {opening: taken(opening), stage: taken(stage), whole: taken(whole), peek: best, soon: table.soon, aside: desk,
        score: taken(function (parent) { F.score(parent, lesson, function (i) { return note.ideas[i].label; }, unit); }),
        turn: function (state) { if (turn) turn(state); }},
      player: clips.length ? table.list.player(function (i) { return i ? [] : table.items(); }) : null
    });
    /* There is nothing to hear again once the teacher has opened the lesson. */
    A.replayWith(function () { if (!root.classList.contains("lc-begun")) lesson.replay(); });
    if (window.LessonStudy) window.LessonStudy.attach(lesson, root);
    return lesson;
  };
  return W;
})();
