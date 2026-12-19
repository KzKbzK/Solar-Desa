window.SolarAPI = (() => {
  async function requestJson(url, options = {}) {
    const response = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });

    let data = null;
    try {
      data = await response.json();
    } catch (_err) {
      data = null;
    }

    if (!response.ok) {
      const error = new Error((data && data.error) || `Permintaan gagal (HTTP ${response.status})`);
      error.status = response.status;
      error.payload = data;
      throw error;
    }
    return data;
  }

  return {
    getHealth: () => requestJson("/api/health"),
    getLatestTelemetry: () => requestJson("/api/telemetry/latest"),
    getTelemetryHistory: (limit = 30) => requestJson(`/api/telemetry/history?limit=${limit}`),
    readSensorNow: () => requestJson("/api/telemetry/read", { method: "POST" }),
    submitUsage3D: (payload) =>
      requestJson("/api/usage-3d", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    getLatestUsage3D: () => requestJson("/api/usage-3d/latest"),
    getUsage3DHistory: (limit = 10) => requestJson(`/api/usage-3d/history?limit=${limit}`),
  };
})();
