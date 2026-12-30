# Using the display

For the Lenovo Smart Display 8 and 10 with LineageOS from this project. To install it, see [the installer](installer/GUIDE.md).

- [First setup](#first-setup)
- [Sound and microphones](#sound-and-microphones)
- [Bluetooth](#bluetooth)
- [Network](#network)
- [Time](#time)
- [Screen](#screen)
- [Updates](#updates)
- [adb](#adb)
- [The display's own commands](#the-displays-own-commands)

Most of this is in Kiosk Satellite's settings too. The commands are for setup and for finding problems. They run on a computer with [adb](https://developer.android.com/tools/releases/platform-tools), with the display on USB.

## First setup

Once the display is on Wi-Fi, it downloads Kiosk Satellite by itself, which takes a couple of minutes. Then:

1. Go through Kiosk Satellite's setup on the screen, or in a browser at `http://<the display's address>:2324`. If you exported your settings before, import them there.
2. In Home Assistant, open **Settings > Devices & services**. The display shows up as discovered.

`adb shell echo_service wifi` shows the display's address. Your router lists it as `lenovo-display-8-ks-` and the end of its serial number, also the 10-inch one.

If Kiosk Satellite does not appear, restart the display to try again. `adb logcat -s ks-install` shows how the download goes.

## Sound and microphones

- **Volume.** A new installation starts at 50%. The volume buttons change it, or `adb shell echo_service volume music 8` (0 to 15).
- **The microphone switch** works in the hardware. No app or command can turn the microphones back on.
- **Wake words.** Kiosk Satellite brings its own engines. [Amazon's wake words](wake-word.md) work as well, with your own files.

## Bluetooth

The display either takes sound from phones or plays to headphones and speakers, not both at once. The last choice stays after a restart. A new installation takes sound from phones.

- **As a Bluetooth speaker.** Run this, then pair your phone with **Smart Display 8 (KS)** within five minutes:

  ```bash
  adb shell echo_service bt pair
  ```

- **With headphones or a speaker.** Put them in pairing mode, then run the first line. The second picks them by name, which is safer when neighbors have Bluetooth too:

  ```bash
  adb shell echo_service bt connect
  adb shell "echo_service bt connect 'NAME'"
  ```

`adb shell echo_service bt off` turns Bluetooth off, `bt on` turns it back on. Kiosk Satellite's Bluetooth proxy for Home Assistant needs it on.

## Network

- **Another Wi-Fi network, or a fixed address:** the easy way is [`lenlin wifi`](installer/GUIDE.md#lenlin-wifi). Or:

  ```bash
  adb shell "echo_service wifi connect 'NAME' 'PASSWORD'"
  ```

  Keep the double quotes around the whole command.
- **Use 5 GHz if you can.** Bluetooth and 2.4 GHz Wi-Fi can slow each other down.
- **Names that end in `.local`**, such as `homeassistant.local`, work.
- **Your own DNS server is ignored?** If your router also hands out a public DNS server, Android can prefer that one. This makes it use both as they are:

  ```bash
  adb shell settings put global private_dns_mode off
  ```

## Time

The clock comes from the internet. The installer sets the time zone to match your computer. To change it, use Android's settings or:

```bash
adb shell echo_service time zone America/New_York
```

To take the time from your own server, set its address and restart the display:

```bash
adb shell settings put global ntp_server 192.168.1.1
```

## Screen

- **The screen never turns off by itself.** Kiosk Satellite dims it or turns it off. On a plain tablet, set a timeout in Android's settings or with `adb shell echo_service screen timeout 600` (seconds).
- **There is no lock screen.** `adb shell echo_service lockscreen on` turns on the one you swipe away.
- **The picture turns with the display.**

## Updates

The display looks for a new release a minute after every start, and Kiosk Satellite asks it again twice a day. To look right away, click the version in Kiosk Satellite's remote admin under **About > System**, or run:

```bash
adb shell echo_service update check
adb shell echo_service update status
```

`adb shell echo_service update install` installs it. If an update fails, `update status` says why.

- Your apps, settings and files stay.
- A display that cannot reach the internet can take its updates from [your own server](offline-updates.md).
- You can also [install one by hand](lenovo-smart-display-8-recovery.md#installing-an-update-by-hand).

### Free space for updates

**An update needs about 460 MB of free user storage,** on every display. The display downloads the whole release (about 410 MB) there, next to your apps and files, and deletes it once it is installed. If there is not enough room, the update stops before it downloads anything, and nothing changes.

[Repartitioning](lenovo-smart-display-8-repartition.md) does not change how updates work. It changes how much room you have for them:

| | Lenovo's partitions | Repartitioned |
|---|---|---|
| User storage in total | about 1 GB | about 2.1 GB |
| Room for an update | Tight. A few larger apps can already be too much | Usually enough, but the 460 MB still have to be free |
| The display's second system | Stays on the display. Updates do not touch it, and cannot use its space | Gone |

LineageOS is replaced in place in both cases: there is no second copy of it to go back to. If an update fails halfway, the display stays in [TWRP](lenovo-smart-display-8-recovery.md), where you can install it again.

**Too little space?** Uninstall apps or delete files in Android's **Settings > Storage**, or repartition once with [`lenlin repartition`](installer/GUIDE.md#lenlin-repartition).

## adb

- **Over USB it works right away,** and does not ask on the screen. Anyone with a cable has access to the display.
- **Over Wi-Fi it is off.** `adb shell echo_service adb wifi on` opens it on port 5555, `off` closes it. Only do this on a network you trust.
- **`adb root` is allowed.** A root shell can change anything on the display. `adb shell echo_service adb root off` stops it.

## The display's own commands

`adb shell echo_service` lists every command. These are for the Lenovo:

| Command | What it does |
|---|---|
| `echo_service status` | Release, Wi-Fi, Bluetooth, updates and more, at once |
| `echo_service wifi` | Network, signal and address |
| `echo_service wifi connect 'NAME' 'PASSWORD'` | Joins a network |
| `echo_service wifi on`, `off` | |
| `echo_service bt pair`, `bt connect 'NAME'`, `bt on`, `bt off` | [Bluetooth](#bluetooth) |
| `echo_service time zone ZONE` | Such as `Europe/Berlin` |
| `echo_service time auto on`, `off` | Time from the internet |
| `echo_service volume` | Every volume. `volume music 8` sets one |
| `echo_service screen on`, `off` | |
| `echo_service screen brightness 0-255`, `auto` | |
| `echo_service screen timeout SECONDS`, `never` | |
| `echo_service lockscreen on`, `off` | |
| `echo_service locale TAG` | The language, such as `en-US` |
| `echo_service hostname NAME` | The name your router sees |
| `echo_service ks status`, `install`, `update`, `restart` | Kiosk Satellite |
| `echo_service update status`, `check`, `install` | [System updates](#updates) |
| `echo_service adb wifi on`, `off` and `adb root on`, `off` | [adb](#adb) |
| `echo_service logs` | Packs the logs into a file for a bug report |

The list on the display also has `privacy`, `mic` and `button`. Those are for the Echo Shows and do nothing useful here.

To run the display without Kiosk Satellite, see [A plain Android tablet](installer/GUIDE.md#a-plain-android-tablet).
