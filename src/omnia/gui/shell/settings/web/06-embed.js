  /**
   * Settings page — a page drawn in a pane's frame (gui/shell/kit/embedded): the AI settings. The
   * page keeps its own document, sheet, script and ops; it is drawn in the frame the first time
   * its pane opens, and stays there while the window is open, so coming back finds it as it was
   * left. Anki's bridge is in this document only, so the framed page's messages come here
   * (`omniaEmbed.send`) and go on to Python as `embed` with the pane's id; what Python pushes into
   * the page is run inside its frame (`omniaEmbed.run`), where its hooks are — held until its
   * document has loaded. A framed page may answer three questions of the window's, each a hook
   * of its own `window`, none required: `omniaUnsaved()` (it holds changes not saved yet),
   * `omniaPlace()` and `omniaRestorePlace(place)` (its inner tab, for a language switch to keep).
   *
   * A framed page that saves as it changes (Memory Stages, Note Maintenance; gui/shell/kit/web/
   * auto-save.js) is said like any other pane: its save in the toast with Undo, a change it
   * could not keep in the callout under its pane's header (`omniaEmbed.saved` / `refused`, called
   * through its bridge's `omniaHost`). What it still waits to save is saved with the forms
   * (`omniaFlush`, before the window closes or the language is switched), and an Undo of its save
   * has it drawn anew from what is stored (`omniaRestored`).
   */

  // Scripts pushed for a frame whose document has not loaded yet, by pane id.
  const embedWaiting = {};
  // Where the reader was in a framed page drawn anew (`restoreFramePlace`), waiting for its
  // document to load, by pane id.
  const embedPlaces = {};
  // How many times a framed page's scroll is put back while what it asks for after it opens (a
  // tab's list) is still coming, and how long apart: two seconds at most.
  const SCROLL_TRIES = 20;
  const SCROLL_EVERY_MS = 100;

  /**
   * @param {string} id A pane's id.
   * @return {?Element} The frame of pane `id`.
   */
  function frameOf(id) {
    return withAttr(".omnia-embed-frame", "data-embed", id)[0] || null;
  }

  /**
   * Draw a page in its pane's frame.
   * @param {string} id The pane's id.
   * @param {string} page The page's whole document, its bridge to this one first.
   */
  function mountEmbed(id, page) {
    const frame = frameOf(id);
    if (!frame) {
      return;
    }
    frame.setAttribute("data-loaded", "false");
    frame.srcdoc = page;
  }

  /**
   * Run a script inside a framed page's own document.
   * @param {!Element} frame
   * @param {string} js
   */
  function runInFrame(frame, js) {
    const target = frame.contentWindow;
    if (!target) {
      return;
    }
    try {
      target.eval(js);
    } catch (err) {
      // The page's own hook failed: its window would have said so in its console too.
      console.error(err);
    }
  }

  /**
   * The pane whose framed page holds changes not saved yet, or "". A page with a Save bar of its
   * own (Smart Notes, the AI settings' default pickers) says so through `window.omniaUnsaved()`.
   * A page that has none (one that saves as it changes), or has not loaded, holds nothing.
   * @return {string} The pane's id.
   */
  function unsavedPane() {
    const frame = Array.prototype.filter.call(
      document.querySelectorAll(".omnia-embed-frame"),
      function (each) {
        if (each.getAttribute("data-loaded") !== "true") {
          return false;
        }
        const page = each.contentWindow;
        try {
          return !!page && typeof page.omniaUnsaved === "function" && !!page.omniaUnsaved();
        } catch (err) {
          // The page's own check failed: its console says why, and it does not hold the switch.
          console.error(err);
          return false;
        }
      }
    )[0];
    return frame ? frame.getAttribute("data-embed") : "";
  }

  /**
   * @param {!Element} frame
   * @return {?Element} What scrolls the framed page's document, or null (no document yet).
   */
  function frameScroller(frame) {
    const page = frame.contentWindow;
    const doc = page ? page.document : null;
    return doc ? doc.scrollingElement || doc.documentElement || null : null;
  }

  /**
   * Where the reader is in pane `id`'s framed page, for the page drawn anew in another language
   * to open there (`restoreFramePlace`). A page with inner tabs (the AI settings' Text / Keys /
   * Local models, a kind of model) says which is on screen through `window.omniaPlace()`,
   * anything JSON can carry; a page without it is only scrolled back.
   * @param {string} id A pane's id.
   * @return {?{page: *, scroll: number}} What the page said (null: nothing) and how far its
   *     document is scrolled; null for a pane with no framed page loaded.
   */
  function framePlace(id) {
    const frame = frameOf(id);
    if (!frame || frame.getAttribute("data-loaded") !== "true") {
      return null;
    }
    const page = frame.contentWindow;
    let said = null;
    try {
      said = page && typeof page.omniaPlace === "function" ? page.omniaPlace() : null;
    } catch (err) {
      // The page's own hook failed: its console says why, and the switch still goes ahead.
      console.error(err);
    }
    const scroller = frameScroller(frame);
    return {page: said === undefined ? null : said, scroll: scroller ? scroller.scrollTop || 0 : 0};
  }

  /**
   * Put pane `id`'s framed page back where `framePlace` found it, once its document has loaded:
   * the page is handed what it said (`window.omniaRestorePlace(place)`), then its document is
   * scrolled back.
   * @param {string} id A pane's id.
   * @param {{page: *, scroll: number}} place
   */
  function restoreFramePlace(id, place) {
    const frame = frameOf(id);
    if (!frame) {
      return;
    }
    if (frame.getAttribute("data-loaded") === "true") {
      applyFramePlace(frame, place);
      return;
    }
    embedPlaces[id] = place;
  }

  /**
   * @param {!Element} frame
   * @param {{page: *, scroll: number}} place
   */
  function applyFramePlace(frame, place) {
    const page = frame.contentWindow;
    if (place.page !== null && place.page !== undefined && page &&
        typeof page.omniaRestorePlace === "function") {
      try {
        page.omniaRestorePlace(place.page);
      } catch (err) {
        // The page's own hook failed: its console says why; it stays where it opened.
        console.error(err);
      }
    }
    scrollFrameTo(frame, place.scroll || 0, SCROLL_TRIES);
  }

  /**
   * Scroll a framed page's document to `top`. What a tab shows may still be on its way (its
   * page asks Python for it as it opens), so a page too short yet is scrolled again a little
   * later, a few times.
   * @param {!Element} frame
   * @param {number} top
   * @param {number} tries
   */
  function scrollFrameTo(frame, top, tries) {
    const scroller = frameScroller(frame);
    if (!top || !scroller) {
      return;
    }
    scroller.scrollTop = top;
    if (scroller.scrollTop < top - 1 && tries > 1) {
      window.setTimeout(function () { scrollFrameTo(frame, top, tries - 1); }, SCROLL_EVERY_MS);
    }
  }

  /**
   * @param {string} id A pane's id.
   * @return {string} Its name, as its header reads.
   */
  function paneName(id) {
    const heading = paneOf(id) ? paneOf(id).querySelector("h1") : null;
    return heading ? heading.textContent.trim() : "";
  }

  /**
   * Whether going to view `id` must wait: the pane on screen holds changes not saved yet
   * (`unsavedPane`), and they would be left behind. It says so, and the pane stays. A guide is
   * not held (it is read over the pane, which keeps them), nor the pane itself.
   * @param {string} id
   * @return {boolean}
   */
  function heldByUnsaved(id) {
    if (!current || id === current || unsavedPane() !== current) {
      return false;
    }
    toast(t(
      "Save your changes first — {name} has unsaved changes. Save or revert them, then go on.",
      "Hãy lưu thay đổi trước — {name} có thay đổi chưa lưu. Hãy lưu hoặc hoàn lại, rồi tiếp tục.",
      {name: paneName(current)}
    ));
    return true;
  }

  // The share of the window a capped frame (`omnia-embed-cap`) may take at most.
  const FRAME_CAP = 0.85;

  /**
   * Keep a frame that sits under a form (`omnia-embed-fit`) as tall as the page in it, so the
   * pane scrolls as one and the page never scrolls inside it. A capped one (`omnia-embed-cap`,
   * Study Path's map) grows only up to most of the window; a taller page scrolls inside it,
   * where its sticky strip and its drawer stay in view.
   * @param {!Element} frame
   */
  function fitFrame(frame) {
    const page = frame.contentWindow;
    const body = page && page.document ? page.document.body : null;
    if (!body) {
      return;
    }
    const capped = frame.classList.contains("omnia-embed-cap");
    const size = function () {
      const most = capped ? Math.round(window.innerHeight * FRAME_CAP) : Infinity;
      frame.style.height = Math.min(body.scrollHeight, most) + "px";
    };
    size();
    if (typeof ResizeObserver === "function") {
      new ResizeObserver(size).observe(body);
    }
    if (capped) {
      window.addEventListener("resize", size);
    }
  }

  document.querySelectorAll(".omnia-embed-frame").forEach(function (frame) {
    frame.addEventListener("load", function () {
      // A frame loads an empty document before its page is drawn in it.
      if (!frame.srcdoc) {
        return;
      }
      frame.setAttribute("data-loaded", "true");
      if (frame.classList.contains("omnia-embed-fit")) {
        fitFrame(frame);
      }
      const id = frame.getAttribute("data-embed");
      const waiting = embedWaiting[id] || [];
      delete embedWaiting[id];
      waiting.forEach(function (js) { runInFrame(frame, js); });
      const place = embedPlaces[id];
      delete embedPlaces[id];
      if (place) {
        applyFramePlace(frame, place);
      }
    });
  });

  /**
   * A feature whose pane draws what it computes was switched: the page Python let go of is
   * taken off its frame, and asked for anew while its pane is on screen, drawn for the
   * feature's new state (Cultivation's card while on, its settings alone while off).
   * @param {string} id The plugin id (its pane's id).
   */
  function featurePageFollows(id) {
    const frame = frameOf(id);
    if (!frame) {
      return;
    }
    delete embedWaiting[id];
    delete embedPlaces[id];
    frame.setAttribute("data-loaded", "false");
    frame.srcdoc = "";
    if (current === id) {
      goTo(id, "");
    }
  }

  /**
   * @param {!Element} frame
   * @return {?Window} The framed page's window once its document has loaded, else null.
   */
  function loadedPage(frame) {
    return frame.getAttribute("data-loaded") === "true" ? frame.contentWindow || null : null;
  }

  /**
   * Save what every framed page that saves as it changes still waits to save (`omniaFlush`).
   * @param {function()=} then Runs once each has answered.
   */
  function flushFrames(then) {
    const pages = Array.prototype.map.call(
      document.querySelectorAll(".omnia-embed-frame"), loadedPage
    ).filter(function (page) {
      return !!page && typeof page.omniaFlush === "function";
    });
    let left = pages.length;
    const one = function () {
      left -= 1;
      if (left === 0 && then) { then(); }
    };
    if (!left) {
      if (then) { then(); }
      return;
    }
    pages.forEach(function (page) {
      try {
        page.omniaFlush(one);
      } catch (err) {
        // The page's own hook failed: its console says why, and the window goes on.
        console.error(err);
        one();
      }
    });
  }

  // The framed pages are kept saved with the forms (05-apply's `flushAll`): before the window
  // closes, before a language switch, on Ctrl+S. Each page keeps itself saved as it changes, so
  // there is nothing to poke.
  appliers.push({poke: function () {}, flush: flushFrames});

  /**
   * The window's Undo put back what a save of pane `id`'s framed page replaced: the page is drawn
   * anew from what is stored (`omniaRestored`), and the callout of its last save goes.
   * @param {string} id The pane's id.
   */
  function frameRestored(id) {
    const frame = frameOf(id);
    const page = frame ? loadedPage(frame) : null;
    if (!page || typeof page.omniaRestored !== "function") {
      return;
    }
    // A page under a settings tab has no pane of its own to clear a callout in.
    const pane = paneOf(id);
    if (pane) {
      refuse(pane, "");
    }
    page.omniaRestored();
  }

  window.omniaEmbed = {
    /**
     * Draw a page anew in its pane's frame: one that redraws itself whole, or shows another of
     * its documents.
     */
    mount: mountEmbed,
    /**
     * A framed page's message, sent on to Python with the pane it came from.
     * @param {string} id The pane's id.
     * @param {string} message The page's own `omnia:{...}` envelope, untouched.
     * @param {?function(*)} cb The page's callback.
     * @return {boolean} False, as Anki's own `pycmd` returns.
     */
    send: function (id, message, cb) {
      send("embed", {id: id, message: message}, cb);
      return false;
    },
    /**
     * A framed page kept a change: the toast says so, with Undo, and the callout under its pane's
     * header says what looks wrong in it ("": nothing, and the callout goes).
     * @param {string} id The pane's id.
     * @param {string} summary What was saved.
     * @param {string} note What looks wrong, or "".
     */
    saved: function (id, summary, note) {
      const pane = paneOf(id);
      if (pane) { refuse(pane, note || ""); }
      toast(summary, undoLastSave);
    },
    /**
     * A framed page could not keep a change: the callout under its pane's header says why.
     * @param {string} id The pane's id.
     * @param {string} reason
     */
    refused: function (id, reason) {
      const pane = paneOf(id);
      if (pane) { refuse(pane, reason); }
    },
    /**
     * Run a script Python pushes into a framed page.
     * @param {string} id The pane's id.
     * @param {string} js
     */
    run: function (id, js) {
      const frame = frameOf(id);
      if (!frame) {
        return;
      }
      if (frame.getAttribute("data-loaded") !== "true") {
        (embedWaiting[id] = embedWaiting[id] || []).push(js);
        return;
      }
      runInFrame(frame, js);
    },
  };
