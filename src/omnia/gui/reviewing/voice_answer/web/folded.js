// Voice Answer: the note's item fields folded on the back of a card while it asks for an item
// ("Hide them until moved on"). Self-contained, CSP-safe snippets, one per ``// ===NAME===``
// section; ``plugins/reviewing/voice_answer/listening/moving_on/item_blocks.py`` slices a section
// out and substitutes its ``__PLACEHOLDER__`` tokens with JSON. All wording is Python's.
//
// FOLD runs each time the items step opens its bar (the typing bar, or listening for an item):
// it finds, in #qa, each block the card template marks ``data-omnia-field="<field>"`` for a
// listed field, hides it and puts a small button right before it ("Show <field>"); a click shows
// that block for the rest of the card. Run again, it catches up with the page as it is now: a
// block the template moved gets its button back beside it, a copy or a redrawn block folds too,
// and a button whose block left the page goes. A block shown by a click stays shown; a template
// with no marked block is not touched. UNFOLD shows every block again and takes the buttons away.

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
  Array.prototype.forEach.call(root.querySelectorAll(".omnia-folded-show"), function (button) {
    var block = button._omniaBlock;
    if (!block || !block.isConnected || !block.hasAttribute("data-omnia-folded")) {
      button.parentNode.removeChild(button);
    }
  });
  Array.prototype.forEach.call(root.querySelectorAll("[data-omnia-field]"), function (block) {
    var name = block.getAttribute("data-omnia-field");
    if (!Object.prototype.hasOwnProperty.call(spec.labels, name) ||
        block.hasAttribute("data-omnia-shown")) {
      return;
    }
    block.setAttribute("data-omnia-folded", "");
    var button = block._omniaButton;
    if (!button || !button.isConnected) {
      button = document.createElement("button");
      button.type = "button";
      button.className = "omnia-folded-show";
      button.textContent = spec.labels[name];
      button._omniaBlock = block;
      button.addEventListener("click", function () {
        block.removeAttribute("data-omnia-folded");
        block.setAttribute("data-omnia-shown", "");
        block._omniaButton = null;
        if (button.parentNode) {
          button.parentNode.removeChild(button);
        }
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
  Array.prototype.forEach.call(root.querySelectorAll(".omnia-folded-show"), function (button) {
    button.parentNode.removeChild(button);
  });
  ["data-omnia-folded", "data-omnia-shown"].forEach(function (mark) {
    Array.prototype.forEach.call(root.querySelectorAll("[" + mark + "]"), function (block) {
      block.removeAttribute(mark);
      block._omniaButton = null;
    });
  });
})();
