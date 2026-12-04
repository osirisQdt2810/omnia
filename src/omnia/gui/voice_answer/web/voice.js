// Voice Answer reviewer scripts. Self-contained, CSP-safe snippets, one per ``// ===NAME===``
// section; ``plugins/voice_answer/ui/view.py`` slices a section out and substitutes its
// ``__PLACEHOLDER__`` tokens with JSON. All wording is Python's; none is written here.
//
// Every string reaches the page through ``textContent``: a transcript is whatever the learner
// said, and a model answer is note content.
//
// BUTTON draws the 🎤 button in a corner of the card (``core/reviewer/corner.py`` places it by its
// omnia-voice-at-<corner> class). In Anki's bottom bar the button is the bar's own, and BUTTON
// and STATE are never sent.

// ===BUTTON===
(function (show, corner) {
  var ID = "omnia-voice-btn";
  var btn = document.getElementById(ID);
  if (!btn) {
    btn = document.createElement("button");
    btn.id = ID;
    btn.type = "button";
    var icon = document.createElement("span");
    icon.className = "omnia-voice-icon";
    icon.textContent = "🎤";
    var text = document.createElement("span");
    text.className = "omnia-voice-text";
    btn.appendChild(icon);
    btn.appendChild(text);
    btn.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      btn.blur();
      pycmd("omnia:voice_answer:toggle");
    });
    document.body.appendChild(btn);
  }
  btn.className = btn.className.replace(/\bomnia-voice-at--[a-z_]+\b/g, "").trim();
  btn.classList.add("omnia-voice-at--" + corner);
  btn.classList.toggle("omnia-voice--hidden", !show);
})(__SHOW__, __CORNER__);

// ===STATE===
(function (state) {
  var btn = document.getElementById("omnia-voice-btn");
  if (!btn) {
    return;
  }
  btn.className = btn.className.replace(/\bomnia-voice--(idle|recording|transcribing|error)\b/g, "").trim();
  btn.classList.add("omnia-voice--" + state.phase);
  btn.title = state.title || "";
  var text = btn.querySelector(".omnia-voice-text");
  if (text) {
    text.textContent = state.text || "";
  }
})(__STATE__);

// ===FILL===
(function (text, submit) {
  var box = document.getElementById("typeans");
  if (!box) {
    pycmd("omnia:voice_answer:no_box");
    return;
  }
  box.value = text;
  box.dispatchEvent(new Event("input", { bubbles: true }));
  if (submit) {
    // Exactly what Enter in the box does (``_typeAnsPress``): Anki reads the box, flips the
    // card and compares — so Typing Accuracy grades this as a typed answer.
    pycmd("ans");
  } else {
    box.focus();
  }
})(__TEXT__, __SUBMIT__);

// ===RENDER===
(function (payload) {
  // The contract a card template reads (keys are append-only, ADR-026): the latest result
  // is ``window.omniaVoice``, and an ``omnia:voice`` event carries it. A template that draws
  // the result itself calls ``event.preventDefault()`` and Omnia's panel stays away.
  window.omniaVoice = payload;
  var event = new CustomEvent("omnia:voice", { detail: payload, cancelable: true });
  var drawOwn = document.dispatchEvent(event);
  var ID = "omnia-voice-panel";
  var old = document.getElementById(ID);
  if (old) {
    old.parentNode.removeChild(old);
  }
  if (!drawOwn) {
    return;
  }
  var host = document.getElementById("qa") || document.body;
  var panel = document.createElement("div");
  panel.id = ID;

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

  var labels = payload.labels || {};
  add(panel, "div", "omnia-voice-label", labels.heard);
  add(panel, "div", "omnia-voice-heard", "“" + payload.transcript + "”");
  var cov = payload.coverage;
  if (cov) {
    add(panel, "div", "omnia-voice-score", cov.summary);
    if (cov.phrases && cov.phrases.length) {
      var list = add(panel, "ul", "", "");
      cov.phrases.forEach(function (p) {
        var label = p.phrase + (p.how === "meaning" ? " " + labels.paraphrased : "");
        add(list, "li", p.covered ? "omnia-voice-hit" : "omnia-voice-miss", label);
      });
    }
    if (cov.similarity !== null && cov.similarity !== undefined) {
      add(panel, "div", "omnia-voice-note",
        labels.similarity + " " + Math.round(cov.similarity * 100) + "%");
    }
    var fb = cov.feedback;
    if (fb) {
      add(panel, "div", "omnia-voice-label", labels.feedback);
      var points = add(panel, "ul", "", "");
      (fb.covered || []).forEach(function (phrase) { add(points, "li", "omnia-voice-hit", phrase); });
      (fb.missed || []).forEach(function (phrase) { add(points, "li", "omnia-voice-miss", phrase); });
      if (fb.suggestion) {
        add(panel, "div", "", "→ " + fb.suggestion);
      }
    }
  }
  (payload.notes || []).forEach(function (note) {
    add(panel, "div", "omnia-voice-note", note);
  });
  (payload.pending || []).forEach(function (tier) {
    add(panel, "div", "omnia-voice-note", labels["pending_" + tier]);
  });
  host.appendChild(panel);
})(__PAYLOAD__);

// ===REMOVE===
(function () {
  ["omnia-voice-btn", "omnia-voice-panel"].forEach(function (id) {
    var node = document.getElementById(id);
    if (node) {
      node.parentNode.removeChild(node);
    }
  });
  delete window.omniaVoice;
})();
