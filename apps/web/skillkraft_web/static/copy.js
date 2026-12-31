"use strict";
// A copy button above every block of code in a guide.
document.querySelectorAll(".guide pre.code").forEach(function (code) {
  if (!navigator.clipboard) return;
  const button = document.createElement("button");
  button.type = "button";
  button.className = "button copy";
  button.textContent = "Copy";
  button.addEventListener("click", function () {
    navigator.clipboard.writeText(code.textContent).then(function () {
      button.textContent = "Copied ✓";
      setTimeout(function () { button.textContent = "Copy"; }, 2000);
    });
  });
  code.before(button);
});
