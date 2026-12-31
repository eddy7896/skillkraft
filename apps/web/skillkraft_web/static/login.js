// Sign-in helpers. The form works without them.
(function () {
  const password = document.getElementById("password");
  const show = document.getElementById("show");
  const caps = document.querySelector(".caps");
  show.closest("label").hidden = false;
  show.addEventListener("change", function () {
    password.type = show.checked ? "text" : "password";
  });
  password.addEventListener("keyup", function (event) {
    caps.hidden = !event.getModifierState("CapsLock");
  });
})();
