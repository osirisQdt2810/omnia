// Omnia's buttons in Anki's bottom bar, right after Edit: defines window.omniaBar once per page.
//
// Runs in the reviewer's BOTTOM webview. Anki builds that page once per review session
// (Reviewer._initWeb) and only ever replaces its #middle cell afterwards, so the row added here
// stays across cards; every statement the seam sends starts with this library, so a rebuilt page
// gets it back with the first one. ``__CSS__`` is replaced by bar.css, as a JSON string.
//
// The words come from Python (core/reviewer/bottom_bar) and reach the page through textContent
// or an attribute, never innerHTML. A click or a hover becomes a pycmd: the button's own
// ``omnia:<plugin>:<op>``, or one of the seam's ``omnia:bottom_bar:<op>`` messages.
//
// The row takes no width from Anki's table (bar.css), so nothing else keeps it off the buttons
// of the middle cell: fit() caps it at the room left before the first of them (Show Answer, or
// Again). Edit's width, the window's and the middle buttons' all vary, so it is measured, again
// whenever Anki swaps the middle cell (a MutationObserver) and the window is resized.
(function (css) {
  if (window.omniaBar) {
    return;
  }
  var ID = "omnia-bar";
  var STYLE_ID = "omnia-bar-style";
  var SEAM = "omnia:bottom_bar:";
  var CRAMPED = "omnia-bar--cramped";
  var LEFT_OUT = "omnia-bar__btn--left-out";
  // Kept free between the row and Anki's first middle button.
  var GAP = 8;
  // The least of a label worth showing; with less room the labels go and only the icons stay.
  var LABEL_ROOM = 64;
  // Watches Anki's middle cell, whose buttons the row must stop short of.
  var watcher = null;
  // A click pinned a panel since the last Esc: only then does Esc have something to close.
  // (The card webview closes a panel on its own too; a stale true costs one message.)
  var mayBeOpen = false;
  // The spec each button was last drawn with, by plugin id: the listeners read it, so a click
  // always does what the button says now.
  var specs = {};

  function send(message) {
    // pycmd is missing in some places a page is drawn; nothing to tell there.
    if (typeof pycmd === "function") {
      pycmd(message);
    }
  }

  // Anki's Edit button: the one whose onclick is pycmd('edit'), else the first one in the bar's
  // left cell.
  function editButton() {
    var buttons = document.getElementsByTagName("button");
    for (var i = 0; i < buttons.length; i++) {
      if ((buttons[i].getAttribute("onclick") || "").indexOf("'edit'") >= 0) {
        return buttons[i];
      }
    }
    var cell = document.querySelector("td.stat");
    return cell ? cell.querySelector("button") : null;
  }

  function row() {
    var bar = document.getElementById(ID);
    if (bar) {
      return bar;
    }
    if (!document.getElementById(STYLE_ID)) {
      var style = document.createElement("style");
      style.id = STYLE_ID;
      style.textContent = css;
      document.head.appendChild(style);
    }
    bar = document.createElement("span");
    bar.id = ID;
    var edit = editButton();
    if (edit && edit.parentNode) {
      edit.parentNode.insertBefore(bar, edit.nextSibling);
    } else {
      document.body.appendChild(bar);
    }
    return bar;
  }

  function buttonOf(bar, plugin) {
    for (var i = 0; i < bar.children.length; i++) {
      if (bar.children[i].getAttribute("data-plugin") === plugin) {
        return bar.children[i];
      }
    }
    return null;
  }

  // Where the popover goes: the button's left edge as a fraction of the bar's width. Both
  // webviews span the window, but only the card webview zooms (View → Zoom In), so a fraction
  // lands above the button there where a pixel count would not.
  function at(button) {
    return (button.getBoundingClientRect().left / (window.innerWidth || 1)).toFixed(4);
  }

  function width(node) {
    return node.getBoundingClientRect().width;
  }

  // Fit the row into the room before Anki's first middle button (Show Answer, or Again), never
  // reaching it. In order, as the room shrinks: labels cut with an ellipsis; icons only once a
  // label would show less than LABEL_ROOM; then the last buttons left out whole rather than
  // painted under Anki's. Every button also takes Edit's height, so the row sits level with it.
  function fit() {
    var bar = document.getElementById(ID);
    if (!bar) {
      return;
    }
    var buttons = Array.prototype.slice.call(bar.children);
    var edit = editButton();
    bar.style.maxWidth = "";
    bar.classList.remove(CRAMPED);
    buttons.forEach(function (button) {
      button.classList.remove(LEFT_OUT);
      button.style.minWidth = "";
      button.style.height = edit && edit.offsetHeight ? edit.offsetHeight + "px" : "";
    });
    var middle = document.getElementById("middle");
    var first = middle ? middle.querySelector("button") : null;
    if (!first) {
      return;
    }
    var left = bar.getBoundingClientRect().left;
    var room = Math.max(0, Math.floor(first.getBoundingClientRect().left - left - GAP));
    if (width(bar) > room) {
      bar.classList.add(CRAMPED);
      var iconsOnly = width(bar);
      if (room >= iconsOnly + LABEL_ROOM) {
        // A label is cut, never an icon: each button keeps its icon-only width.
        buttons.forEach(function (button) {
          button.style.minWidth = width(button) + "px";
        });
        bar.classList.remove(CRAMPED);
      } else {
        for (var i = buttons.length - 1; i >= 0 && width(bar) > room; i--) {
          buttons[i].classList.add(LEFT_OUT);
        }
      }
    }
    bar.style.maxWidth = room + "px";
  }

  function build(plugin) {
    var button = document.createElement("button");
    button.type = "button";
    button.setAttribute("data-plugin", plugin);
    var icon = document.createElement("span");
    icon.className = "omnia-bar__icon";
    var label = document.createElement("span");
    label.className = "omnia-bar__label";
    button.appendChild(icon);
    button.appendChild(label);
    button.addEventListener("mouseenter", function () {
      send(SEAM + "hover:" + plugin + ":" + at(button));
    });
    button.addEventListener("mouseleave", function () {
      send(SEAM + "leave:" + plugin);
    });
    button.addEventListener("click", function (event) {
      event.preventDefault();
      button.blur(); // Space and Enter must keep answering the card
      var spec = specs[plugin];
      if (spec && spec.enabled === false) {
        return; // dimmed until it has something to do; its tip says what
      }
      if (spec && spec.panel) {
        mayBeOpen = true;
        send(SEAM + "pin:" + plugin + ":" + at(button));
      } else if (spec && spec.click) {
        send(spec.click);
      }
    });
    return button;
  }

  function sortsBefore(a, b) {
    return a.order < b.order || (a.order === b.order && a.plugin < b.plugin);
  }

  // A new button goes before the first one that sorts after it. Only when it is created: a
  // button that moved under the pointer would fire mouseleave and mouseenter for nothing.
  function insert(bar, button, spec) {
    for (var i = 0; i < bar.children.length; i++) {
      var other = specs[bar.children[i].getAttribute("data-plugin")];
      if (other && sortsBefore(spec, other)) {
        bar.insertBefore(button, bar.children[i]);
        return;
      }
    }
    bar.appendChild(button);
  }

  // Draw (or redraw) one button from its spec.
  function upsert(spec) {
    specs[spec.plugin] = spec;
    var bar = row();
    var button = buttonOf(bar, spec.plugin);
    if (!button) {
      button = build(spec.plugin);
      insert(bar, button, spec);
    }
    button.className = "omnia-bar__btn" + (spec.state ? " omnia-bar__btn--" + spec.state : "");
    button.querySelector(".omnia-bar__icon").textContent = spec.icon;
    button.querySelector(".omnia-bar__label").textContent = spec.label;
    button.setAttribute("aria-label", spec.name);
    button.setAttribute("aria-disabled", spec.enabled === false ? "true" : "false");
    if (spec.panel) {
      button.setAttribute("aria-haspopup", "dialog");
    } else {
      button.removeAttribute("aria-haspopup");
    }
    fit();
  }

  // Take one button off; the row goes with the last one.
  function drop(plugin) {
    delete specs[plugin];
    var bar = document.getElementById(ID);
    if (!bar) {
      return;
    }
    var button = buttonOf(bar, plugin);
    if (button) {
      bar.removeChild(button);
    }
    if (!bar.children.length && bar.parentNode) {
      bar.parentNode.removeChild(bar);
      return;
    }
    fit();
  }

  // Draw every button, unless the row is already there: Anki rebuilt the page otherwise.
  function ensure(list) {
    if (document.getElementById(ID)) {
      return;
    }
    list.forEach(upsert);
  }

  function onKey(event) {
    if (event.key === "Escape" && mayBeOpen) {
      mayBeOpen = false;
      send(SEAM + "close");
    }
  }

  function watch() {
    window.addEventListener("resize", fit);
    var middle = document.getElementById("middle");
    if (middle && typeof MutationObserver !== "undefined") {
      watcher = new MutationObserver(fit);
      watcher.observe(middle, { childList: true, subtree: true });
    }
  }

  // No button is left: the row, the stylesheet, the listeners and this library go.
  function remove() {
    specs = {};
    window.removeEventListener("resize", fit);
    if (watcher) {
      watcher.disconnect();
      watcher = null;
    }
    [ID, STYLE_ID].forEach(function (id) {
      var node = document.getElementById(id);
      if (node && node.parentNode) {
        node.parentNode.removeChild(node);
      }
    });
    document.removeEventListener("keydown", onKey, true);
    delete window.omniaBar;
  }

  document.addEventListener("keydown", onKey, true);
  watch();
  window.omniaBar = { upsert: upsert, drop: drop, ensure: ensure, remove: remove };
})(__CSS__);
