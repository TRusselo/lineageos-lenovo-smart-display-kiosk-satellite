# Installing LineageOS on a Lenovo Smart Display 8

`lenlin` (LENovo LINeage) does the whole installation from your computer. It tells you each time it needs you at the display. If anything goes wrong, run the same command again: it goes on where it stopped.

It starts from either system:
- **Lenovo's own system**, as the display came.
- **The Android 8.1 system** of the earlier [display project](https://github.com/TRusselo/lenovo-display-ha-kiosk).

It is for the 8-inch display (**SD-8501F** on the label). The 10-inch one (**SD-X701F**) it only takes while it already runs LineageOS from this project, for `lenlin repartition` and updates; it refuses to install on it from Lenovo's system.

> [!CAUTION]
> **It erases everything on the display.** The code and docs were written by an AI (Claude) with the author, and there is no warranty.

## 1. What you need

- A USB **data** cable. Many cables only charge.
- A Windows 10 or 11 PC, a Mac with an M1 chip or newer, or a Linux PC, with 6 GB free. Copying Lenovo's system takes 3 GB more.
- About 20 minutes, or 30 with the copy.

The display's USB-C port is under the rubber cover on its back. The plug points straight down, so let that end of the display hang over the edge of a table.

<img width="500" alt="The back of the display: the USB cable is plugged in under the Lenovo logo and hangs over the edge of the table" src="usb-cable.jpeg" />

## 2. Download it

| Your computer | Download |
|---|---|
| Windows | [lenlin-windows-x86_64.zip](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/releases/download/installer/lenlin-windows-x86_64.zip) |
| Mac | [lenlin-macos-arm64.zip](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/releases/download/installer/lenlin-macos-arm64.zip) |
| Linux | [lenlin-linux-x86_64.zip](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/releases/download/installer/lenlin-linux-x86_64.zip) |

Unzip it into a folder of its own. Do the one-time [USB setup](drivers.md) on Windows and Linux.

## 3. Start it

- **Windows:** open the `lenlin` folder and double-click `lenlin`. If Windows warns about it, choose **More info**, then **Run anyway**.
- **Mac:** open Terminal, type `cd ` with a space after it, drag the unzipped folder onto the window and press Return. Then:

  ```bash
  xattr -dr com.apple.quarantine lenlin
  ./lenlin/lenlin
  ```

  The first line stops macOS from blocking a program that Apple has not checked.
- **Linux:** open a terminal in the unzipped folder, then:

  ```bash
  ./lenlin/lenlin
  ```

## 4. Follow it

It asks its questions first. For most of them, Enter is the right answer:

| Question | Enter means |
|---|---|
| Erase and install | Stop. Type `install` to go on |
| Copy Lenovo's system first (only from Lenovo's system) | Make the copy. It is the only way back to Lenovo's system |
| [More space](../lenovo-smart-display-8-repartition.md) | Leave the partitions as they are |
| Wi-Fi name and password | Choose the network on the display later |
| Fixed address | Automatic, from your router |
| F-Droid, an app store with free and open apps | No app store |

**You can also take the extra space later**, with `lenlin repartition` on a display that already runs LineageOS. That erases the display just like a first install, so it is easiest to choose it now, before you set anything up.

A box marked **On the display** is your turn. It says which buttons to hold. The screen stays dark in fastboot and EDL mode, which is normal. A logo means the display started as usual: unplug it and try again.

**Kiosk Satellite's settings.** If the display has Kiosk Satellite, the tool shows the address of its web page, `http://<the display's address>:2324`. Export your settings there before you go on, and import them on the same page at the end.

## A plain Android tablet

`lenlin setup --no-kiosk` leaves Kiosk Satellite out. There are no Google apps. New versions show up in **Settings > System > Updater**, from the first release after 2026.12.1.

To bring Kiosk Satellite back later, run `lenlin setup --kiosk`. To go from a kiosk to a tablet, everything on the display has to be erased again.

A factory reset also brings Kiosk Satellite back.

## Later

The commands below are typed in a terminal in the unzipped folder: `lenlin\lenlin` on Windows (type `cmd` in the folder's address bar for a terminal), `./lenlin/lenlin` on a Mac or Linux. The display has to be started and on USB.

| Command | What it does |
|---|---|
| `lenlin wifi` | Another Wi-Fi network, or a fixed address |
| `lenlin repartition` | [More space](../lenovo-smart-display-8-repartition.md). It installs LineageOS again and **erases everything on the display**, so export Kiosk Satellite's settings first. It asks for Wi-Fi and F-Droid again |
| `lenlin wakeword FOLDER` | Adds your own files for Amazon's wake words. None come with this project |
| `lenlin status` | What the display says about itself |

Updates need no computer. They show up in Home Assistant as the display's **Firmware** update.

## If something goes wrong

- **It stops, or you closed it.** Run the same command again. `lenlin setup --restart` begins again from the start.
- **The display does not show up on USB.** Unplug its USB cable, count to three and plug it back in. Then try another cable, or a USB-A port.
- **LineageOS does not start.** The tool installs it a second time. If that does not help, it offers the display's other system when that one has worked before.
- **The display shows nothing at all.** Unplug its power for three seconds. Fastboot and EDL mode are part of the display itself and do not depend on what is installed.
- **Lenovo's first bootloader, from 2018.** Nobody has tried LineageOS on one, so the tool stops. `lenlin setup --force` goes on anyway.

Anything else: [open an issue](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/issues/new) and attach the `report-….zip` the tool made. It leaves out passwords, network names, addresses and serial numbers.

## From source

With [uv](https://docs.astral.sh/uv/) and a copy of this repository, on any computer:

```bash
cd installer
uv run --no-project --with-requirements requirements.txt python -m lenlin
```
