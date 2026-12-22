
  /*
   * Memory Stages' settings page, part 5 of 5 (CLOSES the IIFE): the settings every note type
   * shares, the explanations, and the saving.
   *
   * It saves as it changes, like every other pane (gui/shell/kit/web/auto-save.js): a pick or a tick
   * at once, a number once the typing pauses. Each save sends the page's whole edit (`save`), so
   * a note type's thresholds and templates, one setup, are judged together: Python checks it,
   * keeps a setup that works (saying in the pane's callout what only looks wrong) and refuses one
   * that cannot work, which stays on screen and goes again with the next change. The settings
   * window's toast says what was saved and offers Undo, which has this page drawn anew from what
   * is stored (`omniaRestored` → `revert`).
   */

  // --- the settings every note type shares -------------------------------------------------
  // Those of the Unlocking group (`group` "unlocking") go into the block on screen, marked as
  // shared; the rest stay in a card of their own below the note types.
  const globalCard = el("section", "ms-card ms-global");
  const readers = {};
  P.global.forEach(function (row) {
    const shared = row.group === "unlocking";
    const label = helpLink(row.label, row.key);
    let controls;
    if (row.unit === "switch") {
      const box = tick(row.value, row.label, function () { saver.now(); });
      readers[row.key] = function () { return box.checked; };
      controls = [box];
    } else {
      const box = numberBox(row, function (_value, now) {
        if (now) { saver.flush(); } else { saver.later(); }
      });
      readers[row.key] = box.read;
      controls = [box.node, el("span", "ms-suffix", row.suffix.trim())];
    }
    if (shared) {
      const name = el("span", "ms-label-group");
      name.appendChild(label);
      name.appendChild(el("span", "ms-shared-tag", ui.all_note_types));
      sharedUnlock.appendChild(line(name, controls));
    } else {
      globalCard.appendChild(line(label, controls));
    }
  });
  root.appendChild(globalCard);

  function readGlobal() {
    const values = {};
    Object.keys(readers).forEach(function (key) { values[key] = readers[key](); });
    return values;
  }

  // --- the explanations ------------------------------------------------------------------
  const help = el("aside", "ms-help");
  help.hidden = true;
  help.setAttribute("aria-label", ui.help_window);
  const helpBar = el("div", "ms-help-bar");
  const helpBack = el("button", "ms-btn", "← " + ui.back);  // i18n: keep (an arrow)
  helpBack.type = "button";
  const helpClose = el("button", "ms-btn ms-help-close", "×");  // i18n: keep (a symbol)
  helpClose.type = "button";
  helpClose.setAttribute("aria-label", t("Close", "Đóng"));
  helpBar.appendChild(helpBack);
  helpBar.appendChild(helpClose);
  const helpBody = el("div", "ms-md ms-help-body");
  help.appendChild(helpBar);
  help.appendChild(helpBody);
  root.appendChild(help);
  const history = [];

  function openHelp(target) {
    const last = history[history.length - 1];
    if (last !== target) { history.push(target); }
    drawHelp();
  }

  /**
   * The value a setting shows now: the open note type's block for its own numbers, else the
   * settings every note type shares.
   * @param {string} target The setting key.
   * @return {*}
   */
  function shownFor(target) {
    const editor = editors[noteTypes.selected()];
    if (editor && target in editor.state.thresholds) { return editor.state.thresholds[target]; }
    return readers[target] ? readers[target]() : null;
  }

  function drawHelp() {
    const target = history[history.length - 1];
    send("help", {kind: "setting", target: target, shown: shownFor(target)},
      function (res) {
        if (!res || !res.html) { return; }
        // Python drew it from the explanation's Markdown, every word escaped.
        helpBody.innerHTML = res.html;
        helpBack.disabled = history.length < 2;
        help.hidden = false;
        helpBody.scrollTop = 0;
      });
  }

  helpBack.addEventListener("click", function () {
    if (history.length > 1) {
      history.pop();
      drawHelp();
    }
  });
  helpClose.addEventListener("click", function () { help.hidden = true; });

  /** Open the guide page `href` points at: Python opens it in the guide viewer. */
  function openTerm(href) {
    send("guide-link", {href: href}, null);
  }

  // A link to an explanation, wherever it is: a setting's name, a term in a text.
  document.addEventListener("click", function (ev) {
    const target = ev.target && ev.target.closest ? ev.target : null;
    const link = target ? target.closest(".ms-link") || target.closest(".omnia-guide-link") : null;
    if (!link || link.disabled) { return; }
    ev.preventDefault();
    const href = link.getAttribute("data-href") || "";
    if (href.indexOf("setting:") === 0) {
      openHelp(href.slice("setting:".length));
    } else if (href) {
      openTerm(href);
    }
  });

  // --- saving ----------------------------------------------------------------------------
  /**
   * What the learner did, as each save sends it: the listed note types, those of them switched
   * off, the shared settings, and the blocks. A note type's block goes with it while it differs
   * from what it opened on, and for good once a save kept it.
   * @return {!Object}
   */
  function edit() {
    const opened = {};
    Object.keys(editors).forEach(function (name) {
      const editor = editors[name];
      if (editor.saved || JSON.stringify(editor.state) !== editor.initial) {
        opened[name] = editor.state;
      }
    });
    const chosen = noteTypes.ordered();
    return {
      chosen: chosen,
      off: chosen.filter(function (name) { return !!off[name]; }),
      global: readGlobal(),
      noteTypes: opened,
    };
  }

  // Each global setting's name, for the toast.
  const labels = {};
  P.global.forEach(function (row) { labels[row.key] = row.label; });

  /** What the toast says a save changed: one name when it was one thing, else "Saved". */
  function summary(before, after) {
    const changed = [];
    Object.keys(after.global).forEach(function (key) {
      if (before.global[key] !== after.global[key]) { changed.push(labels[key]); }
    });
    after.chosen.concat(before.chosen).forEach(function (name) {
      const moved = (before.chosen.indexOf(name) < 0) !== (after.chosen.indexOf(name) < 0);
      if (moved && changed.indexOf(name) < 0) { changed.push(name); }
    });
    after.off.concat(before.off).forEach(function (name) {
      const switched = (before.off.indexOf(name) < 0) !== (after.off.indexOf(name) < 0);
      if (switched && changed.indexOf(name) < 0) { changed.push(name); }
    });
    Object.keys(after.noteTypes).forEach(function (name) {
      const was = name in before.noteTypes ?
        JSON.stringify(before.noteTypes[name]) : editors[name].initial;
      if (was !== JSON.stringify(after.noteTypes[name]) && changed.indexOf(name) < 0) {
        changed.push(name);
      }
    });
    return changed.length === 1 ?
      t("{setting} — saved", "{setting} — đã lưu", {setting: changed[0]}) :
      t("Saved", "Đã lưu");
  }

  const saver = omniaAutoSave({
    read: function () { return JSON.parse(JSON.stringify(edit())); },
    send: function (data, done) {
      send("save", {edit: data}, function (answer) {
        if (answer && answer.saved) {
          Object.keys(data.noteTypes).forEach(function (name) { editors[name].saved = true; });
        }
        done(answer);
      });
    },
    summary: summary,
    status: status,
  });

  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && String(ev.key).toLowerCase() === "s") {
      ev.preventDefault();
      saver.flush();
    } else if (ev.key === "Escape" && !help.hidden) {
      help.hidden = true;
    }
  });

  // Drawn anew after an Undo: on the note type that was on screen (P.shown), the first one only
  // when it is no longer in the list.
  const listed = noteTypes.ordered();
  noteTypes.select(listed.indexOf(P.shown) >= 0 ? P.shown : (listed.length ? listed[0] : null));
  // Asked by the settings window before it closes or switches the language: what still waits
  // to be saved is saved, then `then` runs.
  window.omniaFlush = saver.flush;
  // The settings window's Undo put back what a save of this page replaced: drawn anew from what
  // is stored, on the note type on screen.
  window.omniaRestored = function () {
    send("revert", {note_type: noteTypes.selected() || "", tabs: chosenTabs}, null);
  };
  // A language switch draws the page anew: each note type's card template on screen is kept.
  window.omniaPlace = function () { return {tabs: chosenTabs}; };
  window.omniaRestorePlace = function (place) {
    if (!place || !place.tabs) { return; }
    Object.assign(chosenTabs, place.tabs);
    Object.keys(editors).forEach(function (name) { editors[name].select(chosenTabs[name]); });
  };
})();
