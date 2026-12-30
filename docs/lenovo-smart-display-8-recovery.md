# Recovery

LineageOS for the Lenovo Smart Display 8 and 10 comes with TWRP 3.7.0. System updates and factory resets use it by themselves, so you only need this page to install something by hand.

## Installing an update by hand

This keeps your apps, settings and files. The installation takes a few minutes.

1. Download the newest `…-amber.zip` from the [releases](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/releases), and connect the display over USB.
2. Start TWRP. It takes about 20 seconds:

   ```bash
   adb reboot recovery
   ```

3. Copy the release and install it. Put the name of your file in the first line:

   ```bash
   adb push RELEASE.zip /data/local/tmp/update.zip
   adb shell twrp install /data/local/tmp/update.zip
   ```

   If it reports an error, stay in TWRP and install again.
4. Remove the file and start Android:

   ```bash
   adb shell rm /data/local/tmp/update.zip
   adb reboot
   ```

## Using TWRP

- **The screen turns off after about a minute** without a touch, and a touch does not turn it on again. This keeps it on until you leave TWRP:

  ```bash
  adb shell twrp set tw_screen_timeout_secs 0
  ```

- **Back to Android:** tap **Reboot > System**, or run `adb reboot`.
- **Copy files** with `adb push FILE /sdcard/`. The display does not show up as a USB drive.

## Good to know

- **A factory reset** in Android erases your apps, settings and files. Once the display is on Wi-Fi, it downloads Kiosk Satellite again.
- **If Android does not start at all,** the display ends in fastboot mode, with a dark screen. Run [the installer](installer/GUIDE.md) to install LineageOS again.
- TWRP works on the system that is in use: `boot`, `system`, `vendor`, `product` (Lenovo's `oem` partition) and `vbmeta`. The bootloader and the factory data are not offered.
- The bootloader starts TWRP only when `boot` matches `vbmeta`. Always install the two from the same release.
- TWRP's own **Wipe > Format Data** has not been tried on this display.
