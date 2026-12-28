# Dictation Notebook

## Manifest

```json manifest
{
  "manifest_version": 1,
  "id": "dictation-notebook",
  "title": "Dictation Notebook",
  "intro": {
    "en": "A picture, a cassette and a notebook. Hear a line, write its missing words, then every word.",
    "vi": "Một bức ảnh, một cuốn băng và một cuốn vở. Nghe từng câu, chép những từ còn thiếu, rồi chép trọn câu."
  },
  "summary": "Dictation, one tape a note. A picture hangs over a cassette player; the tape says a few short sentences, and you write them in a notebook beside it. At first the key phrase of each sentence is missing and the rest stands there; once you know it, you write every word. A word is checked as you finish it, with a hint on what is wrong and never the word itself. British and American spelling, short forms and numbers all count. A finished sentence stands in handwriting with its phrase marked and its Vietnamese under it. It plays on a phone too, without Omnia. No tapes are included: add your own.",
  "summaries": {
    "vi": "Chép chính tả, mỗi note là một cuốn băng. Một bức ảnh treo phía trên máy cassette; băng đọc vài câu ngắn, và bạn chép chúng vào cuốn vở bên cạnh. Lúc đầu mỗi câu chỉ thiếu cụm từ chính, phần còn lại có sẵn; khi đã thuộc, bạn chép trọn từng từ. Mỗi từ được kiểm tra ngay khi viết xong, kèm lời nhắc sai ở đâu chứ không bao giờ cho sẵn từ đó. Chính tả Anh hay Mỹ, dạng viết tắt và số đều được tính là đúng. Câu xong hiện bằng chữ viết tay, cụm từ được tô, bên dưới là tiếng Việt. Dùng được cả trên điện thoại, không cần Omnia. Mẫu không kèm cuốn băng nào: hãy thêm của bạn."
  },
  "version": "1.0.2",
  "changes": [
    {
      "version": "1.0.2",
      "en": [
        "A tape with no line that can be read: the player stands still instead of raising an error."
      ],
      "vi": [
        "Băng không có câu nào đọc được: máy cassette đứng yên thay vì báo lỗi."
      ]
    },
    {
      "version": "1.0.1",
      "en": [
        "A tape with many lines: the letters on the player are no longer cut in half, and the line you are on always shows its letter."
      ],
      "vi": [
        "Băng có nhiều câu: chữ cái trên máy cassette không còn bị cắt đôi, và câu đang làm luôn hiện chữ cái của nó."
      ]
    },
    {
      "version": "1.0.0",
      "en": [
        "First version: one card per tape, with its picture, the player and the notebook."
      ],
      "vi": [
        "Phiên bản đầu tiên: mỗi cuốn băng một thẻ, với bức ảnh, máy cassette và cuốn vở."
      ]
    }
  ],
  "guide": "guide.md",
  "guides": {
    "en": "guide.md",
    "vi": "guide.vi.md"
  },
  "features": {
    "add_tapes": {
      "default_on": true,
      "note_type": {}
    },
    "tape_notebook": {
      "default_on": true,
      "note_type": {}
    },
    "lesson_walk": {
      "default_on": true,
      "note_type": {
        "enabled": true,
        "grade_by": "words"
      },
      "unused": [
        "opening"
      ]
    }
  },
  "settings": {
    "answer_grading": {
      "cards": {
        "Tape": {
          "choice_good_from": 0.9,
          "choice_hard_from": 0.7,
          "choice_slow_seconds": 0
        }
      }
    },
    "voice_answer": {
      "cards": {
        "Tape": {
          "mode": "auto",
          "say_verdict": false,
          "say_again_when_wrong": true,
          "say_again_tries": 2,
          "move_on_when_right": true
        }
      },
      "off": [
        "Tape"
      ]
    },
    "auto_flip": {
      "cards": {
        "Tape": {
          "mode": "auto",
          "delay_question_seconds": 30,
          "delay_answer_seconds": 5
        }
      },
      "off": [
        "Tape"
      ]
    },
    "audio_speed": {
      "off": [
        ""
      ]
    }
  },
  "recommended": [
    {
      "card": "Tape",
      "feature": "Idea by Idea",
      "setting": "On (set up by Install): the card is graded by the share of its words",
      "why": "One word missed is one word of the tape, and not a sentence failed."
    },
    {
      "card": "Tape",
      "feature": "Answer Grading",
      "setting": "On; for this card: Good from 90%, Hard from 70%, Slower than 0 (off)",
      "why": "With sixteen words to write, one missed is still Good and two are Hard."
    },
    {
      "card": "Tape",
      "feature": "Voice Answer",
      "setting": "Set up but off until you press Voice on the card: hands-free, Say it again when it was wrong (2 tries), Move on when it was right",
      "why": "You say each sentence after the tape instead of writing it."
    },
    {
      "card": "Tape",
      "feature": "Auto Flip",
      "setting": "Set up but off until you press Auto on the card: 30 s to write a sentence, 5 s to read it",
      "why": "It shows a sentence when its time is up, then plays the next one. It waits while you write."
    }
  ]
}
```

## Note type

```json note-type
{
  "name": "Dictation Notebook",
  "fields": [
    "ID",
    "Title",
    "Context",
    "Tape",
    "Photo",
    "Audio",
    "Lines",
    "Answer",
    "Source",
    "Notes"
  ],
  "sort_field": "ID"
}
```

## Card templates

### Tape

```html front
<script>
  /* ===== Settings: edit these to tune this card ===== */
  var CFG = {
    WRITE: "phrases",      // what you write: "phrases" (the marked ones, the rest stands there) or "every" (each word)
    CHECK: "word",         // when it is checked: "word" (at Space) or "line" (at Enter)
    TRIES: 2,              // a word is your own when it is right within so many tries, without a hint
    BLANKS: "length",      // a blank shows: "length" (about how long the word is), "first" (its first letter too) or "same"
    HINT_AFTER: 2,         // a hint may be asked after so many plays of the line; 0: at any time, -1: never
    OPENS: "line",         // a tape opens with its first "line", or the "whole" track before it
    NEXT_LINE: true,       // a finished line plays the next one
    SPEED: 1,              // the speed a tape opens with
    BACK_SECONDS: 3,       // how far the back button goes back
    KEY_PHRASE: true,      // mark the key phrase of a finished line
    VIETNAMESE: "line",    // the Vietnamese: under the "line", on the "back", or "none"
    PICTURE_ANSWER: "show",// the line that fits the picture (the field Answer): "show" on the back, "ask" after the last line, or "none"
    DARK_LOOK: "evening",  // when Anki is dark: "evening", or "day" as always
    LINE_TAIL_MS: 150,     // a line plays this much past its end, so its last sound is not cut
    READ_MS: 900,          // the first line plays after this long
    NEXT_MS: 1300,         // ... and the next one, this long after a line is finished
    WRITING_MS: 10000,     // Auto waits while you write, and this long after the last letter
    ASK_SECONDS: 30,       // Auto without Omnia: time to write a line
    ANSWER_SECONDS: 5,     // Auto without Omnia: time to read it
    GOOD_FROM: 0.9,        // the back suggests Good from this share of the words (with Omnia: Answer Grading's marks)
    HARD_FROM: 0.7         // ... and Hard from this one, else Again
  };
  /* ===== end of settings ===== */
</script>
<div class="dn" id="dn" data-omnia-walk="dictation" lang="en">
  <div class="dn-set" id="dn-set">
    <div class="dn-room"><div class="dn-wall">
      <div class="dn-hang"><div class="dn-frame"><svg class="dn-cord" viewBox="0 0 190 24" preserveAspectRatio="none" aria-hidden="true"><path d="M0 24L95 0L190 24"></path></svg><div class="dn-photo" id="dn-photo">{{Photo}}</div></div></div>
      <div class="dn-deck"><div class="dn-player" id="dn-player"></div></div>
    </div></div>
    <div class="dn-side">
      <div class="dn-head" id="dn-head"><div class="dn-row"><h1 id="dn-title">{{Title}}</h1></div><p class="dn-task" id="dn-task">{{Context}}</p></div>
      <div class="dn-scroll"><div class="dn-notes"></div><div class="dn-page"><div class="dn-rows"></div></div><div class="dn-under"></div></div>
      <div class="dn-foot"></div>
    </div>
  </div>
</div>
<div class="dn-data" hidden><div id="dn-d-id">{{ID}}</div><div id="dn-d-tape">{{Tape}}</div><div id="dn-d-lines">{{Lines}}</div><div id="dn-d-answer">{{Answer}}</div><div id="dn-audio">{{Audio}}</div></div>
<script>
/* sample-words:begin */
/* Which written words are one word, for the cards of the samples: British or American, short or
   long, digits or letters, one word or two. Not counted: capitals, marks around a word,
   apostrophes, hyphens, accents. The twin of core/language/spelling, held to it by a test that runs
   one table of cases on both; change the two together. scripts/dev/sample_blocks.py copies this
   block: edit it here, never in a sample.
   SampleWords.forms(word) -> every way of writing it, without spaces ([]: a mark nobody says);
   same(asked, given); compare(words, given) -> {ok: [true | false | null for a mark], extra}. */
var SampleWords = (function () {
  "use strict";
  /* [British, American], applied in order. */
  var RULES = [
    ["^axe$", "ax"],
    ["^jewellery$", "jewelry"],
    ["^omelette(?=s?$)", "omelet"],
    ["^programme(?=s?$)", "program"],
    ["^speciality$", "specialty"],
    ["^specialities$", "specialties"],
    ["^tyre(?=s?$)", "tire"],
    ["^whisky$", "whiskey"],
    ["^disc(?=s?$)", "disk"],
    ["^kerb(?=s?$)", "curb"],
    ["^appal(?=s?$)", "appall"],
    ["^acknowledgement", "acknowledgment"],
    ["^ageing", "aging"],
    ["^aluminium", "aluminum"],
    ["^artefact", "artifact"],
    ["^cheque", "check"],
    ["^cos(?=(y|ier|iest|ily|iness)$)", "coz"],
    ["^doughnut", "donut"],
    ["^draught", "draft"],
    ["^(distil|enrol|enthral|fulfil|instil)(?!l)", "$1l"],
    ["^grey", "gray"],
    ["^instalment", "installment"],
    ["^judgement", "judgment"],
    ["^(def|off|pret)ence", "$1ense"],
    ["^licence", "license"],
    ["^mould(?=(s|ed|ing|ings|er|ers|y|ier)?$)", "mold"],
    ["^moult(?=(s|ed|ing)?$)", "molt"],
    ["^moustache", "mustache"],
    ["^plough", "plow"],
    ["^practis(?=(e|es|ed|ing)$)", "practic"],
    ["^pyjama", "pajama"],
    ["^sceptic", "skeptic"],
    ["^(sk|w)ilful", "$1illful"],
    ["^smoulder", "smolder"],
    ["^sulph", "sulf"],
    ["^tranquillity", "tranquility"],
    ["^woollen", "woolen"],
    ["^yoghurt", "yogurt"],
    ["^(an|gyn|leuk)ae(?=m|sth|c)", "$1e"],
    ["^(arch|orthop|encyclop|p)ae(?=olog|d)", "$1e"],
    ["^haem", "hem"],
    ["^aesthet", "esthet"],
    ["^mediaeval", "medieval"],
    ["^diarrhoea", "diarrhea"],
    ["^foet(?=(us|uses|al)$)", "fet"],
    ["^oe(?=strogen|sophag)", "e"],
    ["^manoeuvre(?=s?$)", "maneuver"],
    ["^manoeuvred$", "maneuvered"],
    ["^manoeuvring$", "maneuvering"],
    ["^(\\w*theat|(?:epi)?cent|(?:kilo|centi|milli|micro|nano|deci|hecto)?(?:met|lit)|fib|sab|calib|somb|spect|lust|meag|och|sepulch|mit|goit|reconnoit|scept|saltpet)re(?=s?$)", "$1er"],
    ["^(\\w*theat|(?:epi)?cent|(?:kilo|centi|milli|micro|nano|deci|hecto)?(?:met|lit)|fib|sab|calib|somb|spect|lust|meag|och|sepulch|mit|goit|reconnoit|scept|saltpet)red$", "$1ered"],
    ["^(\\w*theat|(?:epi)?cent|(?:kilo|centi|milli|micro|nano|deci|hecto)?(?:met|lit)|fib|sab|calib|somb|spect|lust|meag|och|sepulch|mit|goit|reconnoit|scept|saltpet)ring$", "$1ering"],
    ["^(ana|cata|dia|mono|pro|epi|trave|homo)logue(?=s?$)", "$1log"],
    ["^(cata|dia)logu(?=(ed|er|ers|ing)$)", "$1log"],
    ["([aeiouy][a-z]*)our(?=(s|ed|ing|er|ers|able|ably|al|ally|ful|fully|less|ite|ites|hood|hoods|ist|ists|y|ly)?$)", "$1or"],
    ["([aeiouy][a-z]*[^aeiouy])is(?=(e|es|ed|er|ers|ing|able|ation|ations)$)", "$1iz"],
    ["([aeiouy][a-z]*l)ys(?=(e|es|ed|er|ers|ing)$)", "$1yz"],
    ["([aeiouy][a-z]*[aeo]|penci|stenci|counci|devi|tranqui)ll(?=(ed|ing|ings|er|ers|or|ors|ist|ists|ous|ously)$)", "$1l"]
  ];
  var KEPT = " amour amours analyses devour devours devoured ";
  var SHORT = {"can't": "can not", "dr": "doctor", "gonna": "going to", "gotta": "got to", "let's": "let us", "mr": "mister",
    "ok": "okay", "shan't": "shall not", "wanna": "want to", "won't": "will not"};
  var ENDINGS = [["n't", ["not"]], ["'re", ["are"]], ["'ve", ["have"]], ["'ll", ["will"]], ["'m", ["am"]],
    ["'d", ["would", "had"]], ["'s", ["is", "has"]]];
  var ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" ");
  var TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split(" ");
  /* How many words each side may give up for one another: "he's" for "he is", "lamp post" for
     "lamppost". */
  var SPANS = [[1, 1], [1, 2], [2, 1], [1, 3]];
  var known = {};

  function american(word) {
    if (KEPT.indexOf(" " + word + " ") >= 0) return word;
    return RULES.reduce(function (w, rule) { return w.replace(rule.made || (rule.made = new RegExp(rule[0], "g")), rule[1]); }, word);
  }
  function name(part) {
    if (!/^[0-9]{1,2}$/.test(part)) return part;
    var n = Number(part);
    return n < 20 ? ONES[n] : TENS[Math.floor(n / 10)] + (n % 10 ? ONES[n % 10] : "");
  }
  function joined(text) {
    return text.split(/[^a-z0-9']+/).filter(Boolean).map(function (part) { return american(name(part).replace(/'/g, "")); }).join("");
  }
  function forms(word) {
    var key = " " + word;
    if (known[key]) return known[key];
    var bare = String(word).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[\u2018\u2019\u02bc`]/g, "'").replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, "");
    var found = [joined(bare)];
    if (Object.prototype.hasOwnProperty.call(SHORT, bare)) found.push(joined(SHORT[bare]));
    else ENDINGS.some(function (ending) {
      var at = bare.length - ending[0].length;
      if (at <= 0 || bare.slice(at) !== ending[0]) return false;
      ending[1].forEach(function (full) { found.push(joined(bare.slice(0, at)) + full); });
      return true;
    });
    known[key] = found.filter(Boolean);
    return known[key];
  }
  /* Every form of words said one after another. */
  function run(words) {
    return words.reduce(function (runs, word) {
      return [].concat.apply([], runs.map(function (r) { return forms(word).map(function (f) { return r + f; }); }));
    }, [""]);
  }
  function meet(asked, i, a, said, j, b) {
    if (i + a > asked.length || j + b > said.length) return false;
    var given = run(said.slice(j, j + b));
    return run(asked.slice(i, i + a)).some(function (f) { return given.indexOf(f) >= 0; });
  }
  function compare(words, given) {
    var at = [], i, j, best = [], used = 0;
    var ok = words.map(function (word, n) { if (!forms(word).length) return null; at.push(n); return false; });
    var asked = at.map(function (n) { return words[n]; });
    var said = String(given || "").split(/\s+/).filter(function (w) { return forms(w).length; });
    for (i = asked.length; i >= 0; i--) {
      best[i] = [];
      for (j = said.length; j >= 0; j--) {
        if (i === asked.length || j === said.length) { best[i][j] = 0; continue; }
        best[i][j] = SPANS.reduce(function (most, s) {
          return meet(asked, i, s[0], said, j, s[1]) ? Math.max(most, s[0] + best[i + s[0]][j + s[1]]) : most;
        }, Math.max(best[i + 1][j], best[i][j + 1]));
      }
    }
    for (i = j = 0; i < asked.length && j < said.length;) {
      var span = SPANS.filter(function (s) {
        return meet(asked, i, s[0], said, j, s[1]) && s[0] + best[i + s[0]][j + s[1]] === best[i][j];
      })[0];
      if (span) {
        for (var n = 0; n < span[0]; n++) ok[at[i + n]] = true;
        used += span[1];
        i += span[0];
        j += span[1];
      } else if (best[i][j + 1] >= best[i + 1][j]) j++;
      else i++;
    }
    return {ok: ok, extra: used < said.length};
  }
  function same(asked, given) {
    return forms(asked).some(function (f) { return forms(given).indexOf(f) >= 0; });
  }
  return {RULES: RULES.map(function (r) { return [r[0], r[1]]; }), SHORT: SHORT, ENDINGS: ENDINGS, forms: forms, same: same, compare: compare};
})();
/* sample-words:end */
/* sample-stretch:begin */
/* One stretch of a sound or a film played: from a line's start to its end, again and again, at a
   speed of its own (the pitch kept, as the browser does). For any card with an <audio> or <video>
   it plays itself; how it looks is the card's. scripts/dev/sample_blocks.py copies this block: edit
   it here, never in a sample.
   var clip = SampleStretch(media, {tail, blocked()}): ``tail``: seconds played past a stretch's
   end, so its last sound is not cut; ``blocked``: the app waits for a tap before it plays.
   play(t) from t on; stretch(start, end, done) once, or as often as repeat(n) asks (-1: until
   repeat(0)), then done(); hold({start, end}) over and over until hold(null); on(), start(), halt(),
   drop() forgets the stretch; back(s); rate(value); now(); ending() whether a stretch plays.
   The card calls beat() whenever the media says its time moved. */
function SampleStretch(media, options) {
  "use strict";
  var o = options || {}, REST = 450;   /* between two plays of a stretch that repeats, in ms */
  var speed = 1, stopAt = null, onStop = null, times = 0, held = null, timer = 0, clip = {};
  function past(end) { return media && media.ended || clip.now() >= end + (o.tail || 0); }
  clip.now = function () { return media ? media.currentTime || 0 : 0; };
  clip.on = function () { return !!media && media.paused === false; };
  clip.ending = function () { return stopAt !== null; };
  clip.start = function () {
    if (!media || !media.play) return;
    media.playbackRate = speed;
    var going = media.play();
    if (going && going.catch) going.catch(function (e) {
      if (e && e.name === "NotAllowedError" && o.blocked) o.blocked();
    });
  };
  clip.halt = function () { if (media && media.pause) media.pause(); };
  clip.drop = function () {
    clearTimeout(timer);
    stopAt = null;
    onStop = null;
  };
  clip.play = function (t) {
    clip.drop();
    if (media) media.currentTime = Math.max(0, t);
    clip.start();
  };
  clip.stretch = function (start, end, done) {
    clip.halt();
    clip.play(start);
    stopAt = end;
    onStop = function () {
      if (times === 0 || times === 1) {
        clip.repeat(0);
        done();
        return;
      }
      if (times > 0) times -= 1;
      timer = setTimeout(function () { clip.stretch(start, end, done); }, REST);
    };
    if (!media || media.error) timer = setTimeout(function () {   /* nothing to hear: go on */
      clip.drop();
      clip.repeat(0);
      done();
    }, 0);
  };
  clip.repeat = function (n) {
    times = n;
    if (o.repeating) o.repeating(n);
  };
  clip.repeats = function () { return times; };
  clip.hold = function (stretch) { held = stretch; };
  clip.back = function (s) { if (media) media.currentTime = Math.max(0, clip.now() - s); };
  clip.rate = function (value) {
    if (value === undefined) return speed;
    speed = value;
    if (media) media.playbackRate = speed;
    return speed;
  };
  clip.beat = function () {
    if (held && past(held.end)) {
      var ended = media.ended;
      media.currentTime = held.start;
      if (ended) clip.start();
    } else if (stopAt !== null && past(stopAt)) {
      var done = onStop;
      clip.drop();
      clip.halt();
      if (done) done();
    }
  };
  return clip;
}
/* sample-stretch:end */
/* sample-steps:begin */
/* A card asked in steps, and Omnia: what the page says and hears, Voice and Auto, and Auto's own
   count where there is no Omnia. For any card that defines its steps itself (a film's lines, a
   lesson's ideas); how it looks is the card's. scripts/dev/sample_blocks.py copies this block: edit
   it here, never in a sample.
   With Omnia the feature lesson_walk ("Idea by Idea") lets Voice Answer and Auto Flip do for a step
   what they do for a card. The page says begin, away, ask, answer, shown, typing, focus, reading,
   switch …; it hears window.omniaLesson.take({type: …}). Every pycmd call is behind typeof pycmd.
   var steps = SampleSteps({auto: where this device remembers Auto, switched(): Voice or Auto
   changed, left(n): the seconds left, null for none, idle(): the count waits}).
   begin(data, heard) starts an exercise; tell(op, data, reply) says something once Omnia has
   answered; keyboard(on) while a box has it; turn("voice" | "auto") presses a switch, then(); count(n,
   done) counts for the page alone; hear(run) hands every message to run. */
function SampleSteps(options) {
  "use strict";
  var o = options || {}, facts = window.omniaCard, card = facts && facts.card_id ? facts.card_id : null;
  var steps = {omnia: null, voice: false, auto: false, live: true}, typing = false, timer = 0;
  function to(plugin, op, data, reply) {
    if (typeof pycmd !== "function" || !card) return;
    data.card_id = card;
    pycmd("omnia:" + JSON.stringify({plugin: plugin, op: op, data: data}), reply || function () { /* nothing to do */ });
  }
  function post(op, data, reply) { to("lesson_walk", op, data, reply); }
  function keep(value) {
    try {
      if (value === undefined) return window.localStorage.getItem(o.auto) === "1";
      window.localStorage.setItem(o.auto, value ? "1" : "0");
    } catch (e) { /* this card only */ }
    return !!value;
  }
  function take(reply) {
    steps.voice = !!reply.voice;
    steps.auto = !!reply.auto;
    if (!steps.auto) steps.left(null);
    if (o.switched) o.switched();
  }
  steps.post = post;
  steps.to = to;   /* another feature of Omnia, by its id */
  steps.tell = function (op, data, reply) { if (steps.omnia) post(op, data || {}, reply); };
  /* Without Omnia Auto is this device's own. */
  steps.alone = function () { take({auto: keep()}); };
  steps.begin = function (data, heard) {
    post("begin", data, function (r) {
      if (!r || !r.ok || !steps.live || heard && heard(r) === false) return;
      steps.omnia = r;
      if (typing) steps.tell("focus", {held: true});   /* a box had the keyboard before Omnia answered */
      take(r);
      if (o.begun) o.begun(r);
    });
  };
  steps.keyboard = function (on) {
    if (on === typing) return;
    typing = on;
    steps.tell("focus", {held: on});
  };
  steps.typing = function () { return typing; };
  steps.turn = function (what, then) {
    var on = !steps[what];
    if (!steps.omnia) {
      take({auto: keep(on)});
      then();
      return;
    }
    steps.tell("switch", {what: what, on: on}, function (r) {
      if (!r || !steps.live) return;
      take(r);
      then();
    });
  };
  steps.left = function (n) {
    clearTimeout(timer);
    if (o.left) o.left(n);
  };
  steps.count = function (n, done) {
    steps.left(null);
    if (steps.omnia || !steps.auto) return;
    steps.left(n);
    timer = setTimeout(function () {
      if (!steps.live) return;
      if (o.idle && o.idle()) steps.count(n, done);
      else if (n > 1) steps.count(n - 1, done);
      else done();
    }, 1000);
  };
  steps.hear = function (run) {
    window.omniaLesson = {take: function (message) { if (steps.live) run(message || {}); }};
  };
  steps.stop = function () {
    steps.left(null);
    steps.live = false;
  };
  return steps;
}
/* sample-steps:end */
/* The Dictation Notebook card: a tape of a few lines, written word by word beside the picture they
   are about. It works without Omnia: the tape, the writing and the checking all run here. With Omnia
   a line is a step (sample-steps), and the words that are the learner's own grade the card. The back
   is the front with #dn-back before it: every line is shown, with how the tape went. The note's text
   is always written as text, never as HTML. Never write a field reference inside a script: Anki
   fills it in, even inside a comment. The parts between the markers are docs/samples/shared, copied in. */
(function () {
"use strict";
var root = document.getElementById("dn"), set = document.getElementById("dn-set");
if (!root) return;
if (window.__dnStop) { try { window.__dnStop(); } catch (e) { /* the card before is gone */ } }

var live = true;   /* until another card is drawn */
var NO_LINES = "This note has no readable lines. Each one is: 0:01.8 - 0:03.7 | The man is [[washing a boat]]. | Vietnamese";
/* notebook-elements:begin */
/* ----- elements, and what the learner set ----- */
function $(id) { return document.getElementById(id); }
function el(parent, tag, cls, text) {
  var node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text) node.textContent = text;
  if (parent) parent.appendChild(node);
  return node;
}
/* A button of the card ("tappable": AnkiDroid leaves a tap on it to the card). A press leaves the
   keyboard where it is: in the box. */
function button(parent, cls, text, run, label) {
  var b = el(parent, "button", cls + " tappable", text);
  b.type = "button";
  if (label) {
    b.setAttribute("aria-label", label);
    b.title = label;
  }
  b.addEventListener("mousedown", function (ev) { if (ev && ev.preventDefault) ev.preventDefault(); });
  b.addEventListener("click", function (ev) {
    if (ev && ev.stopPropagation) ev.stopPropagation();
    run(ev);
  });
  return b;
}
var DRAWN = {check: "M4 13l5 5L20 6", hear: "M4 9.5v5h3.5L12 18V6L7.5 9.5zM15.5 9.5q2 2.5 0 5M18.5 7q3.5 5 0 10",
  play: "M6 4l14 8-14 8z", pause: "M6 4h4v16H6zM14 4h4v16h-4z", left: "M20 12H4M10 6l-6 6 6 6", right: "M9 5l7 7-7 7", down: "M6 9l6 6 6-6",
  picture: "M3 5h18v14H3zM4 17l5-6 4 4 3-3 5 5", mic: "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3",
  close: "M6 6l12 12M18 6L6 18"};
/* The picture ``name`` in ``parent``, before what it holds already when ``first``. */
function icon(parent, name, first) {
  var box = document.createElement("span");
  box.className = "dn-icon dn-icon-" + name;
  box.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + DRAWN[name] + '"></path></svg>';
  if (first && parent.firstChild) parent.insertBefore(box, parent.firstChild);
  else parent.appendChild(box);
  return box;
}
function empty(node) { while (node.firstChild) node.removeChild(node.firstChild); }
/* What the learner set in Omnia for this card, else what this template has. */
var given = window.omniaDictation || {};
function setting(name, fallback) { return given[name] === undefined || given[name] === null ? fallback : given[name]; }
var SET = {write: setting("write", CFG.WRITE), check: setting("check", CFG.CHECK), tries: Number(setting("tries", CFG.TRIES)),
  blanks: setting("blanks", CFG.BLANKS), hint: Number(setting("hint", CFG.HINT_AFTER)), opens: setting("opens", CFG.OPENS), next: setting("next", CFG.NEXT_LINE),
  back: Number(setting("back", CFG.BACK_SECONDS)), key: setting("key", CFG.KEY_PHRASE), vi: setting("vi", CFG.VIETNAMESE), fit: setting("fit", CFG.PICTURE_ANSWER),
  look: setting("look", CFG.DARK_LOOK)};
/* What this card listens to outside itself, let go of when the next one is drawn. */
var undo = [];
function listen(node, name, run, capture) {
  node.addEventListener(name, run, !!capture);
  undo.push(function () { if (node.removeEventListener) node.removeEventListener(name, run, !!capture); });
}
/* notebook-elements:end */
/* notebook-note:begin */
/* ----- the note ----- */
/* A field's lines: the editor writes a line as <br>, <div> or <p>. */
function rowsOf(name) {
  var node = $("dn-d-" + name), box = document.createElement("div");
  box.innerHTML = String(node && node.innerHTML || "").replace(/<\/(div|p|li)>|<br[^>]*>|<(div|p|li)[^>]*>/gi, "\n");
  return String(box.textContent).replace(/\u00a0/g, " ").split("\n").map(function (s) { return s.trim(); }).filter(Boolean);
}
function seconds(stamp) {
  return stamp.split(":").reduce(function (sum, part) { return sum * 60 + parseFloat(part); }, 0);
}
/* 0:01.8 - 0:03.7 | The man is [[washing a boat]]. | the Vietnamese | the line's own name, if not A, B, C */
var ROW = /^((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*[-\u2013\u2014]\s*((?:\d+:)?\d+:\d+(?:\.\d+)?)\s*\|\s*([^|]+?)\s*(?:\|\s*([^|]*?)\s*)?(?:\|\s*([^|]*?)\s*)?$/;
/* A line's words: {text, end: the marks after it, front: those before it, key: in a marked phrase}. */
function wordsOf(text) {
  var inside = false;
  return text.replace(/\[\[/g, " [[").replace(/\]\]/g, "]] ").split(/\s+/).reduce(function (words, piece) {
    if (piece.indexOf("[[") === 0) { inside = true; piece = piece.slice(2); }
    var key = inside, at = piece.indexOf("]]");
    if (at >= 0) { inside = false; piece = piece.slice(0, at); }
    var m = /^([^0-9A-Za-z\u00c0-\u024f]*)(.*?)([^0-9A-Za-z\u00c0-\u024f]*)$/.exec(piece);
    if (m[2]) words.push({text: m[2], front: m[1], end: m[3], key: key});
    else if (piece && words.length) words[words.length - 1].end += piece;   /* "]] ." */
    return words;
  }, []);
}
function readNote() {
  var lines = [], bad = [];
  rowsOf("lines").forEach(function (row) {
    var m = ROW.exec(row), words = m ? wordsOf(m[3]) : [];
    if (!words.length) { bad.push(row); return; }
    var line = {start: seconds(m[1]), end: seconds(m[2]), words: words, vi: m[4] || "", name: m[5] || "ABCDEFGHIJKLMNOPQRSTUVWXYZ".charAt(lines.length) || String(lines.length + 1)};
    if (!(line.end > line.start)) line.end = line.start + 1;
    line.text = words.map(function (w) { return w.front + w.text + w.end; }).join(" ");
    lines.push(line);
  });
  /* A part of the tape is a line with what stands before it: its letter, and a pause. */
  lines.forEach(function (line, i) { line.from = i ? (lines[i - 1].end + line.start) / 2 : 0; });
  var answer = (rowsOf("answer")[0] || "").toUpperCase();
  return {id: rowsOf("id")[0] || "", tape: rowsOf("tape")[0] || "", lines: lines, bad: bad,
    fits: lines.map(function (l) { return l.name.toUpperCase(); }).indexOf(answer)};
}
/* notebook-note:end */
/* notebook-state:begin */
/* ----- state: goes from the front to the back ----- */
var STORE = "dictation.last";
var note = readNote(), lines = note.lines, BACK = !!$("dn-back"), LIVE = typeof pycmd === "function";
function saved() {
  var s = window.__dnLast;
  if (!s || s.id !== note.id) {
    try { s = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { s = null; }
  }
  return s && s.id === note.id && s.marks && s.marks.length === lines.length && s.marks.every(fitting) ? s : null;
}
/* The note may have been edited since: a row of marks is of use only while its line has as many words. */
function fitting(row, i) { return row.length === lines[i].words.length; }
/* A new showing. ``every``: every word is written, as the learner set it, or because the card's last
   answer was Good; else the marked phrases, and a line with none asks all of its words.
   marks: what each word came to: {given: it stands there already, ok: true | false (shown) | null,
   tries: how often it was wrong, hint: how much of it was given away, text: what stands in its box}. */
function fresh() {
  var every = SET.write === "every" || !!setting("known", false);
  return {id: note.id, every: every, at: 0, done: [], plays: [], skipped: [], picked: null, grade: "", marks: lines.map(function (line) {
    var phrases = !every && line.words.some(function (w) { return w.key; });
    return line.words.map(function (w) {
      var shown = phrases && !w.key || !SampleWords.forms(w.text).length;
      return {given: shown, ok: shown ? true : null, tries: 0, hint: 0, text: "", bad: false};
    });
  })};
}
var state = BACK && saved() || fresh();
function save() {
  if (BACK) return;
  window.__dnLast = state;
  try { window.sessionStorage.setItem(STORE, JSON.stringify(state)); } catch (e) { /* none */ }
}
var at = state.at, spot = -1;   /* the line at work, and the word being written in it */
function mark(i, n) { return state.marks[i][n]; }
function waits(m) { return m.ok === null; }
function firstWaiting(i) { return state.marks[i].map(waits).indexOf(true); }
/* The boxes of a line: its words that are written, by their places. */
function boxes(i) {
  return state.marks[i].map(function (m, n) { return m.given ? -1 : n; }).filter(function (n) { return n >= 0; });
}
/* A word is the learner's own: no hint, and right within the tries that count. */
function own(m) { return m.ok === true && !m.hint && m.tries < SET.tries; }
/* How many of the words of line i, or of all, are the learner's own. */
function tally(i) {
  var marks = i === undefined ? [].concat.apply([], state.marks) : state.marks[i];
  var asked = marks.filter(function (m) { return !m.given; }), good = asked.filter(own).length;
  return {own: good, all: asked.length, share: asked.length ? good / asked.length : 1};
}
function open() { return lines.map(function (_, i) { return i; }).filter(function (i) { return !state.done[i]; }); }
function over() { return lines.length > 0 && !open().length; }
/* The lines are done, and the learner is to say which one fits the picture. */
function asking() { return !BACK && over() && SET.fit === "ask" && note.fits >= 0 && state.picked === null; }
/* notebook-state:end */
/* notebook-link:begin */
/* ----- Omnia: a line is a step (steps.js), and this is what a line is asked as ----- */
var steps = SampleSteps({auto: "dictation.auto", switched: drawSwitched, left: drawLeft, begun: begunOmnia,
  idle: function () { return !!reading || !!wroteAt && Date.now() - wroteAt < CFG.WRITING_MS; }});
function tell(op, data, reply) { if (!BACK) steps.tell(op, data, reply); }
/* The whole line is said; the words that stand there already do not count. */
function idea(i) {
  var line = lines[i];
  return {label: line.name, answer: line.words.map(function (w) { return w.text; }).join(" "), words: true, loose: true, of: boxes(i).length,
    context: line.words.map(function (w, n) { return mark(i, n).given ? w.text : "___"; }).join(" ")};
}
function begin() {
  if (!lines.length) return;
  steps.begin({ideas: lines.map(function (_, i) { return idea(i); })}, function (r) {
    if (BACK) return false;
    var again = (r.marks || []).filter(function (m) { return lines[m.index] && !state.done[m.index]; });
    again.forEach(function (m) { said(m.index, m.heard); });   /* drawn again in the same showing */
    if (again.length && state.done[at] && open().length) go(after(at), true);
    else if (again.length) drawAll();
    return true;
  });
}
function begunOmnia() {
  if (waiting) asked();
  else if (lines[at] && !state.done[at]) tell("away", {index: at});
  /* A line written before Omnia answered; one it knows already is refused. */
  lines.forEach(function (_, i) {
    if (state.done[i]) tell("answer", {index: i, text: written(i), option: null, right: tally(i).share === 1, got: tally(i).own, elapsed_ms: 0, expired: false});
  });
}
/* Line i was said: the words heard are written in, the others are missed. */
function said(i, text) {
  var ok = SampleWords.compare(lines[i].words.map(function (w) { return w.text; }), text || "").ok;
  state.marks[i].forEach(function (m, n) { if (waits(m)) m.ok = !!ok[n]; });
  state.done[i] = true;
  save();
}
/* Something is read over the card, or no more: the tape waits meanwhile. */
var held = false, wasPlaying = false;
function wait(on) {
  if (on === held) return;
  held = on;
  if (on) {
    wasPlaying = clip.on();
    clip.halt();
  } else if (wasPlaying) clip.start();
  beat();
}
steps.hear(function (d) {
  if (BACK || finished) return;
  var here = d.index === at && !state.done[at];
  if (/^(listening|again|deaf|speaking|checking)$/.test(d.type)) {
    if (!here) return;
    if (d.type === "listening" || d.type === "again") stopPlaying();
    hearing = d.type === "deaf" ? "" : d.type === "again" ? "again" : d.type === "checking" ? "check" : "hear";
    drawTools();
  } else if (d.type === "mark") {
    if (!lines[d.index] || state.done[d.index]) return;
    said(d.index, d.heard);
    tell("count", {index: d.index, got: tally(d.index).own});
    if (d.index !== at) { drawAll(); return; }
    waiting = false;
    spot = -1;
    since = wroteAt = 0;
    message = hearing = field.value = "";
    shown(d.index);
  } else if (d.type === "tick") drawLeft(d.seconds > 0 ? d.seconds : null);
  else if (d.type === "expire") { if (here) reveal(at, true); }
  else if (d.type === "next") { if (d.index === at && state.done[at]) next(); }
  else if (d.type === "pause") wait(!!d.on);
  else if (d.type === "enter") pressEnter();
});
/* notebook-link:end */
/* notebook-drawings:begin */
/* ----- the cassette and the plant ----- */
var REEL = '<circle r="13.5" fill="#fffaf0"></circle><g fill="none" stroke="#3b2a20" stroke-width="3.6" stroke-linecap="round"><path d="M0-1V-8M1 1l6 4M-1 1l-6 4"></path></g><circle r="3" fill="#3b2a20"></circle>';
var CASSETTE = '<svg class="dn-cassette" viewBox="0 0 192 136" aria-hidden="true"><rect x="3" y="3" width="186" height="130" rx="13" class="dn-shell"></rect><rect x="17" y="16" width="158" height="104" rx="7" class="dn-inlay"></rect>'
  + '<rect x="24" y="23" width="144" height="29" rx="4" class="dn-label"></rect><text x="96" y="43.5" text-anchor="middle" class="dn-label-text"></text><rect x="33" y="62" width="126" height="50" rx="23" class="dn-window"></rect>'
  + '<circle class="dn-wound" cx="64" cy="87" r="24"></circle><circle class="dn-wound" cx="128" cy="87" r="17"></circle><g transform="translate(64 87)"><g class="dn-reel">' + REEL + '</g></g><g transform="translate(128 87)"><g class="dn-reel">' + REEL + '</g></g>'
  + '<path d="M80 121l3-8h26l3 8z" class="dn-window"></path></svg>';
var LEAVES = ["M35 46q-20 2-26-12 20-5 26 12z", "M35 42q20 0 26-14-20-3-26 14z", "M35 34q-18-3-20-18 18 0 20 18z", "M35 32q16-4 18-19-17 2-18 19z"];
/* A leaf for each line that is all the learner's own, a flower for a whole tape. */
var PLANT = '<svg class="dn-plant" viewBox="0 0 70 78" aria-hidden="true"><path class="dn-stem" d="M35 52V30"></path>'
  + LEAVES.map(function (d) { return '<g class="dn-leaf"><path d="' + d + '"></path></g>'; }).join("")
  + '<g class="dn-flower"><path class="dn-stem" d="M35 32V14"></path><g transform="translate(35 12)">' + [0, 72, 144, 216, 288].map(function (a) { return '<ellipse cy="-6" rx="4.4" ry="6" transform="rotate(' + a + ')"></ellipse>'; }).join("") + '<circle r="3.6"></circle></g></g>'
  + '<path class="dn-pot" d="M19 51h32l-4 24H23z"></path><path class="dn-rim" d="M16 48h38v8H16z"></path></svg>';
/* A tape of more than four lines shares the leaves out among them. */
function drawPlant() {
  var right = lines.filter(function (_, i) { return state.done[i] && tally(i).share === 1; }).length;
  var leaves = lines.length ? Math.floor(right / lines.length * 4) : 0;
  [].forEach.call(root.querySelectorAll(".dn-leaf"), function (leaf, i) { leaf.classList.toggle("dn-out", i < leaves); });
  [].forEach.call(root.querySelectorAll(".dn-flower"), function (flower) { flower.classList.toggle("dn-out", over() && tally().share === 1); });
}
/* notebook-drawings:end */
/* notebook-deck:begin */
/* ----- the player: one stretch of the note's sound, or all of it ----- */
var RATES = [1, 0.9, 0.75, 0.5];
var media = $("dn-audio") && $("dn-audio").querySelector("audio, video"), whole = false, frame = 0, wasOn = null;
var NO_SOUND = "This app cannot play the sound of this note.";
var clip = SampleStretch(media, {tail: CFG.LINE_TAIL_MS / 1000, blocked: function () { root.classList.add("dn-tap"); drawKeys(); }});
clip.rate(Number(setting("speed", CFG.SPEED)) || 1);
function lengthOf() { return Math.max(media && media.duration > 0 ? media.duration : 0, lines.length ? lines[lines.length - 1].end : 0); }
/* Which part of the tape time t lies in. */
function partAt(t) {
  var found = 0;
  lines.forEach(function (line, i) { if (line.from <= t) found = i; });
  return found;
}
function playLine(from) {
  whole = false;
  root.classList.remove("dn-tap");
  if (!state.done[at]) {
    state.plays[at] = (state.plays[at] || 0) + 1;
    save();
  }
  quiet();
  clip.stretch(from === undefined ? lines[at].start : from, lines[at].end, heard);
  drawTools();
  beat();
}
/* The whole tape, from t on; then the line at work waits as before. */
function playWhole(t, done) {
  quiet();
  whole = true;
  clip.halt();
  clip.play(t || 0);
  stopWhole = done || null;
  beat();
}
var stopWhole = null;
function stopPlaying() {
  clip.drop();
  clip.halt();
  beat();
}
/* The big button: plays the line, stops it, and goes on where it stopped. */
function pressPlay() {
  var t = clip.now(), line = lines[at];
  if (clip.on()) clip.halt();
  else if (whole && t > 0 && t < lengthOf() - 0.1) { clip.start(); }
  else if (clip.ending()) clip.start();
  else playLine();
  beat();
}
function pressBack() {
  if (whole && clip.on()) { clip.back(SET.back); return; }
  playLine(Math.max(lines[at].start, Math.min(clip.now(), lines[at].end) - SET.back));
}
function pressSpeed() {
  clip.rate(RATES[(RATES.indexOf(clip.rate()) + 1) % RATES.length]);
  drawKeys();
}
/* ----- how the player looks ----- */
function drawPlayer() {
  var player = $("dn-player");
  player.innerHTML = PLANT;
  var panel = el(player, "div", "dn-panel"), box = el(panel, "div", "dn-tape");
  box.innerHTML = CASSETTE;
  var label = box.querySelector(".dn-label-text");
  if (label) label.textContent = note.tape;
  el(panel, "div", "dn-strip");
  el(panel, "div", "dn-clock dn-big");
  el(panel, "div", "dn-keys");
}
function drawStrip() {
  var strip = root.querySelector(".dn-strip"), now = clip.on() && whole ? partAt(clip.now()) : at;
  empty(strip);
  lines.forEach(function (line, i) {
    var begun = state.marks[i].some(function (m) { return !m.given && !waits(m); });
    var b = button(strip, "dn-part dn-big" + (state.done[i] ? " dn-done" : begun ? " dn-begun" : "") + (i === now ? " dn-now" : ""), "", function () { pressLine(i); }, "Part " + line.name);
    el(b, "span", "dn-mark", line.name);
    b.style.flexGrow = String(Math.max(0.5, line.end - line.from));
    if (state.done[i] && tally(i).share === 1) icon(b, "check");
  });
  el(strip, "i", "dn-needle");
  drawNeedle();
}
function drawKeys() {
  var keys = root.querySelector(".dn-keys"), on = clip.on();
  empty(keys);
  icon(button(keys, "dn-key dn-go dn-big" + (on ? " dn-in" : ""), on ? "Pause" : "Play part " + lines[at].name, pressPlay), on ? "pause" : "play", true);
  button(keys, "dn-key dn-big", "\u2212" + SET.back + "s", pressBack, "Back " + SET.back + " seconds");
  button(keys, "dn-key dn-big", clip.rate() + "\u00d7", pressSpeed, "Speed of the tape");
  var all = button(keys, "dn-key dn-big", "", function () { playWhole(0); }, "Whole track");
  el(all, "span", "dn-wide", "Whole track");
  el(all, "span", "dn-short", "All");
}
function clock(t) { return Math.floor(t / 60) + ":" + ("0" + Math.floor(t % 60)).slice(-2); }
function drawNeedle() {
  if (!lines.length) return;
  var t = clip.on() || clip.now() > 0 ? clip.now() : lines[at].start, i = whole || !clip.ending() && clip.on() ? partAt(t) : at, line = lines[i];
  var part = root.querySelectorAll(".dn-part")[i], needle = root.querySelector(".dn-needle"), time = root.querySelector(".dn-clock"), all = lengthOf();
  if (!part || !needle) return;
  if (t < line.start || t > line.end + 1) t = Math.max(line.start, Math.min(t, line.end));
  needle.style.left = (part.offsetLeft || 0) + (part.offsetWidth || 0) * Math.min(1, Math.max(0, (t - line.start) / (line.end - line.start))) + "px";
  time.textContent = clock(t);
  el(time, "small", "", "/ " + clock(all));
  [].forEach.call(root.querySelectorAll(".dn-wound"), function (reel, n) { reel.setAttribute("r", String(n ? 14 + 11 * t / all : 25 - 11 * t / all)); });
}
/* Whenever the sound moves. */
function beat() {
  if (!live || !lines.length) return;
  clip.beat();
  var on = clip.on();
  if (whole && media && media.ended) {
    var run = stopWhole;
    whole = false;
    stopWhole = null;
    if (run) run();
  }
  if (on !== wasOn) {
    wasOn = on;
    root.classList.toggle("dn-playing", on);
    if (on) root.classList.remove("dn-tap");
    drawKeys();
    drawTools();
    drawStrip();
  } else if (whole && on && !root.querySelectorAll(".dn-part")[partAt(clip.now())].classList.contains("dn-now")) drawStrip();
  else drawNeedle();
  if (on && window.requestAnimationFrame) {
    window.cancelAnimationFrame(frame);
    frame = window.requestAnimationFrame(beat);
  }
}
/* notebook-deck:end */
/* notebook-rows:begin */
/* ----- the notebook: a row for each line ----- */
/* The four widths of a blank: about how long its word is, never how many letters it has. */
function wide(word) {
  var n = SET.blanks === "same" ? 5 : word.length;
  return n <= 3 ? 48 : n <= 6 ? 78 : n <= 9 ? 108 : 146;
}
function drawRows() {
  var box = root.querySelector(".dn-rows");
  empty(box);
  note.bad.forEach(function (row) { el(box, "div", "dn-badline", "This line cannot be read: " + row); });
  if (!lines.length) el(box, "div", "dn-badline", NO_LINES);
  lines.forEach(function (line, i) {
    var row = el(box, "div", "dn-line"), side = el(row, "div", "dn-side-mark");
    button(side, "dn-letter dn-big", line.name, function () { pressLine(i); }, "Line " + line.name);
    icon(button(side, "dn-hear", "", function () { pressLine(i); }, "Play line " + line.name), "hear");
    el(row, "div", "dn-write");
    row.addEventListener("click", function () { if (!BACK && !state.done[i]) { if (i !== at) go(i); else focusBox(true); } });
  });
  lines.forEach(function (_, i) { drawRow(i); });
}
function drawRow(i, just) {
  var row = root.querySelectorAll(".dn-line")[i], done = !!state.done[i], here = i === at && !BACK && !finished;
  if (!row) return;
  row.className = "dn-line" + (done ? " dn-done" : "") + (done && tally(i).share < 1 ? " dn-some" : "") + (here ? " dn-now" : "") + (just ? " dn-new" : "");
  var write = row.querySelector(".dn-write");
  empty(write);
  if (done) { drawSentence(write, i); return; }
  var words = el(write, "div", "dn-boxes");
  lines[i].words.forEach(function (_, n) { drawWord(words, i, n); });
  if (here) {
    var tools = el(write, "div", "dn-tools");
    tools.setAttribute("aria-live", "polite");
    if (viet && root.classList.contains("dn-phone")) drawKeyboardNote(write);
    drawTools();
  }
}
function drawWord(parent, i, n) {
  var word = lines[i].words[n], m = mark(i, n), here = i === at && n === spot && waits(m), box;
  if (m.given) { el(parent, "span", "dn-given dn-hand", word.front + word.text + word.end); return; }
  box = el(parent, "span", "dn-blank dn-hand" + (here ? " dn-here" : "") + (m.bad && waits(m) ? " dn-bad" : "") + (m.ok === false ? " dn-missed" : "") + (i === at && n === fresher ? " dn-new" : ""));
  box.style.setProperty("--dn-b", wide(word.text) + "px");
  box.style.setProperty("--dn-tilt", ((n * 7 + i * 3) % 5 - 2) * 0.4 + "deg");
  if (!waits(m)) el(box, "span", "dn-ink", word.text);
  else if (here) el(box, "span", "dn-fit", field.value);
  else if (SET.check === "line" && m.text) el(box, "span", "dn-ink", m.text);
  else if (SET.blanks === "first") el(box, "span", "dn-ghost", word.text.charAt(0));
  if (SET.check === "line" && waits(m)) box.addEventListener("click", function (ev) {
    if (i !== at || state.done[i]) return;
    if (ev.stopPropagation) ev.stopPropagation();
    toBox(n);
    focusBox(true);
  });
}
/* A finished line: its stamp, the sentence with its phrase marked, the Vietnamese. */
function drawSentence(parent, i) {
  var line = lines[i], count = tally(i), right = count.share === 1, into = null, words;
  var stamp = el(parent, "span", "dn-stamp dn-big" + (right ? "" : " dn-some"), right ? "Correct" : count.own + " of " + count.all + (count.all === 1 ? " word" : " words"));
  if (right) icon(stamp, "check", true);
  if ((BACK || finished) && SET.fit !== "none" && i === note.fits) icon(el(parent, "span", "dn-fits", "fits the picture"), "picture", true);
  words = el(parent, "p", "dn-said dn-hand");
  line.words.forEach(function (word, n) {
    var m = mark(i, n), marked = SET.key && word.key, on = marked && n && line.words[n - 1].key && !/[,;:.!?]/.test(line.words[n - 1].end);
    if (n) (on ? into : words).appendChild(document.createTextNode(" "));
    into = marked ? on ? into : el(words, "mark") : words;
    if (word.front) into.appendChild(document.createTextNode(word.front));
    if (m.given || own(m)) into.appendChild(document.createTextNode(word.text));
    else el(into, "u", "", word.text);
    if (word.end) words.appendChild(document.createTextNode(word.end));
  });
  if (line.vi && (SET.vi === "line" || SET.vi === "back" && (BACK || finished))) el(parent, "p", "dn-vi", line.vi).setAttribute("lang", "vi");
}
/* Under the boxes: what was said of the last word, and the hint. */
function drawTools() {
  var box = root.querySelector(".dn-tools"), started = lines.length && state.marks[at].some(function (m) { return !m.given && !waits(m); });
  [].forEach.call(root.querySelectorAll(".dn-hear"), function (b, i) { b.classList.toggle("dn-on", clip.on() && !whole && i === at); });
  if (!box) return;
  empty(box);
  if (hearing) {
    icon(box, "mic");
    el(box, "span", "dn-told", hearing === "check" ? "Checking what you said." : hearing === "again" ? "Not all of it. Say the line again." : "Listening. Say the line.");
    return;
  }
  el(box, "span", "dn-told" + (wrong ? " dn-wrong" : ""), message || (started || state.plays[at] || field.value ? "" : "Press play, or write what you hear."));
  if (spot < 0 || SET.hint < 0) return;
  var more = SET.hint - (state.plays[at] || 0), m = mark(at, spot);
  if (more <= 0) button(box, "dn-link", m.hint ? "Show the word" : "Hint", pressHint);
  else if (state.plays[at]) el(box, "span", "dn-soon", "Hint after " + more + " more play" + (more > 1 ? "s" : ""));
}
/* The line at work stays in view: under the player on a phone, inside the page elsewhere. */
function follow() {
  var row = root.querySelectorAll(".dn-line")[at], view = root.classList.contains("dn-phone") ? set : root.querySelector(".dn-scroll");
  if (BACK || !row || !row.getBoundingClientRect || !view.getBoundingClientRect) return;
  var a = row.getBoundingClientRect(), b = view.getBoundingClientRect(), phone = view === set;
  var from = b.top + (phone ? root.querySelector(".dn-deck").offsetHeight || 0 : 4), to = b.bottom - (phone ? root.querySelector(".dn-foot").offsetHeight || 0 : 6);
  if (a.bottom > to) view.scrollTop += a.bottom - to + 4;
  if (a.top < from && (at || !phone)) view.scrollTop -= from - a.top;
}
/* notebook-rows:end */
/* notebook-box:begin */
/* ----- the box: one input for the whole tape, laid over the blank at work, so that a phone keeps its
   keyboard from word to word ----- */
var field = null, fresher = -1, touched = false;
function makeBox() {
  field = el(root.querySelector(".dn-page"), "input", "dn-field dn-hand");
  field.type = "text";
  ["autocomplete", "autocapitalize", "autocorrect"].forEach(function (name) { field.setAttribute(name, "off"); });
  field.setAttribute("spellcheck", "false");
  field.setAttribute("enterkeyhint", "next");
  field.setAttribute("aria-label", "Write the word");
  field.addEventListener("input", typed);
  field.addEventListener("focus", function () { steps.keyboard(true); });
  field.addEventListener("blur", function () { steps.keyboard(false); });
  field.addEventListener("click", function (ev) { if (ev && ev.stopPropagation) ev.stopPropagation(); });
}
/* Over the blank at work, or out of sight, the keyboard kept. */
function place() {
  var here = root.querySelector(".dn-blank.dn-here"), page = root.querySelector(".dn-page");
  field.classList.toggle("dn-away", !here);
  if (!here || !here.getBoundingClientRect || !page.getBoundingClientRect) return;
  var a = here.getBoundingClientRect(), b = page.getBoundingClientRect();
  field.style.left = a.left - b.left - 1 + "px";
  field.style.top = a.top - b.top - 1 + "px";
  field.style.width = a.width + "px";
  field.style.height = a.height + "px";
}
/* The keyboard is the box's at once on a computer; a phone's opens when the learner touches it. */
function focusBox(asked) {
  if (asked) touched = true;
  if (BACK || finished || reading || !LIVE && !touched) return;
  field.focus({preventScroll: true});
}
function select() { if (field.select) field.select(); }
/* The blank grows with what is written in it. */
function grow() {
  var here = root.querySelector(".dn-blank.dn-here");
  if (here) {
    empty(here);
    el(here, "span", "dn-fit", field.value);
    here.classList.remove("dn-bad");
  }
  place();
}
/* notebook-box:end */
/* notebook-head:begin */
/* ----- above and under the notebook: the title, the switches, the notes, the buttons ----- */
var switches = {};
function drawHead() {
  var head = $("dn-head"), top = el(null, "div", "dn-row"), names = head.querySelector(".dn-row");
  head.insertBefore(top, names);
  var which = note.tape.split("\u00b7").pop().trim();
  el(top, "span", "dn-kind dn-big", "Copy " + (lines.length === 1 ? "1 line" : lines.length + " lines") + (which ? " \u00b7 " + which : ""));
  el(top, "span", "dn-space");
  icon(button(top, "dn-pill", "Guide / Settings", study), "down");
  switches.score = el(top, "span", "dn-score");
  el(names, "span", "dn-space");
  if (!BACK) [["voice", "Voice", "Voice Answer on this card"], ["auto", "Auto", "Auto Flip on this card"]].forEach(function (s) {
    switches[s[0]] = button(names, "dn-switch", s[1], function () { steps.turn(s[0], switched); });
    switches[s[0]].title = s[2];
  });
  if (switches.auto) switches.left = el(switches.auto, "span", "dn-left");
  drawScore();
}
function drawSwitched() {
  if (!switches.voice) return;
  switches.voice.setAttribute("aria-pressed", String(steps.voice));
  switches.auto.setAttribute("aria-pressed", String(steps.auto));
  switches.voice.classList.toggle("dn-hide", !steps.omnia);
}
function drawLeft(n) { if (switches.left) switches.left.textContent = n === null ? "" : n + " s"; }
function drawScore() {
  var right = lines.filter(function (_, i) { return state.done[i] && tally(i).share === 1; }).length;
  switches.score.textContent = right + "/" + lines.length + " correct";
  var task = $("dn-task"), many = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"][lines.length] || lines.length;
  if (BACK || finished) task.textContent = "Read your lines once more" + (LIVE ? ", then change the tape." : ".");
  else if (state.every && SET.write !== "every") task.textContent = "You knew the phrases last time: now write every word.";
  else if (!task.getAttribute("data-own")) {
    task.textContent = (lines.length === 1 ? "One sentence is read" : many + " sentences are read") + (root.classList.contains("dn-bare") ? ". " : " about the picture. ")
      + (state.every ? "Write " + (lines.length === 1 ? "it" : "each one") + " word for word." : "Write the missing words.");
  }
}
/* A word with Vietnamese signs in it: the keyboard is still on Vietnamese. */
function drawKeyboardNote(parent) {
  var mac = /Mac|iP/.test(window.navigator && window.navigator.platform || ""), box = el(parent, "div", "dn-sticky");
  box.setAttribute("role", "status");
  box.appendChild(document.createTextNode("Vietnamese keyboard on? Switch to "));
  el(box, "kbd", "", mac ? "ABC" : "E");
  box.appendChild(document.createTextNode(" before you write "));
  var keys = el(box, "span", "dn-nowrap");
  keys.appendChild(document.createTextNode("("));
  el(keys, "kbd", "", mac ? "control" : "Ctrl");
  keys.appendChild(document.createTextNode(" + "));
  el(keys, "kbd", "", mac ? "space" : "Shift");
  keys.appendChild(document.createTextNode(")."));
}
/* What stands over the page: the result, or the note on the keyboard; under it, the question. */
function drawNotes() {
  var top = root.querySelector(".dn-notes"), under = root.querySelector(".dn-under");
  empty(top);
  empty(under);
  if (BACK || finished) drawResult(top);
  else if (viet && !root.classList.contains("dn-phone")) drawKeyboardNote(top);
  if (asking() && !finished) {
    var slip = el(under, "div", "dn-slip"), row;
    el(slip, "h2", "", "Which line fits the picture?");
    row = el(slip, "div", "dn-letters");
    lines.forEach(function (line, i) { button(row, "dn-pick dn-big", line.name, function () { pick(i); }, "Line " + line.name); });
    var view = root.classList.contains("dn-phone") ? set : root.querySelector(".dn-scroll");
    view.scrollTop = view.scrollHeight || 0;
  }
  place();
}
function drawFoot() {
  var foot = root.querySelector(".dn-foot"), rest = open(), ended = BACK || finished, b;
  empty(foot);
  if (sure) {
    var ask = el(foot, "div", "dn-pop dn-sure"), two;
    ask.setAttribute("role", "dialog");
    el(ask, "p", "", (rest.length === 1 ? "1 line is" : rest.length + " lines are") + " still open. What is not written counts as missed.");
    two = el(ask, "div", "dn-two");
    button(two, "dn-button", "Keep writing", function () { sure = false; drawFoot(); focusBox(); });
    button(two, "dn-button dn-main dn-big", "Next tape", pressMain);
  }
  b = button(foot, "dn-button", "", function () { step(-1); }, "Line above");
  icon(b, "left");
  b.disabled = !at;
  if (ended || over()) button(foot, "dn-button", "Hear it all", function () { playWhole(0); });
  else {
    b = button(foot, "dn-button", state.skipped[at] || rest.length === 1 && !state.done[at] ? "Show line" : "Skip line", pressSkip);
    b.disabled = !!state.done[at];
  }
  if (!ended || LIVE) icon(button(foot, "dn-button dn-main dn-big" + (over() ? " dn-ready" : ""), over() && !ended ? "See your tape" : "Next tape", pressMain), "right");
  else el(foot, "span", "dn-turn", BACK ? "Grade it with Anki's buttons." : "Turn the card over to grade it.");
  b = button(foot, "dn-button", "", function () { step(1); }, "Line below");
  icon(b, "right");
  b.disabled = at >= lines.length - 1;
}
/* notebook-head:end */
/* notebook-study:begin */
/* ----- the guide: how to study with this card, its keys, and the way to its settings ----- */
var reading = null;
var STUDY = [["What it trains", ["Catching the words that carry the meaning, and the little ones beside them: a, on, has been, -s, -ed."]],
  ["How to do it", ["Look at the picture first, and name what you see in English.", "Hear the line once to its end, then write.", "After it, read the marked phrase aloud."]],
  ["If you miss a word", ["Play the line again, slower. Ask for a hint only then."]],
  ["Away from the card", ["Describe a photo on your phone in four sentences of this kind."]],
  ["Ready to go on", ["You write every line at 1\u00d7 after two plays."]]];
function study() {
  if (reading) return;
  var word = SET.check === "line";
  reading = el(root, "div", "dn-sheet");
  reading.addEventListener("click", function (ev) { if (ev.target === reading) closeStudy(); });
  var page = el(reading, "div", "dn-pop dn-guide"), close;
  page.setAttribute("role", "dialog");
  page.setAttribute("aria-label", "How to study this card");
  close = button(page, "dn-close", "", closeStudy, "Close");
  icon(close, "close");
  el(page, "h2", "", "How to study this card");
  STUDY.forEach(function (part) {
    el(page, "h3", "", part[0]);
    var list = el(page, "ul");
    part[1].forEach(function (text) { el(list, "li", "", text); });
  });
  el(page, "h3", "", "Keys");
  var keys = el(page, "dl");
  [["Space", word ? "next box; in an empty box, plays the line again" : "check the word; in an empty box, plays the line again"], ["\u2191", "play the line again"], ["\u2190", "back " + SET.back + " s, in an empty box"], ["\u2193", "skip the line"], ["?", "hint"],
    ["Enter", word ? "check the line; at the end, go on" : "check the word; at the end, go on"]].forEach(function (key) {
    el(el(keys, "dt"), "kbd", "", key[0]);
    el(keys, "dd", "", key[1]);
  });
  if (LIVE && window.omniaDictation) button(el(page, "div", "dn-two"), "dn-button", "Open the settings", function () {
    closeStudy();
    steps.to("tape_notebook", "settings", {});
  });
  tell("reading", {on: true});
  wait(true);
  if (LIVE && close.focus) close.focus();
}
function closeStudy() {
  if (!reading) return;
  root.removeChild(reading);
  reading = null;
  tell("reading", {on: false});
  wait(false);
  focusBox();
}
/* notebook-study:end */
/* notebook-advice:begin */
/* ----- what is said of a wrong word: one useful sentence, never the word itself ----- */
var ALIKE = ["there their they're", "to too two", "hear here", "see sea", "for four", "by buy bye", "one won", "right write", "wear where", "stair stare",
  "stairs stares", "pair pear", "sale sail", "sales sails", "road rode", "peace piece", "weight wait", "whole hole", "son sun", "eight ate", "past passed",
  "aloud allowed", "brake break", "flour flower", "plane plain", "meet meat", "your you're", "who's whose", "male mail", "board bored", "knew new", "no know",
  "are our", "through threw", "week weak", "tied tide", "tail tale", "hall haul", "aisle isle"].map(function (s) { return s.split(" "); });
/* How many letters are to be changed, added or left out to make a of b. */
function away(a, b) {
  var row = [], i, j;
  for (j = 0; j <= b.length; j++) row.push(j);
  for (i = 1; i <= a.length; i++) {
    var next = [i];
    for (j = 1; j <= b.length; j++) next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1));
    row = next;
  }
  return row[b.length];
}
function plain(word) { return String(word).toLowerCase().replace(/[\u2018\u2019\u02bc`]/g, "'"); }
/* ``rest``: the words of the line still to be written after this one. */
function advice(word, given, rest) {
  var asked = SampleWords.forms(word)[0] || "", said = SampleWords.forms(given)[0] || "", names = [plain(word), plain(given)];
  if (ALIKE.some(function (group) { return group.indexOf(names[0]) >= 0 && group.indexOf(names[1]) >= 0; })) return "It sounds like that, but it is another word.";
  var both = asked.length < said.length ? [asked, said] : [said, asked], more = both[1].slice(both[0].length);
  if (both[0] && both[1].indexOf(both[0]) === 0 && /^(s|es|d|ed|ing|er|ly)$/.test(more)) return "The start is right. Listen to how it ends.";
  if (rest.some(function (w) { return SampleWords.same(w, given); })) return "That word comes later. One is missing before it.";
  var n = away(asked, said);
  return n === 1 ? "One letter is off." : n === 2 && asked.length > 5 ? "Close: two letters are off." : "Not this word. Listen again.";
}
/* Signs only a Vietnamese keyboard makes, in a word that is not the one asked. */
var VIETNAMESE = /[\u0103\u00e2\u0111\u00ea\u00f4\u01a1\u01b0\u00e0\u00e1\u00e3\u00e8\u00e9\u00ec\u00ed\u0129\u00f2\u00f3\u00f5\u00f9\u00fa\u0169\u00fd\u1ea1-\u1ef9]/i;
function isVietnamese(word, given) {
  var said = String(given).normalize ? String(given).normalize("NFC") : String(given);
  return VIETNAMESE.test(said) && !SampleWords.same(word, said);
}
/* "he" where the line says "he's": the first half of "he is", so the box waits for the rest. */
function begun(word, given) {
  var said = SampleWords.forms(given)[0];
  if (!said || SampleWords.same(word, given)) return false;
  return /['\u2019]/.test(word) && !/s'$/.test(plain(word)) ? SampleWords.forms(word).slice(1).some(function (form) { return form.indexOf(said) === 0; })
    : /-/.test(word) && (SampleWords.forms(word)[0] || "").indexOf(said) === 0;
}
/* notebook-advice:end */
/* notebook-checks:begin */
/* ----- writing: a word is checked when it is finished, or the whole line at Enter ----- */
var message = "", wrong = false, viet = false, sure = false, wroteAt = 0;
function toBox(n) {
  spot = n;
  field.value = n >= 0 ? mark(at, n).text : "";
  drawRow(at);
  place();
  drawFoot();
}
/* Something was typed: a space ends the word, except the one inside "he is" where "he's" is asked. */
function typed() {
  var value = field.value, words = value.trim().split(/\s+/), ends = /\s$/.test(value);
  if (spot < 0) { field.value = ""; return; }
  var word = lines[at].words[spot].text, m = mark(at, spot);
  writes();
  wrong = m.bad = false;
  if (/^\s+$/.test(value)) {
    field.value = "";
    playLine();
    return;
  }
  if (ends && !(words.length === 1 && begun(word, words[0]))) {
    field.value = value.trim();
    check(true);
    return;
  }
  if (ends) message = "Go on: this box holds two words in one.";
  else if (value.length === 1) message = "";
  drawTools();
  if (SET.check === "line") m.text = value.trim();
  grow();
}
/* The learner writes: Omnia's timer and microphone wait until ten seconds after the last letter. */
function writes() {
  var first = !wroteAt;
  wroteAt = Date.now();
  if (hearing) { hearing = ""; drawTools(); }
  if (first && waiting) tell("away", {index: at});
  if (first) rested();
}
function rested() {
  var left = CFG.WRITING_MS - (Date.now() - wroteAt);
  later(Math.max(50, left), function () {
    if (!wroteAt || state.done[at]) return;
    if (Date.now() - wroteAt < CFG.WRITING_MS) { rested(); return; }
    wroteAt = 0;
    if (waiting) asked();
  });
}
/* Space, or Enter, in the box. */
function check(space) {
  var text = field.value.trim(), words = lines[at].words, m = mark(at, spot), next = spot + 1 < words.length && !mark(at, spot + 1).given && waits(mark(at, spot + 1));
  if (SET.check === "line") {
    m.text = text;
    if (space) along(1);
    else checkLine();
    return;
  }
  if (!text) { playLine(); return; }
  if (isVietnamese(words[spot].text, text)) { foreign(); return; }
  viet = false;
  var two = next && !SampleWords.same(words[spot].text, text) && SampleWords.compare([words[spot].text, words[spot + 1].text], text);
  if (two && two.ok[0] && two.ok[1] && !two.extra) right([spot, spot + 1]);
  else if (fits(words[spot].text, text)) right([spot]);
  else {
    m.tries += 1;
    m.bad = wrong = true;
    message = advice(words[spot].text, text, words.slice(spot + 1).filter(function (_, k) { return waits(mark(at, spot + 1 + k)); }).map(function (w) { return w.text; }));
    save();
    m.text = text;
    drawAll();
    m.text = "";
    select();
  }
}
/* The word itself, in any of its forms, and nothing beside it. */
function fits(word, text) {
  var found = SampleWords.compare([word], text);
  return SampleWords.same(word, text) || found.ok[0] && !found.extra;
}
function number(n) { return boxes(at).indexOf(n) + 1; }
function right(places) {
  places.forEach(function (n) { mark(at, n).ok = true; });
  wrong = false;
  message = places.length > 1 ? "Boxes " + number(places[0]) + " and " + number(places[1]) + " are right." : "Box " + number(places[0]) + " is right.";
  fresher = places[0];
  onward();
  fresher = -1;
}
/* To the next blank of the line, with what already stands in it, or the line is done. */
function onward() {
  save();
  var n = firstWaiting(at);
  field.value = n < 0 ? "" : mark(at, n).text;
  if (n < 0) { finish(at); return; }
  spot = n;
  drawAll();
}
/* The keyboard is on Vietnamese: said once, and the word is no try. */
function foreign() {
  viet = true;
  message = "";
  mark(at, spot).text = field.value;
  drawAll();
  if (SET.check !== "line") mark(at, spot).text = "";
  select();
}
/* ----- the whole line at once ----- */
function along(step) {
  if (spot < 0) return;   /* the line is done: no box to leave */
  var n = spot, marks = state.marks[at];
  do n += step; while (marks[n] && !waits(marks[n]));
  if (marks[n]) toBox(n);
  else {
    field.value = mark(at, spot).text;
    if (step > 0) message = "Press Enter to check the line.";
    drawTools();
    grow();
  }
  focusBox();
}
function checkLine() {
  var marks = state.marks[at], words = lines[at].words, first = -1;
  if (marks.every(function (m) { return !waits(m) || !m.text; })) { playLine(); return; }
  marks.forEach(function (m, n) { if (first < 0 && waits(m) && isVietnamese(words[n].text, m.text)) first = n; });
  if (first >= 0) { spot = first; field.value = marks[first].text; foreign(); return; }
  viet = false;
  /* An empty box was not tried yet: Enter may come before the line is full. */
  marks.forEach(function (m, n) {
    if (!waits(m) || !m.text) return;
    if (fits(words[n].text, m.text)) m.ok = true;
    else { m.tries += 1; m.bad = true; }
  });
  save();
  first = firstWaiting(at);
  if (first < 0) { finish(at); return; }
  wrong = marks.some(function (m) { return m.bad; });
  message = boxes(at).filter(function (n) { return marks[n].ok; }).length + " of " + boxes(at).length + " are right. " + (wrong ? "Correct the rest." : "Write the rest.");
  toBox(first);
  select();
}
/* ----- a hint, and giving a line up ----- */
/* First its first letter and how long it is; then the word, which is then not the learner's own. */
function pressHint() {
  if (spot < 0 || SET.hint < 0 || (state.plays[at] || 0) < SET.hint) return;
  var m = mark(at, spot), word = lines[at].words[spot].text;
  wrong = m.bad = false;
  if (!m.hint) {
    var letters = word.replace(/[^0-9A-Za-z\u00c0-\u024f]/g, "").length;
    m.hint = 1;
    m.text = field.value = "";   /* written anew, from its first letter on */
    message = "It starts with \u201c" + word.charAt(0).toLowerCase() + "\u201d and has " + letters + (letters === 1 ? " letter." : " letters.");
    save();
    drawAll();
    return;
  }
  m.ok = false;
  message = "Box " + number(spot) + " was \u201c" + word + "\u201d.";
  onward();
}
/* The line is shown: what was not written in it is missed. ``expired``: its time ran out. */
function reveal(i, expired) {
  state.marks[i].forEach(function (m) { if (waits(m)) m.ok = false; });
  finish(i, expired);
}
/* A line skipped comes back after the others; the second time it is shown. */
function pressSkip() {
  if (BACK || state.done[at]) return;
  var rest = open();
  if (state.skipped[at] || rest.length === 1) { reveal(at); return; }
  state.skipped[at] = true;
  save();
  go(after(at));
}
/* notebook-checks:end */
/* notebook-walk:begin */
/* ----- one line after another ----- */
/* waiting: the line at work has been heard and waits for its words, as Omnia knows it; finished: the
   result stands on the front, where nothing can turn the card; turn: what a timer was set for. */
var turn = 0, timers = [], hearing = "", waiting = false, finished = false, since = 0, ended = false;
function later(ms, run) {
  var mine = turn;
  timers.push(setTimeout(function () { if (live && mine === turn) run(); }, ms));
}
/* Nothing is timed, heard or waited for any more. */
function quiet() {
  turn += 1;
  timers.forEach(clearTimeout);
  timers = [];
  steps.left(null);
  hearing = "";
  wroteAt = 0;
  if (waiting) tell("away", {index: at});
  waiting = false;
}
/* The next line that is open, after line i and then from the top. */
function after(i) {
  var rest = open(), below = rest.filter(function (n) { return n > i; });
  return below.length ? below[0] : rest[0];
}
function go(i, silent) {
  if (!lines[i]) return;
  stopPlaying();
  quiet();
  if (spot >= 0 && SET.check === "line") mark(at, spot).text = field.value.trim();
  at = state.at = i;
  message = "";
  wrong = viet = sure = whole = false;
  spot = state.done[i] ? -1 : firstWaiting(i);
  field.value = spot >= 0 ? mark(i, spot).text : "";
  save();
  tell("away", {index: i});
  drawAll();
  if (!silent) playLine();
  focusBox();
}
/* A part of the tape, a letter or a loudspeaker. */
function pressLine(i) {
  if (BACK || finished) {
    at = i;
    drawStrip();
    drawFoot();
    playLine();
  } else if (i === at) playLine();
  else go(i);
  focusBox();
}
function step(by) { if (lines[at + by]) pressLine(at + by); }
/* The line has played to its end. */
function heard() {
  beat();
  if (BACK || finished) return;
  if (state.done[at]) {   /* heard once more: on as before */
    if (SET.next && open().length && !(steps.omnia && (steps.voice || steps.auto))) later(CFG.NEXT_MS, next);
    return;
  }
  waiting = true;
  since = since || Date.now();
  if (!wroteAt) asked();
}
/* Whoever is on goes on: Voice hears the line, Auto counts, or the learner writes in their own time. */
function asked() {
  if (steps.omnia) tell("ask", {index: at, typed: !!(field.value || state.marks[at].some(function (m) { return !m.given && (m.ok || m.text); }))});
  else steps.count(CFG.ASK_SECONDS, function () { reveal(at, true); });
}
/* Line i is over, however it was. */
function finish(i, expired) {
  var count = tally(i), ms = since ? Date.now() - since : 0;
  timers.forEach(clearTimeout);
  timers = [];
  turn += 1;
  steps.left(null);
  state.done[i] = true;
  spot = -1;
  since = wroteAt = 0;
  waiting = false;
  message = hearing = "";
  wrong = viet = false;
  field.value = "";
  save();
  stopPlaying();
  tell("answer", {index: i, text: written(i), option: null, right: count.share === 1, got: count.own, elapsed_ms: ms, expired: !!expired});
  shown(i);
}
/* What the learner made of line i, for whoever helps them with it. */
function written(i) {
  return lines[i].words.map(function (w, n) { return mark(i, n).ok ? w.text : "\u2026"; }).join(" ");
}
/* A line is done and on screen: Omnia goes on in its own time, else the page does. */
function shown(i) {
  drawAll(i);
  tell("shown", {index: i});
  if (steps.omnia && (steps.voice || steps.auto)) return;
  if (!steps.omnia && steps.auto) { steps.count(CFG.ANSWER_SECONDS, next); return; }
  if (SET.next && open().length) later(CFG.NEXT_MS, next);
}
/* On to the next open line; after the last one the card turns over, unless something is asked. */
function next() {
  if (open().length) go(after(at));
  else if (!asking()) theEnd();
}
function pick(i) {
  state.picked = i;
  save();
  theEnd();
}
/* The big button at the bottom. */
function pressMain() {
  if (BACK || finished) { nextCard(); return; }
  if (over()) { theEnd(); return; }
  if (!sure) { sure = true; drawFoot(); return; }
  lines.forEach(function (_, i) {
    if (state.done[i]) return;
    state.marks[i].forEach(function (m) { if (waits(m)) m.ok = false; });
    state.done[i] = true;
    var count = tally(i);
    tell("answer", {index: i, text: written(i), option: null, right: count.share === 1, got: count.own, elapsed_ms: 0, expired: false});
  });
  sure = false;
  theEnd();
}
/* The tape is over: to the back; on a phone the result stands here, and the learner turns the card. */
function theEnd() {
  if (ended) return;
  stopPlaying();
  quiet();
  save();
  if (!LIVE) {
    finished = true;
    drawAll();
    set.scrollTop = root.querySelector(".dn-scroll").scrollTop = 0;
    return;
  }
  ended = true;
  if (!steps.omnia) { pycmd("ans"); return; }
  tell("finish", {}, function (r) {
    state.grade = r && r.card && r.card.grade || "";
    save();
    if (live) pycmd("ans");
  });
}
function drawAll(just) {
  lines.forEach(function (_, i) { drawRow(i, i === just); });
  drawStrip();
  drawKeys();
  drawScore();
  drawNotes();
  drawFoot();
  drawPlant();
  place();
  follow();
}
/* Voice or Auto was pressed: the line is timed or heard from now, or no more. */
function switched() {
  if (BACK || finished) return;
  if (state.done[at]) shown(at);
  else if (steps.voice || steps.auto) {
    if (waiting && !steps.omnia) asked();
    else if (!waiting && !clip.on()) playLine();
  }
}
/* notebook-walk:end */
/* notebook-result:begin */
/* ----- how the tape went ----- */
/* The grade is Omnia's where it gives one; else the card suggests a button by its own two shares. */
function gradeOf(share) { return share >= CFG.GOOD_FROM ? "Good" : share >= CFG.HARD_FROM ? "Hard" : "Again"; }
function drawResult(parent) {
  var count = tally(), graded = BACK && state.grade, name = graded || gradeOf(count.share), missed = [];
  var slip = el(parent, "div", "dn-slip" + (name === "Good" || name === "Easy" ? "" : " dn-warn")), says;
  el(slip, "h2", "", count.own + " of " + count.all + (count.all === 1 ? " word" : " words") + " on your own");
  says = el(slip, "p", "", graded ? "This card is graded " : "Suggested button: ");
  el(says, "b", "", name);
  says.appendChild(document.createTextNode(", " + Math.round(count.share * 100) + "% of the words."));
  if (state.picked !== null && lines[note.fits]) {
    var fits = lines[note.fits].name;
    says.appendChild(document.createTextNode(state.picked === note.fits ? " The picture: " + fits + ", right." : " The picture: you chose " + lines[state.picked].name + ", it is " + fits + "."));
  }
  lines.forEach(function (line, i) {
    if (tally(i).share < 0.5) missed.push([i, "line " + line.name]);
    else line.words.forEach(function (word, n) { if (!mark(i, n).given && !own(mark(i, n))) missed.push([i, word.text]); });
  });
  if (!missed.length) return;
  var row = el(slip, "div", "dn-chips");
  el(row, "span", "", "Hear again:");
  missed.slice(0, 8).forEach(function (one) {
    icon(button(row, "dn-chip dn-hand", one[1], function () { pressLine(one[0]); }, "Play line " + lines[one[0]].name), "hear", true);
  });
}
/* "Next tape" on the back presses the button the card is worth: Omnia sees to the grade. */
function nextCard() {
  if (!LIVE || ended) return;
  ended = true;
  pycmd("ease" + ({Again: 1, Hard: 2, Good: 3, Easy: 4}[state.grade || gradeOf(tally().share)] || 3));
}
/* notebook-result:end */
/* notebook-start:begin */
/* ----- wiring ----- */
function pressEnter() {
  if (asking()) return;
  if (BACK) return;   /* Anki's own: it grades the card */
  if (over()) theEnd();
  else if (spot >= 0) check(false);
  else next();
}
/* The keys: true when the card took it. */
function key(ev) {
  var name = ev.key, target = ev.target, mine = target === field, tag = target && target.tagName || "";
  if (reading) {
    if (name === "Escape") closeStudy();
    return name === "Escape";
  }
  if (name === "Escape" && sure) { sure = false; drawFoot(); return true; }
  if (BACK || finished || !mine && /^(INPUT|TEXTAREA|SELECT)$/.test(tag)) return false;
  if (asking()) {
    var chosen = lines.map(function (l) { return l.name.toLowerCase(); }).indexOf(String(name).toLowerCase());
    if (chosen >= 0) pick(chosen);
    return chosen >= 0;
  }
  if (name === "Enter") {
    if (tag === "BUTTON" && root.contains(target)) return false;
    pressEnter();
  } else if (name === "ArrowUp") playLine();
  else if (name === "ArrowDown") pressSkip();
  else if (name === "?") pressHint();
  else if (name === "ArrowLeft" && !field.value) pressBack();
  else if (name === "Backspace" && !field.value && SET.check === "line") along(-1);
  else if (name === "Tab" && mine && SET.check === "line") {
    if (spot >= 0) mark(at, spot).text = field.value.trim();
    along(ev.shiftKey ? -1 : 1);
  } else return false;
  return true;
}
/* Narrow: the picture, then the player that stays, then the notebook. */
function measure() {
  var width = root.offsetWidth || window.innerWidth || 1200;
  /* what the room gets of it (look/room.css): less without a picture */
  var room = width * (root.classList.contains("dn-bare") ? 0.42 : 0.54), phone = room < 475;
  root.classList.toggle("dn-phone", phone);
  root.classList.toggle("dn-tight", phone || room < 648);
  drawNeedle();
  place();
}
window.__dnStop = function () {
  if (window.omniaReplay === replay) window.omniaReplay = undefined;
  closeStudy();
  quiet();
  live = false;
  steps.stop();
  clip.halt();
  if (window.cancelAnimationFrame) window.cancelAnimationFrame(frame);
  undo.forEach(function (run) { run(); });
};
listen(document, "keydown", function (ev) {
  if (!lines.length || ev.ctrlKey || ev.metaKey || ev.altKey || ev.isComposing || !key(ev)) return;
  ev.preventDefault();
  ev.stopPropagation();
}, true);
/* Anki's R: Omnia calls this; Anki alone has no sound of its own to play again. */
function replay() { if (lines.length) playLine(); }
window.omniaReplay = replay;

var photo = $("dn-photo").querySelector("img");
root.classList.toggle("dn-bare", !photo);
root.classList.toggle("dn-day", SET.look === "day");
if (photo) {
  var ratio = function () {
    var r = photo.naturalWidth > 0 && photo.naturalHeight > 0 ? photo.naturalWidth / photo.naturalHeight : 1.5;
    set.style.setProperty("--dn-ratio", String(Math.max(0.5, Math.min(2.4, r))));
  };
  photo.addEventListener("load", ratio);
  ratio();
}
if (!$("dn-title").textContent.trim()) $("dn-title").textContent = note.tape || "Dictation";
if ($("dn-task").textContent.trim()) $("dn-task").setAttribute("data-own", "1");
drawHead();
drawPlayer();
makeBox();
drawRows();
if (lines.length) {
  if (!BACK && at >= lines.length) at = 0;
  spot = BACK || state.done[at] ? -1 : firstWaiting(at);
  measure();
  drawAll();
}
listen(window, "resize", measure);
if (document.fonts && document.fonts.ready && document.fonts.ready.then) document.fonts.ready.then(function () { if (live) place(); });
if (media) {
  media.removeAttribute("controls");
  media.preload = "auto";
  ["play", "pause", "seeked", "timeupdate", "loadedmetadata", "ended"].forEach(function (kind) { media.addEventListener(kind, beat); });
  media.addEventListener("error", function () { message = NO_SOUND; wrong = true; drawTools(); });
}
if (lines.length && BACK) {
  steps.post("begin", {ideas: []}, function (r) {
    if (!live || !r || !r.ok || !r.card) return;
    state.grade = r.card.grade || "";
    drawNotes();
  });
} else if (lines.length) {
  steps.alone();
  save();
  begin();
  if (over()) shown(at);
  else later(CFG.READ_MS, function () { if (SET.opens === "whole" && !state.plays.length) playWhole(0, playLine); else playLine(); });
  focusBox();
}
/* notebook-start:end */
})();
</script>
```

```html back
<div id="dn-back"></div>
{{FrontSide}}
<div class="dn-after">
  {{#Notes}}<div>{{Notes}}</div>{{/Notes}}
  {{#Source}}<div class="dn-source">{{Source}}</div>{{/Source}}
</div>
```

## Styling

```css
/* notebook-room-css:begin */
/* Dictation Notebook: a room with a picture and a cassette player, and a notebook beside it. In the
   day as Anki is light, in the evening as it is dark (.dn-day: always the day). Classes start with dn-. */
.card { margin: 0; padding: 0; text-align: left; }
body.card, .card #qa { margin: 0; padding: 0; }
.dn {
  --dn-room: #f2e9dd; --dn-wall: #fdf5e4; --dn-wall-2: #f6e9cf; --dn-wall-edge: #7d6a55; --dn-shelf: #dfbf8e; --dn-shelf-edge: #94744d;
  --dn-wood: #9d6239; --dn-wood-2: #7f4c29; --dn-mat: #fffaf0; --dn-cord: #6d5a48;
  --dn-body: #ee8159; --dn-body-2: #f49d79; --dn-bark: #4c3528; --dn-panel: #ece4da; --dn-dark: #1f3129; --dn-cell: #43614f; --dn-mint: #93efbd; --dn-mint-2: #7fb39a; --dn-tip: #f26a48; --dn-sun: #ffd648; --dn-cream: #fffbf2;
  --dn-paper: #fffef7; --dn-ink: #26302b; --dn-ink-2: #5c645d; --dn-edge: #53584f; --dn-hair: #d9dfe9; --dn-margin: #d4796d; --dn-pen: #21407e; --dn-rule: #a68c67; --dn-box: #fbf3d3; --dn-box-edge: #2f6a3e;
  --dn-key: #fff08f; --dn-key-line: #efc136; --dn-key-ink: #3b2b10; --dn-ok: #2c5a41; --dn-ok-bg: #e0f0e6; --dn-red: #b3402d; --dn-main: #f5cf68; --dn-main-edge: #6e5a29; --dn-note: #fdf0b9; --dn-note-edge: #d8b95c; --dn-tape: #cfe2f7; --dn-lift: #ffffff; --dn-focus: #2f6fe0;
  --dn-shade: rgba(76, 53, 40, .22);
  --dn-print: "Dictation Print", ui-rounded, "SF Pro Rounded", system-ui, sans-serif;
  position: relative; height: 100vh; min-height: 480px; overflow: hidden; color-scheme: light; color: var(--dn-ink); background: var(--dn-paper);
  font: 400 16px/1.45 ui-rounded, "SF Pro Rounded", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
}
.nightMode .dn:not(.dn-day), .night_mode .dn:not(.dn-day) {
  --dn-room: #1b1d27; --dn-wall: #2c2f3f; --dn-wall-2: #272a38; --dn-wall-edge: #10121a; --dn-shelf: #5d452e; --dn-shelf-edge: #2c2017;
  --dn-wood: #7d4e2e; --dn-wood-2: #5e3820; --dn-mat: #e4dcc9; --dn-cord: #8d7a66;
  --dn-body: #c4623f; --dn-body-2: #d97c57; --dn-bark: #1d1411; --dn-panel: #4b433d; --dn-dark: #101b16; --dn-cell: #2f4a3b; --dn-mint: #8ce6b4; --dn-mint-2: #6f9f88; --dn-tip: #ff7a55; --dn-sun: #f1c33c; --dn-cream: #e9dfcd;
  --dn-paper: #23242c; --dn-ink: #eeeae0; --dn-ink-2: #b3b0a8; --dn-edge: #71727b; --dn-hair: #3a3e4d; --dn-margin: #b9655b; --dn-pen: #b7ccff; --dn-rule: #8c7a60; --dn-box: #3a3725; --dn-box-edge: #78c491;
  --dn-key: #5c4c12; --dn-key-line: #c79c25; --dn-key-ink: #ffeeb0; --dn-ok: #8fdcaf; --dn-ok-bg: #24392e; --dn-red: #ff9a86; --dn-main: #e4b944; --dn-main-edge: #e4b944; --dn-note: #4a4123; --dn-note-edge: #8d7735; --dn-tape: #4c6486; --dn-lift: #2f313b; --dn-focus: #8bb4ff;
  --dn-shade: rgba(0, 0, 0, .4); color-scheme: dark;
}
.dn, .dn *, .dn *::before, .dn *::after { box-sizing: border-box; min-width: 0; }
.dn button, .dn input { font: inherit; color: inherit; margin: 0; }
/* Anki draws every button of a card as its own: what it adds is taken off. */
.dn button { cursor: pointer; min-height: 0; padding: 0; border: 0; border-radius: 0; background: none; box-shadow: none; -webkit-tap-highlight-color: transparent; touch-action: manipulation; }
.dn :focus-visible { outline: 3px solid var(--dn-focus); outline-offset: 2px; }
.dn-hide, .dn-data { display: none !important; }
.dn-icon, .dn-icon svg { display: block; flex: none; width: 18px; height: 18px; }
.dn-icon path { fill: none; stroke: currentColor; stroke-width: 2.1; stroke-linecap: round; stroke-linejoin: round; }
.dn .dn-big { font-family: var(--dn-print); font-weight: 800; }
.dn .dn-hand { font: 400 27px/1.18 "Dictation Hand", "Bradley Hand", "Segoe Print", cursive; color: var(--dn-pen); letter-spacing: .01em; }

.dn-set { height: 100%; display: grid; grid-template-columns: minmax(0, 54fr) minmax(0, 46fr); }
.dn-bare .dn-set { grid-template-columns: minmax(0, 42fr) minmax(0, 58fr); }

/* the wall, and the picture on it */
.dn-room { background: var(--dn-room); padding: 4.6% 5.6%; display: flex; min-height: 0; }
.dn-wall { flex: 1; position: relative; border: 1px solid var(--dn-wall-edge); border-radius: 20px; overflow: hidden; display: grid; grid-template-rows: minmax(0, 1fr) auto 26px;
  background: linear-gradient(var(--dn-shelf-edge), var(--dn-shelf-edge)) 0 calc(100% - 50px) / 100% 2px no-repeat, linear-gradient(var(--dn-shelf), var(--dn-shelf)) 0 100% / 100% 50px no-repeat, repeating-linear-gradient(90deg, var(--dn-wall) 0 26px, var(--dn-wall-2) 26px 52px); }
.nightMode .dn:not(.dn-day):not(.dn-phone) .dn-wall::before, .night_mode .dn:not(.dn-day):not(.dn-phone) .dn-wall::before { content: ""; position: absolute; inset: 0; pointer-events: none; background: radial-gradient(75% 62% at 50% 30%, rgba(255, 205, 120, .42), rgba(255, 196, 110, .13) 55%, rgba(8, 9, 16, .45)); }
.dn-hang { container-type: size; display: grid; place-items: center; padding-top: 34px; position: relative; }
.dn-bare .dn-hang > * { display: none; }
.dn-frame { width: min(78cqw, calc((100cqh - 114px) * var(--dn-ratio, 1.5) + 36px)); position: relative; transform: rotate(-.55deg); padding: 7px; border: 11px solid; border-color: var(--dn-wood) var(--dn-wood-2) var(--dn-wood-2) var(--dn-wood); border-radius: 4px; background: var(--dn-mat); box-shadow: 0 6px 0 -2px var(--dn-shade), 0 12px 22px -8px var(--dn-shade); }
.dn-cord { position: absolute; left: 50%; bottom: calc(100% + 11px); width: min(190px, 46%); height: 24px; transform: translateX(-50%); overflow: visible; }
.dn-cord path { fill: none; stroke: var(--dn-cord); stroke-width: 1.6; vector-effect: non-scaling-stroke; }
.dn-frame::after { content: ""; position: absolute; left: 50%; bottom: calc(100% + 28px); width: 11px; height: 11px; margin-left: -5.5px; border-radius: 50%; border: 1.5px solid #7c5c33; background: #c69a5c; }
.dn-photo { aspect-ratio: var(--dn-ratio, 1.5); overflow: hidden; border: 1px solid rgba(90, 75, 60, .6); background: #bcc2c8; }
.dn .dn-photo img { display: block; width: 100%; height: 100%; max-width: none; max-height: none; margin: 0; object-fit: contain; }
.nightMode .dn:not(.dn-day) .dn-photo img, .night_mode .dn:not(.dn-day) .dn-photo img { filter: brightness(.86) sepia(.1); }
/* notebook-room-css:end */
/* notebook-player-css:begin */
/* the cassette player */
.dn-deck { padding: 0 4%; position: relative; z-index: 1; }
.dn-player { position: relative; border: 4px solid var(--dn-bark); border-radius: 20px; padding: 9px 9px 11px; background: linear-gradient(var(--dn-body-2) 0 8px, var(--dn-body) 8px); box-shadow: 0 5px 0 var(--dn-bark); }
.dn-player::before, .dn-player::after { content: ""; position: absolute; bottom: -14px; width: 34px; height: 8px; border-radius: 0 0 7px 7px; background: var(--dn-bark); }
.dn-player::before { left: 7%; }
.dn-player::after { right: 7%; }
.dn-panel { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; grid-template-rows: auto auto; gap: 8px 9px; align-items: center; padding: 8px; border: 2px solid var(--dn-bark); border-radius: 11px; background: var(--dn-panel); }
.dn-tape { grid-row: 1 / 3; }
.dn-cassette { display: block; width: 114px; height: auto; animation: dn-load .55s cubic-bezier(.3, 1.3, .5, 1) both; }
@keyframes dn-load { from { transform: translateY(-34px); opacity: 0; } }
.dn-shell { fill: #5a3f31; stroke: var(--dn-bark); stroke-width: 3; }
.dn-inlay { fill: var(--dn-cream); }
.dn-label { fill: var(--dn-sun); }
.dn-label-text { fill: #3b2a20; font: 800 17px var(--dn-print); }
.dn-window { fill: #3b2a20; }
.dn-wound { fill: #6b4d3c; }
.dn-reel { animation: dn-spin 2.6s linear infinite paused; }
.dn-playing .dn-reel { animation-play-state: running; }
@keyframes dn-spin { to { transform: rotate(-360deg); } }
.dn-strip { position: relative; display: flex; gap: 3px; height: 46px; padding: 4px; border: 2px solid var(--dn-bark); border-radius: 9px; background: var(--dn-dark); }
.dn .dn-part { flex: 1 1 0; min-width: 0; container-type: inline-size; position: relative; display: flex; align-items: center; gap: 4px; padding: 0 0 7px 8px; border-radius: 6px; color: var(--dn-mint); font-size: 15px; text-align: left; white-space: nowrap; overflow: hidden; }
.dn-part::after { content: ""; position: absolute; left: 4px; right: 4px; bottom: 2px; height: 4px; opacity: .6; background: repeating-linear-gradient(90deg, currentColor 0 1.3px, transparent 1.3px 9px); }
.dn .dn-part.dn-begun { background: rgba(110, 150, 125, .28); }
.dn .dn-part.dn-done, .dn .dn-part:hover { background: var(--dn-cell); }
.dn .dn-part.dn-now { min-width: 30px; background: var(--dn-sun); color: #33260c; }
/* A long tape: a part too narrow for its letter shows none, never half of one. */
@container (max-width: 14px) { .dn-part .dn-mark, .dn-part .dn-icon { display: none; } }
@container (min-width: 14.1px) and (max-width: 32px) { .dn-part .dn-icon { display: none; } }
.dn-part .dn-icon, .dn-part svg { width: 15px; height: 15px; }
.dn-part path { stroke-width: 3; }
.dn-needle { position: absolute; top: 0; bottom: 0; width: 4px; margin-left: -2px; border-radius: 2px; background: var(--dn-tip); pointer-events: none; }
.dn-clock { display: grid; place-content: center; height: 46px; min-width: 68px; border: 2px solid var(--dn-bark); border-radius: 9px; background: var(--dn-dark); color: var(--dn-mint); font-size: 15px; line-height: 1.12; text-align: center; font-variant-numeric: tabular-nums; }
.dn-clock small { font-size: 12px; color: var(--dn-mint-2); }
.dn-keys { grid-column: 2 / 4; display: flex; gap: 8px; }
.dn .dn-key { flex: none; display: flex; align-items: center; justify-content: center; gap: 8px; height: 36px; padding: 1px 10px 0; border: 2px solid var(--dn-bark); border-radius: 9px; background: var(--dn-cream); color: #33261d; font-size: 14px; text-transform: uppercase; white-space: nowrap; box-shadow: 0 3px 0 var(--dn-bark); transition: transform .06s, box-shadow .06s; }
.dn .dn-key:hover { filter: brightness(1.04); }
.dn .dn-key:active, .dn .dn-key.dn-in { transform: translateY(3px); box-shadow: 0 0 0 var(--dn-bark); }
.dn .dn-key.dn-go { min-width: 134px; background: var(--dn-sun); }
.dn-key .dn-icon, .dn-key svg { width: 13px; height: 13px; }
.dn-key path { fill: currentColor; stroke-width: 1.5; }
.dn-short { display: none; }
.dn-tight .dn-short { display: inline; }
.dn-tight .dn-wide { display: none; }
.dn.dn-tap .dn-key.dn-go { animation: dn-tap 1.1s ease-in-out infinite alternate; }
@keyframes dn-tap { to { box-shadow: 0 3px 0 var(--dn-bark), 0 0 0 6px rgba(255, 214, 72, .45); } }

/* the plant */
.dn-plant { position: absolute; right: 13%; bottom: calc(100% - 3px); width: 58px; height: 64px; }
.dn-stem { fill: none; stroke: #4d8a57; stroke-width: 3; }
.dn-leaf path { fill: #5fa56a; stroke: #3a6d45; stroke-width: 1.6; }
.dn-pot { fill: #4a8c8a; stroke: var(--dn-bark); stroke-width: 2; }
.dn-rim { fill: #62a8a4; stroke: var(--dn-bark); stroke-width: 2; }
.dn-flower ellipse { fill: #ffffff; stroke: #d98a6c; stroke-width: 1.2; }
.dn-flower circle { fill: var(--dn-sun); }
.dn-leaf, .dn-flower { transform: scale(0); transform-origin: 35px 44px; transition: transform .5s cubic-bezier(.3, 1.5, .5, 1); }
.dn-leaf.dn-out, .dn-flower.dn-out { transform: none; }
/* notebook-player-css:end */
/* notebook-page-css:begin */
/* the notebook's side: the head, the page and its rows, the foot */
.dn-side { display: grid; grid-template-rows: auto minmax(0, 1fr) auto; min-height: 0; border-left: 1px solid var(--dn-shade); background: var(--dn-paper); }
.dn-head { display: grid; gap: 6px; padding: 16px 18px 4px 20px; }
.dn-row { display: flex; align-items: center; gap: 8px; }
.dn-space { flex: 1; }
.dn-kind { font-size: 13px; letter-spacing: .08em; text-transform: uppercase; white-space: nowrap; }
.dn .dn-pill { display: flex; align-items: center; gap: 5px; min-height: 32px; padding: 0 11px; border: 1px solid var(--dn-edge); border-radius: 99px; background: var(--dn-lift); font-size: 14px; font-weight: 600; white-space: nowrap; }
.dn .dn-pill:hover, .dn .dn-hear:hover, .dn .dn-button:hover:not(:disabled) { border-color: var(--dn-ink); }
.dn-pill .dn-icon, .dn-pill svg { width: 15px; height: 15px; }
.dn-score { display: flex; align-items: center; min-height: 26px; padding: 0 11px; border: 1px solid var(--dn-ok); border-radius: 99px; background: var(--dn-ok-bg); color: var(--dn-ok); font-size: 13.5px; font-weight: 700; white-space: nowrap; }
.dn h1 { margin: 0; font: 800 21px/1.25 var(--dn-print); text-align: left; }
.dn-task { margin: 0; font-size: 15px; line-height: 1.4; color: var(--dn-ink-2); }
.dn .dn-switch { display: flex; align-items: center; gap: 6px; min-height: 30px; padding: 0 10px 0 7px; border: 1px solid var(--dn-edge); border-radius: 99px; font-size: 13.5px; font-weight: 700; white-space: nowrap; }
.dn-switch::before { content: ""; width: 25px; height: 14px; border-radius: 7px; background: radial-gradient(circle at 7px 7px, var(--dn-paper) 4.4px, transparent 4.9px) var(--dn-edge); }
.dn-switch[aria-pressed="true"]::before { background: radial-gradient(circle at 18px 7px, var(--dn-paper) 4.4px, transparent 4.9px) var(--dn-ok); }
.dn-left { font-variant-numeric: tabular-nums; }
.dn-left:empty { display: none; }
.dn-scroll { position: relative; overflow-y: auto; padding: 8px 18px 18px 20px; scrollbar-width: thin; }
.dn-page { position: relative; border: 1px solid var(--dn-edge); border-radius: 15px; background: linear-gradient(var(--dn-margin), var(--dn-margin)) 98px 0 / 2px 100% no-repeat var(--dn-paper); }
.dn-line { position: relative; display: grid; grid-template-columns: 98px minmax(0, 1fr); padding: 10px 0; }
.dn-line + .dn-line::before { content: ""; position: absolute; left: 0; right: 13px; top: 0; height: 1px; background: var(--dn-hair); }
.dn-line:not(.dn-now):not(.dn-done) .dn-boxes { cursor: pointer; }
.dn-badline { padding: 12px 16px; font-size: 15px; color: var(--dn-red); }
.dn-side-mark { display: flex; gap: 7px; justify-content: flex-end; align-self: start; padding: 2px 10px 0 0; }
.dn .dn-letter { display: grid; place-items: center; flex: none; width: 29px; height: 29px; padding-top: 1px; border: 2px solid var(--dn-red); border-radius: 50%; color: var(--dn-red); font-size: 14px; }
.dn .dn-done .dn-letter { border-color: var(--dn-ok); color: var(--dn-ok); }
.dn .dn-some .dn-letter { border-color: var(--dn-red); color: var(--dn-red); }
.dn .dn-now .dn-letter { background: var(--dn-red); color: var(--dn-paper); }
.dn .dn-now.dn-done:not(.dn-some) .dn-letter { border-color: var(--dn-ok); background: var(--dn-ok); }
.dn .dn-hear { display: grid; place-items: center; flex: none; width: 32px; height: 32px; margin-top: -1px; border: 1px solid var(--dn-edge); border-radius: 9px; background: var(--dn-lift); }
.dn .dn-hear.dn-on { background: var(--dn-sun); color: #33260c; }
.dn-write { padding: 0 14px 0 11px; }
.dn-foot { position: relative; display: grid; grid-template-columns: 44px auto minmax(0, 1fr) 44px; gap: 9px; padding: 11px 18px 12px 20px; border-top: 1px solid var(--dn-hair); }
.dn .dn-button { display: flex; align-items: center; justify-content: center; gap: 9px; min-height: 44px; padding: 0 15px; border: 1px solid var(--dn-edge); border-radius: 12px; background: var(--dn-lift); font-size: 15.5px; font-weight: 600; white-space: nowrap; }
.dn .dn-button:disabled { opacity: .42; cursor: default; }
.dn .dn-button.dn-main { padding-top: 2px; border-color: var(--dn-main-edge); background: var(--dn-main); color: #2f240a; font-size: 17px; font-weight: 800; }
.dn .dn-button.dn-main:hover { filter: brightness(1.03); }
.dn .dn-button.dn-ready { box-shadow: 0 3px 0 var(--dn-main-edge); }
.dn-turn { align-self: center; text-align: center; font-size: 15px; color: var(--dn-ink-2); }
/* notebook-page-css:end */
/* notebook-writing-css:begin */
/* the words: blanks, the box over the one at work, a finished sentence */
.dn-boxes { display: flex; flex-wrap: wrap; gap: 7px 10px; align-items: flex-end; }
.dn-blank { position: relative; display: flex; align-items: flex-end; justify-content: center; height: 40px; min-width: var(--dn-b, 78px); padding: 0 5px 1px; border-bottom: 2px solid var(--dn-rule); white-space: nowrap; }
.dn .dn-given { display: flex; align-items: flex-end; min-height: 40px; padding: 0 0 1px; white-space: nowrap; color: var(--dn-pen); opacity: .72; }
.dn-blank.dn-here { border: solid var(--dn-box-edge); border-width: 0 0 2.5px 2.5px; background: var(--dn-box); }
.dn-blank.dn-bad { border-color: var(--dn-red); }
.dn-blank.dn-here.dn-bad { animation: dn-no .28s; }
@keyframes dn-no { 25% { transform: translateX(-4px); } 60% { transform: translateX(4px); } }
.dn-ghost { color: var(--dn-ink-2); opacity: .75; }
.dn-fit { visibility: hidden; white-space: pre; }
.dn-ink { display: inline-block; transform: rotate(var(--dn-tilt, 0deg)); }
.dn-blank.dn-new .dn-ink { animation: dn-ink .3s ease-out both; }
@keyframes dn-ink { from { clip-path: inset(-10% 100% -10% 0); } to { clip-path: inset(-10% -5% -10% 0); } }
.dn-missed .dn-ink { color: var(--dn-red); }
.dn .dn-field { position: absolute; height: 40px; padding: 0 5px 1px; border: 0; border-radius: 0; background: none; box-shadow: none; text-align: center; caret-color: var(--dn-pen); -webkit-appearance: none; appearance: none; }
.dn .dn-field:focus { outline: none; }
.dn .dn-field.dn-away { left: 60px; top: 10px; width: 1px; height: 1px; opacity: 0; pointer-events: none; }
.dn-tools { display: flex; align-items: center; flex-wrap: wrap; gap: 4px 12px; min-height: 26px; margin-top: 6px; font-size: 14.5px; color: var(--dn-ink-2); }
.dn-told { flex: 1 1 auto; }
.dn-told.dn-wrong { color: var(--dn-red); font-weight: 600; }
.dn .dn-link { padding: 2px 0; font-size: 14.5px; font-weight: 700; color: var(--dn-ink); text-decoration: underline; text-decoration-color: var(--dn-edge); text-underline-offset: 3px; }
.dn-stamp { display: inline-flex; align-items: center; gap: 6px; margin: 0 0 3px 1px; padding: 1px 11px 0 9px; border: 1.6px solid var(--dn-ok); border-radius: 6px; color: var(--dn-ok); font-size: 14px; transform: rotate(-1.6deg); }
.dn-stamp.dn-some { border-color: var(--dn-red); color: var(--dn-red); }
.dn-stamp .dn-icon, .dn-stamp svg { width: 14px; height: 14px; }
.dn-new .dn-stamp { animation: dn-stamp .32s cubic-bezier(.2, 1.4, .4, 1) .12s both; }
@keyframes dn-stamp { from { transform: rotate(7deg) scale(1.9); opacity: 0; } }
.dn-fits { display: inline-flex; align-items: center; gap: 5px; margin: 0 0 3px 8px; vertical-align: middle; font-size: 13.5px; font-weight: 700; color: var(--dn-ink-2); }
.dn-fits .dn-icon, .dn-fits svg { width: 15px; height: 15px; }
.dn-said { margin: 0; }
.dn-said mark { padding: 1px 6px 0; margin: 0 1px; border-radius: 5px; background: var(--dn-key); color: var(--dn-key-ink); box-shadow: 0 2px 0 var(--dn-key-line); -webkit-box-decoration-break: clone; box-decoration-break: clone; -webkit-text-stroke: .5px currentColor; }
.dn-said u { text-decoration: none; color: var(--dn-red); border-bottom: 2px solid var(--dn-red); }
.dn-vi { margin: 5px 0 0; font-size: 15px; color: var(--dn-ink-2); }
/* notebook-writing-css:end */
/* notebook-over-css:begin */
/* notes, slips and what opens over the card */
.dn-sticky { position: relative; margin: 9px 6% 16px 3px; padding: 15px 16px 13px; border: 1px solid var(--dn-note-edge); border-radius: 3px; background: var(--dn-note); box-shadow: 0 3px 0 -1px var(--dn-note-edge), 0 8px 14px -8px var(--dn-shade); font-size: 15.5px; font-weight: 600; transform: rotate(-.7deg); animation: dn-stick .3s cubic-bezier(.3, 1.4, .5, 1); }
@keyframes dn-stick { from { transform: rotate(-3deg) translateY(-14px); opacity: 0; } }
.dn-sticky::before { content: ""; position: absolute; top: -10px; left: 44%; width: 76px; height: 18px; border: 1px solid rgba(80, 110, 150, .28); background: var(--dn-tape); opacity: .92; transform: rotate(-2.5deg); }
.dn kbd { display: inline-block; margin: 0 1px; padding: 4px 8px 3px; border: 1px solid var(--dn-edge); border-radius: 6px; background: var(--dn-lift); box-shadow: 0 2px 0 var(--dn-edge); font: 700 13px/1.2 ui-rounded, system-ui, sans-serif; }
.dn-nowrap { white-space: nowrap; }
.dn-slip { margin: 4px 0 14px; padding: 13px 16px 12px; border: 1px solid var(--dn-ok); border-radius: 12px; background: var(--dn-ok-bg); }
.dn-slip.dn-warn { border-color: var(--dn-note-edge); background: var(--dn-note); }
.dn-under .dn-slip { margin: 14px 0 2px; }
.dn h2 { margin: 0; font: 800 23px/1.2 var(--dn-print); text-align: left; }
.dn-slip p { margin: 3px 0 0; font-size: 15px; }
.dn-chips { display: flex; flex-wrap: wrap; align-items: center; gap: 7px; margin-top: 9px; font-size: 14px; }
.dn .dn-chip { display: flex; align-items: center; gap: 6px; padding: 3px 10px 2px; border: 1px solid var(--dn-edge); border-radius: 8px; background: var(--dn-lift); }
.dn .dn-chip.dn-hand { font-size: 21px; line-height: 1.15; }
.dn-chip .dn-icon, .dn-chip svg { width: 14px; height: 14px; color: var(--dn-ink); }
.dn-letters { display: flex; flex-wrap: wrap; gap: 9px; margin-top: 10px; }
.dn .dn-pick { width: 42px; height: 42px; padding-top: 2px; border: 2px solid var(--dn-red); border-radius: 50%; background: var(--dn-lift); color: var(--dn-red); font-size: 18px; }
.dn .dn-pick:hover { background: var(--dn-red); color: var(--dn-paper); }
.dn-pop { position: absolute; z-index: 9; padding: 14px 17px; border: 1px solid var(--dn-edge); border-radius: 14px; background: var(--dn-lift); box-shadow: 0 14px 34px -8px var(--dn-shade), 0 3px 0 var(--dn-shade); font-size: 15px; }
.dn-sure { left: 20px; right: 18px; bottom: calc(100% + 8px); }
.dn-sure p { margin: 0 0 9px; }
.dn-two { display: flex; flex-wrap: wrap; gap: 8px; }
.dn-sheet { position: absolute; inset: 0; z-index: 8; }
.dn-guide { top: 56px; right: 18px; width: min(410px, calc(100% - 28px)); max-height: calc(100% - 74px); overflow-y: auto; }
.dn .dn-guide h2 { margin: 0 0 6px; font-size: 18px; }
.dn-guide h3 { margin: 11px 0 2px; font-size: 14.5px; font-weight: 800; }
.dn-guide ul { margin: 0; padding-left: 18px; }
.dn-guide li { margin: 1px 0; }
.dn-guide dl { display: grid; grid-template-columns: auto 1fr; align-items: center; gap: 6px 12px; margin: 6px 0 0; }
.dn-guide dt { justify-self: start; white-space: nowrap; }
.dn-guide dd { margin: 0; }
.dn-guide .dn-two { margin-top: 13px; }
.dn .dn-close { float: right; display: grid; place-items: center; width: 32px; height: 32px; border: 1px solid var(--dn-edge); border-radius: 50%; }
.dn-after { max-width: 900px; margin: 0 auto; padding: 14px 20px 22px; font: 400 15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
.dn-source { opacity: .7; font-size: 13.5px; }
/* notebook-over-css:end */
/* notebook-narrow-css:begin */
/* a window of middling width: a smaller player */
.dn-tight .dn-cassette { width: 84px; }
.dn-tight .dn-key { padding: 1px 8px 0; font-size: 13px; }
.dn.dn-tight .dn-key.dn-go { min-width: 108px; }
.dn-tight .dn-clock { min-width: 56px; }
/* narrow, or a phone: the picture scrolls away, the player stays, the notebook runs under both */
.dn-phone .dn-set { display: flex; flex-direction: column; overflow-y: auto; }
.dn-phone .dn-side, .dn-phone .dn-room, .dn-phone .dn-wall { display: contents; }
.dn-phone .dn-head, .dn-phone .dn-hang, .dn-phone .dn-deck, .dn-phone .dn-foot { flex: none; }
.dn-phone .dn-head { order: 1; padding: 12px 13px 10px; }
.dn-phone .dn-hang { order: 2; height: min(56vw, 34vh); padding: 26px 0 12px; border-top: 1px solid var(--dn-wall-edge); background: repeating-linear-gradient(90deg, var(--dn-wall) 0 20px, var(--dn-wall-2) 20px 40px); }
.nightMode .dn-phone:not(.dn-day) .dn-hang, .night_mode .dn-phone:not(.dn-day) .dn-hang { background: radial-gradient(60% 90% at 50% 45%, rgba(255, 205, 120, .4), transparent), repeating-linear-gradient(90deg, var(--dn-wall) 0 20px, var(--dn-wall-2) 20px 40px); }
.dn-phone.dn-bare .dn-hang { height: 40px; padding: 0; }
.dn-phone .dn-frame { width: min(78cqw, calc((100cqh - 40px) * var(--dn-ratio, 1.5) + 26px)); padding: 5px; border-width: 8px; }
.dn-phone .dn-cord { height: 14px; bottom: calc(100% + 8px); }
.dn-phone .dn-frame::after { width: 9px; height: 9px; bottom: calc(100% + 17px); }
.dn-phone .dn-deck { order: 3; position: sticky; top: 0; z-index: 4; padding: 0 8px 13px; border-bottom: 1px solid var(--dn-shelf-edge); background: linear-gradient(var(--dn-shelf-edge), var(--dn-shelf-edge)) 0 calc(100% - 18px) / 100% 1.5px no-repeat, linear-gradient(var(--dn-shelf), var(--dn-shelf)) 0 100% / 100% 18px no-repeat, repeating-linear-gradient(90deg, var(--dn-wall) 0 20px, var(--dn-wall-2) 20px 40px); }
.dn-phone .dn-player { max-width: 664px; margin: 0 auto; padding: 6px 6px 7px; border-width: 3px; border-radius: 15px; box-shadow: 0 4px 0 var(--dn-bark); }
.dn-phone .dn-player::before, .dn-phone .dn-player::after { bottom: -11px; height: 6px; }
.dn-phone .dn-panel { gap: 7px 6px; padding: 6px; }
.dn-phone .dn-cassette { width: 66px; }
.dn-phone .dn-tape { grid-row: 1; }
.dn-phone .dn-keys { grid-column: 1 / 4; gap: 6px; }
.dn-phone .dn-strip, .dn-phone .dn-clock { height: 42px; }
.dn-phone .dn-clock { min-width: 52px; font-size: 14px; }
.dn-phone .dn-part { padding-left: 6px; gap: 2px; }
.dn-phone .dn-part .dn-icon, .dn-phone .dn-part svg { width: 13px; height: 13px; }
.dn-phone .dn-key { padding: 1px 9px 0; font-size: 13.5px; }
.dn.dn-phone .dn-key.dn-go { flex: 1; min-width: 0; }
.dn-phone .dn-plant { right: 9%; width: 42px; height: 47px; }
.dn-phone .dn-scroll { order: 4; flex: 1 0 auto; overflow: visible; padding: 14px 11px 16px; }
.dn-phone .dn-notes > *, .dn-phone .dn-page, .dn-phone .dn-under { max-width: 640px; margin-left: auto; margin-right: auto; }
.dn-phone .dn-foot { order: 5; position: sticky; bottom: 0; z-index: 4; grid-template-columns: 40px auto minmax(0, 1fr) 40px; gap: 7px; padding: 9px 11px 10px; background: var(--dn-paper); }
.dn-phone .dn-button { padding: 0 10px; }
.dn-phone .dn-page { background-position: 44px 0; }
.dn-phone .dn-line { grid-template-columns: 44px minmax(0, 1fr); }
.dn-phone .dn-side-mark { flex-direction: column; align-items: center; justify-content: flex-start; gap: 6px; padding: 1px 0 0; }
.dn.dn-phone .dn-hand { font-size: 25px; }
.dn.dn-phone .dn-chip.dn-hand { font-size: 21px; }
.dn-phone .dn-write { padding: 0 10px 0 11px; }
.dn-phone .dn-boxes { gap: 6px 9px; }
.dn-phone .dn-blank { min-width: calc(var(--dn-b, 78px) * .86); }
.dn-phone .dn-tools { flex-wrap: nowrap; align-items: flex-start; }
.dn-phone .dn-link, .dn-phone .dn-soon { flex: none; white-space: nowrap; }
.dn-phone .dn-sticky { margin: 14px 0 6px; padding: 12px 12px 10px; font-size: 14.5px; }
.dn-phone .dn-guide { top: 8px; left: 8px; right: 8px; width: auto; max-height: calc(100% - 16px); }
.dn-phone .dn-kind { font-size: 12px; letter-spacing: .05em; }
.dn-phone .dn-pill { padding: 0 9px; font-size: 13.5px; }
@media (prefers-reduced-motion: reduce) { .dn *, .dn *::before { animation-duration: .01s !important; transition-duration: .01s !important; } .dn .dn-reel { animation: none; } }
@media (max-width: 345px) { .dn-phone .dn-head .dn-row { flex-wrap: wrap; } }
/* notebook-narrow-css:end */
/* notebook-fonts:begin */
/* Patrick Hand, copyright 2010-2012 Patrick Wagesreiter; Baloo 2, copyright 2019
   The Baloo 2 Project Authors. Both cut to English, under the SIL Open Font License 1.1
   (openfontlicense.org). */
@font-face { font-family: "Dictation Hand"; font-weight: 400; font-display: swap; src: url(data:font/woff2;base64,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) format("woff2"); }
@font-face { font-family: "Dictation Print"; font-weight: 800; font-display: swap; src: url(data:font/woff2;base64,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) format("woff2"); }
/* notebook-fonts:end */
```
