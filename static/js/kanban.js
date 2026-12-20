(function () {
  const board = document.querySelector("[data-kanban]");
  if (!board) return;
  const csrf = board.querySelector("[name=csrfmiddlewaretoken]").value;
  let dragged = null;
  let fromList = null;

  function updateCounts() {
    board.querySelectorAll(".kanban__col").forEach((col) => {
      col.querySelector("[data-count]").textContent = col.querySelectorAll(".kcard").length;
    });
  }

  board.addEventListener("dragstart", (e) => {
    const card = e.target.closest(".kcard");
    if (!card) return;
    dragged = card;
    fromList = card.parentElement;
    card.classList.add("is-dragging");
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", card.dataset.url);
  });

  board.addEventListener("dragend", () => {
    if (dragged) dragged.classList.remove("is-dragging");
    board.querySelectorAll(".is-over").forEach((el) => el.classList.remove("is-over"));
  });

  board.querySelectorAll(".kanban__col").forEach((col) => {
    col.addEventListener("dragover", (e) => {
      if (!dragged) return;
      e.preventDefault();
      col.classList.add("is-over");
    });
    col.addEventListener("dragleave", (e) => {
      if (!col.contains(e.relatedTarget)) col.classList.remove("is-over");
    });
    col.addEventListener("drop", async (e) => {
      e.preventDefault();
      col.classList.remove("is-over");
      if (!dragged) return;
      const card = dragged;
      const prev = fromList;
      const list = col.querySelector("[data-list]");
      dragged = null;
      if (list === prev) return;
      list.prepend(card);
      updateCounts();
      card.classList.add("is-saving");
      try {
        const res = await fetch(card.dataset.url, {
          method: "POST",
          headers: {
            "X-CSRFToken": csrf,
            "X-Requested-With": "XMLHttpRequest",
            "Content-Type": "application/x-www-form-urlencoded",
          },
          body: new URLSearchParams({ status: col.dataset.status }),
        });
        const data = await res.json();
        if (!res.ok || !data.ok) throw new Error(data.error || "Не удалось сменить статус");
        if (window.crmToast) window.crmToast("Заказ: " + data.label);
      } catch (err) {
        prev.prepend(card);
        updateCounts();
        if (window.crmToast) window.crmToast(err.message, "error");
      } finally {
        card.classList.remove("is-saving");
      }
    });
  });
})();
