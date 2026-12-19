/**
 * @fileoverview The Pronunciation check's panel, drawn from one payload.
 *
 * Shared by Voice Answer's check in the reviewer and the Speech recognition playground in AI
 * settings, so a take is described the same way in both. ES5 and self-contained: the reviewer
 * evaluates it inside a snippet of its own. It needs the shared word drawing
 * (`gui/shell/kit/web/speech-words.js`) and, for a re-check picker, the two-source picker
 * (`gui/shell/kit/web/model-source.js`) defined before it.
 *
 * The payload is `core/intelligence/speech/pronunciation/check/report.py`'s: every word on screen comes from Python,
 * nothing here is worded. Text is written with `textContent` only: a transcript is whatever was
 * said. What the buttons do is the page's: each is drawn only when the page passes its action
 * (the header's ✕ too: the reviewer's side panel passes `close`, the playground does not).
 *
 * Its look is the settings kit's (`pronunciation-panel.css`, on Omnia's tokens: the playground's
 * page has them, the reviewer's side panel sets the same ones for Anki's light and night modes).
 * Top to bottom: the header (title, one line, ✕); the action bar (▶ Replay mine · 🔊 Hear the
 * answer · ↺ Re-run on this audio · ↻ Try again, and Listen to [Words | Sounds]); one result
 * card per hearing (the take's, then, under the collapsible "Re-check with", each re-check's,
 * newest first): the model and its line of facts, what was heard with its doubt marks (a
 * tooltip above the word, never over what follows), Fit to the answer (on the take's card with
 * its Bias recognition picker, a red line naming what the picked level lacks, and the warning
 * that prompts and scoring work only with some models), the answer word by word in a grid and
 * a ✓ / ✗ status pill. A meter grows once, when it first appears (never with reduced motion).
 */

/**
 * The panel, as an element the page puts where it wants.
 * @param {!Object} payload `CheckReport.payload`: labels, legend, busy, status, error, expected
 *     ({text, rows, score, ok}), heard ({model, meta, words, fit?}), verdicts, recheck (the
 *     picker), rechecks ([{model, meta, words, rows, score, ok, fit?}], newest first), probe,
 *     can_probe, hint_note, sounds (Sounds mode: title, error, heard, rows of {word, expected,
 *     heard, known, diffs[{op, line}]}, score, ok), sounds_first (a one-word answer: the
 *     take's card draws its sounds first), retake ({label, title, recording}: ↻ Try
 *     again), rerun ({label, title}: ↺ Re-run on this audio) and, from a page whose check has
 *     picks of its own, options ({labels, hint,
 *     listens_to, locked, modes[{id, label, help}], sounds: the sounds picker's {sources,
 *     labels, selected, empty} in Sounds mode, else null}). A card's ``fit`` is {title,
 *     meters[{target, parts[{text, mark}], percent, band, band_label, line, sound?{ipa, line}}],
 *     status, error, hint, levels?}; the take's ``levels`` is its Bias recognition picker
 *     ({label, help, levels[{id, label, missing}], selected, missing, warning, link, heard,
 *     note, status, error}).
 * @param {!Object} act What the page does, each optional: close(), replay(), say(text),
 *     rerun(), retake(), recheck({provider, model}), probe(), options({hint?, listens_to?,
 *     sounds?}), openKeys() (AI settings → Keys, where a sounds model is downloaded),
 *     fitLevel(id) (hear the take at that Bias recognition), openGuide() (the guide's list of the
 *     models that read a prompt and score).
 * @return {!Element}
 */
function omniaPronunciationPanel(payload, act) {
  var labels = payload.labels || {};
  var busy = !!payload.busy;
  // What outlives a redraw: whether "Re-check with" is open, and the meters already shown.
  var memory = window.__omniaPronMemory = window.__omniaPronMemory || {recheckOpen: false, seen: {}};
  var still = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  var panel = document.createElement("div");
  panel.className = "omnia-pron-panel";
  panel.setAttribute("role", "region");
  panel.setAttribute("aria-label", labels.title || "");
  var tip = null;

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

  function button(parent, text, title, onClick, disabled, primary) {
    var node = add(parent, "button", "omnia-pron-btn omnia-pron-btn--" +
      (primary ? "primary" : "secondary"), text);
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
  var titles = add(head, "div", "omnia-pron-titles", "");
  add(titles, "div", "omnia-pron-title", labels.title);
  if (labels.diagnostic) {
    add(titles, "div", "omnia-pron-sub", labels.diagnostic);
  }
  if (act.close) {
    button(head, "✕", labels.close, act.close).classList.add("omnia-pron-close");
  }

  var options = act.options ? payload.options : null;
  var recheck = payload.recheck;
  var picks = !!(recheck && recheck.sources && payload.heard && act.recheck);
  actionBar();
  if (payload.status) {
    add(panel, "div", "omnia-pron-status", payload.status).setAttribute("role", "status");
  }
  if (payload.error) {
    add(panel, "div", "omnia-pron-error", payload.error).setAttribute("role", "alert");
  }
  if (options && options.sounds) {
    soundsPicker(options);
  }

  var aligned = !!(payload.expected && payload.expected.rows);
  if (payload.heard || aligned) {
    var expected = payload.expected || {};
    resultCard(panel, {
      model: payload.heard ? payload.heard.model : "",
      meta: payload.heard ? payload.heard.meta : "",
      words: payload.heard ? payload.heard.words : null,
      fit: payload.heard ? payload.heard.fit : null,
      rows: expected.rows || null,
      score: expected.score || "",
      ok: !!expected.ok,
    }, say, payload.hint_note || "", payload.sounds);
  } else {
    if (payload.hint_note) {
      add(panel, "div", "omnia-pron-note", payload.hint_note);
    }
    if (payload.sounds) {
      soundsSection(panel, payload.sounds);
    }
  }
  if (payload.heard && !payload.expected) {
    add(panel, "div", "omnia-pron-note", labels.no_expected);
  }

  verdictsSection();
  if (picks) {
    recheckSection();
  }
  (payload.rechecks || []).forEach(function (card) {
    resultCard(panel, card, null, "", null);
  });
  return panel;

  /**
   * ▶ Replay mine · 🔊 Hear the answer · ↺ Re-run on this audio · ↻ Try again, then Listen to
   * [Words | Sounds].
   */
  function actionBar() {
    var bar = add(panel, "div", "omnia-pron-bar", "");
    var loop = add(bar, "div", "omnia-pron-loop", "");
    if (act.replay) {
      button(loop, labels.replay, labels.replay, act.replay, false);
    }
    if (payload.expected && say) {
      button(loop, labels.hear_expected, labels.hear_expected, function () {
        say(payload.expected.text);
      });
    }
    var rerun = payload.rerun;
    if (rerun && act.rerun) {
      button(loop, rerun.label, rerun.title, act.rerun, busy);
    }
    var retake = payload.retake;
    if (retake && act.retake) {
      var again = button(loop, retake.label, retake.title, act.retake,
        busy && !retake.recording, true);
      if (retake.recording) {
        again.classList.add("omnia-pron-btn--recording");
        again.setAttribute("aria-pressed", "true");
      }
    }
    if (options) {
      listenControl(bar, options);
      if (!picks) {
        hintBox(bar, options);
      }
    }
  }

  /**
   * The check's own "Listen to": Words or Sounds, a segmented control on the action bar. A
   * pick is sent at once (the page shows the take as it hears it then, at once when it was
   * heard that way before). It waits (`locked`) only while a re-check, a probe or a new take
   * runs.
   * @param {!Element} parent The action bar.
   * @param {!Object} options The payload's ``options`` block.
   */
  function listenControl(parent, options) {
    var words = options.labels || {};
    var wrap = add(parent, "div", "omnia-pron-listen", "");
    add(wrap, "span", "omnia-pron-listen-label", words.listens_to);
    var modes = add(wrap, "div", "omnia-pron-seg omnia-pron-modes", "");
    modes.setAttribute("role", "radiogroup");
    modes.setAttribute("aria-label", words.listens_to || "");
    (options.modes || []).forEach(function (mode) {
      var on = mode.id === options.listens_to;
      var node = add(modes, "button", "omnia-pron-seg-btn", mode.label);
      node.type = "button";
      node.title = mode.help || "";
      node.disabled = !!options.locked;
      node.setAttribute("role", "radio");
      node.setAttribute("aria-checked", String(on));
      node.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        node.blur();
        if (!on) { act.options({listens_to: mode.id}); }
      });
    });
  }

  /**
   * In Sounds mode: the sounds model, a full-width picker, its help and where to get one
   * (stressed while no endpoint could serve one yet). A pick is sent once it names a model.
   * @param {!Object} options The payload's ``options`` block.
   */
  function soundsPicker(options) {
    var words = options.labels || {};
    var sounds = options.sounds;
    var field = add(panel, "div", "omnia-pron-field", "");
    if (sounds.sources) {
      add(field, "div", "omnia-pron-label", words.sounds_model);
      var picker = omniaModelSource(sounds.sources, sounds.selected, sounds.labels || {},
        function (value) {
          if (value && value.model) { act.options({sounds: value}); }
        });
      var grid = add(field, "div", "omnia-pron-pick", "");
      grid.appendChild(picker.element);
      titled(grid);
      add(field, "div", "omnia-pron-note", words.sounds_help);
    }
    if (act.openKeys) {
      var link = add(field, "a", "omnia-pron-link" + (sounds.empty ? " omnia-pron-link--strong" : ""),
        words.keys_link);
      link.href = "#";
      link.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        act.openKeys();
      });
    }
  }

  /**
   * "Hint the expected answer": a switch, sent at once (in the re-check grid, or on the action
   * bar of a page without a re-check).
   * @param {!Element} parent Where it goes.
   * @param {!Object} options The payload's ``options`` block.
   */
  function hintBox(parent, options) {
    var words = options.labels || {};
    var label = add(parent, "label", "omnia-pron-hint", "");
    label.title = words.hint_help || "";
    var box = document.createElement("input");
    box.type = "checkbox";
    box.className = "omnia-pron-switch";
    box.checked = !!options.hint;
    box.disabled = !!options.locked;
    box.addEventListener("change", function () { act.options({hint: !!box.checked}); });
    label.appendChild(box);
    add(label, "span", "", words.hint);
  }

  /**
   * One hearing's card: the model and its facts, what was heard, its fit, the answer word by
   * word and the summary pill; the take's also carries the hint's note and the sounds.
   * @param {!Element} parent Where it goes.
   * @param {!Object} card {model, meta, words, fit, rows, score, ok}.
   * @param {?function(string)} onSay Hears an expected word (the take's card only).
   * @param {string} note What grading's hint said of the take ("accepted by acoustic check").
   * @param {?Object} sounds The take's Sounds section.
   */
  function resultCard(parent, card, onSay, note, sounds) {
    var box = add(parent, "section", "omnia-pron-card", "");
    if (card.model || card.meta) {
      var meta = add(box, "div", "omnia-pron-meta", "");
      add(meta, "span", "omnia-pron-model", card.model);
      if (card.meta) {
        add(meta, "span", "omnia-pron-facts", card.meta);
      }
    }
    // A one-word answer: the sounds' verdict first (a word model guesses a rare word alone).
    var soundsFirst = !!(sounds && payload.sounds_first);
    if (soundsFirst) {
      soundsSection(box, sounds);
    }
    if (card.words) {
      var label = add(box, "div", "omnia-pron-label", labels.heard);
      label.appendChild(omniaSpeechLegend(payload.legend, labels));
      box.appendChild(heardLine(card.words));
    }
    if (card.fit) {
      fitBlock(box, card.fit);
    }
    if (note) {
      add(box, "div", "omnia-pron-note", note);
    }
    if (card.rows) {
      var line = add(box, "div", "omnia-pron-label-row", "");
      add(line, "span", "omnia-pron-label", labels.expected_title);
      pill(line, card.score, card.ok);
      box.appendChild(omniaSpeechAlignment(card.rows, labels, onSay, labels.say));
    }
    if (sounds && !soundsFirst) {
      soundsSection(box, sounds);
    }
  }

  /** A summary as a status pill: ✓ every word right, ✗ not (the words say it, not the hue). */
  function pill(parent, text, ok) {
    if (text) {
      add(parent, "span", "omnia-pron-pill omnia-pron-pill--" + (ok ? "ok" : "miss"), text);
    }
  }

  /**
   * What was heard, as text: each word marked by its band (dotted: unsure, wavy and "?":
   * doubtful, tight to the letters), its tooltip shown above it on hover or focus.
   * @param {!Array<!Object>} words Entries of {text, band, tip, diff, sure}.
   * @return {!Element}
   */
  function heardLine(words) {
    if (!words || !words.length) {
      return omniaSpeechWords(words, labels);
    }
    var line = document.createElement("div");
    line.className = "omnia-pron-heard";
    words.forEach(function (word, index) {
      if (index) {
        line.appendChild(document.createTextNode(" "));
      }
      var node = add(line, "span", "omnia-pron-word omnia-sw--" + word.band +
        (word.diff ? " omnia-sw--diff" : ""), word.text);
      node.setAttribute("aria-label", word.tip || word.text);
      if (word.tip) {
        node.tabIndex = 0;
        node.addEventListener("mouseenter", function () { showTip(node, word.tip); });
        node.addEventListener("focus", function () { showTip(node, word.tip); });
        node.addEventListener("mouseleave", hideTip);
        node.addEventListener("blur", hideTip);
      }
    });
    return line;
  }

  /** The heard word's tooltip, above it and kept inside the panel. */
  function showTip(word, text) {
    if (!tip) {
      tip = add(panel, "div", "omnia-pron-tip", "");
      tip.setAttribute("role", "tooltip");
    }
    tip.textContent = text;
    tip.hidden = false;
    var box = panel.getBoundingClientRect();
    var at = word.getBoundingClientRect();
    var wide = tip.offsetWidth;
    var left = at.left - box.left + at.width / 2 - wide / 2;
    left = Math.max(4, Math.min(left, box.width - wide - 4));
    tip.style.left = left + "px";
    tip.style.top = (at.top - box.top - tip.offsetHeight - 6) + "px";
  }

  function hideTip() {
    if (tip) { tip.hidden = true; }
  }

  /**
   * Fit to the answer: a meter per target, or the one line that says why there is none.
   * @param {!Element} box The card.
   * @param {!Object} fit The card's ``fit`` block.
   */
  function fitBlock(box, fit) {
    var wrap = add(box, "div", "omnia-pron-fit", "");
    add(wrap, "div", "omnia-pron-label", fit.title);
    if (fit.levels) {
      levelPicker(wrap, fit.levels);
    }
    if (fit.hint) {
      add(wrap, "div", "omnia-pron-note", fit.hint);
      return;
    }
    if (fit.status) {
      add(wrap, "div", "omnia-pron-status", fit.status).setAttribute("role", "status");
    }
    if (fit.error) {
      add(wrap, "div", "omnia-pron-note omnia-pron-note--error", fit.error);
    }
    (fit.meters || []).forEach(function (meter) { meterRow(wrap, meter); });
  }

  /**
   * The take's Bias recognition picker: one segmented control (a level that lacks something is
   * marked, its tooltip says what), the warning that prompts and scoring work only with some
   * models with its "Which models?" link, then the picked level's own result and nothing else:
   * the red line naming what it lacks; a spinner while it is heard; else what it heard, a
   * prompting level's words as chips (the answer's marked) and what it said of the take. A
   * pick is sent at once.
   * @param {!Element} parent The fit block.
   * @param {!Object} levels The block's ``levels``.
   */
  function levelPicker(parent, levels) {
    var row = add(parent, "div", "omnia-pron-levels", "");
    row.title = levels.help || "";
    var seg = add(row, "div", "omnia-pron-seg omnia-pron-levels-seg", "");
    seg.setAttribute("role", "radiogroup");
    seg.setAttribute("aria-label", levels.label || "");
    (levels.levels || []).forEach(function (level) {
      var on = level.id === levels.selected;
      var node = add(seg, "button", "omnia-pron-seg-btn" +
        (level.missing ? " omnia-pron-seg-btn--lacking" : ""), level.label);
      node.type = "button";
      node.title = level.missing || "";
      node.setAttribute("role", "radio");
      node.setAttribute("aria-checked", String(on));
      node.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        node.blur();
        if (!on && act.fitLevel) { act.fitLevel(level.id); }
      });
    });
    if (levels.missing) {
      add(parent, "div", "omnia-pron-missing", levels.missing).setAttribute("role", "alert");
    }
    var warn = add(parent, "div", "omnia-pron-warn", "");
    add(warn, "span", "", levels.warning);
    if (act.openGuide && levels.link) {
      warn.appendChild(document.createTextNode(" "));
      var link = add(warn, "a", "omnia-pron-link", levels.link);
      link.href = "#";
      link.addEventListener("click", function (event) {
        event.preventDefault();
        event.stopPropagation();
        act.openGuide();
      });
    }
    // Only the picked level's own result: a level that lacks a setting says only that, and
    // one being heard shows a spinner where its result will be.
    if (levels.missing) { return; }
    if (levels.status) {
      var busyLine = add(parent, "div", "omnia-pron-status omnia-pron-level-busy", "");
      busyLine.setAttribute("role", "status");
      add(busyLine, "span", "omnia-pron-spinner", "").setAttribute("aria-hidden", "true");
      add(busyLine, "span", "", levels.status);
      return;
    }
    if (levels.heard) {
      add(parent, "div", "omnia-pron-level-heard", levels.heard);
    }
    if (levels.words && levels.words.length) {
      var chips = add(parent, "div", "omnia-pron-level-words", "");
      levels.words.forEach(function (word) {
        add(chips, "span", "omnia-pron-chip" + (word.match ? " omnia-pron-chip--match" : ""),
          word.text);
      });
    }
    if (levels.note) {
      add(parent, "div", "omnia-pron-note", levels.note);
    }
    if (levels.error) {
      add(parent, "div", "omnia-pron-note omnia-pron-note--error", levels.error);
    }
  }

  /**
   * One meter: the target (its letters heard otherwise marked), in Sounds mode the sound heard
   * otherwise, the share, the bar, then the band in words and the line naming the competitor.
   */
  function meterRow(parent, meter) {
    var row = add(parent, "div", "omnia-pron-meter omnia-pron-meter--" + meter.band, "");
    var top = add(row, "div", "omnia-pron-meter-top", "");
    var target = add(top, "span", "omnia-pron-meter-target", "");
    var parts = meter.parts && meter.parts.length ? meter.parts : [{text: meter.target, mark: false}];
    parts.forEach(function (part) {
      add(target, "span", part.mark ? "omnia-pron-mark" : "", part.text);
    });
    if (meter.sound) {
      var sound = add(top, "span", "omnia-pron-meter-sound", meter.sound.ipa);
      sound.title = meter.sound.line;
      sound.setAttribute("aria-label", meter.sound.line);
    }
    var known = meter.percent !== null && meter.percent !== undefined;
    add(top, "span", "omnia-pron-meter-pct", known ? meter.percent + "%" : "–");  // i18n: keep (a figure)
    var bar = add(row, "div", "omnia-pron-meter-bar", "");
    bar.setAttribute("role", "meter");
    bar.setAttribute("aria-valuemin", "0");
    bar.setAttribute("aria-valuemax", "100");
    bar.setAttribute("aria-valuenow", String(known ? meter.percent : 0));
    bar.setAttribute("aria-label", meter.band_label);
    var fill = add(bar, "span", "omnia-pron-meter-fill", "");
    fill.style.width = (known ? meter.percent : 0) + "%";
    // Grows once, when it first appears: a redraw of the same meter stays still.
    var key = meter.target + "|" + meter.percent;
    if (!still && !memory.seen[key]) {
      fill.classList.add("omnia-pron-meter-fill--grow");
    }
    memory.seen[key] = true;
    var line = add(row, "div", "omnia-pron-meter-line", "");
    add(line, "span", "omnia-pron-meter-band", meter.band_label);
    line.appendChild(document.createTextNode(" · "));
    add(line, "span", "", meter.line);
  }

  /** "What it means": one card per mismatched word, then "Is it me or the model?". */
  function verdictsSection() {
    var verdicts = payload.verdicts || [];
    if (!verdicts.length) {
      return;
    }
    var section = add(panel, "section", "omnia-pron-section", "");
    add(section, "div", "omnia-pron-section-head", labels.verdicts_title);
    var list = add(section, "ul", "omnia-pron-verdicts", "");
    verdicts.forEach(function (verdict) {
      var item = add(list, "li", "omnia-pron-verdict omnia-pron-verdict--" + verdict.kind, "");
      add(item, "span", "omnia-pron-verdict-line", verdict.line);
      if (say) {
        button(item, "🔊", labels.say, function () { say(verdict.word); })
          .classList.add("omnia-pron-icon");
      }
    });
    // Only a miss raises "is it me or the model?"; its help is the button's tooltip.
    if (payload.can_probe && aligned && act.probe) {
      var probeRow = add(section, "div", "omnia-pron-row", "");
      button(probeRow, labels.probe, labels.probe_help, act.probe, busy);
      if (payload.probe) {
        add(section, "div", "omnia-pron-label", labels.probe_heard);
        section.appendChild(omniaSpeechWords(payload.probe.words, labels));
      }
    }
  }

  /**
   * "Re-check with", folded until opened (it stays as the learner left it): Provider and Model,
   * then Mode and the hint switch, in two columns of full-width selects, then Re-check.
   */
  function recheckSection() {
    var section = add(panel, "section", "omnia-pron-section omnia-pron-recheck", "");
    section.setAttribute("data-open", String(!!memory.recheckOpen));
    var toggle = add(section, "button", "omnia-pron-toggle", "");
    toggle.type = "button";
    toggle.setAttribute("aria-expanded", String(!!memory.recheckOpen));
    add(toggle, "span", "omnia-pron-chevron", "›").setAttribute("aria-hidden", "true");
    add(toggle, "span", "omnia-pron-section-head", labels.recheck);
    toggle.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      memory.recheckOpen = !memory.recheckOpen;
      section.setAttribute("data-open", String(memory.recheckOpen));
      toggle.setAttribute("aria-expanded", String(memory.recheckOpen));
    });
    var body = add(section, "div", "omnia-pron-recheck-body", "");
    // The shared two-source picker: its cells join this grid (Provider, Model / Mode, hint).
    var grid = add(body, "div", "omnia-pron-pick omnia-pron-pick--two", "");
    var picker = omniaModelSource(recheck.sources, recheck.selected, recheck.labels || {});
    grid.appendChild(picker.element);
    if (options) {
      hintBox(grid, options);
    }
    titled(grid);
    var go = add(body, "div", "omnia-pron-row omnia-pron-row--end", "");
    button(go, labels.recheck_go, labels.recheck_go, function () {
      act.recheck(picker.value());
    }, busy, true);
  }

  /** Each select in ``grid`` says its whole choice in its tooltip (the box cuts it short). */
  function titled(grid) {
    function name(select) {
      var shown = Array.prototype.filter.call(select.querySelectorAll("option"),
        function (option) { return option.selected; })[0];
      select.title = shown ? shown.textContent : "";
    }
    grid.querySelectorAll("select").forEach(name);
    grid.addEventListener("mouseover", function (event) {
      if (event.target && event.target.tagName === "SELECT") { name(event.target); }
    });
    grid.addEventListener("change", function () {
      grid.querySelectorAll("select").forEach(name);
    });
  }

  /**
   * Sounds mode: one card per expected word, its IPA, what was heard there, and each difference
   * in words (red: the sound heard otherwise). A word with no reference sounds says so.
   * @param {!Element} parent Where it goes (the take's card).
   * @param {!Object} sounds The payload's ``sounds`` block.
   */
  function soundsSection(parent, sounds) {
    var section = add(parent, "div", "omnia-pron-sounds-box", "");
    var line = add(section, "div", "omnia-pron-label-row", "");
    add(line, "span", "omnia-pron-label", sounds.title);
    if (sounds.error) {
      add(section, "div", "omnia-pron-error", sounds.error).setAttribute("role", "alert");
      return;
    }
    if (!sounds.rows || !sounds.rows.length) {
      add(section, "div", "omnia-pron-ipa", sounds.heard ? "/" + sounds.heard + "/" : "");
      return;
    }
    pill(line, sounds.score, sounds.ok);
    add(section, "div", "omnia-pron-note", labels.sounds_help);
    var list = add(section, "ul", "omnia-pron-sounds", "");
    sounds.rows.forEach(function (row) {
      var item = add(list, "li", "omnia-pron-sound" +
        (row.diffs && row.diffs.length ? " omnia-pron-sound--diff" : ""), "");
      add(item, "span", "omnia-pron-sound-word", row.word);
      if (!row.known) {
        add(item, "span", "omnia-pron-note", labels.sounds_unknown);
        return;
      }
      var pair = add(item, "span", "omnia-pron-sound-ipa", "");
      add(pair, "span", "omnia-pron-ipa", labels.sounds_expected + " /" + row.expected + "/");
      add(pair, "span", "omnia-pron-ipa", labels.sounds_heard + " /" + row.heard + "/");
      (row.diffs || []).forEach(function (diff) {
        add(item, "span", "omnia-pron-sound-diff omnia-pron-sound-diff--" + diff.op, diff.line);
      });
    });
  }
}
