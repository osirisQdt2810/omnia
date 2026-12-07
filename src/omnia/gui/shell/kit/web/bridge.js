/**
 * @fileoverview The one way an Omnia page sends an op to Python: `omniaSend`.
 *
 * Prepended to a page bundle by `gui/shell/kit/assets.with_sender`. Every page used to carry its own copy
 * of "wait for the bridge"; one of them (Smart Notes) had none and threw on an early send.
 *
 * Anki injects `pycmd` at DocumentReady and defines it only once its QWebChannel connects,
 * which is AFTER a page's inline script first runs; a page that loads its data at once (the
 * settings window reopened on a pane, the AI settings on a tab) would throw a ReferenceError
 * and draw nothing. A send made too early is retried shortly instead, for a bounded time: the
 * bridge connects within moments, or the page is not inside Anki at all, which is said in the
 * console rather than dropped silently. A page drawn in a pane's frame is given its `pycmd` by
 * the frame's own bridge (gui/shell/kit/embedded/frames.py), before any of its scripts run.
 */

/**
 * Post an Omnia envelope to Python.
 * @param {string} namespace Whose op it is (the page's router name: "settings", "ai_settings").
 * @param {string} op The op name.
 * @param {!Object} data The op payload.
 * @param {?function(*)=} cb Called with the handler's return value.
 * @param {number=} tries How many times this send has already waited (internal).
 */
function omniaSend(namespace, op, data, cb, tries) {
  if (typeof pycmd !== "function") {
    if ((tries || 0) < 200) {
      window.setTimeout(function () {
        omniaSend(namespace, op, data, cb, (tries || 0) + 1);
      }, 50);
    } else {
      console.warn(namespace + ": the Anki bridge never connected; dropped op " + op);
    }
    return;
  }
  pycmd("omnia:" + JSON.stringify({plugin: namespace, op: op, data: data}), cb);
}
