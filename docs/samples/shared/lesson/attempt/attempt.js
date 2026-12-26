/* What a lesson card keeps of each attempt, so that nothing the learner wrote is lost: its marks,
   what stands in each box, and where they are. Written in
   docs/samples/shared/lesson/attempt/attempt.js: edit it there; it comes before LessonCard.
   Anki may draw a card again at any moment (a note is added or edited), and leaving for the deck
   list closes it. Kept in the page and in its session storage, for the last few cards; an attempt
   is over once its back was drawn, or the card shows again (another showing).
   open(o) gives the attempt to go on with. o: key (whose it is), showing (the card and its review
   count, "" where nobody says them), ideas [{label}], print (what they ask), back.
     kept.again: "" a new one, "same" gone on with, "edited" the note asks other things now: only
     what was written is carried over, to the ideas of the same name.
   save(kept) keeps it as it is now.
   auto(on) is the page's own Auto, kept on this device; off until it is switched on. */
window.LessonAttempt = (function () {
  var STORE = "omnia-lesson", MOST = 6, A = {};

  /* The attempts kept, the last one last. */
  function all() {
    var list = window.__lessonAttempts;
    if (!list) {
      try { list = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (e) { list = null; }
    }
    return window.__lessonAttempts = Array.isArray(list) ? list : [];
  }
  A.save = function (kept) {
    var list = all().filter(function (one) { return one.key !== kept.key; }).concat(kept).slice(-MOST);
    window.__lessonAttempts = list;
    try { window.sessionStorage.setItem(STORE, JSON.stringify(list)); } catch (e) { /* none */ }
  };
  A.auto = function (on) {
    try {
      if (on !== undefined) window.localStorage.setItem(STORE + "-auto", on ? "1" : "");
      return window.localStorage.getItem(STORE + "-auto") === "1";
    } catch (e) { return !!on; }
  };
  /* What the learner wrote for each idea of kept: handed in, or still in its box. */
  function written(kept, ideas) {
    var found = {};
    ideas.forEach(function (idea, i) {
      var was = (kept.labels || []).indexOf(idea.label), m = (kept.marks || [])[was] || {};
      var text = was < 0 ? "" : (kept.typed || {})[was] || (typeof m.option === "number" ? "" : m.text);
      if (text) found[i] = text;
    });
    return found;
  }
  /* A short sign of a text: the same text, the same sign. */
  A.sign = function (text) {
    for (var i = 0, n = 5381; i < text.length; i++) n = (n * 33 ^ text.charCodeAt(i)) >>> 0;
    return n;
  };
  A.open = function (o) {
    var kept = all().filter(function (one) { return one.key === o.key; })[0], fits = kept && (kept.marks || []).length === o.ideas.length;
    if (o.back && fits) {
      kept.over = true;
      A.save(kept);
      return kept;
    }
    var other = !kept || o.back || kept.over || kept.showing && o.showing && kept.showing !== o.showing;
    if (!other && fits && kept.print === o.print) {
      kept.again = "same";
      return kept;
    }
    var typed = other ? {} : written(kept, o.ideas);
    return {key: o.key, showing: o.showing, print: o.print, labels: o.ideas.map(function (idea) { return idea.label; }),
      seed: Date.now() % 1000003, line: "", heard: {}, kept: other ? {} : kept.kept || {}, typed: typed, at: 0, asked: -1, begun: Object.keys(typed).length > 0,
      marks: o.ideas.map(function () { return null; }), again: other || !Object.keys(typed).length ? "" : "edited"};
  };
  return A;
})();
