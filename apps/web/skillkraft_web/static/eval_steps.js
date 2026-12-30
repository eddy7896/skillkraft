"use strict";
// Shows an evaluation one question at a time. Every form stays in the page, so nothing is lost on moving.
(function () {
  const steps = Array.from(document.querySelectorAll("[data-step]"));
  const pager = document.getElementById("eval-pager");
  if (!steps.length || !pager) return;
  const back = document.getElementById("eval-back");
  const next = document.getElementById("eval-next");
  const position = document.getElementById("eval-position");
  const bar = document.getElementById("eval-bar");
  let current = 0;
  function show(index) {
    current = Math.max(0, Math.min(index, steps.length - 1));
    steps.forEach(function (step, i) { step.hidden = i !== current; });
    position.textContent = "Question " + (current + 1) + " of " + steps.length;
    bar.value = current + 1;
    back.disabled = current === 0;
    next.disabled = current === steps.length - 1;
    steps[current].querySelectorAll(".CodeMirror").forEach(function (el) { el.CodeMirror.refresh(); });
  }
  back.addEventListener("click", function () { show(current - 1); });
  next.addEventListener("click", function () { show(current + 1); });
  pager.hidden = false;
  show(0);
})();
