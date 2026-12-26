/* What a lesson plays, one thing after another: clips, and silences counted down. Written in
   docs/samples/shared/lesson/playing/playlist.js: edit it there. It comes after the player
   (IELTSAudio) and LessonCard, and before the skill's own script, which says what is played.
   of(o) runs one list at a time. o:
     root, lesson() -> the lesson (LessonCard's), once it draws;
     told: true when what is read out before the first idea is not to be read (again);
     started(item, items): an item starts;
     said(item, line, how): where the sound is: line is the last of the clip's lines that began, if
       it has any; told again and again while it plays;
     counting(n): the seconds left of a silence;
     failed(item): its clip cannot be played;
     stopped(): nothing plays any more.
   An item is {clip} (the player's; clip.lines: [{at (s, in its file), line: {who}}]) or {wait:
   seconds}, with who: who speaks; intro: it is read out before the first idea, and skipped as one;
   part [n, of]: its place in a bar of its own (else the bar is the whole list).
   Never write a field reference inside a script: Anki fills it in, even inside a comment. */
window.LessonPlaylist = (function () {
  var A = window.IELTSAudio, C = window.LessonCard;

  function of(o) {
    var media = document.getElementById("dynPlayer"), list = {}, broken = {}, told = !!o.told;
    /* run: which list plays; now: its item; live: the clip itself sounds, not the silence that
       wakes the headphones before it. */
    var run = 0, now = null, playing = null, live = false;

    /* Whether what comes before the first idea was heard, or skipped, before this drawing too,
       or is not to be played by itself (lesson.hushed). */
    list.told = function () { return told || !!(o.lesson() || {}).resumed || !!(o.lesson() || {}).hushed; };
    list.stop = function () {
      run += 1;
      if (now) clearTimeout(now.timer);
      if (playing) playing.stop();
      playing = now = null;
      if (o.stopped) o.stopped();
      if (o.lesson()) o.lesson().introducing(false);
    };
    /* Play items, then done(); how: what said is told of this list. */
    list.play = function (items, done, how) {
      list.stop();
      var mine = run, first = items[0] && items[0].clip, last = items.length && items[items.length - 1].clip;
      /* Stretches of one recording: the bar is its time. */
      var span = first && typeof first.start === "number" && items.every(function (item) {
        return item.clip && item.clip.file === first.file && typeof item.clip.start === "number";
      }) ? [first.start, last.end] : null;
      function begin(at) {
        var item = items[at];
        now = {item: item, at: at, of: items.length, span: span, how: how, skip: function () {
          told = true;
          list.play(items.filter(function (one) { return !one.intro; }), done, how);
        }};
        if (!item.intro) told = true;
        o.lesson().introducing(!!item.intro);
        if (o.started) o.started(item, items);
        if (item.clip) follow(true);
        else if (o.said) o.said(item, null, how);
      }
      (function from(at) {
        if (mine !== run) return;
        if (at >= items.length) {
          told = told || items.length > 0;
          list.stop();
          done();
          return;
        }
        live = false;
        begin(at);
        if (items[at].wait) {
          wait(items[at], function () { from(at + 1); });
          return;
        }
        /* The clips up to the next silence play as one, with no gap between them. */
        var to = at;
        while (to < items.length && items[to].clip) to += 1;
        playing = A.play(items.slice(at, to).map(function (item) { return item.clip; }), {
          started: function (n) {
            live = true;
            if (n) begin(at + n);
          },
          /* The rest is heard all the same. */
          failed: function (n, clip) {
            if (o.failed) o.failed(items[at + n]);
            if (broken[clip.file]) return;
            broken[clip.file] = true;
            C.el(o.root.querySelector(".lc-problems"), "p", "", "This audio cannot be played: " + clip.file);
          },
          done: function () { from(to); }
        });
      })(0);
    };
    function wait(item, done) {
      var mine = now;
      mine.wait = function (n) {
        o.lesson().sounding();
        if (o.counting) o.counting(n);
        o.lesson().progress(1, item.who);
        mine.left = n;
        mine.timer = setTimeout(function () { if (n > 1) mine.wait(n - 1); else done(); }, 1000);
      };
      mine.wait(item.wait);
    }
    /* Where the sound is: the bar, who is speaking, the line being said. */
    function follow(first) {
      var item = now.item, clip = item.clip, from = clip.start || 0, lines = clip.lines || [];
      var time = first ? from : Math.max(media.currentTime || 0, from);
      var long = (typeof clip.end === "number" ? clip.end : media.duration) - from;
      var share = long > 0 ? Math.max(0, Math.min(1, (time - from) / long)) : 0;
      var line = (lines.filter(function (mark) { return mark.at <= time + 0.05; }).pop() || lines[0] || {}).line;
      var end = now.span && (now.span[1] === null ? media.duration : now.span[1]);
      o.lesson().progress(end ? (time - now.span[0]) / (end - now.span[0]) :
        item.part ? (item.part[0] + share) / item.part[1] : (now.at + share) / now.of,
      line && line.who || item.who || "Playing");
      if (o.said) o.said(item, line || null, now.how);
    }
    if (media) {
      media.addEventListener("playing", function () { if (now && now.item.clip && live) o.lesson().sounding(); });
      media.addEventListener("timeupdate", function () { if (now && now.item.clip && live) follow(false); });
    }
    /* What LessonCard plays with; list_(i, how) is what idea i plays, as items. */
    list.player = function (list_) {
      return {
        play: function (i, done, how) { list.play(list_(i, how), done, how); },
        skip: function () { if (now) now.skip(); },
        stop: list.stop,
        pause: function () {
          if (now && now.timer) clearTimeout(now.timer);
          else if (media) media.pause();
        },
        resume: function () {
          if (now && now.timer) {
            now.wait(now.left);
            return;
          }
          var going = now && media && media.play();
          if (going && going.catch) going.catch(function () { /* the next press plays it */ });
        }
      };
    };
    return list;
  }
  return {of: of};
})();
