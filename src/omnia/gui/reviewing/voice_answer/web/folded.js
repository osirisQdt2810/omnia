// Voice Answer: the note's item fields folded on the back of a card while it waits for an item
// ("Hide them until moved on"). Self-contained, CSP-safe snippets, one per ``// ===NAME===``
// section; ``plugins/reviewing/voice_answer/listening/moving_on/item_blocks.py`` slices a section
// out and substitutes its ``__PLACEHOLDER__`` tokens with JSON. All wording is Python's.
//
// FOLD finds, in #qa, each block the card template marks ``data-omnia-field="<field>"`` for a
// listed field, hides it and puts a small button before it ("Show <field>"); a click shows that
// block again. A block already folded is left as it is; a template with no marked block is not
// touched. UNFOLD shows every folded block again and takes the buttons away.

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
  var blocks = root.querySelectorAll("[data-omnia-field]");
  Array.prototype.forEach.call(blocks, function (block) {
    var name = block.getAttribute("data-omnia-field");
    if (!Object.prototype.hasOwnProperty.call(spec.labels, name) ||
        block.hasAttribute("data-omnia-folded")) {
      return;
    }
    block.setAttribute("data-omnia-folded", "");
    var button = document.createElement("button");
    button.type = "button";
    button.className = "omnia-folded-show";
    button.textContent = spec.labels[name];
    button.addEventListener("click", function () {
      block.removeAttribute("data-omnia-folded");
      if (button.parentNode) {
        button.parentNode.removeChild(button);
      }
    });
    block.parentNode.insertBefore(button, block);
  });
})(__SPEC__);

// ===UNFOLD===
(function () {
  var root = document.getElementById("qa") || document.body;
  Array.prototype.forEach.call(root.querySelectorAll(".omnia-folded-show"), function (button) {
    button.parentNode.removeChild(button);
  });
  Array.prototype.forEach.call(root.querySelectorAll("[data-omnia-folded]"), function (block) {
    block.removeAttribute("data-omnia-folded");
  });
})();
