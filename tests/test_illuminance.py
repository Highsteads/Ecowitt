#! /usr/bin/env python3
# -*- coding: utf-8 -*-
# Filename:    test_illuminance.py
# Description: v2.7.0. The Solar/UV Sensor gives its light level in lux
#              (state illuminance): solar radiation W/m2 x 126.7, Ecowitt's own
#              factor, as a whole number; nothing is written for a bad reading.
# Author:      CliveS & Claude Opus 5.5
# Date:        03-12-2026
# Version:     1.0

import os
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_device_lookup import MOD  # noqa: E402  (execs plugin.py with indigo stubbed)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEVICES_XML = os.path.join(ROOT, "Ecowitt.indigoPlugin", "Contents", "Server Plugin", "Devices.xml")


class LuxFromSolar(unittest.TestCase):
    def test_factor(self):
        self.assertEqual(MOD.LUX_PER_WM2, 126.7)

    def test_values(self):
        f = MOD.lux_from_solar
        self.assertEqual(f("0.0"), 0)
        self.assertEqual(f("10"), 1267)
        self.assertEqual(f(25.3), 3206)
        self.assertEqual(f("26.4"), 3345)

    def test_bad_readings_give_none(self):
        f = MOD.lux_from_solar
        for bad in (None, "", "abc", "-1"):
            self.assertIsNone(f(bad))


class StateDeclared(unittest.TestCase):
    def test_solar_device_declares_illuminance(self):
        root = ET.parse(DEVICES_XML).getroot()
        dev = [d for d in root.iter("Device") if d.get("id") == "ecowittSolar"][0]
        ids = [s.get("id") for s in dev.iter("State")]
        self.assertIn("illuminance", ids)


class SolarUpdateWritesLux(unittest.TestCase):
    def _run(self, data):
        written = []

        class Dev:
            id = 1
            def updateStatesOnServer(self, states):
                written.extend(states)

        p = MOD.Plugin.__new__(MOD.Plugin)
        p.decimal_places = 1
        p.last_update_time = {}
        p.stale_warned = {}
        p.get_or_create_device = lambda *a, **k: Dev()
        p.update_solar_device(data)
        return {s["key"]: s["value"] for s in written}

    def test_written_with_solar(self):
        st = self._run({"solarradiation": "26.4", "uv": "0"})
        self.assertEqual(st["illuminance"], 3345)

    def test_not_written_without_solar(self):
        st = self._run({"uv": "1"})
        self.assertNotIn("illuminance", st)

    def test_not_written_for_bad_solar(self):
        st = self._run({"solarradiation": "abc"})
        self.assertNotIn("illuminance", st)


if __name__ == "__main__":
    unittest.main()
