  /**
   * Settings page — the last part of the page IIFE: going to a view, and the open pane's form —
   * drawn from the payload Python sends, kept saved as it changes (05-apply), with Undo, and
   * with the feature's live preview above it (05-preview). This fragment CLOSES the IIFE.
   */

  // The open pane's form: which feature, its pane, the form, what keeps it saved, and its
  // preview.
  let config = null;

  /**
   * Go to a view: the overview ("") or pane `id`, whose content Python sends (`open-pane`, which
   * also titles the window and remembers the pane for next time): a feature's form, a settings
   * pane's tabs (06-sections), a sample's state and features (06-samples), the Features pane's
   * tabs (06-sample-features), or the page a pane draws in its frame (06-embed) — only the first
   * time, as the frame keeps it. Leaving a pane saves what was still waiting to be saved; a
   * pane whose framed page holds unsaved changes is not left at all (`heldByUnsaved`); a note
   * type's settings being edited save what still waits first (`noteTypeHeld`, 06-note-types).
   * @param {string} id
   * @param {string} key A setting to point at once the pane is drawn, or "".
   * @param {string=} tab The tab of a settings pane that setting is on.
   * @param {function()=} then Runs once the pane is drawn.
   */
  function goTo(id, key, tab, then) {
    if (heldByUnsaved(id) || noteTypeHeld(id)) {
      return;
    }
    enter(id, key, tab, then);
  }

  /**
   * `goTo` without asking the pane on screen first: for what may always be opened over unsaved
   * changes (a guide, which keeps them) and for the page opening.
   * @param {string} id
   * @param {string} key
   * @param {string=} tab
   * @param {function()=} then
   */
  function enter(id, key, tab, then) {
    // Any way into a pane — its sidebar item, a search hit — puts its settings back on screen,
    // the pane it is already on included: a guide left open would hide what was asked for.
    leaveGuides();
    leaveNoteType();
    const open = [config, sections, sample, sampleFeatures].some(function (each) {
      return !!each && each.id === id;
    });
    if (id && open) {
      show(id);
      flash(key, tab);
      if (then) { then(); }
      return;
    }
    leaveForm();
    leaveSections();
    leaveSample();
    leaveSampleFeatures();
    show(id);
    send("open-pane", {id: current}, function (payload) {
      if (!current || current !== id) {
        return;  // another view was opened meanwhile, or this was the overview
      }
      if (payload && payload.fields) {
        openForm(id, payload);
      } else if (payload && payload.tabs) {
        openSections(id, payload.tabs);
        // A tab with a page under its form (Grading Status' order), the first time only.
        Object.keys(payload.embeds || {}).forEach(function (tab) {
          mountEmbed(tab, payload.embeds[tab]);
        });
      } else if (payload && payload.sample) {
        openSample(id, payload.sample);
        if (payload.embed) {
          mountEmbed(id, payload.embed);  // a page of its own under the sample (Study Path)
        }
      } else if (payload && payload.sampleFeatures) {
        openSampleFeatures(id, payload.sampleFeatures);
      } else if (payload && payload.embed) {
        mountEmbed(id, payload.embed);
      }
      if (payload && payload.fields && payload.embed) {
        mountEmbed(id, payload.embed);  // a page of its own under the form (Phrase Check)
      }
      flash(key, tab);
      if (then) { then(); }
    });
  }

  /**
   * Draw feature `id`'s settings into its pane, and keep them saved as they change.
   * @param {string} id
   * @param {!Object} payload What Python sent: id, name, fields.
   */
  function openForm(id, payload) {
    const pane = paneOf(id);
    const container = pane ? pane.querySelector(".omnia-config-fields") : null;
    if (!container) {
      return;
    }
    if (config) {
      // Drawn again in place, after an Undo.
      config.apply.stop();
      stopPreview(config);
    }
    dropForms();
    const fields = payload.fields || [];
    const form = buildForm(container, fields);
    if (!fields.length) {
      container.appendChild(el(
        "div", "omnia-config-empty", t("This feature has no options.", "Tính năng này không có tùy chọn nào.")
      ));
    }
    followForm(pane.querySelector(".omnia-face"), container, function () {
      return formValues(form);
    });
    const names = namesOf(fields);
    const open = {id: id, pane: pane, form: form, apply: null,
      preview: attachPreview(id, container, form)};
    open.apply = autoApply(form, {
      save: function (values, done) {
        send("save-config", {id: id, values: values}, function (res) {
          done((res && res.error) || "");
        });
      },
      saved: function (before, after) {
        refuse(pane, "");
        toast(savedText(before, after, names), undoLastSave);
      },
      refused: function (reason) {
        refuse(pane, reason);
      },
    });
    config = open;
    refuse(pane, "");
  }

  /**
   * Say under a pane's header why its last change was not kept, or clear it ("").
   * @param {!Element} pane
   * @param {string} reason
   */
  function refuse(pane, reason) {
    // A tab has none of its own: its pane's, above the tabs.
    const callout = pane.querySelector(".omnia-pane-refused") ||
      (pane.closest(".omnia-pane") || pane).querySelector(".omnia-pane-refused");
    if (!callout) {
      return;
    }
    const text = callout.querySelector(".omnia-callout-text") || callout;
    text.textContent = reason;
    callout.hidden = !reason;
  }

  /**
   * Take the last save back: Python writes back what it replaced, and the form is redrawn — or,
   * for a page in a pane's frame that saved it, that page (06-embed).
   */
  function undoLastSave() {
    send("undo-config", {}, function (res) {
      if (!res) {
        return;
      }
      if (res.error) {
        toast(res.error);
        return;
      }
      if (config && config.id === res.id && res.payload) {
        openForm(res.id, res.payload);
      }
      // The page in the pane's frame, which may hold what the save changed (a page under a
      // form keeps settings of its own); a pane without one is left as it is.
      frameRestored(res.id);
      toast(t("Undone", "Đã hoàn tác"));
    });
  }

  /**
   * Take an open form's preview off the page.
   * @param {!Object} open The open form.
   */
  function stopPreview(open) {
    if (open.preview) {
      open.preview.stop();
      open.preview = null;
    }
  }

  /** Save what the open form still holds, then take it off; its next opening draws anew. */
  function leaveForm() {
    if (!config) {
      return;
    }
    config.apply.flush();
    config.apply.stop();
    stopPreview(config);
    const container = config.pane.querySelector(".omnia-config-fields");
    if (container) {
      container.textContent = "";
    }
    config = null;
    dropForms();
  }

  /**
   * Where the reader is, for the page drawn anew in another language to open on (`returnTo`).
   * @return {{tab: string, scroll: number, guide: ?Object, frame: ?Object}} The settings tab
   *     on screen in the pane ("" for none), how far the view is scrolled, the guide read in it
   *     (`guidePlace`, 06-guide) or null, and where the reader is in the page the pane draws in
   *     its frame (`framePlace`, 06-embed: its inner tab, its scroll) or null.
   */
  function placeHere() {
    const pane = current ? paneOf(current) : null;
    const tab = pane ? pane.querySelector('.omnia-tab[aria-selected="true"]') : null;
    return {
      tab: tab ? tab.getAttribute("data-tab") || "" : "",
      scroll: main.scrollTop || 0,
      guide: guidePlace(pane),
      frame: current ? framePlace(current) : null,
    };
  }

  /**
   * Put the reader back where `placeHere` found them, once the view is drawn: the page in the
   * pane's frame on its inner tab, then the guide they were reading (with its way back), else
   * the view at its scroll.
   * @param {!Object} place
   */
  function returnTo(place) {
    const pane = current ? paneOf(current) : null;
    if (pane && place.frame) {
      restoreFramePlace(current, place.frame);
    }
    if (pane && place.guide) {
      restoreGuide(pane, place.guide);
      return;
    }
    main.scrollTop = place.scroll || 0;
  }

  // Open on the view the page was built for: the pane the window was last on, or the one the
  // language was switched on, at the place the reader was (`window.__OMNIA_PLACE`).
  const startPane = document.body.getAttribute("data-pane") || "";
  const startPlace = window.__OMNIA_PLACE || null;
  if (startPane) {
    enter(startPane, "", startPlace ? startPlace.tab : "", function () {
      if (startPlace) {
        returnTo(startPlace);
      }
    });
  } else {
    markCurrent();
    if (startPlace) {
      returnTo(startPlace);
    }
  }
})();
