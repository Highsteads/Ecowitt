---
title: Settings
nav_order: 6
---

# Settings

## The plugin's settings

Open these with **Plugins → Ecowitt Weather Station → Configure**. They apply to every device. A change takes effect as soon as you click **Save**, and a change of units shows from the next upload.

### HTTP Server Configuration

| Setting | What it does |
|---|---|
| **Indigo Server IP Address** | The network address of the Mac that runs Indigo, such as `192.168.1.20`. You can leave it blank, and the plugin works the address out itself. It is only used to tell you, in the Event Log and in **Show Plugin Info**, what to type into your weather station. |
| **HTTP Server Port** | The port number the plugin listens on, 8088 to start with, and anything from 1024 to 65535. It must match the port set in your weather station. Only change it if something else on the Mac already uses 8088. |
| **Listen Address** | Leave it on **All Network Interfaces**. **Localhost Only** accepts readings only from the Mac itself, so a weather station on your network cannot reach it. |

### Unit Preferences

| Setting | What it does |
|---|---|
| **Temperature Units** | Celsius or Fahrenheit. Celsius to start with. |
| **Wind Speed Units** | Miles per hour, kilometres per hour, metres per second or knots. Kilometres per hour to start with. |
| **Pressure Units** | Inches of mercury, hectopascals, millibars or millimetres of mercury. Hectopascals to start with. |
| **Rain Units** | Inches or millimetres. Millimetres to start with. |
| **Distance Units** | Kilometres or miles, for how far away lightning struck. Kilometres to start with. |
| **Decimal Places** | 0, 1 or 2 decimal places for temperature, wind, pressure, rain, lightning distance and solar radiation. 1 to start with. Rain kept in inches always keeps three decimals, because a tenth of an inch is about 2.5 mm. |

### Device Settings

| Setting | What it does |
|---|---|
| **Auto-Create Devices** | Ticked, the plugin makes a device for each new sensor it hears from. Unticked, it only updates the devices you already have. It is ticked to start with. |
| **Device Folder** | The Indigo folder new devices go in. **Root** puts them at the top of the device list. |
| **Device Name Prefix** | The word put in front of each new device's name, **Ecowitt** to start with. It cannot be left blank. It only affects devices made from now on. |
| **Include Station ID in Name** | Adds the last six characters of your gateway's pass key, in square brackets, to the name of every new device. It changes names only. It does not keep two gateways' readings apart, which is what **Expected PASSKEY** is for. Unticked to start with. |

### Data Processing

| Setting | What it does |
|---|---|
| **Stale Data Timeout (seconds)** | How long a sensor can go without sending a reading before the plugin marks it offline. 300 seconds, five minutes, to start with, and no less than 60. The Main Gateway shows **Offline** after three times this. |
| **Battery Low Threshold (%)** | A battery at or below this percentage counts as low, from 0 to 100. 20% to start with. |
| **Expected Update Interval (seconds)** | A note of how often your gateway sends its readings, 30 to start with. The plugin does not use it for anything else. |
| **Expected PASSKEY (optional)** | Leave it blank to accept readings from any gateway. Fill it in with your gateway's pass key, which the Main Gateway device shows under **Pass Key**, and the plugin ignores uploads from any other gateway. |

### Pushover Battery Alerts

| Setting | What it does |
|---|---|
| **Enable Pushover Alerts** | Ticked, you get a Pushover message titled **Ecowitt Low Battery** when a sensor's battery goes low, once each time it goes low. It needs the Pushover plugin installed and enabled. Unticked to start with. Soil sensors do not send these messages. |
| **Pushover Device Name** | The name of one of your devices in Pushover, such as your phone, to send the message to. Leave it blank to send to all of them. |

### LDS01 / LDS04 Water Level Sensor

| Setting | What it does |
|---|---|
| **Enable LDS Water Level** | Tick this if you have an LDS01 or LDS04 laser sensor measuring the water in a tank. Unticked to start with. |
| **Tank Height (mm)** | The inside height of the tank in millimetres, 1000 to start with. The plugin uses it to turn the sensor's distance to the water into a depth and a percentage. It must be more than 0. A sensor with its **Total Height** set in the Ecowitt app uses that instead, and this setting covers every sensor that has not. |

### Logging and Debug

| Setting | What it does |
|---|---|
| **Enable Timestamp in Logs** | Starts each line the plugin writes to the log with the time to the thousandth of a second, which helps when lining events up. Ticked to start with. |
| **Enable Debug Logging** | Adds detail about each upload and how the plugin handled it. Only useful when chasing a problem, as it adds a lot of lines. |
| **Log Raw POST Data** | Writes every upload to the log exactly as the gateway sent it, with every reading in it. Use it to see whether the gateway is sending a sensor's readings at all. |
| **Log Device State Updates** | Adds a line each time a device is brought up to date. With a short upload interval this adds a great many lines. |

The bottom of the dialog repeats the steps for setting up the gateway, which the [Getting started](getting-started.md) page covers in full.

### Keeping the pass key in one file

If you run several of my plugins, you can keep settings like this in one shared file instead of typing them into each plugin. The file is called `IndigoSecrets.py` and lives in `/Library/Application Support/Perceptive Automation/`.

A blank copy, `IndigoSecrets_example.py`, comes inside the plugin. To reach it, right-click `Ecowitt.indigoPlugin`, choose **Show Package Contents**, and open **Contents** and then **Server Plugin**. Copy it to `/Library/Application Support/Perceptive Automation/`, rename it `IndigoSecrets.py`, and fill in the line `ECOWITT_PASSKEY = ""` with your gateway's pass key between the quotes.

When the file has a pass key, it is used, whatever the **Expected PASSKEY** box says. The plugin reads the file when it starts, so restart the plugin after changing it. This plugin needs nothing else from the file.

## Each device's settings

Ecowitt devices have no settings of their own. Everything is set once for the whole plugin, in the dialog above.
