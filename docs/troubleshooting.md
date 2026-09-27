---
title: When something goes wrong
nav_order: 8
---

# When something goes wrong

Each section starts with what you see, then what it means and what to do.

## No devices appear

No readings are reaching the plugin, or the plugin is not accepting them.

- Choose **Plugins → Ecowitt Weather Station → Show Plugin Info** and check the **Point Gateway At** line. The address, port and path must match what you typed into the WS View Plus app under **Customized**, and **Protocol** there must be **Ecowitt**.
- Check the **HTTP Server** line on the same report says **running**. If it says **STOPPED**, see the next section.
- Check **Listen Address** in the plugin's settings is **All Network Interfaces**.
- Check **Auto-Create Devices** is ticked.
- If you have filled in **Expected PASSKEY**, or put a pass key in `IndigoSecrets.py`, check it matches your gateway's. The plugin quietly ignores uploads with a different one. Tick **Enable Debug Logging** and the log says each time it turns one away.
- Tick **Log Raw POST Data** for a minute. If no uploads appear in the log, the gateway is not sending to this Mac. Untick it again afterwards.

## The log says "HTTP server fatal error ... is port 8088 already in use?"

Something else on the Mac is already using that port, so the plugin cannot listen for readings. Choose another number, such as 8089, in **HTTP Server Port**, click **Save**, and change the port in the WS View Plus app to match.

## A sensor I own has no device

The gateway is not including that sensor's readings in its upload, or this plugin does not know that sensor.

- Check the sensor shows readings in the WS View Plus app. If it does not, the gateway has not heard from it either.
- For a water level sensor, tick **Enable LDS Water Level** in the settings.
- Look at the **Ecowitt Main Gateway** device. Readings the plugin does not have a device for appear there under the gateway's own names for them.
- Tick **Log Raw POST Data** to see every reading in the upload, and untick it again afterwards. If the sensor's readings are there but no device appears, please raise an issue on GitHub with those lines.

## A device shows a reading that never changes

- Check its **Device Online** and **Last Update**. If **Last Update** has stopped moving, the sensor has stopped reporting — usually a flat battery or a sensor out of range of the gateway.
- **Wind Chill** on the Wind Sensor only fills in if your station sends its own wind chill figure. Use **Feels Like** on the Outdoor Sensor instead, which the plugin works out.

## The log says "No data from ... — marking offline"

That device has sent nothing for longer than **Stale Data Timeout**. Check the sensor's battery and that it is within range of the gateway. If it is the **Ecowitt Main Gateway**, check the gateway has power and is on your Wi-Fi. The device comes back online by itself when its next reading arrives.

If the warning says **since the plugin started**, nothing at all has arrived from that sensor since Indigo last started the plugin. After updating to 2.6.0 you may see this for an old **Ecowitt Soil Sensor** device that a WH52 used to share. That one will not report again, so delete it.

## The Main Gateway shows Stale or Offline

No upload has arrived for longer than **Stale Data Timeout** (Stale) or three times that (Offline). Check the gateway has power and is on your Wi-Fi, and that the Indigo Mac still has the address set in the WS View Plus app.

## The log says "The weather station ... dropped one upload part-way through"

The gateway gave up on one upload and the next one follows a few seconds later, so nothing needs doing. If it happens every few minutes, check the gateway's Wi-Fi signal.

## A low battery Pushover message did not arrive

- Check **Enable Pushover Alerts** is ticked in the settings.
- Check the Pushover plugin is installed and enabled. If it is not, the log says **Pushover plugin is not enabled — cannot send alert**.
- Soil sensors do not send these messages. Use a trigger on their **Battery %** instead, as [Triggers and control pages](triggers.md) explains.
- The message goes once each time a battery goes low. A battery that stays low does not send another.

## A device I deleted came back

The plugin makes a device for every sensor it hears from. Untick **Auto-Create Devices** in the settings before you delete a device you do not want.

## I have two soil devices with the same number

Before version 2.6.0 a WH52 soil sensor got both an **Ecowitt Soil Sensor** device and an **Ecowitt Soil Sensor (WH52)** device with the same number. It now gets only the WH52 one, which carries everything. The older **Ecowitt Soil Sensor** device stops updating and shows **Device Online** as false, so you can delete it.

## The readings are in the wrong units

Change them under **Unit Preferences** in **Plugins → Ecowitt Weather Station → Configure**, click **Save**, then choose **Plugins → Ecowitt Weather Station → Refresh All Devices** to see the change straight away.

## Still stuck?

Choose **Plugins → Ecowitt Weather Station → Show Plugin Info**, copy the lines it writes to the Event Log, and post them on the [Indigo forum](https://forums.indigodomo.com) with a description of what you see. You can also [raise an issue on GitHub](https://github.com/Highsteads/Ecowitt/issues).
