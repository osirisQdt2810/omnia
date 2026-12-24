// Voice Answer reviewer scripts. Self-contained, CSP-safe snippets, one per ``// ===NAME===``
// section; ``plugins/reviewing/voice_answer/panel/view.py`` slices a section out and substitutes its
// ``__PLACEHOLDER__`` tokens with JSON. All wording is Python's; none is written here.
//
// Every string reaches the page through ``textContent``: a transcript is whatever the learner
// said, and a model answer is note content.
//
// BUTTON draws the 🎤 button in a corner of the card (``core/reviewer/placement/corner.py`` places it by its
// omnia-voice-at-<corner> class). In Anki's bottom bar the button is the bar's own, and BUTTON
// and STATE are never sent. RENDER and HEARD draw inside #qa: Python runs them only once Anki has
// put the answer there (``_queueAction``), or a back with an image would wipe them.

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
    // card and compares — so Answer Grading grades this as a typed answer.
    pycmd("ans");
  } else {
    box.focus();
  }
})(__TEXT__, __SUBMIT__);

// ===RENDER===
(function (payload, mode) {
  // The contract a card template reads (keys are append-only, ADR-026): the latest result
  // is ``window.omniaVoice``, and an ``omnia:voice`` event carries it. A template that draws
  // the result itself calls ``event.preventDefault()`` and Omnia's panel stays away.
  window.omniaVoice = payload;
  var event = new CustomEvent("omnia:voice", { detail: payload, cancelable: true });
  var drawOwn = document.dispatchEvent(event);
  var ID = "omnia-voice-panel";
  var old = document.getElementById(ID);
  // ``mode`` is the card's "Answer panel": "full", "compact" or "off" (nothing drawn).
  if (!drawOwn || mode === "off") {
    if (old) {
      old.parentNode.removeChild(old);
    }
    return;
  }
  var host = document.getElementById("qa") || document.body;
  var panel = document.createElement("div");
  panel.id = ID;
  if (old && old.parentNode) {
    // A slower check finished: the panel is redrawn where it was.
    old.parentNode.insertBefore(panel, old);
  } else {
    host.appendChild(panel);
  }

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
  var cov = payload.coverage;

  // Every line of the result: what was heard, the score, the key phrases, the meaning, the
  // AI feedback, the notes and the checks still running.
  function full(into) {
    add(into, "div", "omnia-voice-label", labels.heard);
    if (payload.transcript) {
      add(into, "div", "omnia-voice-heard", "“" + payload.transcript + "”");
      if (payload.heard && labels.heard_all) {
        // Only the answer is shown above; what was really said stays readable, for honesty.
        add(into, "div", "omnia-voice-note", labels.heard_all.replace("{text}", payload.heard));
      }
    } else {
      // A hands-free listen that heard nothing in time: an empty answer, said so.
      add(into, "div", "omnia-voice-heard omnia-voice-empty", labels.no_answer);
    }
    if (cov) {
      add(into, "div", "omnia-voice-score", cov.summary);
      if (cov.attempt && cov.attempt.note) {
        // Self-corrected, or a guess: the matching strategy's one line (resolved in Python).
        add(into, "div", "omnia-voice-note", cov.attempt.note);
      }
      if (cov.phrases && cov.phrases.length) {
        var list = add(into, "ul", "", "");
        cov.phrases.forEach(function (p) {
          var label = p.phrase + (p.how === "meaning" ? " " + labels.paraphrased : "");
          add(list, "li", p.covered ? "omnia-voice-hit" : "omnia-voice-miss", label);
        });
      }
      if (cov.similarity !== null && cov.similarity !== undefined) {
        add(into, "div", "omnia-voice-note",
          labels.similarity + " " + Math.round(cov.similarity * 100) + "%");
      }
      var fb = cov.feedback;
      if (fb) {
        add(into, "div", "omnia-voice-label", labels.feedback);
        var points = add(into, "ul", "", "");
        (fb.covered || []).forEach(function (phrase) { add(points, "li", "omnia-voice-hit", phrase); });
        (fb.missed || []).forEach(function (phrase) { add(points, "li", "omnia-voice-miss", phrase); });
        if (fb.suggestion) {
          add(into, "div", "", "→ " + fb.suggestion);
        }
      }
    }
    (payload.notes || []).forEach(function (note) {
      add(into, "div", "omnia-voice-note", note);
    });
    (payload.pending || []).forEach(function (tier) {
      add(into, "div", "omnia-voice-note", labels["pending_" + tier]);
    });
  }

  // What was heard and the verdict's mark, on one line; with AI feedback (asked or back), a
  // "More" toggle opens the full panel under it, and stays open when a slower check redraws.
  function compact() {
    panel.className = "omnia-voice-compact";
    var line = add(panel, "div", "omnia-voice-line", "");
    add(line, "span", "omnia-voice-label", labels.heard);
    if (payload.transcript) {
      add(line, "span", "omnia-voice-heard", "“" + payload.transcript + "”");
    }
    var marks = {
      correct: labels.verdict_correct,
      incorrect: labels.verdict_incorrect,
      no_answer: labels.no_answer,
    };
    var mark = marks[payload.verdict];
    if (mark) {
      add(line, "span", "omnia-voice-verdict omnia-voice-verdict--" + payload.verdict, mark);
    }
    var asked = (payload.pending || []).indexOf("feedback") >= 0;
    if (!(cov && cov.feedback) && !asked) {
      return;
    }
    var open = !!old && old.getAttribute("data-open") === "true";
    var toggle = add(line, "button", "omnia-voice-more", "");
    toggle.setAttribute("type", "button");
    var more = add(panel, "div", "omnia-voice-details", "");
    full(more);
    function show() {
      toggle.textContent = open ? labels.less : labels.more;
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      panel.setAttribute("data-open", open ? "true" : "false");
      if (open) {
        more.removeAttribute("hidden");
      } else {
        more.setAttribute("hidden", "");
      }
    }
    toggle.addEventListener("click", function () {
      open = !open;
      show();
    });
    show();
  }

  if (mode === "compact") {
    compact();
  } else {
    full(panel);
  }
  if (old && old.parentNode) {
    old.parentNode.removeChild(old);
  }
  // The Pronunciation check's box, when it is drawn, sits right under what it checks.
  var box = document.getElementById("omnia-pron");
  if (box && panel.parentNode) {
    panel.parentNode.insertBefore(box, panel.nextSibling);
  }
})(__PAYLOAD__, __PANEL__);

// ===HEARD===
(function (label, text) {
  // A card its own page answered by voice (a choice, an order): one line saying what was heard,
  // where the back starts (after Anki's <hr id=answer>, else at the top of the card), so the
  // Pronunciation check has something to sit under.
  var ID = "omnia-voice-heard";
  var old = document.getElementById(ID);
  if (old) {
    old.parentNode.removeChild(old);
  }
  var line = document.createElement("div");
  line.id = ID;
  var head = document.createElement("span");
  head.className = "omnia-voice-label";
  head.textContent = label;
  var said = document.createElement("span");
  said.className = "omnia-voice-heard";
  said.textContent = "“" + text + "”";
  line.appendChild(head);
  line.appendChild(said);
  var answer = document.getElementById("answer");
  var host = document.getElementById("qa") || document.body;
  if (answer && answer.parentNode) {
    answer.parentNode.insertBefore(line, answer.nextSibling);
  } else {
    host.insertBefore(line, host.firstChild);
  }
})(__LABEL__, __TEXT__);

// ===WATCH===
(function () {
  // Hands-free listening is stopped from the card itself: Esc cancels it, and answering the
  // card another way (pressing one of its buttons or boxes, typing into a box) takes over from
  // it. Python acts on these only while a hands-free take is open. The 🎤 button's own presses
  // are the button's, never a takeover, and so are those in the answer panel (its "More"), in
  // the Pronunciation check's box and in the items' typing bar (typed.js), whose keys, Esc
  // among them, are its own.
  // While it waits to listen again after a silence (RETRY), any key and any click stop it.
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

  // Omnia's own controls on the card: never an answer given another way.
  var OWN = ["omnia-voice-btn", "omnia-voice-panel", "omnia-pron", "omnia-typed"];

  // In a panel Omnia opened beside the card: its presses and keys, Esc among them, are its own.
  function inPanel(node) {
    for (; node && node !== document.body; node = node.parentNode) {
      if (node.classList && node.classList.contains("omnia-drawer")) {
        return true;
      }
    }
    return false;
  }

  // Anywhere on the card but Omnia's own controls.
  function mine(node) {
    if (inPanel(node)) {
      return false;
    }
    for (; node && node !== document.body; node = node.parentNode) {
      if (OWN.indexOf(node.id) >= 0) {
        return false;
      }
    }
    return true;
  }

  // A control of the card's own, outside Omnia's (a button inside one of them is its own).
  function answers(node) {
    if (!mine(node)) {
      return false;
    }
    for (; node && node !== document.body; node = node.parentNode) {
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
      var bar = document.getElementById("omnia-typed");
      if ((bar && bar.contains(event.target)) || inPanel(event.target)) {
        return;
      }
      if (event.key === "Escape") {
        send("cancel");
      } else if (window.__omniaVoiceRetry) {
        send("interact");
      } else if (typing(event.target) && !event.target.__omniaVoiceTyped) {
        // Once per box: the first key says the learner is typing, the rest say nothing new.
        event.target.__omniaVoiceTyped = true;
        send("interact");
      }
    },
    press: function (event) {
      if (answers(event.target) || (window.__omniaVoiceRetry && mine(event.target))) {
        send("interact");
      }
    },
  };
  document.addEventListener("keydown", watch.key, true);
  document.addEventListener("pointerdown", watch.press, true);
})();

// ===RETRY===
// Whether hands-free listening waits to listen again after a silence (WATCH reads it).
window.__omniaVoiceRetry = __ARMED__;

// ===REMOVE===
(function () {
  ["omnia-voice-btn", "omnia-voice-panel", "omnia-voice-heard"].forEach(function (id) {
    var node = document.getElementById(id);
    if (node) {
      node.parentNode.removeChild(node);
    }
  });
  delete window.omniaVoice;
  delete window.__omniaVoiceRetry;
  var watch = window.__omniaVoiceWatch;
  if (watch) {
    document.removeEventListener("keydown", watch.key, true);
    document.removeEventListener("pointerdown", watch.press, true);
    delete window.__omniaVoiceWatch;
  }
})();
