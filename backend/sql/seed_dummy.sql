-- Data dummy untuk menguji tampilan dashboard di MySQL lokal.
-- Jalankan setelah init.sql:
--   mysql -u root -p solar_iot_monitor < backend/sql/seed_dummy.sql

USE solar_iot_monitor;

INSERT INTO telemetry_logs (
    voltage_v, current_a, power_w, battery_pct, remaining_wh,
    led_green, led_red, source, notes, recorded_at
) VALUES
    (11.120, 0.3100,  3.447,  29.52,  35.42, 0, 0, 'mock', 'Pagi berawan (dummy)',        '2026-12-19 06:30:00'),
    (11.450, 0.8200,  9.389,  45.24,  54.29, 0, 0, 'mock', 'Matahari mulai naik (dummy)', '2026-12-19 07:30:00'),
    (11.820, 1.4100, 16.666,  62.86,  75.43, 0, 0, 'mock', 'Pengisian stabil (dummy)',    '2026-12-19 08:30:00'),
    (12.140, 2.0500, 24.887,  78.10,  93.72, 0, 0, 'mock', 'Cerah (dummy)',               '2026-12-19 09:30:00'),
    (12.380, 2.4800, 30.702,  89.52, 107.42, 0, 0, 'mock', 'Mendekati penuh (dummy)',     '2026-12-19 10:30:00'),
    (12.600, 2.6200, 33.012, 100.00, 120.00, 1, 0, 'mock', 'Baterai penuh (dummy)',       '2026-12-19 11:15:00'),
    (12.560, 2.1900, 27.506,  98.10, 117.72, 0, 0, 'mock', 'Arus melandai (dummy)',       '2026-12-19 11:45:00'),
    (12.310, 1.6400, 20.188,  86.19, 103.43, 0, 0, 'mock', 'Awan tipis (dummy)',          '2026-12-19 12:00:00'),
    (12.080, 1.1800, 14.254,  75.24,  90.29, 0, 0, 'mock', 'Beban aktif (dummy)',         '2026-12-19 12:15:00'),
    (11.790, 0.9400, 11.083,  61.43,  73.72, 0, 0, 'mock', 'Stabil (dummy)',              '2026-12-19 12:25:00');

INSERT INTO usage_3d_reports (
    payload_json, daily_usage_json, avg_daily_usage_wh,
    remaining_wh, remaining_days, eta_value, eta_unit, created_at
) VALUES
    (
        '{"remaining_wh": 92.0, "daily_usage_json": [{"date": "2026-12-14", "usage_wh": 36.0}, {"date": "2026-12-15", "usage_wh": 41.0}, {"date": "2026-12-16", "usage_wh": 39.0}]}',
        '[{"date": "2026-12-14", "usage_wh": 36.0}, {"date": "2026-12-15", "usage_wh": 41.0}, {"date": "2026-12-16", "usage_wh": 39.0}]',
        38.667, 92.000, 2.3793, 2.38, 'hari', '2026-12-17 08:00:00'
    ),
    (
        '{"remaining_wh": 34.5, "daily_usage_json": [{"date": "2026-12-15", "usage_wh": 41.0}, {"date": "2026-12-16", "usage_wh": 39.0}, {"date": "2026-12-17", "usage_wh": 48.0}]}',
        '[{"date": "2026-12-15", "usage_wh": 41.0}, {"date": "2026-12-16", "usage_wh": 39.0}, {"date": "2026-12-17", "usage_wh": 48.0}]',
        42.667, 34.500, 0.8086, 19.41, 'jam', '2026-12-18 08:00:00'
    ),
    (
        '{"remaining_wh": 73.7, "daily_usage_json": [{"date": "2026-12-16", "usage_wh": 38.0}, {"date": "2026-12-17", "usage_wh": 45.5}, {"date": "2026-12-18", "usage_wh": 42.5}]}',
        '[{"date": "2026-12-16", "usage_wh": 38.0}, {"date": "2026-12-17", "usage_wh": 45.5}, {"date": "2026-12-18", "usage_wh": 42.5}]',
        42.000, 73.700, 1.7548, 1.75, 'hari', '2026-12-19 12:25:00'
    );
