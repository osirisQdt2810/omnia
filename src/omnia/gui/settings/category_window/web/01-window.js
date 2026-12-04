/**
 * @fileoverview A category's settings window — part 1 of 2 of its own script: the bridge and the
 * tabs. This fragment OPENS the IIFE; gui/settings/category_window/html.py concatenates it, the
 * settings FORM (gui/settings/web: 03-controls, 04-bands, 05-form) and 09-window, which closes
 * it. Words this script writes itself go through `t()` (web/i18n.js).
 */

(function () {
  /**
   * Post an Omnia envelope to Python via the WebDialog bridge.
   * @param {string} op The op name.
   * @param {!Object} data The op payload.
   * @param {?function(*)} cb Callback resolved with the handler's return value.
   */
  function send(op, data, cb) {
    pycmd("omnia:" + JSON.stringify({plugin: "settings", op: op, data: data}), cb);
  }

  const tabs = Array.prototype.slice.call(document.querySelectorAll(".omnia-tab"));

  /**
   * Show one tab's settings and hide the others'.
   * @param {string} id The section's plugin id (`data-tab`).
   */
  function showTab(id) {
    tabs.forEach(function (tab) {
      const on = tab.getAttribute("data-tab") === id;
      tab.setAttribute("aria-selected", String(on));
      tab.tabIndex = on ? 0 : -1;
    });
    document.querySelectorAll(".omnia-tab-panel").forEach(function (panel) {
      panel.hidden = panel.getAttribute("data-tab") !== id;
    });
  }

  // A tab list is one stop for Tab; the arrow keys move between its tabs.
  tabs.forEach(function (tab, index) {
    tab.addEventListener("click", function () { showTab(tab.getAttribute("data-tab")); });
    tab.addEventListener("keydown", function (ev) {
      const step = {ArrowRight: 1, ArrowLeft: -1}[ev.key];
      if (step === undefined) {
        return;
      }
      ev.preventDefault();
      const next = tabs[(index + step + tabs.length) % tabs.length];
      showTab(next.getAttribute("data-tab"));
      next.focus();
    });
  });
