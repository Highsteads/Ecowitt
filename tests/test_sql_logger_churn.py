#! /usr/bin/env python3
# -*- coding: utf-8 -*-
# Filename:    test_sql_logger_churn.py
# Description: v2.5.6. Every gateway upload (~8 s) rewrites lastUpdate on every
#              device, so SQL Logger stored a history row each time even when no
#              reading changed: 1.6 million rows per sensor and 2.5 million for the
#              gateway since April. deviceStartComm adds the churn states to each
#              device's sqlLoggerIgnoreStates shared prop without overriding the
#              user.
# Author:      CliveS & Claude Opus 5.5
# Date:        23-09-2026
# Version:     1.0

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_device_lookup import MOD  # noqa: E402  (execs plugin.py with indigo stubbed)


class FakeDev:
    def __init__(self, device_type, shared=None):
        self.name = "Ecowitt Test"
        self.deviceTypeId = device_type
        self.sharedProps = dict(shared or {})
        self.shared_writes = 0

    def stateListOrDisplayStateIdChanged(self):
        pass

    def updateStateOnServer(self, key, value=None):
        pass

    def replaceSharedPropsOnServer(self, props):
        self.sharedProps = dict(props)
        self.shared_writes += 1


def plugin():
    p = MOD.Plugin.__new__(MOD.Plugin)
    p.debug = False
    return p


class TestMerge(unittest.TestCase):
    def test_an_empty_list_gets_the_churn_states(self):
        self.assertEqual(MOD.merge_sql_logger_ignore("", ("lastUpdate",)), "lastUpdate")

    def test_the_users_entries_are_kept_first(self):
        out = MOD.merge_sql_logger_ignore("windGust", MOD.SQL_LOGGER_CHURN_STATES_MAIN)
        self.assertEqual(out, "windGust, lastUpdate, runtime, lastUpdateAgeSec")

    def test_a_complete_list_is_left_alone_whatever_its_case(self):
        self.assertIsNone(MOD.merge_sql_logger_ignore("LASTUPDATE", ("lastUpdate",)))

    def test_ignore_everything_is_never_narrowed(self):
        self.assertIsNone(MOD.merge_sql_logger_ignore(" * ", ("lastUpdate",)))


class TestStartComm(unittest.TestCase):
    def test_a_sensor_skips_last_update_only(self):
        dev = FakeDev("ecowittOutdoor")
        plugin().deviceStartComm(dev)
        self.assertEqual(dev.sharedProps["sqlLoggerIgnoreStates"], "lastUpdate")

    def test_the_gateway_also_skips_runtime_and_age(self):
        dev = FakeDev(MOD.DEVICE_TYPE_MAIN)
        plugin().deviceStartComm(dev)
        self.assertEqual(dev.sharedProps["sqlLoggerIgnoreStates"],
                         "lastUpdate, runtime, lastUpdateAgeSec")

    def test_a_restart_does_not_rewrite(self):
        dev = FakeDev("ecowittRain")
        p = plugin()
        p.deviceStartComm(dev)
        p.deviceStartComm(dev)
        self.assertEqual(dev.shared_writes, 1)

    def test_a_users_star_is_left_alone(self):
        dev = FakeDev("ecowittWind", {"sqlLoggerIgnoreStates": "*"})
        plugin().deviceStartComm(dev)
        self.assertEqual(dev.shared_writes, 0)

    def test_a_failed_write_does_not_raise(self):
        dev = FakeDev("ecowittSolar")

        def boom(props):
            raise RuntimeError("server said no")
        dev.replaceSharedPropsOnServer = boom
        plugin().deviceStartComm(dev)


if __name__ == "__main__":
    unittest.main()
