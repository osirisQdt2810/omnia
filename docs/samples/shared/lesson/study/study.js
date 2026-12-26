/* What is read over a lesson card: how to study this exercise, behind the small (i) beside the
   title, and whatever else a card opens large (a figure). Written in
   docs/samples/shared/lesson/study/study.js: edit it there. The words of the (i) are the
   template's own, in a hidden element #lc-how: sections of a heading (h2) and a short list. While
   something is open nothing plays, is timed or listens (LessonCard's reading), and Esc, Enter, a
   tap beside it or its button closes it, and only it: the learner goes on typing where they were.
   A button that opens something has the class lc-opener. */
window.LessonStudy = (function () {
  var C = window.LessonCard, S = {};
  /* Open over the card what fill(box) draws; label: what it is; cls: a look of its own; closed():
     told once it is shut. False: something is open already. */
  S.show = function (lesson, root, label, cls, fill, closed) {
    if (!lesson || lesson.over) return false;
    var veil = C.el(root, "div", "lc-veil"), box = C.el(veil, "div", "lc-how" + (cls ? " " + cls : ""));
    function shut() {
      if (!veil) return;
      root.removeChild(veil);
      veil = null;
      lesson.over = null;
      if (closed) closed();
      lesson.reading(false);
      lesson.refocus();
    }
    veil.addEventListener("click", function (ev) { if (ev.target === veil) shut(); });
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-label", label);
    fill(C.el(box, "div", "lc-how-words"));
    var close = C.button(box, "lc-go", "Close", shut);
    lesson.over = shut;
    lesson.reading(true);
    close.focus({preventScroll: true});
    return true;
  };
  S.attach = function (lesson, root) {
    var words = document.getElementById("lc-how"), title = root.querySelector("h1"), says = "How to study this";
    if (!words || !title || !lesson) return;
    var button = C.button(title, "lc-info lc-opener", "i", function () {
      var open = S.show(lesson, root, says, "", function (box) { box.innerHTML = words.innerHTML; },
        function () { button.setAttribute("aria-expanded", "false"); });
      if (open) button.setAttribute("aria-expanded", "true");
    });
    button.setAttribute("aria-label", says);
    button.title = says;
    button.setAttribute("aria-expanded", "false");
  };
  return S;
})();
