
  /*
   * Memory Stages' settings page, part 4 of 5 (a middle piece of the IIFE): one card template's
   * Level 2. Its entry (S and R), its labelled answers (each a row that folds to "Synonyms ·
   * 3 items · sound ✓": its label, field, how its items and each item's answer part are read
   * (Auto, or Custom: a regular expression or the learner's own Python class, checked on real
   * notes before it is used: `rule_check`), its Sound field and what plays without a clip), its
   * ladder, and a live preview of one note's items (`level_preview`; 🔊 plays one: `play`).
   */

  /**
   * @param {!Object} env The note type's block (part 2).
   * @param {!Object} template What Python sent of the template.
   * @param {!Object} values The template's values in the block's state.
   * @return {{node: !Element, shown: function()}}
   */
  function levelTwoPanel(env, template, values) {
    const L = P.levelTwo;
    const two = values.level_two;
    const key = env.data.name + "\u001f" + template.name + "\u001f2";
    const node = el("div", "ms-level-two-body");
    const sources = template.sources || {};
    // The last preview: each target's item count and sound, by id (for its folded row).
    let previewed = {};
    let previewNote = 0;
    let asked = false;

    function changed(now) { env.edited(now); }

    // --- the entry --------------------------------------------------------------------------
    const entry = group(key + "\u001fentry", ui.group_entry);
    const stability = numberBox({key: "entry_stability_days", label: ui.entry_from_s,
      value: two.entry_stability_days, min: 0, max: 36500, decimals: 1},
    function (v, now) { two.entry_stability_days = v; changed(now); });
    const recall = numberBox({key: "entry_retrievability", label: ui.entry_and_r,
      value: two.entry_retrievability, min: 0, max: 100, decimals: 1},
    function (v, now) { two.entry_retrievability = v; changed(now); });
    const rLink = prefixLink(ui.and_r, "entry_retrievability", ui.entry_and_r);
    entry.body.appendChild(line(helpLink(ui.entry_label, "entry_stability_days"), [
      el("span", "ms-prefix", ui.from_s), stability.node,
      el("span", "ms-suffix", P.units.days.trim()),
      el("span", "ms-sep", "·"),  // i18n: keep (a separator)
      rLink, recall.node, el("span", "ms-suffix", "%"),  // i18n: keep (a unit)
    ]));
    node.appendChild(entry.node);

    // --- the answers ------------------------------------------------------------------------
    const answers = group(key + "\u001fanswers", ui.group_answers);
    answers.body.appendChild(line(helpLink(ui.level_two_targets_label, "level_two_targets"),
      []));
    const list = el("div", "ms-targets");
    answers.body.appendChild(list);
    const adding = el("div", "ms-target-adding");
    const addButton = el("button", "ms-btn ms-add", ui.add_target);
    addButton.type = "button";
    const labelBox = el("input", "ms-target-label-new");
    labelBox.type = "text";
    labelBox.placeholder = ui.target_label_placeholder;
    labelBox.setAttribute("aria-label", ui.target_label_placeholder);
    const okButton = el("button", "ms-btn", ui.add_ok);
    okButton.type = "button";
    const cancelButton = el("button", "ms-btn", ui.add_cancel);
    cancelButton.type = "button";
    const asking = el("span", "ms-target-ask");
    asking.appendChild(labelBox);
    asking.appendChild(okButton);
    asking.appendChild(cancelButton);
    asking.hidden = true;
    adding.appendChild(addButton);
    adding.appendChild(asking);
    answers.body.appendChild(adding);
    node.appendChild(answers.node);
    const open = {};

    function freeId() {
      const taken = two.targets.map(function (t) { return t.id; });
      return "abcdefghijklmnopqrstuvwxyz".split("").filter(function (c) {  // i18n: keep (ids)
        return taken.indexOf(c) < 0;
      })[0];
    }

    function drawAdd() {
      addButton.disabled = two.targets.length >= L.maxTargets;
      addButton.title = addButton.disabled ? ui.targets_full : "";
    }

    addButton.addEventListener("click", function () {
      addButton.hidden = true;
      asking.hidden = false;
      labelBox.value = "";
      if (labelBox.focus) { labelBox.focus(); }
    });
    function closeAsk() {
      asking.hidden = true;
      addButton.hidden = false;
    }
    cancelButton.addEventListener("click", closeAsk);
    function confirmAdd() {
      const label = labelBox.value.trim();
      if (!label) { return; }
      const target = {id: freeId(), label: label, field: "", items: {mode: "auto"},
        answer_part: {mode: "auto"}, sound_field: "", no_clip: "tts"};
      two.targets.push(target);
      open[target.id] = true;
      closeAsk();
      drawTargets();
      changed(true);
    }
    okButton.addEventListener("click", confirmAdd);
    labelBox.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") { ev.preventDefault(); confirmAdd(); }
      if (ev.key === "Escape") { ev.preventDefault(); closeAsk(); }
    });

    /** "Synonyms · 3 items · sound ✓", from the last preview. */
    function summary(target) {
      const parts = [target.field || ui.field_none];
      const seen = previewed[target.id];
      if (seen) {
        parts.push(ui.items_count.replace("{count}", seen.count));
        parts.push(seen.sound ? ui.sound_yes : ui.sound_no);
      }
      return parts.join(" · ");  // i18n: keep (a separator)
    }

    function drawTargets() {
      list.textContent = "";
      if (!two.targets.length) { list.appendChild(el("p", "ms-empty", ui.no_targets)); }
      two.targets.forEach(function (target, index) {
        list.appendChild(targetRow(target, index));
      });
      drawAdd();
    }

    function targetRow(target, index) {
      const row = el("div", "ms-target");
      const head = el("div", "ms-target-head");
      const toggle = el("button", "ms-target-toggle");
      toggle.type = "button";
      toggle.setAttribute("aria-expanded", String(!!open[target.id]));
      toggle.appendChild(el("span", "ms-target-name", target.label));
      toggle.appendChild(el("span", "ms-target-summary", summary(target)));
      toggle.appendChild(el("span", "ms-group-chevron", "›"));  // i18n: keep (a symbol)
      toggle.addEventListener("click", function () {
        open[target.id] = !open[target.id];
        drawTargets();
      });
      const drop = el("button", "ms-btn ms-remove", "✕");  // i18n: keep (a symbol)
      drop.type = "button";
      drop.title = ui.remove_target;
      drop.setAttribute("aria-label", ui.remove_target);
      drop.addEventListener("click", function () {
        two.targets.splice(index, 1);
        drawTargets();
        changed(true);
      });
      head.appendChild(toggle);
      head.appendChild(drop);
      row.appendChild(head);
      row.classList.toggle("ms-open", !!open[target.id]);
      if (!open[target.id]) { return row; }
      const body = el("div", "ms-target-body");
      const label = el("input", "ms-target-label");
      label.type = "text";
      label.value = target.label;
      label.setAttribute("aria-label", ui.target_label);
      label.addEventListener("input", function () {
        target.label = label.value.trim() || target.label;
        row.querySelector(".ms-target-name").textContent = target.label;
        changed(false);
      });
      body.appendChild(line(helpLink(ui.target_label, "target_label"), [label]));
      body.appendChild(line(helpLink(ui.target_field, "target_field"), [
        select(env.fieldOptions, target.field, target.label, function (v) {
          target.field = v;
          drawTargets();
          changed(true);
        }),
      ]));
      body.appendChild(ruleEditor(target, "items", ui.target_items, "target_items"));
      body.appendChild(ruleEditor(target, "answer_part", ui.target_answer_part,
        "target_answer_part"));
      body.appendChild(line(helpLink(ui.target_sound_field, "target_sound_field"), [
        select(env.fieldOptions, target.sound_field, target.label, function (v) {
          target.sound_field = v;
          changed(true);
        }),
      ]));
      body.appendChild(line(helpLink(ui.target_no_clip, "target_no_clip"), [
        segmented(
          [{value: "tts", label: ui.no_clip_tts}, {value: "none", label: ui.no_clip_none}],
          target.no_clip, ui.target_no_clip,
          function (v) { target.no_clip = v; changed(true); }),
      ]));
      row.appendChild(body);
      return row;
    }

    /**
     * How a target's items (or each item's answer part) are read: [Auto | Custom], and a
     * custom rule as [Regex | Python] with its pattern or its code, checked on real notes.
     * @param {!Object} target
     * @param {string} kind ``items`` or ``answer_part``.
     * @param {string} words The row's name.
     * @param {string} helpKey Its explanation.
     * @return {!Element}
     */
    function ruleEditor(target, kind, words, helpKey) {
      const wrap = el("div", "ms-rule");
      const rule = target[kind];
      const custom = rule.mode !== "auto";
      const stored = (sources[target.id] || {})[kind] || {};
      // The code shown in the editor: the stored rule's, else the skeleton to fill in.
      let code = stored.source || L.skeletons[kind];
      const said = el("div", "ms-rule-said");
      const results = el("ul", "ms-rule-results");
      const problems = el("ul", "ms-checks ms-rule-problems");
      function show(out) {
        results.textContent = "";
        problems.textContent = "";
        if (!out) { return; }
        (out.problems || []).forEach(function (p) {
          problems.appendChild(el("li", "ms-block", p));
        });
        (out.results || []).forEach(function (r) { results.appendChild(el("li", null, r)); });
      }
      function check(posted, then) {
        send("rule_check", {name: env.data.name, template: template.name, kind: kind,
          field: target.field, items: target.items, rule: posted}, function (out) {
          show(out);
          if (out && out.ok && then) { then(out.rule); }
        });
      }
      function draw() {
        wrap.textContent = "";
        const current = target[kind];
        const mode = current.mode === "auto" ? "auto" : "custom";
        wrap.appendChild(line(helpLink(words, helpKey), [
          segmented([{value: "auto", label: ui.rule_auto}, {value: "custom", label: ui.rule_custom}],
            mode, words, function (v) {
              target[kind] = v === "auto" ? {mode: "auto"} : {mode: "regex", pattern: ""};
              draw();
              changed(true);
            }),
        ]));
        if (mode === "custom") {
          const way = current.mode === "python" ? "python" : "regex";
          const inner = el("div", "ms-rule-custom");
          inner.appendChild(line(el("span", "ms-label", ui.rule_how), [
            segmented([{value: "regex", label: ui.rule_regex},
              {value: "python", label: ui.rule_python}], way, words, function (v) {
              target[kind] = v === "regex" ? {mode: "regex", pattern: ""} :
                {mode: "python", code: ""};
              draw();
              changed(true);
            }),
          ]));
          if (way === "regex") {
            const pattern = el("input", "ms-rule-pattern");
            pattern.type = "text";
            pattern.value = current.pattern || "";
            const forItems = kind === "items";
            pattern.placeholder = forItems ? ui.regex_items_placeholder :
              ui.regex_answer_placeholder;
            pattern.setAttribute("aria-label", words);
            let wait = null;
            pattern.addEventListener("input", function () {
              target[kind] = {mode: "regex", pattern: pattern.value};
              changed(false);
              window.clearTimeout(wait);
              wait = window.setTimeout(function () {
                check({mode: "regex", pattern: pattern.value}, null);
              }, 300);
            });
            inner.appendChild(pattern);
          } else {
            if (stored.missing && current.code) {
              inner.appendChild(el("p", "ms-hint ms-rule-missing", ui.code_missing));
            }
            const editor = el("textarea", "ms-rule-code");
            editor.value = code;
            editor.setAttribute("spellcheck", "false");
            editor.setAttribute("aria-label", words);
            editor.addEventListener("input", function () { code = editor.value; });
            const run = el("button", "ms-btn ms-rule-check", ui.check_code);
            run.type = "button";
            run.addEventListener("click", function () {
              check({mode: "python", source: code}, function (checked) {
                target[kind] = checked;
                said.textContent = ui.code_checked;
                changed(true);
              });
            });
            inner.appendChild(editor);
            const bar = el("div", "ms-rule-bar");
            bar.appendChild(run);
            bar.appendChild(said);
            inner.appendChild(bar);
          }
          inner.appendChild(problems);
          inner.appendChild(results);
          wrap.appendChild(inner);
        }
      }
      draw();
      return wrap;
    }

    // --- the ladder -------------------------------------------------------------------------
    const ladder = group(key + "\u001fladder", ui.group_ladder);
    function count(field, label, help, suffix) {
      const box = numberBox({key: field, label: label, value: two[field], min: 1,
        max: L.maxStreak, decimals: 0}, function (v, now) { two[field] = v; changed(now); });
      ladder.body.appendChild(line(helpLink(label, help), [
        box.node, el("span", "ms-suffix", suffix)]));
    }
    count("move_up_after", ui.move_up_after, "move_up_after", ui.right_in_a_row);
    count("move_down_after", ui.move_down_after, "move_down_after", ui.misses);
    ladder.body.appendChild(line(helpLink(ui.choice_miss_to_level_one,
      "choice_miss_to_level_one"), [
      tick(two.choice_miss_to_level_one, ui.choice_miss_to_level_one, function (on) {
        two.choice_miss_to_level_one = on;
        changed(true);
      }),
    ]));
    ladder.body.appendChild(line(helpLink(ui.miss_grade, "miss_grade"), [
      segmented(L.missGrades.map(function (g) {
        return {value: g, label: g === "again" ? ui.grade_again : ui.grade_hard};
      }), two.miss_grade, ui.miss_grade, function (v) { two.miss_grade = v; changed(true); }),
    ]));
    node.appendChild(ladder.node);

    // --- the preview ------------------------------------------------------------------------
    const preview = group(key + "\u001fpreview", ui.group_preview);
    const previewBar = el("div", "ms-preview-bar");
    previewBar.appendChild(helpLink(ui.level_two_preview_label, "level_two_preview"));
    const again = el("button", "ms-btn ms-preview-next", "↻");  // i18n: keep (a symbol)
    again.type = "button";
    again.title = ui.preview_another;
    again.setAttribute("aria-label", ui.preview_another);
    previewBar.appendChild(again);
    preview.body.appendChild(previewBar);
    const previewBody = el("div", "ms-preview-items");
    preview.body.appendChild(previewBody);
    node.appendChild(preview.node);

    function play(item) {
      send("play", item.sound === "clip" ? {clip: item.clip} : {text: item.answer}, null);
    }

    function drawPreview(out) {
      previewBody.textContent = "";
      previewed = {};
      previewNote = (out && out.note) || 0;
      const targets = (out && out.targets) || [];
      if (!previewNote) {
        previewBody.appendChild(el("p", "ms-empty", ui.preview_no_note));
      }
      targets.forEach(function (target) {
        previewed[target.id] = {count: target.count, sound: target.sound};
        if (!previewNote) { return; }
        const box = el("div", "ms-preview-target");
        box.appendChild(el("div", "ms-preview-label", target.label + " — " + target.field));  // i18n: keep (a label and a field)
        if (!target.items.length) {
          box.appendChild(el("p", "ms-empty", ui.preview_none));
        }
        target.items.forEach(function (item) {
          const itemRow = el("div", "ms-preview-item");
          itemRow.appendChild(el("span", "ms-preview-answer", item.answer));
          if (item.text !== item.answer) {
            itemRow.appendChild(el("span", "ms-preview-text", item.text));
          }
          if (item.sound !== "none") {
            const speak = el("button", "ms-btn ms-preview-play", "🔊");  // i18n: keep (a symbol)
            speak.type = "button";
            const ownClip = item.sound === "clip";
            speak.title = ownClip ? item.clip : ui.spoken_tip;
            speak.setAttribute("aria-label", ui.play_item);
            speak.addEventListener("click", function () { play(item); });
            itemRow.appendChild(speak);
          }
          box.appendChild(itemRow);
        });
        previewBody.appendChild(box);
      });
      drawTargets();
    }

    function ask(avoid) {
      send("level_preview", {name: env.data.name, template: template.name,
        state: env.state, avoid: avoid || 0}, drawPreview);
    }
    again.addEventListener("click", function () { ask(previewNote); });

    drawTargets();
    return {
      node: node,
      shown: function () {
        if (!asked) {
          asked = true;
          ask(0);
        }
      },
    };
  }
