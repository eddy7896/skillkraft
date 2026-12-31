"use strict";
// Search and sort for the trainer's tables. Without this script the tables are complete and readable.
// The state lives here, so it is put back after the board refreshes itself.
(function () {
  const sorted = {};
  const wanted = {};

  function value(row, column) {
    const cell = row.cells[column];
    return cell.dataset.sort !== undefined ? cell.dataset.sort : cell.textContent.trim();
  }

  function apply() {
    document.querySelectorAll("table[data-sortable]").forEach(function (table, index) {
      const body = table.tBodies[0];
      const search = (wanted[table.dataset.group] || "").toLowerCase();
      const state = sorted[index];
      Array.from(table.tHead.rows[0].cells).forEach(function (head, column) {
        let button = head.querySelector("button");
        if (!button) {
          button = document.createElement("button");
          button.type = "button";
          button.className = "sort";
          button.textContent = head.textContent;
          head.textContent = "";
          head.appendChild(button);
          button.addEventListener("click", function () {
            const now = sorted[index];
            sorted[index] = { column: column, down: !!now && now.column === column && !now.down };
            apply();
          });
        }
        if (state && state.column === column) head.setAttribute("aria-sort", state.down ? "descending" : "ascending");
        else head.removeAttribute("aria-sort");
      });
      const rows = Array.from(body.rows);
      if (state) {
        rows.sort(function (a, b) {
          const order = value(a, state.column).localeCompare(value(b, state.column), undefined, { numeric: true });
          return state.down ? -order : order;
        });
        rows.forEach(function (row) { body.appendChild(row); });
      }
      rows.forEach(function (row) { row.hidden = !row.cells[0].textContent.toLowerCase().includes(search); });
    });
  }

  document.querySelectorAll("[data-filter]").forEach(function (input) {
    input.addEventListener("input", function () {
      wanted[input.dataset.filter] = input.value.trim();
      apply();
    });
  });
  document.addEventListener("htmx:afterSettle", apply);
  apply();
})();
