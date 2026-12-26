/* A listening lesson drawn as Fill in or Dictation, and played as the test plays it: the narrator
   says who is speaking and what to do, a short silence, then the conversation from its first line
   to its last, an idea at a time, each from where the last one ended. Written in
   docs/samples/shared/lesson/listening.js: edit it there. It uses the kit (IELTSKit), the player
   (IELTSAudio), LessonCard, LessonSound and LessonRecording (which says what the fields hold),
   which come before it.
   The narrator belongs to the first idea and is heard once a showing: the title, the situation
   and the task light up as they are read, and the play control or Enter skips to the
   conversation. Dictation plays an idea's part of the conversation, then its sentence once more;
   the play control repeats that sentence alone. */
window.ListeningLesson = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, C = window.LessonCard, S = window.LessonSound;
  var R = window.LessonRecording, L = {};

  L.read = function () { return R.read(); };
  function setting(cfg, name, fallback) { return typeof cfg[name] === "number" ? cfg[name] : fallback; }

  /* o: exercise ("fill" or "dictation"), and the card's settings, cfg. */
  L.start = function (o) {
    var root = document.getElementById("lc"), cfg = o.cfg, dictation = o.exercise === "dictation";
    if (!root || !K || !A || !C || !S || !R) return null;
    var read = R.read(), problems = read.problems;
    var ideas = R.asked(read.ideas, function (idea) { return !dictation || idea.say; });
    if (dictation && read.ideas.length && !ideas.length) {
      problems.push("No idea has a say: line, the sentence to write");
    }
    var sound = audio(), lesson = null, playing = null;
    var parts = ideas.map(function (idea) {
      return idea.parts.reduce(function (all, at) { return all.concat(sound.parts[at] || []); }, []);
    });
    var sounds = parts.some(function (part) { return part.length; }) || sound.says.length > 0;

    /* This showing's audio: the first field, from its slot on, that can be played. */
    function audio() {
      var slot = R.slot(), first = null, says = null;
      for (var n = 0; n < 3; n++) {
        var at = (slot + n) % 3, role = ["a1", "a2", "a3"][at], cues = K.raw(["cues", "cues2", "cues3"][at]);
        var found = R.sound(role, cues, read);
        if (dictation) {
          says = R.sentences(role, cues, ideas);
          /* Echo audio speaks in the voices of Audio. */
          if (at && !(found.made === "recording" && says.clips[0] && says.clips[0].start !== null)) continue;
        }
        if (found.parts.length) return with_(found, says);
        first = first || found.problem && found;
      }
      says = dictation ? R.sentences("a1", K.raw("cues"), ideas) : null;
      return with_(first && !(says && says.clips.length) ? first : {opening: [], parts: [], problem: ""}, says);
    }
    function with_(found, says) {
      found.says = says ? says.clips : [];
      found.task = says && says.task;
      found.problem = found.problem || says && says.problem || "";
      return found;
    }
    if (sound.problem) problems.push("Audio: " + sound.problem);
    else if (ideas.length && !sounds) problems.push("No audio yet: make it with Smart Notes.");
    problems.forEach(function (text) {
      C.el(root.querySelector(".lc-problems"), "p", "", text);
    });
    A.aiVoice(document.getElementById("ie-ai"), sound.opening.concat.apply(sound.says, parts));
    if (!ideas.length) return null;

    /* --- what is played, in order: [{clip, idea, intro}] ------------------------------------- */
    var scene = S.scene(K.raw("tags"), [K.raw("context"), K.raw("speakers"), K.raw("task")].join(" "),
      K.raw("part"));
    var far = ((ideas[0].heard.filter(function (line) { return line.key; })[0]) || {}).letter;
    var opening = opens(), introduced = !opening.length, written = {};
    function item(clip, idea, intro) { return {clip: clip, idea: idea, intro: !!intro}; }
    function say(clip, who, narrator) {
      return Object.assign({}, clip, {lines: [{at: 0, line: {who: who, narrator: narrator || ""}}]});
    }
    /* The narrator, the silence after them, and a phone's ring. Dictation has a task of its own. */
    function opens() {
      var words = sound.opening.slice(), pause = setting(cfg, "NARRATOR_PAUSE_SECONDS", 2.5);
      if (dictation) {
        words = words.map(R.situation).filter(Boolean);
        if (sound.task) words.push(say(sound.task, "Narrator", "task"));
      }
      if (!words.length) return [];
      var out = words.map(function (clip) { return item(clip, 0, true); });
      if (sound.made === "recording" && !dictation) return out;   /* it holds its own silence */
      out.push(item(say(S.silence(pause), "The recording starts now"), 0, true));
      if (sound.whole && scene.kind === "phone" && scene.rings) {
        out.push(item(say(S.ring(K.raw("accent")), "Phone"), 0));
      }
      return out;
    }
    if (sound.made === "clips") {
      S.dress([].concat.apply([], parts).map(function (clip) {
        var line = clip.lines[0];
        return {clip: clip, how: line ? S.of(scene, line.line.letter, far) : ""};
      }));
    }
    /* how: "" as the idea is reached, "again" replayed, "on" from there to the last line, "all"
       the whole recording. */
    function list(i, how) {
      var on = how === "on" || how === "all";
      var out = how === "all" || !i && !introduced ? opening.slice() : [];
      for (var j = i; j < (on ? ideas.length : i + 1); j++) {
        var only = dictation && how === "again" && written[j];
        if (!only) out = out.concat(parts[j].map(function (clip) { return item(clip, j); }));
        if (!on && sound.says[j]) {
          if (!only && parts[j].length) out.push(item(say(S.silence(1), "Now write this sentence"), j));
          out.push(Object.assign(item(say(sound.says[j], "The sentence to write"), j), {says: true}));
        }
      }
      return on ? R.joined(out) : out;
    }

    var media = document.getElementById("dynPlayer"), now = null, rows = [], filled = {};
    if (media) {
      media.addEventListener("playing", function () { if (now) lesson.sounding(); });
      /* A file that cannot be played: the idea is asked all the same. The player tries a second
         address first, so a failure counts once nothing plays a while later. */
      media.addEventListener("error", function () {
        var failed = now;
        setTimeout(function () {
          if (!failed || now !== failed || !media.error) return;
          C.el(root.querySelector(".lc-problems"), "p", "", "This audio cannot be played: " +
            failed.item.clip.file);
          failed.over();
        }, 1500);
      });
      media.addEventListener("timeupdate", function () { if (now && lesson) follow(); });
    }
    /* Where the sound is: the bar, who is speaking, the words that light up. */
    function follow(first) {
      var clip = now.item.clip, from = clip.start || 0;
      var time = first ? from : Math.max(media.currentTime || 0, from);
      var long = (clip.end === null || clip.end === undefined ? media.duration : clip.end) - from;
      var share = long > 0 ? Math.max(0, Math.min(1, (time - from) / long)) : 0;
      var line = clip.lines.filter(function (mark) { return mark.at <= time + 0.05; }).pop();
      line = line ? line.line : (clip.lines[0] || {}).line || {who: "Playing"};
      var end = now.span && (now.span[1] === null ? media.duration : now.span[1]);
      lesson.progress(end ? (time - now.span[0]) / (end - now.span[0]) : (now.at + share) / now.of, line.who);
      light(now.item.intro ? line.narrator : "");
      follows(line);
    }
    function light(what) {
      root.classList.toggle("lc-told", !!what);
      ["scene", "task"].forEach(function (one) { root.classList.toggle("lc-told-" + one, what === one); });
    }
    /* The line being said, marked in the whole conversation. */
    function follows(line) {
      if (now.said === line) return;
      now.said = line;
      if (now.all && line.key) {
        ideas.forEach(function (idea, i) {
          if (idea.heard.indexOf(line) < 0) return;
          lesson.reached(i);
          if (filled[i]) filled[i]();
        });
      }
      rows.forEach(function (row) {
        var on = row.line === line;
        row.node.classList.toggle("lc-saying", on);
        if (on && now.all && row.node.scrollIntoView) row.node.scrollIntoView({block: "nearest"});
      });
    }
    function quiet() {
      if (playing) playing.stop();
      playing = now = null;
      light("");
      rows.forEach(function (row) { row.node.classList.remove("lc-saying"); });
      if (lesson) lesson.introducing(false);
    }
    function play(items, done, all) {
      quiet();
      /* Stretches of one recording: the bar is its time. */
      var span = items.length && items.every(function (one) {
        return one.clip.file === items[0].clip.file && one.clip.start !== null;
      }) ? [items[0].clip.start, items[items.length - 1].clip.end] : null;
      playing = A.play(items.map(function (one) { return one.clip; }), {
        started: function (at) {
          var one = items[at];
          now = {item: one, at: at, of: items.length, span: span, all: all, over: function () {
            quiet();
            done();
          }, skip: function () {
            introduced = true;
            play(items.slice(items.findIndex(function (next) { return !next.intro; })), done, all);
          }};
          if (!one.intro) introduced = true;
          if (one.says) written[one.idea] = true;
          lesson.introducing(one.intro);
          follow(true);
        },
        done: function () {
          quiet();
          done();
        }
      });
    }
    var player = !sounds ? null : {
      play: function (i, done, how) { play(list(i, how), done, how === "on" || how === "all"); },
      skip: function () { if (now) now.skip(); },
      stop: quiet,
      pause: function () { if (media) media.pause(); },
      resume: function () {
        var going = media && media.play();
        if (going && going.catch) going.catch(function () { /* the next press plays it */ });
      }
    };

    /* --- the lines, with what is not answered yet hidden ------------------------------------- */
    /* The words that answer the ideas still open. */
    function open() {
      return dictation ? [] : [].concat.apply([], ideas.map(function (idea, i) {
        return lesson.done(i) ? [] : forms(idea);
      }));
    }
    function forms(idea) { return [idea.answer].concat(idea.also); }
    /* Whether a line gives idea away: it says its answer, or the sentence to write. */
    function tells(idea, text) {
      if (dictation) {
        var a = C.fold(C.plain(text), true), b = C.fold(idea.say, true);
        return a.indexOf(b) >= 0 || b.indexOf(a) >= 0;
      }
      return C.pieces(text, forms(idea)).some(function (p) { return p.key; });
    }
    /* One line in parent, its row returned; hide: all of it blurred. Its [[ ]] are the answer of
       the idea it is written under, which it may lead on from: marked once that is answered. */
    function draw(parent, line, hide) {
      var row = C.el(parent, "p", "lc-spoken" + (line.between ? " lc-between" : ""));
      if (line.who) C.el(row, "b", "", line.who + " ");
      if (hide) C.blur(row, line.text);
      else if (dictation) C.words(row, [{text: C.plain(line.text)}], true);
      else {
        var under = ideas[parseInt(line.key, 10) - 1], seen = under && lesson.done(under.at);
        C.pieces(line.text, seen ? forms(under) : open()).forEach(function (p) {
          if (p.key) C.words(row, [p], seen);
          else C.words(row, C.pieces(p.text, open()), false);
        });
      }
      return row;
    }
    /* What is heard for idea i, what is not answered yet hidden: [{line, node}]. */
    function lines(parent, i) {
      var idea = ideas[i], done = lesson.done(i);
      var known = idea.heard.some(function (l) { return !l.between && tells(idea, l.text); });
      return idea.heard.map(function (line) {
        var hide = !done && (tells(idea, line.text) || !known && !line.between);
        return {line: line, node: draw(parent, line, hide)};
      });
    }
    function peek(box, i) {
      if (!lesson.heard(i)) {
        C.el(box, "p", "", "Listen once first.");
        return;
      }
      lines(box, i);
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
    /* The whole conversation: it plays from the start, or from the part that is pressed. */
    function whole(box) {
      rows = [];
      filled = {};
      if (player) lesson.playRow(box);
      ideas.forEach(function (idea, i) {
        var row = C.button(box, "lc-part", "", function () { if (player) lesson.play(i); });
        var m = lesson.mark(i);
        C.el(row, "small", m ? (m.right ? "lc-ok" : "lc-no") : "",
          (m ? (m.right ? "\u2713 " : "\u2717 ") : "") + (dictation ? "Sentence " + (i + 1) : idea.label));
        var side = C.el(row, "span");
        function fill() {
          C.clear(side);
          delete filled[i];
          rows = rows.concat(lines(side, i));
          if (m && !m.right) {
            C.el(side, "p", "lc-yours", m.text ?
              (m.said ? "You said " : "You wrote ") + m.text : "No answer.");
          }
        }
        if (lesson.heard(i)) fill();
        else {
          C.el(side, "p", "lc-spoken lc-between", "Listen once first.");
          filled[i] = fill;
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
      root: root, id: K.key() + ":" + o.exercise, look: cfg.LOOK,
      /* The narrator says what there is to read. */
      readSeconds: opening.length ? 0 : cfg.READ_SECONDS,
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
