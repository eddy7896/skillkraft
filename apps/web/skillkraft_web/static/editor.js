"use strict";
// Turns the plain text boxes into code editors. Without this script the text boxes still work.
(function () {
  if (!window.CodeMirror) return;
  document.querySelectorAll("textarea.editor").forEach(function (box) {
    let tabMoves = false;
    const editor = window.CodeMirror.fromTextArea(box, {
      mode: "python",
      lineNumbers: true,
      indentUnit: 4,
      screenReaderLabel: box.dataset.label,
      extraKeys: {
        // Ctrl+M frees the Tab key, so the keyboard is never trapped. Esc would leave full screen.
        "Ctrl-M": function () { tabMoves = !tabMoves; },
        Tab: function (cm) {
          if (tabMoves) return window.CodeMirror.Pass;
          if (cm.somethingSelected()) return cm.indentSelection("add");
          return cm.replaceSelection("    ");
        },
        "Shift-Tab": function (cm) {
          if (tabMoves) return window.CodeMirror.Pass;
          return cm.indentSelection("subtract");
        },
      },
    });
    editor.on("change", function () { editor.save(); });
  });
})();
