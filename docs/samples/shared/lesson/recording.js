/* A listening lesson's recording, first word to last: what the Ideas field says is heard, and the
   sound of it in an audio field. Written in docs/samples/shared/lesson/recording.js: edit it
   there. It uses the kit (IELTSKit), the player (IELTSAudio), LessonCard and LessonSound. Ideas:
     narrator: You will hear a woman phoning a sports centre.    above the first idea, read out
     narrator: Complete the form. Write one word for each answer.    before it; the last line is
                                        the task. With none, the Context and the Task are read.
     ~ B(m): Bankside Sports Centre, hello.     a linking line: heard, never asked about
     ## Day | Day: ___ morning          the tab and the line of the sheet
     answer: Saturday                   also: other forms the test accepts, split by ||
     B(m): I was hoping for Friday.     a voiced line: the speaker's letter and sex
     A(f): There's space on [[Saturday]].     [[ ]]: the words that say the answer
     ~ B(m): Saturday it is, then.      it leads into the next idea and is heard with it; after
                                        the last idea, the lines that close the conversation
     trap: ...   say: the sentence Dictation asks (an idea without one is left out there)   vi: ...
   The Speakers field names the letters: A = Staff || B = Visitor.
   Audio, Audio 2 and Audio 3 each hold one of:
     one clip per line, the narrator's first, then every line in order;
     one recording whose Cues (Cues 2, Cues 3) say when each line starts: n1@0 and n2@00:05 for the
       narrator, 0.1@00:12.4 for the first line above the first idea, 1.2@00:21 for the second
       line of idea 1 (an end may follow: 1.2@00:21-00:25), 1s@00:15-00:17.2 for its say sentence;
     what older notes hold: one clip per line but for the narrator and the ~ lines, one per idea,
       or a recording whose Cues time only the ideas, 1@00:12.4-00:21.
   Echo audio holds Dictation's own task read out (or not), then one clip per say sentence; the
   task alone where Cues times the sentences. */
window.LessonRecording = (function () {
  var K = window.IELTSKit, A = window.IELTSAudio, C = window.LessonCard, R = {};
  var KEYS = ["narrator", "answer", "also", "wrong", "trap", "say", "vi"];
  var SPOKEN = /^([A-Z])\(([fm])\):\s*(.+)$/;
  var CUE = /^(n?\d+(?:\.\d+)?s?)\s*@\s*([\d:.]+)(?:\s*-\s*([\d:.]+))?$/;

  function field(name) { return document.getElementById("ie-d-" + name); }
  function seconds(stamp) {
    return stamp.split(":").reduce(function (sum, part) { return sum * 60 + parseFloat(part); }, 0);
  }
  /* {narrator: [text], ideas, problems}: every line is {who, letter, text, between, key}, key its
     name in Cues; an idea's heard lines are its own and those that lead into it. */
  R.read = function () {
    var found = C.parse(field("ideas"), KEYS), names = {}, problems = [];
    C.parts(K.raw("speakers")).forEach(function (part) {
      var pair = /^([A-Z])\s*=\s*(.+)$/.exec(part);
      if (pair) names[pair[1]] = pair[2].trim();
    });
    function block(rows, at, where) {
      var said = 0;
      return rows.map(function (row) {
        var spoken = SPOKEN.exec(row.text), between = row.sign === "~" || !at;
        if (!spoken && !between) {
          problems.push(where + ": this line needs its speaker, as A(f): or B(m): \u201c" +
            row.text + "\u201d");
        }
        return {who: spoken ? names[spoken[1]] || spoken[1] : "", letter: spoken ? spoken[1] : "",
          between: between, text: spoken ? spoken[3] : row.text,
          key: spoken ? at + "." + (said += 1) : ""};
      });
    }
    function one(idea, key) { return (idea.values[key] || [""])[0]; }
    var before = block(found.before, 0, "");
    var ideas = found.ideas.map(function (idea, i) {
      var name = idea.label || "Idea " + (i + 1);
      if (!one(idea, "answer")) problems.push(name + ": it has no answer: line");
      return {at: i, label: name, gap: idea.rest || name, answer: one(idea, "answer"),
        also: C.parts(one(idea, "also")), trap: one(idea, "trap"), say: one(idea, "say"),
        vi: one(idea, "vi"), lines: block(idea.lines, i + 1, name)};
    });
    if (!ideas.length) problems.push("Ideas has no idea: each one opens with ## and its name");
    var leads = before;
    ideas.forEach(function (idea, i) {
      var last = idea.lines.length;
      while (i < ideas.length - 1 && last && idea.lines[last - 1].between) last -= 1;
      idea.heard = leads.concat(idea.lines.slice(0, last));
      leads = idea.lines.slice(last);
    });
    var narrator = (found.values.narrator || []).filter(Boolean);
    if (!narrator.length) narrator = [K.raw("context"), K.raw("task")].filter(Boolean);
    return {narrator: narrator, ideas: ideas, problems: problems};
  };
  /* The ideas a card asks, each heard from where the last one ended: what leads to an idea that
     is left out is heard with the next one, and what follows the last, with the last. */
  R.asked = function (ideas, wanted) {
    var out = [], left = [];
    ideas.forEach(function (idea) {
      var all = left.concat([idea.at]);
      if (wanted(idea)) {
        out.push(Object.assign({}, idea, {parts: all}));
        left = [];
      } else left = all;
    });
    if (out.length) out[out.length - 1].parts = out[out.length - 1].parts.concat(left);
    out.forEach(function (idea) {
      idea.heard = idea.parts.reduce(function (sum, at) { return sum.concat(ideas[at].heard); }, []);
    });
    return out;
  };

  /* The times of one recording: {"1.2": [start, end or null], "1s": [start, end]}. */
  R.cues = function (text) {
    var times = {};
    C.parts(text).forEach(function (part) {
      var cue = CUE.exec(part);
      if (cue) times[cue[1]] = [seconds(cue[2]), cue[3] ? seconds(cue[3]) : null];
    });
    return times;
  };
  function stretch(file, start, end, lines) {
    return {file: file, start: start, end: end, lines: lines || [],
      url: file + "#t=" + start + (end === null ? "" : "," + end)};
  }
  function told(text, n, all) {
    return {who: "Narrator", letter: "", text: text, key: "n" + (n + 1),
      narrator: all > 1 && n === all - 1 ? "task" : "scene"};
  }
  function spoken(line) { return line.key; }
  function voiced(line) { return line.key && !line.between; }
  function count(ideas, which) {
    return ideas.reduce(function (sum, idea) { return sum + idea.heard.filter(which).length; }, 0);
  }

  /* The sound of an audio field (role): {opening: [clip], parts: [[clip]] (one list per idea
     read), whole (its first line to its last is there), made ("clips" or "recording"), problem}.
     A clip is the player's, with lines: [{at (s, in its file), line}]. */
  R.sound = function (role, cues, read) {
    var clips = A.clips(role), times = R.cues(cues), ideas = read.ideas;
    var none = {opening: [], parts: [], whole: false, made: "", problem: ""};
    if (!clips.length || !ideas.length) return none;
    if (clips.length === 1 && Object.keys(times).length) return timed(clips[0].file, times, read);
    var said = count(ideas, voiced), all = count(ideas, spoken), n = read.narrator.length, at = 0;
    function each(which) {
      return ideas.map(function (idea) {
        return idea.heard.filter(which).map(function (line) {
          return Object.assign(clips[at++], {lines: [{at: 0, line: line}]});
        });
      });
    }
    if (clips.length === n + all) {
      var opening = clips.slice(0, n).map(function (clip, i) {
        return Object.assign(clip, {lines: [{at: 0, line: told(read.narrator[i], i, n)}]});
      });
      at = n;
      return {opening: opening, parts: each(spoken), whole: true, made: "clips", problem: ""};
    }
    if (clips.length === all) {
      return {opening: [], parts: each(spoken), whole: true, made: "clips", problem: ""};
    }
    if (clips.length === said) {
      return {opening: [], parts: each(voiced), whole: false, made: "clips", problem: ""};
    }
    if (clips.length === ideas.length) {
      return {opening: [], whole: false, made: "clips", problem: "",
        parts: clips.map(function (clip) { return [Object.assign(clip, {lines: []})]; })};
    }
    none.problem = "It holds " + clips.length + " clips for " + (n + all) + " lines: make it again";
    return none;
  };
  function timed(file, times, read) {
    var ideas = read.ideas;
    function starts(lines) {
      return lines.filter(function (line) { return times[line.key]; }).map(function (line) {
        return {at: times[line.key][0], line: line};
      });
    }
    var marks = ideas.map(function (idea) { return starts(idea.heard); });
    var parts = ideas.map(function (idea, i) {
      var own = times[i + 1], next = marks[i + 1], from = marks[i];
      if (!from.length) return own ? [stretch(file, own[0], own[1])] : [];
      return [stretch(file, from[0].at, next && next.length ? next[0].at :
        times[from[from.length - 1].line.key][1], from)];
    });
    var words = starts(read.narrator.map(function (text, i) {
      return told(text, i, read.narrator.length);
    }));
    var opens = words.length && marks[0] && marks[0].length;
    return {opening: opens ? [stretch(file, words[0].at, marks[0][0].at, words)] : [],
      parts: parts, made: "recording", whole: marks.every(function (m) { return m.length; }),
      problem: parts.some(function (p) { return !p.length; }) ? "Cues does not time every idea" : ""};
  }
  /* The say sentences of ideas: {task: clip or null, clips: [clip], problem}: stretches of the
     recording where Cues times them all, else Echo audio's clips. */
  R.sentences = function (role, cues, ideas) {
    var file = A.clips(role), times = R.cues(cues);
    var cut = ideas.map(function (idea) { return times[idea.at + 1 + "s"]; });
    var clips = A.clips("echo"), more = clips.length - ideas.length, task = more === 1 ? clips[0] : null;
    if (file.length === 1 && cut.every(Boolean)) {
      if (clips.length === 1) task = clips[0];
      return {task: task, problem: "", clips: cut.map(function (time) {
        return stretch(file[0].file, time[0], time[1]);
      })};
    }
    if (!clips.length || more === 0 || more === 1) {
      return {task: task, clips: clips.slice(task ? 1 : 0), problem: ""};
    }
    return {task: null, clips: [], problem: "It holds " + clips.length + " clips for " +
      ideas.length + " sentences: make it again"};
  };
  /* What a clip says of the situation, without the task it may go on to; null when it says none. */
  R.situation = function (clip) {
    var task = clip.lines.filter(function (mark) { return mark.line.narrator === "task"; })[0];
    if (!task) return clip;
    if (task === clip.lines[0]) return null;
    return stretch(clip.file, clip.start, task.at, clip.lines.filter(function (mark) { return mark !== task; }));
  };
  /* Stretches of one recording that follow each other, as one: heard with no gap. The narrator's
     stays apart, to be skipped. */
  R.joined = function (items) {
    return items.reduce(function (out, item) {
      var last = out[out.length - 1], a = last && last.clip, b = item.clip;
      if (a && a.end !== null && a.end === b.start && a.file === b.file && last.intro === item.intro) {
        out[out.length - 1] = Object.assign({}, last,
          {clip: stretch(a.file, a.start, b.end, a.lines.concat(b.lines))});
      } else out.push(item);
      return out;
    }, []);
  };
  /* Which of Audio, Audio 2 and Audio 3 this showing plays: Audio the first three times, then
     each in turn. */
  R.slot = function () {
    var facts = window.omniaCard, reps = facts && facts.reps || 0;
    return reps < 3 ? 0 : reps % 3;
  };
  return R;
})();
