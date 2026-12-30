// Concept pictures (ADR-0017). Without this script every picture is still readable as text.
document.querySelectorAll("[data-picture]").forEach(function (picture) {
  const control = picture.querySelector(".control");
  if (!control) return;
  control.hidden = false;
  const kind = picture.dataset.picture;

  if (kind === "line") {
    const range = control.querySelector("input");
    const show = function () {
      const value = Number(range.value);
      control.querySelector("output").textContent = value;
      picture.querySelectorAll("[data-from]").forEach(function (zone) {
        const here = value >= Number(zone.dataset.from) && value <= Number(zone.dataset.to);
        zone.classList.toggle("here", here);
      });
    };
    range.addEventListener("input", show);
    show();
  }

  if (kind === "table") {
    const boxes = control.querySelectorAll("input");
    const show = function () {
      const when = Array.from(boxes, function (box) { return box.checked ? "1" : "0"; }).join("");
      picture.querySelectorAll("tr[data-when]").forEach(function (row) {
        row.classList.toggle("here", row.dataset.when === when);
      });
    };
    control.addEventListener("change", show);
    show();
  }

  if (kind === "states") {
    const says = control.querySelector("[data-says]");
    control.addEventListener("click", function (click) {
      const button = click.target.closest("button[data-event]");
      if (!button) return;
      const now = picture.querySelector("[data-state][aria-current]");
      const event = button.dataset.event;
      const move = Array.from(picture.querySelectorAll("li[data-event]")).find(function (item) {
        return item.dataset.from === now.dataset.state && item.dataset.event === event;
      });
      if (!move) {
        says.textContent = "Refused: '" + event + "' is not allowed from " + now.dataset.state + ". A test should check this.";
        return;
      }
      now.removeAttribute("aria-current");
      picture.querySelector('[data-state="' + move.dataset.to + '"]').setAttribute("aria-current", "true");
      says.textContent = "'" + event + "' moved " + move.dataset.from + " to " + move.dataset.to + ".";
    });
  }
});
