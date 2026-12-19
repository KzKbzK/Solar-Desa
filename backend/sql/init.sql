-- Jalankan dengan: mysql -u root -p < backend/sql/init.sql

CREATE DATABASE IF NOT EXISTS solar_iot_monitor
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE solar_iot_monitor;

-- Log pembacaan sensor INA219 & status indikator LED
CREATE TABLE IF NOT EXISTS telemetry_logs (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    voltage_v DECIMAL(8, 3) NOT NULL COMMENT 'Tegangan baterai/bus (Volt)',
    current_a DECIMAL(8, 4) NOT NULL COMMENT 'Arus pengisian masuk (Ampere)',
    power_w DECIMAL(10, 3) NOT NULL COMMENT 'Daya masuk panel surya (Watt)',
    battery_pct DECIMAL(5, 2) NOT NULL COMMENT 'Persentase baterai 0-100 (%)',
    remaining_wh DECIMAL(10, 2) NOT NULL COMMENT 'Estimasi sisa energi baterai (Wh)',
    led_green TINYINT(1) NOT NULL DEFAULT 0 COMMENT '1 jika baterai 100%',
    led_red TINYINT(1) NOT NULL DEFAULT 0 COMMENT '1 jika baterai < 20%',
    source VARCHAR(32) NOT NULL DEFAULT 'ina219' COMMENT 'ina219 | mock | api',
    notes VARCHAR(255) NULL,
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_telemetry_recorded_at (recorded_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Laporan & hasil prediksi sisa waktu berdasarkan rata-rata penggunaan 3 hari terakhir
CREATE TABLE IF NOT EXISTS usage_3d_reports (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    payload_json JSON NOT NULL COMMENT 'Payload JSON mentah dari request',
    daily_usage_json JSON NOT NULL COMMENT 'Array 3 entri penggunaan terakhir (usage_wh)',
    avg_daily_usage_wh DECIMAL(10, 3) NOT NULL COMMENT 'Rata-rata konsumsi harian 3 hari (Wh/hari)',
    remaining_wh DECIMAL(10, 3) NOT NULL COMMENT 'Sisa kapasitas baterai saat prediksi (Wh)',
    remaining_days DECIMAL(10, 4) NOT NULL COMMENT 'remaining_wh / avg_daily_usage_wh',
    eta_value DECIMAL(10, 2) NOT NULL COMMENT 'Nilai estimasi sisa waktu (hari atau jam)',
    eta_unit ENUM('hari', 'jam') NOT NULL COMMENT 'hari jika > 1 hari, jam jika <= 1 hari',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_usage_3d_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
