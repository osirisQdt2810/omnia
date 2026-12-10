  /**
   * Settings form — applying a form's changes as they are made, and the toast that offers Undo.
   * Shared like 03-controls: the page that includes it says what saving a form means.
   *
   * A change is saved half a second after the last one (UI_DESIGN §6.4): long enough that a
   * drag or a word being typed is one save, short enough that closing the window loses nothing.
   * What was saved is said in a toast with Undo, which stays five seconds — longer while the
   * pointer or the focus is on it. Ctrl+S (⌘S on macOS) saves at once; Ctrl+Z (⌘Z) undoes the
   * last save while the focus is not in a text box, where it undoes the typing instead.
   *
   * A change is noticed from the page's own events — whatever was typed, picked, pressed or
   * dragged — and only a form whose values then differ from what was last saved is saved, so
   * looking at a setting, or a click that changes nothing, sends nothing.
   */

  const SAVE_DELAY_MS = 500;
  const TOAST_MS = 5000;

  // The forms being kept saved now, each poked by every event that may have changed one.
  let appliers = [];
  ["input", "change", "click", "keyup", "mouseup"].forEach(function (type) {
    document.addEventListener(type, pokeAll);
  });

  /** Something may have changed a form: each one that now differs saves in a moment. */
  function pokeAll() {
    appliers.forEach(function (applier) { applier.poke(); });
  }

  /**
   * Keep `form` saved as it changes.
   * @param {!Object} form What `buildForm` returned.
   * @param {{save: function(!Object, function(string)),
   *     saved: function(!Object, !Object), refused: function(string)}} how
   *     `save(values, done)` sends the values and calls `done("")` once kept, or `done(reason)`
   *     when refused; `saved(before, after)` follows a save that was kept; `refused(reason)`
   *     one that was not — the values stay on screen, and the next change tries again.
   * @return {{flush: function(function()=), pending: function(): boolean, stop: function()}}
   */
  function autoApply(form, how) {
    let saved = JSON.stringify(formValues(form));
    let timer = null;
    let inFlight = false;
    let waiting = [];

    const changed = function () {
      return JSON.stringify(formValues(form)) !== saved;
    };

    const applier = {
      /** Something happened on the page: save in a moment if this form now differs. */
      poke: function () {
        if (!changed()) {
          return;
        }
        window.clearTimeout(timer);
        timer = window.setTimeout(function () { applier.flush(); }, SAVE_DELAY_MS);
      },
      /** Save now if anything is unsaved; `then` runs once nothing is (saved or refused). */
      flush: function (then) {
        window.clearTimeout(timer);
        timer = null;
        if (then) { waiting.push(then); }
        if (inFlight) {
          return;  // the answer to the save in flight comes back here, and goes again
        }
        if (!changed()) {
          const done = waiting;
          waiting = [];
          done.forEach(function (cb) { cb(); });
          return;
        }
        const before = JSON.parse(saved);
        const values = formValues(form);
        inFlight = true;
        how.save(values, function (reason) {
          inFlight = false;
          if (reason) {
            // Nothing of this change was kept: its toast words must not name a later save,
            // and an earlier save's toast must not offer its Undo over the refusal.
            nextSaveText = "";
            hideToast();
            how.refused(reason);
            const done = waiting;
            waiting = [];
            done.forEach(function (cb) { cb(); });
            return;
          }
          saved = JSON.stringify(values);
          how.saved(before, values);
          applier.flush();  // a change made while this one was being saved
        });
      },
      /** @return {boolean} Whether a change waits to be saved, or is being saved. */
      pending: function () {
        return timer !== null || inFlight || changed();
      },
      /** Stop watching this form (it is being taken off the page). */
      stop: function () {
        window.clearTimeout(timer);
        timer = null;
        appliers = appliers.filter(function (other) { return other !== applier; });
      },
    };
    appliers.push(applier);
    return applier;
  }

  /**
   * Save every form with an unsaved change, now.
   * @param {function()=} then Runs once every form is saved (or refused).
   */
  function flushAll(then) {
    let left = appliers.length;
    const one = function () {
      left -= 1;
      if (left === 0 && then) {
        then();
      }
    };
    if (!left) {
      if (then) { then(); }
      return;
    }
    appliers.slice().forEach(function (applier) { applier.flush(one); });
  }

  // The window is being closed — by its title bar, Esc or a Close button: what is still waiting
  // is saved first, and then the page says the window may go (`close`). Python asks this before
  // any close (WebDialog's save_before_close), and closes anyway if no answer comes.
  window.omniaBeforeClose = function () {
    flushAll(function () { send("close", {}, null); });
  };

  // The toast: what was just saved, and the way back. One for the page, made the first time.
  let toastTimer = null;
  let toastHeld = false;
  let toastUndo = null;

  /** @return {!Element} The page's toast. */
  function toastNode() {
    let node = document.getElementById("omnia-toast");
    if (node) {
      return node;
    }
    node = el("div", "omnia-toast");
    node.id = "omnia-toast";
    node.setAttribute("role", "status");
    node.setAttribute("aria-live", "polite");
    node.hidden = true;
    node.appendChild(el("span", "omnia-toast-text"));
    const undo = el("button", "omnia-toast-undo", t("Undo", "Hoàn tác"));
    undo.type = "button";
    undo.addEventListener("click", function () { undoLast(); });
    node.appendChild(undo);
    // It stays while it is being read or reached for.
    const hold = function (on) {
      return function () {
        toastHeld = on;
        if (!on) { scheduleHide(); }
      };
    };
    node.addEventListener("mouseenter", hold(true));
    node.addEventListener("mouseleave", hold(false));
    node.addEventListener("focusin", hold(true));
    node.addEventListener("focusout", hold(false));
    document.body.appendChild(node);
    return node;
  }

  function scheduleHide() {
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      if (!toastHeld) { hideToast(); }
    }, TOAST_MS);
  }

  function hideToast() {
    const node = document.getElementById("omnia-toast");
    if (node) { node.hidden = true; }
    toastUndo = null;
  }

  /**
   * Say `text`, with Undo when `undo` is given (it then also answers Ctrl+Z / ⌘Z).
   * @param {string} text
   * @param {?function()=} undo
   */
  function toast(text, undo) {
    const node = toastNode();
    node.querySelector(".omnia-toast-text").textContent = text;
    node.querySelector(".omnia-toast-undo").hidden = !undo;
    toastUndo = undo || null;
    node.hidden = false;
    scheduleHide();
  }

  /** @return {boolean} Whether there was a save to undo (it is then being undone). */
  function undoLast() {
    const undo = toastUndo;
    if (!undo) {
      return false;
    }
    hideToast();
    undo();
    return true;
  }

  // What the next save's toast says instead (a card unticked in a map says what went), or "".
  let nextSaveText = "";

  /**
   * Say `text` in the toast of the next save, instead of the setting's name ("" forgets it).
   * @param {string} text
   */
  function noteNextSave(text) {
    nextSaveText = text;
  }

  /**
   * What a toast says a save changed: what `noteNextSave` asked for, else the setting's name
   * when it was one setting, else "Saved".
   * @param {!Object} before The values as they were.
   * @param {!Object} after The values saved.
   * @param {!Object<string, string>} names Each setting's label, by key.
   * @return {string}
   */
  function savedText(before, after, names) {
    if (nextSaveText) {
      const text = nextSaveText;
      nextSaveText = "";
      return text;
    }
    const keys = Object.keys(after).filter(function (key) {
      return JSON.stringify(before[key]) !== JSON.stringify(after[key]);
    });
    if (keys.length === 1 && names[keys[0]]) {
      return t("{setting} — saved", "{setting} — đã lưu", {setting: names[keys[0]]});
    }
    return t("Saved", "Đã lưu");
  }

  /**
   * Each setting's label in `fields`, by key, for the toast.
   * @param {!Array<!Object>} fields The field payloads.
   * @return {!Object<string, string>}
   */
  function namesOf(fields) {
    const names = {};
    fields.forEach(function (field) { names[field.key] = field.label; });
    return names;
  }

  document.addEventListener("keydown", function (ev) {
    if (!(ev.ctrlKey || ev.metaKey) || ev.altKey) {
      return;
    }
    const key = String(ev.key || "").toLowerCase();
    if (key === "s") {
      ev.preventDefault();
      flushAll();
      return;
    }
    // In a text box, Ctrl+Z undoes the typing; elsewhere, the last save.
    const typing = ev.target && /^(INPUT|TEXTAREA)$/.test(ev.target.tagName || "") &&
      ev.target.type !== "checkbox" && ev.target.type !== "range";
    if (key === "z" && !ev.shiftKey && !typing && undoLast()) {
      ev.preventDefault();
    }
  });
