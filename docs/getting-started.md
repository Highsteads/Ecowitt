---
title: Getting started
nav_order: 2
---

# Getting started

This takes about ten minutes, and you only do it once.

## What you need

- Indigo 2023.2 or later, on a Mac that is on the same home network as your weather station's gateway.
- An Ecowitt gateway or display console already joined to your Wi-Fi, with its sensors paired to it.
- The **WS View Plus** app on your phone, which is where you tell the gateway to send its readings to Indigo.
- The **network address** of the Mac that runs Indigo. This is the set of four numbers separated by dots, such as `192.168.1.20`. You can find it in **System Settings → Network** on that Mac, and the plugin also writes it to the Event Log for you when it starts.

It helps to ask your router to keep giving the Indigo Mac the same address, which most routers call a **reserved address** or **DHCP reservation**. The gateway sends its readings to that address, so if it changes the readings stop arriving.

## 1. Install the plugin

1. Go to the [Releases page](https://github.com/Highsteads/Ecowitt/releases/latest) and download `Ecowitt.indigoPlugin.zip`
2. Unzip the downloaded file — you will get `Ecowitt.indigoPlugin`
3. Double-click `Ecowitt.indigoPlugin` — Indigo will install it automatically

Indigo asks whether to enable the plugin. Say yes.

## 2. Choose your units

Open **Plugins → Ecowitt Weather Station → Configure**.

Under **Unit Preferences**, choose the units you want for temperature, wind speed, pressure, rain and distance, and how many decimal places to show. Leave everything else as it is to start with, and click **Save**. Every setting is explained on the [Settings](settings.md) page.

When the plugin starts, the Event Log has a line starting **Gateway settings:** which gives the exact address, port and path to type into the weather station in the next step. You can see the same thing at any time with **Plugins → Ecowitt Weather Station → Show Plugin Info**, on the line **Point Gateway At**.

## 3. Point the weather station at Indigo

1. Open the **WS View Plus** app on your phone.
2. Go to **Menu → Device List**, choose your gateway, then **More → Weather Services → Customized**.
3. Set:
   - **Protocol** — **Ecowitt**
   - **Server IP** — the network address of the Indigo Mac
   - **Path** — `/data/report/`
   - **Port** — `8088`, or whatever you set in **HTTP Server Port** in the plugin
   - **Upload Interval** — how often, in seconds, the gateway sends its readings. Between 30 and 60 seconds suits most people.
4. Save.

## 4. Check it works

When the next upload arrives, the plugin creates a device for each sensor it hears from and puts them in the folder chosen in **Device Folder**, or at the top of the device list if you left it on Root. The Event Log has a line for each one, such as **Creating device: Ecowitt Outdoor Sensor**. The first device is always **Ecowitt Main Gateway**, which shows **Live** in the device list while readings keep arriving.

A sensor that is paired with the gateway but has nothing to report yet, or that the gateway does not include in its upload, gets its device the first time its readings appear.

If nothing appears after a couple of upload intervals, the [When something goes wrong](troubleshooting.md) page goes through the usual causes.

## 5. Name your devices

Rename the devices to suit your house — "Multi-Channel 3" is more use as "Dining Room". The plugin finds each device by the sensor it belongs to, not by its name, so renaming it or moving it to another folder does not break anything.
