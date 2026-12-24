// Voice Answer: the note's item fields folded on the back of a card while it asks for an item
// ("Hide"). Self-contained, CSP-safe snippets, one per ``// ===NAME===``
// section; ``plugins/reviewing/voice_answer/listening/moving_on/item_blocks.py`` slices a section
// out and substitutes its ``__PLACEHOLDER__`` tokens with JSON. All wording is Python's.
//
// FOLD runs each time the items step opens its bar (the typing bar, or listening for an item):
// it finds, in #qa, each block the card template marks ``data-omnia-field="<field>"`` for a
// listed field, hides it and puts a small button right before it ("Show <field>"). Whatever else
// gives the field away, marked ``data-omnia-field-also="<field>"`` (a follower), is hidden with
// it, with no button of its own, whether or not the page has a block of that field. A click
// shows every block and follower of that field for the rest of the card. Run again, it catches
// up with the page as it is now: a block the template moved gets its button back beside it, a
// copy or a redrawn block folds too (unless its field was shown by a click), and a button whose
// block left the page goes. A template with no mark is not touched. UNFOLD shows everything
// again and takes the buttons away.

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
  function drop(button) {
    if (button.parentNode) {
      button.parentNode.removeChild(button);
    }
  }
  // Hidden while it is a listed field's block or follower, and no field of its was shown.
  function fold(node) {
    var block = node.getAttribute("data-omnia-field");
    var also = node.getAttribute("data-omnia-field-also");
    if ((has(spec.labels, block) || has(spec.labels, also)) &&
        !has(shown, block) && !has(shown, also)) {
      node.setAttribute("data-omnia-folded", "");
    } else {
      node.removeAttribute("data-omnia-folded");
    }
  }
  function draw() {
    each("[data-omnia-field]", fold);
    each("[data-omnia-field-also]", fold);
    each(".omnia-folded-show", function (button) {
      var block = button._omniaBlock;
      if (!block || !block.isConnected || !block.hasAttribute("data-omnia-folded")) {
        drop(button);
      }
    });
  }
  draw();
  each("[data-omnia-field]", function (block) {
    var name = block.getAttribute("data-omnia-field");
    if (!has(spec.labels, name) || !block.hasAttribute("data-omnia-folded")) {
      return;
    }
    var button = block._omniaButton;
    if (!button || !button.isConnected) {
      button = document.createElement("button");
      button.type = "button";
      button.className = "omnia-folded-show";
      button.textContent = spec.labels[name];
      button._omniaBlock = block;
      button.addEventListener("click", function () {
        shown[name] = true;
        draw();
      });
      block._omniaButton = button;
    }
    if (button.parentNode !== block.parentNode || button.nextSibling !== block) {
      block.parentNode.insertBefore(button, block);
    }
  });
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
    node._omniaButton = null;
  });
})();
