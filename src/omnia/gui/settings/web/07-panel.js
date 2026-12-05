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
   * time, as the frame keeps it. Leaving a pane saves what was still waiting to be saved.
   * @param {string} id
   * @param {string} key A setting to point at once the pane is drawn, or "".
   * @param {string=} tab The tab of a settings pane that setting is on.
   */
  function goTo(id, key, tab) {
    // Any way into a pane — its sidebar item, a search hit — puts its settings back on screen,
    // the pane it is already on included: a guide left open would hide what was asked for.
    leaveGuides();
    const open = [config, sections, sample, sampleFeatures].some(function (each) {
      return !!each && each.id === id;
    });
    if (id && open) {
      show(id);
      flash(key, tab);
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
      } else if (payload && payload.sample) {
        openSample(id, payload.sample);
      } else if (payload && payload.sampleFeatures) {
        openSampleFeatures(id, payload.sampleFeatures);
      } else if (payload && payload.embed) {
        mountEmbed(id, payload.embed);
      }
      flash(key, tab);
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
    if (payload.aiModels) {
      // The run of rows before it ends here: framed at its foot, as before a section.
      const last = container.lastChild;
      if (last && last.classList.contains("omnia-field")) {
        last.classList.add("omnia-field-end");
      }
      container.appendChild(modelSection(id, payload.aiModels));
    }
    if (!fields.length && !payload.aiModels) {
      container.appendChild(el(
        "div", "omnia-config-empty", t("This feature has no options.", "Tính năng này không có tùy chọn nào.")
      ));
    }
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
   * The Model section of a feature that does AI work (gui/web/feature-models.js), under its
   * form: each choice is saved as it is made, apart from the form and its Undo, into the
   * feature's AI choices (`save-ai-choice`).
   * @param {string} id The feature's id.
   * @param {!Object} models The section's payload (`aiModels`).
   * @return {!Element}
   */
  function modelSection(id, models) {
    return omniaFeatureModels(models, function (choice, done) {
      send("save-ai-choice", Object.assign({id: id}, choice), done);
    }).element;
  }

  /**
   * Say under a pane's header why its last change was not kept, or clear it ("").
   * @param {!Element} pane
   * @param {string} reason
   */
  function refuse(pane, reason) {
    const callout = pane.querySelector(".omnia-pane-refused");
    if (!callout) {
      return;
    }
    const text = callout.querySelector(".omnia-callout-text") || callout;
    text.textContent = reason;
    callout.hidden = !reason;
  }

  /** Take the last save back: Python writes back what it replaced, and the form is redrawn. */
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

  // Open on the view the page was built for: the pane the window was last on, or the one the
  // language was switched on.
  const startPane = document.body.getAttribute("data-pane") || "";
  if (startPane) {
    goTo(startPane, "");
  } else {
    markCurrent();
  }
})();
