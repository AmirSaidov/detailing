(function () {
  const body = document.body;
  const burger = document.querySelector("[data-burger]");
  if (!burger) return;

  function setOpen(open) {
    body.classList.toggle("menu-open", open);
    burger.setAttribute("aria-expanded", String(open));
  }

  burger.addEventListener("click", () => setOpen(!body.classList.contains("menu-open")));
  document.querySelectorAll("[data-close-menu]").forEach((el) =>
    el.addEventListener("click", () => setOpen(false))
  );
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") setOpen(false);
  });
})();
