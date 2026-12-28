#! /usr/bin/env python
# -*- coding: utf-8 -*-
# Filename:    plugin.py
# Description: Ecowitt Weather Station plugin for Indigo
#              Receives push data via Ecowitt custom HTTP server upload protocol.
#              Compatible with Ecowitt, Fine Offset, Ambient Weather, Froggit,
#              Aercus Instruments, Bresser and other brands using the same protocol.
#              Tested with: Ecowitt HP2561 (7-in-1 Wi-Fi Solar Weather Station)
# Author:      CliveS & Claude Fable 5.1; Claude Opus 5.5 (2.5.6, 2.5.7, 2.6.0, 2.7.0, 2.7.1); Claude Opus 5.6 (2.7.2)
# Date:        28-12-2026
# Version:     2.7.3
#
# v2.7.1 (07-12-2026): read the upload field names gateways really send for
#   PM2.5 (pm25_ch), leak (leak_ch), WH52 (soil_ec), LDS01 (air_ch/depth_ch/
#   thi_ch, four channels), WH45/WH46 CO2 (co2) and the WS90/WS85 battery
#   (wh90batt/wh85batt). The old names are still read. See UPLOAD FIELD NAMES.
#   The Wind battery prefers the WS90's or WS85's own battery when that array's
#   own fields show it is paired; the Wind and Rain devices carry the WH65
#   array's shared wh65batt (alerting once, via Outdoor); an LDS battery under
#   2.0 V is unknown (no write, no alert), never a flat pack; every type the
#   house lacks, and a Wind, Rain or Outdoor device fed by hardware the house
#   lacks, logs the not-yet-tested notice when first made.
#
# v2.7.0 (03-12-2026): the Solar/UV Sensor also gives its light level in lux
#   (state illuminance), so a plugin or trigger wanting lux can read it.
#   Full history: docs/changelog.md.
#
# v2.6.0 (27-09-2026): FAULTS FOUND WHILE WRITING THE GUIDE. A WH52 channel no
#   longer also makes an ordinary Soil Sensor (its battery moves to the WH52
#   device). WH46 temperature follows Temperature Units. Include Station ID
#   labels every new device name (names only, addresses unchanged). A device
#   silent since the plugin started turns offline after the timeout. WH45,
#   WH46, WH52 and WN38 re-arm the no-data warning. Rain Rate Unit is filled.
#
# v2.5.7 (23-09-2026): A DROPPED UPLOAD IS A WARNING, NOT AN ERROR. The gateway
#   sometimes abandons one upload mid-request (connection reset, broken pipe,
#   timeout) and the next lands seconds later. handle_client caught everything
#   at ERROR, so each one paged via Log_Error_Watch. Those four now log at
#   WARNING in plain English; every other fault stays ERROR.
#
# v2.5.6 (23-09-2026): KEEP THE UPLOAD CHURN OUT OF SQL LOGGER. deviceStartComm
#   merges lastUpdate (all devices) plus runtime and lastUpdateAgeSec (gateway)
#   into each device's `sqlLoggerIgnoreStates` shared prop -- never replacing the
#   user's own entries, never narrowing "*". Real readings log as before.
#
# v2.4.2 (21-07-2026): shared plugin_utils.py refreshed to v1.3 — the
# estate-wide propagation of the four Appliance Monitor deep-review fixes.
# * install_timestamp_filter() is idempotent — a second call used to stack a
#   second filter, so every log line came out with two timestamps.
# * `import indigo` is soft, so the module imports outside the Indigo host and
#   can be exercised by offline tests.
# * A malformed log call keeps its arguments in the log instead of dropping
#   them, so a %-placeholder mismatch is visible.
# * New shared as_bool() — a pref re-serialised as the string "false" is
#   truthy, which is exactly the wrong answer.
#
# v2.4.1 (21-07-2026): LOG-LEVEL FIX. indigo.server.log(level=...) wants a Python
# logging INT — a STRING is silently ignored and the line logs as plain Info.
# The log() helper passed its level name straight through, so every WARNING and
# ERROR raised through it had been appearing as an ordinary Info line. Added
# _lvl() to map the name to a real level. Estate-wide sweep (38 files).
#
# v2.4.0 (18-07-2026): Deep-review improvements batch (tests 46 -> 65).
# - Low-battery alert latch now RE-ARMS on battery recovery — a battery that
#   dips, is replaced, then dips again raises a fresh alert (previously the
#   latch only reset on a plugin restart, so a second genuine low was missed).
# - Per-CHANNEL isolation inside the multichannel / soil / PM2.5 / leak / WH52
#   loops — one bad channel now logs-and-continues instead of dropping every
#   later channel in the same push.
# - Main Gateway `connectionStatus` now reaches the documented "Offline" state
#   (no data for 3x the stale timeout), not just Live / Stale.
# - A bind failure (e.g. port already in use) now clears server_running, so
#   Show Plugin Info / Show Plugin Status report the server as STOPPED rather
#   than falsely "running".
# - Show Plugin Info now prints the listening HTTP endpoint and the exact URL
#   to point the gateway at — the one thing a support post needs.
#
# v2.3.0 (18-07-2026): Deep-review bug-fix batch (first-ever test suite, 46 tests).
# - CRITICAL: a blank numeric config field (httpPort / dataStaleTimeout /
#   batteryLowThreshold / updateInterval / ldsTankHeight) no longer crashes the
#   plugin at load — all coercions go through a guarded `_as_int` helper, and
#   validatePrefsConfigUi now also validates batteryLowThreshold + updateInterval.
# - HIGH: battery_to_percent now decodes THREE encodings by field name — the
#   0-5 LEVEL sensors (pm25batt*, leakbatt*, co2_batt, wh57batt) were read as a
#   binary flag, so a DEAD sensor (raw 0) reported 100% and never raised a low
#   alert.  Added the WS80/WS90/WH68 multi-cell voltage span (~2.3-3.3V).
# - HIGH: the raw HTTP reader now honours Content-Length (a POST body split
#   across TCP packets was truncated), with an accepted-socket timeout and a
#   256KB request cap.
# - MEDIUM: each per-sensor updater is now dispatched in isolation, so a raise
#   in one sensor no longer drops every later sensor in the same push; soil +
#   WH52 channel loops widened to 16; rain/lightning battery no longer wrapped
#   in an unguarded int(); ldsTankHeight division extracted to a guarded
#   lds_percent() helper; batteryLowThreshold config text corrected to percent
#   (default raised 1 -> 20).
#
# v2.2.6 (15-06-2026): Outdoor Sensor gains two computed states — `feelsLike`
# (apparent temperature) and `heatIndex` — alongside the existing dew point /
# VPD.  No extra hardware: derived from outdoor temp + humidity, with wind
# speed folded in for wind chill when cold.  Uses the NWS heat-index (Rothfusz)
# and wind-chill formulae; feels-like switches between them at 80degF / 50degF
# and reports the plain air temperature in the comfortable band between.
#
# v2.2.2 (23-05-2026): Added plugin_utils.install_timestamp_filter() wiring so
# self.logger.* calls also get the [HH:MM:SS.mmm] prefix (previously only the
# module-level log() helper honoured the toggle). The existing
# "Toggle Timestamp Logging" menu now flips BOTH the global flag and the new
# filter in sync. Matches Device Activity Monitor convention.
#
# v2.2.1 (22-05-2026):
# - PASSKEY now loads from IndigoSecrets.ECOWITT_PASSKEY first, with the
#   PluginConfig `expectedPasskey` field as fallback.  Keeps the gateway
#   identifier out of the plugin database (one master file, shared across
#   plugins) per the standard secrets policy.
#
# v2.2.0 (22-05-2026):
# - New Main Gateway states `connectionStatus` (Live / Stale / Offline) and
#   `lastUpdateAgeSec` — give a queryable, trigger-friendly view of gateway
#   health rather than relying on the boolean deviceOnline alone.  The Main
#   device's UiDisplayStateId now shows connectionStatus.
# - Optional PASSKEY routing: set `expectedPasskey` in Plugin Preferences to
#   accept pushes from only that gateway.  Useful if another Ecowitt device on
#   the LAN starts uploading to this server unexpectedly.  Blank = accept any.
# - Stale-check (still runs every 60 s) now also writes connectionStatus =
#   "Stale" / "Live" on every tick, so the Main device always reflects the
#   current freshness of the feed.
# - Info.plist ServerApiVersion bumped 3.0 -> 3.4 to align with Indigo 2025.2.
#
# v2.1.1 (13-05-2026):
# - Bundle plugin_utils.py inside the plugin (was missing — banner was falling
#   back to a one-liner because the import was looking in the wrong directory).
# - Fix sys.path.insert: use os.getcwd() (the plugin's own Server Plugin/ folder)
#   instead of the shared IndigoSecrets directory. This plugin uses no secrets
#   so only the bundle-local path is needed.
# - Add showPluginInfo menu item + callback that re-runs the startup banner
#   (per global CLAUDE.md standard pattern).
# - showPluginStatus: drop hardcoded "2.0.0" string, use self.pluginVersion.
#
# v2.1.0 (10-05-2026):
# - CRITICAL fix: rename custom state `batteryLevel` -> `battery` (Integer).
#   `batteryLevel` collided with Indigo's reserved native device property and
#   silently routed every battery write to the wrong slot, so the Custom
#   States panel never showed a battery percentage and the device list showed
#   0% / 1% (raw 0/1 binary flags from wh65batt etc).
# - New helper `battery_to_percent` correctly maps Ecowitt's two battery
#   encodings to a 0-100 integer:
#     * binary flag (0 = OK, 1 = Low) -> 100% / 0%
#     * voltage (e.g. 1.5V) -> linear interpolation between 1.2V and 1.6V
#   `is_low` and the Pushover low-battery alert are now driven by the
#   normalised percentage, not the raw payload value (the previous threshold
#   comparison treated voltage 1.5V as "below 20%" and triggered constant
#   low-battery alerts on healthy soil/leak/PM2.5 sensors).
# - Capture all Ecowitt payload fields as dynamic states on the Main Gateway
#   device.  Anything sent by the gateway that isn't already mapped to a
#   typed sub-device (Outdoor, Indoor, Wind, Rain, Solar, Soil, PM2.5, etc.)
#   appears here with a sanitised camelCase name.  See _capture_raw_fields().
# - Plugin version is now read dynamically from Info.plist (self.pluginVersion);
#   no separate Python constant.

import indigo
import math
import os as _os
import sys as _sys
import threading
import socket
from datetime import datetime, timezone
from urllib.parse import unquote

_sys.path.insert(0, _os.getcwd())
try:
    from plugin_utils import log_startup_banner
except ImportError:
    log_startup_banner = None
try:
    from plugin_utils import install_timestamp_filter
except ImportError:
    install_timestamp_filter = None

# Master secrets file — shared across all CliveS plugins. Optional: if absent
# or the key is missing, the plugin falls back to PluginConfig (expectedPasskey).
_sys.path.insert(0, "/Library/Application Support/Perceptive Automation")
try:
    from IndigoSecrets import ECOWITT_PASSKEY as _SECRETS_ECOWITT_PASSKEY
except ImportError:
    _SECRETS_ECOWITT_PASSKEY = ""

# ==============================================================================
# CONSTANTS
# ==============================================================================
HTTP_PORT        = 8088
LISTEN_ADDRESS   = "0.0.0.0"
UPDATE_FOLDER_ID = 0

# Accepted-socket read timeout (seconds) and a hard cap on request size so a
# stalled or oversized push can never wedge a handler thread or exhaust memory.
HTTP_CLIENT_TIMEOUT    = 10
HTTP_MAX_REQUEST_BYTES = 256 * 1024

# One upload is processed at a time, and Refresh All Devices waits its turn, or
# it could write an old reading over a newer one. Neither waits for ever: the
# work inside the lock calls Indigo, which may itself be waiting on this plugin.
UPLOAD_LOCK_WAIT       = 10     # seconds; then the upload goes ahead without it
REFRESH_LOCK_WAIT      = 3      # seconds; then the refresh is not done

# A gateway that gives up on one upload part-way through (connection reset,
# broken pipe, read timeout) is not a fault: the next upload arrives about
# eight seconds later. Seen at ~03:01 on 06-Sep and 17-Sep-2026. These log at
# WARNING so Log_Error_Watch records them without paging. A gateway that has
# really gone quiet is caught by the Main Gateway's Stale / Offline status, so
# no consecutive-drop counter is needed here.
TRANSIENT_CLIENT_ERRORS = (ConnectionResetError, BrokenPipeError,
                           ConnectionAbortedError, TimeoutError)

DEVICE_TYPE_MAIN         = "ecowittMain"
DEVICE_TYPE_OUTDOOR      = "ecowittOutdoor"
DEVICE_TYPE_INDOOR       = "ecowittIndoor"
DEVICE_TYPE_WIND         = "ecowittWind"
DEVICE_TYPE_RAIN         = "ecowittRain"
DEVICE_TYPE_SOLAR        = "ecowittSolar"
DEVICE_TYPE_MULTICHANNEL = "ecowittMultiChannel"

# v2.5.6: states rewritten on every gateway upload (~8 s) that carry no history
# worth keeping. SQL Logger reads the comma-separated `sqlLoggerIgnoreStates`
# shared prop (case-insensitive) and skips these columns. Without it, a row went
# into SQL Logger's history for every upload even when no reading had changed:
# ~10,000 a day per sensor device and ~15,000 for the gateway, 1.6-2.5 million
# rows each since April, which made SQL Logger's daily prune hold its single DB
# lock long enough to drop other devices' history writes.
SQL_LOGGER_CHURN_STATES      = ("lastUpdate",)
SQL_LOGGER_CHURN_STATES_MAIN = ("lastUpdate", "runtime", "lastUpdateAgeSec")


def merge_sql_logger_ignore(existing, extra):
    """Return the new sqlLoggerIgnoreStates value, or None when nothing changes.

    Keeps every entry the user already listed, in their order, and appends the
    missing churn states. "*" (ignore the whole device) is left as it is.
    """
    current = [t.strip() for t in str(existing or "").split(",") if t.strip()]
    if len(current) == 1 and current[0] == "*":
        return None
    have = {t.lower() for t in current}
    missing = [t for t in extra if t.lower() not in have]
    if not missing:
        return None
    return ", ".join(current + missing)
DEVICE_TYPE_SOIL         = "ecowittSoil"
DEVICE_TYPE_PM25         = "ecowittPM25"
DEVICE_TYPE_LIGHTNING    = "ecowittLightning"
DEVICE_TYPE_LEAK         = "ecowittLeak"
DEVICE_TYPE_LDS          = "ecowittLDS"
DEVICE_TYPE_WH46         = "ecowittWH46"
DEVICE_TYPE_WH52         = "ecowittWH52"
DEVICE_TYPE_WN38         = "ecowittWN38"

WIND_CARDINALS = [
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"
]

# ==============================================================================
# MODULE-LEVEL STATE
# Controlled by menu toggle — persists for the lifetime of the plugin process.
# ==============================================================================
_TIMESTAMP_LOGGING = True


# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================
import logging


_LOG_LEVELS = {
    "DEBUG":   logging.DEBUG,
    "INFO":    logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR":   logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def _lvl(level):
    """Map a level NAME to a Python logging int.

    indigo.server.log(level=...) wants an int. A STRING is silently ignored
    and the line logs as plain Info, which hid every WARNING and ERROR raised
    through log() until this was corrected (21-07-2026).
    """
    if isinstance(level, int):
        return level
    return _LOG_LEVELS.get(str(level).upper(), logging.INFO)


def log(message, level="INFO"):
    """Custom log with optional [HH:MM:SS.mmm] timestamp prefix."""
    if _TIMESTAMP_LOGGING:
        indigo.server.log(f"[{datetime.now().strftime('%H:%M:%S.%f')[:-3]}] {message}", level=_lvl(level))
    else:
        indigo.server.log(message, level=_lvl(level))


# The gateway works out solar radiation by dividing its light sensor's lux
# reading by 126.7, Ecowitt's own sunlight factor, so multiplying by it gives
# the lux the sensor measured. It is an approximation for sunlight, which is
# all this sensor sees.
LUX_PER_WM2 = 126.7


def lux_from_solar(solar_wm2):
    """Lux, as a whole number, from the gateway's solar radiation in W/m2.
    None for a missing or unreadable value, never a guess."""
    try:
        wm2 = float(solar_wm2)
    except (TypeError, ValueError):
        return None
    if wm2 < 0:
        return None
    return int(round(wm2 * LUX_PER_WM2))


def round_value(value, decimal_places=1):
    """Round a numeric value to specified decimal places, return as string."""
    try:
        return str(round(float(value), decimal_places))
    except Exception:
        return str(value)


def _as_int(value, default):
    """Coerce a config value to int, returning default on blank/non-numeric input.

    After a config dialog SAVE, Indigo re-serialises textfield values as strings,
    and a cleared field is an EMPTY string (not an absent key) — so int("") would
    raise ValueError on the __init__ hot path and stop the plugin loading. This
    guards every numeric-pref coercion so a blank field can never brick the load.
    """
    try:
        return int(str(value).strip())
    except (ValueError, TypeError, AttributeError):
        return default


def convert_temperature(fahrenheit, target_unit="C", decimal_places=1):
    """Convert Fahrenheit to C or F, return as string."""
    try:
        temp_f = float(fahrenheit)
        if target_unit == "F":
            return round_value(temp_f, decimal_places)
        return round_value((temp_f - 32.0) * 5.0 / 9.0, decimal_places)
    except Exception:
        return "0.0"


def convert_wind_speed(mph, target_unit="kmh", decimal_places=1):
    """Convert mph to selected wind unit, return as string."""
    try:
        speed_mph = float(mph)
        if target_unit == "mph":
            return round_value(speed_mph, decimal_places)
        elif target_unit == "kmh":
            return round_value(speed_mph * 1.60934, decimal_places)
        elif target_unit == "ms":
            return round_value(speed_mph * 0.44704, decimal_places)
        elif target_unit == "kts":
            return round_value(speed_mph * 0.868976, decimal_places)
        return round_value(speed_mph, decimal_places)
    except Exception:
        return "0.0"


def convert_pressure(inhg, target_unit="hPa", decimal_places=1):
    """Convert inHg to selected pressure unit, return as string."""
    try:
        p = float(inhg)
        if target_unit == "inHg":
            return round_value(p, decimal_places)
        elif target_unit in ("hPa", "mb"):
            return round_value(p * 33.8639, decimal_places)
        elif target_unit == "mmHg":
            return round_value(p * 25.4, decimal_places)
        return round_value(p, decimal_places)
    except Exception:
        return "0.0"


def convert_rain(inches, target_unit="mm", decimal_places=1):
    """Convert inches to mm or leave as inches, return as string.

    Inches keep at least three decimals: a tenth of an inch is 2.54 mm, so
    light rain would read as none.
    """
    try:
        rain_in = float(inches)
        if target_unit == "in":
            return round_value(rain_in, max(decimal_places, 3))
        return round_value(rain_in * 25.4, decimal_places)
    except Exception:
        return "0.0"


def convert_distance(km, target_unit="km", decimal_places=1):
    """Convert km to miles or leave as km, return as string."""
    try:
        d = float(km)
        if target_unit == "mi":
            return round_value(d * 0.621371, decimal_places)
        return round_value(d, decimal_places)
    except Exception:
        return "0.0"


def get_unit_suffix(unit_type, target_unit):
    """Return display suffix string for a given unit type and target unit."""
    suffixes = {
        'temperature': {'C': 'degC',  'F': 'degF'},
        'wind':        {'mph': 'mph', 'kmh': 'km/h', 'ms': 'm/s', 'kts': 'kts'},
        'pressure':    {'inHg': 'inHg', 'hPa': 'hPa', 'mb': 'mb', 'mmHg': 'mmHg'},
        'rain':        {'in': 'in',   'mm': 'mm'},
        'distance':    {'km': 'km',   'mi': 'mi'}
    }
    return suffixes.get(unit_type, {}).get(target_unit, target_unit)


def get_wind_cardinal(degrees):
    """Convert 0-360 degrees to 16-point compass cardinal string."""
    try:
        idx = int((float(degrees) + 11.25) / 22.5) % 16
        return WIND_CARDINALS[idx]
    except Exception:
        return "N/A"


def calculate_vpd(temp_c, humidity_pct):
    """
    Calculate Vapour Pressure Deficit (kPa) from temperature (degC) and humidity (%).
    Uses Magnus/Tetens formula. Returns string to 2 decimal places.
    """
    try:
        t   = float(temp_c)
        rh  = float(humidity_pct)
        svp = 0.6108 * math.exp(17.27 * t / (t + 237.3))
        vpd = svp * (1.0 - rh / 100.0)
        return str(round(max(0.0, vpd), 2))
    except Exception:
        return "0.0"


def calculate_dew_point_c(temp_c, humidity_pct):
    """Dew point in degC from temperature (degC) and humidity (%), or None.

    The Magnus formula with the Sonntag coefficients, good to about 0.35 degC
    across the range a garden ever sees.

    This is computed rather than read because THIS STATION DOES NOT SEND IT.
    The plugin has always published `dewPoint` from a `dewptf` payload field,
    which is a Wunderground-protocol name; a gateway posting in the Ecowitt
    protocol (here an HP2561AE running EasyWeatherPro V5.2.7) never sends it,
    so the branch could not fire and the state sat at the 0.0 a freshly
    created Number state is born with. That reads as a plausible measurement
    rather than as missing data — 0.0 degC against 13.2 degC and 91% — which
    is why it went unnoticed for so long. Any station that does send `dewptf`
    still wins: this is the fallback, not the replacement.

    Returns None rather than a number when the inputs cannot support one. A
    humidity of zero has no dew point, and log(0) is not a temperature.
    """
    try:
        t = float(temp_c)
        rh = float(humidity_pct)
    except (TypeError, ValueError):
        return None
    if rh <= 0.0 or rh > 100.0:
        return None
    b, c = 17.62, 243.12
    gamma = math.log(rh / 100.0) + (b * t) / (c + t)
    if gamma >= b:                      # would divide by zero or flip sign
        return None
    return (c * gamma) / (b - gamma)


def calculate_heat_index(temp_f, humidity_pct):
    """Heat index ('feels like' when warm) in degF from temp (degF) and humidity (%).

    NWS method: the simple Steadman formula is tried first, and only when it
    averages >= 80 degF is the full Rothfusz regression (with the low- and
    high-humidity corrections) applied.  Below ~80 degF the result tracks the
    air temperature closely, which is the expected behaviour.  Returns a float
    in degF, or None on bad input.
    """
    try:
        t  = float(temp_f)
        rh = float(humidity_pct)
        hi = 0.5 * (t + 61.0 + ((t - 68.0) * 1.2) + (rh * 0.094))
        if (hi + t) / 2.0 >= 80.0:
            hi = (-42.379 + 2.04901523 * t + 10.14333127 * rh
                  - 0.22475541 * t * rh - 0.00683783 * t * t
                  - 0.05481717 * rh * rh + 0.00122874 * t * t * rh
                  + 0.00085282 * t * rh * rh - 0.00000199 * t * t * rh * rh)
            if rh < 13.0 and 80.0 <= t <= 112.0:
                hi -= ((13.0 - rh) / 4.0) * math.sqrt((17.0 - abs(t - 95.0)) / 17.0)
            elif rh > 85.0 and 80.0 <= t <= 87.0:
                hi += ((rh - 85.0) / 10.0) * ((87.0 - t) / 5.0)
        return hi
    except Exception:
        return None


def calculate_wind_chill(temp_f, wind_mph):
    """Wind chill ('feels like' when cold) in degF from temp (degF) and wind (mph).

    NWS formula.  Wind chill is only defined for wind above 3 mph; at or below
    that the air temperature is returned unchanged.  Returns a float in degF,
    or None on bad input.
    """
    try:
        t = float(temp_f)
        v = float(wind_mph)
        if v <= 3.0:
            return t
        v16 = v ** 0.16
        return 35.74 + 0.6215 * t - 35.75 * v16 + 0.4275 * t * v16
    except Exception:
        return None


def calculate_feels_like(temp_f, humidity_pct, wind_mph):
    """Apparent ('feels like') temperature in degF.

    Heat index is used at or above 80 degF, wind chill at or below 50 degF, and
    the plain air temperature in the comfortable band between.  Mirrors the NWS
    apparent-temperature convention.  Returns a float in degF, or None on bad
    input.
    """
    try:
        t = float(temp_f)
    except (TypeError, ValueError):
        return None
    if t >= 80.0:
        return calculate_heat_index(t, humidity_pct)
    if t <= 50.0:
        return calculate_wind_chill(t, wind_mph)
    return t


# 0-5 LEVEL battery sensors (0 = dead -> 0%, 5 = full -> 100%). These share the
# raw 0/1 range with binary flags but mean the OPPOSITE at 0, so they MUST be
# matched by field name — a raw 0 here is a FLAT battery, not "OK".
_BATT_LEVEL_FIELDS = ("pm25batt", "leakbatt", "co2_batt", "wh57batt")

# Multi-cell VOLTAGE array sensors whose span is ~2.3V (empty) to 3.3V (full),
# not the 1.2-1.6V single-cell span used by soil/leaf probes.
# 2.7.1: wh85batt is the WS85's name in the upload (aioecowitt), and ldsbatt /
# ldsbatt1-4 belong here too: the LDS01 runs on a pack of eight AA cells
# (Ecowitt's LDS01 manual, section 1.5.1) and reports about 3.16-3.18 V when
# fresh (home-assistant/core issue 137212). Decoded as a single cell it read
# 100% all the way down to 1.6 V, so a flat pack never raised an alert.
_BATT_VOLTAGE_HI_FIELDS = ("wh80batt", "ws80batt", "wh90batt", "ws90batt", "wh85batt",
                           "ws85batt", "wh68batt", "ldsbatt")


# ------------------------------------------------------------------------------
# UPLOAD FIELD NAMES (2.7.1)
# ------------------------------------------------------------------------------
# Each reading below can arrive under more than one name, and every name in a
# tuple is accepted. The FIRST name is the one gateways are known to send in
# the Ecowitt "Customized" upload; the later ones are the names this plugin
# has read since 2.0.0, which no source found on 07-Dec-2026 shows a gateway
# sending, but which are kept so that nothing that works today stops working.
#
# Where the first names come from (all read 07-Dec-2026):
#   * PM2.5 pm25_ch{n} / pm25_avg_24h_ch{n}: captured uploads in ecowitt2mqtt's
#     tests (GW2000A_V2.1.4 and an HP2550 Pro on EasyWeatherV1.5.9), the
#     weewx-interceptor Ecowitt parser, and aioecowitt's field map.
#   * Leak leak_ch{n}: a captured GW2000A_V2.1.4 upload in ecowitt2mqtt's tests,
#     aioecowitt, and the Ecowitt Weather Station Indigo plugin.
#   * WH52 soil_ec{n}, soil_ec_hum{n}, soil_ec_temp{n} (degF), soil_ec_batt{n}:
#     a real GW2000B_V1.6.0 upload posted on aioecowitt pull request 337, and
#     aioecowitt's field map. A WH52 on these names sends no soilmoisture{n}.
#   * LDS01 air_ch{n}, depth_ch{n}, thi_ch{n}, ldsbatt{n}, channels 1-4: real
#     upload values in home-assistant/core issue 137212, aioecowitt, and
#     Ecowitt's own local API library (wittiot), which names the third
#     "Total Height". Air is the gap from the sensor down to the surface;
#     Depth is Total Height minus Air (Ecowitt's LDS01 manual, section 5).
#   * WH45/WH46 CO2 is "co2" (with co2_24h, pm25_24h_co2 and co2_batt);
#     "co2in" is the display console's own CO2 sensor (aioecowitt, and a
#     captured GW2000A upload in ecowitt2mqtt).
#   * WS90 and WS85 batteries are wh90batt and wh85batt (ecowitt2mqtt captures
#     from GW2000A and GW3000A, and aioecowitt).
PM25_FIELDS      = ("pm25_ch{n}", "pm25_{n}")
PM25_AVG_FIELDS  = ("pm25_avg_24h_ch{n}", "pm25_24h_{n}")
LEAK_FIELDS      = ("leak_ch{n}", "leak{n}")

# A WH52 arrives in one of two sets of names, told apart by its EC field. The
# moisture, temperature and battery are read from the SAME set as the EC: on
# the current names a WH51 on the same channel number sends soilmoisture{n},
# and that must not be mistaken for the WH52's moisture.
WH52_FIELD_SETS = (
    {"ec": "soil_ec{n}", "moisture": "soil_ec_hum{n}",
     "temp_f": "soil_ec_temp{n}", "batt": "soil_ec_batt{n}"},
    {"ec": "soilec{n}",  "moisture": "soilmoisture{n}",
     "temp_f": "soiltemp{n}f",   "batt": "soilbatt{n}"},
)

WIND_BATTERY_FIELDS = ("wh80batt", "wh90batt", "ws90batt", "wh85batt", "ws85batt", "wh68batt")
WH46_CO2_FIELDS     = ("co2", "co2in")

# A gateway with more than one wind array paired sends every array's battery,
# so the first name in WIND_BATTERY_FIELDS is not always the array the Wind
# device shows. A WS90 also sends ws90cap_volt and ws90_ver, and a WS85 sends
# ws85cap_volt and ws85_ver (ecowitt2mqtt's GW2000A and GW3000A captures, and
# aioecowitt), so when those are present the array's own battery is read first.
WIND_ARRAY_MARKERS = (
    (("ws90cap_volt", "ws90_ver"), ("wh90batt", "ws90batt")),
    (("ws85cap_volt", "ws85_ver"), ("wh85batt", "ws85batt")),
)

# The WH65 (and WH24) outdoor array is one unit: thermo-hygrometer, wind and
# rain gauge on one battery, reported once as wh65batt. Before 2.7.1 only the
# Outdoor device read it, so the Wind and Rain devices showed battery 0.
ARRAY_BATTERY_FIELD = "wh65batt"

LDS_CHANNELS          = 4
LDS_LEGACY_DIST_FIELDS = ("ldsdistance", "distance", "lds_distance")

# Device types whose sensors this house does not own, so every reading they show
# is built from the documents and other people's captured uploads, not proven
# on real hardware. A new device of one of these types logs one line asking
# for a report.
UNPROVEN_DEVICE_TYPES = ("ecowittPM25", "ecowittLeak", "ecowittLDS",
                         "ecowittWH46", "ecowittWH52", "ecowittSoil",
                         "ecowittMultiChannel", "ecowittLightning", "ecowittWN38")

# The Wind device is proven here on the HP2561's WH65 array; the WS80, WS90,
# WS85 and WH68 arrays that report their own battery are not.
UNPROVEN_WIND_BATTERY_FIELDS = WIND_BATTERY_FIELDS

# Likewise the Rain and Outdoor devices are proven on the WH65 array only. A
# separate WH40 rain gauge reports wh40batt, and a separate WH32 / WH26 outdoor
# sensor reports wh26batt (aioecowitt; wh32batt is also accepted as a marker).
# An upload carrying one of these, and not the WH65's wh65batt, is fed by
# hardware this house does not have.
UNPROVEN_RAIN_MARKERS    = ("wh40batt",)
UNPROVEN_OUTDOOR_MARKERS = ("wh26batt", "wh32batt")


def fed_by_unproven(data, markers):
    """True when the upload shows hardware named by `markers` and no WH65 array."""
    return ARRAY_BATTERY_FIELD not in data and any(m in data for m in markers)


def wind_battery_field(data):
    """The battery field that belongs to the wind array this upload reports.

    Returns (key, raw) or (None, None). A WS90 or WS85 named by its own extra
    fields wins; otherwise the WIND_BATTERY_FIELDS order; otherwise the WH65
    array's shared wh65batt.
    """
    for markers, names in WIND_ARRAY_MARKERS:
        if any(m in data for m in markers):
            key, raw = first_field(data, names)
            if key is not None:
                return key, raw
    key, raw = first_field(data, WIND_BATTERY_FIELDS)
    if key is not None:
        return key, raw
    return first_field(data, (ARRAY_BATTERY_FIELD,))


def lds_battery_percent(raw, field_name):
    """LDS01 battery as a percentage, or None when the value cannot be trusted.

    The LDS01 reports its eight-AA pack in volts, about 3.2 V fresh (see
    _BATT_VOLTAGE_HI_FIELDS), and 2.3 V reads 0%. No source shows it sending
    anything else, and a value under 2.0 V cannot be that pack, so it is
    unknown, as is a value that is not a number: no battery is written and no
    alert sent on a figure that is not the pack's voltage. (Reading 0 and 1 as
    a good/low flag was considered and dropped: no source shows the LDS01
    sending one.)
    """
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return None
    if v < 2.0:
        return None
    return battery_to_percent(v, field_name)


def channel_field(data, names, n):
    """The first of `names` (each with {n} for the channel) present in `data`
    with a real value. Returns (field_name, value), or (None, None)."""
    for pattern in names:
        key = pattern.format(n=n)
        val = data.get(key)
        if val is not None and val != "":
            return key, val
    return None, None


def first_field(data, names):
    """channel_field for fields with no channel number."""
    return channel_field(data, names, 0)


def lds_reading(air_mm, depth_mm, total_mm, configured_height_mm):
    """Work out one LDS channel's figures.

    The gateway sends Air (sensor to surface) and, once a Total Height has been
    set in the Ecowitt app, Depth and Total Height as well. When it sends a
    Total Height above zero with a Depth, those are the sensor's own figures and
    are used as they are. Otherwise the plugin's Tank Height setting is used
    with Air, as it always has been.

    Returns (distance_mm, water_mm, water_pct, tank_mm), or None when there is
    nothing usable. Any value may be None or a string from the upload.
    """
    def _num(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    air, depth, total = _num(air_mm), _num(depth_mm), _num(total_mm)
    if total is not None and total > 0 and depth is None and air is not None:
        depth = max(0.0, total - air)
    if total is not None and total > 0 and depth is not None:
        tank  = total
        water = max(0.0, min(tank, depth))
        dist  = air if air is not None else max(0.0, tank - depth)
        pct   = water / tank * 100.0
        return dist, water, pct, tank

    tank = _num(configured_height_mm)
    if tank is None:
        return None
    if air is None:
        if depth is None:
            return None
        air = max(0.0, tank - depth)
    water = max(0.0, tank - air)
    return air, water, lds_percent(air, tank), tank


def battery_to_percent(raw_value, field_name=""):
    """Normalise an Ecowitt battery payload field into a 0-100 percentage.

    Ecowitt uses THREE encodings and the field NAME is required to decode them,
    because the same raw number means opposite things:
      * 0-5 LEVEL (pm25batt*, leakbatt*, co2_batt, wh57batt): 0 = dead -> 0%,
        5 = full -> 100%. A raw 0 here is a FLAT battery, NOT "OK" — decoding it
        as binary reported a dead sensor as 100% and never fired the low alert.
      * Binary flag (0 = OK -> 100%, 1 = Low -> 0%): the WH65/WH26/WH25/WH40
        family single-bit fields.
      * Voltage in volts: single-cell soil/leaf probes span ~1.2-1.6V; the
        WS80/WS90/WS85/WH68 array sensors and the LDS01's eight-AA pack span
        ~2.3-3.3V (matched by name).

    `field_name` is the raw Ecowitt key so the encoding can be chosen; it
    defaults to "" (legacy binary-or-single-cell-voltage guess).  Returns a
    0-100 integer percentage.
    """
    try:
        v = float(raw_value)
    except (TypeError, ValueError):
        return 0

    name = (field_name or "").lower()

    # 0-5 LEVEL sensors — decode by name (raw 0 = dead here, not "OK").
    if any(name.startswith(p) for p in _BATT_LEVEL_FIELDS):
        level = max(0.0, min(5.0, v))
        return int(round(level / 5.0 * 100.0))

    # Multi-cell voltage array sensors (~2.3V empty, 3.3V full).
    if any(name.startswith(p) for p in _BATT_VOLTAGE_HI_FIELDS):
        pct = (v - 2.3) / 1.0 * 100.0
        return max(0, min(100, int(round(pct))))

    # Binary flag: 0 = OK -> 100%, 1 = Low -> 0%.
    if v <= 1.0:
        return 100 if v == 0 else 0

    # Single-cell voltage (soil/leaf): 1.2V dead, 1.6V full.
    pct = (v - 1.2) / 0.4 * 100.0
    return max(0, min(100, int(round(pct))))


def gateway_local_time(dateutc, fallback):
    """The gateway's OWN reported instant, rendered as local wall-clock time.

    Two things are wrong with using `dateutc` raw, and the Main Gateway device
    was the only one doing it while every other device stamps datetime.now():

      * it is URL-encoded, so it arrives as "2026-09-13+08:04:35" — that `+` is
        an encoded space, and it was being displayed literally;
      * it is, as the field name says, UTC. Shown unconverted it put the gateway
        an hour behind its five siblings for the eight months of BST, which
        reads as the gateway having stopped reporting.

    `.astimezone()` with no argument converts to the host's local zone, so this
    needs no timezone database and cannot fall back to a silently wrong UTC.

    An absent or unparseable value returns the fallback: a timestamp we cannot
    read is no reason to show nothing at all.
    """
    # A fast path, not the only net: an absent value would also fail the parse
    # below and reach the same fallback, so a mutation removing this line does
    # not change the answer (proven by the sweep on 13-09-2026). Kept because
    # "no value is normal" is worth saying out loud rather than discovering via
    # an exception.
    if not dateutc:
        return fallback
    try:
        text = str(dateutc).replace("+", " ").strip()
        stamp = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return fallback
    return stamp.replace(tzinfo=timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")


def lds_percent(dist_mm, tank_h):
    """Water-level fill percentage for a laser distance sensor.

    `dist_mm` is the measured gap from the sensor down to the water surface;
    `tank_h` is the configured full-tank height. Returns 0.0-100.0. A zero or
    negative tank height (blank/garbage config) yields 0.0 rather than dividing
    by zero.
    """
    try:
        tank_h  = float(tank_h)
        dist_mm = float(dist_mm)
    except (TypeError, ValueError):
        return 0.0
    if tank_h <= 0:
        return 0.0
    water_mm = max(0.0, tank_h - dist_mm)
    return min(100.0, max(0.0, (water_mm / tank_h) * 100.0))


# ==============================================================================
# PLUGIN CLASS
# ==============================================================================
class Plugin(indigo.PluginBase):

    def __init__(self, pluginId, pluginDisplayName, pluginVersion, pluginPrefs):
        super().__init__(pluginId, pluginDisplayName, pluginVersion, pluginPrefs)
        global _TIMESTAMP_LOGGING

        # -- Server config
        self.indigo_server_ip   = pluginPrefs.get("indigoServerIP", "")
        self.http_port          = _as_int(pluginPrefs.get("httpPort"), HTTP_PORT)
        self.listen_address     = pluginPrefs.get("listenAddress", LISTEN_ADDRESS)

        # -- Unit preferences
        self.temperature_unit   = pluginPrefs.get("temperatureUnit", "C")
        self.wind_speed_unit    = pluginPrefs.get("windSpeedUnit", "kmh")
        self.pressure_unit      = pluginPrefs.get("pressureUnit", "hPa")
        self.rain_unit          = pluginPrefs.get("rainUnit", "mm")
        self.distance_unit      = pluginPrefs.get("distanceUnit", "km")

        # -- Device settings
        self.auto_create        = pluginPrefs.get("autoCreateDevices", True)
        self.device_folder      = _as_int(pluginPrefs.get("deviceFolder"), UPDATE_FOLDER_ID)
        self.device_prefix      = pluginPrefs.get("devicePrefix", "Ecowitt")
        self.include_station_id = pluginPrefs.get("includeStationInName", False)

        # -- Data processing
        self.stale_timeout      = _as_int(pluginPrefs.get("dataStaleTimeout"), 300)
        self.decimal_places     = _as_int(pluginPrefs.get("decimalPlaces"), 1)
        self.battery_threshold  = _as_int(pluginPrefs.get("batteryLowThreshold"), 20)
        self.update_interval    = _as_int(pluginPrefs.get("updateInterval"), 30)

        # -- Pushover battery alerts
        self.pushover_enabled   = pluginPrefs.get("enablePushover", False)
        self.pushover_device    = pluginPrefs.get("pushoverDevice", "")

        # -- PASSKEY routing (optional). Blank = accept pushes from any gateway.
        # Resolution: IndigoSecrets.ECOWITT_PASSKEY -> PluginConfig field -> blank.
        # Set to a specific PASSKEY value to drop pushes from any other gateway
        # that happens to be uploading to this server. Comparison is exact and
        # case-sensitive (Ecowitt PASSKEYs are uppercase MAC-derived hex).
        self.expected_passkey   = ((_SECRETS_ECOWITT_PASSKEY or "").strip()
                                   or (pluginPrefs.get("expectedPasskey", "") or "").strip())

        # -- LDS01 water level sensor
        self.lds_enabled        = pluginPrefs.get("enableLDS", False)
        self.lds_tank_height    = _as_int(pluginPrefs.get("ldsTankHeight"), 1000)

        # -- Logging options
        self.debug              = pluginPrefs.get("showDebugInfo", False)
        self.log_raw_data       = pluginPrefs.get("logRawData", False)
        self.log_device_updates = pluginPrefs.get("logDeviceUpdates", False)
        _TIMESTAMP_LOGGING      = pluginPrefs.get("enableTimestampLogging", True)
        self.timestamp_enabled  = _TIMESTAMP_LOGGING

        # Install logging filter so self.logger.* calls also get the prefix.
        # The module-level log() helper continues to honour _TIMESTAMP_LOGGING
        # directly; toggleTimestampLogging() keeps both in sync.
        if install_timestamp_filter:
            self._ts_filter = install_timestamp_filter(self, enabled=self.timestamp_enabled)
        else:
            self._ts_filter = None

        # -- Runtime state
        self.server_thread      = None
        self.server_socket      = None
        self.server_running     = False
        self.last_data          = {}         # Last full payload received
        self.last_data_time     = None       # datetime last_data was received
        self.device_list        = {}         # device_key -> indigo device id
        self.last_update_time   = {}         # device id -> datetime
        self.stale_warned       = {}         # device id -> bool (one-shot warning)
        self.battery_alerted    = {}         # device id -> bool (one-shot Pushover)
        self.leak_value_warned  = {}         # device id -> bool (one-shot warning)
        # When this plugin process started. A device that has sent nothing since
        # is measured from here by check_stale_devices, so a sensor that never
        # reports after a restart still turns offline once the timeout passes.
        self.started_at         = datetime.now()

        # -- Startup banner
        # Startup banner moved to showPluginInfo on demand (revised 25-May-2026 per Jay).


    # --------------------------------------------------------------------------
    # CONFIGURATION LOG
    # --------------------------------------------------------------------------
    def log_configuration(self):
        if self.debug:
            log("=== Ecowitt Plugin Configuration ===")
            log(f"  HTTP server:  {self.listen_address}:{self.http_port}")
            log(f"  Indigo IP:    {self.indigo_server_ip or 'Auto-detect'}")
            log(f"  Temperature:  {self.temperature_unit}")
            log(f"  Wind speed:   {self.wind_speed_unit}")
            log(f"  Pressure:     {self.pressure_unit}")
            log(f"  Rain:         {self.rain_unit}")
            log(f"  Distance:     {self.distance_unit}")
            log(f"  Auto-create:  {self.auto_create}")
            log(f"  Folder ID:    {self.device_folder}")
            log(f"  Prefix:       {self.device_prefix}")
            log(f"  Decimals:     {self.decimal_places}")
            log(f"  Stale limit:  {self.stale_timeout}s")
            log(f"  Pushover:     {'Enabled' if self.pushover_enabled else 'Disabled'}")
            if self.expected_passkey:
                src = "IndigoSecrets" if (_SECRETS_ECOWITT_PASSKEY or "").strip() else "PluginConfig"
                log(f"  PASSKEY:      {self.expected_passkey} (from {src})")
            else:
                log("  PASSKEY:      Any (no filter)")
            log(f"  LDS01:        {'Enabled' if self.lds_enabled else 'Disabled'}" +
                (f" (tank: {self.lds_tank_height}mm)" if self.lds_enabled else ""))
            log(f"  Timestamps:   {'Enabled' if _TIMESTAMP_LOGGING else 'Disabled'}")
            log("=====================================")


    def getFolderList(self, filter="", valuesDict=None, typeId="", targetId=0):
        """Return list of device folders for the deviceFolder preference dropdown."""
        folder_list = [("0", "- Root (No Folder) -")]
        for folder in indigo.devices.folders:
            folder_list.append((str(folder.id), folder.name))
        return folder_list


    # --------------------------------------------------------------------------
    # PLUGIN LIFECYCLE
    # --------------------------------------------------------------------------
    def startup(self):
        log("Ecowitt Plugin starting up")
        self.log_configuration()
        self.start_http_server()


    def shutdown(self):
        log("Ecowitt Plugin shutting down")
        self.stop_http_server()


    def runConcurrentThread(self):
        """Indigo-managed thread: runs stale device check every 60 seconds."""
        try:
            while True:
                self.sleep(60)
                self.check_stale_devices()
        except self.StopThread:
            pass


    # --------------------------------------------------------------------------
    # HTTP SERVER
    # --------------------------------------------------------------------------
    def start_http_server(self):
        try:
            self.server_running = True
            self.server_thread  = threading.Thread(
                target=self.http_server_loop, daemon=True
            )
            self.server_thread.start()

            server_ip = self.indigo_server_ip or self.get_server_ip()
            log(f"HTTP server started on {self.listen_address}:{self.http_port}")
            log(f"Gateway settings: IP={server_ip}  Port={self.http_port}  Path=/data/report/  Protocol=Ecowitt")
        except Exception as e:
            log(f"Error starting HTTP server: {e}", "ERROR")


    def get_server_ip(self):
        """Detect the local IP address of the Indigo server."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "[Your Indigo Server IP]"


    def stop_http_server(self):
        self.server_running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass
        if self.server_thread:
            self.server_thread.join(timeout=2)
        log("HTTP server stopped")


    def http_server_loop(self):
        """Main accept loop for the raw HTTP server socket."""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.listen_address, self.http_port))
            self.server_socket.listen(5)
            self.server_socket.settimeout(1.0)

            if self.debug:
                log(f"HTTP socket bound to {self.listen_address}:{self.http_port}")

            while self.server_running:
                try:
                    client_socket, client_address = self.server_socket.accept()
                    t = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, client_address),
                        daemon=True
                    )
                    t.start()
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.server_running:
                        log(f"Error accepting connection: {e}", "ERROR")

        except Exception as e:
            # A bind failure (e.g. the port is already in use) lands here. Clear
            # server_running so Show Plugin Info / status report the server as
            # STOPPED rather than falsely claiming it is running.
            self.server_running = False
            log(f"HTTP server fatal error: {e} — server is NOT running "
                f"(is port {self.http_port} already in use?)", "ERROR")
        finally:
            if self.server_socket:
                try:
                    self.server_socket.close()
                except Exception:
                    pass


    def handle_client(self, client_socket, client_address):
        """Handle one incoming HTTP connection from the gateway."""
        try:
            # Never block the handler thread forever on a stalled/half-open socket.
            client_socket.settimeout(HTTP_CLIENT_TIMEOUT)

            # Read the headers first, then keep reading until the full body
            # (per Content-Length) has arrived. The Ecowitt POST body is often
            # split across TCP packets, so stopping at the header terminator
            # truncated the payload and silently dropped fields.
            request_data = b""
            while b"\r\n\r\n" not in request_data:
                chunk = client_socket.recv(4096)
                if not chunk:
                    break
                request_data += chunk
                if len(request_data) > HTTP_MAX_REQUEST_BYTES:
                    log(f"Request from {client_address[0]} exceeded {HTTP_MAX_REQUEST_BYTES} bytes — dropping", "WARNING")
                    return

            header_end = request_data.find(b"\r\n\r\n")
            if header_end != -1:
                header_blob   = request_data[:header_end].decode('utf-8', errors='replace')
                content_length = 0
                for hline in header_blob.split('\r\n'):
                    if hline.lower().startswith("content-length:"):
                        content_length = _as_int(hline.split(':', 1)[1], 0)
                        break
                body_have = len(request_data) - (header_end + 4)
                while body_have < content_length:
                    chunk = client_socket.recv(4096)
                    if not chunk:
                        break
                    request_data += chunk
                    body_have += len(chunk)
                    if len(request_data) > HTTP_MAX_REQUEST_BYTES:
                        log(f"Request from {client_address[0]} exceeded {HTTP_MAX_REQUEST_BYTES} bytes — dropping", "WARNING")
                        return

            request_str   = request_data.decode('utf-8', errors='replace')
            request_lines = request_str.split('\r\n')

            if self.debug:
                log(f"Request from {client_address[0]}")
            if self.log_raw_data:
                log(f"Raw request:\n{request_str}")

            if request_lines and request_lines[0].startswith("POST"):
                body_start = request_str.find("\r\n\r\n")
                if body_start != -1:
                    body        = request_str[body_start + 4:]
                    parsed_data = self.parse_post_data(body)
                    if parsed_data:
                        if self.log_raw_data:
                            log(f"Parsed fields: {parsed_data}")
                        self.process_weather_data(parsed_data)

            client_socket.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK")

        except TRANSIENT_CLIENT_ERRORS as e:
            # socket.timeout is TimeoutError from Python 3.10 on.
            log(f"The weather station at {client_address[0]} dropped one upload "
                f"part-way through ({e}). Nothing is lost for long: the next one "
                f"normally arrives within a few seconds.", "WARNING")
        except Exception as e:
            log(f"Error handling client: {e}", "ERROR")
        finally:
            client_socket.close()


    def parse_post_data(self, body):
        """Parse URL-encoded POST body from Ecowitt gateway into a dict."""
        try:
            params = {}
            for pair in body.strip().split('&'):
                if '=' in pair:
                    key, value      = pair.split('=', 1)
                    params[unquote(key)] = unquote(value)
            if self.debug:
                log(f"Parsed {len(params)} fields from gateway payload")
            return params
        except Exception as e:
            log(f"Error parsing POST data: {e}", "ERROR")
            return None


    # --------------------------------------------------------------------------
    # RECEIPT TIME
    # --------------------------------------------------------------------------
    # Refresh All Devices puts the last upload through the updaters again. No
    # reading was received then, so the updaters ask here when their data came
    # in. Held per thread: a real upload arriving on the HTTP thread while the
    # menu item runs is still stamped with its own time.
    _replay = threading.local()
    _upload_lock = threading.RLock()

    def _replaying(self):
        return getattr(self._replay, "received", None) is not None

    def _receipt_time(self):
        """When the data now being processed was received."""
        return getattr(self._replay, "received", None) or datetime.now()

    def _receipt_is_fresh(self):
        """True for a real upload; for a replayed one, while it is within the
        stale timeout."""
        if not self._replaying():
            return True
        return int((datetime.now() - self._receipt_time()).total_seconds()) <= self.stale_timeout

    def _mark_received(self, dev):
        """Record when this device was last heard from. A replayed upload that
        is already stale does not re-arm the one-shot "no data" warning."""
        self.last_update_time[dev.id] = self._receipt_time()
        if self._receipt_is_fresh():
            self.stale_warned[dev.id] = False

    def _connection_status(self, age_s):
        """Live (fresh) -> Stale (past the timeout) -> Offline (no data for 3x
        the timeout, i.e. the feed has genuinely dropped)."""
        if age_s > self.stale_timeout * 3:
            return "Offline"
        if age_s > self.stale_timeout:
            return "Stale"
        return "Live"


    # --------------------------------------------------------------------------
    # WEATHER DATA PROCESSING — dispatch to per-sensor updaters
    # --------------------------------------------------------------------------
    def process_weather_data(self, data, received=None):
        """received is given only when an upload is read again (Refresh All
        Devices): the time it first came in."""
        locked = self._upload_lock.acquire(timeout=UPLOAD_LOCK_WAIT)
        if not locked:
            # A real reading is never thrown away for the sake of the order.
            log(f"The upload before this one has taken over {UPLOAD_LOCK_WAIT} seconds, "
                f"so this one is being read alongside it", "WARNING")
        try:
            self._process_upload(data, received)
        finally:
            if locked:
                self._upload_lock.release()

    def _process_upload(self, data, received):
        self._replay.received = received
        try:
            # PASSKEY routing: drop pushes from gateways other than the configured one
            if self.expected_passkey:
                incoming = str(data.get("PASSKEY", "")).strip()
                if incoming != self.expected_passkey:
                    if self.debug:
                        log(f"Rejected push from PASSKEY={incoming or '(missing)'} "
                            f"(expected {self.expected_passkey})", "WARNING")
                    return

            if received is None:
                self.last_data      = data
                self.last_data_time = datetime.now()

            if self.debug:
                log(f"Processing: station={data.get('stationtype', '?')} model={data.get('model', '?')}")

            # Each updater is dispatched in isolation: a raise in one sensor's
            # updater must NOT drop every later sensor for this push. Entries are
            # (name, condition, updater) — condition None = always run.
            updaters = [
                ("main",         True,                                          self.update_main_device),
                ("outdoor",      'tempf' in data or 'humidity' in data,         self.update_outdoor_device),
                ("indoor",       'tempinf' in data or 'humidityin' in data,     self.update_indoor_device),
                ("wind",         'windspeedmph' in data or 'winddir' in data,   self.update_wind_device),
                ("rain",         'rainratein' in data or 'dailyrainin' in data, self.update_rain_device),
                ("solar",        'solarradiation' in data or 'uv' in data,      self.update_solar_device),
                ("multichannel", True,                                          self.update_multichannel_devices),
                ("soil",         True,                                          self.update_soil_devices),
                ("pm25",         True,                                          self.update_pm25_devices),
                ("lightning",    'lightning_num' in data or 'lightning_time' in data, self.update_lightning_device),
                ("leak",         True,                                          self.update_leak_devices),
                ("lds",          self.lds_enabled,                              self.update_lds_device),
                # WH46 7-in-1 air quality (PM1 and PM4 distinguish from WH45)
                ("wh46",         'pm1_co2' in data or 'pm4_co2' in data,        self.update_wh46_device),
                ("wh52",         True,                                          self.update_wh52_devices),
                ("wn38",         True,                                          self.update_wn38_device),
            ]
            for name, condition, updater in updaters:
                if received is not None and self.last_data_time != received:
                    break        # a newer upload went past a refresh that had stalled
                if not condition:
                    continue
                try:
                    updater(data)
                except Exception as e:
                    log(f"Error updating {name} device(s): {e}", "ERROR")

        except Exception as e:
            log(f"Error processing weather data: {e}", "ERROR")
        finally:
            self._replay.received = None


    # --------------------------------------------------------------------------
    # DEVICE UPDATERS
    # --------------------------------------------------------------------------
    def update_main_device(self, data):
        try:
            dev = self.get_or_create_device("Main Gateway", DEVICE_TYPE_MAIN, "main")
            if not dev:
                return

            received = self._receipt_time()
            age_s    = int((datetime.now() - received).total_seconds())
            states = [
                {'key': 'stationType',      'value': str(data.get('stationtype', 'Unknown'))},
                {'key': 'model',            'value': str(data.get('model', 'Unknown'))},
                {'key': 'frequency',        'value': str(data.get('freq', 'Unknown'))},
                {'key': 'passkey',          'value': str(data.get('PASSKEY', 'Unknown'))},
                {'key': 'lastUpdate',       'value': gateway_local_time(data.get('dateutc'), received.strftime('%Y-%m-%d %H:%M:%S'))},
                {'key': 'runtime',          'value': str(data.get('runtime', '0'))},
                {'key': 'interval',         'value': str(data.get('interval', 'Unknown'))},
                {'key': 'deviceOnline',     'value': self._receipt_is_fresh()},
                {'key': 'connectionStatus', 'value': self._connection_status(age_s) if self._replaying() else "Live"},
                {'key': 'lastUpdateAgeSec', 'value': age_s}
            ]
            dev.updateStatesOnServer(states)
            self._mark_received(dev)

            # Catch-all: import every other payload field as a dynamic state on
            # the Main Gateway, so the Custom States panel surfaces ALL Ecowitt
            # data — including new fields added by future Ecowitt firmware
            # releases that this plugin doesn't yet know about.
            self._capture_raw_fields(dev, data)

        except Exception as e:
            log(f"Error updating main device: {e}", "ERROR")

    # ------------------------------------------------------------------
    # Dynamic-state catch-all (Main Gateway only)
    # ------------------------------------------------------------------
    # Ecowitt gateways send a moving target of fields depending on which
    # sensors are paired and the firmware version.  Hardcoding every key
    # in Devices.xml is a losing battle.  Instead, the plugin keeps a
    # per-device union of "fields seen so far" in pluginProps and exposes
    # every one as a dynamic Indigo state via getDeviceStateList().
    #
    # Three undocumented Indigo rules govern this (all caught the hard
    # way during Zigbee2MQTTBridge v1.7 development):
    #   1. State IDs must be camelCase ASCII (no underscores, despite
    #      XML allowing them).
    #   2. PluginProps keys cannot start with `_` (XML serialiser).
    #   3. PluginBase.getDeviceStateList returns a LIVE list reference;
    #      mutate a copy, never the original.
    # The helpers below honour all three.

    # Payload keys already handled by the curated typed-device updaters.
    # Anything in this set is NOT captured as a dynamic state — it is
    # surfaced on the typed sub-device with a friendly name and unit
    # conversion already applied.
    _MAIN_HANDLED_KEYS = {
        # Main device's own fields
        "stationtype", "model", "freq", "PASSKEY", "dateutc", "runtime",
        "interval",
        # Outdoor
        "tempf", "humidity", "dewptf",
        # Indoor
        "tempinf", "humidityin", "baromabsin", "baromrelin",
        # Wind
        "windspeedmph", "winddir", "windgustmph", "maxdailygust",
        "windspdmph_avg10m", "winddir_avg10m",
        # Rain
        "rainratein", "eventrainin", "hourlyrainin", "dailyrainin",
        "weeklyrainin", "monthlyrainin", "yearlyrainin", "totalrainin",
        # Solar / UV
        "solarradiation", "uv",
        # Lightning
        "lightning_num", "lightning_time", "lightning",
        # Battery flags handled per-typed-device
        "wh65batt", "wh25batt", "wh26batt", "wh40batt", "wh57batt",
        "wh68batt", "wh80batt", "wh90batt",
    }

    def _sanitise_state_key(self, key):
        """snake_case / mixed payload field name -> Indigo-safe camelCase ASCII.

        Indigo's XML serialiser rejects underscores, leading digits, leading
        underscores, and non-ASCII letters in state IDs.  We split on every
        non-alphanumeric and rebuild as camelCase.
        """
        if not key:
            return ""
        parts, cur = [], []
        for c in key:
            if c.isascii() and c.isalnum():
                cur.append(c)
            else:
                if cur:
                    parts.append("".join(cur))
                    cur = []
        if cur:
            parts.append("".join(cur))
        if not parts:
            return ""
        sk = parts[0][0].lower() + parts[0][1:] + "".join(p[:1].upper() + p[1:] for p in parts[1:])
        if not sk[0].isalpha():
            sk = "z" + sk[:1].upper() + sk[1:]
        # Avoid Indigo's reserved native property names
        if sk in ("batteryLevel", "brightnessLevel", "onOffState", "sensorValue"):
            sk = "ec" + sk[:1].upper() + sk[1:]
        return sk

    def _is_valid_state_id(self, key):
        if not key or not key[0].isascii() or not key[0].isalpha():
            return False
        return all(c.isascii() and c.isalnum() for c in key)

    def _capture_raw_fields(self, dev, data):
        """Persist any Ecowitt payload field not already handled as a dynamic state."""
        if not isinstance(data, dict):
            return
        seen_csv = dev.pluginProps.get("seenDynamicKeys", "")
        seen = set(s for s in seen_csv.split(",") if s and self._is_valid_state_id(s))

        # Phase 1: identify pending writes + new keys (no I/O yet)
        pending = []      # [(state_key, state_val), ...]
        new_keys = []
        for raw_key, raw_val in data.items():
            if raw_key in self._MAIN_HANDLED_KEYS:
                continue
            if raw_val is None or raw_val == "":
                continue
            state_key = self._sanitise_state_key(raw_key)
            if not state_key or not self._is_valid_state_id(state_key):
                continue
            # Coerce
            try:
                fv = float(raw_val)
                state_val = fv if "." in str(raw_val) else int(fv)
            except (TypeError, ValueError):
                state_val = str(raw_val)[:512]
            pending.append((state_key, state_val))
            if state_key not in seen:
                seen.add(state_key)
                new_keys.append(state_key)

        # Phase 2: declare new keys BEFORE writing them (avoids one-off
        # "state key not defined" errors on first encounter).
        if new_keys:
            try:
                new_props = dict(dev.pluginProps)
                new_props["seenDynamicKeys"] = ",".join(sorted(seen))
                dev.replacePluginPropsOnServer(new_props)
                indigo.devices[dev.id].stateListOrDisplayStateIdChanged()
                log(f"Main Gateway: imported {len(new_keys)} new field(s): {new_keys}")
            except Exception as e:
                log(f"Main Gateway: dynamic-state refresh failed; rolling back. err={e}; "
                    f"new_keys={new_keys}", "ERROR")
                try:
                    rollback = dict(dev.pluginProps)
                    rollback["seenDynamicKeys"] = seen_csv
                    dev.replacePluginPropsOnServer(rollback)
                except Exception:
                    pass
                return

        # Phase 3: write all values (state IDs are now declared)
        for state_key, state_val in pending:
            try:
                dev.updateStateOnServer(state_key, state_val)
            except Exception as e:
                if self.debug:
                    log(f"Main Gateway: dynamic state '{state_key}' write failed: {e}", "WARNING")

    def getDeviceStateList(self, dev):
        """Add dynamic states to the Main Gateway state list."""
        original = indigo.PluginBase.getDeviceStateList(self, dev)
        if original is None or dev.deviceTypeId != DEVICE_TYPE_MAIN:
            return original
        # IMPORTANT: original is a LIVE reference to the parser's internal
        # cache.  Working on a list() copy avoids permanent corruption.
        state_list = list(original)
        seen_csv = dev.pluginProps.get("seenDynamicKeys", "")
        if not seen_csv:
            return state_list
        existing = set()
        try:
            for s in state_list:
                k = s.get("Key") if hasattr(s, "get") else s["Key"]
                if k:
                    existing.add(k)
        except Exception:
            existing = set()
        for key in seen_csv.split(","):
            key = key.strip()
            if not key or key in existing or not self._is_valid_state_id(key):
                continue
            label = key[:1].upper() + key[1:]
            current = dev.states.get(key) if hasattr(dev, "states") else None
            try:
                if isinstance(current, bool):
                    state_list.append(self.getDeviceStateDictForBoolTrueFalseType(key, label, label))
                elif isinstance(current, (int, float)):
                    state_list.append(self.getDeviceStateDictForNumberType(key, label, label))
                else:
                    state_list.append(self.getDeviceStateDictForStringType(key, label, label))
                existing.add(key)
            except Exception:
                continue
        return state_list


    def update_outdoor_device(self, data):
        try:
            station_id = str(data.get('PASSKEY', ''))
            dev        = self.get_or_create_device(
                "Outdoor Sensor", DEVICE_TYPE_OUTDOOR, "outdoor", station_id,
                unproven=fed_by_unproven(data, UNPROVEN_OUTDOOR_MARKERS))
            if not dev:
                return

            states = []
            temp_c = None  # Keep Celsius for VPD regardless of display unit

            if 'tempf' in data:
                states.append({'key': 'temperature',     'value': convert_temperature(data['tempf'], self.temperature_unit, self.decimal_places)})
                states.append({'key': 'temperatureUnit', 'value': get_unit_suffix('temperature', self.temperature_unit)})
                temp_c = (float(data['tempf']) - 32.0) * 5.0 / 9.0

            if 'humidity' in data:
                states.append({'key': 'humidity', 'value': str(data['humidity'])})

            # Prefer the station's own figure; compute it when it is absent.
            # See calculate_dew_point_c — an Ecowitt-protocol gateway never
            # sends `dewptf`, so for most installs this is the computed path.
            if 'dewptf' in data:
                states.append({'key': 'dewPoint', 'value': convert_temperature(data['dewptf'], self.temperature_unit, self.decimal_places)})
            elif temp_c is not None and 'humidity' in data:
                dew_c = calculate_dew_point_c(temp_c, data['humidity'])
                if dew_c is not None:
                    # Back to degF so the one conversion+rounding path is shared.
                    states.append({'key': 'dewPoint',
                                   'value': convert_temperature(dew_c * 9.0 / 5.0 + 32.0,
                                                                self.temperature_unit,
                                                                self.decimal_places)})

            # VPD calculated from outdoor temp + humidity (no extra hardware)
            if temp_c is not None and 'humidity' in data:
                states.append({'key': 'vpd', 'value': calculate_vpd(temp_c, data['humidity'])})

            # Feels-like (apparent temperature) + heat index — computed, no extra
            # hardware.  Uses outdoor temp + humidity, plus wind speed when cold
            # (wind chill).  Reported in the configured temperature unit.
            if 'tempf' in data and 'humidity' in data:
                try:
                    wind_mph = float(data.get('windspeedmph', 0.0) or 0.0)
                except (TypeError, ValueError):
                    wind_mph = 0.0
                feels_f = calculate_feels_like(data['tempf'], data['humidity'], wind_mph)
                heat_f  = calculate_heat_index(data['tempf'], data['humidity'])
                if feels_f is not None:
                    states.append({'key': 'feelsLike', 'value': convert_temperature(feels_f, self.temperature_unit, self.decimal_places)})
                if heat_f is not None:
                    states.append({'key': 'heatIndex', 'value': convert_temperature(heat_f, self.temperature_unit, self.decimal_places)})

            # Battery — HP2561 may report wh65batt, wh25batt, or wh26batt
            for batt_key in ('wh65batt', 'wh25batt', 'wh26batt'):
                if batt_key in data:
                    batt_level = data[batt_key]  # binary 0/1, 0-5 level, or voltage — decoded by name
                    batt_pct   = battery_to_percent(batt_level, batt_key)
                    is_low     = batt_pct <= self.battery_threshold
                    states.append({'key': 'battery', 'value': batt_pct})
                    states.append({'key': 'batteryLow',   'value': is_low})
                    self.check_battery_alert(dev, "outdoor sensor", is_low)
                    break

            states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
            states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

            dev.updateStatesOnServer(states)
            self._mark_received(dev)

            if self.log_device_updates:
                log(f"Updated {dev.name} ({len(states)} states)")

        except Exception as e:
            log(f"Error updating outdoor device: {e}", "ERROR")


    def update_indoor_device(self, data):
        try:
            dev = self.get_or_create_device("Indoor Sensor", DEVICE_TYPE_INDOOR, "indoor")
            if not dev:
                return

            states = []

            if 'tempinf' in data:
                states.append({'key': 'temperature',     'value': convert_temperature(data['tempinf'], self.temperature_unit, self.decimal_places)})
                states.append({'key': 'temperatureUnit', 'value': get_unit_suffix('temperature', self.temperature_unit)})

            if 'humidityin' in data:
                states.append({'key': 'humidity', 'value': str(data['humidityin'])})

            if 'baromabsin' in data:
                states.append({'key': 'pressureAbsolute',     'value': convert_pressure(data['baromabsin'], self.pressure_unit, self.decimal_places)})
                states.append({'key': 'pressureAbsoluteUnit', 'value': get_unit_suffix('pressure', self.pressure_unit)})

            if 'baromrelin' in data:
                states.append({'key': 'pressureRelative',     'value': convert_pressure(data['baromrelin'], self.pressure_unit, self.decimal_places)})
                states.append({'key': 'pressureRelativeUnit', 'value': get_unit_suffix('pressure', self.pressure_unit)})

            states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
            states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

            dev.updateStatesOnServer(states)
            self._mark_received(dev)

            if self.log_device_updates:
                log(f"Updated {dev.name} ({len(states)} states)")

        except Exception as e:
            log(f"Error updating indoor device: {e}", "ERROR")


    def update_wind_device(self, data):
        try:
            station_id = str(data.get('PASSKEY', ''))
            batt_key, batt_raw = wind_battery_field(data)
            dev        = self.get_or_create_device(
                "Wind Sensor", DEVICE_TYPE_WIND, "wind", station_id,
                unproven=batt_key in UNPROVEN_WIND_BATTERY_FIELDS)
            if not dev:
                return

            states = []

            if 'windspeedmph' in data:
                states.append({'key': 'windSpeed',     'value': convert_wind_speed(data['windspeedmph'], self.wind_speed_unit, self.decimal_places)})
                states.append({'key': 'windSpeedUnit', 'value': get_unit_suffix('wind', self.wind_speed_unit)})

            if 'winddir' in data:
                states.append({'key': 'windDirection',         'value': str(data['winddir'])})
                states.append({'key': 'windDirectionCardinal', 'value': get_wind_cardinal(data['winddir'])})

            if 'windgustmph' in data:
                states.append({'key': 'windGust', 'value': convert_wind_speed(data['windgustmph'], self.wind_speed_unit, self.decimal_places)})

            if 'maxdailygust' in data:
                states.append({'key': 'maxDailyGust', 'value': convert_wind_speed(data['maxdailygust'], self.wind_speed_unit, self.decimal_places)})

            if 'windchillf' in data:
                states.append({'key': 'windChill', 'value': convert_temperature(data['windchillf'], self.temperature_unit, self.decimal_places)})

            # Battery — the WS80, WS90, WS85 and WH68 arrays report their own
            # (wh90batt / wh85batt; ws90batt / ws85batt are the names read
            # before 2.7.1, kept in case some firmware uses them), and a WH65
            # array shares one battery with the Outdoor and Rain devices.
            if batt_key is not None:
                batt_pct = battery_to_percent(batt_raw, batt_key)
                is_low   = batt_pct <= self.battery_threshold
                states.append({'key': 'battery', 'value': batt_pct})
                states.append({'key': 'batteryLow',   'value': is_low})
                # The shared wh65batt alerts once, through the Outdoor device.
                if batt_key != ARRAY_BATTERY_FIELD:
                    self.check_battery_alert(dev, "wind sensor", is_low)

            states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
            states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

            dev.updateStatesOnServer(states)
            self._mark_received(dev)

            if self.log_device_updates:
                log(f"Updated {dev.name} ({len(states)} states)")

        except Exception as e:
            log(f"Error updating wind device: {e}", "ERROR")


    def update_rain_device(self, data):
        try:
            dev = self.get_or_create_device(
                "Rain Sensor", DEVICE_TYPE_RAIN, "rain",
                unproven=fed_by_unproven(data, UNPROVEN_RAIN_MARKERS))
            if not dev:
                return

            states = []

            for field, state_key in (
                ('rainratein',    'rainRate'),
                ('eventrainin',   'rainEvent'),
                ('hourlyrainin',  'rainHourly'),
                ('dailyrainin',   'rainDaily'),
                ('weeklyrainin',  'rainWeekly'),
                ('monthlyrainin', 'rainMonthly'),
                ('yearlyrainin',  'rainYearly'),
                ('totalrainin',   'rainTotal'),
            ):
                if field in data:
                    states.append({'key': state_key, 'value': convert_rain(data[field], self.rain_unit, self.decimal_places)})

            rain_suffix = get_unit_suffix('rain', self.rain_unit)
            states.append({'key': 'rainUnit', 'value': rain_suffix})
            if 'rainratein' in data:
                # Declared in Devices.xml since the start but never written.
                states.append({'key': 'rainRateUnit', 'value': f"{rain_suffix}/hr"})

            # A WH40 gauge has its own battery; the WH65 array's gauge shares
            # wh65batt with the Outdoor and Wind devices.
            batt_key, batt_raw = first_field(data, ('wh40batt', ARRAY_BATTERY_FIELD))
            if batt_key is not None:
                batt_pct   = battery_to_percent(batt_raw, batt_key)
                is_low     = batt_pct <= self.battery_threshold
                states.append({'key': 'battery', 'value': batt_pct})
                states.append({'key': 'batteryLow',   'value': is_low})
                # The shared wh65batt alerts once, through the Outdoor device.
                if batt_key != ARRAY_BATTERY_FIELD:
                    self.check_battery_alert(dev, "rain sensor", is_low)

            states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
            states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

            dev.updateStatesOnServer(states)
            self._mark_received(dev)

            if self.log_device_updates:
                log(f"Updated {dev.name} ({len(states)} states)")

        except Exception as e:
            log(f"Error updating rain device: {e}", "ERROR")


    def update_solar_device(self, data):
        try:
            dev = self.get_or_create_device("Solar/UV Sensor", DEVICE_TYPE_SOLAR, "solar")
            if not dev:
                return

            states = []

            if 'solarradiation' in data:
                states.append({'key': 'solarRadiation', 'value': round_value(data['solarradiation'], self.decimal_places)})
                states.append({'key': 'solarUnit',      'value': 'W/m2'})
                lux = lux_from_solar(data['solarradiation'])
                if lux is not None:
                    states.append({'key': 'illuminance', 'value': lux, 'uiValue': f"{lux} lux"})

            if 'uv' in data:
                states.append({'key': 'uvIndex', 'value': str(data['uv'])})

            states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
            states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

            dev.updateStatesOnServer(states)
            self._mark_received(dev)

        except Exception as e:
            log(f"Error updating solar device: {e}", "ERROR")


    def update_multichannel_devices(self, data):
        """WH31 / WN31 multi-channel temperature and humidity sensors (up to 8)."""
        try:
            for ch in range(1, 9):
                temp_key = f"temp{ch}f"
                hum_key  = f"humidity{ch}"
                batt_key = f"batt{ch}"

                if temp_key not in data and hum_key not in data:
                    continue

                try:
                    dev = self.get_or_create_device(f"Multi-Channel {ch}", DEVICE_TYPE_MULTICHANNEL, f"multichannel_{ch}")
                    if not dev:
                        continue

                    states = [{'key': 'channel', 'value': str(ch)}]

                    if temp_key in data:
                        states.append({'key': 'temperature',     'value': convert_temperature(data[temp_key], self.temperature_unit, self.decimal_places)})
                        states.append({'key': 'temperatureUnit', 'value': get_unit_suffix('temperature', self.temperature_unit)})

                    if hum_key in data:
                        states.append({'key': 'humidity', 'value': str(data[hum_key])})

                    if batt_key in data:
                        batt_level = data[batt_key]  # binary 0/1, 0-5 level, or voltage — decoded by name
                        batt_pct   = battery_to_percent(batt_level, batt_key)
                        is_low     = batt_pct <= self.battery_threshold
                        states.append({'key': 'battery', 'value': batt_pct})
                        states.append({'key': 'batteryLow',   'value': is_low})
                        self.check_battery_alert(dev, f"multi-channel sensor {ch}", is_low)

                    states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
                    states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

                    dev.updateStatesOnServer(states)
                    self._mark_received(dev)
                except Exception as e:
                    log(f"Error updating multi-channel {ch}: {e}", "ERROR")
                    continue

        except Exception as e:
            log(f"Error updating multi-channel devices: {e}", "ERROR")


    def update_soil_devices(self, data):
        """WH51 soil moisture sensors (up to 16 channels)."""
        try:
            for sensor in range(1, 17):
                m_key    = f"soilmoisture{sensor}"
                batt_key = f"soilbatt{sensor}"

                if m_key not in data:
                    continue
                # On the names read before 2.7.1 a WH52 sends the same
                # soilmoisture field as a WH51, plus soilec. That channel belongs
                # to update_wh52_devices alone; making an ordinary Soil Sensor
                # for it as well gave every WH52 two devices. A WH52 on the
                # current names (soil_ec{n}, soil_ec_hum{n}) sends no
                # soilmoisture{n}, so a WH51 on the same channel number is a
                # different sensor and keeps its own device.
                if f"soilec{sensor}" in data:
                    continue

                try:
                    dev = self.get_or_create_device(f"Soil Sensor {sensor}", DEVICE_TYPE_SOIL, f"soil_{sensor}")
                    if not dev:
                        continue

                    states = [
                        {'key': 'sensorNumber', 'value': str(sensor)},
                        {'key': 'moisture',     'value': str(data[m_key])},
                        {'key': 'moistureUnit', 'value': '%'}
                    ]

                    if batt_key in data:
                        # soilbatt* is voltage (e.g. 1.5) — keep as float, don't truncate
                        batt_pct = battery_to_percent(data[batt_key], batt_key)
                        states.append({'key': 'battery', 'value': batt_pct})

                    states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
                    states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

                    dev.updateStatesOnServer(states)
                    self._mark_received(dev)
                except Exception as e:
                    log(f"Error updating soil sensor {sensor}: {e}", "ERROR")
                    continue

        except Exception as e:
            log(f"Error updating soil devices: {e}", "ERROR")


    def update_pm25_devices(self, data):
        """WH41 / WH43 / WH45 PM2.5 air quality sensors (up to 4 channels)."""
        try:
            for sensor in range(1, 5):
                pm_key, pm_value   = channel_field(data, PM25_FIELDS, sensor)
                _, pm_avg_value    = channel_field(data, PM25_AVG_FIELDS, sensor)
                batt_key           = f"pm25batt{sensor}"

                if pm_key is None:
                    continue

                try:
                    dev = self.get_or_create_device(f"PM2.5 Sensor {sensor}", DEVICE_TYPE_PM25, f"pm25_{sensor}")
                    if not dev:
                        continue

                    states = [
                        {'key': 'sensorNumber', 'value': str(sensor)},
                        {'key': 'pm25',         'value': str(pm_value)},
                        {'key': 'pm25Unit',     'value': 'ug/m3'}
                    ]

                    if pm_avg_value is not None:
                        states.append({'key': 'pm25_24h', 'value': str(pm_avg_value)})

                    if batt_key in data:
                        batt_level = data[batt_key]  # binary 0/1, 0-5 level, or voltage — decoded by name
                        batt_pct   = battery_to_percent(batt_level, batt_key)
                        is_low     = batt_pct <= self.battery_threshold
                        states.append({'key': 'battery', 'value': batt_pct})
                        states.append({'key': 'batteryLow',   'value': is_low})
                        self.check_battery_alert(dev, f"PM2.5 sensor {sensor}", is_low)

                    states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
                    states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

                    dev.updateStatesOnServer(states)
                    self._mark_received(dev)
                except Exception as e:
                    log(f"Error updating PM2.5 sensor {sensor}: {e}", "ERROR")
                    continue

            # WH45 all-in-one CO2 + PM2.5/PM10 sensor
            if any(k in data for k in ('pm25_co2', 'pm10_co2', 'co2')):
                # Only create WH45 device if WH46-specific fields are absent
                if 'pm1_co2' not in data and 'pm4_co2' not in data:
                    dev    = self.get_or_create_device("WH45 Air Quality", DEVICE_TYPE_PM25, "wh45")
                    states = []
                    if 'pm25_co2' in data:
                        states.append({'key': 'pm25', 'value': str(data['pm25_co2'])})
                    # 2.7.1: the WH45's own 24-hour average and battery were
                    # never read. co2_batt is a 0-5 level (6 = mains powered,
                    # which reads as full).
                    if 'pm25_24h_co2' in data:
                        states.append({'key': 'pm25_24h', 'value': str(data['pm25_24h_co2'])})
                    if 'pm10_co2' in data:
                        states.append({'key': 'pm10', 'value': str(data['pm10_co2'])})
                    if 'co2' in data:
                        states.append({'key': 'co2',     'value': str(data['co2'])})
                        states.append({'key': 'co2Unit', 'value': 'ppm'})
                    if states and dev and 'co2_batt' in data:
                        batt_pct = battery_to_percent(data['co2_batt'], 'co2_batt')
                        is_low   = batt_pct <= self.battery_threshold
                        states.append({'key': 'battery',    'value': batt_pct})
                        states.append({'key': 'batteryLow', 'value': is_low})
                        self.check_battery_alert(dev, "WH45 air quality sensor", is_low)
                    if states and dev:
                        states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
                        states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})
                        dev.updateStatesOnServer(states)
                        self._mark_received(dev)

        except Exception as e:
            log(f"Error updating PM2.5 devices: {e}", "ERROR")


    def update_lightning_device(self, data):
        """WH57 lightning detector."""
        try:
            dev = self.get_or_create_device("Lightning Sensor", DEVICE_TYPE_LIGHTNING, "lightning")
            if not dev:
                return

            states = []

            if 'lightning_num' in data:
                states.append({'key': 'strikeCount', 'value': str(data['lightning_num'])})

            if 'lightning' in data:
                states.append({'key': 'distance',     'value': convert_distance(data['lightning'], self.distance_unit, self.decimal_places)})
                states.append({'key': 'distanceUnit', 'value': get_unit_suffix('distance', self.distance_unit)})

            if 'lightning_time' in data:
                states.append({'key': 'lastStrike', 'value': str(data['lightning_time'])})

            if 'wh57batt' in data:
                batt_level = data['wh57batt']  # 0-5 level — keep raw, decoded by name
                batt_pct   = battery_to_percent(batt_level, 'wh57batt')
                is_low     = batt_pct <= self.battery_threshold
                states.append({'key': 'battery', 'value': batt_pct})
                states.append({'key': 'batteryLow',   'value': is_low})
                self.check_battery_alert(dev, "lightning sensor", is_low)

            states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
            states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

            dev.updateStatesOnServer(states)
            self._mark_received(dev)

        except Exception as e:
            log(f"Error updating lightning device: {e}", "ERROR")


    def update_leak_devices(self, data):
        """WH55 water leak sensors (up to 4 channels)."""
        try:
            for sensor in range(1, 5):
                leak_key, leak_raw = channel_field(data, LEAK_FIELDS, sensor)
                batt_key = f"leakbatt{sensor}"

                if leak_key is None:
                    continue

                try:
                    dev = self.get_or_create_device(f"Leak Sensor {sensor}", DEVICE_TYPE_LEAK, f"leak_{sensor}")
                    if not dev:
                        continue

                    leak_value = str(leak_raw).strip()
                    states     = [{'key': 'sensorNumber', 'value': str(sensor)}]

                    # 1 is wet and 0 is dry. Anything else says neither, so the
                    # last reading stands: it must never clear a leak.
                    try:
                        leak_num = float(leak_value)
                    except ValueError:
                        leak_num = None
                    if leak_num in (0, 1):
                        is_wet = leak_num == 1
                        states.append({'key': 'leakStatus',   'value': "Leak Detected" if is_wet else "No Leak"})
                        states.append({'key': 'leakDetected', 'value': is_wet})
                        self.leak_value_warned[dev.id] = False
                    elif not self.leak_value_warned.get(dev.id, False):
                        log(f"[!] {dev.name} sent {leak_value!r}, which is neither wet nor dry "
                            f"— keeping its last reading", "WARNING")
                        self.leak_value_warned[dev.id] = True

                    if batt_key in data:
                        batt_level = data[batt_key]  # binary 0/1, 0-5 level, or voltage — decoded by name
                        batt_pct   = battery_to_percent(batt_level, batt_key)
                        is_low     = batt_pct <= self.battery_threshold
                        states.append({'key': 'battery', 'value': batt_pct})
                        states.append({'key': 'batteryLow',   'value': is_low})
                        self.check_battery_alert(dev, f"leak sensor {sensor}", is_low)

                    states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
                    states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

                    dev.updateStatesOnServer(states)
                    self._mark_received(dev)
                except Exception as e:
                    log(f"Error updating leak sensor {sensor}: {e}", "ERROR")
                    continue

        except Exception as e:
            log(f"Error updating leak devices: {e}", "ERROR")


    def update_lds_device(self, data):
        """
        LDS01 / LDS04 (WH54) laser distance sensors for water level, channels 1-4.

        Current gateways send air_ch{n} (sensor to surface), depth_ch{n} and
        thi_ch{n} (Total Height set in the Ecowitt app) and ldsbatt{n}. The
        names read before 2.7.1 (ldsdistance / distance / lds_distance and
        ldsbatt, with no channel) are still read for channel 1. Channel 1 keeps
        the original "Water Level Sensor" device; channels 2-4 get their own.
        """
        for channel in range(1, LDS_CHANNELS + 1):
            try:
                self._update_lds_channel(data, channel)
            except Exception as e:
                log(f"Error updating LDS water level sensor {channel}: {e}", "ERROR")

    def _update_lds_channel(self, data, channel):
        _, air   = channel_field(data, ("air_ch{n}",), channel)
        _, depth = channel_field(data, ("depth_ch{n}",), channel)
        _, total = channel_field(data, ("thi_ch{n}",), channel)
        batt_key, batt_raw = channel_field(data, ("ldsbatt{n}",), channel)

        if channel == 1 and air is None and depth is None:
            _, air = first_field(data, LDS_LEGACY_DIST_FIELDS)
            if batt_key is None:
                batt_key, batt_raw = first_field(data, ("ldsbatt",))

        if air is None and depth is None:
            return  # No reading for this channel in this upload

        reading = lds_reading(air, depth, total, self.lds_tank_height)
        if reading is None:
            return
        dist_mm, water_mm, water_pct, tank_h = reading

        if channel == 1:
            dev = self.get_or_create_device("Water Level Sensor", DEVICE_TYPE_LDS, "lds")
        else:
            dev = self.get_or_create_device(f"Water Level Sensor {channel}", DEVICE_TYPE_LDS,
                                            f"lds_{channel}")
        if not dev:
            return

        states = [
            {'key': 'distanceMm',    'value': str(round(dist_mm, 1))},
            {'key': 'waterLevelMm',  'value': str(round(water_mm, 1))},
            {'key': 'waterLevelPct', 'value': str(round(water_pct, 1))},
            {'key': 'tankHeightMm',  'value': str(int(tank_h))},
            {'key': 'lastUpdate',    'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')},
            {'key': 'deviceOnline',  'value': self._receipt_is_fresh()}
        ]

        # A voltage (about 3.2 V fresh) on the eight-AA span; a value that
        # cannot be that voltage is left unwritten rather than shown as flat.
        batt_pct = lds_battery_percent(batt_raw, batt_key) if batt_key is not None else None
        if batt_pct is not None:
            is_low   = batt_pct <= self.battery_threshold
            states.append({'key': 'battery',    'value': batt_pct})
            states.append({'key': 'batteryLow', 'value': is_low})
            label = "water level sensor" if channel == 1 else f"water level sensor {channel}"
            self.check_battery_alert(dev, label, is_low)

        dev.updateStatesOnServer(states)
        self._mark_received(dev)

        if self.log_device_updates:
            log(f"Updated {dev.name}: {water_pct:.1f}% full ({water_mm:.0f}mm of {tank_h:.0f}mm)")


    def update_wh46_device(self, data):
        """
        WH46 7-in-1 indoor air quality sensor.
        Reports PM1, PM2.5, PM4, PM10, CO2 plus internal temp and humidity.
        Identified by presence of pm1_co2 or pm4_co2 fields.
        """
        try:
            dev = self.get_or_create_device("WH46 Air Quality", DEVICE_TYPE_WH46, "wh46")
            if not dev:
                return

            states = []
            for field, state_key in (
                ('pm1_co2',  'pm1'),
                ('pm25_co2', 'pm25'),
                ('pm4_co2',  'pm4'),
                ('pm10_co2', 'pm10'),
                ('humi_co2', 'humidity'),
            ):
                if field in data:
                    states.append({'key': state_key, 'value': str(data[field])})

            # The WH45/WH46 CO2 reading is "co2". "co2in" is the display
            # console's own CO2 sensor, which is all this read before 2.7.1;
            # it stays as the fallback so nothing that showed a figure stops.
            _, co2_value = first_field(data, WH46_CO2_FIELDS)
            if co2_value is not None:
                states.append({'key': 'co2', 'value': str(co2_value)})

            # tf_co2 is in degF like every other Ecowitt temperature field, so it
            # follows the Temperature Units setting like the other devices do.
            if 'tf_co2' in data:
                states.append({'key': 'temperature',     'value': convert_temperature(data['tf_co2'], self.temperature_unit, self.decimal_places)})
                states.append({'key': 'temperatureUnit', 'value': get_unit_suffix('temperature', self.temperature_unit)})

            if states:
                states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
                states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})
                dev.updateStatesOnServer(states)
                self._mark_received(dev)

        except Exception as e:
            log(f"Error updating WH46 device: {e}", "ERROR")


    def update_wh52_devices(self, data):
        """
        WH52 soil moisture + temperature + EC sensors (up to 16 channels).
        Identified by an EC field (WH51 does not send EC): soil_ec{n} on current
        gateways, soilec{n} on the names read before 2.7.1. The other readings
        come from the same set of names as the EC (see WH52_FIELD_SETS).
        """
        try:
            for sensor in range(1, 17):
                names = None
                for field_set in WH52_FIELD_SETS:
                    if channel_field(data, (field_set["ec"],), sensor)[0] is not None:
                        names = field_set
                        break
                if names is None:
                    continue  # WH52 sends EC; WH51 does not

                try:
                    _, ec_value       = channel_field(data, (names["ec"],), sensor)
                    _, moisture_value = channel_field(data, (names["moisture"],), sensor)
                    _, temp_f_value   = channel_field(data, (names["temp_f"],), sensor)
                    batt_key, batt_raw = channel_field(data, (names["batt"],), sensor)
                    dev   = self.get_or_create_device(f"Soil Sensor {sensor} (WH52)", DEVICE_TYPE_WH52, f"wh52_{sensor}")
                    if not dev:
                        continue

                    states = [{'key': 'sensorNumber', 'value': str(sensor)}]

                    if moisture_value is not None:
                        states.append({'key': 'moisture',     'value': str(moisture_value)})
                        states.append({'key': 'moistureUnit', 'value': '%'})

                    if temp_f_value is not None:
                        states.append({'key': 'temperature',     'value': convert_temperature(temp_f_value, self.temperature_unit, self.decimal_places)})
                        states.append({'key': 'temperatureUnit', 'value': get_unit_suffix('temperature', self.temperature_unit)})

                    states.append({'key': 'ec',          'value': str(ec_value)})
                    states.append({'key': 'ecUnit',      'value': 'uS/cm'})

                    # The battery used to reach only the duplicate Soil Sensor
                    # device update_soil_devices made for this channel.
                    if batt_key is not None:
                        states.append({'key': 'battery', 'value': battery_to_percent(batt_raw, batt_key)})

                    states.append({'key': 'lastUpdate',  'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
                    states.append({'key': 'deviceOnline','value': self._receipt_is_fresh()})

                    dev.updateStatesOnServer(states)
                    self._mark_received(dev)
                except Exception as e:
                    log(f"Error updating WH52 sensor {sensor}: {e}", "ERROR")
                    continue

        except Exception as e:
            log(f"Error updating WH52 devices: {e}", "ERROR")


    def update_wn38_device(self, data):
        """
        WN38 Black Globe Thermometer / WBGT sensor (heat stress monitoring).
        Field names are tentative for this newer sensor — check debug log if no data.
        """
        try:
            # Check known / likely field names for WN38
            bgt_val  = data.get('bgt')
            wbgt_val = data.get('wbgt')

            if bgt_val is None and wbgt_val is None:
                return

            dev = self.get_or_create_device("WN38 WBGT Sensor", DEVICE_TYPE_WN38, "wn38")
            if not dev:
                return

            states = []

            if bgt_val is not None:
                states.append({'key': 'blackGlobeTemp',     'value': convert_temperature(bgt_val, self.temperature_unit, self.decimal_places)})
                states.append({'key': 'blackGlobeTempUnit', 'value': get_unit_suffix('temperature', self.temperature_unit)})

            if wbgt_val is not None:
                states.append({'key': 'wbgt',     'value': convert_temperature(wbgt_val, self.temperature_unit, self.decimal_places)})
                states.append({'key': 'wbgtUnit', 'value': get_unit_suffix('temperature', self.temperature_unit)})

            states.append({'key': 'lastUpdate',   'value': self._receipt_time().strftime('%Y-%m-%d %H:%M:%S')})
            states.append({'key': 'deviceOnline', 'value': self._receipt_is_fresh()})

            dev.updateStatesOnServer(states)
            self._mark_received(dev)

        except Exception as e:
            log(f"Error updating WN38 device: {e}", "ERROR")


    # --------------------------------------------------------------------------
    # STALE DEVICE DETECTION
    # --------------------------------------------------------------------------
    def check_stale_devices(self):
        """
        Called every 60 seconds from runConcurrentThread.
        Marks any device offline if no data received within stale_timeout seconds.
        Issues a one-shot warning per device to avoid log spam.

        For the Main Gateway device, also refreshes connectionStatus
        (Live / Stale) and lastUpdateAgeSec on every tick — gives a constantly-
        current view of feed freshness without waiting for the stale threshold.

        Every enabled device of this plugin is checked, not only the ones heard
        from since the plugin started. deviceStartComm sets Device Online true
        at every restart, so a sensor that never reported again stayed "online"
        for good. A device with no reading yet is aged from the plugin's start.
        """
        try:
            now     = datetime.now()
            started = getattr(self, "started_at", None) or now
            for dev in list(indigo.devices.iter("self")):
                if not getattr(dev, "enabled", True):
                    continue
                dev_id = dev.id

                last_seen  = self.last_update_time.get(dev_id)
                never_seen = last_seen is None
                if never_seen:
                    last_seen = started

                age_s = int((now - last_seen).total_seconds())
                stale = age_s > self.stale_timeout

                if stale:
                    if not self.stale_warned.get(dev_id, False):
                        if never_seen:
                            log(f"[!] No data from {dev.name} since the plugin started "
                                f"{age_s // 60} min ago — marking offline", "WARNING")
                        else:
                            log(f"[!] No data from {dev.name} for {age_s // 60} min — marking offline", "WARNING")
                        self.stale_warned[dev_id] = True
                    try:
                        dev.updateStateOnServer("deviceOnline", False)
                    except Exception:
                        pass

                # Main Gateway: keep connectionStatus and age fresh every tick.
                if dev.deviceTypeId == DEVICE_TYPE_MAIN:
                    try:
                        dev.updateStatesOnServer([
                            {'key': 'connectionStatus', 'value': self._connection_status(age_s)},
                            {'key': 'lastUpdateAgeSec', 'value': age_s}
                        ])
                    except Exception:
                        pass

        except Exception as e:
            log(f"Error in stale device check: {e}", "ERROR")


    # --------------------------------------------------------------------------
    # PUSHOVER BATTERY ALERTS
    # --------------------------------------------------------------------------
    def check_battery_alert(self, dev, sensor_label, is_low):
        """
        Send a one-shot Pushover alert when a sensor's battery goes low.

        The one-shot latch now CLEARS when the battery recovers above the
        threshold, so a battery that dips, is replaced, then dips again raises a
        fresh alert — previously the latch only reset on a plugin restart, so a
        second genuine low was silently missed for the rest of the session.
        """
        if not is_low:
            # Battery healthy — re-arm so the next genuine low alerts again.
            self.battery_alerted.pop(dev.id, None)
            return

        if not self.pushover_enabled:
            return
        if self.battery_alerted.get(dev.id, False):
            return  # Already alerted for this device this low episode

        sent = self.send_pushover_alert(
            title   = "Ecowitt Low Battery",
            message = f"Low battery on {dev.name} ({sensor_label})"
        )
        if sent:
            # Only latch the one-shot once the send actually succeeded, so a failed
            # send is retried next cycle rather than silently suppressed forever.
            self.battery_alerted[dev.id] = True
            log(f"[!] Low battery Pushover alert sent for {dev.name}", "WARNING")


    def send_pushover_alert(self, title, message):
        """Send a Pushover notification via the Pushover Indigo plugin. Returns True if sent."""
        try:
            plugin = indigo.server.getPlugin("io.thechad.indigoplugin.pushover")
            if not plugin or not plugin.isEnabled():
                log("Pushover plugin is not enabled — cannot send alert", "WARNING")
                return False

            # Action id is "send" (NOT "sendPushover"), and props use the msg* keys
            # the Pushover plugin actually reads; msgPriority must be a string.
            props = {"msgTitle": title, "msgBody": message, "msgPriority": "0"}
            if self.pushover_device:
                props["msgDevice"] = self.pushover_device

            plugin.executeAction("send", props=props)
            return True

        except Exception as e:
            log(f"Error sending Pushover alert: {e}", "ERROR")
            return False


    # --------------------------------------------------------------------------
    # DEVICE MANAGEMENT
    # --------------------------------------------------------------------------
    def get_or_create_device(self, name, device_type, device_id, station_id=None,
                             unproven=False):
        """
        Return an existing Indigo device or create a new one.
        Maintains an in-memory cache (self.device_list) keyed by device_id string.

        `station_id` defaults to the PASSKEY of the upload being processed, so
        "Include Station ID in Name" labels EVERY new device, not only the two
        (Outdoor, Wind) that used to pass it. It changes names only: the
        address, which is what finds a device, stays the same as ever.

        `unproven` asks for the not-yet-tested notice on a device of a proven
        type whose sensor this time is not (a Wind device fed by a WS90).
        """
        try:
            # Check cache first
            if device_id in self.device_list:
                cached_id = self.device_list[device_id]
                if cached_id in indigo.devices:
                    return indigo.devices[cached_id]

            if station_id is None:
                station_id = str((getattr(self, "last_data", None) or {}).get('PASSKEY', ''))
            full_name  = self.build_device_name(name, station_id)
            # A device made before the station ID was added to its name (or
            # before the setting was ticked) still matches on its plain name.
            name_match = {full_name, self.build_device_name(name, "")}

            # Search by ADDRESS first. The address is the stable identity — it is
            # what the device was created with and it never changes — whereas the
            # NAME is the first thing a user edits ("Multi-Channel 3" is not a
            # room). Matching on name alone meant a rename orphaned the device
            # and the next payload silently created a duplicate alongside it,
            # leaving the renamed one frozen on its last reading. Found
            # 13-09-2026 while preparing for a set of WN31 sensors, where
            # renaming each channel to its room is the very first thing anyone
            # would do.
            for dev in indigo.devices.iter(f"self.{device_type}"):
                if device_id and dev.address == device_id:
                    self.device_list[device_id] = dev.id
                    return dev

            # Fall back to the name, for devices created before this plugin set
            # an address (several on this estate carry a blank one). Backfill the
            # address while we are here, so each such device is matched by
            # address from then on and survives its first rename.
            for dev in indigo.devices.iter(f"self.{device_type}"):
                if dev.name in name_match:
                    self.device_list[device_id] = dev.id
                    if device_id and not dev.address:
                        # The native `address` attribute is READ-ONLY once a
                        # device exists ("the attribute address is read-only on
                        # this instance") — it can only be set at create() time.
                        # The writable route is a plugin prop literally named
                        # `address`, which Indigo reflects into the native field;
                        # that is how the Indoor Sensor carries one. Merge into
                        # the existing props rather than replacing them, because
                        # replacePluginPropsOnServer REPLACES the whole dict.
                        try:
                            props = dict(dev.pluginProps)
                            props["address"] = device_id
                            dev.replacePluginPropsOnServer(props)
                            log(f"Backfilled address '{device_id}' on '{dev.name}'")
                        except Exception as e:
                            # Never let a tidy-up break the update path, and say
                            # so once rather than every restart.
                            log(f"Could not backfill address on '{dev.name}': {e}",
                                "WARNING")
                    return dev

            # Auto-create disabled — do not create
            if not self.auto_create:
                if self.debug:
                    log(f"Auto-create disabled — '{full_name}' not found")
                return None

            # Create new device
            log(f"Creating device: {full_name}")
            folder_id = self.device_folder if self.device_folder != 0 else None
            new_dev   = indigo.device.create(
                protocol     = indigo.kProtocol.Plugin,
                address      = device_id,
                name         = full_name,
                description  = f"{self.device_prefix} {name}",
                pluginId     = self.pluginId,
                deviceTypeId = device_type,
                folder       = folder_id
            )
            self.device_list[device_id] = new_dev.id
            if unproven or device_type in UNPROVEN_DEVICE_TYPES:
                log(f"'{full_name}' is built from Ecowitt's documents and other people's "
                    f"recorded uploads, and has not yet been tested with this sensor. If a "
                    f"reading is missing or looks wrong, please report it on the Highsteads "
                    f"Ecowitt GitHub page with one upload from the log (tick Enable Debug "
                    f"Logging in the plugin's settings to see it).")
            return new_dev

        except Exception as e:
            log(f"Error getting/creating device '{name}': {e}", "ERROR")
            return None


    def build_device_name(self, base_name, station_id=""):
        """Construct full device name from prefix, base name and optional station ID."""
        parts = []
        if self.device_prefix:
            parts.append(self.device_prefix)
        parts.append(base_name)
        if self.include_station_id and station_id:
            short_id = station_id[-6:] if len(station_id) > 6 else station_id
            parts.append(f"[{short_id}]")
        return " ".join(parts)


    def deviceStartComm(self, dev):
        log(f"Device started: {dev.name}")
        # Re-pull the state schema from Devices.xml.  Existing devices created
        # before a Devices.xml schema change still have the old state slots in
        # the Indigo database, so a write to a newly-renamed state (e.g. v2.1.0
        # rename batteryLevel -> battery) raises "state key not defined" until
        # the device's slots are refreshed.  Calling stateListOrDisplay here
        # makes the new schema take effect immediately on plugin reload.
        try:
            dev.stateListOrDisplayStateIdChanged()
        except Exception as e:
            if self.debug:
                log(f"{dev.name}: stateListOrDisplay refresh failed: {e}", "WARNING")
        try:
            dev.updateStateOnServer("deviceOnline", True)
        except Exception:
            pass
        self._keep_churn_out_of_sql_logger(dev)


    def _keep_churn_out_of_sql_logger(self, dev):
        """v2.5.6: see SQL_LOGGER_CHURN_STATES. Writes only when something is
        missing, so a restart re-checks every device without rewriting it."""
        extra = (SQL_LOGGER_CHURN_STATES_MAIN if dev.deviceTypeId == DEVICE_TYPE_MAIN
                 else SQL_LOGGER_CHURN_STATES)
        try:
            shared = dev.sharedProps
            merged = merge_sql_logger_ignore(shared.get("sqlLoggerIgnoreStates", ""), extra)
            if merged is None:
                return
            shared["sqlLoggerIgnoreStates"] = merged
            dev.replaceSharedPropsOnServer(shared)
            if self.debug:
                log(f"{dev.name}: SQL Logger now skips {merged}")
        except Exception as exc:
            log(f"{dev.name}: could not set the SQL Logger ignore list ({exc}); "
                f"history keeps a row for every upload", "WARNING")


    def deviceStopComm(self, dev):
        log(f"Device stopped: {dev.name}")
        try:
            dev.updateStateOnServer("deviceOnline", False)
        except Exception:
            pass


    @staticmethod
    def didDeviceCommPropertyChange(oldDevice, newDevice):
        """Suppress unnecessary deviceStopComm/deviceStartComm cycles.

        Devices in this plugin are created and updated internally from the
        gateway push feed; none of the user-editable pluginProps justify a
        comm restart. Returning False prevents Indigo from cycling comm on
        every internal replacePluginPropsOnServer write.
        """
        return False


    # --------------------------------------------------------------------------
    # PREFERENCES
    # --------------------------------------------------------------------------
    def validatePrefsConfigUi(self, valuesDict):
        errorDict = indigo.Dict()

        ip = valuesDict.get("indigoServerIP", "").strip()
        if ip:
            parts = ip.split('.')
            if len(parts) != 4:
                errorDict["indigoServerIP"] = "Must be in format: xxx.xxx.xxx.xxx"
            else:
                try:
                    if not all(0 <= int(p) <= 255 for p in parts):
                        errorDict["indigoServerIP"] = "Each number must be 0-255"
                except ValueError:
                    errorDict["indigoServerIP"] = "Must contain only numbers and dots"

        try:
            port = int(valuesDict.get("httpPort", HTTP_PORT))
            if not (1024 <= port <= 65535):
                errorDict["httpPort"] = "Port must be 1024-65535"
        except ValueError:
            errorDict["httpPort"] = "Port must be a valid number"

        if not valuesDict.get("devicePrefix", "").strip():
            errorDict["devicePrefix"] = "Device prefix cannot be empty"

        try:
            t = int(valuesDict.get("dataStaleTimeout", 300))
            if t < 60:
                errorDict["dataStaleTimeout"] = "Timeout must be at least 60 seconds"
        except ValueError:
            errorDict["dataStaleTimeout"] = "Must be a valid number"

        try:
            h = int(valuesDict.get("ldsTankHeight", 1000))
            if h <= 0:
                errorDict["ldsTankHeight"] = "Tank height must be greater than 0mm"
        except ValueError:
            errorDict["ldsTankHeight"] = "Must be a valid number (mm)"

        try:
            b = int(valuesDict.get("batteryLowThreshold", 20))
            if not (0 <= b <= 100):
                errorDict["batteryLowThreshold"] = "Low-battery threshold must be 0-100%"
        except ValueError:
            errorDict["batteryLowThreshold"] = "Must be a valid number (percent)"

        try:
            u = int(valuesDict.get("updateInterval", 30))
            if u < 1:
                errorDict["updateInterval"] = "Update interval must be at least 1 second"
        except ValueError:
            errorDict["updateInterval"] = "Must be a valid number (seconds)"

        if len(errorDict) > 0:
            return (False, valuesDict, errorDict)
        return (True, valuesDict)


    def closedPrefsConfigUi(self, valuesDict, userCancelled):
        global _TIMESTAMP_LOGGING
        if userCancelled:
            return

        old_port    = self.http_port
        old_address = self.listen_address

        self.indigo_server_ip   = valuesDict.get("indigoServerIP", "")
        self.http_port          = _as_int(valuesDict.get("httpPort"), HTTP_PORT)
        self.listen_address     = valuesDict.get("listenAddress", LISTEN_ADDRESS)

        self.temperature_unit   = valuesDict.get("temperatureUnit", "C")
        self.wind_speed_unit    = valuesDict.get("windSpeedUnit", "kmh")
        self.pressure_unit      = valuesDict.get("pressureUnit", "hPa")
        self.rain_unit          = valuesDict.get("rainUnit", "mm")
        self.distance_unit      = valuesDict.get("distanceUnit", "km")

        self.auto_create        = valuesDict.get("autoCreateDevices", True)
        self.device_folder      = _as_int(valuesDict.get("deviceFolder"), UPDATE_FOLDER_ID)
        self.device_prefix      = valuesDict.get("devicePrefix", "Ecowitt")
        self.include_station_id = valuesDict.get("includeStationInName", False)

        self.stale_timeout      = _as_int(valuesDict.get("dataStaleTimeout"), 300)
        self.decimal_places     = _as_int(valuesDict.get("decimalPlaces"), 1)
        self.battery_threshold  = _as_int(valuesDict.get("batteryLowThreshold"), 20)
        self.update_interval    = _as_int(valuesDict.get("updateInterval"), 30)

        self.pushover_enabled   = valuesDict.get("enablePushover", False)
        self.pushover_device    = valuesDict.get("pushoverDevice", "")

        self.expected_passkey   = ((_SECRETS_ECOWITT_PASSKEY or "").strip()
                                   or (valuesDict.get("expectedPasskey", "") or "").strip())

        self.lds_enabled        = valuesDict.get("enableLDS", False)
        self.lds_tank_height    = _as_int(valuesDict.get("ldsTankHeight"), 1000)

        self.debug              = valuesDict.get("showDebugInfo", False)
        self.log_raw_data       = valuesDict.get("logRawData", False)
        self.log_device_updates = valuesDict.get("logDeviceUpdates", False)
        _TIMESTAMP_LOGGING      = valuesDict.get("enableTimestampLogging", True)

        log("Preferences updated")
        self.log_configuration()

        if old_port != self.http_port or old_address != self.listen_address:
            log("HTTP server settings changed — restarting")
            self.stop_http_server()
            self.start_http_server()

        if not self.auto_create:
            log("[!] Auto-create disabled — new sensors will not create devices automatically", "WARNING")


    # --------------------------------------------------------------------------
    # MENU ITEM HANDLERS
    # --------------------------------------------------------------------------
    def toggleTimestampLogging(self):
        """Menu: Toggle [HH:MM:SS.mmm] timestamp prefix on all log output.

        Flips both the module-level _TIMESTAMP_LOGGING flag (used by the log()
        helper) and the self.logger filter installed in __init__ so every log
        line gains/loses the prefix together.
        """
        global _TIMESTAMP_LOGGING
        _TIMESTAMP_LOGGING = not _TIMESTAMP_LOGGING
        self.timestamp_enabled = _TIMESTAMP_LOGGING
        if self._ts_filter:
            self._ts_filter.enabled = _TIMESTAMP_LOGGING
        self.pluginPrefs["enableTimestampLogging"] = _TIMESTAMP_LOGGING
        indigo.server.savePluginPrefs()
        state_str = "ON" if _TIMESTAMP_LOGGING else "OFF"
        indigo.server.log(f"[{self.pluginDisplayName}] Timestamps in Log -> {state_str}")


    def toggleLDSSensor(self):
        """Menu: Enable or disable LDS01/LDS04 water level sensor support."""
        self.lds_enabled = not self.lds_enabled
        self.pluginPrefs["enableLDS"] = self.lds_enabled
        indigo.server.savePluginPrefs()
        state_str = "enabled" if self.lds_enabled else "disabled"
        log(f"LDS01 Water Level Sensor {state_str}")
        if self.lds_enabled:
            log(f"  Tank height configured: {self.lds_tank_height}mm  (change in Plugin Preferences)")


    def togglePushoverAlerts(self):
        """Menu: Enable or disable Pushover battery low alerts."""
        self.pushover_enabled = not self.pushover_enabled
        self.pluginPrefs["enablePushover"] = self.pushover_enabled
        indigo.server.savePluginPrefs()
        state_str = "enabled" if self.pushover_enabled else "disabled"
        log(f"Pushover battery alerts {state_str}")
        if self.pushover_enabled and not self.pushover_device:
            log("[!] Pushover device name not set — alerts will use default device. Set in Plugin Preferences.", "WARNING")


    def showPluginInfo(self, valuesDict=None, typeId=None):
        """Menu: Re-run the startup banner on demand."""
        server_ip = self.indigo_server_ip or self.get_server_ip()
        http_state = "running" if self.server_running else "STOPPED"
        extras = [
            ("HTTP Server:",         f"{self.listen_address}:{self.http_port}  ({http_state})"),
            ("Point Gateway At:",    f"http://{server_ip}:{self.http_port}/data/report/"),
            ("Compatible Hardware:", "Ecowitt / Fine Offset / Ambient / Froggit / Aercus / Bresser"),
            ("Timestamps in Log:",   "ON" if self.timestamp_enabled else "OFF"),
        ]
        if log_startup_banner:
            log_startup_banner(self.pluginId, self.pluginDisplayName, self.pluginVersion, extras=extras)
        else:
            indigo.server.log(f"{self.pluginDisplayName} v{self.pluginVersion}")
            for label, value in extras:
                indigo.server.log(f"  {label} {value}")


    def showPluginStatus(self):
        """Menu: Display current plugin status and configuration to the Indigo log."""
        log("=== Ecowitt Plugin Status ===")
        log(f"  Version:       {self.pluginVersion}")
        log(f"  HTTP server:   {self.listen_address}:{self.http_port}  ({'running' if self.server_running else 'STOPPED'})")
        log(f"  Indigo IP:     {self.indigo_server_ip or 'Auto-detect'}")
        log(f"  Units:         temp={self.temperature_unit}  wind={self.wind_speed_unit}  pressure={self.pressure_unit}  rain={self.rain_unit}")
        log(f"  Devices known: {len(self.device_list)}")
        log(f"  Last payload:  {len(self.last_data)} fields from gateway")
        log(f"  Stale timeout: {self.stale_timeout}s")
        log(f"  Auto-create:   {'Yes' if self.auto_create else 'No'}")
        log(f"  Pushover:      {'Enabled' if self.pushover_enabled else 'Disabled'}")
        log(f"  LDS01:         {'Enabled' if self.lds_enabled else 'Disabled'}" +
            (f" (tank: {self.lds_tank_height}mm)" if self.lds_enabled else ""))
        log(f"  Timestamps:    {'Enabled' if _TIMESTAMP_LOGGING else 'Disabled'}")
        log(f"  Debug:         {'Enabled' if self.debug else 'Disabled'}")
        if self.last_data:
            model = self.last_data.get('model', 'Unknown')
            stype = self.last_data.get('stationtype', 'Unknown')
            log(f"  Gateway model: {model}  ({stype})")
        log("=============================")


    def refreshAllDevices(self):
        """Menu: Re-process the last received payload to refresh all device states."""
        if not self._upload_lock.acquire(timeout=REFRESH_LOCK_WAIT):
            log("An upload is being read at this moment, which refreshes the devices itself "
                "— nothing more was done")
            return
        try:
            if not self.last_data:
                log("No data received yet — nothing to refresh", "WARNING")
                return
            log(f"Refreshing all devices from last received payload ({len(self.last_data)} fields)")
            self.process_weather_data(self.last_data, self.last_data_time)
        finally:
            self._upload_lock.release()
