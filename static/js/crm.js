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

(function () {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fmt = new Intl.NumberFormat("ru-RU");

  document.querySelectorAll("[data-toasts] .toast").forEach((toast, i) => {
    setTimeout(() => toast.classList.add("is-shown"), 50 + i * 120);
    setTimeout(() => {
      toast.classList.remove("is-shown");
      setTimeout(() => toast.remove(), 400);
    }, 4500 + i * 120);
    toast.addEventListener("click", () => toast.remove());
  });

  window.crmToast = function (text, kind) {
    const box = document.querySelector("[data-toasts]");
    const toast = document.createElement("div");
    toast.className = "toast toast--" + (kind || "success");
    toast.textContent = text;
    box.appendChild(toast);
    setTimeout(() => toast.classList.add("is-shown"), 20);
    setTimeout(() => {
      toast.classList.remove("is-shown");
      setTimeout(() => toast.remove(), 400);
    }, 4000);
  };

  if (reduce) return;
  document.querySelectorAll("[data-count]").forEach((el) => {
    const target = Number(el.dataset.count) || 0;
    if (!target) return;
    const duration = 1000;
    const started = performance.now();
    function step(now) {
      const t = Math.min((now - started) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      el.textContent = fmt.format(Math.round(target * eased));
      if (t < 1) requestAnimationFrame(step);
    }
    el.textContent = "0";
    requestAnimationFrame(step);
  });
})();
