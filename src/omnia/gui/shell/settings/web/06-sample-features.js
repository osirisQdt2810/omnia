  /**
   * Settings page — the Features pane (ADR-040): the features samples share, one tab each
   * (06-sections wires the tabs). Each tab's form — the settings the feature shares on every note
   * type, then the note types it is added to, each with its own — is drawn from what Python sends
   * when the pane opens, and kept saved as it changes with `save-sample-feature`, the op a
   * sample's pane saves its own features with. Undo is `undo-sample-feature`. A change Python
   * refuses is said above the tabs, and its tab is put on screen.
   */

  // The Features pane open now: its id, its element, and each tab's saver.
  let sampleFeatures = null;

  /**
   * Draw the Features pane's tabs from what Python sent, and keep each one saved as it changes.
   * @param {string} id The pane's id.
   * @param {!Object} payload What Python sent: features (one form each: id, fields), note.
   */
  function openSampleFeatures(id, payload) {
    const pane = paneOf(id);
    if (!pane) {
      return;
    }
    stopSampleFeatures();
    // The previous draw's forms are gone with its markup.
    dropForms();
    sampleFeatures = {id: id, pane: pane, tabs: {}};
    (payload.features || []).forEach(function (feature) {
      drawFeatureTab(feature, payload.note || "");
    });
    refuse(pane, "");
  }

  /**
   * Draw one feature's form on its tab, with the pane's line above it when there is one.
   * @param {!Object} feature Its form: id, name, fields.
   * @param {string} note What to say above it ("" for nothing).
   */
  function drawFeatureTab(feature, note) {
    const open = sampleFeatures;
    const container = withAttr(".omnia-config-fields", "data-fields", feature.id).filter(
      function (node) { return open.pane.contains(node); }
    )[0];
    if (!container) {
      return;
    }
    const panel = container.parentNode;
    panel.querySelectorAll(".omnia-sample-note").forEach(function (line) {
      panel.removeChild(line);
    });
    if (note) {
      panel.insertBefore(el("p", "omnia-sample-note", note), container);
    }
    const fields = feature.fields || [];
    const form = buildForm(container, fields);
    const names = namesOf(fields);
    followFace(panel, container, form);
    open.tabs[feature.id] = autoApply(form, {
      save: function (values, done) {
        send("save-sample-feature", {feature: feature.id, values: values}, function (res) {
          done((res && res.error) || "");
          // A switch the feature refused to turn on: its tab alone is drawn again as stored
          // (off), the focus back on the setting it was on; the other tabs, and what they still
          // wait to save, stay as they are. The reason stays on screen, on its tab (`refused`).
          const answered = res && res.error && res.sampleFeatures;
          const fresh = answered && sampleFeatures === open &&
            (answered.features || []).filter(function (f) { return f.id === feature.id; })[0];
          if (fresh) {
            const key = focusedKey(container);
            open.tabs[feature.id].stop();
            drawFeatureTab(fresh, answered.note || "");
            refocus(container, key);
          }
        });
      },
      saved: function (before, after) {
        refuse(open.pane, "");
        toast(savedText(before, after, names), undoFeaturesPane);
      },
      refused: function (reason) {
        refuse(open.pane, reason);
        showTab(open.pane, feature.id);
      },
    });
  }

  /**
   * Keep the face at the head of a tab as the note type on screen is set, and the settings above it.
   * @param {!Element} panel The tab's panel.
   * @param {!Element} container Its form.
   * @param {!Object} form That form (`buildForm`).
   */
  function followFace(panel, container, form) {
    const map = container.querySelector(".omnia-map");
    followForm(panel.querySelector(".omnia-face"), container, function () {
      return Object.assign({}, formValues(form), map && map.omniaShown ? map.omniaShown() : {});
    });
  }

  /** Take the last feature save back; the tabs are drawn again from what Python answers. */
  function undoFeaturesPane() {
    send("undo-sample-feature", {}, function (res) {
      if (!res) {
        return;
      }
      if (res.error) {
        toast(res.error);
        return;
      }
      if (sampleFeatures && res.sampleFeatures) {
        openSampleFeatures(sampleFeatures.id, res.sampleFeatures);
      }
      toast(t("Undone", "Đã hoàn tác"));
    });
  }

  /** Stop keeping the Features pane's forms saved (they are being taken off the page). */
  function stopSampleFeatures() {
    if (!sampleFeatures) {
      return;
    }
    const open = sampleFeatures;
    sampleFeatures = null;
    Object.keys(open.tabs).forEach(function (id) { open.tabs[id].stop(); });
  }

  /** Save what the Features pane still holds, then take its forms off; next time anew. */
  function leaveSampleFeatures() {
    if (!sampleFeatures) {
      return;
    }
    const open = sampleFeatures;
    Object.keys(open.tabs).forEach(function (id) { open.tabs[id].flush(); });
    stopSampleFeatures();
    open.pane.querySelectorAll(".omnia-config-fields").forEach(function (container) {
      container.textContent = "";
    });
    dropForms();
  }
