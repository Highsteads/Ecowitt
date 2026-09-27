---
title: Home
nav_order: 1
---

# Ecowitt Weather Station for Indigo

This plugin brings the readings from an Ecowitt weather station into [Indigo](https://www.indigodomo.com). The station's gateway sends its readings straight to the Mac that runs Indigo over your home network, so no weather website or Ecowitt account sits in between, and the plugin turns them into ordinary Indigo devices you can show on a control page, keep a history of, or use in a trigger.

I use it with an Ecowitt HP2561 station. Stations sold under other names but built on the same hardware, such as Fine Offset, Froggit, Aercus Instruments, Bresser and Ambient Weather, send their readings the same way if they can upload in the Ecowitt format.

## What it does for you

- **Makes the devices for you.** The first time a sensor's readings arrive, the plugin creates an Indigo device for it — the outdoor sensor, the indoor sensor, wind, rain, solar and UV, and each extra sensor you have paired with the gateway.
- **Shows the readings in the units you choose** — Celsius or Fahrenheit, kilometres an hour, miles an hour, metres a second or knots, and so on.
- **Works out readings the station does not send** — the dew point, the feels-like temperature, the heat index and the vapour pressure deficit, all from the temperature, humidity and wind the station already measures.
- **Turns every battery into a percentage,** whichever way the sensor reports it, and can send you a Pushover message when one runs low.
- **Tells you when the station goes quiet,** with a Connection Status on the gateway device that reads Live, Stale or Offline.
- **Lets you rename devices freely.** Call "Multi-Channel 3" "Dining Room" and the plugin still finds it.

## Where to go next

| If you want to... | Read |
|---|---|
| Install the plugin and point your weather station at it | [Getting started](getting-started.md) |
| Know what each device shows in Indigo | [Your devices](devices.md) |
| Understand what the plugin is doing behind the scenes | [How it works](how-it-works.md) |
| Use the readings in triggers and control pages | [Triggers and control pages](triggers.md) |
| Know what every setting does | [Settings](settings.md) |
| Know what each item in the Plugins menu does | [The plugin menu](plugin-menu.md) |
| Sort out a problem | [When something goes wrong](troubleshooting.md) |
| See what changed in each version | [Version history](changelog.md) |

## Download

The latest version is always on the [Releases page](https://github.com/Highsteads/Ecowitt/releases/latest).
