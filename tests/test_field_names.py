#! /usr/bin/env python3
# -*- coding: utf-8 -*-
# Filename:    test_field_names.py
# Description: The upload field names gateways really send (2.7.1). Before
#              2.7.1 the plugin read PM2.5, leak, WH52, LDS, WH46 CO2 and the
#              WS90/WS85 battery under names no gateway is known to send, so
#              those devices never appeared or missed readings. These tests feed
#              the updaters uploads in the names gateways use today, and the
#              names the plugin read before, and check both give the same result.
# Author:      CliveS & Claude Opus 5.5
# Date:        07-12-2026
# Version:     1.0
#
# Runs with no Indigo and no hardware.
#
#   python3 -m pytest tests/ -q
#
# WHERE THE FIXTURES COME FROM (read 07-12-2026). Only the fields under test are
# copied; the values are the ones in each source.
#   * GW2000A_1, GW2000A_2, HP2550_PRO: captured uploads in bachya/ecowitt2mqtt
#     (MIT licence, Copyright (c) 2019 Aaron Bach), files
#     tests/fixtures/payload_gw2000a_1.json (stationtype GW2000A_V2.1.4),
#     payload_gw2000a_2.json (GW2000A_V2.1.4) and payload_pthp2550pro.json
#     (EasyWeatherV1.5.9, model PT-HP2550_Pro_V1.6.7).
#   * WH52_GW2000B: channel-1 values from a real GW2000B_V1.6.0 posted by
#     kernelcraft on home-assistant-libs/aioecowitt pull request 337.
#   * LDS01: values from the aioecowitt log lines in home-assistant/core issue
#     137212 ("Unhandled sensor type thi_ch1 value 2425" and so on): air_ch1
#     1092, depth_ch1 1326, thi_ch1 2425, ldsbatt1 3.18. (A comment block
#     further down that issue shows a later upload with depth 1340 and air 1078;
#     the log lines are used here.)
#   * GW2000A_2 also carries the capture's ws90cap_volt 5.2 and ws90_ver 115,
#     which name the WS90 as the array the wind readings come from.
#   * The 'legacy' fixtures use the names this plugin read from 2.0.0 to 2.7.0.
#     No source shows a gateway sending them; they are kept so that a gateway
#     which does is not broken by 2.7.1.
# None of these sensors is fitted at the house this plugin was written for, so
# every family here is built from these documents, not yet proven on hardware.

import logging
import os
import sys
import types
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime

BUNDLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "Ecowitt.indigoPlugin", "Contents", "Server Plugin")
PLUGIN = os.path.join(BUNDLE, "plugin.py")
DEVICES_XML = os.path.join(BUNDLE, "Devices.xml")

LOGGED = []


class FakeDev:
    def __init__(self, did, name, device_type, address="", enabled=True):
        self.id = did
        self.name = name
        self.deviceTypeId = device_type
        self.address = address
        self.enabled = enabled
        self.pluginProps = {}
        self.states = {}

    def updateStatesOnServer(self, states):
        for s in states:
            self.states[s["key"]] = s["value"]

    def updateStateOnServer(self, key, value):
        self.states[key] = value

    def replacePluginPropsOnServer(self, props):
        self.pluginProps = dict(props)


class FakeDevices(dict):
    def iter(self, filt):
        if filt == "self":
            return list(self.values())
        want = filt.split(".", 1)[1]
        return [d for d in self.values() if d.deviceTypeId == want]


def load_plugin_module():
    src = open(PLUGIN, encoding="utf-8").read()
    devices = FakeDevices()
    created = []

    def _create(protocol=None, address="", name="", description="",
                pluginId="", deviceTypeId="", folder=None):
        d = FakeDev(9000 + len(created), name, deviceTypeId, address)
        devices[d.id] = d
        created.append(d)
        return d

    def _log(message, level=logging.INFO, **_kw):
        LOGGED.append((level, message))

    stub = types.SimpleNamespace(
        PluginBase=object, Dict=dict, List=list,
        devices=devices, variables={},
        kProtocol=types.SimpleNamespace(Plugin="plugin"),
        device=types.SimpleNamespace(create=_create),
        server=types.SimpleNamespace(log=_log, getInstallFolderPath=lambda: "/nowhere"),
    )
    stub.created = created
    sys.modules["indigo"] = stub
    mod = types.ModuleType("ecowitt_plugin_field_names")
    mod.__dict__["indigo"] = stub
    exec(compile(src, PLUGIN, "exec"), mod.__dict__)
    return mod, stub


MOD, STUB = load_plugin_module()


def fresh_plugin():
    STUB.devices.clear()
    del STUB.created[:]
    del LOGGED[:]
    p = MOD.Plugin.__new__(MOD.Plugin)
    p.device_list = {}
    p.last_update_time = {}
    p.stale_warned = {}
    p.battery_alerted = {}
    p.last_data = {}
    p.leak_value_warned = {}
    p.auto_create = True
    p.device_prefix = "Ecowitt"
    p.include_station_id = False
    p.device_folder = 0
    p.pluginId = "com.clives.indigoplugin.ecowitt"
    p.debug = False
    p.log_device_updates = False
    p.temperature_unit = "C"
    p.wind_speed_unit = "kmh"
    p.rain_unit = "mm"
    p.decimal_places = 1
    p.battery_threshold = 20
    p.pushover_enabled = False
    p.stale_timeout = 300
    p.started_at = datetime.now()
    p.lds_enabled = True
    p.lds_tank_height = 1000
    return p


def declared_states(device_type):
    root = ET.parse(DEVICES_XML).getroot()
    for dev in root.iter("Device"):
        if dev.get("id") == device_type:
            return {s.get("id") for s in dev.iter("State")}
    raise AssertionError(f"{device_type} not in Devices.xml")


def created_of(device_type):
    return [d for d in STUB.created if d.deviceTypeId == device_type]


def by_address(device_type):
    return {d.address: d for d in created_of(device_type)}


# --- fixtures (sources in the file header) -----------------------------------
GW2000A_1 = {   # ecowitt2mqtt payload_gw2000a_1.json
    "stationtype": "GW2000A_V2.1.4", "model": "GW2000A",
    "leak_ch1": "0", "leakbatt1": "5", "leak_ch2": 1, "leakbatt2": "5",
    "leak_ch3": "0", "leakbatt3": "5", "leak_ch4": "0", "leakbatt4": "5",
    "wh90batt": "3.16", "ws90cap_volt": "0.6",
}
GW2000A_2 = {   # ecowitt2mqtt payload_gw2000a_2.json
    "stationtype": "GW2000A_V2.1.4", "model": "GW2000A",
    "pm25_ch1": "21.0", "pm25_avg_24h_ch1": "16.3", "pm25batt1": "3",
    "tf_co2": "62.2", "humi_co2": "61", "pm25_co2": "4.9", "pm25_24h_co2": "7.5",
    "pm10_co2": "6.1", "pm10_24h_co2": "7.8", "co2": "455", "co2_24h": "473",
    "co2_batt": "6", "wh80batt": "3.28", "wh90batt": "3.22",
    "ws90cap_volt": "5.2", "ws90_ver": "115",
}
HP2550_PRO = {  # ecowitt2mqtt payload_pthp2550pro.json
    "stationtype": "EasyWeatherV1.5.9", "model": "PT-HP2550_Pro_V1.6.7",
    "pm25_ch1": "7.0", "pm25_avg_24h_ch1": "14.3", "pm25batt1": "5",
}
WH52_GW2000B = {  # aioecowitt PR 337, a real GW2000B_V1.6.0
    "soil_ec_hum1": "56", "soil_ec_temp1": "82.76", "soil_ec1": "480",
    "soil_ec_ad1": "565", "soil_ec_hum_ad1": "1073", "soil_ec_batt1": "1.54",
}
LDS01 = {  # home-assistant/core issue 137212
    "air_ch1": "1092", "depth_ch1": "1326", "thi_ch1": "2425", "ldsbatt1": "3.18",
}


class TestPM25(unittest.TestCase):
    def test_current_names_make_the_device(self):
        p = fresh_plugin()
        p.update_pm25_devices(GW2000A_2)
        dev = by_address("ecowittPM25")["pm25_1"]
        self.assertEqual(dev.states["pm25"], "21.0")
        self.assertEqual(dev.states["pm25_24h"], "16.3")
        self.assertEqual(dev.states["battery"], 60)

    def test_display_console_upload(self):
        p = fresh_plugin()
        p.update_pm25_devices(HP2550_PRO)
        dev = by_address("ecowittPM25")["pm25_1"]
        self.assertEqual(dev.states["pm25"], "7.0")
        self.assertEqual(dev.states["pm25_24h"], "14.3")
        self.assertEqual(dev.states["battery"], 100)

    def test_legacy_names_still_work(self):
        p = fresh_plugin()
        p.update_pm25_devices({"pm25_2": "12.0", "pm25_24h_2": "9.5", "pm25batt2": "4"})
        dev = by_address("ecowittPM25")["pm25_2"]
        self.assertEqual(dev.states["pm25"], "12.0")
        self.assertEqual(dev.states["pm25_24h"], "9.5")
        self.assertEqual(dev.states["battery"], 80)

    def test_all_four_channels(self):
        p = fresh_plugin()
        data = {f"pm25_ch{n}": str(n) for n in range(1, 5)}
        p.update_pm25_devices(data)
        self.assertEqual(set(by_address("ecowittPM25")), {"pm25_1", "pm25_2", "pm25_3", "pm25_4"})

    def test_states_are_declared(self):
        p = fresh_plugin()
        p.update_pm25_devices(GW2000A_2)
        for dev in created_of("ecowittPM25"):
            self.assertEqual(set(dev.states) - declared_states("ecowittPM25"), set())


class TestWH45(unittest.TestCase):
    def test_average_and_battery(self):
        p = fresh_plugin()
        p.update_pm25_devices(GW2000A_2)
        dev = by_address("ecowittPM25")["wh45"]
        self.assertEqual(dev.states["co2"], "455")
        self.assertEqual(dev.states["pm25"], "4.9")
        self.assertEqual(dev.states["pm25_24h"], "7.5")
        # co2_batt 6 means mains powered; it reads as full, not low
        self.assertEqual(dev.states["battery"], 100)
        self.assertIs(dev.states["batteryLow"], False)

    def test_low_battery_is_flagged(self):
        p = fresh_plugin()
        p.update_pm25_devices({"co2": "500", "co2_batt": "1"})
        dev = by_address("ecowittPM25")["wh45"]
        self.assertEqual(dev.states["battery"], 20)
        self.assertIs(dev.states["batteryLow"], True)


class TestLeak(unittest.TestCase):
    def test_current_names_make_four_devices(self):
        p = fresh_plugin()
        p.update_leak_devices(GW2000A_1)
        devs = by_address("ecowittLeak")
        self.assertEqual(set(devs), {"leak_1", "leak_2", "leak_3", "leak_4"})
        self.assertEqual(devs["leak_1"].states["leakStatus"], "No Leak")
        self.assertIs(devs["leak_1"].states["leakDetected"], False)
        # leak_ch2 arrives as the integer 1 in this capture
        self.assertEqual(devs["leak_2"].states["leakStatus"], "Leak Detected")
        self.assertIs(devs["leak_2"].states["leakDetected"], True)
        self.assertEqual(devs["leak_1"].states["battery"], 100)

    def test_legacy_names_still_work(self):
        p = fresh_plugin()
        p.update_leak_devices({"leak3": "1", "leakbatt3": "2"})
        dev = by_address("ecowittLeak")["leak_3"]
        self.assertIs(dev.states["leakDetected"], True)
        self.assertEqual(dev.states["battery"], 40)

    def test_states_are_declared(self):
        p = fresh_plugin()
        p.update_leak_devices(GW2000A_1)
        for dev in created_of("ecowittLeak"):
            self.assertEqual(set(dev.states) - declared_states("ecowittLeak"), set())


class TestChannelField(unittest.TestCase):
    def test_empty_value_falls_through_to_the_next_name(self):
        self.assertEqual(MOD.channel_field({"pm25_ch1": "", "pm25_1": "5"}, MOD.PM25_FIELDS, 1),
                         ("pm25_1", "5"))

    def test_none_falls_through_to_the_next_name(self):
        self.assertEqual(MOD.channel_field({"leak_ch2": None, "leak2": "1"}, MOD.LEAK_FIELDS, 2),
                         ("leak2", "1"))

    def test_nothing_usable(self):
        self.assertEqual(MOD.channel_field({"pm25_ch1": ""}, MOD.PM25_FIELDS, 1), (None, None))

    def test_zero_is_a_value(self):
        self.assertEqual(MOD.channel_field({"leak_ch1": 0}, MOD.LEAK_FIELDS, 1), ("leak_ch1", 0))

    def test_empty_pm25_does_not_hide_the_old_name(self):
        p = fresh_plugin()
        p.update_pm25_devices({"pm25_ch1": "", "pm25_1": "5"})
        self.assertEqual(by_address("ecowittPM25")["pm25_1"].states["pm25"], "5")


class TestLeakValue(unittest.TestCase):
    def test_spaces_round_the_value_are_ignored(self):
        p = fresh_plugin()
        p.update_leak_devices({"leak_ch1": " 1 ", "leak_ch2": "0 "})
        devs = by_address("ecowittLeak")
        self.assertIs(devs["leak_1"].states["leakDetected"], True)
        self.assertEqual(devs["leak_1"].states["leakStatus"], "Leak Detected")
        self.assertIs(devs["leak_2"].states["leakDetected"], False)
        self.assertEqual(devs["leak_2"].states["leakStatus"], "No Leak")

    def test_empty_current_name_falls_back_to_the_old_one(self):
        p = fresh_plugin()
        p.update_leak_devices({"leak_ch1": "", "leak1": "1"})
        self.assertIs(by_address("ecowittLeak")["leak_1"].states["leakDetected"], True)


class TestWH52(unittest.TestCase):
    def test_current_names(self):
        p = fresh_plugin()
        p.update_soil_devices(WH52_GW2000B)
        p.update_wh52_devices(WH52_GW2000B)
        self.assertEqual(created_of("ecowittSoil"), [])
        dev = by_address("ecowittWH52")["wh52_1"]
        self.assertEqual(dev.states["ec"], "480")
        self.assertEqual(dev.states["moisture"], "56")
        self.assertEqual(dev.states["temperature"], "28.2")
        self.assertEqual(dev.states["battery"], 85)

    def test_wh51_on_the_same_channel_keeps_its_own_device_and_reading(self):
        data = dict(WH52_GW2000B, soilmoisture1="30", soilbatt1="1.6")
        p = fresh_plugin()
        p.update_soil_devices(data)
        p.update_wh52_devices(data)
        soil = by_address("ecowittSoil")["soil_1"]
        wh52 = by_address("ecowittWH52")["wh52_1"]
        self.assertEqual(soil.states["moisture"], "30")
        self.assertEqual(wh52.states["moisture"], "56")
        self.assertEqual(wh52.states["battery"], 85)

    def test_legacy_names_still_work(self):
        data = {"soilmoisture4": "41", "soilec4": "312", "soiltemp4f": "59.0",
                "soilbatt4": "1.5"}
        p = fresh_plugin()
        p.update_soil_devices(data)
        p.update_wh52_devices(data)
        self.assertEqual(created_of("ecowittSoil"), [])
        dev = by_address("ecowittWH52")["wh52_4"]
        self.assertEqual(dev.states["ec"], "312")
        self.assertEqual(dev.states["moisture"], "41")
        self.assertEqual(dev.states["temperature"], "15.0")
        self.assertEqual(dev.states["battery"], 75)

    def test_states_are_declared(self):
        p = fresh_plugin()
        p.update_wh52_devices(WH52_GW2000B)
        dev = created_of("ecowittWH52")[0]
        self.assertEqual(set(dev.states) - declared_states("ecowittWH52"), set())


class TestLdsReading(unittest.TestCase):
    def test_gateway_figures_win_when_total_height_is_set(self):
        dist, water, pct, tank = MOD.lds_reading("1092", "1326", "2425", 1000)
        self.assertEqual((dist, water, tank), (1092.0, 1326.0, 2425.0))
        self.assertAlmostEqual(pct, 54.68, places=2)

    def test_total_height_without_depth_uses_air(self):
        dist, water, pct, tank = MOD.lds_reading("425", None, "2425", 1000)
        self.assertEqual((dist, water, tank), (425.0, 2000.0, 2425.0))

    def test_air_mode_falls_back_to_the_setting(self):
        # Total Height 0 means "not set" (LDS01 manual 5.1.1)
        self.assertEqual(MOD.lds_reading("200", "0", "0", 1000), (200.0, 800.0, 80.0, 1000.0))

    def test_nothing_usable(self):
        self.assertIsNone(MOD.lds_reading(None, None, None, 1000))
        self.assertIsNone(MOD.lds_reading("x", None, None, 1000))


class TestLDS(unittest.TestCase):
    def test_current_names_fill_the_original_device(self):
        p = fresh_plugin()
        p.update_lds_device(LDS01)
        devs = by_address("ecowittLDS")
        self.assertEqual(set(devs), {"lds"})
        dev = devs["lds"]
        self.assertEqual(dev.name, "Ecowitt Water Level Sensor")
        self.assertEqual(dev.states["distanceMm"], "1092.0")
        self.assertEqual(dev.states["waterLevelMm"], "1326.0")
        self.assertEqual(dev.states["waterLevelPct"], "54.7")
        self.assertEqual(dev.states["tankHeightMm"], "2425")
        self.assertEqual(dev.states["battery"], 88)

    def test_four_channels(self):
        p = fresh_plugin()
        data = {}
        for n in range(1, 5):
            data[f"air_ch{n}"] = str(100 * n)
            data[f"ldsbatt{n}"] = "3.2"
        p.update_lds_device(data)
        devs = by_address("ecowittLDS")
        self.assertEqual(set(devs), {"lds", "lds_2", "lds_3", "lds_4"})
        self.assertEqual(devs["lds_3"].name, "Ecowitt Water Level Sensor 3")
        self.assertEqual(devs["lds_3"].states["distanceMm"], "300.0")
        self.assertEqual(devs["lds_3"].states["waterLevelPct"], "70.0")

    def test_legacy_names_still_work(self):
        p = fresh_plugin()
        p.update_lds_device({"ldsdistance": "250", "ldsbatt": "3.16"})
        # the old names belong to channel 1 only: one device, not four
        self.assertEqual(set(by_address("ecowittLDS")), {"lds"})
        dev = by_address("ecowittLDS")["lds"]
        self.assertEqual(dev.states["distanceMm"], "250.0")
        self.assertEqual(dev.states["waterLevelMm"], "750.0")
        self.assertEqual(dev.states["waterLevelPct"], "75.0")
        self.assertEqual(dev.states["tankHeightMm"], "1000")
        self.assertEqual(dev.states["battery"], 86)

    def test_flat_pack_alerts(self):
        # 2.4 V is a flat eight-AA pack; as a single cell it read 100%
        p = fresh_plugin()
        p.update_lds_device({"air_ch1": "500", "ldsbatt1": "2.4"})
        dev = by_address("ecowittLDS")["lds"]
        self.assertEqual(dev.states["battery"], 10)
        self.assertIs(dev.states["batteryLow"], True)

    def test_old_names_with_channel_one_battery_make_one_device(self):
        p = fresh_plugin()
        p.update_lds_device({"distance": "400", "ldsbatt": "3.3"})
        self.assertEqual(set(by_address("ecowittLDS")), {"lds"})


class TestLdsBatteryGuard(unittest.TestCase):
    """A value under 2.0 V cannot be the LDS01's eight-AA pack (review, 07-12)."""

    def _battery(self, data):
        p = fresh_plugin()
        p.pushover_enabled = True
        sent = []
        p.send_pushover_alert = lambda title, message: sent.append(message) or True
        p.update_lds_device(data)
        return by_address("ecowittLDS")["lds"].states, sent

    def test_anything_under_two_volts_is_unknown_not_flat(self):
        # no source shows the LDS01 sending a 0/1 flag, so 0 and 1 are unknown too
        for raw in ("0", "1", "1.5", "0.6", "1.99", "abc", ""):
            with self.subTest(raw=raw):
                states, sent = self._battery({"ldsdistance": "250", "ldsbatt": raw})
                self.assertNotIn("battery", states)
                self.assertNotIn("batteryLow", states)
                self.assertEqual(sent, [])
                self.assertEqual(states["distanceMm"], "250.0")

    def test_channel_battery_is_guarded_too(self):
        states, sent = self._battery({"air_ch1": "500", "ldsbatt1": "1.4"})
        self.assertNotIn("battery", states)
        self.assertEqual(sent, [])

    def test_pack_at_two_volts_still_reads_as_flat(self):
        states, _sent = self._battery({"air_ch1": "500", "ldsbatt1": "2.0"})
        self.assertEqual(states["battery"], 0)
        self.assertIs(states["batteryLow"], True)

    def test_states_are_declared(self):
        p = fresh_plugin()
        p.update_lds_device(LDS01)
        for dev in created_of("ecowittLDS"):
            self.assertEqual(set(dev.states) - declared_states("ecowittLDS"), set())


class TestWH46CO2(unittest.TestCase):
    def test_co2_is_the_sensor_reading(self):
        p = fresh_plugin()
        p.update_wh46_device({"pm1_co2": "2", "co2": "455", "co2in": "999"})
        self.assertEqual(created_of("ecowittWH46")[0].states["co2"], "455")

    def test_co2in_alone_is_still_shown(self):
        p = fresh_plugin()
        p.update_wh46_device({"pm1_co2": "2", "co2in": "610"})
        self.assertEqual(created_of("ecowittWH46")[0].states["co2"], "610")


class TestWindBattery(unittest.TestCase):
    def test_ws90_battery(self):
        p = fresh_plugin()
        p.update_wind_device({"windspeedmph": "1.0", "wh90batt": "3.22"})
        dev = created_of("ecowittWind")[0]
        self.assertEqual(dev.states["battery"], 92)

    def test_ws85_battery(self):
        p = fresh_plugin()
        p.update_wind_device({"windspeedmph": "1.0", "wh85batt": "2.5"})
        dev = created_of("ecowittWind")[0]
        self.assertEqual(dev.states["battery"], 20)
        self.assertIs(dev.states["batteryLow"], True)

    def test_old_names_still_work(self):
        p = fresh_plugin()
        p.update_wind_device({"windspeedmph": "1.0", "ws90batt": "3.3"})
        self.assertEqual(created_of("ecowittWind")[0].states["battery"], 100)

    def test_a_ws90_reads_its_own_battery_beside_a_ws80(self):
        # GW2000A_2 carries both wh80batt (3.28) and wh90batt (3.22), and the
        # WS90's ws90cap_volt / ws90_ver say the wind readings are the WS90's.
        p = fresh_plugin()
        p.update_wind_device(dict(GW2000A_2, windspeedmph="1.0"))
        self.assertEqual(created_of("ecowittWind")[0].states["battery"], 92)

    def test_a_ws85_reads_its_own_battery_beside_a_ws80(self):
        p = fresh_plugin()
        p.update_wind_device({"windspeedmph": "1.0", "wh80batt": "3.3",
                              "wh85batt": "2.8", "ws85cap_volt": "4.1"})
        self.assertEqual(created_of("ecowittWind")[0].states["battery"], 50)

    def test_without_a_marker_the_list_order_holds(self):
        data = dict(GW2000A_2, windspeedmph="1.0")
        data.pop("ws90cap_volt")
        data.pop("ws90_ver")
        p = fresh_plugin()
        p.update_wind_device(data)
        self.assertEqual(created_of("ecowittWind")[0].states["battery"], 98)

    def test_marker_without_its_battery_uses_the_list(self):
        p = fresh_plugin()
        p.update_wind_device({"windspeedmph": "1.0", "ws90_ver": "115", "wh80batt": "3.3"})
        self.assertEqual(created_of("ecowittWind")[0].states["battery"], 100)


class TestArrayBattery(unittest.TestCase):
    """The WH65 array shares wh65batt between the Outdoor, Wind and Rain devices.

    Before 2.7.1 only the Outdoor device read it, so on the house's HP2561 the
    Wind and Rain devices showed battery 0 with batteryLow False.
    """

    def _plugin(self):
        p = fresh_plugin()
        p.pushover_enabled = True
        self.sent = []
        p.send_pushover_alert = lambda title, message: self.sent.append(message) or True
        return p

    def _house_upload(self, flag):
        # the WH65 fields the HP2561 sends (names in update_outdoor_device etc.)
        return {"tempf": "50.0", "humidity": "80", "windspeedmph": "3.0",
                "winddir": "200", "rainratein": "0.000", "dailyrainin": "0.000",
                "wh65batt": flag}

    def test_good_array_battery_reaches_wind_and_rain(self):
        p = self._plugin()
        data = self._house_upload("0")
        p.update_outdoor_device(data)
        p.update_wind_device(data)
        p.update_rain_device(data)
        for dtype in ("ecowittOutdoor", "ecowittWind", "ecowittRain"):
            with self.subTest(dtype=dtype):
                dev = created_of(dtype)[0]
                self.assertEqual(dev.states["battery"], 100)
                self.assertIs(dev.states["batteryLow"], False)
        self.assertEqual(self.sent, [])

    def test_low_array_battery_shows_on_all_three_but_alerts_once(self):
        p = self._plugin()
        data = self._house_upload("1")
        p.update_outdoor_device(data)
        p.update_wind_device(data)
        p.update_rain_device(data)
        for dtype in ("ecowittOutdoor", "ecowittWind", "ecowittRain"):
            with self.subTest(dtype=dtype):
                dev = created_of(dtype)[0]
                self.assertEqual(dev.states["battery"], 0)
                self.assertIs(dev.states["batteryLow"], True)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("Outdoor", self.sent[0])

    def test_every_rain_state_kept_in_inches_has_three_decimals(self):
        p = self._plugin()
        p.rain_unit = "in"
        fields = ("rainratein", "eventrainin", "hourlyrainin", "dailyrainin",
                  "weeklyrainin", "monthlyrainin", "yearlyrainin", "totalrainin")
        p.update_rain_device({f: "0.012" for f in fields})
        dev = created_of("ecowittRain")[0]
        for key in ("rainRate", "rainEvent", "rainHourly", "rainDaily",
                    "rainWeekly", "rainMonthly", "rainYearly", "rainTotal"):
            with self.subTest(key=key):
                self.assertEqual(dev.states[key], "0.012")

    def test_a_wh40_gauge_keeps_its_own_battery_and_alert(self):
        p = self._plugin()
        p.update_rain_device({"rainratein": "0.0", "wh40batt": "1", "wh65batt": "0"})
        dev = created_of("ecowittRain")[0]
        self.assertEqual(dev.states["battery"], 0)
        self.assertEqual(len(self.sent), 1)

    def test_a_ws80_keeps_its_own_battery_and_alert(self):
        p = self._plugin()
        p.update_wind_device({"windspeedmph": "1.0", "wh80batt": "2.4", "wh65batt": "0"})
        dev = created_of("ecowittWind")[0]
        self.assertEqual(dev.states["battery"], 10)
        self.assertEqual(len(self.sent), 1)

    def test_no_battery_field_writes_no_battery(self):
        p = self._plugin()
        p.update_wind_device({"windspeedmph": "1.0"})
        p.update_rain_device({"rainratein": "0.0"})
        self.assertNotIn("battery", created_of("ecowittWind")[0].states)
        self.assertNotIn("battery", created_of("ecowittRain")[0].states)


class TestUnprovenNotice(unittest.TestCase):
    def _notices(self):
        return [m for _lvl, m in LOGGED if "not yet been tested" in m]

    def test_logged_once_when_an_unproven_device_is_made(self):
        p = fresh_plugin()
        p.update_leak_devices({"leak_ch1": "0"})
        p.update_leak_devices({"leak_ch1": "0"})
        notices = self._notices()
        self.assertEqual(len(notices), 1)
        self.assertIn("Ecowitt Leak Sensor 1", notices[0])
        self.assertTrue(notices[0].isascii())

    def test_not_logged_for_proven_devices(self):
        p = fresh_plugin()
        p.update_wind_device({"windspeedmph": "1.0", "wh65batt": "0"})
        p.update_outdoor_device({"tempf": "50.0", "wh65batt": "0"})
        p.update_rain_device({"rainratein": "0.0", "wh65batt": "0"})
        p.update_indoor_device({"tempinf": "68.0"})
        p.update_solar_device({"solarradiation": "10.0", "uv": "0"})
        self.assertEqual(self._notices(), [])

    # One upload per unproven type, sent through the whole dispatcher.
    TRIGGERS = {
        "ecowittPM25":         {"pm25_ch1": "5"},
        "ecowittLeak":         {"leak_ch1": "0"},
        "ecowittLDS":          {"air_ch1": "500"},
        "ecowittWH46":         {"pm1_co2": "2", "co2": "455"},
        "ecowittWH52":         {"soil_ec1": "480"},
        "ecowittSoil":         {"soilmoisture1": "30"},
        "ecowittMultiChannel": {"temp1f": "60.0"},
        "ecowittLightning":    {"lightning_num": "0"},
        "ecowittWN38":         {"bgt": "70.0"},
    }

    def test_every_unproven_type_has_a_trigger(self):
        self.assertEqual(set(self.TRIGGERS), set(MOD.UNPROVEN_DEVICE_TYPES))

    def test_logged_once_for_every_unproven_type(self):
        for dtype in MOD.UNPROVEN_DEVICE_TYPES:
            with self.subTest(dtype=dtype):
                p = fresh_plugin()
                p.expected_passkey = ""
                p.update_main_device = lambda data: None
                p.process_weather_data(dict(self.TRIGGERS[dtype]))
                p.process_weather_data(dict(self.TRIGGERS[dtype]))
                made = created_of(dtype)
                self.assertEqual(len(made), 1)
                notices = self._notices()
                self.assertEqual(len(notices), 1)
                self.assertIn(made[0].name, notices[0])

    def test_rain_and_outdoor_fed_by_other_hardware_log_the_notice(self):
        cases = (
            ("update_rain_device",    {"rainratein": "0.0", "wh40batt": "0"}, "Ecowitt Rain Sensor"),
            ("update_outdoor_device", {"tempf": "50.0", "wh26batt": "0"},     "Ecowitt Outdoor Sensor"),
            ("update_outdoor_device", {"tempf": "50.0", "wh32batt": "0"},     "Ecowitt Outdoor Sensor"),
        )
        for method, data, name in cases:
            with self.subTest(method=method, data=data):
                p = fresh_plugin()
                getattr(p, method)(dict(data))
                getattr(p, method)(dict(data))
                notices = self._notices()
                self.assertEqual(len(notices), 1)
                self.assertIn(name, notices[0])

    def test_rain_and_outdoor_on_the_wh65_array_log_nothing(self):
        cases = (
            ("update_rain_device",    {"rainratein": "0.0", "wh65batt": "0"}),
            ("update_rain_device",    {"rainratein": "0.0", "wh65batt": "0", "wh40batt": "0"}),
            ("update_rain_device",    {"rainratein": "0.0"}),
            ("update_outdoor_device", {"tempf": "50.0", "wh65batt": "0"}),
            ("update_outdoor_device", {"tempf": "50.0", "wh65batt": "0", "wh26batt": "0"}),
            ("update_outdoor_device", {"tempf": "50.0"}),
        )
        for method, data in cases:
            with self.subTest(method=method, data=data):
                p = fresh_plugin()
                getattr(p, method)(dict(data))
                self.assertEqual(self._notices(), [])

    def test_wind_array_variants_log_the_notice(self):
        for field in MOD.UNPROVEN_WIND_BATTERY_FIELDS:
            with self.subTest(field=field):
                p = fresh_plugin()
                p.update_wind_device({"windspeedmph": "1.0", field: "3.2"})
                p.update_wind_device({"windspeedmph": "1.0", field: "3.2"})
                notices = self._notices()
                self.assertEqual(len(notices), 1)
                self.assertIn("Ecowitt Wind Sensor", notices[0])


class TestDispatchFromAFullUpload(unittest.TestCase):
    """The whole path: one upload through process_weather_data."""

    def test_gw2000a_upload_reaches_every_device(self):
        p = fresh_plugin()
        p.expected_passkey = ""
        p.update_main_device = lambda data: None   # the gateway device is not under test
        data = dict(GW2000A_1)
        data.update(GW2000A_2)
        data.update(WH52_GW2000B)
        data.update(LDS01)
        data["windspeedmph"] = "2.0"   # wh80batt and wh90batt both present
        p.process_weather_data(data)
        self.assertIn("pm25_1", by_address("ecowittPM25"))
        self.assertIn("wh45", by_address("ecowittPM25"))
        self.assertEqual(len(created_of("ecowittLeak")), 4)
        self.assertIn("wh52_1", by_address("ecowittWH52"))
        self.assertEqual(set(by_address("ecowittLDS")), {"lds"})
        self.assertEqual(created_of("ecowittWind")[0].states["battery"], 92)
        errors = [m for lvl, m in LOGGED if lvl >= logging.ERROR]
        self.assertEqual(errors, [])


class RainPrecisionWordsTest(unittest.TestCase):
    def test_dialog_says_rain_in_inches_always_keeps_three_decimals(self):
        root = ET.parse(os.path.join(BUNDLE, "PluginConfig.xml")).getroot()
        words = root.find(".//Field[@id='decimalPlaces']/Description").text
        self.assertIn("Rain in inches always keeps three decimals", words)


if __name__ == "__main__":
    unittest.main()
