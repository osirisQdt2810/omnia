/**
 * @fileoverview A guide page drawn as tabs: `OmniaGuideTabs.draw(container, payload, options)`.
 *
 * One renderer for every place a guide is read inside a page: a feature's pane (the settings
 * page's 06-guide.js) and the Assistant's source reader. Python draws each tab's HTML from the
 * guide's Markdown with every word escaped (gui/shell/guides/markdown.py, gui/shell/guides/tabs.py); this
 * only lays the tabs out, one per `##` section, and moves between them (click, ← / →). A link to
 * a heading (a glossary term) opens on its tab; `reveal()` then scrolls the heading into view.
 * `OmniaGuideTabs.trail()` is the way back through the pages links led to, so every host goes
 * back to exactly the place it left: the page, its tab and how far it was scrolled.
 */

var OmniaGuideTabs = (function () {
  /**
   * @param {string} tag
   * @param {string} cls
   * @param {string=} text
   * @return {!Element}
   */
  function make(tag, cls, text) {
    const node = document.createElement(tag);
    node.className = cls;
    if (text !== undefined) {
      node.textContent = text;
    }
    return node;
  }

  /**
   * Draw `payload`'s tabs into `container` (appended), one tab on screen.
   * @param {!Element} container
   * @param {!Object} payload What Python sent: `tabs: [{title, html}]`, and `anchor`, the
   *     heading `reveal()` scrolls to ("" or none: nothing to scroll to).
   * @param {{initialTab: (number|undefined), stem: (string|undefined),
   *          onPick: (function(number)|undefined),
   *          onLink: (function(string, !Element)|undefined)}=} options
   *     `initialTab` the tab first on screen (0 by default); `stem` the ids' prefix (unique in
   *     the page); `onPick` called whenever a tab is put on screen; `onLink` called with a
   *     link's `data-href` when one in the guide is clicked (the page's own handler is used
   *     when there is none).
   * @return {{buttons: !Array<!Element>, panels: !Array<!Element>,
   *           pick: function(number), current: function(): number,
   *           reveal: function(): boolean}}
   *     `current` is the tab on screen; `reveal` puts the payload's anchored heading on screen (its tab, then scrolled into
   *     view); call it once the page around the tabs has settled. False when there is none.
   */
  function draw(container, payload, options) {
    const opts = options || {};
    const stem = opts.stem || "omnia-guide";
    const tabs = make("div", "omnia-guide-tabs");
    tabs.setAttribute("role", "tablist");
    container.appendChild(tabs);
    const buttons = [];
    const panels = [];
    (payload.tabs || []).forEach(function (tab, index) {
      const button = make("button", "omnia-guide-tab", tab.title);
      button.type = "button";
      button.id = stem + "-tab-" + index;
      button.setAttribute("role", "tab");
      button.setAttribute("aria-controls", stem + "-panel-" + index);
      tabs.appendChild(button);
      buttons.push(button);
      const panel = make("div", "omnia-guide-panel");
      panel.id = stem + "-panel-" + index;
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", button.id);
      // Python drew it from the guide's Markdown, every word escaped.
      panel.innerHTML = tab.html;
      container.appendChild(panel);
      panels.push(panel);
      button.addEventListener("click", function () { pick(index); });
      button.addEventListener("keydown", function (ev) {
        const step = {ArrowRight: 1, ArrowLeft: -1}[ev.key];
        if (step === undefined) {
          return;
        }
        ev.preventDefault();
        const next = (index + step + buttons.length) % buttons.length;
        pick(next);
        buttons[next].focus();
      });
    });
    // One listener per container, answering for the page drawn last: a container drawn again
    // (a page a link led to, in the same reader) must not follow one click once per page it
    // has shown.
    container._omniaGuideOnLink = opts.onLink || null;
    if (opts.onLink && !container._omniaGuideListens) {
      container._omniaGuideListens = true;
      container.addEventListener("click", function (ev) {
        const onLink = container._omniaGuideOnLink;
        const link = ev.target && ev.target.closest ? ev.target.closest(".omnia-guide-link") : null;
        if (onLink && link && container.contains(link)) {
          ev.preventDefault();
          onLink(link.getAttribute("data-href") || "", link);
        }
      });
    }

    let onScreen = 0;
    /** @param {number} chosen The tab to put on screen. */
    function pick(chosen) {
      onScreen = chosen;
      buttons.forEach(function (button, index) {
        button.setAttribute("aria-selected", String(index === chosen));
        button.tabIndex = index === chosen ? 0 : -1;
      });
      panels.forEach(function (panel, index) { panel.hidden = index !== chosen; });
      if (opts.onPick) {
        opts.onPick(chosen);
      }
    }
    const first = opts.initialTab || 0;
    pick(first >= 0 && first < buttons.length ? first : 0);

    /** @return {boolean} Whether the anchored heading was found and put on screen. */
    function reveal() {
      const anchor = payload.anchor || "";
      for (let index = 0; anchor && index < panels.length; index++) {
        const headings = Array.prototype.slice.call(panels[index].querySelectorAll("[data-anchor]"));
        const heading = headings.filter(function (node) {
          return node.getAttribute("data-anchor") === anchor;
        })[0];
        if (heading) {
          pick(index);
          heading.scrollIntoView({block: "start"});
          return true;
        }
      }
      return false;
    }
    return {
      buttons: buttons,
      panels: panels,
      pick: pick,
      current: function () { return onScreen; },
      reveal: reveal,
    };
  }

  /**
   * The way back through the guide pages links led to: the places left, the last on top.
   *
   * Before a link takes a page away, its host leaves it (`leave`): the page, the title its
   * header read, the tab on screen and how far `scroller` was scrolled. `back` gives the last
   * place left (null when none is), for the host to draw again on that tab at that scroll;
   * `label` is what the way back reads: "← " and that place's title, or `fallback` when no
   * page is left to go back to. `places` and `reset` hand the places out and put them back, so
   * a page drawn anew (in another language) keeps its way back.
   * @return {{leave: function(!Object, string, !Object, !Element), back: function(): ?Object,
   *           label: function(string): string, size: function(): number,
   *           places: function(): !Array<!Object>, reset: function(!Array<!Object>=)}}
   *     A place is `{page, title, tab, scroll}`.
   */
  function trail() {
    let places = [];
    return {
      leave: function (page, title, drawn, scroller) {
        places.push({page: page, title: title, tab: drawn.current(),
                     scroll: scroller.scrollTop || 0});
      },
      back: function () { return places.length ? places.pop() : null; },
      label: function (fallback) {
        return places.length ? "← " + places[places.length - 1].title : fallback;  // i18n: keep (an arrow)
      },
      size: function () { return places.length; },
      places: function () { return places.slice(); },
      reset: function (kept) { places = (kept || []).slice(); },
    };
  }

  return {draw: draw, trail: trail};
})();
