#! /usr/bin/env python3
# -*- coding: utf-8 -*-
# Filename:    test_guide_faults.py
# Description: Regression tests for the faults found while writing the plain-
#              English guide (2.6.0): the WH52 duplicate Soil Sensor, the WH46
#              temperature units, the station ID in every device name, a sensor
#              that never reports after a restart staying "online", the
#              "no data" warning that did not re-arm on four device types, and
#              the Rain Rate Unit state that was never filled in.
# Author:      CliveS & Claude Opus 5.5
# Date:        27-09-2026
# Version:     1.0
#
# Runs with no Indigo and no hardware.
#
#   python3 -m pytest tests/ -q        (or: python3 tests/test_guide_faults.py)

import logging
import os
import sys
import types
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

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
        if "address" in props:
            self.address = props["address"]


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
        did = 9000 + len(created)
        d = FakeDev(did, name, deviceTypeId, address)
        devices[did] = d
        created.append(d)
        return d

    def _log(message, level=logging.INFO, **_kw):
        LOGGED.append((level, message))

    stub = types.SimpleNamespace(
        PluginBase=object, Dict=dict, List=list,
        devices=devices, variables={},
        kProtocol=types.SimpleNamespace(Plugin="plugin"),
        device=types.SimpleNamespace(create=_create),
        server=types.SimpleNamespace(log=_log,
                                     getInstallFolderPath=lambda: "/tmp"),
    )
    stub.created = created
    sys.modules["indigo"] = stub
    mod = types.ModuleType("ecowitt_plugin_guide_faults")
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
    p.rain_unit = "mm"
    p.decimal_places = 1
    p.battery_threshold = 20
    p.pushover_enabled = False
    p.stale_timeout = 300
    p.started_at = datetime.now()
    return p


def declared_states(device_type):
    root = ET.parse(DEVICES_XML).getroot()
    for dev in root.iter("Device"):
        if dev.get("id") == device_type:
            return {s.get("id") for s in dev.iter("State")}
    raise AssertionError(f"{device_type} not in Devices.xml")


def created_of(device_type):
    return [d for d in STUB.created if d.deviceTypeId == device_type]


# ---------------------------------------------------------------------------
class TestWH52GetsOneDevice(unittest.TestCase):
    WH52 = {"soilmoisture1": "41", "soilec1": "312", "soiltemp1f": "59.0",
            "soilbatt1": "1.5"}

    def test_wh52_channel_makes_no_ordinary_soil_device(self):
        p = fresh_plugin()
        p.update_soil_devices(self.WH52)
        p.update_wh52_devices(self.WH52)
        self.assertEqual(created_of("ecowittSoil"), [])
        self.assertEqual(len(created_of("ecowittWH52")), 1)

    def test_wh52_device_carries_the_battery(self):
        p = fresh_plugin()
        p.update_wh52_devices(self.WH52)
        dev = created_of("ecowittWH52")[0]
        self.assertEqual(dev.states["battery"], 75)
        self.assertEqual(dev.states["moisture"], "41")

    def test_wh51_channel_still_makes_a_soil_device(self):
        p = fresh_plugin()
        p.update_soil_devices({"soilmoisture2": "30", "soilbatt2": "1.6"})
        self.assertEqual(len(created_of("ecowittSoil")), 1)

    def test_wh52_states_are_declared(self):
        p = fresh_plugin()
        p.update_wh52_devices(self.WH52)
        dev = created_of("ecowittWH52")[0]
        missing = set(dev.states) - declared_states("ecowittWH52")
        self.assertEqual(missing, set())


class TestWH46Temperature(unittest.TestCase):
    DATA = {"pm1_co2": "3", "tf_co2": "68.0", "humi_co2": "55"}

    def test_celsius(self):
        p = fresh_plugin()
        p.update_wh46_device(self.DATA)
        dev = created_of("ecowittWH46")[0]
        self.assertEqual(dev.states["temperature"], "20.0")
        self.assertEqual(dev.states["temperatureUnit"], "degC")

    def test_fahrenheit(self):
        p = fresh_plugin()
        p.temperature_unit = "F"
        p.update_wh46_device(self.DATA)
        dev = created_of("ecowittWH46")[0]
        self.assertEqual(dev.states["temperature"], "68.0")
        self.assertEqual(dev.states["temperatureUnit"], "degF")

    def test_wh46_states_are_declared(self):
        p = fresh_plugin()
        p.update_wh46_device(self.DATA)
        dev = created_of("ecowittWH46")[0]
        self.assertEqual(set(dev.states) - declared_states("ecowittWH46"), set())


class TestStationIdInEveryName(unittest.TestCase):
    def test_every_new_device_carries_the_station_id(self):
        p = fresh_plugin()
        p.include_station_id = True
        p.last_data = {"PASSKEY": "ABCDEF123456"}
        p.get_or_create_device("Indoor Sensor", "ecowittIndoor", "indoor")
        p.get_or_create_device("Multi-Channel 1", "ecowittMultiChannel", "multichannel_1")
        names = [d.name for d in STUB.created]
        self.assertEqual(names, ["Ecowitt Indoor Sensor [123456]",
                                 "Ecowitt Multi-Channel 1 [123456]"])

    def test_off_means_no_station_id(self):
        p = fresh_plugin()
        p.last_data = {"PASSKEY": "ABCDEF123456"}
        p.get_or_create_device("Indoor Sensor", "ecowittIndoor", "indoor")
        self.assertEqual(STUB.created[0].name, "Ecowitt Indoor Sensor")

    def test_a_legacy_device_under_its_plain_name_is_not_duplicated(self):
        p = fresh_plugin()
        p.include_station_id = True
        p.last_data = {"PASSKEY": "ABCDEF123456"}
        old = FakeDev(1, "Ecowitt Indoor Sensor", "ecowittIndoor", "")
        STUB.devices[1] = old
        got = p.get_or_create_device("Indoor Sensor", "ecowittIndoor", "indoor")
        self.assertIs(got, old)
        self.assertEqual(STUB.created, [])


class TestNeverReportedAfterRestart(unittest.TestCase):
    def test_marked_offline_after_the_timeout_from_start(self):
        p = fresh_plugin()
        p.started_at = datetime.now() - timedelta(seconds=400)
        dev = FakeDev(5, "Ecowitt Soil Sensor 3", "ecowittSoil", "soil_3")
        dev.states["deviceOnline"] = True
        STUB.devices[5] = dev
        p.check_stale_devices()
        self.assertIs(dev.states["deviceOnline"], False)
        warnings = [m for lvl, m in LOGGED if lvl == logging.WARNING]
        self.assertEqual(len(warnings), 1)
        self.assertIn("since the plugin started", warnings[0])
        p.check_stale_devices()
        self.assertEqual(len([m for lvl, m in LOGGED if lvl == logging.WARNING]), 1,
                         "the warning is one-shot")

    def test_left_alone_inside_the_timeout(self):
        p = fresh_plugin()
        p.started_at = datetime.now() - timedelta(seconds=100)
        dev = FakeDev(5, "Ecowitt Soil Sensor 3", "ecowittSoil", "soil_3")
        dev.states["deviceOnline"] = True
        STUB.devices[5] = dev
        p.check_stale_devices()
        self.assertIs(dev.states["deviceOnline"], True)

    def test_disabled_device_is_not_touched(self):
        p = fresh_plugin()
        p.started_at = datetime.now() - timedelta(seconds=400)
        dev = FakeDev(5, "Ecowitt Soil Sensor 3", "ecowittSoil", "soil_3", enabled=False)
        STUB.devices[5] = dev
        p.check_stale_devices()
        self.assertNotIn("deviceOnline", dev.states)

    def test_gateway_never_heard_from_reads_offline(self):
        p = fresh_plugin()
        p.started_at = datetime.now() - timedelta(seconds=1000)
        dev = FakeDev(6, "Ecowitt Main Gateway", "ecowittMain", "main")
        dev.states["connectionStatus"] = "Live"
        STUB.devices[6] = dev
        p.check_stale_devices()
        self.assertEqual(dev.states["connectionStatus"], "Offline")


class TestNoDataWarningReArms(unittest.TestCase):
    """A reading must re-arm the one-shot warning, or a second dropout is silent."""

    def _check(self, updater, data, device_type):
        p = fresh_plugin()
        getattr(p, updater)(data)
        dev = created_of(device_type)[0]
        p.stale_warned[dev.id] = True
        getattr(p, updater)(data)
        self.assertIs(p.stale_warned[dev.id], False)

    def test_wh45(self):
        self._check("update_pm25_devices", {"co2": "600", "pm25_co2": "4"}, "ecowittPM25")

    def test_wh46(self):
        self._check("update_wh46_device", {"pm1_co2": "3"}, "ecowittWH46")

    def test_wh52(self):
        self._check("update_wh52_devices", {"soilmoisture1": "41", "soilec1": "312"},
                    "ecowittWH52")

    def test_wn38(self):
        self._check("update_wn38_device", {"wbgt": "70.0"}, "ecowittWN38")


class TestRainRateUnit(unittest.TestCase):
    def test_mm(self):
        p = fresh_plugin()
        p.update_rain_device({"rainratein": "0.1"})
        dev = created_of("ecowittRain")[0]
        self.assertEqual(dev.states["rainRateUnit"], "mm/hr")

    def test_inches(self):
        p = fresh_plugin()
        p.rain_unit = "in"
        p.update_rain_device({"rainratein": "0.1"})
        dev = created_of("ecowittRain")[0]
        self.assertEqual(dev.states["rainRateUnit"], "in/hr")


if __name__ == "__main__":
    unittest.main()
