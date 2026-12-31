"use strict";
// Keeps an evaluation in full screen, blocks copy and paste, and tells the server about rule breaks.
// A web page cannot control the rest of the computer; the trainer also watches the shared screen.
(function () {
  const work = document.getElementById("work");
  const gate = document.getElementById("gate");
  const warning = document.getElementById("warning");
  if (!work) return;
  let started = false;
  // Tool work happens outside the browser: the trainer watches the shared screen instead (ADR-0020).
  const tools = work.dataset.tools === "true";

  function report(kind) {
    fetch("/evaluation/events", { method: "POST", body: new URLSearchParams({ csrf: work.dataset.csrf, kind: kind }), signal: AbortSignal.timeout(5000) });
  }
  function broke(kind, message) {
    if (!started) return;
    report(kind);
    warning.textContent = message + " Your trainer has been told.";
    warning.hidden = false;
  }
  function show(inside) {
    work.hidden = !inside;
    gate.hidden = inside;
    if (inside) document.querySelectorAll(".CodeMirror").forEach(function (el) { el.CodeMirror.refresh(); });
  }

  function begin() {
    if (!started) report("joined");
    started = true;
    show(true);
  }
  document.getElementById("enter").addEventListener("click", function () {
    if (tools) begin();
    else document.documentElement.requestFullscreen().then(begin);
  });

  function watchScreen() {
    document.addEventListener("fullscreenchange", function () {
      if (document.fullscreenElement) return;
      show(false);
      broke("fullscreen", "You left full screen.");
    });
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "hidden") broke("hidden", "You left this tab.");
    });
    window.addEventListener("blur", function () {
      if (document.visibilityState === "visible") broke("blur", "You left this window.");
    });
    [["paste", "paste", "Pasting is off."], ["drop", "paste", "Dropping text is off."],
     ["copy", "copy", "Copying is off."], ["cut", "copy", "Copying is off."]].forEach(function (rule) {
      document.addEventListener(rule[0], function (event) {
        event.preventDefault();
        event.stopPropagation();
        broke(rule[1], rule[2]);
        // The warning sits on the gate; show it without hiding the work.
        gate.hidden = false;
      }, true);
    });
    document.addEventListener("contextmenu", function (event) { event.preventDefault(); });
  }
  if (!tools) watchScreen();

  document.querySelectorAll("fieldset.answer").forEach(function (set) {
    set.addEventListener("change", function (event) {
      const note = set.querySelector(".saved");
      const body = new URLSearchParams({ csrf: work.dataset.csrf, question: set.dataset.question, choice: event.target.value });
      fetch("/evaluation/answers", { method: "POST", body: body, signal: AbortSignal.timeout(5000) }).then(
        function (response) { note.textContent = response.ok ? "Saved." : "Not saved. Choose it again."; },
        function () { note.textContent = "Not saved. Choose it again."; }
      );
    });
  });

  const clock = document.getElementById("clock");
  const end = Date.now() + Number(work.dataset.seconds) * 1000;
  let sentAtEnd = false;
  setInterval(function () {
    const left = Math.max(0, Math.round((end - Date.now()) / 1000));
    clock.textContent = Math.floor(left / 60) + ":" + String(left % 60).padStart(2, "0");
    // Send what is in each editor just before the time runs out.
    if (left <= 8 && !sentAtEnd) {
      sentAtEnd = true;
      document.querySelectorAll("#work form[hx-post]").forEach(function (form, index) {
        setTimeout(function () { form.requestSubmit(); }, index * 500);
      });
    }
    if (left === 0 && started) { started = false; setTimeout(function () { location.reload(); }, 6000); }
  }, 1000);
})();
