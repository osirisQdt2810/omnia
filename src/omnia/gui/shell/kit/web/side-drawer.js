/**
 * @fileoverview A resizable panel on the right of a page.
 *
 * Built once on `<body>` (`omniaSideDrawer(id, options)` finds it again by its id), it slides
 * in from the right and pushes the page aside by its width: `html.omnia-drawer-open` and the
 * `--omnia-drawer-w` variable, which `side-drawer.css` turns into the body's right margin. On a
 * window narrower than twice its narrowest width it covers the page instead
 * (`html.omnia-drawer-overlay`). Its left edge is a separator: drag it (pointer capture), or
 * focus it and press ArrowLeft / ArrowRight (16 px a step); the width is clamped to
 * [min, min(max, 75% of the window)] and handed to `onResize` when the drag or the key ends.
 * Esc with focus inside it calls `onClose`. The window's resize is listened to only while it is
 * open. One drawer is open at a time: opening one closes the other and calls its `onClose`, and
 * the page's room belongs to the drawer that is open.
 *
 * ES5, CSP-safe and worded by the page: every label is handed in, nothing here is English, so
 * the reviewer can evaluate it inside a snippet of its own.
 */

/**
 * The drawer `id`, built the first time, its options taken anew each call.
 * @param {string} id The element's id.
 * @param {!Object} options {width, min, max, labels: {title, resize}, onResize(width),
 *     onClose()}.
 * @return {!Object} {element, body, open(), close(), giveWay(), remove()}.
 */
function omniaSideDrawer(id, options) {
  var root = document.documentElement;
  var drawer = document.getElementById(id);
  if (drawer && drawer.omniaDrawer) {
    drawer.omniaDrawer.configure(options);
    return drawer.omniaDrawer;
  }
  drawer = document.createElement("aside");
  drawer.id = id;
  drawer.className = "omnia-drawer";
  var handle = document.createElement("div");
  handle.className = "omnia-drawer-handle";
  handle.setAttribute("role", "separator");
  handle.setAttribute("aria-orientation", "vertical");
  handle.tabIndex = 0;
  var body = document.createElement("div");
  body.className = "omnia-drawer-body";
  drawer.appendChild(handle);
  drawer.appendChild(body);
  document.body.appendChild(drawer);

  var opts = {};
  var width = 0;

  function bounds() {
    var low = opts.min || 280;
    var high = Math.max(low, Math.min(opts.max || 900, Math.floor(window.innerWidth * 0.75)));
    return [low, high];
  }

  function othersOpen() {
    var open = document.querySelectorAll(".omnia-drawer--open");
    return Array.prototype.filter.call(open, function (other) {
      return other !== drawer && other.omniaDrawer;
    });
  }

  function apply(next) {
    var range = bounds();
    width = Math.round(Math.max(range[0], Math.min(range[1], Number(next) || range[0])));
    if (othersOpen().length) {
      return;  // The page's room is the open drawer's; open() takes it over.
    }
    root.style.setProperty("--omnia-drawer-w", width + "px");
    handle.setAttribute("aria-valuemin", String(range[0]));
    handle.setAttribute("aria-valuemax", String(range[1]));
    handle.setAttribute("aria-valuenow", String(width));
    var overlay = window.innerWidth < 2 * range[0];
    if (overlay) {
      root.classList.add("omnia-drawer-overlay");
    } else {
      root.classList.remove("omnia-drawer-overlay");
    }
  }

  function settle() {
    if (opts.onResize) {
      opts.onResize(width);
    }
  }

  var dragging = false;
  handle.addEventListener("pointerdown", function (event) {
    dragging = true;
    if (handle.setPointerCapture) {
      handle.setPointerCapture(event.pointerId);
    }
    drawer.classList.add("omnia-drawer--dragging");
    event.preventDefault();
  });
  handle.addEventListener("pointermove", function (event) {
    if (dragging) {
      apply(window.innerWidth - event.clientX);
    }
  });
  function endDrag() {
    if (!dragging) {
      return;
    }
    dragging = false;
    drawer.classList.remove("omnia-drawer--dragging");
    settle();
  }
  handle.addEventListener("pointerup", endDrag);
  handle.addEventListener("pointercancel", endDrag);
  handle.addEventListener("keydown", function (event) {
    var step = {ArrowLeft: 16, ArrowRight: -16}[event.key];
    if (step) {
      apply(width + step);
      event.preventDefault();
      event.stopPropagation();
    }
  });
  handle.addEventListener("keyup", function (event) {
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      settle();
    }
  });
  drawer.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && opts.onClose) {
      event.preventDefault();
      event.stopPropagation();
      opts.onClose();
    }
  });
  // Listened to only while open: close() and remove() let go of it, so a removed drawer is
  // not kept alive by the window.
  function onWindowResize() {
    apply(width);
  }

  var api = {
    element: drawer,
    body: body,
    configure: function (next) {
      opts = next || {};
      var labels = opts.labels || {};
      drawer.setAttribute("aria-label", labels.title || "");
      handle.setAttribute("aria-label", labels.resize || "");
      handle.title = labels.resize || "";
      if (!dragging) {
        apply(opts.width);
      }
    },
    open: function () {
      othersOpen().forEach(function (other) { other.omniaDrawer.giveWay(); });
      apply(width);
      root.classList.add("omnia-drawer-open");
      window.addEventListener("resize", onWindowResize);
      // Laid out off-screen first, so the slide in is a transition, not a jump.
      void drawer.offsetWidth;
      drawer.classList.add("omnia-drawer--open");
    },
    close: function () {
      window.removeEventListener("resize", onWindowResize);
      drawer.classList.remove("omnia-drawer--open");
      if (othersOpen().length) {
        return;
      }
      root.classList.remove("omnia-drawer-open");
      root.classList.remove("omnia-drawer-overlay");
    },
    // Another drawer opens: this one closes, and its owner is told as by Esc.
    giveWay: function () {
      api.close();
      if (opts.onClose) {
        opts.onClose();
      }
    },
    remove: function () {
      api.close();
      if (!othersOpen().length) {
        root.style.removeProperty("--omnia-drawer-w");
      }
      if (drawer.parentNode) {
        drawer.parentNode.removeChild(drawer);
      }
    },
  };
  drawer.omniaDrawer = api;
  api.configure(options);
  return api;
}
