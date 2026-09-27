---
title: How it works
nav_order: 4
---

# How it works

You do not need to know any of this to use the plugin. It is here for anyone who likes to know what is going on.

## The station sends, the plugin listens

The plugin never asks the weather station for anything. Instead, every upload interval the gateway sends all its readings in one message to the Mac that runs Indigo, on the port set in **HTTP Server Port**, 8088 to start with. The plugin listens on that port, reads each message as it arrives, and brings every device up to date from it.

Now and then the gateway gives up on one upload part-way through. The next one arrives a few seconds later with nothing lost, so the plugin writes a warning to the Event Log rather than an error.

## Making the devices

The first time a sensor's readings appear in an upload, the plugin creates a device for it, as long as **Auto-Create Devices** is ticked. It gives each device a short fixed label, which Indigo shows in the device's **Address** column, and uses that label to find the device again every time.

- **You can rename a device or move it to another folder,** and the plugin still finds it.
- **Devices made by a version before 2.5.4** had no label, so the plugin finds each one by its name the first time it sees it, adds the label, and says so in the Event Log. From then on it is safe to rename.
- **If you delete a device,** the plugin makes a new one at the next upload. Untick **Auto-Create Devices** first if you want it to stay gone.

## Readings the station does not send

Several useful figures are not in the station's readings, so the plugin works them out from the ones that are:

- **Dew point** — from the outdoor temperature and humidity. If a station does send its own dew point, the plugin uses that instead.
- **Feels like** — the heat index when it is warm, the wind chill when it is cold, and the air temperature in between, using the same method as the United States National Weather Service.
- **Heat index** — from the outdoor temperature and humidity.
- **Vapour pressure deficit** — from the outdoor temperature and humidity.

## Noticing when the station goes quiet

Once a minute the plugin checks how long it has been since each device last heard from its sensor. A device that has heard nothing since the plugin last started is counted from when the plugin started.

- When a sensor has sent nothing for longer than **Stale Data Timeout**, its **Device Online** turns false and the Event Log has one warning saying so. It turns true again as soon as a reading arrives.
- The Main Gateway's **Connection Status** reads **Live**, **Stale** once the gateway has been quiet for longer than **Stale Data Timeout**, and **Offline** after three times that. Its **Seconds Since Last Update** counts up every minute in between.

## Keeping SQL Logger's history useful

If you use Indigo's SQL Logger to keep a history of your devices, it saves a row every time a device changes. Because every device's **Last Update** changes with every upload, that would mean a row every few seconds for each device even when no reading had moved.

So when a device starts, the plugin adds **Last Update** to that device's list of things SQL Logger should skip, and on the Main Gateway **Runtime** and **Seconds Since Last Update** as well. The real readings — temperature, wind, rain and the rest — are kept exactly as before. Anything you had already asked SQL Logger to skip stays in the list, and a device you had told SQL Logger to ignore altogether is left alone.

## Choosing which gateway to listen to

The plugin makes one set of devices. If another Ecowitt gateway on your network starts sending to the same Mac, its readings would land on the same devices. To stop that, put your own gateway's pass key in **Expected PASSKEY**, and the plugin ignores every upload that does not carry it. The Main Gateway device shows the pass key under **Pass Key**.

## What goes in the log

The Event Log shows the plugin starting and stopping, the address to give your gateway, each device it creates, a sensor that goes quiet, a low battery alert it has sent, and anything that goes wrong. The settings under **Logging and Debug** add more detail when you are chasing a problem.
