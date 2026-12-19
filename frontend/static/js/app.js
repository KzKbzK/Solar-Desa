(() => {
  const SAMPLE_USAGE_PAYLOAD = {
    remaining_wh: 42.5,
    daily_usage_json: [
      { date: "2026-12-16", usage_wh: 38.0 },
      { date: "2026-12-17", usage_wh: 45.5 },
      { date: "2026-12-18", usage_wh: 42.5 },
    ],
  };

  let useDummyMode = true;

  function el(id) {
    return document.getElementById(id);
  }

  function formatNumber(val, digits = 2) {
    const num = Number(val);
    return Number.isFinite(num) ? num.toFixed(digits) : "--";
  }

  function formatDateTime(isoValue) {
    if (!isoValue) return "--";
    const dt = new Date(isoValue);
    if (Number.isNaN(dt.getTime())) return String(isoValue);
    return dt.toLocaleString("id-ID", {
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function showNotice(message, variant = "info") {
    const box = el("global-alert");
    if (!box) return;
    box.className = `notice-banner notice-${variant} mb-3`;
    box.textContent = message;
  }

  function hideNotice() {
    const box = el("global-alert");
    if (!box) return;
    box.className = "notice-banner d-none mb-3";
    box.textContent = "";
  }

  function showFormFeedback(message, variant = "success") {
    const box = el("usage-form-feedback");
    if (!box) return;
    box.className = `notice-banner notice-${variant} mt-3 mb-0 small`;
    box.textContent = message;
  }

  function updateModeToggleButton() {
    const btn = el("btn-toggle-dummy");
    if (!btn) return;
    btn.classList.toggle("active", useDummyMode);
    btn.textContent = useDummyMode ? "Data dummy: aktif" : "Data dummy: mati";
  }

  function updateLedIndicators(ledGreen, ledRed) {
    el("led-green-dot")?.classList.toggle("active", Boolean(ledGreen));
    el("led-red-dot")?.classList.toggle("active", Boolean(ledRed));
    const greenLabel = el("led-green-label");
    const redLabel = el("led-red-label");
    if (greenLabel) greenLabel.textContent = ledGreen ? "Menyala" : "Mati";
    if (redLabel) redLabel.textContent = ledRed ? "Menyala" : "Mati";
  }

  function renderTelemetry(record, hwStatus) {
    if (hwStatus && Array.isArray(hwStatus.lcd_lines) && hwStatus.lcd_lines.length >= 2) {
      if (hwStatus.lcd_lines[0]) el("lcd-line-1").textContent = hwStatus.lcd_lines[0];
      if (hwStatus.lcd_lines[1]) el("lcd-line-2").textContent = hwStatus.lcd_lines[1];
    }

    if (!record) {
      el("metric-battery-pct").textContent = "--%";
      el("metric-voltage").textContent = "-- V";
      el("metric-power-w").textContent = "-- W";
      el("metric-current").textContent = "-- A";
      el("metric-remaining-wh").textContent = "Sisa: -- Wh";
      el("metric-source").textContent = "kosong";
      updateLedIndicators(false, false);
      return;
    }

    const pct = Math.max(0, Math.min(100, Number(record.battery_pct || 0)));
    const powerW = Number(record.power_w || 0);

    el("metric-battery-pct").textContent = `${formatNumber(pct, 1)}%`;
    el("metric-voltage").textContent = `${formatNumber(record.voltage_v, 2)} V`;
    el("metric-power-w").textContent = `${formatNumber(powerW, 2)} W`;
    el("metric-current").textContent = `${formatNumber(record.current_a, 3)} A`;
    el("metric-remaining-wh").textContent = `Sisa: ${formatNumber(record.remaining_wh, 2)} Wh`;
    el("metric-source").textContent = useDummyMode ? "dummy (pratinjau)" : record.source || "ina219";

    const bar = el("battery-progress");
    if (bar) {
      bar.style.width = `${pct}%`;
      bar.setAttribute("aria-valuenow", String(pct));
      bar.className = "battery-fill";
      if (pct < 20) bar.classList.add("is-low");
      else if (pct < 50) bar.classList.add("is-mid");
    }

    el("lcd-line-1").textContent = `Bat: ${pct.toFixed(1).padStart(5, " ")}%`.padEnd(16, " ");
    el("lcd-line-2").textContent = `In : ${powerW.toFixed(2).padStart(5, " ")} W`.padEnd(16, " ");
    updateLedIndicators(Boolean(record.led_green), Boolean(record.led_red));
  }

  function renderPrediction(report) {
    if (!report) {
      el("metric-eta-value").textContent = "--";
      el("metric-eta-unit").textContent = "";
      el("metric-avg-3d").textContent = "-- Wh/hari";
      el("metric-eta-updated").textContent = "--";
      el("usage-avg-pill").textContent = "Avg: --";
      window.SolarCharts.updateUsageChart([], 0);
      return;
    }

    el("metric-eta-value").textContent = formatNumber(report.eta_value, 2);
    el("metric-eta-unit").textContent = report.eta_unit || "";
    el("metric-avg-3d").textContent = `${formatNumber(report.avg_daily_usage_wh, 2)} Wh/hari`;
    el("metric-eta-updated").textContent = formatDateTime(report.created_at);
    el("usage-avg-pill").textContent = `Avg: ${formatNumber(report.avg_daily_usage_wh, 2)} Wh`;
    window.SolarCharts.updateUsageChart(
      Array.isArray(report.daily_usage_json) ? report.daily_usage_json : [],
      report.avg_daily_usage_wh
    );
  }

  function renderReportsTable(rows) {
    const body = el("reports-table-body");
    if (!body) return;
    if (!Array.isArray(rows) || rows.length === 0) {
      body.innerHTML =
        '<tr><td colspan="4" class="text-center text-muted-ink py-4">Belum ada laporan prediksi. Kirim JSON 3 hari pada formulir di samping.</td></tr>';
      return;
    }

    body.innerHTML = rows
      .map(
        (row) => `
        <tr>
          <td class="ps-3 fw-semibold tabular-nums">${formatNumber(row.eta_value, 2)} ${row.eta_unit}</td>
          <td class="text-end tabular-nums">${formatNumber(row.remaining_wh, 2)}</td>
          <td class="text-end tabular-nums">${formatNumber(row.avg_daily_usage_wh, 2)} Wh/hari</td>
          <td class="text-end pe-3 text-muted-ink tabular-nums">${formatDateTime(row.created_at)}</td>
        </tr>`
      )
      .join("");
  }

  function renderDummyDashboard(reason) {
    const badge = el("badge-db-status");
    badge.className = "status-tag status-warn";
    badge.textContent = "Data dummy aktif";
    updateModeToggleButton();

    const latestTel = window.SolarDummy.getLatestTelemetry();
    const history = window.SolarDummy.getTelemetryHistory(30);
    const latestReport = window.SolarDummy.getLatestReport();
    const reports = window.SolarDummy.getReportsHistory(10);

    renderTelemetry(latestTel, null);
    el("power-history-count").textContent = `${history.length} titik`;
    window.SolarCharts.updatePowerChart(history);
    renderPrediction(latestReport);
    renderReportsTable(reports);

    showNotice(
      reason ||
        "Menampilkan data dummy (pratinjau). Nyalakan MySQL lalu matikan tombol Data dummy untuk beralih ke data sensor asli.",
      "info"
    );
  }

  async function refreshLiveDashboard() {
    const badge = el("badge-db-status");
    try {
      const health = await window.SolarAPI.getHealth();
      if (!health.database || !health.database.connected) {
        throw new Error("MySQL belum terhubung.");
      }
      badge.className = "status-tag status-ok";
      badge.textContent = "MySQL terhubung";
      hideNotice();

      const [latestTel, telHistory, latestUsage, usageHistory] = await Promise.all([
        window.SolarAPI.getLatestTelemetry(),
        window.SolarAPI.getTelemetryHistory(30),
        window.SolarAPI.getLatestUsage3D(),
        window.SolarAPI.getUsage3DHistory(10),
      ]);

      renderTelemetry(latestTel.data, latestTel.hardware);
      const historyRows = telHistory.data || [];
      el("power-history-count").textContent = `${historyRows.length} titik`;
      window.SolarCharts.updatePowerChart(historyRows);
      renderPrediction(latestUsage.data);
      renderReportsTable(usageHistory.data || []);
    } catch (err) {
      useDummyMode = true;
      renderDummyDashboard(
        `MySQL belum tersedia (${err.message}). Otomatis beralih ke data dummy (pratinjau).`
      );
    }
  }

  async function refreshDashboard() {
    updateModeToggleButton();
    if (useDummyMode) {
      renderDummyDashboard();
      return;
    }
    await refreshLiveDashboard();
  }

  async function handleReadSensor() {
    const button = el("btn-read-sensor");
    button.disabled = true;
    button.textContent = "Membaca...";

    try {
      if (useDummyMode) {
        const record = window.SolarDummy.nextSensorReading();
        const history = window.SolarDummy.getTelemetryHistory(30);
        renderTelemetry(record, null);
        el("power-history-count").textContent = `${history.length} titik`;
        window.SolarCharts.updatePowerChart(history);
        return;
      }

      const response = await window.SolarAPI.readSensorNow();
      renderTelemetry(response.data, response.hardware);
      const history = await window.SolarAPI.getTelemetryHistory(30);
      const historyRows = history.data || [];
      el("power-history-count").textContent = `${historyRows.length} titik`;
      window.SolarCharts.updatePowerChart(historyRows);
      hideNotice();
    } catch (err) {
      showNotice(`Gagal membaca/menyimpan sensor: ${err.message}`, "danger");
    } finally {
      button.disabled = false;
      button.textContent = "Baca sensor sekarang";
    }
  }

  async function handleUsageSubmit(event) {
    event.preventDefault();
    const textarea = el("usage-json-input");
    const button = el("btn-submit-usage");

    let payload;
    try {
      payload = JSON.parse(textarea.value);
    } catch (_err) {
      showFormFeedback("Format JSON tidak valid. Periksa tanda koma dan kurung.", "danger");
      return;
    }

    button.disabled = true;
    button.textContent = "Menghitung...";
    try {
      if (useDummyMode) {
        const saved = window.SolarDummy.submitUsage3D(payload);
        renderPrediction(saved);
        renderReportsTable(window.SolarDummy.getReportsHistory(10));
        showFormFeedback(
          `[Dummy] Rata-rata 3 hari: ${formatNumber(saved.avg_daily_usage_wh, 2)} Wh/hari, ` +
            `sisa waktu: ${formatNumber(saved.eta_value, 2)} ${saved.eta_unit}.`,
          "success"
        );
        return;
      }

      const res = await window.SolarAPI.submitUsage3D(payload);
      const pred = res.prediction || res.data;
      showFormFeedback(
        `Tersimpan di MySQL. Rata-rata 3 hari: ${formatNumber(pred.avg_daily_usage_wh, 2)} Wh/hari, ` +
          `sisa waktu: ${formatNumber(pred.eta_value, 2)} ${pred.eta_unit}.`,
        "success"
      );
      renderPrediction(res.data || pred);
      const history = await window.SolarAPI.getUsage3DHistory(10);
      renderReportsTable(history.data || []);
    } catch (err) {
      showFormFeedback(err.message, "danger");
    } finally {
      button.disabled = false;
      button.textContent = "Hitung dan simpan";
    }
  }

  function bindEvents() {
    el("btn-toggle-dummy")?.addEventListener("click", () => {
      useDummyMode = !useDummyMode;
      refreshDashboard();
    });
    el("btn-read-sensor")?.addEventListener("click", handleReadSensor);
    el("btn-refresh")?.addEventListener("click", refreshDashboard);
    el("usage-3d-form")?.addEventListener("submit", handleUsageSubmit);
    el("btn-load-sample")?.addEventListener("click", () => {
      el("usage-json-input").value = JSON.stringify(SAMPLE_USAGE_PAYLOAD, null, 2);
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    window.SolarCharts.initCharts();
    el("usage-json-input").value = JSON.stringify(SAMPLE_USAGE_PAYLOAD, null, 2);
    bindEvents();
    refreshDashboard();
  });
})();
