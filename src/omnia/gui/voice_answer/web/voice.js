// Voice Answer reviewer scripts. Self-contained, CSP-safe snippets, one per ``// ===NAME===``
// section; ``plugins/reviewing/voice_answer/ui/view.py`` slices a section out and substitutes its
// ``__PLACEHOLDER__`` tokens with JSON. All wording is Python's; none is written here.
//
// Every string reaches the page through ``textContent``: a transcript is whatever the learner
// said, and a model answer is note content.
//
// BUTTON draws the 🎤 button in a corner of the card (``core/reviewer/placement/corner.py`` places it by its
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
  btn.className = btn.className
    .replace(/\bomnia-voice--(idle|waiting|listening|recording|transcribing|error|no_answer)\b/g, "")
    .trim();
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
  if (payload.transcript) {
    add(panel, "div", "omnia-voice-heard", "“" + payload.transcript + "”");
  } else {
    // A hands-free listen that heard nothing in time: an empty answer, said so.
    add(panel, "div", "omnia-voice-heard omnia-voice-empty", labels.no_answer);
  }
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
  // Before the Pronunciation check's box, when it is drawn: the panel is what it checks.
  host.insertBefore(panel, document.getElementById("omnia-pron"));
})(__PAYLOAD__);

// ===WATCH===
(function () {
  // Hands-free listening is stopped from the card itself: Esc cancels it, and answering the
  // card another way (pressing one of its buttons or boxes, typing into a box) takes over from
  // it. Python acts on these only while a hands-free take is open. The 🎤 button's own presses
  // are the button's, never a takeover, and so are those in the Pronunciation check's box.
  // Installed once per page; REMOVE takes it away.
  if (window.__omniaVoiceWatch) {
    return;
  }
  var ROLES = ["button", "radio", "option", "checkbox", "switch"];
  var TAGS = ["BUTTON", "INPUT", "SELECT", "TEXTAREA", "A", "LABEL"]; // i18n: keep

  function send(op) {
    if (typeof pycmd === "function") {
      pycmd("omnia:voice_answer:" + op);
    }
  }

  function answers(node) {
    for (; node && node !== document.body; node = node.parentNode) {
      if (node.id === "omnia-voice-btn" || node.id === "omnia-pron") {
        return false;
      }
      var role = node.getAttribute ? node.getAttribute("role") : null;
      if (TAGS.indexOf(node.tagName) >= 0 || ROLES.indexOf(role) >= 0) {
        return true;
      }
    }
    return false;
  }

  function typing(node) {
    return !!node && (node.tagName === "INPUT" || node.tagName === "TEXTAREA" ||
      node.isContentEditable === true);
  }

  var watch = window.__omniaVoiceWatch = {
    key: function (event) {
      if (event.key === "Escape") {
        send("cancel");
      } else if (typing(event.target) && !event.target.__omniaVoiceTyped) {
        // Once per box: the first key says the learner is typing, the rest say nothing new.
        event.target.__omniaVoiceTyped = true;
        send("interact");
      }
    },
    press: function (event) {
      if (answers(event.target)) {
        send("interact");
      }
    },
  };
  document.addEventListener("keydown", watch.key, true);
  document.addEventListener("pointerdown", watch.press, true);
})();

// ===REMOVE===
(function () {
  ["omnia-voice-btn", "omnia-voice-panel"].forEach(function (id) {
    var node = document.getElementById(id);
    if (node) {
      node.parentNode.removeChild(node);
    }
  });
  delete window.omniaVoice;
  var watch = window.__omniaVoiceWatch;
  if (watch) {
    document.removeEventListener("keydown", watch.key, true);
    document.removeEventListener("pointerdown", watch.press, true);
    delete window.__omniaVoiceWatch;
  }
})();
