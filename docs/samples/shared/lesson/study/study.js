/* The small (i) beside a lesson card's title: how to study this exercise. Written in
   docs/samples/shared/lesson/study/study.js: edit it there. The words are the template's own, in
   a hidden element #lc-how: sections of a heading (h2) and a short list. It opens over the card;
   while it is open nothing plays, is timed or listens (LessonCard's reading), and Esc, Enter, a
   tap beside it or its button closes it. */
window.LessonStudy = (function () {
  var C = window.LessonCard;
  return {
    attach: function (lesson, root) {
      var words = document.getElementById("lc-how"), title = root.querySelector("h1");
      if (!words || !title || !lesson) return;
      var button = C.button(title, "lc-info", "i", open), veil = null;
      button.setAttribute("aria-label", "How to study this");
      button.title = "How to study this";
      button.setAttribute("aria-expanded", "false");
      function open() {
        if (veil) return;
        veil = C.el(root, "div", "lc-veil");
        veil.addEventListener("click", function (ev) { if (ev.target === veil) shut(); });
        var box = C.el(veil, "div", "lc-how");
        box.setAttribute("role", "dialog");
        box.setAttribute("aria-modal", "true");
        box.setAttribute("aria-label", "How to study this");
        C.el(box, "div", "lc-how-words").innerHTML = words.innerHTML;
        var close = C.button(box, "lc-go", "Close", shut);
        button.setAttribute("aria-expanded", "true");
        lesson.over = shut;
        lesson.reading(true);
        close.focus({preventScroll: true});
      }
      function shut() {
        if (!veil) return;
        root.removeChild(veil);
        veil = null;
        lesson.over = null;
        button.setAttribute("aria-expanded", "false");
        lesson.reading(false);
      }
    }
  };
})();
