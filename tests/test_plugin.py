#! /usr/bin/env python
# -*- coding: utf-8 -*-
# Filename:    test_plugin.py
# Description: Unit tests for the Ecowitt plugin — pure conversion/math helpers,
#              battery decoding, LDS water-level maths and config-coercion guards.
#              Runs with no Indigo runtime (indigo is stubbed before import).
# Author:      CliveS & Claude Fable 5
# Date:        18-07-2026
# Version:     1.0
#
# Run:  python3 -m pytest test_plugin.py -q   (Indigo's Python 3.13)

import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "Ecowitt.indigoPlugin", "Contents", "Server Plugin")))
import sys
import types
from unittest.mock import MagicMock

import pytest

# --------------------------------------------------------------------------
# Stub the indigo runtime so plugin.py imports standalone.
# --------------------------------------------------------------------------
_ind = types.ModuleType("indigo")


class _PluginBase:
    def __init__(self, *args, **kwargs):
        import logging
        self.logger = logging.getLogger("ecowitt-test")
        self.logger.addHandler(logging.NullHandler())
        self.pluginPrefs = {}

    def sleep(self, _seconds):
        pass

    class StopThread(Exception):
        pass


_ind.PluginBase = _PluginBase
_ind.Dict = dict
_ind.List = list
_ind.devices = MagicMock()
_ind.devices.folders = []
_ind.variables = MagicMock()
_ind.server = MagicMock()
_ind.kStateImageSel = MagicMock()
sys.modules["indigo"] = _ind

import plugin  # noqa: E402


# ==========================================================================
# UNIT CONVERSIONS  (all return strings)
# ==========================================================================
class TestConvertTemperature:
    def test_freezing(self):
        assert plugin.convert_temperature(32, "C") == "0.0"

    def test_boiling(self):
        assert plugin.convert_temperature(212, "C") == "100.0"

    def test_room(self):
        assert plugin.convert_temperature(68, "C") == "20.0"

    def test_fahrenheit_passthrough(self):
        assert plugin.convert_temperature(50, "F") == "50.0"

    def test_bad_input_returns_zero(self):
        assert plugin.convert_temperature("abc", "C") == "0.0"


class TestConvertWindSpeed:
    def test_kmh(self):
        assert plugin.convert_wind_speed(10, "kmh") == "16.1"

    def test_ms(self):
        assert plugin.convert_wind_speed(10, "ms") == "4.5"

    def test_kts(self):
        assert plugin.convert_wind_speed(10, "kts") == "8.7"

    def test_mph_passthrough(self):
        assert plugin.convert_wind_speed(10, "mph") == "10.0"

    def test_bad_input_returns_zero(self):
        assert plugin.convert_wind_speed("gusty", "kmh") == "0.0"


class TestConvertPressure:
    def test_hpa(self):
        assert plugin.convert_pressure(29.92, "hPa") == "1013.2"

    def test_mmhg(self):
        assert plugin.convert_pressure(30, "mmHg") == "762.0"

    def test_inhg_passthrough(self):
        assert plugin.convert_pressure(29.92, "inHg") == "29.9"

    def test_bad_input_returns_zero(self):
        assert plugin.convert_pressure("", "hPa") == "0.0"


class TestConvertRain:
    def test_mm(self):
        assert plugin.convert_rain(1, "mm") == "25.4"

    def test_inches_passthrough(self):
        assert plugin.convert_rain(1, "in") == "1.0"

    def test_bad_input_returns_zero(self):
        assert plugin.convert_rain(None, "mm") == "0.0"

    @pytest.mark.parametrize("sent, places, shown", [
        ("0.012", 1, "0.012"),
        ("0.304", 0, "0.304"),
        ("0.035", 2, "0.035"),
        ("0.0004", 4, "0.0004"),
    ])
    def test_rain_in_inches_keeps_at_least_three_decimals(self, sent, places, shown):
        # A tenth of an inch is 2.54 mm, so light rain read as none.
        assert plugin.convert_rain(sent, "in", places) == shown

    def test_rain_in_mm_keeps_the_chosen_decimals(self):
        assert plugin.convert_rain("0.012", "mm", 1) == "0.3"
        assert plugin.convert_rain("0.012", "mm", 2) == "0.3"
        assert plugin.convert_rain("0.304", "mm", 0) == "8.0"


class TestConvertDistance:
    def test_miles(self):
        assert plugin.convert_distance(10, "mi") == "6.2"

    def test_km_passthrough(self):
        assert plugin.convert_distance(10, "km") == "10.0"

    def test_bad_input_returns_zero(self):
        assert plugin.convert_distance("x", "mi") == "0.0"


# ==========================================================================
# HEAT INDEX  (NWS Rothfusz — returns float degF, or None on bad input)
# ==========================================================================
class TestHeatIndex:
    def test_published_nws_value(self):
        # NWS reference: 90 degF / 70% RH ~ 105.9 degF
        assert abs(plugin.calculate_heat_index(90, 70) - 105.9) < 0.5

    def test_low_humidity_branch(self):
        # rh < 13 and hot triggers the low-humidity correction; must stay sane
        hi = plugin.calculate_heat_index(100, 10)
        assert 90.0 < hi < 120.0

    def test_high_humidity_branch(self):
        # rh > 85 and 80-87 degF triggers the high-humidity correction
        hi = plugin.calculate_heat_index(85, 90)
        assert hi > 85.0

    def test_bad_input_returns_none(self):
        assert plugin.calculate_heat_index("x", 50) is None


# ==========================================================================
# WIND CHILL  (defined only above 3 mph)
# ==========================================================================
class TestWindChill:
    def test_calm_returns_air_temp(self):
        assert plugin.calculate_wind_chill(30, 2) == 30

    def test_windy_below_air_temp(self):
        wc = plugin.calculate_wind_chill(30, 20)
        assert wc < 30

    def test_bad_input_returns_none(self):
        assert plugin.calculate_wind_chill(30, "breezy") is None


# ==========================================================================
# BATTERY DECODING  (three encodings, chosen by field name)
# ==========================================================================
class TestBatteryToPercent:
    def test_level_dead_is_zero_not_full(self):
        # THE headline bug: a 0-5 level sensor at raw 0 is DEAD, not "OK".
        assert plugin.battery_to_percent(0, "pm25batt1") == 0
        assert plugin.battery_to_percent(0, "leakbatt1") == 0
        assert plugin.battery_to_percent(0, "wh57batt") == 0

    def test_level_full(self):
        assert plugin.battery_to_percent(5, "pm25batt1") == 100

    def test_level_midpoints(self):
        assert plugin.battery_to_percent(1, "wh57batt") == 20
        assert plugin.battery_to_percent(3, "leakbatt1") == 60

    def test_binary_ok_is_full(self):
        assert plugin.battery_to_percent(0, "wh65batt") == 100

    def test_binary_low_is_zero(self):
        assert plugin.battery_to_percent(1, "wh65batt") == 0

    def test_single_cell_voltage_ramp(self):
        assert plugin.battery_to_percent(1.2, "soilbatt1") == 0
        assert plugin.battery_to_percent(1.4, "soilbatt1") == 50
        assert plugin.battery_to_percent(1.6, "soilbatt1") == 100

    def test_single_cell_voltage_clamps(self):
        assert plugin.battery_to_percent(2.0, "soilbatt1") == 100
        assert plugin.battery_to_percent(1.1, "soilbatt1") == 0

    def test_high_voltage_array_sensor(self):
        assert plugin.battery_to_percent(2.3, "ws90batt") == 0
        assert plugin.battery_to_percent(2.8, "ws90batt") == 50
        assert plugin.battery_to_percent(3.3, "ws90batt") == 100

    def test_no_field_name_legacy_guess(self):
        # Backward-compatible: no name -> binary/single-cell-voltage guess.
        assert plugin.battery_to_percent(0) == 100
        assert plugin.battery_to_percent(1.4) == 50

    def test_bad_input_returns_zero(self):
        assert plugin.battery_to_percent("x", "pm25batt1") == 0
        assert plugin.battery_to_percent(None, "soilbatt1") == 0


# ==========================================================================
# LDS WATER-LEVEL MATHS
# ==========================================================================
class TestLdsPercent:
    def test_partial_fill(self):
        assert plugin.lds_percent(200, 1000) == 80.0

    def test_empty_when_distance_exceeds_tank(self):
        assert plugin.lds_percent(1200, 1000) == 0.0

    def test_full_when_distance_zero(self):
        assert plugin.lds_percent(0, 1000) == 100.0

    def test_zero_tank_height_no_div_by_zero(self):
        assert plugin.lds_percent(500, 0) == 0.0

    def test_bad_input_returns_zero(self):
        assert plugin.lds_percent("x", 1000) == 0.0


# ==========================================================================
# CONFIG-COERCION GUARDS  (blank/garbage textfield must not crash __init__)
# ==========================================================================
def _make_plugin(prefs):
    p = plugin.Plugin.__new__(plugin.Plugin)
    p.__init__("com.clives.indigoplugin.ecowitt", "Ecowitt", "2.3.0", prefs)
    return p


class TestConfigCoercionGuards:
    @pytest.mark.parametrize("bad", ["", "abc", None])
    def test_blank_or_garbage_does_not_crash(self, bad):
        prefs = {
            "httpPort": bad,
            "dataStaleTimeout": bad,
            "batteryLowThreshold": bad,
            "updateInterval": bad,
            "ldsTankHeight": bad,
        }
        p = _make_plugin(prefs)  # must not raise
        assert p.http_port == plugin.HTTP_PORT
        assert p.stale_timeout == 300
        assert p.battery_threshold == 20
        assert p.update_interval == 30
        assert p.lds_tank_height == 1000

    def test_valid_values_are_honoured(self):
        prefs = {
            "httpPort": "9000",
            "dataStaleTimeout": "120",
            "batteryLowThreshold": "15",
            "updateInterval": "60",
            "ldsTankHeight": "1500",
        }
        p = _make_plugin(prefs)
        assert p.http_port == 9000
        assert p.stale_timeout == 120
        assert p.battery_threshold == 15
        assert p.update_interval == 60
        assert p.lds_tank_height == 1500


# ==========================================================================
# FEELS-LIKE BAND SWITCHING  (>=80 heat index, <=50 wind chill, else air temp)
# ==========================================================================
class TestFeelsLike:
    def test_hot_uses_heat_index(self):
        # 85 degF -> heat index path; with humidity it reads above the air temp
        assert plugin.calculate_feels_like(85, 70, 5) > 85.0

    def test_cold_uses_wind_chill(self):
        # 40 degF + wind -> wind chill path, below the air temp
        assert plugin.calculate_feels_like(40, 50, 20) < 40.0

    def test_comfortable_band_returns_air_temp(self):
        assert plugin.calculate_feels_like(65, 50, 5) == 65

    def test_bad_input_returns_none(self):
        assert plugin.calculate_feels_like("x", 50, 5) is None


# ==========================================================================
# VPD  (Magnus/Tetens, 2dp string, clamped >= 0)
# ==========================================================================
class TestVpd:
    def test_saturated_air_is_zero(self):
        assert plugin.calculate_vpd(20, 100) == "0.0"

    def test_half_humidity(self):
        assert abs(float(plugin.calculate_vpd(20, 50)) - 1.17) < 0.05

    def test_bad_input_returns_zero(self):
        assert plugin.calculate_vpd("x", 50) == "0.0"


# ==========================================================================
# WIND CARDINAL  (16-point compass boundaries)
# ==========================================================================
class TestWindCardinal:
    def test_cardinals(self):
        assert plugin.get_wind_cardinal(0) == "N"
        assert plugin.get_wind_cardinal(90) == "E"
        assert plugin.get_wind_cardinal(180) == "S"
        assert plugin.get_wind_cardinal(270) == "W"

    def test_wraps_at_360(self):
        assert plugin.get_wind_cardinal(360) == "N"

    def test_intercardinal(self):
        assert plugin.get_wind_cardinal(45) == "NE"

    def test_bad_input(self):
        assert plugin.get_wind_cardinal("x") == "N/A"


# ==========================================================================
# UNIT SUFFIX + ROUND VALUE
# ==========================================================================
class TestUnitSuffixAndRound:
    def test_known_suffixes(self):
        assert plugin.get_unit_suffix("temperature", "C") == "degC"
        assert plugin.get_unit_suffix("wind", "kmh") == "km/h"

    def test_unknown_falls_back_to_target(self):
        assert plugin.get_unit_suffix("temperature", "K") == "K"

    def test_round_value(self):
        assert plugin.round_value(1.2345, 2) == "1.23"
        assert plugin.round_value(20, 1) == "20.0"

    def test_round_value_bad_input(self):
        assert plugin.round_value("abc") == "abc"


# ==========================================================================
# POST-BODY PARSING  (URL-encoding, unquote, malformed pairs)
# ==========================================================================
class TestParsePostData:
    def _plugin(self):
        p = plugin.Plugin.__new__(plugin.Plugin)
        p.__init__("com.clives.indigoplugin.ecowitt", "Ecowitt", "2.4.0", {})
        return p

    def test_basic_pairs(self):
        p = self._plugin()
        out = p.parse_post_data("tempf=68.0&humidity=55&PASSKEY=ABC")
        assert out == {"tempf": "68.0", "humidity": "55", "PASSKEY": "ABC"}

    def test_url_decoding(self):
        p = self._plugin()
        out = p.parse_post_data("model=WS%20View&stationtype=EasyWeather")
        assert out["model"] == "WS View"

    def test_malformed_pairs_skipped(self):
        p = self._plugin()
        out = p.parse_post_data("a=1&garbage&b=2")
        assert out == {"a": "1", "b": "2"}


# ==========================================================================
# BATTERY-ALERT LATCH  (re-arms on recovery)
# ==========================================================================
class TestBatteryAlertLatch:
    class _Dev:
        def __init__(self, dev_id, name):
            self.id = dev_id
            self.name = name

    def _plugin(self):
        p = plugin.Plugin.__new__(plugin.Plugin)
        p.__init__("com.clives.indigoplugin.ecowitt", "Ecowitt", "2.4.0", {})
        p.pushover_enabled = True
        p.battery_alerted = {}
        p._sends = 0

        def _fake_send(title, message):
            p._sends += 1
            return True

        p.send_pushover_alert = _fake_send
        return p

    def test_recovery_rearms_latch(self):
        p = self._plugin()
        dev = self._Dev(101, "Leak Sensor 1")

        # First low -> one alert, latched.
        p.check_battery_alert(dev, "leak sensor 1", True)
        assert p._sends == 1
        # Still low -> suppressed (one-shot).
        p.check_battery_alert(dev, "leak sensor 1", True)
        assert p._sends == 1
        # Battery recovers -> latch clears.
        p.check_battery_alert(dev, "leak sensor 1", False)
        assert 101 not in p.battery_alerted
        # New low episode -> alerts again (previously silently missed).
        p.check_battery_alert(dev, "leak sensor 1", True)
        assert p._sends == 2


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
