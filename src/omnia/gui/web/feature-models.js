/**
 * @fileoverview The Model section of an AI feature's pane: one model choice per kind of AI work
 * the feature declares, each in the shared two-source control (`omniaModelSource`,
 * gui/web/model-source.js, which must come before this on the page), "Omnia's default" first.
 *
 * One section wherever a feature's own model is chosen: a feature's settings form (Voice Answer,
 * Phrase Check), Smart Notes' page and the Assistant's pane. What it draws and every word it
 * says come from Python (`gui/settings/controls/feature_models.py`); each change is handed to
 * the page's `save`, which sends it to Python and answers with the section as stored. ES5 and
 * self-contained, like the control it draws.
 */

/**
 * Build the section.
 * @param {!Object} payload {heading, intro, saved, labels, needs: [{kind, label, purpose,
 *     value: {provider, model}, sources}]}.
 * @param {function(!Object, function(?Object))} save Sends one choice, `{kind, provider,
 *     model}`, and calls back with the answer, `{models, error}`: on an error the section is
 *     drawn again from `models` (what is stored) and says why.
 * @return {{element: !Element, update: function(!Object)}} `update` draws it again from a
 *     payload read anew (Omnia's default may have changed in another pane).
 */
function omniaFeatureModels(payload, save) {
  var box = document.createElement("section");
  box.className = "omnia-fm";
  var current = {};
  var status = null;

  function say(text, failed) {
    status.textContent = text || "";
    status.className = failed ? "omnia-fm-status omnia-fm-error" : "omnia-fm-status";
  }

  function answered(answer) {
    var error = answer && answer.error;
    if (!error) {
      say(current.saved, false);
      return;
    }
    if (answer.models) {
      draw(answer.models);
    }
    say(error, true);
  }

  function row(need) {
    var wrap = document.createElement("div");
    wrap.className = "omnia-fm-need";
    wrap.setAttribute("data-kind", need.kind);
    var kind = document.createElement("div");
    kind.className = "omnia-fm-kind";
    kind.textContent = need.label || need.kind;
    wrap.appendChild(kind);
    if (need.purpose) {
      var purpose = document.createElement("div");
      purpose.className = "omnia-fm-purpose";
      purpose.textContent = need.purpose;
      wrap.appendChild(purpose);
    }
    var picker = omniaModelSource(need.sources, need.value, current.labels || {}, function (value) {
      // Remote with no endpoint yet is a blank pair as well, and not a choice of Omnia's default.
      if (!value.provider && picker.source() !== "inherit") { return; }
      say("", false);
      save({kind: need.kind, provider: value.provider, model: value.model}, answered);
    });
    wrap.appendChild(picker.element);
    return wrap;
  }

  function draw(next) {
    current = next || {};
    box.textContent = "";
    var head = document.createElement("h3");
    head.className = "omnia-fm-head";
    head.textContent = current.heading || "";
    box.appendChild(head);
    if (current.intro) {
      var intro = document.createElement("p");
      intro.className = "omnia-fm-intro";
      intro.textContent = current.intro;
      box.appendChild(intro);
    }
    var list = document.createElement("div");
    list.className = "omnia-fm-list";
    (current.needs || []).forEach(function (need) { list.appendChild(row(need)); });
    box.appendChild(list);
    status = document.createElement("p");
    status.className = "omnia-fm-status";
    status.setAttribute("role", "status");
    box.appendChild(status);
  }

  draw(payload);
  return {element: box, update: draw};
}
