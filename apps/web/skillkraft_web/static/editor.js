"use strict";
// Turns the plain text box into a code editor. Without this script the text box still works.
(function () {
  const box = document.getElementById("code");
  if (!box || !window.CodeMirror) return;
  let escaped = false;
  const editor = window.CodeMirror.fromTextArea(box, {
    mode: "python",
    lineNumbers: true,
    indentUnit: 4,
    screenReaderLabel: "test_solution.py",
    extraKeys: {
      Esc: function () { escaped = true; },
      // After Esc, Tab moves to the next control instead of indenting, so the keyboard is never trapped.
      Tab: function (cm) {
        if (escaped) { escaped = false; return window.CodeMirror.Pass; }
        if (cm.somethingSelected()) return cm.indentSelection("add");
        return cm.replaceSelection("    ");
      },
    },
  });
  editor.on("change", function () { editor.save(); });
})();
