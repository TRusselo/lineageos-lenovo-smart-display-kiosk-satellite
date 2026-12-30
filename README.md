# LineageOS for the Lenovo Smart Display 8, Kiosk Satellite Edition

LineageOS 18.1 (Android 11) with [Kiosk Satellite](https://github.com/jxlarrea/kiosk-satellite) for the Lenovo Smart Display 8 (SD-8501F, "amber").

**Early days.** It runs on two 8-inch displays and one 10-inch display (SD-X701B) so far. See the known gaps in [CHANGELOG-amber.md](CHANGELOG-amber.md).

It is a port of the [LineageOS Echo Kiosk Satellite Edition](https://github.com/jxlarrea/lineageos-echo-kiosk-satellite) by jxlarrea, by way of the [Echo Plus (2nd gen) port](https://github.com/TRusselo/lineageos-echo-plus-2-kiosk-satellite). The Echo files are still here so upstream's releases merge.

## What works

| Part | How |
|---|---|
| Kernel | Google's 4.9.112 source for this display, with Android 11's options ([kernel/amber](kernel/amber/README.md)) |
| Screen and graphics | Qualcomm's open display code with Lenovo's Adreno driver |
| Speaker and microphones | A sound driver of its own, with the amplifier settings from Lenovo's app |
| Wi-Fi | The driver in the kernel |
| Volume buttons and microphone switch | A small service of its own for the buttons; the switch works in hardware |
| Motion, light and proximity sensors | A sensor driver of its own |
| Camera | Lenovo's camera service and driver |
| Bluetooth | Lenovo's Bluetooth service |
| Video decoding | Lenovo's hardware decoders, up to 1080p |
| System updates | From this project's GitHub releases, through TWRP ([how](#updates)) |
| Recovery | TWRP, made from the Echo Show 8's ([how to use it](docs/lenovo-smart-display-8-recovery.md)) |

## How it fits the display

An image is `boot`, `system`, `vendor`, `product` and `vbmeta` for one of the two slots. `product` goes in the slot's `oem` partition, because `system` holds only 512 MB.

`/data` is shared by both slots and has to be erased when going from Lenovo's system to this one or back.

The partition table can stay as it is. [Repartitioning](docs/lenovo-smart-display-8-repartition.md) is optional and doubles user storage to about 2 GB, at the cost of Lenovo's system.

## Installing

**[Use the installer](docs/installer/GUIDE.md).** It takes a display from Lenovo's own system or from the earlier [display project](https://github.com/TRusselo/lenovo-display-ha-kiosk) to LineageOS in about 20 minutes, from Windows, a Mac or Linux. It is for the 8" (SD-8501F) and the 10" (SD-X701B). One owner has used it on a 10" so far, from the earlier project's system. Starting from Lenovo's own system is new there and not tried on a real display yet.

`lenlin restore` [goes back to Lenovo's own system](docs/installer/GUIDE.md#going-back-to-lenovos-system), from the copy the installer offers to make first. It is new and has not been tried on a real display yet.

### By hand

For people who are at home with `fastboot`.

The display's verified boot has to be unlocked first. The [Lenovo Smart Display project](https://github.com/TRusselo/lenovo-display-ha-kiosk) does that, so a display that already runs its firmware is ready. These steps have only been tried on one display, on slot B, with Lenovo's final 2021 bootloader.

**This erases user storage.** Export Kiosk Satellite's settings first and copy the file to your computer.

1. Download the zip from the [releases](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/releases), check it against its `.sha256` file and unpack it.
2. Restart into fastboot with `adb reboot bootloader`. `fastboot getvar current-slot` says which slot starts the display. Use that letter for `X` below.
3. Install the images. `product` goes in the partition called `oem`:

   ```sh
   fastboot flash vbmeta_X vbmeta.img
   fastboot flash boot_X boot.img
   fastboot flash vendor_X vendor.img
   fastboot flash oem_X product.img
   fastboot flash system_X system.img
   ```

   If one fails, do not restart. The display is still in fastboot: run that line again.
4. Erase user storage and start:

   ```sh
   fastboot erase userdata
   fastboot reboot
   ```

It starts in about half a minute. Join your Wi-Fi on the screen. The display then downloads Kiosk Satellite by itself.

## Updates

The display checks this project's [releases](https://github.com/TRusselo/lineageos-lenovo-smart-display-kiosk-satellite/releases) a minute after every start, and Kiosk Satellite asks it to check twice a day. A new release shows up as the display's **Firmware** update in Home Assistant, and in Kiosk Satellite's remote admin under **About > System**. Install it from either place.

The display downloads the release, checks its checksum and signature, restarts into TWRP to install it and starts again. Kiosk Satellite and its settings stay.

Releases are tagged `amber-` and the release, such as `amber-2026.12.1`. Each has one zip, its checksum and its signature. TWRP can also install the zip by hand:

```sh
adb reboot recovery
adb push lineageos-lenovo-smart-display-kiosk-satellite-RELEASE-amber.zip /sdcard/update.zip
adb shell twrp install /sdcard/update.zip
adb reboot
```

On a display without Kiosk Satellite (`adb shell setprop persist.echo.ks_install 0`, then a restart), LineageOS's Updater in Settings > System finds the same releases. It is off otherwise.

## Common questions

**Does Netflix work?** No. Netflix only supports devices that are [Play Protect certified](https://help.netflix.com/en/node/57688). Google gives that approval to a manufacturer for its own system, so a custom ROM can't have it. There's no key, file or Widevine zip that fixes this, so please don't flash one: it could stop the display from starting.

**Can I cast Netflix to it?** No. Netflix only casts to [certain Google Cast devices](https://help.netflix.com/en/node/49), and Casting Helper can't act as one.

**What about other apps with protected video?** Widevine (L3) is included from release 2026.12.5. It's for other apps and websites with protected video, usually in standard definition. Whether a particular app works is up to that app.

## Building

`DEVICE=amber` works with the scripts in [docs/building.md](docs/building.md). `scripts/extract-amber-blobs.sh` downloads Lenovo's firmware and takes the files `blobs/amber/files.txt` lists. Widevine, for apps with protected video, comes from LineageOS's files of another device (`blobs/amber/widevine.txt`). It also makes the recovery from the TWRP `blobs/amber/firmware.txt` names. None of these files are in this repository. `make check DEVICE=amber` checks the finished image.

On GitLab, the Echo Plus (2nd gen)'s pipeline starts this one, and both build in one source tree. An upstream `crown` release or `FORCE=1` makes a new build.

## Credits

[docs/credits.md](docs/credits.md)

[<img src="https://github.com/user-attachments/assets/2d889b1b-d810-42e5-834c-73a92b9e0966" width="25%">](https://buymeacoffee.com/hfaumogyb)   
