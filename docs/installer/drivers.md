# USB setup, once per computer

For [the installer](GUIDE.md). Do the part for your computer once, before you start.

The display shows up as a different USB device in each mode:

| Mode | USB ID | Used for |
|---|---|---|
| Started | `18d1:4ee7` | Settings, Wi-Fi, Kiosk Satellite |
| Fastboot | `18d1:d00d` | Unlocking and installing |
| EDL | `05c6:9008` | Copying Lenovo's system, repartitioning and `lenlin restore` |

## Windows

**Fastboot and the started display** need Google's driver:

1. Download the [Google USB Driver](https://developer.android.com/studio/run/win-usb) and unzip it.
2. Put the display in the mode the tool asks for.
3. Open **Device Manager**, right-click the device with a warning sign and choose **Update driver > Browse my computer**. Pick the unzipped folder.
4. If Windows finds no driver there, choose **Let me pick from a list**, then **Android Device > Android Bootloader Interface**, and accept the warning.

### EDL mode

Only for the copy of Lenovo's system, for repartitioning and for `lenlin restore`:

1. Download [Zadig](https://zadig.akeo.ie/).
2. Put the display in EDL mode when the tool asks for it.
3. In Zadig, choose **Options > List All Devices**, then **QUSB__BULK** (USB ID `05C6 9008`).
4. Choose **WinUSB** and click **Replace Driver**.

## Linux

In the unzipped folder:

```bash
sudo groupadd -f plugdev
sudo cp linux/51-lenlin.rules /etc/udev/rules.d/
sudo cp linux/lenlin-no-qcserial.conf /etc/modprobe.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
sudo modprobe -r qcserial
```

Then unplug the display's USB cable and plug it back in. Over SSH, or on a system without systemd, also run `sudo usermod -aG plugdev $USER`, then log out and in.

The first file lets you use the display without root. The second keeps a modem driver away from it in EDL mode. You can delete both afterwards.

## Mac

EDL mode needs libusb. Install [Homebrew](https://brew.sh), then:

```bash
brew install libusb
```

Everything else works without setup.
