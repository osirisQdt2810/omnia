// The bottom bar's popovers in the reviewer's CARD webview: defines window.omniaBarPopover once
// per page.
//
// Anki's bottom webview is only as tall as its buttons, so anything opened from a bar button is
// drawn here instead, fixed to the bottom edge of this webview (the top of the bar) and opening
// upward, at the button's left edge. That edge arrives as a fraction of the bar's width (``at``):
// only this webview zooms (View → Zoom In), and the same fraction of its own width is right
// above the button whatever the zoom. Two kinds:
//
// * a plugin's panel: the plugin's own element, marked data-omnia-panel="<plugin id>" and hidden
//   by POPOVER_CSS until this script marks it data-omnia-open. Hovering the button opens it
//   ("peek"), leaving closes it, a click keeps it open ("pin") until a second click, Esc, a click
//   outside it or the next card;
// * the hover tip of a button without a panel: one element of this script's own.
//
// ``__CSS__`` is replaced by popover.css (the tip's look), as a JSON string. Every word comes
// from Python and goes in through textContent.
(function (css) {
  if (window.omniaBarPopover) {
    return;
  }
  var TIP_ID = "omnia-bar-tip";
  var STYLE_ID = "omnia-bar-tip-style";
  var OPEN = "data-omnia-open";
  var EDGE = 8;
  // The plugins whose panel a click keeps open.
  var pinned = {};

  function panelOf(plugin) {
    return document.querySelector('[data-omnia-panel="' + plugin + '"]');
  }

  function openPanels() {
    return Array.prototype.slice.call(document.querySelectorAll("[" + OPEN + "]"));
  }

  // At ``at`` of the webview's width, but never past either edge of it.
  function placeAt(node, at) {
    var x = Math.round(at * window.innerWidth);
    var most = window.innerWidth - node.offsetWidth - EDGE;
    node.style.left = Math.max(EDGE, Math.min(x, most)) + "px";
  }

  function open(plugin, at) {
    var panel = panelOf(plugin);
    if (!panel) {
      return false;
    }
    panel.setAttribute(OPEN, "");
    placeAt(panel, at);
    return true;
  }

  function shut(plugin) {
    delete pinned[plugin];
    var panel = panelOf(plugin);
    if (panel) {
      panel.removeAttribute(OPEN);
    }
  }

  function isOpen(plugin) {
    var panel = panelOf(plugin);
    return !!panel && panel.hasAttribute(OPEN);
  }

  function peek(plugin, at) {
    untip();
    if (!isOpen(plugin)) {
      open(plugin, at);
    }
  }

  function unpeek(plugin) {
    if (!pinned[plugin]) {
      shut(plugin);
    }
  }

  // Only a panel that is still open is unpinned by a click: one the plugin took off the page
  // (a card with nothing to say) left its pin behind, and the next click must open it again.
  function pin(plugin, at) {
    untip();
    if (pinned[plugin] && isOpen(plugin)) {
      shut(plugin);
    } else if (open(plugin, at)) {
      pinned[plugin] = true;
    }
  }

  // One plugin's panel, or (no plugin) every panel, every pin and the tip.
  function close(plugin) {
    if (plugin) {
      shut(plugin);
      return;
    }
    openPanels().forEach(function (panel) {
      shut(panel.getAttribute("data-omnia-panel"));
    });
    pinned = {};
    untip();
  }

  function tip(text, at) {
    var node = document.getElementById(TIP_ID);
    if (!node) {
      if (!document.getElementById(STYLE_ID)) {
        var style = document.createElement("style");
        style.id = STYLE_ID;
        style.textContent = css;
        document.head.appendChild(style);
      }
      node = document.createElement("div");
      node.id = TIP_ID;
      node.setAttribute("role", "tooltip");
      document.body.appendChild(node);
    }
    node.textContent = text;
    node.style.display = "block";
    placeAt(node, at);
  }

  function untip() {
    var node = document.getElementById(TIP_ID);
    if (node) {
      node.style.display = "none";
    }
  }

  function onKey(event) {
    if (event.key === "Escape" && openPanels().length) {
      event.preventDefault();
      event.stopPropagation();
      close();
    }
  }

  // A click on the card outside an open panel closes it; a click inside never reaches here when
  // the panel stops it, and is checked anyway.
  function onClick(event) {
    openPanels().forEach(function (panel) {
      if (!panel.contains(event.target)) {
        shut(panel.getAttribute("data-omnia-panel"));
      }
    });
  }

  // No panel button is left in the bar: the tip, its stylesheet, the listeners and this library.
  function remove() {
    close();
    [TIP_ID, STYLE_ID].forEach(function (id) {
      var node = document.getElementById(id);
      if (node && node.parentNode) {
        node.parentNode.removeChild(node);
      }
    });
    document.removeEventListener("keydown", onKey, true);
    document.removeEventListener("click", onClick);
    delete window.omniaBarPopover;
  }

  document.addEventListener("keydown", onKey, true);
  document.addEventListener("click", onClick);
  window.omniaBarPopover = {
    peek: peek,
    unpeek: unpeek,
    pin: pin,
    close: close,
    tip: tip,
    untip: untip,
    remove: remove,
  };
})(__CSS__);
