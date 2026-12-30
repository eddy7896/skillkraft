"use strict";
// Reports active time on a learning step. The server decides how much each report is worth.
(function () {
  const parts = Array.from(document.querySelectorAll("[data-track]"));
  if (!parts.length) return;
  const IDLE_MS = 120000;
  let lastInput = Date.now();
  let current = parts[0];
  ["keydown", "pointermove", "pointerdown", "scroll"].forEach(function (name) {
    window.addEventListener(name, function (event) {
      lastInput = Date.now();
      const part = event.target.closest ? event.target.closest("[data-track]") : null;
      if (part) current = part;
    }, { passive: true, capture: true });
  });
  function send() {
    // A step that has been paged away from no longer counts; take the one on screen.
    if (!current.offsetParent) current = parts.find(function (part) { return part.offsetParent; }) || current;
    if (document.visibilityState !== "visible" || Date.now() - lastInput > IDLE_MS || !current.offsetParent) return;
    const data = current.dataset;
    const body = new URLSearchParams({ csrf: data.csrf, slug: data.slug });
    if (data.track === "/activity") body.set("stage", data.stage);
    fetch(data.track, { method: "POST", body: body, signal: AbortSignal.timeout(5000) });
  }
  setTimeout(send, 1000);
  setInterval(send, 15000);
})();
