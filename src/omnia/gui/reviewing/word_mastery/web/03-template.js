  /*
   * Memory Stages' settings page, part 3 of 5 (a middle piece of the IIFE): one card template's
   * panel, in three peer sections. ANSWER: its answer field (what the check says of it in small
   * text right under it) and, once one is set, its two answer levels as tabs ([Level 1 | Level
   * 2], one segmented control), each with its own form ticks (Level 1's with each form's option
   * beside it: a choice's options, a cue's hint); with no answer field the section holds nothing
   * else, and Memory Stages only swaps. SWAPS: when the card swaps (linked to the note type's Type
   * thresholds until set here), the share, the front's and the back's pair lists. ADVANCED: how a
   * choice's options are grouped (folded). Level 2's own body is part 4.
   */

  /**
   * @param {!Object} env The note type's block: data, state, fieldOptions, names, edited,
   *     findings, pairDrawers, rowDrawers, onThresholds.
   * @param {!Object} template What Python sent of the template.
   * @return {!Element}
   */
  function templatePanel(env, template) {
    const panel = el("div", "ms-template");
    const values = env.state.templates[template.name];
    const levelKey = env.data.name + "\u001f" + template.name;
    // Level 2's body keeps its own state (its preview, its open rows): built once, re-attached.
    const levelTwoForms = el("div", "ms-level-forms");
    const second = levelTwoPanel(env, template, values, levelTwoForms);

    function set(key, value) {
      values[key] = value;
      env.edited(true);
    }

    function draw() {
      panel.textContent = "";
      panel.appendChild(answerSection());
      panel.appendChild(swapsSection());
      if (values.answer_field) { panel.appendChild(advancedSection()); }
    }

    /**
     * ANSWER: the answer field, with what the check says of it under it; once one is set, the
     * level tabs, each with its own ticks.
     * @return {!Element}
     */
    function answerSection() {
      const box = group(levelKey + "\u001fanswer", ui.group_answer, {cls: "ms-section-group"});
      box.body.appendChild(line(helpLink(ui.answer_field_label, "answer_field"), [
        select(env.fieldOptions, values.answer_field, template.name, function (v) {
          // Only a pick the learner made is a change: drawing or showing never writes one.
          if (v === values.answer_field) { return; }
          values.answer_field = v;
          draw();
          env.edited(true);
        }),
      ]));
      box.body.appendChild(rowFindings("answer_field"));
      if (!values.answer_field) {
        box.body.appendChild(el("p", "ms-section-hint", ui.answer_none_hint));
        return box.node;
      }
      // Each tab's groups are the levels control's children: drawn under it (page.css).
      const one = el("div", "ms-level ms-level-one ms-seg-children");
      const two = el("div", "ms-level ms-level-two ms-seg-children");
      function showLevel() {
        const atTwo = (chosenLevels[levelKey] || "1") === "2";
        one.hidden = atTwo;
        two.hidden = !atTwo;
        if (atTwo) { second.shown(); }
      }
      const levelsRow = el("div", "ms-levels-row");
      levelsRow.appendChild(helpLink(ui.answer_levels, "answer_levels"));
      levelsRow.appendChild(segmented(
        [{value: "1", label: ui.level_one}, {value: "2", label: ui.level_two}],
        chosenLevels[levelKey] || "1",
        ui.answer_levels,
        function (value) {
          chosenLevels[levelKey] = value;
          showLevel();
        }));
      box.body.appendChild(levelsRow);
      one.appendChild(formsGroup(values.forms, "1", ui.forms_hint));
      levelTwoForms.textContent = "";
      levelTwoForms.appendChild(formsGroup(values.level_two.forms, "2", ui.forms_hint_two));
      two.appendChild(second.node);
      box.body.appendChild(one);
      box.body.appendChild(two);
      showLevel();
      return box.node;
    }

    /**
     * What the check says of one setting of this template (`row`), one line of small text each
     * right under it: muted, or red when it stops a save. Drawn again with each check.
     * @param {string} key The setting.
     * @return {!Element}
     */
    function rowFindings(key) {
      const slot = el("div", "ms-field-hints");
      function drawFindings() {
        slot.textContent = "";
        env.findings.rows.forEach(function (item) {
          if (item.row === key && item.template === template.name) {
            slot.appendChild(el("p", item.blocks ? "ms-field-hint ms-field-hint--blocks" :
              "ms-field-hint", item.text));
          }
        });
        slot.hidden = !slot.children.length;
      }
      env.rowDrawers[template.name + "\u001f" + key] = drawFindings;
      drawFindings();
      return slot;
    }

    /**
     * One level's forms: a tick each; at Level 1 with the form's own option beside it (a
     * choice's options, a cue's hint). Each level keeps its own ticks.
     * @param {!Object} ticks The level's ticks in the block's state.
     * @param {string} level "1" or "2".
     * @param {string} hint The line under the title.
     * @return {!Element}
     */
    function formsGroup(ticks, level, hint) {
      const box = group(levelKey + "\u001fticks" + level, ui.group_forms);
      box.body.appendChild(el("p", "ms-hint", hint));
      const first = level === "1";
      const rows = [
        {form: "choice", label: ui.form_choice, extra: function () {
          if (!first) { return []; }
          const choices = [{value: "", label: ui.choices_auto}]
            .concat(env.fieldOptions.slice(1));
          return [prefixLink(ui.choices_from, "choices_field", ui.choices_from), select(choices,
            values.choices_field, template.name, function (v) { set("choices_field", v); })];
        }},
        {form: "cue", label: ui.form_cue, extra: function () {
          if (!first) { return []; }
          return [prefixLink(ui.hint_style, "cue_style", ui.hint_style), select(P.styles, values.cue_style,
            template.name, function (v) { set("cue_style", v); })];
        }},
        {form: "type", label: ui.form_type, extra: function () { return []; }},
      ];
      rows.forEach(function (row) {
        const name = el("span", "ms-tick-label");
        name.appendChild(tick(ticks[row.form] !== false, row.label, function (on) {
          ticks[row.form] = on;
          env.edited(true);
        }));
        name.appendChild(helpLink(row.label, "forms_" + row.form));
        box.body.appendChild(line(name, row.extra()));
      });
      return box.node;
    }

    /**
     * SWAPS: when the card swaps (the note type's Type thresholds until set here), the share,
     * then the front's and the back's pair lists.
     * @return {!Element}
     */
    function swapsSection() {
      const box = group(levelKey + "\u001fswaps", ui.swaps_title,
        {cls: "ms-section-group ms-swaps"});
      box.body.appendChild(swapWhen());
      const share = numberBox({key: "swap_share", label: ui.share, value: values.swap_share,
        min: 0, max: 100, decimals: 0}, function (v, now) {
        values.swap_share = v;
        env.edited(now);
      });
      box.body.appendChild(line(helpLink(ui.swap_share_label, "swap_share"), [
        share.node, el("span", "ms-suffix", "%"),  // i18n: keep (a unit)
        el("span", "ms-note", ui.share),
      ]));
      const extra = [];
      if (values.answer_field) {
        const maskLabel = el("label", "ms-mask");
        maskLabel.appendChild(tick(values.swap_mask, ui.mask,
          function (on) { set("swap_mask", on); }));
        maskLabel.appendChild(el("span", null, ui.mask));
        extra.push(maskLabel);
      }
      box.body.appendChild(pairList("front_swaps", ui.front_ask_from, template.swaps.front,
        extra));
      box.body.appendChild(pairList("back_swaps", ui.back_play_audio,
        template.swaps.back, []));
      return box.node;
    }

    /**
     * "Swap when: from S ≥ [7] days · R ≥ [85] %". Linked to the note type's Type thresholds
     * (it follows them as they change) until a number is set here; "Same as Type" links it again.
     * @return {!Element}
     */
    function swapWhen() {
      const wrap = el("div", "ms-swap-when");
      function typeValue(key) { return env.state.thresholds[key]; }
      function draw() {
        wrap.textContent = "";
        const linked = values.swap_by_type !== false;
        const stability = numberBox({key: "swap_stability_days", label: ui.swap_when_label,
          value: linked ? typeValue("type_stability_days") : values.swap_stability_days,
          min: 0, max: 36500, decimals: 1}, function (v, now) { unlink("swap_stability_days", v, now); });
        const recall = numberBox({key: "swap_retrievability", label: ui.swap_when_label,
          value: linked ? typeValue("type_retrievability") : values.swap_retrievability,
          min: 0, max: 100, decimals: 1}, function (v, now) { unlink("swap_retrievability", v, now); });
        const controls = [
          el("span", "ms-prefix", ui.from_s), stability.node,
          el("span", "ms-suffix", P.units.days.trim()),
          el("span", "ms-sep", "·"),  // i18n: keep (a separator)
          el("span", "ms-prefix", ui.and_r), recall.node,
          el("span", "ms-suffix", "%"),  // i18n: keep (a unit)
        ];
        if (linked) {
          controls.push(el("span", "ms-linked", ui.swaps_linked));
        } else {
          const relink = el("button", "ms-btn ms-relink", ui.same_as_type);
          relink.type = "button";
          relink.title = ui.same_as_type_tip;
          relink.addEventListener("click", function () {
            values.swap_by_type = true;
            draw();
            env.edited(true);
          });
          controls.push(relink);
        }
        wrap.appendChild(line(helpLink(ui.swap_when_label, "swap_when"), controls));
        // Both numbers carry over when the first one is set: the other keeps what it showed.
        function unlink(key, v, now) {
          if (values.swap_by_type !== false) {
            values.swap_by_type = false;
            values.swap_stability_days = stability.read();
            values.swap_retrievability = recall.read();
          }
          values[key] = v;
          if (now) { draw(); }
          env.edited(now);
        }
      }
      // While linked, the numbers follow the note type's Type line as it is edited.
      env.onThresholds.push(function () {
        if (values.swap_by_type !== false) { draw(); }
      });
      draw();
      return wrap;
    }

    /** ADVANCED: how a choice's wrong options are grouped (folded). */
    function advancedSection() {
      const advanced = group(levelKey + "\u001fadvanced", ui.advanced,
        {folded: true, cls: "ms-section-group"});
      advanced.body.appendChild(line(helpLink(ui.group_options_by, "group_field"), [
        select(env.fieldOptions, values.group_field, template.name,
          function (v) { set("group_field", v); })]));
      advanced.body.appendChild(line(helpLink(ui.keep_options_apart_by, "distinct_field"), [
        select(env.fieldOptions, values.distinct_field, template.name,
          function (v) { set("distinct_field", v); })]));
      return advanced.node;
    }

    /**
     * One side's pairs: `[from ▾] → [to ▾] ✕` per pair, and "+ Add". The pickers offer only
     * what Python found valid for the side (`choices`, {from: [to]}), never the answer field.
     * @param {string} key The list's key in the template's values.
     * @param {string} words Its name.
     * @param {!Object<string, !Array<string>>} choices
     * @param {!Array<!Element>} extra Controls beside the name.
     * @return {!Element}
     */
    function pairList(key, words, choices, extra) {
      const wrap = el("div", "ms-pairs");
      const add = el("button", "ms-btn ms-add", ui.add_pair);
      add.type = "button";
      wrap.appendChild(line(helpLink(words, key), extra.concat([add])));
      const list = el("div", "ms-pair-list");
      wrap.appendChild(list);
      if (!Array.isArray(values[key])) { values[key] = []; }
      const groups = values[key];
      // A group always has its list of linked pairs (`with`), empty for none.
      groups.forEach(function (g) { if (!Array.isArray(g.with)) { g.with = []; } });
      function usable(name) { return name !== values.answer_field; }
      function options(names, value) {
        const out = [{value: "", label: ui.field_none}].concat(names.filter(usable)
          .map(function (n) { return {value: n, label: n}; }));
        if (value && env.data.fields.indexOf(value) >= 0 &&
            !out.some(function (o) { return o.value === value; })) {
          out.push({value: value, label: value});
        }
        return out;
      }
      // Under each pair (a group's own, or one linked to it), what the check found about it.
      let slots = [];
      function drawFindings() {
        slots.forEach(function (slot) {
          slot.node.textContent = "";
          env.findings.pairs.forEach(function (item) {
            const p = item.pair;
            if (p.template === template.name && p.side === key && p.from === slot.pair.from &&
                p.to === slot.pair.to) {
              slot.node.appendChild(el("li", item.blocks ? "ms-block" : "ms-warn", item.text));
            }
          });
          slot.node.hidden = !slot.node.children.length;
        });
      }
      env.pairDrawers[template.name + "\u001f" + key] = drawFindings;

      /**
       * One pair's row: its two fields, the arrow (→ one way, ↔ both ways: a click turns it),
       * + (a group's own pair only: link another pair to it) and ✕.
       * @param {!Object} pair `{from, to, both}`.
       * @param {?function()} onLink Links a pair to the group (null on a linked pair).
       * @param {function()} onRemove
       * @param {boolean} linked A pair linked to a group: drawn one level in.
       */
      function pairRow(pair, onLink, onRemove, linked) {
        const row = el("div", linked ? "ms-pair ms-pair--linked" : "ms-pair");
        row.appendChild(select(options(Object.keys(choices), pair.from), pair.from, words,
          function (v) {
            pair.from = v;
            if ((choices[v] || []).indexOf(pair.to) < 0) { pair.to = ""; }
            draw();
            env.edited(true);
          }));
        const arrow = el("button", "ms-arrow", pair.both ? "↔" : "→");  // i18n: keep (arrows)
        arrow.type = "button";
        arrow.title = pair.both ? ui.both_ways : ui.one_way;
        arrow.setAttribute("aria-label", arrow.title);
        arrow.setAttribute("aria-pressed", pair.both ? "true" : "false");
        arrow.addEventListener("click", function () {
          if (pair.both) { delete pair.both; } else { pair.both = true; }
          draw();
          env.edited(true);
        });
        row.appendChild(arrow);
        row.appendChild(select(options(choices[pair.from] || [], pair.to), pair.to, words,
          function (v) {
            pair.to = v;
            env.edited(true);
          }));
        if (onLink) {
          const link = el("button", "ms-btn ms-link-pair", "+");  // i18n: keep (a symbol)
          link.type = "button";
          link.title = ui.link_pair;
          link.setAttribute("aria-label", ui.link_pair);
          link.addEventListener("click", onLink);
          row.appendChild(link);
        }
        const drop = el("button", "ms-btn ms-remove", "✕");  // i18n: keep (a symbol)
        drop.type = "button";
        drop.title = ui.remove_pair;
        drop.setAttribute("aria-label", ui.remove_pair);
        drop.addEventListener("click", onRemove);
        row.appendChild(drop);
        list.appendChild(row);
        const found = el("ul", linked ? "ms-checks ms-pair-checks ms-pair-checks--linked"
          : "ms-checks ms-pair-checks");
        list.appendChild(found);
        slots.push({pair: pair, node: found});
      }

      function draw() {
        list.textContent = "";
        slots = [];
        if (!groups.length) { list.appendChild(el("p", "ms-empty ms-pairs-empty", ui.no_pairs)); }
        groups.forEach(function (group, i) {
          pairRow(group, function () {
            group.with.push({from: "", to: ""});
            draw();
          }, function () {
            groups.splice(i, 1);
            draw();
            env.edited(true);
          }, false);
          group.with.forEach(function (pair, j) {
            pairRow(pair, null, function () {
              group.with.splice(j, 1);
              draw();
              env.edited(true);
            }, true);
          });
        });
        drawFindings();
      }
      add.disabled = !Object.keys(choices).some(usable);
      add.addEventListener("click", function () {
        groups.push({from: "", to: "", with: []});
        draw();
      });
      draw();
      return wrap;
    }

    draw();
    return panel;
  }
