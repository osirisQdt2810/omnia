/**
 * @fileoverview How a field's items (or each item's answer part) are read: one rule editor for
 * every page that asks (Memory Stages' Level 2 answers, a setting listing fields whose items
 * count).
 *
 * [Auto | Custom] on the row's line; Custom shows [Regex | Python] under it, indented on a guide
 * line: a regular expression, checked on real notes a moment after the typing stops, or the
 * learner's own Python class, opened on its stored code (else the skeleton to fill in) and
 * checked when Check is pressed. A check's problems are listed under it, then one of the samples
 * it checked: its Input (the field's whole text, markup shown as text; for an Answer part, one
 * item) and its Output (the items read, or the answer part), with ↻ to show the next sample
 * (cycling through them). A Python rule is stored only once its check passes: what the check
 * answers (`{mode: "python", code}`) becomes the rule. Code the stored rule names but this
 * computer lacks is said above the editor. Only the latest check's answer counts: one that comes
 * back after another check, or after a mode was picked, is dropped. Picking a mode keeps the
 * rule's other keys.
 *
 * The page owns the words (`labels`), the row's name (`title`, an element it builds: a link to
 * its explanation, or a plain label), the sending of a check (`check`) and what a change means
 * (`onChange`). ES5 and worded by the page: nothing here is English.
 */

/**
 * Draw a rule editor.
 * @param {{kind: string, rule: ?Object, stored: ?{source: string, missing: boolean},
 *     skeleton: string, labels: !Object, title: !Element,
 *     check: function(!Object, function(?Object)), onChange: function(!Object, boolean)}} options
 *     `kind` is `items` or `answer_part`; `rule` the stored rule (`{mode: "auto"}`,
 *     `{mode: "regex", pattern}`, `{mode: "python", code}`); `stored` the Python rule's code and
 *     whether this computer lacks it; `labels` {name, auto, custom, how, regex, python,
 *     placeholder, check, checked, missing, input, output, none, another}; `check(posted,
 *     done)` sends a rule to be checked and calls `done` with the answer (`{ok, problems, rule,
 *     samples: [{input, output: [...]}]}`); `onChange(rule, now)` is told the rule that
 *     replaces the stored one (`now`: a whole change, not a keystroke).
 * @return {{node: !Element}}
 */
function omniaItemRule(options) {
  var labels = options.labels || {};
  var stored = options.stored || {};
  var current = options.rule && typeof options.rule === "object" ? options.rule : {mode: "auto"};
  // The code shown in the editor: the stored rule's, else the skeleton to fill in.
  var code = stored.source || options.skeleton || "";
  var missing = !!stored.missing;
  var wait = null;
  // Each check sent and each mode picked counts: only the latest check's answer is used, so a
  // late answer never undoes a mode picked since.
  var asked = 0;

  function make(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) { node.className = cls; }
    if (text !== undefined && text !== null) { node.textContent = String(text); }
    return node;
  }

  var node = make("div", "omnia-ir");
  var said = make("span", "omnia-ir-said");
  var problems = make("ul", "omnia-ir-problems");
  // The samples the last check answered with, and the one shown.
  var samples = [];
  var at = 0;
  var sample = make("div", "omnia-ir-sample");
  sample.hidden = true;

  /** One choice of two, pressed in place, named `name`; `onPick` hears another one picked. */
  function segmented(choices, value, name, onPick) {
    var box = make("div", "omnia-ir-seg");
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", name || "");
    choices.forEach(function (choice) {
      var btn = make("button", "omnia-ir-seg-btn", choice.label);
      btn.type = "button";
      btn.setAttribute("data-value", choice.value);
      btn.setAttribute("aria-pressed", String(choice.value === value));
      btn.addEventListener("click", function () {
        if (choice.value !== value) { onPick(choice.value); }
      });
      box.appendChild(btn);
    });
    return box;
  }

  /** A line: its name, then its control on the right. */
  function line(label, control) {
    var row = make("div", "omnia-ir-line");
    row.appendChild(label);
    var box = make("span", "omnia-ir-control");
    box.appendChild(control);
    row.appendChild(box);
    return row;
  }

  function show(out) {
    problems.textContent = "";
    samples = out && Array.isArray(out.samples) ? out.samples : [];
    at = 0;
    drawSample();
    if (!out) { return; }
    (out.problems || []).forEach(function (problem) {
      problems.appendChild(make("li", "omnia-ir-problem", problem));
    });
  }

  /**
   * The sample shown: "Input:" and what went in, as text; "Output:" and what came out, an item
   * a line (or the page's word for nothing); ↻ beside Input shows the next one, when there is.
   */
  function drawSample() {
    sample.textContent = "";
    sample.hidden = !samples.length;
    if (!samples.length) { return; }
    var shown = samples[at] || {};
    var head = make("div", "omnia-ir-sample-head");
    head.appendChild(make("span", "omnia-ir-sample-label", labels.input));
    if (samples.length > 1) {
      var next = make("button", "omnia-ir-next", "↻");  // i18n: keep (a symbol)
      next.type = "button";
      next.setAttribute("aria-label", labels.another || "");
      next.addEventListener("click", function () {
        at = (at + 1) % samples.length;
        drawSample();
      });
      head.appendChild(next);
    }
    sample.appendChild(head);
    sample.appendChild(make("div", "omnia-ir-input", shown.input || ""));
    sample.appendChild(make("div", "omnia-ir-sample-label", labels.output));
    var output = Array.isArray(shown.output) ? shown.output : [];
    if (!output.length) {
      sample.appendChild(make("p", "omnia-ir-none", labels.none));
      return;
    }
    var items = make("ul", "omnia-ir-output");
    output.forEach(function (item) { items.appendChild(make("li", null, item)); });
    sample.appendChild(items);
  }

  function check(posted, then) {
    var mine = ++asked;
    options.check(posted, function (out) {
      if (mine !== asked) { return; }
      show(out);
      if (out && out.ok && then) { then(out.rule); }
    });
  }

  function change(rule, now) {
    current = rule;
    options.onChange(rule, now);
  }

  /** The stored rule in another mode: its other keys kept, the mode's own one emptied. */
  function inMode(mode) {
    var next = {};
    Object.keys(current).forEach(function (key) {
      if (key !== "mode" && key !== "pattern" && key !== "code") { next[key] = current[key]; }
    });
    next.mode = mode;
    if (mode === "regex") { next.pattern = ""; }
    if (mode === "python") { next.code = ""; }
    return next;
  }

  function regexBox(inner) {
    var pattern = make("input", "omnia-ir-pattern");
    pattern.type = "text";
    pattern.value = current.pattern || "";
    pattern.placeholder = labels.placeholder || "";
    pattern.setAttribute("aria-label", labels.name || "");
    pattern.addEventListener("input", function () {
      // A check still on its way was of the pattern before this keystroke: its answer is dropped.
      asked += 1;
      // The rest of the stored rule is kept: only its pattern was typed.
      var next = {};
      Object.keys(current).forEach(function (key) { next[key] = current[key]; });
      next.pattern = pattern.value;
      change(next, false);
      window.clearTimeout(wait);
      wait = window.setTimeout(function () {
        check({mode: "regex", pattern: pattern.value}, null);
      }, 300);
    });
    inner.appendChild(pattern);
  }

  function pythonBox(inner) {
    if (missing && current.code) {
      inner.appendChild(make("p", "omnia-ir-missing", labels.missing));
    }
    var editor = make("textarea", "omnia-ir-code");
    editor.value = code;
    editor.setAttribute("spellcheck", "false");
    editor.setAttribute("aria-label", labels.name || "");
    editor.addEventListener("input", function () {
      code = editor.value;
      // The code changed since it was checked: "checked and saved" no longer holds.
      said.textContent = "";
    });
    var run = make("button", "omnia-ir-check", labels.check);
    run.type = "button";
    run.addEventListener("click", function () {
      check({mode: "python", source: code}, function (checked) {
        missing = false;
        said.textContent = labels.checked || "";
        var notice = inner.querySelector(".omnia-ir-missing");
        if (notice) { notice.hidden = true; }
        change(checked, true);
      });
    });
    inner.appendChild(editor);
    var bar = make("div", "omnia-ir-bar");
    bar.appendChild(run);
    bar.appendChild(said);
    inner.appendChild(bar);
  }

  function draw() {
    asked += 1;
    window.clearTimeout(wait);
    node.textContent = "";
    var mode = current.mode === "regex" || current.mode === "python" ? "custom" : "auto";
    node.appendChild(line(options.title, segmented(
      [{value: "auto", label: labels.auto}, {value: "custom", label: labels.custom}], mode,
      labels.name, function (picked) {
        show(null);
        change(inMode(picked === "auto" ? "auto" : "regex"), true);
        draw();
      })));
    if (mode !== "custom") { return; }
    var way = current.mode === "python" ? "python" : "regex";
    var inner = make("div", "omnia-ir-custom");
    inner.appendChild(line(make("span", "omnia-ir-how", labels.how), segmented(
      [{value: "regex", label: labels.regex}, {value: "python", label: labels.python}], way,
      labels.how, function (picked) {
        show(null);
        if (picked === "python") {
          // A new Python rule has no code yet: the skeleton, not the code left in the editor.
          code = options.skeleton || "";
          missing = false;
          said.textContent = "";
        }
        change(inMode(picked), true);
        draw();
      })));
    if (way === "regex") { regexBox(inner); } else { pythonBox(inner); }
    inner.appendChild(problems);
    inner.appendChild(sample);
    node.appendChild(inner);
  }

  draw();
  return {node: node};
}
