  /**
   * The Assistant's pane — part 3: the reader. A source chip (or a numbered marker in an
   * answer) opens the cited guide on the cited tab, drawn by the shared renderer
   * (OmniaGuideTabs, gui/shell/guides/web/tabs.js): beside the thread in a wide window, over it
   * otherwise (the sheet decides). A link in the guide is followed in place, and the way back
   * (the shared `OmniaGuideTabs.trail()`) returns to the page it was on, on its tab and at its
   * scroll; "Open in its pane" takes the guide to the pane it belongs to. A link in an answer may only go to Anki's manual,
   * and Python checks that before the browser opens.
   */

  const reader = byId("as-reader");
  const readerBody = byId("as-reader-body");
  const readerPane = byId("as-reader-pane");
  const readerBack = byId("as-reader-back");
  // The page on the reader: {kind, key, path}.
  let reading = null;
  // Its tabs, as OmniaGuideTabs.draw returned them (which is on screen).
  let readerDrawn = null;
  // The pages links in the reader led away from, for its way back.
  const trail = OmniaGuideTabs.trail();

  /** @param {!Object} source A citation or a suggestion: its ref, and the passage's language. */
  function openSource(source) {
    send("source", {ref: source.ref, language: source.language || ""}, openReader);
  }

  /**
   * @param {?Object} page What Python sent (source_reader.SourceReader.payload).
   * @param {{linked: (boolean|undefined), back: (?Object|undefined)}=} how `linked` a page a
   *     link in the reader led to (the way back keeps the page it came from); `back` the place
   *     the way back returns to, drawn on its tab at its scroll. Neither: a fresh start.
   */
  function openReader(page, how) {
    if (!page || !page.tabs || !page.tabs.length) {
      return;
    }
    const opts = how || {};
    if (!opts.linked && !opts.back) {
      trail.reset();
    }
    reading = {kind: page.kind, key: page.key, path: page.path};
    reader.hidden = false;
    byId("as-reader-title").textContent = page.title || "";
    byId("as-reader-note").hidden = !page.fallback;
    readerPane.hidden = !page.pane;
    readerBody.textContent = "";
    const drawn = OmniaGuideTabs.draw(readerBody, page, {
      initialTab: opts.back ? opts.back.tab : page.initialTab || 0,
      stem: "as-reader",
      onPick: function () { readerBody.scrollTop = 0; },
      onLink: function (href) {
        send("source-link", {current: reading, href: href}, function (next) {
          if (next && next.tabs && next.tabs.length) {
            trail.leave(page, page.title || "", drawn, readerBody);
            openReader(next, {linked: true});
          }
        });
      },
    });
    readerDrawn = drawn;
    drawBrowse(page.decks || [], drawn);
    drawBrowseNotes(page.notes || [], drawn);
    readerBack.hidden = !trail.size();
    readerBack.textContent = trail.label("");
    (readerBack.hidden ? byId("as-reader-close") : readerBack).focus();
    if (opts.back) {
      readerBody.scrollTop = opts.back.scroll;
      return;
    }
    // A link to a heading (a glossary term): on its tab, scrolled to it.
    drawn.reveal();
  }

  /**
   * The collection facts an answer was sent with, in the reader (Python drew the page).
   * @param {?Object} page answer_view.AnswerView.collection_page, or null before the answer ends.
   */
  function openCollection(page) {
    if (page) {
      openReader(page);
    }
  }

  /**
   * A Browse button per deck the collection facts describe, under the facts: Anki's Browse
   * window opens on the deck (Python checks the deck was one an answer named).
   * @param {!Array<string>} decks
   * @param {!Object} drawn What OmniaGuideTabs.draw returned.
   */
  function drawBrowse(decks, drawn) {
    if (!decks.length || !drawn.panels.length) {
      return;
    }
    const actions = el("div", "as-reader-actions");
    decks.forEach(function (deck) {
      const button = el("button", "as-btn as-browse",
                        t("Browse {deck}", "Xem {deck} trong Browse", {deck: deck}));
      button.type = "button";
      button.addEventListener("click", function () { send("browse-deck", {deck: deck}); });
      actions.appendChild(button);
    });
    drawn.panels[0].appendChild(actions);
  }

  /**
   * "Open in Browse" under a note an answer cites: Anki's Browse window opens on that note
   * (Python checks an answer cited it).
   * @param {!Array<string>} notes Note ids.
   * @param {!Object} drawn What OmniaGuideTabs.draw returned.
   */
  function drawBrowseNotes(notes, drawn) {
    if (!notes.length || !drawn.panels.length) {
      return;
    }
    const actions = el("div", "as-reader-actions");
    notes.forEach(function (note) {
      const button = el("button", "as-btn as-browse",
                        t("Open in Browse", "Mở trong Browse"));
      button.type = "button";
      button.addEventListener("click", function () { send("browse-note", {note: note}); });
      actions.appendChild(button);
    });
    drawn.panels[0].appendChild(actions);
  }

  function closeReader() {
    reader.hidden = true;
    reading = null;
    readerDrawn = null;
    trail.reset();
    readerBody.textContent = "";
  }

  byId("as-reader-close").addEventListener("click", closeReader);

  readerBack.addEventListener("click", function () {
    const place = trail.back();
    if (place) {
      openReader(place.page, {back: place});
    }
  });

  readerPane.addEventListener("click", function () {
    if (reading) {
      send("open-in-pane", {kind: reading.kind, key: reading.key});
    }
  });

  byId("as-guide").addEventListener("click", function () {
    send("open-guide", {}, openReader);
  });

  // A numbered marker in an answer opens its source; a link in an answer asks Python first.
  thread.addEventListener("click", function (ev) {
    const target = ev.target;
    if (!target || !target.closest) {
      return;
    }
    const cite = target.closest(".as-cite");
    if (cite && cite.getAttribute("data-marker")) {
      const answer = cite.closest(".as-a");
      const marker = cite.getAttribute("data-marker");
      const found = ((answer && answer._citations) || []).filter(function (c) {
        return c.marker === marker;
      })[0];
      if (found && found.collection) {
        openCollection(answer._collection);
      } else if (found && found.page) {
        openReader(found.page);
      } else if (found) {
        openSource(found);
      }
      return;
    }
    const link = target.closest(".omnia-guide-link");
    if (link) {
      ev.preventDefault();
      send("manual-link", {href: link.getAttribute("data-href") || ""});
    }
  });

  // The settings window keeps the reader's place across a language switch, which draws this
  // page anew (gui/shell/settings 06-embed): the page on the reader, its tab and its scroll,
  // and the pages its way back returns to. Each is asked for anew in the new language; one
  // that is not a guide's (what an answer read from the collection) is left out.
  window.omniaPlace = function () {
    if (reader.hidden || !reading || !readerDrawn) {
      return {reader: []};
    }
    const here = {page: reading, tab: readerDrawn.current(), scroll: readerBody.scrollTop || 0};
    return {
      reader: trail.places().concat([here]).map(function (place) {
        return {ref: {kind: place.page.kind, key: place.page.key, path: place.page.path},
                tab: place.tab, scroll: place.scroll};
      }),
    };
  };
  /** @param {{reader: !Array<{ref: !Object, tab: number, scroll: number}>}} place */
  window.omniaRestorePlace = function (place) {
    const wanted = place.reader || [];
    const places = [];
    function ask(index) {
      if (index === wanted.length) {
        const last = places.pop();
        if (last) {
          trail.reset(places);
          openReader(last.page, {back: last});
        }
        return;
      }
      const each = wanted[index];
      send("source", {ref: each.ref}, function (page) {
        if (page && page.tabs && page.tabs.length) {
          places.push({page: page, title: page.title || "", tab: each.tab || 0,
                       scroll: each.scroll || 0});
        }
        ask(index + 1);
      });
    }
    ask(0);
  };
