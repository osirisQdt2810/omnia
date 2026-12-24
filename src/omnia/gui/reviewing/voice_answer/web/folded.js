// Voice Answer: the note's item fields folded on the back of a card while it asks for an item
// ("Hide"). Self-contained, CSP-safe snippets, one per ``// ===NAME===``
// section; ``plugins/reviewing/voice_answer/listening/moving_on/item_blocks.py`` slices a section
// out and substitutes its ``__PLACEHOLDER__`` tokens with JSON. All wording is Python's.
//
// FOLD runs each time the items step opens its bar (the typing bar, or listening for an item):
// it hides, in #qa, each block the card template marks ``data-omnia-field="<field>"`` for a
// listed field and puts a small button right before it ("Show <field>"). Whatever else hides
// with the field is marked ``data-omnia-field-also="<field>:<field>"`` (a follower): it has no
// button, and is hidden while any listed field it names still is. Only when the page has no
// block of a field does its first follower carry the button. A click shows that field's blocks
// and followers for the rest of the card. Run again, it catches up with the page as it is now:
// a block the template moved gets its button back beside it, a copy or a redrawn block folds
// too (unless its field was shown by a click), and a button with no block left goes. UNFOLD
// shows everything again and takes the buttons away.

// ===FOLD===
(function (spec) {
  var STYLE = "omnia-folded-css";
  if (!document.getElementById(STYLE)) {
    var style = document.createElement("style");
    style.id = STYLE;
    style.textContent = spec.css;
    (document.head || document.body).appendChild(style);
  }
  var root = document.getElementById("qa") || document.body;
  // The fields a click showed, until UNFOLD.
  var shown = root._omniaShown = root._omniaShown || {};
  function has(names, name) {
    return name !== null && Object.prototype.hasOwnProperty.call(names, name);
  }
  function each(selector, run) {
    Array.prototype.forEach.call(root.querySelectorAll(selector), run);
  }
  // The listed fields a block hides with: its own alone, else those it follows.
  function fields(node) {
    var own = node.getAttribute("data-omnia-field");
    var also = node.getAttribute("data-omnia-field-also") || "";
    return (own ? [own] : also.split(":")).filter(function (name) {
      return has(spec.labels, name);
    });
  }
  function hidden(name) {
    return !has(shown, name);
  }
  // The blocks a hidden field's button stands before: its own, else its first follower.
  function hosts(name) {
    var own = [];
    var also = [];
    each("[data-omnia-field], [data-omnia-field-also]", function (node) {
      if (fields(node).indexOf(name) >= 0) {
        (node.getAttribute("data-omnia-field") ? own : also).push(node);
      }
    });
    return own.length ? own : also.slice(0, 1);
  }
  function button(name, block) {
    var made = block._omniaButtons = block._omniaButtons || {};
    if (!has(made, name)) {
      made[name] = document.createElement("button");
      made[name].type = "button";
      made[name].className = "omnia-folded-show";
      made[name].textContent = spec.labels[name];
      made[name].addEventListener("click", function () {
        shown[name] = true;
        draw();
      });
    }
    return made[name];
  }
  // Whether a button stands before its block, with nothing but other buttons between.
  function placed(one, block) {
    var next = one.nextSibling;
    while (next && next !== block && next.className === "omnia-folded-show") {
      next = next.nextSibling;
    }
    return !!next && next === block;
  }
  function draw() {
    each("[data-omnia-field], [data-omnia-field-also]", function (node) {
      if (fields(node).some(hidden)) {
        node.setAttribute("data-omnia-folded", "");
      } else {
        node.removeAttribute("data-omnia-folded");
      }
    });
    var kept = [];
    Object.keys(spec.labels).filter(hidden).forEach(function (name) {
      hosts(name).forEach(function (block) {
        var one = button(name, block);
        kept.push(one);
        if (!placed(one, block)) {
          block.parentNode.insertBefore(one, block);
        }
      });
    });
    each(".omnia-folded-show", function (one) {
      if (kept.indexOf(one) < 0) {
        one.parentNode.removeChild(one);
      }
    });
  }
  draw();
})(__SPEC__);

// ===UNFOLD===
(function () {
  var root = document.getElementById("qa") || document.body;
  root._omniaShown = null;
  Array.prototype.forEach.call(root.querySelectorAll(".omnia-folded-show"), function (button) {
    button.parentNode.removeChild(button);
  });
  Array.prototype.forEach.call(root.querySelectorAll("[data-omnia-folded]"), function (node) {
    node.removeAttribute("data-omnia-folded");
    node._omniaButtons = null;
  });
})();
