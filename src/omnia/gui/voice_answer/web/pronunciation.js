// Voice Answer's Pronunciation check, in the reviewer. Self-contained, CSP-safe snippets, one
// per ``// ===NAME===`` section; ``plugins/reviewing/voice_answer/ui/pronunciation_view.py`` slices a
// section out and substitutes its ``__PLACEHOLDER__`` tokens with JSON. All wording is
// Python's; none is written here. RENDER carries the shared word drawing and model picker
// (``gui/web/speech-words.js``, ``gui/web/model-source.js``) in place of ``/*__WORDS__*/``.
//
// Everything sits in one box, ``#omnia-pron``, at the end of the card (inside #qa, so the next
// card's render removes it): the button that opens the check, then the panel. Diagnostic only:
// nothing here answers or grades the card.

// ===BUTTON===
(function (labels) {
  var host = document.getElementById("qa") || document.body;
  var box = document.getElementById("omnia-pron");
  if (!box) {
    box = document.createElement("div");
    box.id = "omnia-pron";
    host.appendChild(box);
  }
  var old = document.getElementById("omnia-pron-panel");
  if (old) {
    old.parentNode.removeChild(old);
  }
  var btn = document.getElementById("omnia-pron-open");
  if (!btn) {
    btn = document.createElement("button");
    btn.id = "omnia-pron-open";
    btn.type = "button";
    btn.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      btn.blur();
      pycmd("omnia:voice_answer:pron_open");
    });
    box.appendChild(btn);
  }
  btn.textContent = labels.open;
  btn.title = labels.open_title;
})(__LABELS__);

// ===RENDER===
(function (payload) {
  /*__WORDS__*/
  var labels = payload.labels || {};
  var host = document.getElementById("qa") || document.body;
  var box = document.getElementById("omnia-pron");
  if (!box) {
    box = document.createElement("div");
    box.id = "omnia-pron";
    host.appendChild(box);
  }
  var old = document.getElementById("omnia-pron-panel");
  if (old) {
    old.parentNode.removeChild(old);
  }
  var panel = document.createElement("div");
  panel.id = "omnia-pron-panel";
  panel.setAttribute("role", "region");
  panel.setAttribute("aria-label", labels.title || "");

  function send(op, data) {
    pycmd("omnia:" + JSON.stringify({plugin: "voice_answer", op: op, data: data || {}}));
  }

  // The re-check picker asks an endpoint for its speech models through this
  // (gui/web/model-source.js); Python answers with omniaModelSourceLoaded(token, payload).
  window.omniaModelLoader = function (request) {
    send("pron_models", request);
  };

  function add(parent, tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) {
      node.className = cls;
    }
    if (text) {
      node.textContent = text;
    }
    parent.appendChild(node);
    return node;
  }

  function button(parent, text, title, onClick, disabled) {
    var node = add(parent, "button", "omnia-pron-btn", text);
    node.type = "button";
    node.title = title || "";
    node.disabled = !!disabled;
    node.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      node.blur();
      onClick();
    });
    return node;
  }

  function say(text) {
    send("pron_say", {text: text});
  }

  var busy = !!payload.busy;
  var head = add(panel, "div", "omnia-pron-head", "");
  add(head, "span", "omnia-pron-title", labels.title);
  button(head, "✕", labels.close, function () { send("pron_close"); });
  add(panel, "div", "omnia-pron-note", labels.diagnostic);

  var actions = add(panel, "div", "omnia-pron-row", "");
  button(actions, labels.replay, labels.replay, function () { send("pron_play"); });
  if (payload.expected) {
    button(actions, labels.hear_expected, labels.hear_expected, function () {
      say(payload.expected.text);
    });
  }
  if (payload.status) {
    add(panel, "div", "omnia-pron-status", payload.status).setAttribute("role", "status");
  }
  if (payload.error) {
    add(panel, "div", "omnia-pron-error", payload.error).setAttribute("role", "alert");
  }

  if (payload.heard) {
    add(panel, "div", "omnia-pron-label", payload.heard.title);
    var line = add(panel, "div", "omnia-pron-words", "");
    line.appendChild(omniaSpeechWords(payload.heard.words, labels));
    panel.appendChild(omniaSpeechLegend(payload.legend, labels));
    add(panel, "div", "omnia-pron-note", payload.heard.meta);
  }

  if (payload.expected && payload.expected.rows) {
    add(panel, "div", "omnia-pron-label", labels.expected_title);
    add(panel, "div", "omnia-pron-score", payload.expected.score);
    panel.appendChild(omniaSpeechAlignment(payload.expected.rows, labels, say, labels.say));
  } else if (payload.heard && !payload.expected) {
    add(panel, "div", "omnia-pron-note", labels.no_expected);
  }

  if (payload.verdicts && payload.verdicts.length) {
    add(panel, "div", "omnia-pron-label", labels.verdicts_title);
    var list = add(panel, "ul", "omnia-pron-verdicts", "");
    payload.verdicts.forEach(function (verdict) {
      var item = add(list, "li", "omnia-pron-verdict omnia-pron-verdict--" + verdict.kind, "");
      add(item, "span", "", verdict.line);
      button(item, "🔊", labels.say, function () { say(verdict.word); });
    });
  } else if (payload.expected && payload.expected.rows) {
    add(panel, "div", "omnia-pron-note", labels.all_heard);
  }

  var recheck = payload.recheck;
  if (recheck && payload.heard) {
    add(panel, "div", "omnia-pron-label", labels.recheck);
    var row = add(panel, "div", "omnia-pron-row", "");
    // The shared two-source picker: Builtin sizes, or a Remote endpoint and its model.
    var picker = omniaModelSource(recheck.sources, recheck.selected, recheck.labels || {});
    row.appendChild(picker.element);
    button(row, labels.recheck_go, labels.recheck_go, function () {
      send("pron_recheck", picker.value());
    }, busy);
    if (recheck.words) {
      add(panel, "div", "omnia-pron-label", recheck.title);
      panel.appendChild(omniaSpeechWords(recheck.words, labels));
      if (recheck.rows) {
        panel.appendChild(omniaSpeechAlignment(recheck.rows, labels, null, ""));
      }
      add(panel, "div", "omnia-pron-note", recheck.meta);
    }
  }

  if (payload.can_probe && payload.heard) {
    var probeRow = add(panel, "div", "omnia-pron-row", "");
    button(probeRow, labels.probe, labels.probe_help, function () { send("pron_probe"); }, busy);
    add(probeRow, "span", "omnia-pron-note", labels.probe_help);
    if (payload.probe) {
      add(panel, "div", "omnia-pron-label", labels.probe_heard);
      panel.appendChild(omniaSpeechWords(payload.probe.words, labels));
    }
  }
  box.appendChild(panel);
})(__PAYLOAD__);

// ===CLOSE===
(function () {
  var panel = document.getElementById("omnia-pron-panel");
  if (panel) {
    panel.parentNode.removeChild(panel);
  }
})();

// ===REMOVE===
(function () {
  var box = document.getElementById("omnia-pron");
  if (box) {
    box.parentNode.removeChild(box);
  }
})();
