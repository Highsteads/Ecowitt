---
title: Triggers and control pages
nav_order: 5
---

# Triggers and control pages

The plugin has no actions or triggers of its own. Its devices work with Indigo's own triggers, control pages and variables in the usual way, using the names shown on the [Your devices](devices.md) page.

## Triggers

To run something when a reading changes, create a new trigger, set its type to **Device State Changed**, choose the Ecowitt device, and pick the reading from the list. Some examples:

- **A leak.** Choose an **Ecowitt Leak Sensor**, pick **Leak Detected**, and set it to run when it becomes true — then send yourself a message, or switch off a pump.
- **A flat battery.** Choose any device that has **Battery Low**, and run your trigger when it becomes true. If you only want a Pushover message, the plugin can send that itself — see **Enable Pushover Alerts** on the [Settings](settings.md) page.
- **The station has stopped.** Choose **Ecowitt Main Gateway**, pick **Connection Status**, and run your trigger when it becomes **Offline**.
- **Wind or rain.** Choose **Ecowitt Wind Sensor** and **Wind Gust**, or **Ecowitt Rain Sensor** and **Rain Rate**, and run your trigger when it goes above the figure you choose — to bring in a parasol, or hold off the garden watering.

## Control pages

Every reading can go on a control page. Add a device state to the page, choose the Ecowitt device, and pick the reading by the same name. Pair a reading with its unit — **Temperature** with **Temperature Unit**, say — if you want the unit shown beside it.

## History

Indigo's SQL Logger keeps a history of every reading, which you can then chart. The plugin keeps SQL Logger from saving a row for every upload when nothing has changed, as [How it works](how-it-works.md) explains.
