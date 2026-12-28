---
title: Version history
nav_order: 9
---

# Version history

The newest version is at the top.

## 2.7.3 — 28 December 2026

- **Refresh All Devices keeps the real times.** It wrote the last upload to Indigo again as if it had just arrived, so a gateway that had been silent for an hour looked live. Now each device keeps the time it was really last heard from, and a refresh can no longer put old readings over an upload that arrives at the same moment.
- **Only a definite dry reading clears a leak.** Anything a leak sensor sent that was not a plain "wet" was taken as dry, garbled data too. Now a leak is set by 1 and cleared by 0, and anything else keeps the last reading and says so in the log. This has been tested with made-up data, not on a real leak sensor.

## 2.7.2 — 22 December 2026

If your rain units are inches, rain figures now keep three decimals, so light rain shows instead of reading dry. Millimetres are unchanged. Readings already recorded cannot be improved.

## 2.7.1 — 7 December 2026

The plugin now reads the readings under the names Ecowitt gateways really send. Several sensors were looked for under names that no gateway I could find uses, so their devices never appeared or had readings missing. The names the plugin read before are still read, so nothing that works today stops.

- **PM2.5 sensors** (WH41, WH43) appear, with their 24-hour average.
- **Leak sensors** (WH55) appear.
- **WH52 soil sensors** appear with their moisture, temperature, conductivity and battery. A WH51 on the same channel number keeps its own device.
- **Water level sensors** (LDS01) appear, up to four of them. Where you have set the Total Height in the Ecowitt app, the plugin uses the gateway's own depth and height. The battery percentage now follows the sensor's pack of eight AA cells, so a flat pack shows as low instead of full.
- The **WH46** shows its own carbon dioxide reading rather than the display console's. The **WH45** gains its 24-hour PM2.5 average and its battery.
- The **WS90** and **WS85** batteries show on the Wind Sensor. Where a gateway has more than one wind array paired, the Wind Sensor shows the WS90's or WS85's battery when that array's own readings show it is paired.
- The **Wind** and **Rain Sensors** on a WH65 outdoor array show the array's battery, which they share with the Outdoor Sensor, instead of 0. Only the Outdoor Sensor sends the low-battery Pushover for it, so one flat battery gives one message.
- A water level sensor battery figure too low to be its pack of AA cells is no longer shown as a flat battery: the plugin leaves the battery as it was and sends no alert.
- Every sensor in the [guide](devices.md) and the README is now marked **proven here** or **built from the documents, not yet proven**. The proven ones are the gateway, Outdoor, Indoor, Wind, Rain and Solar/UV Sensors on my HP2561 station.

I have none of the other sensors, so they are built from Ecowitt's documents and uploads other people have recorded, not yet proven. When the plugin makes a device for one of them for the first time, including a Wind Sensor fed by a WS80, WS90, WS85 or WH68, a Rain Sensor fed by a WH40 or an Outdoor Sensor fed by a WH32 or WH26, the log asks you to tell me how it went.

## 2.7.0 — 3 December 2026

The **Ecowitt Solar/UV Sensor** has a new reading, **Light Level (lux)**. The gateway measures light in lux and reports it as solar radiation by dividing by 126.7, so the plugin multiplies back to give the lux the sensor saw. Anything that wants a light level in lux, such as another plugin's light sensor setting or a trigger, can now use your weather station. Existing devices pick it up at the next upload, with no need to recreate them.

## 2.6.1 — 30 November 2026

Housekeeping only: nothing changes in how the plugin works. The test files moved out of the plugin bundle into the repository's tests folder, so the bundle holds only what Indigo runs.

## 2.6.0 — 27 September 2026

A handful of fixes found while writing the guide.

- A WH52 soil sensor gets one device, not two. It also sends the moisture reading an ordinary soil sensor does, so the plugin made an **Ecowitt Soil Sensor** for it as well as the WH52 one. It now makes only the WH52 device, which shows the battery too. If you already have the extra device, it stops updating and you can delete it whenever you like.
- The WH46 air quality monitor's temperature follows your **Temperature Units**, with a **Temperature Unit** beside it, like every other device.
- **Include Station ID in Name** adds the pass key's last six characters to the name of every new device, not just the Outdoor and Wind sensors. It only changes names, and the help text now says so, because it never did keep two gateways' readings apart. **Expected PASSKEY** is the setting for that.
- A sensor that sends nothing at all after the plugin restarts now shows **Device Online** as false once **Stale Data Timeout** has passed, with one warning in the log, instead of staying online for good. The Main Gateway's **Connection Status** does the same.
- The WH45, WH46, WH52 and WN38 warn again the second time they go quiet. Before, the "no data" warning only ever appeared once for them until the plugin restarted.
- The Rain Sensor's **Rain Rate Unit** shows the unit, such as mm/hr. It was always empty.
- The settings dialog says the log times are to the thousandth of a second, which they are.

## 2.5.7 — 23 September 2026

A dropped upload is a warning, not an error. Now and then the gateway gives up on one upload part-way through and the next one arrives a few seconds later with nothing lost. The plugin logged each of these as an error, which set off error alerts for something that needs no attention. They now log as a warning that says what happened. Any other fault still logs as an error.

## 2.5.6 — 23 September 2026

SQL Logger no longer saves a history row for every upload. Every device's **Last Update** changes with each upload, and SQL Logger was saving a row for that alone, about 10,000 a day for each sensor even when nothing had changed. The plugin now tells SQL Logger to skip **Last Update** on every device, and the gateway's **Runtime** and **Seconds Since Last Update** too. Real readings are logged exactly as before, anything you had already told SQL Logger to skip is kept, and existing history is untouched.

## 2.5.5 — 13 September 2026

The Main Gateway's **Last Update** is in local time. It showed the time straight from the gateway's report, which is in Universal Time and arrived with a `+` where the space should be, so through British Summer Time it read an hour behind every other device, which looked like a gateway that had stopped. The gateway's clock was right all along.

## 2.5.4 — 13 September 2026

Renaming a device no longer leaves you with a duplicate. The plugin found its devices by name, so once you renamed one it could not find it, the next reading made a second device, and the renamed one stopped on its last reading. It now finds each device by a fixed label that never changes. Devices made before this version get the label the first time the plugin sees them.

## 2.5.3 — 11 September 2026

The plugin's note of where it lives on GitHub uses the same spelling as other Indigo plugins. Nothing else changed.

## 2.5.2 — 11 September 2026

The **About** item in the plugin's menu opens this project's page. It pointed at a page that does not exist before.

## 2.5.1 — 7 September 2026

The settings dialog fits its window. Some of the help text beside the settings was too long to wrap, which stretched the dialog so the text was cut off mid-sentence. It now wraps. No setting or behaviour changed.

## 2.5.0 — 17 August 2026

The outdoor **Dew Point** is a real reading. It had always come from a figure the station never sends, so it sat at 0, which looks like a reading rather than a gap. The plugin now works it out from the temperature and humidity, to about a third of a degree, and leaves it alone when those cannot give an answer. A station that sends its own dew point still wins.

## 2.4.2 — 21 July 2026

Log lines no longer come out with the time printed twice, and a log line with a mistake in it keeps its details rather than losing them.

## 2.4.1 — 21 July 2026

Warnings and errors appear in the Event Log as warnings and errors. Before, they all appeared as ordinary lines.

## 2.4.0 — 18 July 2026

- A battery that goes low, is replaced, and goes low again sends a second Pushover message. Before, only the first was sent until the plugin was restarted.
- One faulty sensor channel no longer stops the other channels of the same kind updating.
- The Main Gateway's **Connection Status** reads **Offline** when the station has stopped sending, as well as **Live** and **Stale**.
- If the plugin cannot listen for readings, because the port is already in use, it reports that it is stopped instead of claiming it is running.
- **Show Plugin Info** shows the exact address to give your weather station.

## 2.3.0 — 18 July 2026

- A number setting left blank no longer stops the plugin loading. It uses the usual value instead.
- Batteries read correctly on every kind of sensor. A flat battery on a PM2.5, leak or lightning sensor used to show as 100% and never raised a low battery message.
- An upload that arrives in pieces is read in full, so no readings are lost.
- One faulty sensor no longer stops the others in the same upload updating.
- Soil sensors can use up to 16 channels.
- **Battery Low Threshold** is a percentage from 0 to 100, 20 to start with, and works the same for every sensor.

## 2.2.6 — 15 June 2026

The Outdoor Sensor shows **Feels Like** and **Heat Index**, worked out from the temperature, humidity and wind.

## 2.2.5 — 10 June 2026

A tidy-up of the code. Nothing you would notice changed.

## 2.2.4 — 5 June 2026

- Low battery Pushover messages are sent. Before, every one failed.
- A message that fails to send is tried again rather than given up on.
- A water level sensor's battery reading no longer stops its update.

## 2.2.3 — 25 May 2026

Devices no longer restart each time the plugin stores a note against them.

## 2.2.2 — 23 May 2026

Every line the plugin writes to the log carries the time to the thousandth of a second, and the menu item that turns it off, which was **Toggle Timestamp Logging**, is now **Toggle Timestamps in Log (on/off)**.

## 2.2.1 — 22 May 2026

The pass key for **Expected PASSKEY** can be kept in `IndigoSecrets.py`, and the file wins over the setting.

## 2.2.0 — 22 May 2026

- The Main Gateway shows **Connection Status** and **Seconds Since Last Update**, and the device list shows its Connection Status.
- New **Expected PASSKEY** setting, to accept readings from one gateway only.
- From this version the plugin needs Indigo 2023.2 or later.

## 2.1.1 — 13 May 2026

New **Show Plugin Info** menu item, and **Show Plugin Status** gives the right version number.

## 2.1.0 — 10 May 2026

- **Battery %** shows a real percentage. Before, it showed 0% or 1%, and healthy soil, leak and PM2.5 sensors sent constant low battery messages.
- Every reading the gateway sends that has no device of its own appears on the Main Gateway device.

## 2.0.0 — 10 May 2026

The first version published on GitHub.
