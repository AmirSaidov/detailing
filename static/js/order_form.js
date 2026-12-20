(function () {
  const form = document.querySelector("[data-order-form]");
  if (!form) return;
  const clientSelect = form.querySelector("#id_client");
  const carSelect = form.querySelector("[data-car-select]");
  const newClient = form.querySelector("[data-new-client]");
  const newCar = form.querySelector("[data-new-car]");
  const startInput = form.querySelector("#id_start");
  const totalEl = form.querySelector("[data-total]");
  const durationEl = form.querySelector("[data-duration]");
  const endEl = form.querySelector("[data-end]");
  const checks = form.querySelectorAll("input[name=services]");
  const fmt = new Intl.NumberFormat("ru-RU");

  function syncClient() {
    const id = clientSelect.value;
    newClient.hidden = Boolean(id);
    carSelect.querySelectorAll("option[data-client]").forEach((opt) => {
      const show = Boolean(id) && opt.dataset.client === id;
      opt.hidden = !show;
      opt.disabled = !show;
      if (!show && opt.selected) carSelect.value = "";
    });
    syncCar();
  }

  function syncCar() {
    newCar.hidden = Boolean(carSelect.value);
  }

  function recalc() {
    let total = 0;
    let minutes = 0;
    checks.forEach((c) => {
      c.closest(".service-opt").classList.toggle("is-checked", c.checked);
      if (!c.checked) return;
      total += Number(c.dataset.price);
      minutes += Number(c.dataset.duration);
    });
    totalEl.textContent = fmt.format(total);
    if (!minutes) {
      durationEl.textContent = "—";
      endEl.textContent = "—";
      return;
    }
    const h = Math.floor(minutes / 60);
    const m = minutes % 60;
    durationEl.textContent = (h ? `${h} ч ` : "") + (m ? `${m} мин` : "");
    if (!startInput.value) {
      endEl.textContent = "—";
      return;
    }
    const end = new Date(new Date(startInput.value).getTime() + minutes * 60000);
    const pad = (n) => String(n).padStart(2, "0");
    endEl.textContent = `${pad(end.getDate())}.${pad(end.getMonth() + 1)} ${pad(end.getHours())}:${pad(end.getMinutes())}`;
  }

  clientSelect.addEventListener("change", syncClient);
  carSelect.addEventListener("change", syncCar);
  startInput.addEventListener("input", recalc);
  checks.forEach((c) => c.addEventListener("change", recalc));
  syncClient();
  recalc();
})();
