/* The figure of a task: as wide as its sheet, and large over the card when it is pressed (Esc
   closes only that). Written in docs/samples/shared/lesson/writing/figure.js: edit it there; it
   comes after LessonStudy, which opens things over the card, and before WritingLesson. */
window.LessonFigure = (function () {
  var C = window.LessonCard;
  /* Its own size, in its own units: small letters need the room the figure was drawn in. */
  function drawn(picture) {
    var box = String(picture.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
    return box.length === 4 && box[2] > 0 ? [box[2], box[3]] : [picture.naturalWidth || 0, picture.naturalHeight || 0];
  }
  /* Large: all of it at once where it fits, and never smaller than a quarter over its own size;
     what does not fit is scrolled to. */
  function large(box) {
    box.querySelectorAll("svg, img").forEach(function (picture) {
      var size = drawn(picture);
      if (!size[0] || !size[1]) return;
      var fits = Math.min((box.clientWidth - 40) / size[0], (window.innerHeight - 170) / size[1]);
      picture.style.width = Math.round(size[0] * Math.max(1.25, fits)) + "px";
    });
  }
  return {
    /* node (the note's figure, or null) ready to stand on a sheet; o: root, lesson(). */
    of: function (node, o) {
      if (!node) return null;
      var figure = node.innerHTML;
      function open() {
        window.LessonStudy.show(o.lesson(), o.root, "The figure, larger", "lc-large", function (box) {
          C.el(box, "div", "lc-figure").innerHTML = figure;
          setTimeout(function () { large(box); }, 0);
        });
      }
      node.classList.add("tappable");
      node.addEventListener("click", open);
      C.button(node, "lc-larger lc-opener", "Larger", open);
      return node;
    }
  };
})();
