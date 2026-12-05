// Memory Stages answer overlay: defines window.omniaOverlay once per page.
//
// Injected by the web injector on both sides, before the per-card statement that calls
// render(payload) or clear(). The payload is built in
// plugins/reviewing/word_mastery/domain/overlay/builder.py (all wording lives there); every string reaches
// the page through textContent, never innerHTML, because it comes from the learner's own fields.
//
// The panel is position:fixed and appended to <body>, outside Anki's #qa, so the card's
// layout never moves; Anki's answer buttons live in a separate webview and cannot be covered.
// While it shows, <body> gets a bottom padding as tall as the panel, so the end of a long
// card can still be scrolled into view above it; clear() gives the padding back.
//
// Turning the card over is asked of Python (omnia:word_mastery:flip:<card_id>), which does it
// only while that card's question is still on screen: a late flip after the learner already
// turned it over, or after the next card came up, does nothing.
(function () {
  if (window.omniaOverlay) {
    return;
  }
  var ID = "omnia-mastery-overlay";
  var STYLE_ID = "omnia-style-word_mastery";
  var PLUGIN = "word_mastery";
  var PADDING_GAP = 16;
  var savedPadding = null;
  // The panel on screen that takes a spoken answer (Omnia's voice input seam): its card and
  // what it does with the answer. Python declared what the panel expects when it drew it, and
  // the "omnia-voice" event carries the answer read against that.
  var spoken = null;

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
    send("omnia:" + PLUGIN + ":flip:" + p.card_id);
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
    spoken = null;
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
      // The card's own typing box asks for this same field: it gets the pick, so its
      // answer side compares what was chosen.
      var typed = document.getElementById("typeans");
      if (typed && p.fill_type_box && chosen >= 0) {
        typed.value = p.options[chosen];
      }
      send("omnia:" + PLUGIN + ":score:" + (right ? 1 : 0) + ":1:" +
           (Date.now() - started) + ":" + p.card_id);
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
    spoken = {
      card: p.card_id,
      answer: function (d) { pick(d.dont_know ? -1 : d.index); }
    };
  }

  function hint(root, p) {
    var row = el("div", "omw-ov__row");
    row.appendChild(el("span", "omw-ov__label", p.labels.hint));
    row.appendChild(el("span", "omw-ov__cue", p.cue));
    var button = el("button", "omw-ov__button", p.labels.show_answer);
    button.type = "button";
    button.addEventListener("click", function () { flip(p); });
    row.appendChild(button);
    root.appendChild(row);
  }

  // A spoken answer, marked by the learner: say the whole answer from the masked hint, show
  // the missing parts, untick the ones not said, Done. Ticked of total is reported as a score;
  // the time is the time to say it, up to "show", not the time spent marking.
  function selfMark(root, p, started) {
    var head = el("div", "omw-ov__row");
    head.appendChild(el("span", "omw-ov__label", p.labels.hint));
    head.appendChild(el("span", "omw-ov__cue omw-ov__masked", p.cue));
    var reveal = el("button", "omw-ov__button", p.labels.show_parts);
    reveal.type = "button";
    head.appendChild(reveal);
    root.appendChild(head);
    reveal.addEventListener("click", function () {
      var elapsed = Date.now() - started;
      root.removeChild(head);
      root.appendChild(el("div", "omw-ov__masked", p.answer));
      mark(root, p, elapsed);
      makeRoom(root);
    });
  }

  function mark(root, p, elapsed) {
    root.appendChild(el("div", "omw-ov__label omw-ov__mark", p.labels.mark));
    var row = el("div", "omw-ov__phrases");
    var toggles = p.phrases.map(function (phrase) {
      var toggle = el("button", "omw-ov__phrase", phrase);
      toggle.type = "button";
      toggle.setAttribute("aria-pressed", "true");
      toggle.addEventListener("click", function () {
        var missed = toggle.classList.toggle("omw-ov__phrase--missed");
        toggle.setAttribute("aria-pressed", missed ? "false" : "true");
      });
      row.appendChild(toggle);
      return toggle;
    });
    var done = el("button", "omw-ov__button omw-ov__done", p.labels.done);
    done.type = "button";
    done.addEventListener("click", function () {
      var ticked = toggles.filter(function (toggle) {
        return !toggle.classList.contains("omw-ov__phrase--missed");
      }).length;
      toggles.forEach(function (toggle) { toggle.disabled = true; });
      done.disabled = true;
      send("omnia:" + PLUGIN + ":score:" + ticked + ":" + toggles.length + ":" +
           elapsed + ":" + p.card_id);
      flipAfter(root, p);
    });
    row.appendChild(done);
    root.appendChild(row);
  }

  // A spoken produce: no box, nothing measured. Say it, then turn the card over.
  function say(root, p) {
    var row = el("div", "omw-ov__row");
    row.appendChild(el("span", "omw-ov__cue omw-ov__say", p.labels.say));
    var button = el("button", "omw-ov__button", p.labels.show_answer);
    button.type = "button";
    button.addEventListener("click", function () { flip(p); });
    row.appendChild(button);
    root.appendChild(row);
  }

  function produce(root, p, started) {
    var row = el("div", "omw-ov__row");
    var input = el("input", "omw-ov__input");
    input.type = "text";
    input.setAttribute("autocomplete", "off");
    input.setAttribute("autocapitalize", "off");
    input.setAttribute("spellcheck", "false");
    input.placeholder = p.labels.placeholder;
    var button = el("button", "omw-ov__button", p.labels.check);
    button.type = "button";
    var busy = false;
    function unlock() {
      busy = false;
      input.readOnly = false;
      button.disabled = false;
    }
    // Enter on an empty box is "I don't know": scored wrong, the answer shown, the card turned.
    function check() {
      if (busy) {
        return;
      }
      busy = true;
      input.readOnly = true;
      button.disabled = true;
      var message = {
        plugin: PLUGIN,
        op: "check",
        data: { typed: input.value, card_id: p.card_id, elapsed_ms: Date.now() - started }
      };
      send("omnia:" + JSON.stringify(message), function (reply) {
        if (!reply || !reply.ok) {
          // Not checked (refused, or no reply): the attempt is not lost, try again.
          unlock();
          return;
        }
        input.classList.add(reply.correct ? "omw-ov__input--right" : "omw-ov__input--wrong");
        result(root, reply.correct, p.labels, reply.answer);
        flipAfter(root, p);
      });
    }
    spoken = {
      card: p.card_id,
      answer: function (d) {
        input.value = d.dont_know ? "" : d.text;
        check();
      }
    };
    input.addEventListener("keydown", function (event) {
      // Keys typed here are the learner's answer, not reviewer shortcuts.
      event.stopPropagation();
      if (event.key === "Enter") {
        event.preventDefault();
        check();
      }
    });
    button.addEventListener("click", check);
    row.appendChild(input);
    row.appendChild(button);
    root.appendChild(row);
    setTimeout(function () { input.focus(); }, 0);
  }

  function render(p) {
    clear();
    var root = el("div", "omw-ov--" + p.panel);
    root.id = ID;
    root.setAttribute("role", "group");
    // p.panel is decided in Python (OverlayQuestion.panel): the page never re-derives it.
    var draw = PANELS[p.panel] || hint;
    draw(root, p, Date.now());
    document.body.appendChild(root);
    makeRoom(root);
  }

  var PANELS = { choice: choice, hint: hint, self_mark: selfMark, type: produce, say: say };

  // A spoken answer reaches the panel it was said to; one not understood is left to the
  // voice that heard it (it says how to answer, and listens again).
  function onVoice(event) {
    var d = event.detail || {};
    if (spoken && d.understood && String(d.card_id) === String(spoken.card)) {
      spoken.answer(d);
    }
  }
  document.addEventListener("omnia-voice", onVoice);

  function remove() {
    clear();
    document.removeEventListener("omnia-voice", onVoice);
    var style = document.getElementById(STYLE_ID);
    if (style && style.parentNode) {
      style.parentNode.removeChild(style);
    }
    delete window.omniaOverlay;
  }

  window.omniaOverlay = { render: render, clear: clear, remove: remove };
})();
