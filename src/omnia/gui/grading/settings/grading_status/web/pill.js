// Grading Status reviewer label. Three self-contained, CSP-safe snippets, one per
// ``// ===NAME===`` section; the Python loader (``plugins/grading/settings/grading_status/__init__.py``) slices
// a section out and, for RENDER, replaces ``__PAYLOAD__`` with the JSON payload built by
// ``plugins/grading/settings/grading_status/pill/label.py`` (all wording lives there, none here).
//
// Every string reaches the page through ``textContent``, never ``innerHTML``: a reason can
// quote a deck or template name. The element is created once and REUSED across cards, so a
// panel the learner clicked open stays open; the per-card update only rebuilds its children.
//
// With the label in Anki's bottom bar (``payload.bar``), the label is the bar's button and
// this element is only its panel: marked data-omnia-panel, it stays hidden until the bar's
// popover opens it above the bar (core/reviewer/bottom_bar/web/popover.js).

// ===RENDER===
(function (payload) {
  var ID = "omnia-grading-status";
  var root = document.getElementById(ID);
  if (!root) {
    root = document.createElement("div");
    root.id = ID;
    root.setAttribute("role", "status");
    root.setAttribute("aria-live", "polite");
    root.addEventListener("click", function (event) {
      event.stopPropagation();
      root.classList.toggle("omnia-gs--open");
    });
    document.body.appendChild(root);
  }
  var open = root.classList.contains("omnia-gs--open");
  var bar = payload.bar;
  root.className =
    (bar ? "omnia-gs--bar" : "omnia-gs--" + payload.position) +
    (payload.compact ? " omnia-gs--compact" : "") +
    (open ? " omnia-gs--open" : "");
  if (bar) {
    root.setAttribute("data-omnia-panel", "grading_status");
  } else {
    root.removeAttribute("data-omnia-panel");
    root.removeAttribute("data-omnia-open");
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    node.className = cls;
    if (text) {
      node.textContent = text;
    }
    return node;
  }

  while (root.firstChild) {
    root.removeChild(root.firstChild);
  }
  var pill = el("div", "omnia-gs__pill");
  pill.appendChild(el("span", "omnia-gs__icon", "⚖"));
  pill.appendChild(el("span", "omnia-gs__text", payload.headline));
  root.appendChild(pill);
  if (payload.last) {
    root.appendChild(el("div", "omnia-gs__last", payload.last.text));
  }

  var panel = el("div", "omnia-gs__panel");
  panel.appendChild(el("div", "omnia-gs__title", payload.title));
  if (payload.compact || bar) {
    // The pill shows only the icon, or the bar cuts it short: the panel says it in full.
    panel.appendChild(el("div", "omnia-gs__name", payload.headline));
  }
  payload.graders.forEach(function (grader) {
    var row = el("div", "omnia-gs__row" + (grader.applies ? "" : " omnia-gs__row--off"));
    if (grader.tip) {
      row.title = grader.tip;
    }
    var head = el("div", "omnia-gs__head");
    head.appendChild(el("span", "omnia-gs__name", grader.name));
    head.appendChild(el("span", "omnia-gs__state", grader.state));
    row.appendChild(head);
    if (grader.reason) {
      row.appendChild(el("div", "omnia-gs__reason", grader.reason));
    }
    panel.appendChild(row);
    // A rule moved before a grader protects nothing: said under the rule's own row.
    if (payload.orderWarning && payload.orderWarning.after === grader.id) {
      panel.appendChild(el("div", "omnia-gs__warn", payload.orderWarning.text));
    }
  });
  // Answer side: what measured the answer, each score and rule on the way, and the help.
  if (payload.graded) {
    panel.appendChild(el("div", "omnia-gs__graded", payload.graded));
  }
  (payload.scores || []).forEach(function (line) {
    panel.appendChild(el("div", "omnia-gs__graded", line));
  });
  if (payload.penalty) {
    panel.appendChild(el("div", "omnia-gs__graded", payload.penalty));
  }
  if (payload.note) {
    panel.appendChild(el("div", "omnia-gs__note", payload.note));
  }
  if (payload.last) {
    var prev = el("div", "omnia-gs__prev");
    prev.appendChild(el("div", "omnia-gs__name", payload.last.text));
    if (payload.last.reason) {
      prev.appendChild(el("div", "omnia-gs__reason", payload.last.reason));
    }
    panel.appendChild(prev);
  }
  root.appendChild(panel);
})(__PAYLOAD__);

// ===CLEAR===
// Nothing to say about this card: take the label off the page, keep the stylesheet (a redraw
// from the status bus does not re-inject it).
(function () {
  var node = document.getElementById("omnia-grading-status");
  if (node && node.parentNode) {
    node.parentNode.removeChild(node);
  }
})();

// ===REMOVE===
// The feature was switched off: the label and its stylesheet both go.
(function () {
  ["omnia-grading-status", "omnia-style-grading_status"].forEach(function (id) {
    var node = document.getElementById(id);
    if (node && node.parentNode) {
      node.parentNode.removeChild(node);
    }
  });
})();
