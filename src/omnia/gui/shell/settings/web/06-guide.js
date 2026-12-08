  /**
   * Settings page — a feature's guide, read inside its pane (decision items 14 and 15). Its pane's
   * Guide button (or a settings tab's) asks Python for the guide (`guide`), which answers it as
   * tabs, one per top-level section, in Omnia's language (gui/shell/guides/tabs.py). The guide takes
   * the place of the pane's settings, the first tab on screen, with the way back above it; the
   * header's Guide button stays pressed while its own guide is open (and the pages it links to),
   * not while another one is (a sample feature's Details). A link to another guide page is
   * followed in place (`guide-link`), on the tab and heading its anchor names (a glossary
   * term), titled with that page's own title; a web link opens in the browser. No window opens.
   * The way back returns to the page the link was on, on the tab and at the scroll it was left
   * at, and is labelled with it (the shared `OmniaGuideTabs.trail()`); with no page to return
   * to, it goes back to the settings. A guide is read whatever the pane holds unsaved: the
   * pane's settings stay under it, as they were. A language switch draws the page anew: the
   * guide on screen, its tab, its scroll and its way back are handed over (`guidePlace`) and
   * drawn again in the new language (`restoreGuide`).
   */

  /**
   * Show feature `id`'s guide in `pane`.
   * @param {!Element} pane The pane to read it in: the feature's, or a settings pane.
   * @param {string} id The plugin id whose guide it is.
   */
  function openGuide(pane, id) {
    send("guide", {id: id}, function (guide) {
      if (guide && guide.tabs && guide.tabs.length) {
        drawGuide(pane, guide, {id: id});
      }
    });
  }

  /**
   * Draw a guide (or another of its pages) in place of `pane`'s settings.
   * @param {!Element} pane
   * @param {!Object} guide What Python sent: name, path, title, fallback, tabs [{title, html}].
   *     A guide opened by its button has a `name` (its header reads "{name} guide"); a page a
   *     link led to has none, and its header reads its own title.
   * @param {{id: (string|undefined), trail: (!Array<!Object>|undefined),
   *          back: (?Object|undefined)}=} how `id` the plugin id whose guide was opened, which
   *     starts the way back afresh (with `trail`'s places, when a page is drawn anew); none
   *     for a page a link led to, which is still read under that guide. `back` the place the
   *     way back returns to: drawn on its tab, at its scroll.
   */
  function drawGuide(pane, guide, how) {
    const opts = how || {};
    let view = pane.querySelector(".omnia-guide-view");
    if (!view) {
      view = el("section", "omnia-guide-view");
      view._trail = OmniaGuideTabs.trail();
      pane.appendChild(view);
    }
    view.textContent = "";
    if (opts.id !== undefined) {
      view.setAttribute("data-id", opts.id);
      view._trail.reset(opts.trail);
    }
    const title = guideTitle(guide);
    view.setAttribute("data-path", guide.path || "");
    view.setAttribute("aria-label", title);

    const bar = el("div", "omnia-guide-bar");
    const back = el("button", "omnia-btn omnia-guide-back",
      view._trail.label(t("← Settings", "← Cài đặt")));
    back.type = "button";
    back.addEventListener("click", function () { goBack(pane); });
    bar.appendChild(back);
    bar.appendChild(el("h2", "omnia-guide-title", title));
    view.appendChild(bar);
    if (guide.fallback) {
      view.appendChild(el("p", "omnia-guide-note", t(
        "This page has no version in this language yet — showing English.",
        "Trang này chưa có bản tiếng Việt — đang hiển thị tiếng Anh."
      )));
    }

    const stem = "omnia-guide-" + (pane.getAttribute("data-pane") || "").replace(/[^\w-]/g, "_");
    // The tabs are the shared renderer's (gui/shell/guides/web/tabs.js), as in the Assistant.
    const drawn = OmniaGuideTabs.draw(view, guide, {
      stem: stem,
      initialTab: opts.back ? opts.back.tab : guide.initialTab || 0,
      onPick: function () { main.scrollTop = 0; },
    });
    // What a link leaves behind, for the way back to return to.
    view._shown = {page: guide, title: title, drawn: drawn};

    pane.setAttribute("data-mode", "guide");
    // A framed pane's frame fills the window to its edge (page.css); its guide is plain
    // content in the same pane instead, read by `.omnia-main` scrolling as any other pane's.
    document.body.dataset.kind = "";
    // Pressed only for its own guide: after a feature's Details, the header's Guide opens the
    // pane's own guide rather than closing the one on screen.
    headGuides(pane).forEach(function (button) {
      button.setAttribute("aria-pressed",
        String(button.getAttribute("data-id") === view.getAttribute("data-id")));
    });
    back.focus();
    if (opts.back) {
      main.scrollTop = opts.back.scroll;
      return;
    }
    main.scrollTop = 0;
    // A link to a heading (a glossary term): on its tab, scrolled to it.
    drawn.reveal();
  }

  /**
   * @param {!Object} guide A guide page, as Python sent it.
   * @return {string} What its header reads: "{name} guide" for a guide opened by its button,
   *     its own title for a page a link led to.
   */
  function guideTitle(guide) {
    return guide.name
      ? t("{name} guide", "Hướng dẫn {name}", {name: guide.name})
      : guide.title || "";
  }

  /**
   * The guide on screen in `pane`, for the page drawn anew in another language to open on.
   * @param {?Element} pane
   * @return {?{id: string, pages: !Array<{path: string, tab: number, scroll: number}>}} The
   *     plugin id whose guide was opened, and each page from the first left to the one on
   *     screen (the last); a page's `path` is "" for the guide the id opens. Null: none open.
   */
  function guidePlace(pane) {
    const view = pane ? pane.querySelector(".omnia-guide-view") : null;
    if (!view || !view._shown) {
      return null;
    }
    const shown = view._shown;
    const here = {page: shown.page, tab: shown.drawn.current(), scroll: main.scrollTop || 0};
    return {
      id: view.getAttribute("data-id") || "",
      pages: view._trail.places().concat([here]).map(function (place) {
        return {path: place.page.name ? "" : place.page.path || "", tab: place.tab,
                scroll: place.scroll};
      }),
    };
  }

  /**
   * Draw again, in the language now, the guide `guidePlace` handed over: each page asked for
   * anew, the last on screen on its tab at its scroll, the others its way back. A page that
   * cannot be read any more is left out.
   * @param {!Element} pane
   * @param {{id: string, pages: !Array<!Object>}} saved
   */
  function restoreGuide(pane, saved) {
    const wanted = saved.pages || [];
    const places = [];
    function ask(index) {
      if (index === wanted.length) {
        const last = places.pop();
        if (last) {
          drawGuide(pane, last.page, {id: saved.id, trail: places, back: last});
        }
        return;
      }
      const each = wanted[index];
      const answered = function (page) {
        if (page && page.tabs && page.tabs.length) {
          places.push({page: page, title: guideTitle(page), tab: each.tab || 0,
                       scroll: each.scroll || 0});
        }
        ask(index + 1);
      };
      if (each.path) {
        send("guide-page", {path: each.path}, answered);
      } else {
        send("guide", {id: saved.id}, answered);
      }
    }
    ask(0);
  }

  /**
   * The way back from `pane`'s guide: the page a link was followed from, else the settings.
   * @param {!Element} pane
   */
  function goBack(pane) {
    const view = pane.querySelector(".omnia-guide-view");
    const place = view ? view._trail.back() : null;
    if (place) {
      drawGuide(pane, place.page, {back: place});
    } else {
      closeGuide(pane);
    }
  }

  /**
   * Put `pane`'s settings back in place of its guide.
   * @param {?Element} pane
   * @return {boolean} Whether a guide was open there.
   */
  function closeGuide(pane) {
    const view = pane ? pane.querySelector(".omnia-guide-view") : null;
    if (!view) {
      return false;
    }
    // The focus was inside the guide (its way back): it goes to the Guide that opened it.
    const hadFocus = view.contains(document.activeElement);
    view.parentNode.removeChild(view);
    pane.removeAttribute("data-mode");
    // Its settings are back: a framed pane's frame fills the window to its edge again.
    document.body.dataset.kind = pane.getAttribute("data-kind") || "feature";
    const toggles = headGuides(pane);
    toggles.forEach(function (button) { button.setAttribute("aria-pressed", "false"); });
    if (hadFocus && toggles[0]) {
      toggles[0].focus();
    }
    return true;
  }

  /**
   * @param {!Element} pane
   * @return {!Array<!Element>} The Guide button in `pane`'s header, if it has one (a settings
   *     tab's Guide is not a toggle: its tab is hidden while the guide is read).
   */
  function headGuides(pane) {
    const head = pane.querySelector(".omnia-pane-head");
    return head ? Array.prototype.slice.call(head.querySelectorAll(".omnia-guide")) : [];
  }

  // Guide: the pane's own (in its header), or a settings tab's. Pressed again, it goes back.
  document.querySelectorAll(".omnia-guide").forEach(function (button) {
    button.addEventListener("click", function () {
      const pane = button.closest(".omnia-pane");
      if (!pane) {
        return;
      }
      if (button.getAttribute("aria-pressed") === "true") {
        closeGuide(pane);
        return;
      }
      openGuide(pane, button.getAttribute("data-id"));
    });
  });

  // A link in a guide: Python decides where it goes, and answers another page to draw here.
  document.addEventListener("click", function (ev) {
    const link = ev.target && ev.target.closest ? ev.target.closest(".omnia-guide-link") : null;
    if (!link) {
      return;
    }
    ev.preventDefault();
    const view = link.closest(".omnia-guide-view");
    const pane = link.closest(".omnia-pane");
    if (!view || !pane) {
      return;
    }
    send("guide-link", {path: view.getAttribute("data-path"),
                        href: link.getAttribute("data-href")}, function (page) {
      if (page && page.tabs && page.tabs.length) {
        const shown = view._shown;
        view._trail.leave(shown.page, shown.title, shown.drawn, main);
        drawGuide(pane, page);
      }
    });
  });

  /**
   * Go to feature `id`'s pane and read its guide there (a framed page's Details link).
   * @param {string} id
   */
  function showGuide(id) {
    if (!paneOf(id)) {
      return;
    }
    // A guide is always read, whatever the pane on screen holds unsaved (it keeps it).
    enter(id, "");
    openGuide(paneOf(id), id);
  }

  /**
   * Follow a framed page's guide link over its pane (Memory Stages' terms, and its Terms
   * button): Python decides where it goes, as for a guide's own link (`guide-link`), and the
   * page it answers is drawn in place of the pane's settings, on the tab and heading the link
   * names. Its way back returns to the framed page, as it was left.
   * @param {string} id The pane's id.
   * @param {string} path The guide page the link is read from.
   * @param {string} href The link.
   */
  function showGuideLink(id, path, href) {
    const pane = paneOf(id);
    if (!pane) {
      return;
    }
    send("guide-link", {path: path, href: href}, function (page) {
      if (page && page.tabs && page.tabs.length) {
        drawGuide(pane, page);
      }
    });
  }

  /** Close any guide that is open, so a pane opens on its settings next time. */
  function leaveGuides() {
    document.querySelectorAll(".omnia-pane").forEach(function (pane) { closeGuide(pane); });
  }
