/* A figure, or code, on a lesson card: as wide as its place, and large over the card when it is
   pressed (Esc closes only that). Written in docs/samples/shared/lesson/figure/figure.js: edit it
   there; it comes after LessonStudy, which opens things over the card, and before the skill's own
   drawing. o: root, lesson(). */
window.LessonFigure = (function () {
  var C = window.LessonCard;
  /* Its own size, in its own units: small letters need the room the figure was drawn in. */
  function drawn(picture) {
    var box = String(picture.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
    return box.length === 4 && box[2] > 0 ? [box[2], box[3]] : [picture.naturalWidth || 0, picture.naturalHeight || 0];
  }
  /* Large: all of it at once where it can be read so, else scrolled to. A drawing is never smaller
     than a quarter over its own size; a picture file is made for a sharp screen, so two thirds of
     its own is enough. */
  function large(box) {
    box.querySelectorAll("svg, img").forEach(function (picture) {
      var size = drawn(picture);
      if (!size[0] || !size[1]) return;
      var fits = Math.min((box.clientWidth - 40) / size[0], (window.innerHeight - 170) / size[1]);
      picture.style.width = Math.round(size[0] * Math.max(picture.tagName.toLowerCase() === "svg" ? 1.25 : 0.65, Math.min(fits, 2))) + "px";
    });
  }
  return {
    /* The note's pictures in parent: those of node (a field that holds some) which the text says,
       by their place there ("1, 2"). o as of()'s; cls: a class for each; above(parent): what
       stands over one. */
    pictures: function (parent, node, says, o) {
      var all = node ? node.querySelectorAll("img, svg") : [];
      (String(says || "").match(/\d+/g) || []).map(Number).forEach(function (n) {
        var one = all[n - 1];
        if (!one) {
          C.el(parent, "p", "lc-small", "Figure " + n + " is not in the Figures field.");
          return;
        }
        if (o.above) o.above(parent);
        var box = C.el(parent, "div", "lc-figure" + (o.cls ? " " + o.cls : ""));
        if (one.tagName.toLowerCase() === "svg") box.innerHTML = one.outerHTML;
        else {
          var img = C.el(box, "img");
          ["src", "alt"].forEach(function (name) { img.setAttribute(name, one.getAttribute(name) || ""); });
        }
        window.LessonFigure.of(box, o);
      });
    },
    /* node (what holds the note's figure, or null) ready to stand on the card. */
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
    },
    /* pre (code already on the card): with lines longer than its place, a button under it opens
       all of it, its long lines wrapped. */
    code: function (pre, o) {
      var button = C.button(pre.parentNode, "lc-larger lc-opener lc-hide", "Larger", function () {
        window.LessonStudy.show(o.lesson(), o.root, "The code, larger", "lc-large", function (box) {
          C.el(box, "pre", pre.className).innerHTML = pre.innerHTML;
        });
      });
      setTimeout(function () { button.classList.toggle("lc-hide", !(pre.scrollWidth > pre.clientWidth + 2)); }, 0);
      return button;
    }
  };
})();
