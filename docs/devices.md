---
title: Your devices
nav_order: 3
---

# Your devices

The plugin makes one Indigo device for each sensor it hears from, named after it with **Ecowitt** in front, such as **Ecowitt Rain Sensor**. You can change the word in front with **Device Name Prefix** on the [Settings](settings.md) page, and you can rename any device yourself.

The readings follow the units you chose in **Plugins → Ecowitt Weather Station → Configure**, and a device that shows a unit, such as **Temperature Unit** or **Rain Unit**, tells you which one is in use.

Every device also shows:

| Shown as | What it means |
|---|---|
| **Last Update** | The date and time of the latest reading, such as `2026-09-27 09:15:04`. |
| **Device Online** | True while readings keep arriving. It turns false when a sensor sends nothing for longer than **Stale Data Timeout** — five minutes to start with — including a sensor that has sent nothing since the plugin last started. |

Each device below says whether it is **proven here**, meaning seen working on my HP2561 station, or **built from the documents, not yet proven**. The first time the plugin makes a device of a kind not yet proven, it logs one line asking for a report.

## Ecowitt Main Gateway

The gateway or console itself. The device list shows its **Connection Status**.

**Proven here** on the HP2561 console.

| Shown as | What it means |
|---|---|
| **Connection Status** | **Live** while readings arrive, **Stale** once nothing has arrived for longer than **Stale Data Timeout**, and **Offline** after three times that — 15 minutes to start with. |
| **Seconds Since Last Update** | How long ago the last upload arrived, brought up to date every minute. Until the first upload after the plugin starts, it counts from when the plugin started. |
| **Station Type** | The gateway's own name for its model and firmware. |
| **Model** | The gateway's model. |
| **Frequency** | The radio band its sensors use. |
| **Pass Key** | The gateway's own identity code, which it sends with every upload. You only need it for the **Expected PASSKEY** setting. |
| **Update Interval** | How often the gateway says it sends its readings. |
| **Runtime** | How long the gateway has been running, as the gateway counts it. |

Any other reading the gateway sends that has no place on one of the devices below also appears on the Main Gateway device, under a name made from the gateway's own label for it. So a sensor this plugin does not know about still shows up somewhere, and the Event Log has a line saying which new readings were added.

## Ecowitt Outdoor Sensor

The outdoor temperature and humidity sensor. The device list shows the temperature.

**Proven here** with the HP2561's WH65 outdoor array. A separate WH32 or WH26 outdoor sensor is built from the documents, not yet proven, and the first time the plugin makes an Outdoor Sensor fed by one it logs a line asking for a report.

| Shown as | What it means |
|---|---|
| **Temperature** | The outdoor air temperature. |
| **Humidity %** | The outdoor humidity. |
| **Dew Point** | The temperature at which dew would form. The plugin works it out from the temperature and humidity, unless the station sends its own figure, in which case it uses that. |
| **Feels Like (apparent temperature)** | How warm or cold it feels. At 27°C (80°F) and above it is the heat index, at 10°C (50°F) and below it is the wind chill worked out from the current wind speed, and in between it is the air temperature. |
| **Heat Index** | How warm it feels once the humidity is taken into account. Below about 27°C it stays close to the air temperature. |
| **Vapour Pressure Deficit (kPa)** | How dry the air is, in kilopascals, a figure gardeners and greenhouse growers use. |
| **Battery %** and **Battery Low** | See [Batteries](#batteries) below. |

## Ecowitt Indoor Sensor

The temperature, humidity and pressure sensor built into the gateway or console. The device list shows the temperature.

**Proven here.**

| Shown as | What it means |
|---|---|
| **Temperature** and **Humidity %** | Indoors, where the gateway sits. |
| **Absolute Pressure** | The air pressure the station measures where it sits. |
| **Relative Pressure** | The pressure as the station adjusts it, usually to sea level, which is the figure weather forecasts use. |

## Ecowitt Wind Sensor

The device list shows the wind speed.

**Proven here** with the WH65 outdoor array. The WS80, WS90, WS85 and WH68 arrays are built from the documents, not yet proven, and the first time the plugin makes a Wind Sensor fed by one of them it logs a line asking for a report.

| Shown as | What it means |
|---|---|
| **Wind Speed** | The wind speed now. |
| **Wind Gust** | The latest gust. |
| **Max Daily Gust** | The strongest gust so far today. |
| **Wind Direction (degrees)** | Where the wind is coming from, from 0 to 360. |
| **Wind Direction Cardinal** | The same as a compass point, such as `NE` or `WSW`. |
| **Wind Chill** | The station's own wind chill figure, filled in only if the station sends one. The Outdoor Sensor's **Feels Like** always includes a wind chill the plugin works out. |
| **Battery %** and **Battery Low** | The wind array's battery. A WS80, WS90, WS85 or WH68 reports its own. If more than one is paired, the plugin shows the WS90's or WS85's battery when that array's own readings show it is there; Ecowitt does not say which array the gateway takes the wind readings from in that case, so the figure may belong to the other one. A WH65 array shares one battery with the Outdoor and Rain Sensors, so all three show the same figure and only the Outdoor Sensor sends the low-battery Pushover. |

## Ecowitt Rain Sensor

The device list shows today's rain.

**Proven here** with the WH65 outdoor array's gauge. A separate WH40 gauge is built from the documents, not yet proven, and the first time the plugin makes a Rain Sensor fed by one it logs a line asking for a report.

With **Rain Units** set to inches, rain figures keep three decimals, so that light rain still shows.

| Shown as | What it means |
|---|---|
| **Rain Rate** | How hard it is raining now, per hour. **Rain Rate Unit** says which, such as mm/hr. |
| **Rain Event Total** | The rain since the current spell of rain began. |
| **Hourly Rain**, **Daily Rain**, **Weekly Rain**, **Monthly Rain**, **Yearly Rain** | The rain over each period, as the station counts it. |
| **Total Rain (all time)** | The station's running total. |
| **Battery %** and **Battery Low** | A WH40 gauge reports its own battery. The gauge on a WH65 array shares the array's battery with the Outdoor and Wind Sensors, so all three show the same figure and only the Outdoor Sensor sends the low-battery Pushover. |

## Ecowitt Solar/UV Sensor

The device list shows the UV index.

**Proven here.**

| Shown as | What it means |
|---|---|
| **Solar Radiation (W/m2)** | The strength of the sunshine, in watts per square metre. |
| **Light Level (lux)** | How bright it is outside, in lux. The gateway measures lux and turns it into watts per square metre by dividing by 126.7, so the plugin multiplies back. Use this one when a plugin or trigger asks for a light level. |
| **UV Index (0-15)** | The ultraviolet index, the same scale weather forecasts use. |

## Ecowitt Multi-Channel 1 to 8

One device for each extra temperature and humidity sensor, such as the WH31 or WN31, named by the channel it is set to. The device list shows the temperature.

**Built from the documents, not yet proven.** I have no multi-channel sensor here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

| Shown as | What it means |
|---|---|
| **Channel Number** | The channel the sensor is set to. |
| **Temperature** and **Humidity %** | Where the sensor sits. |
| **Battery %** and **Battery Low** | See [Batteries](#batteries). |

## Ecowitt Soil Sensor 1 to 16

One device for each soil moisture sensor, such as the WH51. The device list shows the moisture.

**Built from the documents, not yet proven.** I have no WH51 here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

| Shown as | What it means |
|---|---|
| **Sensor Number** | The channel the sensor is set to. |
| **Soil Moisture %** | How wet the soil is. |
| **Battery %** | The sensor's battery. Soil sensors have no **Battery Low** and do not send a Pushover message. |

## Ecowitt Soil Sensor 1 to 16 (WH52)

One device for each WH52 soil sensor, which also measures the soil's temperature and how well it conducts electricity. The device list shows the moisture. A WH51 set to the same channel number keeps its own **Ecowitt Soil Sensor**.

**Built from the documents, not yet proven.** I have no WH52 here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

| Shown as | What it means |
|---|---|
| **Sensor Number** | The channel the sensor is set to. |
| **Soil Moisture %** | How wet the soil is. |
| **Soil Temperature** | The temperature of the soil. |
| **Electrical Conductivity (uS/cm)** | How well the soil conducts electricity, which rises with the amount of fertiliser and salts in it. |
| **Battery %** | The sensor's battery. Like the other soil sensors, it has no **Battery Low** and does not send a Pushover message. |

## Ecowitt PM2.5 Sensor 1 to 4

One device for each particle sensor, such as the WH41 or WH43. The device list shows the PM2.5 reading.

**Built from the documents, not yet proven.** I have no particle sensor here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

| Shown as | What it means |
|---|---|
| **Sensor Number** | The channel the sensor is set to. |
| **PM2.5 (ug/m3)** | Fine dust and smoke in the air, in micrograms per cubic metre. |
| **PM2.5 24h Average** | The average over the last 24 hours. |
| **Battery %** and **Battery Low** | See [Batteries](#batteries). |

## Ecowitt WH45 Air Quality

The WH45 air quality monitor uses the same kind of device as the PM2.5 sensors, and fills in **PM2.5 (ug/m3)** with its **PM2.5 24h Average**, **PM10 (ug/m3)** — slightly larger dust — **CO2 (ppm)**, the carbon dioxide level in parts per million, and **Battery %** with **Battery Low**. A WH45 running from its USB lead shows its battery as 100%.

**Built from the documents, not yet proven.** I have no WH45 here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

## Ecowitt WH46 Air Quality

The WH46 air quality monitor. The device list shows the carbon dioxide level.

**Built from the documents, not yet proven.** I have no WH46 here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

| Shown as | What it means |
|---|---|
| **PM1**, **PM2.5**, **PM4** and **PM10 (ug/m3)** | Dust and smoke in the air, by particle size. |
| **CO2 (ppm)** | The carbon dioxide level, in parts per million, from the WH46 itself. Only if the upload has no WH46 reading does it show the display console's own carbon dioxide sensor, as it did before version 2.7.1. |
| **Temperature** | The temperature at the monitor, in the units you chose, with **Temperature Unit** beside it. |
| **Humidity %** | The humidity at the monitor. |

## Ecowitt Lightning Sensor

The WH57 lightning detector. The device list shows the strike count.

**Built from the documents, not yet proven.** I have no WH57 here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

| Shown as | What it means |
|---|---|
| **Lightning Strike Count** | The number of strikes the station has counted. |
| **Lightning Distance** | How far away the last strike was, in the distance unit you chose. |
| **Last Strike Time** | When the last strike happened, exactly as the station sends it. |
| **Battery %** and **Battery Low** | See [Batteries](#batteries). |

## Ecowitt Leak Sensor 1 to 4

One device for each water leak sensor, such as the WH55. The device list shows **No Leak** or **Leak Detected**.

**Built from the documents, not yet proven.** I have no leak sensor here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

| Shown as | What it means |
|---|---|
| **Sensor Number** | The channel the sensor is set to. |
| **Leak Status** | **No Leak** or **Leak Detected**. |
| **Leak Detected** | True when the sensor is wet, which is the one to use in a trigger. |
| **Battery %** and **Battery Low** | See [Batteries](#batteries). |

## Ecowitt Water Level Sensor 1 to 4

For the LDS01 or LDS04 laser sensor that measures the water in a tank, up to four of them. They only appear once you tick **Enable LDS Water Level** in the plugin's settings. The sensor on channel 1 is called **Ecowitt Water Level Sensor**, as it always has been, and the others **Ecowitt Water Level Sensor 2** to **4**. The device list shows how full the tank is.

If you have set the **Total Height** for a sensor in the Ecowitt app, the gateway sends the depth it works out from it, and the plugin uses the gateway's figures for that sensor. If you have not, the plugin works the depth out from **Tank Height** in its own settings.

**Built from the documents, not yet proven.** I have no water level sensor here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

| Shown as | What it means |
|---|---|
| **Distance to Surface (mm)** | How far the sensor is from the water, in millimetres. |
| **Water Level (mm)** | How deep the water is. |
| **Water Level (%)** | How full the tank is. |
| **Tank Height (mm)** | The tank height in use: the Total Height from the Ecowitt app, or **Tank Height** from the settings. |
| **Battery %** and **Battery Low** | See [Batteries](#batteries). |

## Ecowitt WN38 WBGT Sensor

The WN38 black globe thermometer, which measures heat stress. The device list shows the heat stress index.

**Built from the documents, not yet proven.** I have no WN38 here, so this device was built from Ecowitt's documents and from uploads other people have recorded. If a reading is missing or looks wrong, please tell me on the [GitHub page](https://github.com/Highsteads/Ecowitt/issues) and include one upload from the log, which you can see by ticking **Enable Debug Logging** in the settings.

| Shown as | What it means |
|---|---|
| **Black Globe Temperature** | The temperature inside the black globe, which takes the sun's heat into account. |
| **WBGT Heat Stress Index** | The wet-bulb globe temperature, the figure used to judge whether it is safe to work or exercise in the heat. |

## Batteries

Ecowitt sensors report their batteries in three different ways — some only say "good" or "low", some give a level from 0 to 5, and some give the battery's voltage. The plugin turns each of these into a percentage in **Battery %**, so a sensor that only says "good" or "low" shows 100% or 0%.

A water level sensor reports its pack of eight AA cells in volts, about 3.2 volts when fresh. If it ever sends a figure too low to be that pack, the plugin leaves **Battery %** as it was rather than show a flat battery and send a false alert.

**Battery Low** turns true when the percentage is at or below **Battery Low Threshold** in the settings, 20% to start with. If you tick **Enable Pushover Alerts**, you get one Pushover message when a battery goes low, and another only after it has recovered and gone low again.
