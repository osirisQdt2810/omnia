/* What a lesson does that somebody opens: an examiner, or a teacher. Written in
   docs/samples/shared/lesson/desk/desk.js: edit it there. It comes after the player (IELTSAudio),
   LessonCard and LessonPlaylist, and before the skill's own drawing, which uses it.
   read(card, problems): the block of the Opening field headed by the card's name ("## Ask 1", then
   one sentence a line), and its clips among those of Opening audio (one a sentence, every block's
   in order). of(o): the opening on the card, lit as it is said, then a short silence before the
   first question. The play control or Enter skips it.
   Never write a field reference inside a script: Anki fills it in, even inside a comment. */
window.LessonDesk = (function () {
  var C = window.LessonCard, A = window.IELTSAudio, D = {};

  D.read = function (card, problems) {
    var before = 0, first = 0, lines = [];
    C.parse(document.getElementById("ie-d-opening"), []).ideas.forEach(function (block) {
      var said = block.lines.map(function (line) { return line.text; });
      if (C.fold(block.label) === C.fold(card)) {
        first = before;
        lines = said;
      }
      before += said.length;
    });
    if (!lines.length) problems.push("The Opening field has no \u201c## " + card + "\u201d: what is said first");
    return {lines: lines, clips: A.clips("opening").slice(first, first + lines.length)};
  };

  /* o: root, opening (from read), who (says it), first ("First question"), pause (the seconds of
     silence after it), and if somebody on the card is seen speaking, speaks(who): who does now, or "".
     failed(item): as LessonPlaylist's. */
  D.of = function (o) {
    var words = o.opening.clips, lesson = null, spans = [], soon = null, desk = {};
    /* The lesson, once it draws: LessonCard hands it over with the first thing drawn. */
    desk.use = function (one) { lesson = one; };
    /* Seconds to read the opening where nobody says it. */
    desk.seconds = function (least) {
      return words.length ? 0 : Math.max(least, Math.round(o.opening.lines.join(" ").split(" ").length / 2.5));
    };
    /* What the card plays (LessonPlaylist): the opening's items first, then whatever the skill
       puts after them. An item of an idea names it (idea). */
    desk.list = window.LessonPlaylist.of({
      root: o.root, lesson: function () { return lesson; }, told: !words.length, failed: o.failed,
      started: function (item, items) {
        if (o.speaks) o.speaks(item.clip ? item.who : "");
        if (item.intro) light(item.line);
        else if (items.length > 2) lesson.reached(item.idea);
      },
      counting: function (n) { desk.soon(n); },
      stopped: function () {
        if (o.speaks) o.speaks("");
        light(-1);
      }
    });
    /* The opening as items: none once it was heard. */
    desk.items = function () {
      var items = desk.list.told() ? [] : words.map(function (clip, line) {
        return {clip: clip, who: o.who, intro: true, line: line, part: [line, words.length]};
      });
      if (items.length) items.push({wait: o.pause, who: o.who, intro: true, line: words.length});
      return items;
    };
    desk.soon = function (n) {
      if (soon) soon.textContent = o.first + " in " + n;
    };
    /* The sentence being said, in the words on the card. */
    function light(at) {
      spans.forEach(function (span, i) {
        span.classList.toggle("lc-saying", i === at);
        span.classList.toggle("lc-after", at >= 0 && i > at);
      });
    }

    /* The opening in side: who says it, its sentences, then what to do, a line each. */
    desk.opening = function (side, todo) {
      if (words.length) lesson.playRow(side);
      else C.el(side, "p", "lc-label", o.who);
      var said = C.el(side, "p", "lc-said");
      spans = o.opening.lines.map(function (text) {
        var span = C.el(said, "span", "", text);
        said.appendChild(document.createTextNode(" "));
        return span;
      });
      var steps = C.el(side, "ol", "lc-todo");
      todo.forEach(function (text) { C.el(steps, "li", "", text); });
      soon = C.el(side, "p", "lc-soon", "\u00a0");
    };
    /* The two columns of a stage: the papers, and your turn. */
    desk.sides = function (box) {
      return {left: C.el(box, "div", "lc-left-side"), right: C.el(box, "div", "lc-right-side")};
    };
    /* Something else is drawn: the opening's words are gone. */
    desk.over = function () {
      spans = [];
      soon = null;
    };
    return desk;
  };
  return D;
})();
