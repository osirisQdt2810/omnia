// Memory Stages answer overlay: defines window.omniaOverlay once per page.
//
// Injected by the web injector on both sides, before the per-card statement that calls
// render(payload) or clear(). The payload is built in
// plugins/reviewing/memory_stage/overlay/builder.py (all wording lives there); every string reaches
// the page through textContent, never innerHTML, because it comes from the learner's own fields.
//
// The panel is position:fixed and appended to <body>, outside Anki's #qa, so the card's
// layout never moves; Anki's answer buttons live in a separate webview and cannot be covered.
// While it shows, <body> gets a bottom padding as tall as the panel, so the end of a long
// card can still be scrolled into view above it; clear() gives the padding back.
//
// Turning the card over is asked of Python (omnia:memory_stage:flip:<card_id>), which does it
// only while that card's question is still on screen: a late flip after the learner already
// turned it over, or after the next card came up, does nothing.
//
// A pick is sent to Python (omnia:memory_stage:pick:<index>:<card_id>:<elapsed_ms>, timed from the
// panel drawn), which checks it against the question it drew and publishes it as a core answer
// event; Memory Stages grades nothing. While the options show, the card's own typing box is
// hidden (the body gets a class); a pick is typed into it, so the back still compares it.
//
// A cue draws the answer's box right in the hint: an input in place of the hint's blank, or at
// the end of the hint line. The card's one box (its own {{type:}} box, or the one Memory Stages
// adds) stays in the page, hidden, and gets every keystroke (its value and an input event), so
// Anki's comparison, Answer Grading and Voice Answer keep reading it; Enter turns the card over
// as Enter in that box does. At a choice and in the type form nothing of this applies.
//
// In Anki's previewer (the settings page's preview, payload.preview) nothing is sent to be
// graded: a pick only shows right or wrong, and turning over is asked of the previewer.
(function () {
  if (window.omniaOverlay) {
    return;
  }
  var ID = "omnia-mastery-overlay";
  var STYLE_ID = "omnia-style-memory_stage";
  var PLUGIN = "memory_stage";
  var PADDING_GAP = 16;
  var HIDE_BOX = "omw-hide-typeans";
  var savedPadding = null;
  // The real box hidden by hand: Anki's previewer sets the body's classes after the card's own
  // scripts run, wiping the body class, so the box carries the hiding itself too.
  var hiddenBox = null;

  function hideBox() {
    document.body.classList.add(HIDE_BOX);
    var real = document.getElementById("typeans");
    if (real && real.style.display !== "none") {
      hiddenBox = { node: real, display: real.style.display };
      real.style.display = "none";
    }
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    node.className = cls;
    if (text) {
      node.textContent = text;
    }
    return node;
  }

  function send(message, callback) {
    // pycmd is missing in some places a card is drawn; nothing to report there.
    if (typeof pycmd === "function") {
      pycmd(message, callback);
    }
  }

  function flip(p) {
    send(p.preview ? "omnia_preview:flip" : "omnia:" + PLUGIN + ":flip:" + p.card_id);
  }

  function flipAfter(root, p) {
    setTimeout(function () {
      if (root.isConnected) {
        flip(p);
      }
    }, p.flip_ms);
  }

  function makeRoom(root) {
    if (savedPadding === null) {
      savedPadding = document.body.style.paddingBottom;
    }
    document.body.style.paddingBottom = (root.offsetHeight + PADDING_GAP) + "px";
  }

  function clear() {
    document.body.classList.remove(HIDE_BOX);
    if (hiddenBox) {
      hiddenBox.node.style.display = hiddenBox.display;
      hiddenBox = null;
    }
    var node = document.getElementById(ID);
    if (node && node.parentNode) {
      node.parentNode.removeChild(node);
    }
    if (savedPadding !== null) {
      document.body.style.paddingBottom = savedPadding;
      savedPadding = null;
    }
  }

  function result(root, right, labels, answer) {
    var line = el("div", "omw-ov__result " + (right ? "omw-ov__result--right" : "omw-ov__result--wrong"));
    line.appendChild(el("span", "omw-ov__verdict", right ? labels.right : labels.wrong));
    if (!right) {
      line.appendChild(el("strong", "omw-ov__answer", answer));
    }
    root.appendChild(line);
    makeRoom(root);
  }

  function choice(root, p, started) {
    // Sentence-long options read better one per line than in two narrow columns.
    var row = el("div", "omw-ov__options" + (p.stack ? " omw-ov__options--stack" : ""));
    var buttons = [];
    var done = false;
    // index: the option picked; -1: none ("I don't know", or nothing said), which is wrong.
    function pick(index) {
      if (done) {
        return;
      }
      done = true;
      // Only a real button: a resolution without an index (null >= 0 is true in JS) is no pick.
      var chosen = typeof index === "number" && index >= 0 && buttons[index] ? index : -1;
      var right = chosen === p.correct;
      buttons[p.correct].classList.add("omw-ov__option--right");
      if (!right && chosen >= 0) {
        buttons[chosen].classList.add("omw-ov__option--wrong");
      }
      buttons.forEach(function (b) { b.disabled = true; });
      result(root, right, p.labels, p.answer);
      // The card's own typing box (hidden) gets the pick, so its back compares what was chosen.
      var typed = document.getElementById("typeans");
      if (typed && p.hide_type_box && chosen >= 0) {
        typed.value = p.options[chosen];
      }
      if (!p.preview) {
        var elapsed = Math.max(0, Date.now() - started);
        send("omnia:" + PLUGIN + ":pick:" + chosen + ":" + p.card_id + ":" + elapsed);
      }
      flipAfter(root, p);
    }
    p.options.forEach(function (option, index) {
      var button = el("button", "omw-ov__option", option);
      button.type = "button";
      button.addEventListener("click", function () { pick(index); });
      buttons.push(button);
      row.appendChild(button);
    });
    root.appendChild(row);
    if (p.hide_type_box) {
      hideBox();
    }
  }

  // The card's real box, as an input inside the hint: each keystroke goes on to the real one.
  function inlineBox(real, p) {
    var input = el("input", "omw-ov__type");
    input.type = "text";
    input.value = real.value || "";
    input.setAttribute("aria-label", p.labels.type_here);
    input.setAttribute("autocomplete", "off");
    // The key that submits may be another than Enter (Typed Answers).
    input.setAttribute("data-omnia-answer-box", "");
    input.addEventListener("input", function () {
      if (real.value !== input.value) {
        real.value = input.value;
        real.dispatchEvent(new Event("input", { bubbles: true }));
      }
    });
    // What fills the real box (Voice Answer) shows here too.
    real.addEventListener("input", function () {
      if (input.value !== real.value) {
        input.value = real.value;
      }
    });
    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter" || ev.key === "NumpadEnter") {
        if (ev.preventDefault) { ev.preventDefault(); }
        // Exactly what Enter in the real box does (Anki's _typeAnsPress): turn over, compare.
        if (p.preview) { flip(p); } else { send("ans"); }
      }
    });
    return input;
  }

  function hint(root, p) {
    var row = el("div", "omw-ov__row");
    row.appendChild(el("span", "omw-ov__label", p.labels.hint));
    var line = el("span", "omw-ov__cue");
    var real = document.getElementById("typeans");
    var input = real ? inlineBox(real, p) : null;
    var blank = /_{2,}/.exec(p.cue);
    if (input && blank) {
      line.appendChild(document.createTextNode(p.cue.slice(0, blank.index)));
      line.appendChild(input);
      line.appendChild(document.createTextNode(p.cue.slice(blank.index + blank[0].length)));
    } else {
      line.appendChild(document.createTextNode(p.cue));
      if (input) { line.appendChild(input); }
    }
    row.appendChild(line);
    var button = el("button", "omw-ov__button", p.labels.show_answer);
    button.type = "button";
    button.addEventListener("click", function () { flip(p); });
    row.appendChild(button);
    root.appendChild(row);
    if (input) {
      hideBox();
      // After Anki's own focus on its box, which this one stands in for.
      setTimeout(function () { input.focus(); }, 0);
    }
  }

  // A typed Level-2 round: its label alone, the card's box asking.
  function badgeOnly() {}

  function render(p) {
    clear();
    var root = el("div", "omw-ov--" + p.panel);
    root.id = ID;
    root.setAttribute("role", "group");
    // A Level-2 round names what it asks ("Synonym") above the panel.
    if (p.badge) {
      root.appendChild(el("div", "omw-ov__badge", p.badge));
    }
    // p.panel is decided in Python (OverlayQuestion.panel): the page never re-derives it.
    var draw = PANELS[p.panel] || hint;
    draw(root, p, Date.now());
    document.body.appendChild(root);
    makeRoom(root);
  }

  var PANELS = { choice: choice, hint: hint, badge: badgeOnly };

  function remove() {
    clear();
    var style = document.getElementById(STYLE_ID);
    if (style && style.parentNode) {
      style.parentNode.removeChild(style);
    }
    delete window.omniaOverlay;
  }

  window.omniaOverlay = { render: render, clear: clear, remove: remove };
})();
