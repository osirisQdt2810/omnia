  /**
   * Settings form — a view switch on a row (`views`) and a view's sub-tabs (`views.subtabs`,
   * ConfigField.view / subtab): which of the form's rows are on screen. A way of looking,
   * never a setting: nothing here is saved with the form. The view opens on the first each
   * time; the sub-tab picked in a view is remembered in this viewer. Shared like 05-form,
   * whose `buildForm` calls `linkViews` and `linkSubtabs` once a form is drawn.
   */

  // Where the sub-tab picked in each view is kept: this page's own storage, never config.
  const SUBTAB_KEY = "omnia.settings.subtab";

  /**
   * Press option `value` of a segmented control, as a click would (nothing when it is on it
   * already, or offers no such option).
   * @param {!Element} node The control's element.
   * @param {!Array<string>} choices Its options, in order.
   * @param {string} value
   */
  function pressSegment(node, choices, value) {
    const button = node.querySelectorAll(".omnia-seg-btn")[choices.indexOf(value)];
    if (button && button.getAttribute("aria-pressed") !== "true") {
      button.dispatchEvent(new Event("click", {bubbles: true}));
    }
  }

  /**
   * Set or clear a mark attribute on `node`.
   * @param {!Element} node
   * @param {string} name
   * @param {boolean} on
   */
  function markIf(node, name, on) {
    if (on) {
      node.setAttribute(name, "");
    } else {
      node.removeAttribute(name);
    }
  }

  /**
   * Show the rows of the view each view switch (`views`) is on, and follow it. A row of another
   * view is set aside (`data-view-off`), whatever its own switch holds, and comes back as it
   * was; away from its first view, the switch's own row keeps only its label and the switch
   * (`data-view-away`). Separate from `hidden`, which a row's `requires` owns. Each row of a
   * view can put its view on screen (`_reveal`: a search result pointing at it). Nothing here
   * is saved.
   * @param {!Array<!Object>} fields The field payloads.
   * @param {!Object<string, !Object>} rows The built rows, by key.
   * @param {!Object} form The form being built: its `views` get each switch, by key.
   */
  function linkViews(fields, rows, form) {
    fields.forEach(function (lead) {
      const views = rows[lead.key] && rows[lead.key].views;
      if (!views) {
        return;
      }
      const options = lead.views.options;
      const show = function (value) { pressSegment(views.node, options, value); };
      form.views[lead.key] = {read: views.read, show: show};
      const follow = function () {
        const shown = views.read();
        markIf(rows[lead.key].node, "data-view-away", shown !== options[0]);
        fields.forEach(function (field) {
          if (field.view === lead.key && rows[field.key]) {
            markIf(rows[field.key].node, "data-view-off", field.viewValue !== shown);
          }
        });
      };
      fields.forEach(function (field) {
        if (field.view === lead.key && rows[field.key]) {
          rows[field.key].node._reveal = function () { show(field.viewValue); };
        }
      });
      views.node.addEventListener("click", follow);
      follow();
    });
  }

  /**
   * The views each switch of `form` shows now, by its row's key (`showViews` puts them back).
   * @param {!Object} form What `buildForm` returned.
   * @return {!Object<string, string>}
   */
  function shownViews(form) {
    const shown = {};
    Object.keys(form.views || {}).forEach(function (key) { shown[key] = form.views[key].read(); });
    return shown;
  }

  /**
   * Put each switch of `form` back on the view `shown` names (a form drawn again in place).
   * @param {!Object} form What `buildForm` returned.
   * @param {!Object<string, string>} shown What `shownViews` read.
   */
  function showViews(form, shown) {
    Object.keys(shown).forEach(function (key) {
      if (form.views[key]) {
        form.views[key].show(shown[key]);
      }
    });
  }

  /**
   * The sub-tab picked in each view, by "<switch key>=<view>", as stored in this viewer (none
   * when storage is unavailable).
   * @return {!Object<string, string>}
   */
  function storedSubtabs() {
    try {
      return JSON.parse(window.localStorage.getItem(SUBTAB_KEY) || "{}") || {};
    } catch (e) {
      return {};
    }
  }

  /**
   * Remember sub-tab `name` for the view at `place` in this viewer.
   * @param {string} place "<switch key>=<view>".
   * @param {string} name
   */
  function storeSubtab(place, name) {
    const stored = storedSubtabs();
    stored[place] = name;
    try {
      window.localStorage.setItem(SUBTAB_KEY, JSON.stringify(stored));
    } catch (e) {
      // Storage refused: the tab still shows, only not remembered.
    }
  }

  /**
   * Whether `field` acts under a switch on another sub-tab of its own view: that switch is
   * not on screen with it, so the row is greyed while it is off rather than hidden.
   * @param {!Object} field A field payload.
   * @param {!Object<string, !Object>} byKey The field payloads, by key.
   * @return {boolean}
   */
  function acrossTabs(field, byKey) {
    const parent = field.requires ? byKey[field.requires] : null;
    return !!(field.subtab && parent && parent.subtab && parent.view === field.view &&
      parent.viewValue === field.viewValue && parent.subtab !== field.subtab);
  }

  /**
   * Draw the sub-tabs of every view that has some (`views.subtabs`) and show one tab's rows at
   * a time.
   * @param {!Array<!Object>} fields The field payloads.
   * @param {!Object<string, !Object>} rows The built rows, by key.
   */
  function linkSubtabs(fields, rows) {
    const byKey = {};
    fields.forEach(function (field) { byKey[field.key] = field; });
    fields.forEach(function (lead) {
      const views = rows[lead.key] && rows[lead.key].views;
      const subtabs = lead.views && lead.views.subtabs;
      if (!views || !subtabs) {
        return;
      }
      Object.keys(subtabs).forEach(function (view) {
        subtabStrip(lead, view, subtabs[view], fields, rows, byKey);
      });
    });
  }

  /**
   * One view's sub-tabs, drawn as a segmented control right under its switch's row and shown
   * while that view is: the rows of the other tabs are set aside (`data-subtab-off`), as
   * another view's are. The tab picked is remembered in this viewer, else the first is shown.
   * A tab whose switch is off (or not freed itself) is dimmed (`data-dimmed`), still open. A
   * row whose switch is on another tab is greyed while its chain keeps it off
   * (`data-across-off`), with a line naming the switch to turn on first and its tab; it keeps
   * its place and its value. On a tab that says so (`hides`), one line stands for the rows
   * its switch keeps off.
   * @param {!Object} lead The view switch's field payload.
   * @param {string} view The view the tabs split.
   * @param {!Array<{name: string, label: string, switch: string, hides: boolean}>} tabs In order.
   * @param {!Array<!Object>} fields The field payloads.
   * @param {!Object<string, !Object>} rows The built rows, by key.
   * @param {!Object<string, !Object>} byKey The field payloads, by key.
   */
  function subtabStrip(lead, view, tabs, fields, rows, byKey) {
    const leadRow = rows[lead.key].node;
    const views = rows[lead.key].views;
    const names = tabs.map(function (tab) { return tab.name; });
    const place = lead.key + "=" + view;
    const stored = storedSubtabs()[place];
    let current = names.indexOf(stored) >= 0 ? stored : names[0];
    const control = segmentedControl({
      value: current,
      choices: names,
      choiceLabels: tabs.map(function (tab) { return tab.label; }),
    });
    const viewLabel = lead.views.labels[lead.views.options.indexOf(view)] || "";
    control.node.setAttribute("aria-label", viewLabel);
    const strip = el("div", "omnia-subtabs");
    strip.setAttribute("data-view", view);
    strip.appendChild(control.node);
    leadRow.parentNode.insertBefore(strip, leadRow.nextSibling);
    const instead = el("div", "omnia-subtab-off");
    instead.hidden = true;
    strip.appendChild(instead);
    const buttons = control.node.querySelectorAll(".omnia-seg-btn");
    const members = fields.filter(function (field) {
      return field.view === lead.key && field.viewValue === view && rows[field.key];
    });
    const tabOf = function (field) { return field.subtab || names[0]; };
    const across = members.filter(function (field) { return acrossTabs(field, byKey); });
    const reasons = {};
    across.forEach(function (field) {
      const reason = el("div", "omnia-field-reason");
      reason.hidden = true;
      rows[field.key].node.appendChild(reason);
      reasons[field.key] = reason;
    });
    const freed = function (key) {
      return !!rows[key] && !!rows[key].read() && blockerOf(key, byKey, rows) === null;
    };
    // The switch to turn on first: the top-most one that is off up `key`'s chain (turning on
    // a nearer one would not free the row yet).
    const firstOff = function (key) {
      let found = null;
      const seen = {};
      for (let at = blockerOf(key, byKey, rows); at !== null && !seen[at];
        at = blockerOf(at, byKey, rows)) {
        seen[at] = true;
        found = at;
      }
      return found;
    };
    const follow = function () {
      strip.hidden = views.read() !== view;
      const shown = tabs[names.indexOf(current)];
      const off = !!shown.hides && !freed(shown.switch) ? byKey[shown.switch] : null;
      members.forEach(function (field) {
        markIf(rows[field.key].node, "data-subtab-off", tabOf(field) !== current ||
          (!!off && across.indexOf(field) >= 0));
      });
      instead.hidden = !off;
      instead.textContent = off ? t(
        "Nothing here yet: turn on “{name}” in {tab} first.",
        "Chưa có gì ở đây: hãy bật “{name}” ở {tab} trước.",
        {name: off.label, tab: tabs[names.indexOf(tabOf(off))].label}
      ) : "";
      tabs.forEach(function (tab, index) {
        const dim = !!tab.switch && !freed(tab.switch);
        markIf(buttons[index], "data-dimmed", dim);
        buttons[index].title = dim ? t("“{name}” is off", "“{name}” đang tắt",
          {name: byKey[tab.switch].label}) : "";
      });
      across.forEach(function (field) {
        const blocker = firstOff(field.key);
        const row = rows[field.key].node;
        if (blocker === null) {
          row.removeAttribute("data-across-off");
          reasons[field.key].hidden = true;
          return;
        }
        row.setAttribute("data-across-off", "");
        const at = byKey[blocker];
        const tab = at && at.view === lead.key && at.viewValue === view
          ? tabs[names.indexOf(tabOf(at))] : null;
        reasons[field.key].textContent = tab ? t(
          "Turn on “{name}” in {tab} to use this", "Bật “{name}” ở {tab} để dùng mục này",
          {name: at.label, tab: tab.label}
        ) : t("Turn on “{name}” to use this", "Bật “{name}” để dùng mục này",
          {name: at ? at.label : blocker});
        reasons[field.key].hidden = false;
      });
    };
    const pick = function (name) {
      pressSegment(control.node, names, name);
    };
    control.node.addEventListener("click", function () {
      const picked = control.read();
      if (picked !== current) {
        current = picked;
        storeSubtab(place, current);
      }
      follow();
    });
    views.node.addEventListener("click", follow);
    // The switches a tab or a greyed row waits for, and the ones above them: followed as
    // `linkRequires` follows one.
    const watched = {};
    const watch = function (key) {
      for (; key && byKey[key] && !watched[key]; key = byKey[key].requires) {
        watched[key] = true;
      }
    };
    tabs.forEach(function (tab) { watch(tab.switch); });
    across.forEach(function (field) { watch(field.requires); });
    Object.keys(watched).forEach(function (key) {
      if (rows[key] && rows[key].node) {
        ["change", "click", "keyup", "input"].forEach(function (type) {
          rows[key].node.addEventListener(type, follow);
        });
      }
    });
    // A search result on a row of this view puts the view and then the row's tab on screen.
    members.forEach(function (field) {
      const node = rows[field.key].node;
      const toView = node._reveal;
      node._reveal = function () {
        if (toView) {
          toView();
        }
        pick(tabOf(field));
      };
    });
    follow();
  }
