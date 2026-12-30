# LineageOS for the Lenovo Smart Display

LineageOS 18.1 (Android 11) for the Lenovo Smart Display 8 and 10. It turns the display into a wall panel and voice assistant for Home Assistant with [Kiosk Satellite](https://github.com/jxlarrea/kiosk-satellite), or into a plain Android tablet.

## Install

**Download the installer, `lenlin`:** [Windows](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/releases/download/installer/lenlin-windows-x86_64.zip) · [Mac (M1 or newer)](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/releases/download/installer/lenlin-macos-arm64.zip) · [Linux](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/releases/download/installer/lenlin-linux-x86_64.zip)

**Then follow the [installation guide](docs/installer/GUIDE.md).** It takes about 20 minutes and a USB data cable. The installer downloads LineageOS itself and tells you each time it needs you at the display.

> [!CAUTION]
> Installing erases everything on the display.

| Display | On the label | Status |
|---|---|---|
| Smart Display 8 | SD-8501F | Works, on several owners' displays |
| Smart Display 10 | SD-X701B | Works. Nobody has reported using the installer straight from Lenovo's own system yet |
| Smart Display M10 (Japan) | SD-X501F | Not tried. The installer stops |

Other Lenovo devices, such as the ThinkSmart View, are not supported.

## Guides

| | |
|---|---|
| [Installer](docs/installer/GUIDE.md) | Installing, every command and option, going back to Lenovo's system |
| [USB setup](docs/installer/drivers.md) | Drivers for Windows, rules for Linux |
| [Using the display](docs/lenovo-smart-display.md) | Sound, Bluetooth, network, `adb` and the display's own commands |
| [Amazon's wake words](docs/wake-word.md) | "Alexa", "Computer" and others, with your own files |
| [More storage](docs/lenovo-smart-display-8-repartition.md) | Twice the space for apps and files, optional |
| [Recovery](docs/lenovo-smart-display-8-recovery.md) | TWRP, and installing an update by hand |
| [Updates without internet](docs/offline-updates.md) | From a folder on your own server |
| [Installing by hand](docs/install-by-hand.md) | With `fastboot`, without the installer |
| [Building](docs/building.md) | Making the image yourself |
| [Changelog](CHANGELOG-amber.md) | What changed in each release, and the known gaps |

## What works

- Screen, touch and automatic rotation
- Speaker, microphones and the microphone switch
- Volume buttons
- Wi-Fi and Bluetooth, including headphones and speakers
- Camera
- Motion, light and proximity sensors
- Video decoding in hardware, up to 1080p
- Amazon's wake word engine, if you add [your own files](docs/wake-word.md)
- System updates from Home Assistant, Kiosk Satellite or Android's own Updater

## Updates

A new release shows up as the display's **Firmware** update in Home Assistant, and in Kiosk Satellite's remote admin under **About > System**. Install it from either place. Without Kiosk Satellite, it is in **Settings > System > Updater**.

The display downloads the release, checks its signature, restarts into its recovery to install it and starts again. Your apps and settings stay.

**Keep about 460 MB of user storage free:** the update is downloaded there first, on every display. With Lenovo's partitions you have about 1 GB in total, and about 2.1 GB after [repartitioning](docs/lenovo-smart-display-8-repartition.md). [More about updates and space](docs/lenovo-smart-display.md#free-space-for-updates)

## Common questions

**Can I go back to Lenovo's system?** Yes, if you let the installer copy it first. See [Going back to Lenovo's system](docs/installer/GUIDE.md#going-back-to-lenovos-system). That command has not been tried on a real display yet.

**I have the earlier Android 8.1 version. Can I upgrade?** Yes, with the same installer. It finds out what the display runs. Export Kiosk Satellite's settings first.

**Does Netflix work?** No. Netflix only supports devices that are [Play Protect certified](https://help.netflix.com/en/node/57688). Google gives that approval to a manufacturer for its own system, so a custom ROM can't have it. There's no key, file or Widevine zip that fixes this, so please don't flash one: it could stop the display from starting.

**Can I cast Netflix to it?** No. Netflix only casts to [certain Google Cast devices](https://help.netflix.com/en/node/49), and Casting Helper can't act as one.

**What about other apps with protected video?** Widevine (L3) is included. It's for other apps and websites with protected video, usually in standard definition. Whether a particular app works is up to that app.

**Something is wrong. What now?** See [If something goes wrong](docs/installer/GUIDE.md#if-something-goes-wrong), or [open an issue](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/issues/new).

## Credits

This is a port of jxlarrea's [LineageOS Echo Kiosk Satellite Edition](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite). The code for the Echos is still here so that its new releases can be merged. [Everyone else](docs/credits.md).

[<img src="https://github.com/user-attachments/assets/2d889b1b-d810-42e5-834c-73a92b9e0966" width="25%">](https://buymeacoffee.com/hfaumogyb)
