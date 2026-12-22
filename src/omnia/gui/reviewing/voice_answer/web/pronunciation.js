// Voice Answer's Pronunciation check, in the reviewer. Self-contained, CSP-safe snippets, one
// per ``// ===NAME===`` section; ``plugins/reviewing/voice_answer/panel/pronunciation_view.py`` slices a
// section out and substitutes its ``__PLACEHOLDER__`` tokens with JSON. All wording is
// Python's; none is written here. BUTTON starts with the BOX section in place of
// ``/*__BOX__*/``; RENDER carries the shared drawings (``gui/shell/kit/web/speech-words.js``,
// ``gui/shell/kit/web/model-source.js``, ``gui/shell/kit/web/pronunciation-panel.js``,
// ``gui/shell/kit/web/side-drawer.js``) in place of ``/*__PANEL__*/``.
//
// The reviewer opens the check from the bottom bar's 🗣 and its shortcut. BUTTON, an in-card
// button in one box, ``#omnia-pron``, inside #qa (so the next card's render removes it), is not
// drawn by the reviewer. The panel opens in a resizable side panel on the right,
// ``#omnia-pron-drawer``, built once on <body> (outside the card, so Python removes it at the
// next question). Python runs BUTTON and RENDER only once Anki has put the answer in #qa
// (``_queueAction``), or a back with an image would wipe them. Diagnostic only: nothing here
// answers or grades the card.

// ===BOX===
// The box, made once and put where the learner looks for it, never at the end of a long back:
// right under what was heard (Voice Answer's panel, or the "Heard:" line of a card its own page
// answered), else under the typing comparison, else where the back starts (Anki's <hr
// id=answer>), else at the top of the card.
function omniaPronBox() {
  var box = document.getElementById("omnia-pron");
  if (!box) {
    box = document.createElement("div");
    box.id = "omnia-pron";
  }
  var host = document.getElementById("qa") || document.body;
  var anchors = ["omnia-voice-panel", "omnia-voice-heard", "typeans", "answer"];
  for (var i = 0; i < anchors.length; i++) {
    var after = document.getElementById(anchors[i]);
    if (after && after.parentNode) {
      if (after.nextSibling !== box) {
        after.parentNode.insertBefore(box, after.nextSibling);
      }
      return box;
    }
  }
  if (box.parentNode !== host) {
    host.insertBefore(box, host.firstChild);
  }
  return box;
}

// ===BUTTON===
(function (labels) {
  /*__BOX__*/
  var box = omniaPronBox();
  var btn = document.getElementById("omnia-pron-open");
  if (!btn) {
    btn = document.createElement("button");
    btn.id = "omnia-pron-open";
    btn.type = "button";
    btn.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      btn.blur();
      pycmd("omnia:voice_answer:pron_open");
    });
    box.appendChild(btn);
  }
  btn.textContent = labels.open;
  btn.title = labels.open_title;
})(__LABELS__);

// ===RENDER===
(function (payload) {
  /*__PANEL__*/
  function send(op, data) {
    pycmd("omnia:" + JSON.stringify({plugin: "voice_answer", op: op, data: data || {}}));
  }

  // The re-check and sounds pickers ask an endpoint for its models through this
  // (gui/shell/kit/web/model-source.js); Python answers with omniaModelSourceLoaded(token, payload).
  window.omniaModelLoader = function (request) {
    send("pron_models", request);
  };

  var spec = payload.drawer || {};
  var drawer = omniaSideDrawer("omnia-pron-drawer", {
    width: spec.width,
    min: spec.min,
    max: spec.max,
    labels: spec.labels || {},
    onResize: function (width) { send("pron_width", {width: width}); },
    onClose: function () { send("pron_close"); },
  });
  var panel = omniaPronunciationPanel(payload, {
    close: function () { send("pron_close"); },
    replay: function () { send("pron_play"); },
    say: function (text) { send("pron_say", {text: text}); },
    rerun: function () { send("pron_rerun"); },
    retake: function () { send("pron_retake"); },
    recheck: function (choice) { send("pron_recheck", choice); },
    probe: function () { send("pron_probe"); },
    options: function (picks) { send("pron_options", picks); },
    openKeys: function () { send("pron_keys"); },
    fitLevel: function (level) { send("pron_fit_level", {level: level}); },
    openGuide: function () { send("pron_guide"); },
  });
  panel.id = "omnia-pron-panel";
  // Redrawn whole, in place: the drawer keeps its width and its scroll.
  var scroll = drawer.body.scrollTop;
  drawer.body.textContent = "";
  drawer.body.appendChild(panel);
  drawer.body.scrollTop = scroll;
  drawer.open();
  // Opened from the bar or the shortcut: focus it, so Esc closes it and keys stay in it.
  if (payload.reveal && drawer.element.focus) {
    drawer.element.tabIndex = -1;
    drawer.element.focus();
  }
})(__PAYLOAD__);

// ===CLOSE===
(function () {
  var drawer = document.getElementById("omnia-pron-drawer");
  if (drawer && drawer.omniaDrawer) {
    drawer.omniaDrawer.close();
  }
})();

// ===REMOVE===
(function () {
  var box = document.getElementById("omnia-pron");
  if (box) {
    box.parentNode.removeChild(box);
  }
  var drawer = document.getElementById("omnia-pron-drawer");
  if (drawer && drawer.omniaDrawer) {
    drawer.omniaDrawer.remove();
  } else if (drawer) {
    drawer.parentNode.removeChild(drawer);
  }
})();
