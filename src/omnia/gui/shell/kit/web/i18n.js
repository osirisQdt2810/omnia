/**
 * @fileoverview Omnia's interface language inside a page: `t()` and the static-text pass.
 *
 * Prepended to every page bundle by `gui/shell/kit/assets.with_i18n`, right after
 * `window.__OMNIA_LANG = "en" | "vi"` (the language Python rendered the page in), and followed
 * by one `applyStaticText(document.body)` over the static template. Both names are globals on
 * purpose: every bundle reads them, so a bundle must never declare a local `t` of its own —
 * the bundle lint (`id-denylist`) refuses one, since it would silently shadow this.
 */

/**
 * The current language's half of a pair, with `{name}` placeholders filled from `params`.
 * The Vietnamese half falls back to the English one when it is empty.
 * @param {string} en The English text (the source).
 * @param {string} vi The Vietnamese text.
 * @param {?Object=} params Values for `{name}` placeholders.
 * @return {string}
 */
// eslint-disable-next-line id-denylist
function t(en, vi, params) {
  const text = window.__OMNIA_LANG === "vi" && vi ? vi : en;
  if (!params) {
    return text;
  }
  return String(text).replace(/\{(\w+)\}/g, function (whole, key) {
    return Object.prototype.hasOwnProperty.call(params, key) ? String(params[key]) : whole;
  });
}

/**
 * Put the Vietnamese of a static template in place, once, at load.
 *
 * A static element carries its Vietnamese beside its English: `data-vi` (its text),
 * `data-vi-html` (its markup), `data-vi-title`, `data-vi-placeholder`, `data-vi-aria-label`,
 * `data-vi-alt`.
 * In English nothing changes. `data-vi` REPLACES the element's text, children included, so it
 * belongs on the innermost element that holds the words (`<span data-vi="Lưu">Save</span>`).
 * @param {?Element} root Where to look (the element itself included).
 */
function applyStaticText(root) {
  if (window.__OMNIA_LANG !== "vi" || !root || !root.querySelectorAll) {
    return;
  }
  const apply = {
    "data-vi": function (node, vi) { node.textContent = vi; },
    "data-vi-html": function (node, vi) { node.innerHTML = vi; },
    "data-vi-title": function (node, vi) { node.setAttribute("title", vi); },
    "data-vi-placeholder": function (node, vi) { node.setAttribute("placeholder", vi); },
    "data-vi-aria-label": function (node, vi) { node.setAttribute("aria-label", vi); },
    "data-vi-alt": function (node, vi) { node.setAttribute("alt", vi); },
  };
  Object.keys(apply).forEach(function (attr) {
    const nodes = Array.prototype.slice.call(root.querySelectorAll("[" + attr + "]"));
    if (root.hasAttribute && root.hasAttribute(attr)) {
      nodes.unshift(root);
    }
    nodes.forEach(function (node) {
      const vi = node.getAttribute(attr);
      if (vi) {
        apply[attr](node, vi);
      }
    });
  });
}
