/**
 * @fileoverview The Pronunciation check's panel, drawn from one payload.
 *
 * Shared by Voice Answer's check in the reviewer and the Speech recognition playground in AI
 * settings, so a take is described the same way in both. ES5 and self-contained: the reviewer
 * evaluates it inside a snippet of its own. It needs the shared word drawing
 * (`gui/web/speech-words.js`) and, for a re-check picker, the two-source picker
 * (`gui/web/model-source.js`) defined before it.
 *
 * The payload is `core/pronunciation/check/report.py`'s: every word on screen comes from Python,
 * nothing here is worded. Text is written with `textContent` only: a transcript is whatever was
 * said. What the buttons do is the page's: each is drawn only when the page passes its action.
 */

/**
 * The panel, as an element the page puts where it wants.
 * @param {!Object} payload `CheckReport.payload`: labels, legend, busy, status, error, expected,
 *     heard, verdicts, recheck, probe, can_probe.
 * @param {!Object} act What the page does, each optional: close(), replay(), say(text),
 *     recheck({provider, model}), probe().
 * @return {!Element}
 */
function omniaPronunciationPanel(payload, act) {
  var labels = payload.labels || {};
  var busy = !!payload.busy;
  var panel = document.createElement("div");
  panel.className = "omnia-pron-panel";
  panel.setAttribute("role", "region");
  panel.setAttribute("aria-label", labels.title || "");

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

  var say = act.say || null;
  var head = add(panel, "div", "omnia-pron-head", "");
  add(head, "span", "omnia-pron-title", labels.title);
  if (act.close) {
    button(head, "✕", labels.close, act.close);
  }
  if (labels.diagnostic) {
    add(panel, "div", "omnia-pron-note", labels.diagnostic);
  }

  var actions = add(panel, "div", "omnia-pron-row", "");
  if (act.replay) {
    button(actions, labels.replay, labels.replay, act.replay);
  }
  if (payload.expected && say) {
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

  var aligned = !!(payload.expected && payload.expected.rows);
  if (aligned) {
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
      if (say) {
        button(item, "🔊", labels.say, function () { say(verdict.word); });
      }
    });
  } else if (aligned) {
    add(panel, "div", "omnia-pron-note", labels.all_heard);
  }

  var recheck = payload.recheck;
  if (recheck && recheck.sources && payload.heard && act.recheck) {
    add(panel, "div", "omnia-pron-label", labels.recheck);
    var row = add(panel, "div", "omnia-pron-row", "");
    // The shared two-source picker: Builtin sizes, or a Remote endpoint and its model.
    var picker = omniaModelSource(recheck.sources, recheck.selected, recheck.labels || {});
    row.appendChild(picker.element);
    button(row, labels.recheck_go, labels.recheck_go, function () {
      act.recheck(picker.value());
    }, busy);
  }
  if (recheck && recheck.words) {
    add(panel, "div", "omnia-pron-label", recheck.title);
    panel.appendChild(omniaSpeechWords(recheck.words, labels));
    if (recheck.rows) {
      panel.appendChild(omniaSpeechAlignment(recheck.rows, labels, null, ""));
    }
    add(panel, "div", "omnia-pron-note", recheck.meta);
  }

  // Only a miss raises "is it me or the model?"; its help is the button's tooltip.
  var missed = !!(payload.verdicts && payload.verdicts.length);
  if (payload.can_probe && aligned && missed && act.probe) {
    var probeRow = add(panel, "div", "omnia-pron-row", "");
    button(probeRow, labels.probe, labels.probe_help, act.probe, busy);
    if (payload.probe) {
      add(panel, "div", "omnia-pron-label", labels.probe_heard);
      panel.appendChild(omniaSpeechWords(payload.probe.words, labels));
    }
  }
  return panel;
}
