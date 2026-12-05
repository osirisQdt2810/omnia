  /**
   * Settings page — a page drawn in a pane's frame (gui/embedded): the AI settings. The
   * page keeps its own document, sheet, script and ops; it is drawn in the frame the first time
   * its pane opens, and stays there while the window is open, so coming back finds it as it was
   * left. Anki's bridge is in this document only, so the framed page's messages come here
   * (`omniaEmbed.send`) and go on to Python as `embed` with the pane's id; what Python pushes into
   * the page is run inside its frame (`omniaEmbed.run`), where its hooks are — held until its
   * document has loaded.
   */

  // Scripts pushed for a frame whose document has not loaded yet, by pane id.
  const embedWaiting = {};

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
   * own (Note Maintenance, Memory Stages, Smart Notes, the AI settings' default pickers) says so
   * through `window.omniaUnsaved()`. A page that has none, or has not loaded, holds nothing.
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

  document.querySelectorAll(".omnia-embed-frame").forEach(function (frame) {
    frame.addEventListener("load", function () {
      // A frame loads an empty document before its page is drawn in it.
      if (!frame.srcdoc) {
        return;
      }
      frame.setAttribute("data-loaded", "true");
      const id = frame.getAttribute("data-embed");
      const waiting = embedWaiting[id] || [];
      delete embedWaiting[id];
      waiting.forEach(function (js) { runInFrame(frame, js); });
    });
  });

  /**
   * A feature whose pane draws its own page was switched: running, its page is asked for (when
   * its pane is on screen); stopped, the page Python let go of is taken off its frame.
   * @param {string} id The plugin id (its pane's id).
   * @param {boolean} running
   */
  function featurePageFollows(id, running) {
    const frame = frameOf(id);
    if (!frame) {
      return;
    }
    if (!running) {
      delete embedWaiting[id];
      frame.setAttribute("data-loaded", "false");
      frame.srcdoc = "";
      return;
    }
    if (current === id && !frame.srcdoc) {
      goTo(id, "");
    }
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
