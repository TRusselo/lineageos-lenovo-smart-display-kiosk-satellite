# Recovery on the Lenovo Smart Display 8

The image comes with TWRP 3.7.0. It sits in the `boot` partition next to Android's kernel, so installing the image installs it too.

## Starting it

With Android running and USB connected:

```sh
adb reboot recovery
```

TWRP is up in about 20 seconds. The screen turns off after about a minute without a touch, and a touch does not turn it on again. This keeps it on until TWRP is closed:

```sh
adb shell twrp set tw_screen_timeout_secs 0
```

To go back to Android, tap **Reboot > System**, or run `adb reboot`.

## What it works on

TWRP uses the slot that started it: `boot`, `system`, `vendor`, `product` (Lenovo's `oem` partition) and `vbmeta`. User storage is shared by both slots. The bootloader and the factory data are not offered.

Copy files over `adb`:

```sh
adb push file.zip /sdcard/
```

The display does not show up as a USB drive.

## Installing an update by hand

Download the release's `.zip`, start TWRP as above, then:

```sh
adb push <release>.zip /data/local/tmp/update.zip
adb shell twrp install /data/local/tmp/update.zip
adb shell rm /data/local/tmp/update.zip
adb reboot
```

Apps, settings and files stay. The install takes a few minutes. If it reports an error, stay in TWRP and install again.

## Good to know

- System updates go through TWRP. One from a test server took about two and a half minutes, and Kiosk Satellite and its settings stayed.
- A factory reset in Android restarts into TWRP, which erases user storage and starts Android again. Kiosk Satellite, its settings and all files are gone. Once the display is on Wi-Fi, it downloads Kiosk Satellite again by itself.
- TWRP's own **Wipe > Format Data** erases user storage too. It has not been tried on this display yet.
- The bootloader starts recovery only when `boot` matches `vbmeta`. Always install the two from the same image.
- If Android does not start at all, the display ends in fastboot, where the image can be installed again.
