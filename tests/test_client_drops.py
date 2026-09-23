#! /usr/bin/env python3
# -*- coding: utf-8 -*-
# Filename:    test_client_drops.py
# Description: Contract test for handle_client — a gateway that abandons one
#              upload mid-request (connection reset, broken pipe, timeout) must
#              log BELOW ERROR, because Log_Error_Watch pages on errors and the
#              next upload lands eight seconds later. Anything else stays ERROR.
# Author:      CliveS & Claude Opus 5.5
# Date:        23-09-2026
# Version:     1.0
#
# Runs with no Indigo and no hardware.
#
#   python3 -m pytest tests/ -q        (or: python3 tests/test_client_drops.py)

import logging
import os
import socket
import sys
import types
import unittest

PLUGIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "Ecowitt.indigoPlugin", "Contents", "Server Plugin",
                      "plugin.py")

LOGGED = []


def load_plugin_module():
    """Exec the whole of plugin.py with indigo stubbed, capturing every log call."""
    src = open(PLUGIN, encoding="utf-8").read()

    def _log(message, level=logging.INFO, **_kw):
        LOGGED.append((level, message))

    stub = types.SimpleNamespace(
        PluginBase=object, Dict=dict, List=list,
        devices={}, variables={},
        kProtocol=types.SimpleNamespace(Plugin="plugin"),
        server=types.SimpleNamespace(log=_log,
                                     getInstallFolderPath=lambda: "/tmp"),
    )
    sys.modules["indigo"] = stub
    mod = types.ModuleType("ecowitt_plugin_client_drops")
    mod.__dict__["indigo"] = stub
    exec(compile(src, PLUGIN, "exec"), mod.__dict__)
    return mod


MOD = load_plugin_module()


class FakeSocket:
    """A client socket whose first recv() raises the given exception."""

    def __init__(self, exc):
        self.exc = exc
        self.closed = False

    def settimeout(self, _t):
        pass

    def recv(self, _n):
        raise self.exc

    def sendall(self, _data):
        pass

    def close(self):
        self.closed = True


def run_handler(exc):
    del LOGGED[:]
    p = MOD.Plugin.__new__(MOD.Plugin)
    p.debug = False
    p.log_raw_data = False
    sock = FakeSocket(exc)
    p.handle_client(sock, ("192.0.2.10", 51234))
    return sock, list(LOGGED)


class TestTransientDropsStayBelowError(unittest.TestCase):

    def _assert_below_error(self, exc):
        sock, logged = run_handler(exc)
        self.assertTrue(logged, f"{type(exc).__name__} was not logged at all")
        for level, message in logged:
            self.assertLess(level, logging.ERROR,
                            f"{type(exc).__name__} logged at ERROR: {message}")
        self.assertTrue(sock.closed, "the client socket must still be closed")

    def test_connection_reset_logs_below_error(self):
        self._assert_below_error(ConnectionResetError(54, "Connection reset by peer"))

    def test_broken_pipe_logs_below_error(self):
        self._assert_below_error(BrokenPipeError(32, "Broken pipe"))

    def test_connection_aborted_logs_below_error(self):
        self._assert_below_error(ConnectionAbortedError(53, "Software caused connection abort"))

    def test_timeout_logs_below_error(self):
        self._assert_below_error(socket.timeout("timed out"))

    def test_the_message_names_the_gateway_and_says_it_is_harmless(self):
        _sock, logged = run_handler(ConnectionResetError(54, "Connection reset by peer"))
        message = logged[0][1]
        self.assertIn("192.0.2.10", message)
        self.assertIn("next one", message)


class TestRealFaultsStayAtError(unittest.TestCase):

    def test_an_unrelated_exception_still_logs_at_error(self):
        sock, logged = run_handler(ValueError("something genuinely wrong"))
        self.assertTrue(any(level >= logging.ERROR for level, _m in logged),
                        f"an unrelated fault did not log at ERROR: {logged}")
        self.assertTrue(sock.closed)

    def test_a_non_transient_oserror_still_logs_at_error(self):
        # OSError is the parent of every transient drop above; catching it
        # whole would hide real socket faults such as a bad file descriptor.
        _sock, logged = run_handler(OSError(9, "Bad file descriptor"))
        self.assertTrue(any(level >= logging.ERROR for level, _m in logged),
                        f"a non-transient OSError did not log at ERROR: {logged}")


if __name__ == "__main__":
    unittest.main()
