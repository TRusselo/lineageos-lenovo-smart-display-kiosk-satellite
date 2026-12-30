# Installing by hand

For people who are at home with `fastboot`. [The installer](installer/GUIDE.md) does all of this for you, and checks more.

**This erases user storage.** Export Kiosk Satellite's settings first and copy the file to your computer.

The display's verified boot has to be unlocked first. The earlier [Lenovo Smart Display project](https://github.com/TRusselo/lenovo-display-ha-kiosk) does that, so a display that runs its system is ready. These steps have only been tried on one 8-inch display, on slot B, with Lenovo's final 2021 bootloader.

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

## How it fits the display

An image is `boot`, `system`, `vendor`, `product` and `vbmeta` for one of the display's two slots. `product` goes in the slot's `oem` partition, because `system` holds only 512 MB as Lenovo made it.

Both slots share user storage. It has to be erased when going from Lenovo's system to this one or back.
