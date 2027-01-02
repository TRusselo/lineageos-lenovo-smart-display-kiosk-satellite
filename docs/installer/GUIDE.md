# The installer: lenlin

`lenlin` (LENovo LINeage) puts LineageOS on a Lenovo Smart Display from your computer. It tells you each time it needs you at the display. If anything goes wrong, run the same command again: it goes on where it stopped.

- [Which displays](#which-displays)
- [Installing](#1-what-you-need)
- [A plain Android tablet](#a-plain-android-tablet)
- [Commands and options](#commands-and-options)
- [Going back to Lenovo's system](#going-back-to-lenovos-system)
- [The files it makes](#the-files-it-makes)
- [If something goes wrong](#if-something-goes-wrong)

> [!CAUTION]
> **Installing erases everything on the display.** The code and docs were written by an AI (Claude) with the author, and there is no warranty.

## Which displays

It is for the 8-inch display (**SD-8501F** on the label) and the 10-inch one (**SD-X701B**):

| The display runs now | 8-inch | 10-inch |
|---|---|---|
| LineageOS from this project | Yes | Yes |
| The Android 8.1 system of the earlier [display project](https://github.com/TRusselo/lenovo-display-ha-kiosk) | Yes | Yes |
| Lenovo's own system | Yes | Yes, but nobody has reported doing it with this tool yet |

The tool checks the model by itself. If the display does not say enough, it asks you to read the label. The **SD-X501F** (the M10, sold in Japan) is a different display that nobody has tried: stop there if you have one.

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

Unzip it into a folder of its own. Do the one-time [USB setup](drivers.md) for your computer.

You do not need to download LineageOS. The tool gets the newest release and checks its signature.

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

| Question | Enter means | Or type |
|---|---|---|
| Erase and install | Stop | `install` to go on |
| Already runs LineageOS | Keep it, and only go through the settings | `reinstall` to erase it and install again |
| Copy Lenovo's system first (only from Lenovo's own system) | Make the copy. It is the only way back | `skip` for no copy |
| [More space](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/blob/main/docs/lenovo-smart-display-8-repartition.md) | Leave the partitions as they are | `repartition` for about 1 GB more |
| Wi-Fi name and password | Choose the network on the display later | Your network's name |
| Fixed address | Automatic, from your router | An address that is free on your network |
| F-Droid, an app store with free and open apps | No app store | `yes` to install it |

Then it works by itself, and says when it is your turn:

- **A box marked "On the display"** says which buttons to hold. The screen stays dark in fastboot and EDL mode, which is normal. A logo means the display started as usual: unplug it and try again.
- **Kiosk Satellite's settings.** If the display has Kiosk Satellite, the tool shows the address of its web page, `http://<the display's address>:2324`. Export your settings there before you go on, and import them on the same page at the end.
- **The time zone** is set to match your computer. You can change it later in Android's settings.

At the end, the display downloads Kiosk Satellite and shows its setup. Next: [Using the display](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/blob/main/docs/lenovo-smart-display.md).

Later updates need no computer. They show up in Home Assistant as the display's **Firmware** update, and need about 460 MB of free user storage, repartitioned or not.

## A plain Android tablet

```bash
lenlin setup --no-kiosk
```

This leaves Kiosk Satellite out. There are no Google apps. New versions of LineageOS show up in **Settings > System > Updater**.

- **From a kiosk to a tablet:** the same command. Everything on the display has to be erased again, because Android does not let go of Kiosk Satellite otherwise.
- **From a tablet to a kiosk:** `lenlin setup --kiosk`. This erases nothing.
- **A factory reset brings Kiosk Satellite back.** Run `lenlin setup --no-kiosk` again to leave it out.

## Commands and options

Type these in a terminal in the unzipped folder. The program is `lenlin\lenlin` on Windows (type `cmd` in the folder's address bar for a terminal), and `./lenlin/lenlin` on a Mac or Linux. For example, on Linux:

```bash
./lenlin/lenlin setup --no-kiosk
```

| Command | What it does | Erases the display |
|---|---|---|
| `lenlin` | The same as `lenlin setup` | |
| [`lenlin setup`](#lenlin-setup) | Installs LineageOS and sets the display up | Yes, after you type `install` or `reinstall` |
| [`lenlin wifi`](#lenlin-wifi) | Another Wi-Fi network, or a fixed address | No |
| [`lenlin repartition`](#lenlin-repartition) | More storage. Installs LineageOS again | Your apps and settings are kept, unless you type `erase` |
| [`lenlin wakeword FOLDER`](#lenlin-wakeword) | Adds your own files for Amazon's wake words | No |
| [`lenlin restore`](#going-back-to-lenovos-system) | Puts Lenovo's own system back | Yes, after you type `restore` |
| `lenlin status` | Shows what the display says about itself: release, Wi-Fi, storage and more | No |

All but `setup` and `restore` need a display that runs LineageOS, started and on USB.

These work everywhere:

| Option | What it does |
|---|---|
| `--workdir FOLDER` | Where to keep downloads, copies and progress. It goes after the command: `lenlin setup --workdir D:\lenlin-files`. Use the same folder each time. See [The files it makes](#the-files-it-makes) |
| `--help` | Lists the commands, or a command's options: `lenlin setup --help` |
| `--version` | The version of the tool. Without a command: `lenlin --version` |
| `--selfcheck` | Checks that the download of the tool is complete. Without a command |

### lenlin setup

On a display that already runs LineageOS, press Enter at the first question to keep it. The tool then only goes through Wi-Fi, the time zone, F-Droid and Kiosk Satellite.

| Option | What it does |
|---|---|
| `--no-kiosk` | [A plain Android tablet](#a-plain-android-tablet), without Kiosk Satellite |
| `--kiosk` | Brings Kiosk Satellite back to a tablet |
| `--wakeword FOLDER` | Also adds your files for [Amazon's wake words](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/blob/main/docs/wake-word.md) |
| `--zip FILE` | Installs a release you downloaded, instead of the newest one. Its `.sig` file has to be next to it |
| `--restart` | Forgets an unfinished run and begins again from the start |
| `--force` | Goes on with Lenovo's first bootloader, from 2018. LineageOS is known to work on one such display so far |

### lenlin wifi

Asks for another network, and for a fixed address if you want one. Press Enter at the network's name to keep the network and only change the address. The display restarts once for a fixed address.

### lenlin repartition

Gives LineageOS the space of the display's second system: about 1 GB more for apps and files. [More storage](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/blob/main/docs/lenovo-smart-display-8-repartition.md) explains what changes. You can also choose it during `lenlin setup`.

1. Type `repartition` to go on.
2. Press Enter to keep your apps and settings, or type `erase` to start fresh.

The tool copies your data to this computer and checks the copy before it erases anything. At the end it puts everything back, a tablet stays a tablet, and your wake word files stay too. To be safe, export Kiosk Satellite's settings first as well.

| Option | What it does |
|---|---|
| `--zip FILE` | As for `lenlin setup` |

### lenlin wakeword

```bash
lenlin wakeword FOLDER
```

Checks your files, copies them to the display and asks the display whether it can use them. None come with this project. [Amazon's wake words](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/blob/main/docs/wake-word.md) says what the folder needs.

## Going back to Lenovo's system

> [!NOTE]
> **`lenlin restore` is new and has not been tried on a real display yet.** It has only run against simulated ones. If you use it, please [say how it went](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/issues/new).

It puts Lenovo's own partitions and system back, and locks the display again as it came from the factory. It works after repartitioning too. The bootloader and the display's own keys are never written.

**You need the copy of Lenovo's system that was made before the installation, from this same display.** Without it there is no way back. A copy of another display does not work, and the tool refuses it.

1. Export Kiosk Satellite's settings if you want to keep them. **Everything on the display is erased.**
2. Connect the display over USB, and run the command that fits your copy:

   | Your copy | Command |
   |---|---|
   | Made by lenlin, in `lenlin-files/lenovo-system` | `lenlin restore` |
   | Made by lenlin, in another place | `lenlin restore FOLDER` |
   | The zip file of the [earlier project](https://github.com/TRusselo/lenovo-display-ha-kiosk) | `lenlin restore FILE` |

3. The tool checks the copy first. If something is missing or damaged, it stops and changes nothing.
4. Type `restore` to go on.
5. Hold the buttons as the tool says: once for EDL mode, once for fastboot mode. On Windows and Mac, EDL mode needs its own [USB setup](drivers.md).

It takes about 10 minutes. Keep the power and the cable in. The first start of Lenovo's system takes a few minutes and shows its first setup.

If it stops halfway, run the same command again. It begins again from the start.

## The files it makes

Everything is in a folder called `lenlin-files`, in the folder you started the tool from. If it cannot write there, it uses the program's own folder or your home folder. The tool shows the place when it starts.

| In `lenlin-files` | What it is | Keep it? |
|---|---|---|
| `lenovo-system` | The copy of Lenovo's system, about 2.5 GB | **Yes.** It is the only way back. It has your display's own keys in it, so never share it |
| `your-data` | Your apps and settings, from `lenlin repartition` | **Private:** it has your passwords in it. Delete it once everything works |
| `partition-table` | The display's partition table, before and after repartitioning | Yes, until everything works |
| `cache` | Downloads | Delete it when you are done |
| `logs` | What the tool did, without your password | Until everything works |
| `progress.json` | Where an unfinished run stopped | The tool deletes it itself |
| `report-….zip` | For a bug report | |

## If something goes wrong

- **It stops, or you closed it.** Run the same command again. `lenlin setup --restart` begins again from the start.
- **The display does not show up on USB.** Unplug its USB cable, count to three and plug it back in. Then try another cable, or a USB-A port. On Windows, a dark screen and nothing found usually means a missing [driver](drivers.md).
- **LineageOS does not start.** The tool installs it a second time. If that does not help, it offers the display's other system when that one has worked before.
- **The display does not start with your old data** after `lenlin repartition`. The tool offers a fresh start: type `fresh`. The copy stays on your computer.
- **The display shows nothing at all.** Unplug its power for three seconds. Fastboot and EDL mode are part of the display itself and do not depend on what is installed.
- **Kiosk Satellite does not download.** Check that the display's Wi-Fi reaches the internet, then run the same command again.
- **Lenovo's first bootloader, from 2018.** LineageOS is known to work on one such display so far, and it may not start on yours, so the tool stops. `lenlin setup --force` goes on anyway, and asks you to type `force`.

Anything else: [open an issue](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/issues/new) and attach the `report-….zip` the tool made. It leaves out passwords, network names, addresses and serial numbers.

## From source

With [uv](https://docs.astral.sh/uv/) and a copy of this repository, on any computer:

```bash
cd installer
uv run --no-project --with-requirements requirements.txt python -m lenlin
```
