#! /usr/bin/env python
# -*- coding: utf-8 -*-
# Filename:    test_refresh_and_leak.py
# Description: Two faults from the review of 27-Dec-2026.
#              A  Refresh All Devices reads the last upload again. It must show
#                 the devices as old as that upload is, not as just heard from.
#              B  Only an explicit dry value (0) may clear a wet leak sensor. A
#                 value that is neither 0 nor 1 leaves the last reading alone.
# Author:      CliveS & Claude Opus 5.6
# Date:        28-12-2026
# Version:     1.0
#
# Runs with no Indigo and no hardware.

import threading
import unittest
from datetime import datetime, timedelta

import test_field_names as fields

MOD, STUB, LOGGED = fields.MOD, fields.STUB, fields.LOGGED

# Every kind of device the plugin makes, in one upload.
UPLOAD = {
    "PASSKEY": "TEST", "stationtype": "GW2000A_V2.1.4", "model": "GW2000A",
    "tempf": "50.0", "humidity": "80", "tempinf": "68.0", "humidityin": "50",
    "windspeedmph": "3.0", "winddir": "180", "rainratein": "0.0", "dailyrainin": "0.1",
    "solarradiation": "10.0", "uv": "0", "temp1f": "40.0", "humidity1": "70",
    "soilmoisture2": "41", "pm25_ch1": "5.0", "lightning_num": "0", "leak_ch1": "0",
    "air_ch1": "400", "pm1_co2": "3.0", "pm4_co2": "4.0", "co2": "500",
    "soil_ec1": "312", "soil_ec_hum1": "30", "bgt": "25.0", "wbgt": "20.0",
}
STAMP = "%Y-%m-%d %H:%M:%S"


def plugin():
    p = fields.fresh_plugin()
    p.expected_passkey = ""
    p.pressure_unit = "hPa"
    p.distance_unit = "km"
    p.last_data_time = None
    p.leak_value_warned = {}
    return p


def age_everything(p, minutes):
    """Wind the clock on: the upload, and every device, was `minutes` ago."""
    when = datetime.now() - timedelta(minutes=minutes)
    p.last_data_time = when
    p.started_at = when
    for dev_id in p.last_update_time:
        p.last_update_time[dev_id] = when
    for dev in STUB.created:
        dev.states["lastUpdate"] = when.strftime(STAMP)
    return when


class TestRefreshKeepsReceiptTime(unittest.TestCase):

    def test_the_upload_covers_every_updater(self):
        p = plugin()
        p.process_weather_data(UPLOAD)
        self.assertEqual([m for _l, m in LOGGED if "Error" in m], [])
        self.assertEqual({d.deviceTypeId for d in STUB.created},
                         {v for k, v in vars(MOD).items() if k.startswith("DEVICE_TYPE_")})

    def test_an_offline_gateway_stays_offline(self):
        p = plugin()
        p.process_weather_data(UPLOAD)
        when = age_everything(p, 60)
        p.check_stale_devices()
        main = fields.created_of(MOD.DEVICE_TYPE_MAIN)[0]
        self.assertEqual(main.states["connectionStatus"], "Offline")
        del LOGGED[:]
        p.refreshAllDevices()
        self.assertEqual(main.states["connectionStatus"], "Offline")
        self.assertGreaterEqual(main.states["lastUpdateAgeSec"], 3600)
        for dev in STUB.created:
            with self.subTest(dev.name):
                self.assertIs(dev.states["deviceOnline"], False)
                self.assertEqual(dev.states["lastUpdate"], when.strftime(STAMP))
                self.assertEqual(p.last_update_time[dev.id], when)
        # Already warned about once, and nothing new has happened.
        p.check_stale_devices()
        self.assertEqual([m for _l, m in LOGGED if "marking offline" in m], [])

    def test_refresh_still_writes_the_readings(self):
        p = plugin()
        p.process_weather_data(UPLOAD)
        age_everything(p, 60)
        outdoor = fields.created_of(MOD.DEVICE_TYPE_OUTDOOR)[0]
        before = outdoor.states["temperature"]
        outdoor.states["temperature"] = None
        p.refreshAllDevices()
        self.assertEqual(outdoor.states["temperature"], before)

    def test_refresh_of_a_fresh_upload_keeps_everything_online(self):
        p = plugin()
        p.process_weather_data(UPLOAD)
        when = age_everything(p, 1)
        p.refreshAllDevices()
        main = fields.created_of(MOD.DEVICE_TYPE_MAIN)[0]
        self.assertEqual(main.states["connectionStatus"], "Live")
        for dev in STUB.created:
            self.assertIs(dev.states["deviceOnline"], True)
            self.assertEqual(p.last_update_time[dev.id], when)

    def test_the_next_real_upload_brings_everything_back(self):
        p = plugin()
        p.process_weather_data(UPLOAD)
        age_everything(p, 60)
        p.check_stale_devices()
        p.refreshAllDevices()
        start = datetime.now()
        p.process_weather_data(dict(UPLOAD))
        self.assertGreaterEqual(p.last_data_time, start)
        main = fields.created_of(MOD.DEVICE_TYPE_MAIN)[0]
        self.assertEqual(main.states["connectionStatus"], "Live")
        self.assertEqual(main.states["lastUpdateAgeSec"], 0)
        for dev in STUB.created:
            self.assertIs(dev.states["deviceOnline"], True)
            self.assertGreaterEqual(p.last_update_time[dev.id], start)
            self.assertIs(p.stale_warned[dev.id], False)


class TestRefreshAndUploadTakeTurns(unittest.TestCase):

    def paused(self, p):
        """Make the main updater wait on its first call: (reached, go on)."""
        reached, go_on = threading.Event(), threading.Event()
        real = p.update_main_device

        def _main(data):
            if not reached.is_set():
                reached.set()
                go_on.wait(5)
            real(data)
        p.update_main_device = _main
        return reached, go_on

    def test_an_old_dry_upload_never_lands_on_a_newer_wet_one(self):
        p = plugin()
        p.process_weather_data({"leak_ch1": "0"})
        old = age_everything(p, 2)
        reached, go_on = self.paused(p)
        refresh = threading.Thread(target=p.refreshAllDevices, daemon=True)
        refresh.start()
        self.assertTrue(reached.wait(5))
        upload = threading.Thread(target=p.process_weather_data, args=({"leak_ch1": "1"},),
                                  daemon=True)
        upload.start()
        upload.join(0.3)
        go_on.set()
        refresh.join(5)
        upload.join(5)
        self.assertFalse(refresh.is_alive() or upload.is_alive())
        dev = fields.created_of("ecowittLeak")[0]
        self.assertIs(dev.states["leakDetected"], True)
        self.assertGreater(p.last_update_time[dev.id], old)
        self.assertEqual(p.last_data, {"leak_ch1": "1"})

    def test_a_stalled_refresh_stops_once_an_upload_has_gone_past_it(self):
        p = plugin()
        p.process_weather_data({"leak_ch1": "0"})
        old = age_everything(p, 60)
        MOD.UPLOAD_LOCK_WAIT, was = 0.05, MOD.UPLOAD_LOCK_WAIT
        reached, go_on = self.paused(p)
        refresh = threading.Thread(target=p.refreshAllDevices, daemon=True)
        try:
            refresh.start()
            self.assertTrue(reached.wait(5))
            p.process_weather_data({"leak_ch1": "1"})
        finally:
            go_on.set()
            refresh.join(5)
            MOD.UPLOAD_LOCK_WAIT = was
        self.assertFalse(refresh.is_alive())
        dev = fields.created_of("ecowittLeak")[0]
        self.assertIs(dev.states["leakDetected"], True)
        self.assertGreater(p.last_update_time[dev.id], old)

    def test_neither_waits_for_ever(self):
        p = plugin()
        p.process_weather_data({"leak_ch1": "0"})
        MOD.UPLOAD_LOCK_WAIT, was_up = 0.05, MOD.UPLOAD_LOCK_WAIT
        MOD.REFRESH_LOCK_WAIT, was_re = 0.05, MOD.REFRESH_LOCK_WAIT
        reached, go_on = self.paused(p)
        stuck = threading.Thread(target=p.process_weather_data, args=({"leak_ch1": "0"},),
                                 daemon=True)
        try:
            stuck.start()
            self.assertTrue(reached.wait(5))
            del LOGGED[:]
            p.refreshAllDevices()
            self.assertTrue([m for _l, m in LOGGED if "nothing more was done" in m])
            p.process_weather_data({"leak_ch1": "1"})      # a wet reading still gets in
            dev = fields.created_of("ecowittLeak")[0]
            self.assertIs(dev.states["leakDetected"], True)
        finally:
            go_on.set()
            stuck.join(5)
            MOD.UPLOAD_LOCK_WAIT, MOD.REFRESH_LOCK_WAIT = was_up, was_re
        p.refreshAllDevices()                              # and the lock is free again
        self.assertTrue([m for _l, m in LOGGED if "Refreshing all" in m])


class TestLeakNeedsAnExplicitDry(unittest.TestCase):

    def leak(self, p, value):
        p.update_leak_devices({"leak_ch1": value, "leakbatt1": "5"})
        return fields.created_of("ecowittLeak")[0]

    def test_a_malformed_value_does_not_clear_a_wet_reading(self):
        for bad in ("--", "ERR", " ", "2", "-1", "None", "1x", "nan", "inf", "0.5"):
            with self.subTest(bad):
                p = plugin()
                self.leak(p, "1")
                dev = self.leak(p, bad)
                self.assertIs(dev.states["leakDetected"], True)
                self.assertEqual(dev.states["leakStatus"], "Leak Detected")

    def test_one_point_nought_is_a_leak(self):
        p = plugin()
        self.leak(p, "0")
        dev = self.leak(p, "1.0")
        self.assertIs(dev.states["leakDetected"], True)
        self.assertEqual(dev.states["leakStatus"], "Leak Detected")

    def test_a_malformed_value_does_not_raise_a_leak(self):
        p = plugin()
        self.leak(p, "0")
        dev = self.leak(p, "ERR")
        self.assertIs(dev.states["leakDetected"], False)
        self.assertEqual(dev.states["leakStatus"], "No Leak")

    def test_an_explicit_dry_value_clears_it(self):
        for dry in ("0", 0, " 0 ", "0.0", 0.0):
            with self.subTest(dry):
                p = plugin()
                self.leak(p, "1")
                dev = self.leak(p, dry)
                self.assertIs(dev.states["leakDetected"], False)
                self.assertEqual(dev.states["leakStatus"], "No Leak")

    def test_the_battery_is_still_read_and_the_warning_comes_once(self):
        p = plugin()
        self.leak(p, "1")
        del LOGGED[:]
        dev = self.leak(p, "ERR")
        self.leak(p, "ERR")
        self.assertEqual(dev.states["battery"], 100)
        warned = [m for _l, m in LOGGED if "neither wet nor dry" in m]
        self.assertEqual(len(warned), 1)
        self.leak(p, "0")
        self.leak(p, "ERR")
        warned = [m for _l, m in LOGGED if "neither wet nor dry" in m]
        self.assertEqual(len(warned), 2)


if __name__ == "__main__":
    unittest.main()
