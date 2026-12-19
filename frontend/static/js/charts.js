window.SolarCharts = (() => {
  let powerChart = null;
  let usageChart = null;

  function formatShortTime(isoValue) {
    if (!isoValue) return "-";
    const dt = new Date(isoValue);
    if (Number.isNaN(dt.getTime())) return String(isoValue);
    return dt.toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit" });
  }

  function initCharts() {
    if (typeof Chart === "undefined") return;
    const powerCanvas = document.getElementById("powerChart");
    const usageCanvas = document.getElementById("usageChart");

    if (powerCanvas && !powerChart) {
      powerChart = new Chart(powerCanvas, {
        type: "line",
        data: {
          labels: [],
          datasets: [
            {
              label: "Daya masuk (W)",
              data: [],
              borderColor: "#146c43",
              backgroundColor: "rgba(20, 108, 67, 0.12)",
              borderWidth: 2,
              pointRadius: 3,
              pointHoverRadius: 5,
              tension: 0.25,
              fill: true,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          interaction: { mode: "index", intersect: false },
          plugins: {
            legend: { display: true, position: "top", align: "start" },
          },
          scales: {
            y: {
              beginAtZero: true,
              title: { display: true, text: "Watt (W)" },
              grid: { color: "#e5eae7" },
            },
            x: {
              ticks: { maxTicksLimit: 8 },
              grid: { display: false },
            },
          },
        },
      });
    }

    if (usageCanvas && !usageChart) {
      usageChart = new Chart(usageCanvas, {
        type: "bar",
        data: {
          labels: [],
          datasets: [
            {
              label: "Penggunaan (Wh)",
              data: [],
              backgroundColor: "#2e7d57",
              borderColor: "#146c43",
              borderWidth: 1,
              borderRadius: 4,
            },
            {
              label: "Rata-rata 3 hari (Wh)",
              type: "line",
              data: [],
              borderColor: "#b26b00",
              backgroundColor: "transparent",
              borderWidth: 2,
              borderDash: [6, 4],
              pointRadius: 0,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: true, position: "top", align: "start" },
          },
          scales: {
            y: {
              beginAtZero: true,
              title: { display: true, text: "Energi (Wh)" },
              grid: { color: "#e5eae7" },
            },
            x: {
              grid: { display: false },
            },
          },
        },
      });
    }
  }

  function toggleEmpty(id, isEmpty) {
    const emptyEl = document.getElementById(id);
    if (emptyEl) emptyEl.classList.toggle("d-none", !isEmpty);
  }

  function updatePowerChart(rows) {
    initCharts();
    const safeRows = Array.isArray(rows) ? rows : [];
    toggleEmpty("power-empty", safeRows.length === 0);
    if (!powerChart) return;
    powerChart.data.labels = safeRows.map((r) => formatShortTime(r.recorded_at));
    powerChart.data.datasets[0].data = safeRows.map((r) => Number(r.power_w || 0));
    powerChart.update();
  }

  function updateUsageChart(dailyEntries, avgWh) {
    initCharts();
    const entries = Array.isArray(dailyEntries) ? dailyEntries : [];
    toggleEmpty("usage-empty", entries.length === 0);
    if (!usageChart) return;
    const avgVal = Number(avgWh || 0);
    usageChart.data.labels = entries.map((e, i) => e.date || `Hari ${i + 1}`);
    usageChart.data.datasets[0].data = entries.map((e) => Number(e.usage_wh || 0));
    usageChart.data.datasets[1].data = entries.map(() => avgVal);
    usageChart.update();
  }

  return { initCharts, updatePowerChart, updateUsageChart };
})();
