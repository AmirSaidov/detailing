(function () {
  const dataEl = document.getElementById("chart-data");
  if (!dataEl || !window.Chart) return;
  const data = JSON.parse(dataEl.textContent);
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const accent = "#81D8D0";
  const muted = "#A5A9B0";
  const line = "#222428";
  const fmt = new Intl.NumberFormat("ru-RU");

  Chart.defaults.color = muted;
  Chart.defaults.borderColor = line;
  Chart.defaults.font.family = "Manrope, system-ui, sans-serif";
  Chart.defaults.animation = reduce ? false : { duration: 1100, easing: "easeOutQuart" };
  Chart.defaults.plugins.legend.display = false;

  const grid = { color: line };

  new Chart(document.getElementById("chart-revenue"), {
    type: "line",
    data: {
      labels: data.revenue.labels,
      datasets: [{
        data: data.revenue.values,
        borderColor: accent,
        backgroundColor: "rgba(129, 216, 208, .12)",
        fill: true,
        tension: 0.35,
        pointRadius: 2,
        pointHoverRadius: 5,
      }],
    },
    options: {
      maintainAspectRatio: false,
      scales: { x: { grid: { display: false } }, y: { grid, beginAtZero: true, ticks: { callback: (v) => fmt.format(v) } } },
      plugins: { tooltip: { callbacks: { label: (c) => fmt.format(c.parsed.y) + " сом" } } },
    },
  });

  new Chart(document.getElementById("chart-services"), {
    type: "bar",
    data: {
      labels: data.services.labels,
      datasets: [{ data: data.services.values, backgroundColor: accent, borderRadius: 6 }],
    },
    options: {
      indexAxis: "y",
      maintainAspectRatio: false,
      scales: { x: { grid, beginAtZero: true, ticks: { precision: 0 } }, y: { grid: { display: false } } },
    },
  });

  new Chart(document.getElementById("chart-sources"), {
    type: "doughnut",
    data: {
      labels: data.sources.labels,
      datasets: [{
        data: data.sources.values,
        backgroundColor: [accent, "#5B8DEF", "#F5A623", "#B794F6"],
        borderColor: "#121316",
        borderWidth: 3,
      }],
    },
    options: {
      maintainAspectRatio: false,
      cutout: "62%",
      plugins: { legend: { display: true, position: "bottom", labels: { boxWidth: 10, boxHeight: 10, padding: 14 } } },
    },
  });

  new Chart(document.getElementById("chart-masters"), {
    type: "bar",
    data: {
      labels: data.masters.labels,
      datasets: [{ data: data.masters.values, backgroundColor: data.masters.colors, borderRadius: 6 }],
    },
    options: {
      maintainAspectRatio: false,
      scales: { x: { grid: { display: false } }, y: { grid, beginAtZero: true } },
      plugins: { tooltip: { callbacks: { label: (c) => c.parsed.y + " ч" } } },
    },
  });
})();
