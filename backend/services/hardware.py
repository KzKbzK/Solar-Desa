"""Hardware abstraction layer for INA219 (I2C), LCD I2C 16x2, and LED indicators.

Supports `MOCK_HARDWARE=true` so the application runs cleanly on macOS/PC without
Raspberry Pi GPIO/I2C packages or physical hardware.
"""

from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass

from backend.app.config import Settings, settings

logger = logging.getLogger(__name__)


def calculate_battery_pct(
    voltage_v: float,
    *,
    empty_voltage: float = settings.battery_empty_voltage,
    full_voltage: float = settings.battery_full_voltage,
) -> float:
    """Map battery voltage linearly into a clamped 0..100 percentage."""
    if full_voltage <= empty_voltage:
        return 0.0
    ratio = (voltage_v - empty_voltage) / (full_voltage - empty_voltage)
    return round(max(0.0, min(100.0, ratio * 100.0)), 2)


def calculate_remaining_wh(
    battery_pct: float,
    *,
    capacity_wh: float = settings.battery_capacity_wh,
) -> float:
    """Estimate remaining energy (Wh) from battery percentage and nominal capacity."""
    clamped = max(0.0, min(100.0, battery_pct))
    return round((clamped / 100.0) * max(0.0, capacity_wh), 2)


def compute_led_states(battery_pct: float) -> tuple[bool, bool]:
    """Return `(led_green, led_red)` state tuple based on battery threshold rules.

    - 100%  -> green ON, red OFF
    - < 20% -> red ON, green OFF
    - 20..99.99% -> both OFF
    """
    if battery_pct >= 100.0:
        return True, False
    if battery_pct < 20.0:
        return False, True
    return False, False


@dataclass(frozen=True)
class SensorReading:
    voltage_v: float
    current_a: float
    power_w: float
    battery_pct: float
    remaining_wh: float
    led_green: bool
    led_red: bool
    source: str
    mock_mode: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "voltage_v": round(self.voltage_v, 3),
            "current_a": round(self.current_a, 4),
            "power_w": round(self.power_w, 3),
            "battery_pct": round(self.battery_pct, 2),
            "remaining_wh": round(self.remaining_wh, 2),
            "led_green": self.led_green,
            "led_red": self.led_red,
            "source": self.source,
            "mock_mode": self.mock_mode,
        }


class SolarHardwareManager:
    """Unified interface for reading INA219, updating LCD I2C, and driving LEDs."""

    def __init__(self, config: Settings = settings) -> None:
        self._config = config
        self._mock_mode = config.mock_hardware
        self._initialized = False
        self._ina219 = None
        self._lcd = None
        self._gpio = None
        self._last_lcd_lines: tuple[str, str] = ("", "")
        self._last_led_state: tuple[bool, bool] = (False, False)
        self._tick = 0

    @property
    def mock_mode(self) -> bool:
        return self._mock_mode

    def _init_hardware(self) -> None:
        if self._initialized:
            return
        self._initialized = True

        if self._mock_mode:
            logger.info("SolarHardwareManager berjalan dalam MOCK_HARDWARE mode.")
            return

        # INA219 over I2C (Adafruit CircuitPython)
        try:
            import board
            import busio
            from adafruit_ina219 import INA219

            i2c_bus = busio.I2C(board.SCL, board.SDA)
            self._ina219 = INA219(i2c_bus, addr=self._config.ina219_i2c_address)
            logger.info(
                "INA219 terhubung di alamat I2C 0x%02X",
                self._config.ina219_i2c_address,
            )
        except Exception as exc:
            logger.warning("INA219 gagal diinisialisasi (%s); beralih ke mock mode.", exc)
            self._mock_mode = True
            return

        # LCD I2C 16x2 (RPLCD PCF8574)
        try:
            from RPLCD.i2c import CharLCD

            self._lcd = CharLCD(
                i2c_expander="PCF8574",
                address=self._config.lcd_i2c_address,
                port=self._config.lcd_i2c_bus,
                cols=self._config.lcd_cols,
                rows=self._config.lcd_rows,
                charmap="A00",
                auto_linebreaks=True,
            )
            self._lcd.clear()
            logger.info(
                "LCD I2C %dx%d terhubung di bus %d alamat 0x%02X",
                self._config.lcd_cols,
                self._config.lcd_rows,
                self._config.lcd_i2c_bus,
                self._config.lcd_i2c_address,
            )
        except Exception as exc:
            logger.warning("LCD I2C tidak tersedia (%s); output LCD dilewati.", exc)
            self._lcd = None

        # LED indicators via RPi.GPIO (BCM)
        try:
            import RPi.GPIO as GPIO

            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            GPIO.setup(self._config.led_green_pin, GPIO.OUT, initial=GPIO.LOW)
            GPIO.setup(self._config.led_red_pin, GPIO.OUT, initial=GPIO.LOW)
            self._gpio = GPIO
            logger.info(
                "GPIO LED aktif (hijau=BCM%d, merah=BCM%d)",
                self._config.led_green_pin,
                self._config.led_red_pin,
            )
        except Exception as exc:
            logger.warning("GPIO LED tidak tersedia (%s); kontrol LED disimulasikan.", exc)
            self._gpio = None

    def _read_mock_values(self) -> tuple[float, float, float]:
        """Generate smooth, realistic solar charging waveforms for testing."""
        self._tick += 1
        phase = (time.time() / 18.0) + (self._tick * 0.15)
        span = self._config.battery_full_voltage - self._config.battery_empty_voltage
        # Oscillate between ~12% and 100% so both LED thresholds can be tested.
        normalized = 0.56 + 0.44 * math.sin(phase)
        voltage_v = self._config.battery_empty_voltage + (max(0.05, min(1.0, normalized)) * span)
        current_a = max(0.08, 1.45 + 1.10 * math.cos(phase * 0.9))
        power_w = voltage_v * current_a
        return voltage_v, current_a, power_w

    def read_ina219(self) -> SensorReading:
        """Read voltage, current, and power from INA219 (or simulator in mock mode)."""
        self._init_hardware()

        if self._mock_mode or self._ina219 is None:
            voltage_v, current_a, power_w = self._read_mock_values()
            source = "mock"
        else:
            bus_voltage = float(self._ina219.bus_voltage)
            shunt_voltage_v = float(self._ina219.shunt_voltage) / 1000.0
            voltage_v = max(0.0, bus_voltage + shunt_voltage_v)
            current_a = max(0.0, float(self._ina219.current) / 1000.0)
            power_w = max(0.0, float(self._ina219.power) / 1000.0)
            if power_w == 0.0 and voltage_v > 0 and current_a > 0:
                power_w = voltage_v * current_a
            source = "ina219"

        battery_pct = calculate_battery_pct(
            voltage_v,
            empty_voltage=self._config.battery_empty_voltage,
            full_voltage=self._config.battery_full_voltage,
        )
        remaining_wh = calculate_remaining_wh(
            battery_pct,
            capacity_wh=self._config.battery_capacity_wh,
        )
        led_green, led_red = compute_led_states(battery_pct)

        reading = SensorReading(
            voltage_v=round(voltage_v, 3),
            current_a=round(current_a, 4),
            power_w=round(power_w, 3),
            battery_pct=battery_pct,
            remaining_wh=remaining_wh,
            led_green=led_green,
            led_red=led_red,
            source=source,
            mock_mode=self._mock_mode,
        )
        self.apply_indicators(battery_pct=reading.battery_pct, power_w=reading.power_w)
        return reading

    def apply_indicators(self, *, battery_pct: float, power_w: float) -> tuple[bool, bool]:
        """Update LED pins and LCD I2C text for the given battery percentage and power."""
        led_green, led_red = compute_led_states(battery_pct)
        self._last_led_state = (led_green, led_red)

        line1 = f"Bat: {battery_pct:5.1f}%"[: self._config.lcd_cols].ljust(self._config.lcd_cols)
        line2 = f"In : {power_w:5.2f} W"[: self._config.lcd_cols].ljust(self._config.lcd_cols)
        self._last_lcd_lines = (line1, line2)

        if self._mock_mode:
            logger.debug(
                "[MOCK] LCD='%s | %s' LED(G=%s, R=%s)",
                line1.strip(),
                line2.strip(),
                led_green,
                led_red,
            )
            return led_green, led_red

        if self._gpio is not None:
            self._gpio.output(
                self._config.led_green_pin,
                self._gpio.HIGH if led_green else self._gpio.LOW,
            )
            self._gpio.output(
                self._config.led_red_pin,
                self._gpio.HIGH if led_red else self._gpio.LOW,
            )

        if self._lcd is not None:
            try:
                self._lcd.cursor_pos = (0, 0)
                self._lcd.write_string(line1)
                self._lcd.cursor_pos = (1, 0)
                self._lcd.write_string(line2)
            except Exception as exc:
                logger.warning("Gagal menulis ke LCD I2C: %s", exc)

        return led_green, led_red

    def get_status(self) -> dict[str, object]:
        """Return current hardware mode and last displayed indicator state."""
        return {
            "mock_mode": self._mock_mode,
            "led_green": self._last_led_state[0],
            "led_red": self._last_led_state[1],
            "lcd_lines": list(self._last_lcd_lines),
        }

    def cleanup(self) -> None:
        """Release GPIO and LCD resources cleanly on shutdown."""
        if self._lcd is not None:
            try:
                self._lcd.clear()
                self._lcd.close(clear=True)
            except Exception:
                pass
        if self._gpio is not None:
            try:
                self._gpio.output(self._config.led_green_pin, self._gpio.LOW)
                self._gpio.output(self._config.led_red_pin, self._gpio.LOW)
                self._gpio.cleanup()
            except Exception:
                pass


hardware = SolarHardwareManager()
