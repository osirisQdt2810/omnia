  /**
   * The Assistant's pane — its Model section (gui/shell/kit/web/feature-models.js), opened by Model in the
   * header and by Choose a model under an answer that needs one: the text model that answers and
   * the speech recognition the microphone uses, each saved as it is picked (`save-ai-choice`).
   * Read afresh each time it opens (`models`): "Omnia's default" names what AI settings say now.
   */

  const modelsButton = byId("as-models");
  const modelBox = byId("as-model-box");
  let modelSection = null;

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
    send("models", {}, function (payload) {
      if (!payload || !payload.needs) {
        return;
      }
      if (modelSection) {
        modelSection.update(payload);
        return;
      }
      modelSection = omniaFeatureModels(payload, function (choice, done) {
        send("save-ai-choice", choice, done);
      });
      modelBox.appendChild(modelSection.element);
    });
  }

  modelsButton.addEventListener("click", function () {
    showModels(modelBox.hidden);
  });
