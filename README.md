# Ecowitt Weather Station for Indigo

**Bring your Ecowitt weather station's readings into Indigo, straight over your home network.**

**Version:** 2.7.3 | **Author:** CliveS & Claude | **Needs:** Indigo 2023.2 or later

**[Read the full guide](https://highsteads.github.io/Ecowitt/)** — setting up, what everything means, and what to do when something goes wrong.

---

## What it does

This plugin lets [Indigo](https://www.indigodomo.com) show the readings from an Ecowitt weather station. The station's gateway sends its readings straight to the Mac that runs Indigo, so there is no weather website or Ecowitt account in between.

- **Makes a device for each sensor** the first time its readings arrive — outdoor, indoor, wind, rain, solar and UV, and each extra sensor paired with the gateway.
- **Shows the readings in your units** — Celsius or Fahrenheit, kilometres an hour or miles an hour, hectopascals or inches of mercury, millimetres or inches of rain.
- **Works out the dew point, feels-like temperature, heat index and vapour pressure deficit** from the readings the station already sends.
- **Shows every battery as a percentage,** and can send you a Pushover message when one runs low.
- **Tells you when the station stops sending,** with a Connection Status on the gateway device that reads Live, Stale or Offline.
- **Keeps working when you rename a device,** so "Multi-Channel 3" can become "Dining Room".

## Which sensors it works with

| In Indigo | Your sensor | Tested |
|---|---|---|
| **Ecowitt Main Gateway** | The gateway or display console itself | Proven here (HP2561 console) |
| **Ecowitt Outdoor Sensor** | The outdoor temperature and humidity sensor | Proven here (the HP2561's WH65 array); a separate WH32 or WH26 is built from the documents, not yet proven |
| **Ecowitt Indoor Sensor** | The temperature, humidity and pressure sensor in the gateway | Proven here |
| **Ecowitt Wind Sensor** | The wind speed and direction sensor | Proven here (WH65 array); the WS80, WS90, WS85 and WH68 are built from the documents, not yet proven |
| **Ecowitt Rain Sensor** | The rain gauge | Proven here (WH65 array); a separate WH40 is built from the documents, not yet proven |
| **Ecowitt Solar/UV Sensor** | The sunlight and UV sensor | Proven here |
| **Ecowitt Multi-Channel** | Extra temperature and humidity sensors such as the WH31, up to eight | Built from the documents, not yet proven |
| **Ecowitt Soil Sensor** | Soil moisture sensors such as the WH51, up to sixteen, and the WH52 | Built from the documents, not yet proven |
| **Ecowitt PM2.5 Sensor** | Particle sensors such as the WH41 and WH43, up to four, and the WH45 | Built from the documents, not yet proven (every PM2.5 sensor) |
| **Ecowitt WH46 Air Quality** | The WH46 air quality monitor | Built from the documents, not yet proven |
| **Ecowitt Lightning Sensor** | The WH57 lightning detector | Built from the documents, not yet proven |
| **Ecowitt Leak Sensor** | Water leak sensors such as the WH55, up to four | Built from the documents, not yet proven |
| **Ecowitt Water Level Sensor** | The LDS01 and LDS04 tank level sensors, up to four | Built from the documents, not yet proven |
| **Ecowitt WN38 WBGT Sensor** | The WN38 heat stress sensor | Built from the documents, not yet proven |

I use it with an Ecowitt HP2561 station, so "Proven here" means seen working on that station. The sensors marked "built from the documents, not yet proven" are read from Ecowitt's documents and uploads other people have recorded, as I have none of them here: the first time the plugin makes a device for one, it logs a line asking for a report, so please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) how you get on. Stations sold under other names but built on the same hardware, such as Fine Offset, Froggit, Aercus Instruments, Bresser and Ambient Weather, send their readings the same way if they can upload in the Ecowitt format.

## Installing

1. Go to the [Releases page](https://github.com/Highsteads/Ecowitt/releases/latest) and download `Ecowitt.indigoPlugin.zip`
2. Unzip the downloaded file — you will get `Ecowitt.indigoPlugin`
3. Double-click `Ecowitt.indigoPlugin` — Indigo will install it automatically

## Setting it up

1. Open **Plugins → Ecowitt Weather Station → Configure**, choose your units, and click **Save**. The Event Log then shows the address, port and path to give your weather station.
2. In the WS View Plus app, choose your gateway, then **More → Weather Services → Customized**, and set **Protocol** to **Ecowitt**, **Server IP** to the network address of the Indigo Mac — the four numbers, such as `192.168.1.20` — **Path** to `/data/report/` and **Port** to `8088`.
3. Save, and at the next upload the plugin makes a device for each sensor it hears from.

The [full guide](https://highsteads.github.io/Ecowitt/) goes through each step, explains every setting, and covers what to do if something does not work.

## What's new

**v2.7.3** — **Refresh All Devices** no longer makes an offline gateway or sensor look live, and a garbled reading from a leak sensor can no longer clear a leak.

**v2.7.2** — If your rain units are inches, rain figures now keep three decimals, so light rain shows instead of reading dry. Millimetres are unchanged. Readings already recorded cannot be improved.

**v2.7.1** — The plugin reads the names Ecowitt gateways really send for PM2.5, leak, WH52 soil and LDS01 water level sensors, so their devices now appear. It also handles up to four water level sensors, and shows the WH46's own carbon dioxide reading, the WH45's 24-hour average and battery, and the WS90 and WS85 batteries. The Wind and Rain devices now show the outdoor array's battery, which they share with the Outdoor Sensor, instead of 0. The old names are still read. Each sensor is now marked proven here or built from the documents, and every new sensor in the list above is built from the documents, not yet proven.

**v2.7.0** — The Solar/UV Sensor gives a **Light Level (lux)** as well as solar radiation, so anything that asks for a light level in lux can use your weather station.

**v2.6.1** — Housekeeping only: nothing changes in how the plugin works. The test files moved out of the plugin bundle into the repository's tests folder, so the bundle holds only what Indigo runs.

**v2.6.0** — Fixes found while writing the guide. A WH52 soil sensor gets one device, not two. The WH46's temperature follows your units. **Include Station ID in Name** labels every new device. A sensor that stays silent after a restart shows offline. **Rain Rate Unit** is filled in.

**v2.5.7** — A dropped upload is a warning, not an error. Now and then the gateway gives up on one upload part-way through and the next one arrives a few seconds later with nothing lost, so it no longer sets off error alerts. Any other fault still logs as an error.

**v2.5.6** — SQL Logger no longer saves a history row for every upload. The plugin tells SQL Logger to skip each device's **Last Update**, which changes with every upload, and the gateway's **Runtime** and **Seconds Since Last Update**. Real readings are logged exactly as before.

Every version is listed in the [version history](https://highsteads.github.io/Ecowitt/changelog.html).

## Authors & licence

Vibed into existence by **CliveS**, who knew what he wanted, argued until he got it, and tested it on a real house. Typed at inhuman speed by **Claude** (Anthropic), who mostly did as it was told.

© 2026 CliveS · [MIT licence](LICENSE) — copy it, fork it, bend it, break it, fix it, ship it. If it breaks, you get to keep both pieces.
