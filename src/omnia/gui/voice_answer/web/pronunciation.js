// Voice Answer's Pronunciation check, in the reviewer. Self-contained, CSP-safe snippets, one
// per ``// ===NAME===`` section; ``plugins/reviewing/voice_answer/panel/pronunciation_view.py`` slices a
// section out and substitutes its ``__PLACEHOLDER__`` tokens with JSON. All wording is
// Python's; none is written here. BUTTON and RENDER start with the BOX section in place of
// ``/*__BOX__*/``; RENDER also carries the shared drawings (``gui/shell/kit/web/speech-words.js``,
// ``gui/shell/kit/web/model-source.js``, ``gui/shell/kit/web/pronunciation-panel.js``) in place of ``/*__PANEL__*/``.
//
// Everything sits in one box, ``#omnia-pron``, inside #qa (so the next card's render removes
// it): the button that opens the check, then the panel. Python runs BUTTON and RENDER only once
// Anki has put the answer in #qa (``_queueAction``), or a back with an image would wipe them.
// Diagnostic only: nothing here answers or grades the card.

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
  var old = document.getElementById("omnia-pron-panel");
  if (old) {
    old.parentNode.removeChild(old);
  }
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
  /*__BOX__*/
  /*__PANEL__*/
  function send(op, data) {
    pycmd("omnia:" + JSON.stringify({plugin: "voice_answer", op: op, data: data || {}}));
  }

  // The re-check picker asks an endpoint for its speech models through this
  // (gui/shell/kit/web/model-source.js); Python answers with omniaModelSourceLoaded(token, payload).
  window.omniaModelLoader = function (request) {
    send("pron_models", request);
  };

  var box = omniaPronBox();
  var old = document.getElementById("omnia-pron-panel");
  if (old) {
    old.parentNode.removeChild(old);
  }
  var panel = omniaPronunciationPanel(payload, {
    close: function () { send("pron_close"); },
    replay: function () { send("pron_play"); },
    say: function (text) { send("pron_say", {text: text}); },
    recheck: function (choice) { send("pron_recheck", choice); },
    probe: function () { send("pron_probe"); },
  });
  panel.id = "omnia-pron-panel";
  box.appendChild(panel);
  // Opened from the bar or the shortcut, the panel may be below the fold: bring it into view.
  if (payload.reveal && panel.scrollIntoView) {
    panel.scrollIntoView({block: "nearest"});
  }
})(__PAYLOAD__);

// ===CLOSE===
(function () {
  var panel = document.getElementById("omnia-pron-panel");
  if (panel) {
    panel.parentNode.removeChild(panel);
  }
})();

// ===REMOVE===
(function () {
  var box = document.getElementById("omnia-pron");
  if (box) {
    box.parentNode.removeChild(box);
  }
})();
