"use strict";
// Copy or download the new passwords. They stay in this page and are never stored.
(function () {
  const rows = Array.from(document.querySelectorAll("#passwords tr[data-username]"));
  if (!rows.length) return;
  const csv = ["user_id,password"]
    .concat(rows.map(function (row) { return row.dataset.username + "," + row.dataset.password; }))
    .join("\r\n");
  const note = document.getElementById("copied");
  const copy = document.getElementById("copy");
  const download = document.getElementById("download");
  copy.hidden = false;
  download.hidden = false;
  copy.addEventListener("click", function () {
    navigator.clipboard.writeText(csv).then(
      function () { note.textContent = "Copied."; },
      function () { note.textContent = "Copying was blocked. Use the download instead."; }
    );
  });
  download.addEventListener("click", function () {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    link.download = "skillkraft-passwords.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  });
})();
