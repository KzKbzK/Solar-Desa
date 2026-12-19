window.SolarDummy = (() => {
  const telemetrySeed = [
    { voltage_v: 11.12, current_a: 0.31, power_w: 3.45, battery_pct: 29.5, remaining_wh: 35.42, led_green: false, led_red: false, source: "dummy", recorded_at: "2026-12-19T06:30:00" },
    { voltage_v: 11.45, current_a: 0.82, power_w: 9.39, battery_pct: 45.2, remaining_wh: 54.29, led_green: false, led_red: false, source: "dummy", recorded_at: "2026-12-19T07:30:00" },
    { voltage_v: 11.82, current_a: 1.41, power_w: 16.67, battery_pct: 62.9, remaining_wh: 75.43, led_green: false, led_red: false, source: "dummy", recorded_at: "2026-12-19T08:30:00" },
    { voltage_v: 12.14, current_a: 2.05, power_w: 24.89, battery_pct: 78.1, remaining_wh: 93.72, led_green: false, led_red: false, source: "dummy", recorded_at: "2026-12-19T09:30:00" },
    { voltage_v: 12.38, current_a: 2.48, power_w: 30.70, battery_pct: 89.5, remaining_wh: 107.42, led_green: false, led_red: false, source: "dummy", recorded_at: "2026-12-19T10:30:00" },
    { voltage_v: 12.60, current_a: 2.62, power_w: 33.01, battery_pct: 100.0, remaining_wh: 120.00, led_green: true, led_red: false, source: "dummy", recorded_at: "2026-12-19T11:15:00" },
    { voltage_v: 12.56, current_a: 2.19, power_w: 27.51, battery_pct: 98.1, remaining_wh: 117.72, led_green: false, led_red: false, source: "dummy", recorded_at: "2026-12-19T11:45:00" },
    { voltage_v: 12.31, current_a: 1.64, power_w: 20.19, battery_pct: 86.2, remaining_wh: 103.43, led_green: false, led_red: false, source: "dummy", recorded_at: "2026-12-19T12:00:00" },
    { voltage_v: 12.08, current_a: 1.18, power_w: 14.25, battery_pct: 75.2, remaining_wh: 90.29, led_green: false, led_red: false, source: "dummy", recorded_at: "2026-12-19T12:15:00" },
    { voltage_v: 11.79, current_a: 0.94, power_w: 11.08, battery_pct: 61.4, remaining_wh: 73.72, led_green: false, led_red: false, source: "dummy", recorded_at: "2026-12-19T12:25:00" },
  ];

  // Cycles normal, full (green LED), and low (red LED) so operators can inspect every indicator state.
  const nextReadingPresets = [
    { voltage_v: 12.60, current_a: 2.40, power_w: 30.24, battery_pct: 100.0, remaining_wh: 120.00, led_green: true, led_red: false },
    { voltage_v: 10.82, current_a: 0.24, power_w: 2.60, battery_pct: 15.2, remaining_wh: 18.24, led_green: false, led_red: true },
    { voltage_v: 12.02, current_a: 1.52, power_w: 18.27, battery_pct: 72.4, remaining_wh: 86.88, led_green: false, led_red: false },
  ];

  const reportsSeed = [
    {
      id: 3,
      remaining_wh: 73.7,
      avg_daily_usage_wh: 42.0,
      remaining_days: 1.7548,
      eta_value: 1.75,
      eta_unit: "hari",
      daily_usage_json: [
        { date: "2026-12-16", usage_wh: 38.0 },
        { date: "2026-12-17", usage_wh: 45.5 },
        { date: "2026-12-18", usage_wh: 42.5 },
      ],
      created_at: "2026-12-19T12:25:00",
    },
    {
      id: 2,
      remaining_wh: 34.5,
      avg_daily_usage_wh: 42.667,
      remaining_days: 0.8086,
      eta_value: 19.41,
      eta_unit: "jam",
      daily_usage_json: [
        { date: "2026-12-15", usage_wh: 41.0 },
        { date: "2026-12-16", usage_wh: 39.0 },
        { date: "2026-12-17", usage_wh: 48.0 },
      ],
      created_at: "2026-12-18T08:00:00",
    },
    {
      id: 1,
      remaining_wh: 92.0,
      avg_daily_usage_wh: 38.667,
      remaining_days: 2.3793,
      eta_value: 2.38,
      eta_unit: "hari",
      daily_usage_json: [
        { date: "2026-12-14", usage_wh: 36.0 },
        { date: "2026-12-15", usage_wh: 41.0 },
        { date: "2026-12-16", usage_wh: 39.0 },
      ],
      created_at: "2026-12-17T08:00:00",
    },
  ];

  let telemetry = telemetrySeed.map((row) => ({ ...row }));
  let reports = reportsSeed.map((row) => ({
    ...row,
    daily_usage_json: row.daily_usage_json.map((e) => ({ ...e })),
  }));
  let presetIndex = 0;

  function computePrediction(payload) {
    if (!payload || typeof payload !== "object") {
      throw new Error("Body request harus berupa objek JSON.");
    }
    const remainingWh = Number(payload.remaining_wh);
    if (!Number.isFinite(remainingWh) || remainingWh < 0) {
      throw new Error("Field 'remaining_wh' wajib berupa angka >= 0.");
    }
    if (!Array.isArray(payload.daily_usage_json) || payload.daily_usage_json.length < 3) {
      const count = Array.isArray(payload.daily_usage_json) ? payload.daily_usage_json.length : 0;
      throw new Error(
        `Data penggunaan kurang dari 3 hari (diterima ${count} entri). Sediakan minimal 3 entri.`
      );
    }

    const last3 = payload.daily_usage_json.slice(-3).map((item, idx) => {
      if (!item || typeof item !== "object" || !Number.isFinite(Number(item.usage_wh))) {
        throw new Error(`Entri daily_usage_json[${idx}] wajib memiliki 'usage_wh' berupa angka.`);
      }
      const usage = Number(item.usage_wh);
      if (usage < 0) {
        throw new Error(`Entri daily_usage_json[${idx}].usage_wh tidak boleh negatif.`);
      }
      return {
        date: String(item.date || `Hari-${idx + 1}`).trim(),
        usage_wh: usage,
      };
    });

    const avg3d = last3.reduce((sum, entry) => sum + entry.usage_wh, 0) / 3;
    if (avg3d <= 0) {
      throw new Error("Rata-rata penggunaan 3 hari (avg_3d) harus lebih dari 0 Wh/hari.");
    }

    const remainingDays = remainingWh / avg3d;
    const isDays = remainingDays > 1;
    const etaValue = Number((isDays ? remainingDays : remainingDays * 24).toFixed(2));
    const etaUnit = isDays ? "hari" : "jam";

    const report = {
      id: reports.length + 1,
      remaining_wh: Number(remainingWh.toFixed(3)),
      avg_daily_usage_wh: Number(avg3d.toFixed(3)),
      remaining_days: Number(remainingDays.toFixed(4)),
      eta_value: etaValue,
      eta_unit: etaUnit,
      daily_usage_json: last3,
      created_at: new Date().toISOString(),
    };
    reports.unshift(report);
    return report;
  }

  return {
    getLatestTelemetry: () => telemetry[telemetry.length - 1] || null,
    getTelemetryHistory: (limit = 30) => telemetry.slice(-limit),
    nextSensorReading: () => {
      const preset = nextReadingPresets[presetIndex % nextReadingPresets.length];
      presetIndex += 1;
      const record = {
        ...preset,
        source: "dummy",
        recorded_at: new Date().toISOString(),
      };
      telemetry.push(record);
      return record;
    },
    getLatestReport: () => reports[0] || null,
    getReportsHistory: (limit = 10) => reports.slice(0, limit),
    submitUsage3D: computePrediction,
  };
})();
