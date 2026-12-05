// Card slots: defines window.omniaSlot once per page of the reviewer's CARD webview.
//
// A card template keeps a place for an Omnia widget with
//
//     <span class="omnia-slot" data-omnia="<plugin id>"></span>
//
// and the widget is mounted there instead of in a corner. Anki replaces #qa for every card and
// side, asynchronously, sometimes after the scripts Omnia runs at show time, and a template may
// rebuild the row its slot is in: a widget mounted in the old content goes with it. So every
// widget placed here is remembered and put back (in the slot now on the card, or on <body> where
// the card has none) whenever anything inside #qa is added or removed. The library removes
// itself once nothing is placed.
(function () {
  if (window.omniaSlot) {
    return;
  }
  // plugin id -> {node, onPlace, slotted: where it was last put (null: not yet)}
  var placed = {};
  var observer = null;

  function slotFor(plugin) {
    var qa = document.getElementById("qa");
    var slots = qa ? qa.querySelectorAll(".omnia-slot") : [];
    for (var i = 0; i < slots.length; i++) {
      if (slots[i].getAttribute("data-omnia") === plugin) {
        return slots[i];
      }
    }
    return null;
  }

  // Put the widget where it belongs now. The widget is told only when it moved or changed
  // between slot and corner: this runs on every change inside the card.
  function mount(plugin) {
    var entry = placed[plugin];
    var slot = slotFor(plugin);
    var host = slot || document.body;
    var moved = entry.node.parentNode !== host || !entry.node.isConnected;
    if (moved) {
      host.appendChild(entry.node);
    }
    if (moved || entry.slotted !== !!slot) {
      entry.slotted = !!slot;
      entry.onPlace(!!slot);
    }
  }

  function remountAll() {
    Object.keys(placed).forEach(mount);
  }

  function watch() {
    var qa = document.getElementById("qa");
    if (observer || !qa || typeof MutationObserver === "undefined") {
      return;
    }
    observer = new MutationObserver(remountAll);
    observer.observe(qa, { childList: true, subtree: true });
  }

  // Put ``node`` in ``plugin``'s slot on the card, or on <body> when the card has none, now and
  // after every redraw of #qa; ``onPlace(slotted)`` is told where it went each time.
  function place(plugin, node, onPlace) {
    placed[plugin] = { node: node, onPlace: onPlace, slotted: null };
    watch();
    mount(plugin);
  }

  // Stop placing ``plugin``'s widget (it is taken off the page by its own script).
  function release(plugin) {
    delete placed[plugin];
    if (Object.keys(placed).length) {
      return;
    }
    if (observer) {
      observer.disconnect();
      observer = null;
    }
    delete window.omniaSlot;
  }

  window.omniaSlot = { place: place, release: release };
})();
