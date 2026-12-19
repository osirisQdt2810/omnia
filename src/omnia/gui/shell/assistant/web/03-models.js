  /**
   * The Assistant's pane — its Model section (gui/shell/kit/web/feature-models.js), opened by the
   * Model chip under the question box (it names the model the next question goes to) and by
   * Choose a model under an answer that needs one: the text model that answers and the speech
   * recognition the microphone uses, each saved as it is picked (`save-ai-choice`). Read afresh
   * each time it opens (`models`): "Omnia's default" names what AI settings say now. The chip's
   * name comes with the page, and is asked for again as the section opens, after each choice
   * and after each answer (`model-chip`).
   */

  const modelsButton = byId("as-models");
  const modelBox = byId("as-model-box");
  const modelName = byId("as-model-name");
  let modelSection = null;
  let liveRow = null;

  /**
   * The "Live transcription" switch under the Model section (ADR-120): its label, ⓘ and what it
   * decides now (live with which model, or why not); a change is saved at once.
   * @param {?Object} live {on, live, label, help, status}
   */
  function drawLive(live) {
    if (!live) {
      return;
    }
    if (!liveRow) {
      liveRow = el("div", "as-live-row");
      const label = el("label", "as-toggle as-live-toggle");
      const box = document.createElement("input");
      box.type = "checkbox";
      box.setAttribute("role", "switch");
      box.addEventListener("change", function () {
        send("live-transcription", {on: !!box.checked}, drawLive);
      });
      label.appendChild(box);
      label.appendChild(el("span", "as-live-label", ""));
      liveRow.appendChild(label);
      liveRow.appendChild(el("span", "as-live-status", ""));
      modelBox.appendChild(liveRow);
    }
    const box = liveRow.querySelector("input");
    box.checked = !!live.on;
    box.setAttribute("aria-label", live.label || "");
    liveRow.querySelector(".as-live-label").textContent = live.label || "";
    liveRow.querySelector(".as-live-toggle").setAttribute("title", live.help || "");
    const status = liveRow.querySelector(".as-live-status");
    status.textContent = live.status || "";
    status.setAttribute("data-live", live.live ? "true" : "false");
  }

  /**
   * Name the model the next question goes to on the chip, and say it in its tooltip.
   * @param {?Object} chip {name, title}
   */
  function setModelChip(chip) {
    if (chip && chip.name) {
      modelName.textContent = chip.name;
      modelsButton.setAttribute("title", chip.title || chip.name);
    }
  }

  function refreshModelChip() {
    send("model-chip", {}, setModelChip);
  }

  /**
   * Open or close the Model section.
   * @param {boolean} open
   */
  function showModels(open) {
    modelBox.hidden = !open;
    modelsButton.setAttribute("aria-expanded", open ? "true" : "false");
    if (!open) {
      return;
    }
    refreshModelChip();
    send("models", {}, function (payload) {
      if (!payload || !payload.needs) {
        return;
      }
      if (modelSection) {
        modelSection.update(payload);
        drawLive(payload.live);
        return;
      }
      modelSection = omniaFeatureModels(payload, function (choice, done) {
        send("save-ai-choice", choice, function (saved) {
          if (done) {
            done(saved);
          }
          drawLive(saved && saved.live);
          refreshModelChip();
        });
      });
      modelBox.appendChild(modelSection.element);
      drawLive(payload.live);
    });
  }

  modelsButton.addEventListener("click", function () {
    showModels(modelBox.hidden);
  });
