/**
 * @fileoverview The note types a settings page manages: a list of the chosen ones, and a box that
 * adds one of the collection's others by name. Shared by the pages that keep settings per note
 * type (Memory Stages, Note Maintenance), prepended to their own script by their builder; the
 * decisions are the same as gui/shell/kit/note_type_selection.py's.
 *
 * Each row has the icon buttons of the settings window's Note types popover (row-action.js,
 * which must come before it): ✕ removes it; a page that offers them (`actions`) also gets On/Off
 * (a row switched off is greyer) and Copy to, on the note types the collection has. A click on
 * the row's name selects it. The chosen ones are listed in the collection's order, then the ones
 * it lacks (renamed, deleted, another device's), marked: their settings are kept. A typed name is
 * added when it is one of the others exactly (any case), or the only one containing what was
 * typed.
 */

/**
 * Draw a note type list.
 * @param {{collection: !Array<string>, chosen: !Array<string>, missing: !Array<string>,
 *     texts: {title: string, search: string, add: string, empty: string, remove: string,
 *     missingSuffix: string, missingTip: string, hint: string, on: (string|undefined),
 *     turnOff: (string|undefined), turnOn: (string|undefined), copy: (string|undefined)},
 *     actions: ({isOn: function(string): boolean, onSwitch: function(string),
 *     onCopy: function(string, !Element)}|undefined),
 *     onSelect: function(?string), onChange: function()}} options What to list, its words,
 *     the On/Off and Copy to a page offers (`onSwitch` is told before the row is drawn again;
 *     `onCopy` is handed the button pressed), and who is told when the selected note type or
 *     the list changes.
 * @return {{node: !Element, ordered: function(): !Array<string>, select: function(?string),
 *     selected: function(): ?string}}
 */
function noteTypeList(options) {
  const collection = options.collection;
  const missing = new Set(options.missing);
  const texts = options.texts;
  let chosen = options.chosen.slice();
  let selected = null;

  function make(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) { node.className = cls; }
    if (text !== undefined && text !== null) { node.textContent = String(text); }
    return node;
  }

  const root = make("div", "ntl");
  root.appendChild(make("h2", "ntl-title", texts.title));
  const list = make("div", "ntl-list");
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", texts.title);
  root.appendChild(list);
  const empty = make("p", "ntl-empty", texts.empty);
  root.appendChild(empty);
  const adder = make("div", "ntl-add");
  const input = make("input", "ntl-add-input");
  input.type = "text";
  input.placeholder = texts.search;
  input.setAttribute("aria-label", texts.search);
  // Its own id (counted on the function: how many lists this document has drawn), so a second
  // list on the page never offers this one's suggestions.
  noteTypeList.drawn = (noteTypeList.drawn || 0) + 1;
  const addable = make("datalist");
  addable.id = "ntl-addable-" + noteTypeList.drawn;
  input.setAttribute("list", addable.id);
  const addButton = make("button", "ntl-btn", texts.add);
  addButton.type = "button";
  adder.appendChild(input);
  adder.appendChild(addable);
  adder.appendChild(addButton);
  root.appendChild(adder);
  if (texts.hint) { root.appendChild(make("p", "ntl-hint", texts.hint)); }
  // What a note type marked "not in this collection" is, said once under the list.
  const missingHint = make("p", "ntl-hint", texts.missingTip);
  root.appendChild(missingHint);

  /** @return {!Array<string>} The chosen ones: the collection's in its order, then the rest. */
  function ordered() {
    const present = collection.filter(function (name) { return chosen.indexOf(name) >= 0; });
    return present.concat(chosen.filter(function (name) { return collection.indexOf(name) < 0; }));
  }

  /** @return {!Array<string>} The collection's note types not chosen yet. */
  function offered() {
    return collection.filter(function (name) { return chosen.indexOf(name) < 0; });
  }

  /**
   * A row's icon buttons: On/Off and Copy to (a page's `actions`, on a note type the
   * collection has), then ✕.
   * @param {string} name
   * @return {!Element}
   */
  function buttons(name) {
    const acts = make("div", "omnia-nt-acts");
    const actions = options.actions;
    if (actions && !missing.has(name)) {
      const on = actions.isOn(name);
      const power = omniaRowAction("omnia-nt-switch", OMNIA_ROW_ICONS.power,
        on ? texts.turnOff : texts.turnOn, function () {
          actions.onSwitch(name);
          draw();
        });
      // A toggle's name stays put; aria-pressed says its state (the tip says both).
      power.setAttribute("aria-label", texts.on);
      power.setAttribute("aria-pressed", String(on));
      acts.appendChild(power);
      const copy = omniaRowAction("omnia-nt-copy", OMNIA_ROW_ICONS.copy, texts.copy,
        function (button) { actions.onCopy(name, button); });
      copy.setAttribute("aria-haspopup", "dialog");
      copy.setAttribute("aria-expanded", "false");
      acts.appendChild(copy);
    }
    acts.appendChild(omniaRowAction("omnia-nt-remove ntl-item-remove", OMNIA_ROW_ICONS.remove,
      texts.remove, function () { remove(name); }));
    return acts;
  }

  function draw() {
    list.textContent = "";
    ordered().forEach(function (name) {
      const item = make("div", "ntl-item");
      item.setAttribute("aria-selected", String(name === selected));
      const pick = make("button", "ntl-item-name",
        missing.has(name) ? name + texts.missingSuffix : name);
      pick.type = "button";
      pick.setAttribute("role", "option");
      if (missing.has(name)) { item.setAttribute("data-state", "missing"); }
      if (options.actions && !missing.has(name) && !options.actions.isOn(name)) {
        item.setAttribute("data-off", "true");
      }
      pick.addEventListener("click", function () { select(name); });
      item.appendChild(pick);
      item.appendChild(buttons(name));
      list.appendChild(item);
    });
    empty.hidden = chosen.length > 0;
    missingHint.hidden = !chosen.some(function (name) { return missing.has(name); });
    addable.textContent = "";
    offered().forEach(function (name) {
      const option = make("option");
      option.value = name;
      addable.appendChild(option);
    });
  }

  /**
   * The note type `text` names among those offered: an exact name (any case), else the one
   * name containing it.
   * @param {string} text
   * @return {?string}
   */
  function resolve(text) {
    const needle = text.trim().toLowerCase();
    if (!needle) { return null; }
    const matches = offered().filter(function (name) {
      return name.toLowerCase().indexOf(needle) >= 0;
    });
    const exact = matches.filter(function (name) { return name.toLowerCase() === needle; });
    if (exact.length) { return exact[0]; }
    return matches.length === 1 ? matches[0] : null;
  }

  function add() {
    const name = resolve(input.value);
    if (!name) { return; }
    chosen.push(name);
    input.value = "";
    select(name);
    options.onChange();
  }

  function remove(name) {
    const at = ordered().indexOf(name);
    chosen = chosen.filter(function (each) { return each !== name; });
    if (selected === name) {
      const next = ordered();
      select(next.length ? next[Math.min(at, next.length - 1)] : null);
    } else {
      draw();
    }
    options.onChange();
  }

  /** @param {?string} name The note type to select (its editor is shown), or none. */
  function select(name) {
    selected = name;
    draw();
    options.onSelect(name);
  }

  addButton.addEventListener("click", add);
  input.addEventListener("keydown", function (ev) {
    if (ev.key === "Enter") {
      ev.preventDefault();
      add();
    }
  });
  draw();
  return {
    node: root,
    ordered: ordered,
    select: select,
    selected: function () { return selected; },
  };
}
