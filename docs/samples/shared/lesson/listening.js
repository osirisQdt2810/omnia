/* A listening lesson: the Ideas field and the audio read once, drawn as Fill in or Dictation.
   Written in docs/samples/shared/lesson/listening.js: edit it there. It uses the kit
   (IELTSKit), the player (IELTSAudio) and LessonCard, which come before it. An idea:
     ## Day | Day: ___ morning          the tab and the line of the sheet
     answer: Saturday                   also: other forms the test accepts, split by ||
     B(m): I was hoping for Friday.     a voiced line: the speaker's letter and sex
     A(f): There's space on [[Saturday]].     [[ ]]: the words that say the answer
     ~ B(m): Saturday it is, then.      between two ideas: shown in the whole conversation only
     trap: ...   say: the sentence Dictation asks (an idea without one is left out there)   vi: ...
   The Speakers field names the letters: A = Staff || B = Visitor.
   Audio, Audio 2 and Audio 3 each hold one clip per voiced line, one per idea, or one recording
   whose Cues (Cues 2, Cues 3) time the ideas: 1@00:12.4-00:21.0 || 1s@00:15.0-00:17.2, "s" the
   say sentence. Echo audio holds one clip per say sentence. */
window.ListeningLesson = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, C = window.LessonCard, L = {};
  var KEYS = ["answer", "also", "wrong", "trap", "say", "vi"];
  var SPOKEN = /^([A-Z])\(([fm])\):\s*(.+)$/;
  var CUE = /^(\d+)(s?)\s*@\s*([\d:.]+)\s*-\s*([\d:.]+)$/;

  function field(name) { return document.getElementById("ie-d-" + name); }
  function seconds(stamp) {
    return stamp.split(":").reduce(function (sum, part) { return sum * 60 + parseFloat(part); }, 0);
  }
  /* {before, ideas, problems}: every line {who, text, between}; what does not read is told. */
  L.read = function () {
    var found = C.parse(field("ideas"), KEYS), names = {}, problems = [];
    C.parts(K.raw("speakers")).forEach(function (part) {
      var pair = /^([A-Z])\s*=\s*(.+)$/.exec(part);
      if (pair) names[pair[1]] = pair[2].trim();
    });
    function line(row, where) {
      var spoken = SPOKEN.exec(row.text), between = row.sign === "~" || !where;
      if (!spoken && !between) {
        problems.push(where + ": this line needs its speaker, as A(f): or B(m): \u201c" +
          row.text + "\u201d");
      }
      return {who: spoken ? names[spoken[1]] || spoken[1] : "", between: between,
        text: spoken ? spoken[3] : row.text};
    }
    function one(idea, key) { return (idea.values[key] || [""])[0]; }
    var ideas = found.ideas.map(function (idea, i) {
      var name = idea.label || "Idea " + (i + 1);
      if (!one(idea, "answer")) problems.push(name + ": it has no answer: line");
      return {at: i, label: name, gap: idea.rest || name, answer: one(idea, "answer"),
        also: C.parts(one(idea, "also")), trap: one(idea, "trap"), say: one(idea, "say"),
        vi: one(idea, "vi"),
        lines: idea.lines.map(function (row) { return line(row, name); })};
    });
    if (!ideas.length) problems.push("Ideas has no idea: each one opens with ## and its name");
    return {ideas: ideas, problems: problems,
      before: found.before.map(function (row) { return line(row, ""); })};
  };
  /* The times of one recording: {"1": [start, end], "1s": [start, end]}. */
  L.cues = function (text) {
    var times = {};
    C.parts(text).forEach(function (part) {
      var cue = CUE.exec(part);
      if (cue) times[cue[1] + cue[2]] = [seconds(cue[3]), seconds(cue[4])];
    });
    return times;
  };
  function voiced(idea) { return idea.lines.filter(function (l) { return !l.between; }); }
  function stretch(file, time) {
    return {file: file, start: time[0], end: time[1], url: file + "#t=" + time[0] + "," + time[1]};
  }
  /* The clips of each idea in one audio field (role), or why it cannot be played: {clips: [[clip]],
     problem}. say: the field's say sentences are wanted, not the ideas' lines. */
  L.clips = function (role, cues, ideas, say) {
    var clips = A.clips(role), times = L.cues(cues), out = [], at = 0;
    if (!clips.length) return {clips: [], problem: ""};
    if (clips.length === 1 && Object.keys(times).length) {
      out = ideas.map(function (idea) {
        var time = times[idea.at + 1 + (say ? "s" : "")];
        return time ? [stretch(clips[0].file, time)] : [];
      });
      return {clips: out, problem: out.some(function (c) { return !c.length; }) ?
        "Cues does not time every idea" : ""};
    }
    var lines = ideas.reduce(function (sum, idea) { return sum + voiced(idea).length; }, 0);
    if (!say && clips.length === lines) {
      out = ideas.map(function (idea) { return clips.slice(at, at += voiced(idea).length); });
      return {clips: out, problem: ""};
    }
    if (clips.length === ideas.length) {
      return {clips: clips.map(function (clip) { return [clip]; }), problem: ""};
    }
    return {clips: [], problem: "It holds " + clips.length + " clips for " + ideas.length +
      (say ? " sentences" : " ideas and " + lines + " lines") + ": make it again"};
  };
  /* Which of Audio, Audio 2 and Audio 3 this showing plays: Audio the first three times, then
     each in turn. */
  L.slot = function () {
    var facts = window.omniaCard, reps = facts && facts.reps || 0;
    return reps < 3 ? 0 : reps % 3;
  };

  /* o: exercise ("fill" or "dictation"), and the card's settings, cfg. */
  L.start = function (o) {
    var root = document.getElementById("lc"), cfg = o.cfg, dictation = o.exercise === "dictation";
    if (!root || !K || !A || !C) return null;
    var read = L.read(), problems = read.problems;
    var ideas = dictation ? read.ideas.filter(function (i) { return i.say; }) : read.ideas;
    if (dictation && read.ideas.length && !ideas.length) {
      problems.push("No idea has a say: line, the sentence to write");
    }
    var sound = audio(), lesson = null, playing = null;

    /* This showing's audio: the first field, from its slot on, that can be played. */
    function audio() {
      var slot = L.slot(), first = null;
      for (var n = 0; n < 3; n++) {
        var at = (slot + n) % 3, role = ["a1", "a2", "a3"][at];
        var cues = K.raw(["cues", "cues2", "cues3"][at]), found = null;
        if (!dictation || Object.keys(L.cues(cues)).some(function (k) { return /s$/.test(k); })) {
          found = L.clips(role, cues, ideas, dictation);
          if (found.clips.length) return found;
        }
        first = first || found && found.problem && found;
      }
      if (dictation) {
        var echo = L.clips("echo", "", ideas, true);
        if (echo.clips.length || echo.problem) return echo;
      }
      return first || {clips: [], problem: ""};
    }
    if (sound.problem) problems.push("Audio: " + sound.problem);
    else if (ideas.length && !sound.clips.length) {
      problems.push("No audio yet: make it with Smart Notes.");
    }
    problems.forEach(function (text) {
      C.el(root.querySelector(".lc-problems"), "p", "", text);
    });
    A.aiVoice(document.getElementById("ie-ai"),
      [].concat.apply([], sound.clips));
    if (!ideas.length) return null;

    var media = document.getElementById("dynPlayer"), now = null;
    if (media) {
      media.addEventListener("playing", function () { if (now) lesson.sounding(); });
      /* A file that cannot be played: the idea is asked all the same. The player tries a second
         address first, so a failure counts once nothing plays a while later. */
      media.addEventListener("error", function () {
        var failed = now;
        setTimeout(function () {
          if (!failed || now !== failed || !media.error) return;
          C.el(root.querySelector(".lc-problems"), "p", "", "This audio cannot be played: " +
            failed.clip.file);
          failed.skip();
        }, 1500);
      });
      media.addEventListener("timeupdate", function () {
        if (!now || !lesson) return;
        var clip = now.clip, from = clip.start || 0;
        var long = (clip.end === null ? media.duration : clip.end) - from;
        var share = long > 0 ? Math.max(0, Math.min(1, (media.currentTime - from) / long)) : 0;
        lesson.progress((now.at + share) / now.of, now.who);
      });
    }
    var player = !sound.clips.length ? null : {
      play: function (i, done) {
        var clips = sound.clips[i] || [], idea = ideas[i];
        var lines = clips.length === voiced(idea).length ? voiced(idea) : [];
        function over() {
          player.stop();
          done();
        }
        playing = A.play(clips, {
          started: function (at, clip) {
            now = {clip: clip, at: at, of: clips.length, skip: over,
              who: lines[at] ? lines[at].who : "Playing"};
            lesson.progress(at / clips.length, now.who);
          },
          done: function () {
            now = null;
            done();
          }
        });
      },
      stop: function () {
        if (playing) playing.stop();
        playing = now = null;
      },
      pause: function () { if (media) media.pause(); },
      resume: function () {
        var going = media && media.play();
        if (going && going.catch) going.catch(function () { /* the next press plays it */ });
      }
    };

    /* --- the lines, with what is not answered yet hidden ------------------------------------- */
    /* The words that answer the ideas still open, but for idea i. */
    function others(i) {
      var words = [];
      if (!dictation) {
        ideas.forEach(function (idea, j) {
          if (j !== i && !lesson.done(j)) words = words.concat(idea.answer, idea.also);
        });
      }
      return words;
    }
    /* Whether a line gives idea away: it says its answer, or the sentence to write. */
    function tells(idea, text) {
      if (dictation) {
        var a = C.fold(C.plain(text), true), b = C.fold(idea.say, true);
        return a.indexOf(b) >= 0 || b.indexOf(a) >= 0;
      }
      return C.pieces(text, [idea.answer].concat(idea.also)).some(function (p) { return p.key; });
    }
    /* One line in parent. open: its idea is answered (its answer is marked); hide: blur it. */
    function draw(parent, line, i, open, hide) {
      var row = C.el(parent, "p", "lc-spoken" + (line.between ? " lc-between" : ""));
      if (line.who) C.el(row, "b", "", line.who + " ");
      if (hide) {
        C.blur(row, line.text);
        return;
      }
      if (open && !dictation) {
        C.words(row, C.pieces(line.text, [ideas[i].answer].concat(ideas[i].also)), true);
        return;
      }
      C.words(row, C.pieces(C.plain(line.text), others(i)), false);
    }
    /* Idea i's lines; all: with the lines that lead on to the next idea. */
    function lines(parent, i, all) {
      var idea = ideas[i], open = lesson.done(i);
      var known = voiced(idea).some(function (l) { return tells(idea, l.text); });
      idea.lines.forEach(function (line) {
        if (line.between && !all) return;
        draw(parent, line, i, open, !open && (!known || tells(idea, line.text)));
      });
    }
    function peek(box, i) {
      if (!lesson.heard(i)) {
        C.el(box, "p", "", "Listen once first.");
        return;
      }
      lines(box, i, false);
      if (lesson.done(i) && ideas[i].vi) translated(box, ideas[i].vi);
    }
    function translated(box, text) { C.el(box, "p", "lc-vi", text).setAttribute("lang", "vi"); }
    /* What was written, its words found in key green and the others red. */
    function compared(parent, m, key) {
      C.compare(key, m ? m.text : "").words.forEach(function (w) {
        C.el(parent, "span", w.got ? "lc-got" : "lc-lost", w.text);
        if (!/-$/.test(w.text)) parent.appendChild(document.createTextNode(" "));
      });
    }
    function whole(box) {
      function between(line) { draw(box, line, -1, false, false); }
      read.before.forEach(between);
      ideas.forEach(function (idea, i) {
        var row = C.button(box, "lc-part", "", function () { if (player) lesson.play(i); });
        var m = lesson.mark(i);
        C.el(row, "small", m ? (m.right ? "lc-ok" : "lc-no") : "",
          (m ? (m.right ? "\u2713 " : "\u2717 ") : "") + (dictation ? "Sentence " + (i + 1) : idea.label));
        var side = C.el(row, "span");
        if (!lesson.heard(i)) C.el(side, "p", "lc-spoken lc-between", "Listen once first.");
        else lines(side, i, true);
        if (m && !m.right) {
          C.el(side, "p", "lc-yours", m.text ?
            (m.said ? "You said " : "You wrote ") + m.text : "No answer.");
        }
      });
    }

    /* --- the two sides of the stage ----------------------------------------------------------- */
    /* A line of the sheet, its gap given to draw(parent). */
    function gapped(parent, text, gap) {
      var cut = /_{2,}/.exec(text);
      var before = cut ? text.slice(0, cut.index) : text + " ";
      parent.appendChild(document.createTextNode(before));
      gap(parent);
      if (cut) parent.appendChild(document.createTextNode(text.slice(cut.index + cut[0].length)));
    }
    function sheet(parent) {
      var list = C.el(parent, "ul", "lc-sheet");
      ideas.forEach(function (idea, i) {
        var row = C.el(list, "li", i === lesson.index() ? "lc-now" : ""), m = lesson.mark(i);
        var named = idea.gap.indexOf(idea.label + ":") === 0;
        if (named) C.el(row, "span", "lc-name", idea.label);
        gapped(C.el(row, "span"), named ? idea.gap.slice(idea.label.length + 1).trim() : idea.gap,
          function (at) {
            var done = lesson.done(i);
            C.el(at, "span", "lc-gap" + (m ? (m.right ? " lc-ok" : " lc-no") : ""),
              done ? idea.answer + (m ? (m.right ? " \u2713" : " \u2717") : "") : "\u00a0");
          });
      });
    }
    function sentences(parent) {
      var list = C.el(parent, "div", "lc-sentences");
      ideas.forEach(function (idea, i) {
        var row = C.button(list, "lc-sentence" + (i === lesson.index() ? " lc-now" : ""), "",
          function () { lesson.open(i); });
        C.el(row, "b", "", String(i + 1));
        var side = C.el(row, "span");
        if (lesson.done(i)) {
          compared(side, lesson.mark(i), idea.say);
          if (idea.vi) lesson.hint(row, function (box) { translated(box, idea.vi); });
        } else {
          side.className = "lc-dots";
          side.textContent = C.clean(idea.say).split(" ")
            .map(function () { return "\u2022\u2022\u2022"; }).join(" ");
          row.setAttribute("aria-label", "Sentence " + (i + 1) + ", not written yet");
        }
      });
    }
    function stage(box) {
      var i = lesson.index(), idea = ideas[i], done = lesson.done(i), m = lesson.mark(i);
      var left = C.el(box, "div", "lc-left-side"), side = C.el(box, "div", "lc-right-side");
      if (dictation) sentences(left);
      else sheet(left);
      if (done && dictation) {
        var c = C.compare(idea.say, m ? m.text : "");
        lesson.verdict(side, i, c.got + " of " + c.of + " words");
      } else if (done) lesson.verdict(side, i, idea.answer);
      else if (dictation) C.el(side, "p", "lc-question", "Write sentence " + (i + 1));
      else {
        gapped(C.el(side, "p", "lc-question"), idea.gap, function (at) {
          C.el(at, "em", "", "?");
        });
      }
      if (player) lesson.playRow(side);
      if (!done) {
        lesson.box(side, dictation ? "Write the sentence" : "Type your answer", dictation);
        return;
      }
      if (!dictation && idea.trap) C.el(side, "p", "lc-why", idea.trap);
      lesson.next(side);
    }

    lesson = C.start({
      root: root, id: K.key() + ":" + o.exercise, look: cfg.LOOK, readSeconds: cfg.READ_SECONDS,
      questionSeconds: cfg.AUTO_QUESTION_SECONDS, answerSeconds: cfg.AUTO_ANSWER_SECONDS,
      ideas: ideas.map(function (idea, i) {
        return dictation ?
          {label: String(i + 1), answer: idea.say, loose: true} :
          {label: idea.label, answer: idea.answer, accepts: idea.also,
            context: idea.gap};
      }),
      tabs: dictation ? "" : "Full conversation", unit: dictation ? "sentence" : "",
      judge: dictation ? function (idea, text) {
        var c = C.compare(idea.answer, text);
        return c.got >= c.of * cfg.RIGHT_SHARE;
      } : null,
      draw: {
        stage: function (box, now) { lesson = now; stage(box); },
        whole: function (box, now) { lesson = now; whole(box); },
        peek: peek
      },
      player: player
    });
    A.replayWith(lesson.replay);
    return lesson;
  };
  return L;
})();
